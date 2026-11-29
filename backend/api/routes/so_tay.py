"""`POST /api/so_tay` — sổ tay cho chuyến đi dựng từ lịch ĐANG LƯU của cuộc trò chuyện (công tắc `so_tay`, mặc định tắt; bản thử nhánh thu-b-so-tay).

Server KHÔNG nhận dữ liệu nào từ trình duyệt (không thân, không tham số): lịch lấy từ trạng thái đã lưu của cuộc (cookie sẵn có) rồi dựng lại bằng đúng hàm
của đường tải PowerPoint (`xuat.lich_tu_luu`). Không có chữ người dùng gõ nào đi vào model ở đường này.

Luồng SSE: `dan_y` (các mục, do code, có ngay) ⇒ một `muc` cho mỗi mục khi nó xong (thứ tự bất kỳ — các mục chạy song song, tối đa `SONG_SONG` mục một lúc)
⇒ `xong`. Lỗi trước khi mở luồng trả JSON như `/api/chat`: công tắc tắt 404 · không có lịch đang lưu 409 `khong_co_lich` · tìm kho / model chưa sẵn 503.
Lời gọi model của MỘT mục hỏng ⇒ mục đó `trang_thai: "loi"` và chỉ gồm các dòng do code chép; các mục khác không bị ảnh hưởng.
Chia việc code ↔ model, khuôn dữ liệu của từng đoạn: `llm/so_tay.py`."""
import asyncio
import json
import logging
import time

import anyio
from fastapi import APIRouter, Query, Request
from fastapi.responses import StreamingResponse

from api.routes.chat import CONVERSATION_COOKIE, _flags, _ready_generator, _retrieval_not_ready, error_response, sse_event
from api.routes.xuat import kiem_tra_rev, lich_tu_luu
from core.schema import GenerationError, RetrievalDependencyError
from llm import so_tay as st
from llm.generator_openai_full_corpus import CallLog
from llm.pricing import cost_usd
from retrieval.full_corpus_context import FullCorpusContextBuilder

router = APIRouter()
logger = logging.getLogger("so_tay")
SONG_SONG = 4
CAU_KHONG_CO_LICH = "Bạn cần một lịch để tạo sổ tay."


def _cong_usage(dem: dict, calls: list[dict], provider: str = "openai") -> None:
    """Cộng dồn `llm_calls`, token và USD từ `CallLog.calls` (tính lại bằng `cost_usd` nếu call chỉ ghi token)."""
    dem["goi_model"] += len(calls)
    for c in calls:
        inp = int(c.get("input_tokens") or 0)
        out = int(c.get("output_tokens") or 0)
        cached = int(c.get("cached_tokens") or 0)
        cache_write = int(c.get("cache_write_tokens") or 0)
        dem["input_tokens"] = dem.get("input_tokens", 0) + inp
        dem["output_tokens"] = dem.get("output_tokens", 0) + out
        dem["cached_tokens"] = dem.get("cached_tokens", 0) + cached
        usd = c.get("usd")
        if usd is None and (inp or out):
            usd = cost_usd(inp, out, cache_write, cached, provider=provider)
        dem["usd"] = dem.get("usd", 0.0) + float(usd or 0.0)


def _bang_chung(tai_lieu: list, tu_so: int) -> tuple[str, list[dict]]:
    """Các đoạn kho ⇒ (chữ ngữ cảnh "[Nguồn n] …" đánh số từ `tu_so`, danh sách nguồn dạng `SourceResponse` của chat)."""
    khoi, nguon = [], []
    for d in tai_lieu:
        src = FullCorpusContextBuilder._source(d, tu_so + len(nguon))
        if src is None:
            continue
        khoi.append(FullCorpusContextBuilder._block(src))
        nguon.append({"id": src.id, "title": src.title, "bai_id": src.source if src.source.endswith(".md") else None,
                      "heading_path": list(src.heading_path), "excerpts": list(src.excerpts)})
    return "\n\n".join(khoi), nguon


async def _muc_model(loai: str, ten_khoi: tuple[str, ...], cau_tim: str, de: str, bai_id: str | None, doan: list[dict], nguon: list[dict], state,
                     generator, dem: dict, ten_rieng: str | None = None) -> str:
    """Phần model của một mục: tìm kho bằng câu tìm cố định của code ⇒ một lời gọi có khuôn ⇒ lọc bằng luật của code ⇒ nối vào `doan` / `nguon`.
    Trả trạng thái mục ("xong" | "loi"). MỌI ngoại lệ ở đây (tìm kho, đọc đoạn của bài, dựng ngữ cảnh, model, sai khuôn) chỉ làm hỏng mục này: `doan` /
    `nguon` giữ nguyên các dòng do code chép đã có. `CancelledError` (trình duyệt đóng luồng) đi qua."""
    tro_an_toan, trang_thai = None, "xong"  # (số nguồn, câu trỏ) của đoạn cảnh báo an toàn của bài: mục không có ý cảnh báo nào thì code thêm dòng trỏ này
    try:
        ket_qua = await asyncio.to_thread(state.retrieval_service.search, cau_tim)
        doan_bai = await asyncio.to_thread(state.retrieval_service.doan_cua_bai, bai_id) if bai_id else []
        tai_lieu = [d for d in st.chon_bang_chung(ket_qua.documents, doan_bai, bai_id, ten_rieng=ten_rieng) if FullCorpusContextBuilder._source(d, 0) is not None]
        chu, nguon_kho = _bang_chung(tai_lieu, len(nguon) + 1)
        canh_bao = st.doan_canh_bao(doan_bai) if loai == "diem" and not ten_rieng else None
        so_cb = next((s["id"] for s, d in zip(nguon_kho, tai_lieu) if canh_bao is not None and d.id == canh_bao.id), None)
        if so_cb is not None:
            nguon.append(next(s for s in nguon_kho if s["id"] == so_cb))  # nguồn của đoạn cảnh báo có mặt kể cả khi model hỏng (dòng trỏ dẫn nó)
            cau_tro = st.cau_tro_an_toan(canh_bao)  # None: đoạn chỉ là bằng chứng (không chắc là lời dặn du khách) ⇒ không trỏ
            tro_an_toan = (so_cb, cau_tro) if cau_tro else None
        if not nguon_kho:  # không đoạn nào ⇒ không gọi model; mọi khối là "Kho chưa có"
            doan.extend({"nhan": st.NHAN[k], "kieu": "thieu", "chu": None, "gach": None} for k in ten_khoi)
            return "xong"
        log = CallLog()
        try:
            ra = await generator.viet_so_tay(loai, f"{de}\n\nBằng chứng:\n{chu}", log)
        finally:
            _cong_usage(dem, log.calls, getattr(generator, "provider", "openai"))
        hop_le = {s["id"] for s in nguon_kho}
        uu_tien = frozenset() if so_cb is None else frozenset({so_cb})
        khoi = [st.khoi_model(k, ra.get(k) or [], hop_le, cam_gio_gia=loai == "diem", nguon_uu_tien=uu_tien if k == "luu_y" else frozenset()) for k in ten_khoi]
        nguon.extend(s for s in nguon_kho if s["id"] != so_cb)
        # mục đã có ÍT NHẤT MỘT ý cảnh báo (dẫn đoạn nào của bài cũng được) ⇒ không cần dòng trỏ. Lượt thật 24/11/2026: Đầm Lập An có hai ý cảnh báo dẫn đoạn khác
        # mà vẫn bị thêm dòng trỏ tới một mục "địa mạo" — đoạn máy chọn không phải lúc nào cũng là đoạn cảnh báo hay nhất của bài
        if any(st.la_y_canh_bao(dong, None) for doan_khoi, _ in khoi for dong in doan_khoi.get("gach") or ()):
            tro_an_toan = None
        for doan_khoi, bo in khoi:
            doan.append(doan_khoi)
            for ly_do, gia_tri in bo.items():
                if ly_do == "chu":  # chữ do model viết từ kho (không có chữ người dùng) — ghi để soát ý bị bỏ oan
                    for ly, y in gia_tri:
                        logger.info("so_tay dropped item (%s): %s", ly, y)
                else:
                    dem["bo_" + ly_do] += gia_tri
    except Exception as exc:  # noqa: BLE001 — một mục hỏng không được làm đứt cả luồng (phiên đo đọc nhánh 24/11/2026)
        if isinstance(exc, (GenerationError, RetrievalDependencyError)):
            logger.warning("so_tay section failed: %s", type(exc).__name__)
        else:
            logger.exception("so_tay section failed unexpectedly")
        trang_thai = "loi"
    if tro_an_toan is not None:  # bài có đoạn cảnh báo mà không ý nào nói tới (model không viết, bị lọc, hoặc lời gọi hỏng) ⇒ dòng an toàn do CODE
        doan.append({"nhan": None, "kieu": "an_toan", "chu": f"{tro_an_toan[1]} [{tro_an_toan[0]}]", "gach": None})
        dem["tro_an_toan"] = dem.get("tro_an_toan", 0) + 1
    return trang_thai


async def _dung_muc(muc: dict, lich: dict, an_toan: str | None, state, flags, generator, dem: dict) -> dict:
    """MỘT mục của sổ tay. Không bao giờ ném (trừ khi bị huỷ): phần do code hỏng ⇒ mục `loi` với những dòng code đã dựng được; mục "Trước khi đi" LUÔN
    còn các dòng do code (câu an toàn bão / lũ của lượt, dòng nhắc mùa mưa, dòng "có thể đã thay đổi") kể cả khi phần "Đi lại" hỏng."""
    started = time.perf_counter()
    trang_thai, doan, nguon = "xong", [], []
    try:
        if muc["loai"] == "diem":
            bang_the = flags.the_noi_bang
            noi = next((n for n in (bang_the.noi if bang_the else ()) if n.rel == muc["bai_id"]), None) if muc["bai_id"] else None
            diem = flags.bang_lich_v2.theo_id.get(muc["id_diem"], {}) if flags.bang_lich_v2 else {}
            doan, nguon = st.du_kien(noi, bang_the, muc["bai_id"])
            # điểm không có bài riêng ⇒ bằng chứng là các đoạn NHẮC TÊN điểm trong bài mà bảng điểm trỏ tới (`llm/so_tay.chon_bang_chung`)
            trang_thai = await _muc_model("diem", ("nen_xem", "luu_y"), st.CAU_TIM_DIEM.format(ten=muc["ten"]), f"Điểm: {muc['ten']}",
                                          muc["bai_id"] or diem.get("nguon"), doan, nguon, state, generator, dem,
                                          ten_rieng=None if muc["bai_id"] else muc["ten"])
        elif muc["loai"] == "an_uong":
            doan, nguon = st.muc_an_uong(muc["an"], flags.the_noi_bang)
        else:
            trang_thai = await _muc_model("di_lai", ("di_lai",), st.CAU_TIM_DI_LAI, "Phần cần viết: Đi lại giữa các điểm tham quan ở Huế", None, doan, nguon,
                                          state, generator, dem)
    except Exception:  # noqa: BLE001 — phần do code của mục hỏng (khuôn lịch lệch…): giữ những gì đã có, đánh dấu lỗi
        logger.exception("so_tay section build failed")
        trang_thai = "loi"
    if muc["loai"] == "truoc_khi_di":
        try:
            doan = [*doan, *st.doan_chung(lich, an_toan)]
        except Exception:  # noqa: BLE001 — khuôn lịch lệch: vẫn không được mất câu an toàn của lượt
            logger.exception("so_tay closing lines failed")
            doan = [*doan, *({"nhan": None, "kieu": "an_toan", "chu": an_toan, "gach": None} for _ in [0] if an_toan)]
            trang_thai = "loi"
    # chữ gửi ra KHÔNG mang mã [n]: số nguồn của từng dòng nằm ở `so` / `gach_so` (`llm/so_tay.tach_ma`)
    return {"id": muc["id"], "trang_thai": trang_thai, "doan": st.tach_ma(doan), "nguon": st.nguon_da_dung(doan, nguon),
            "giay": round(time.perf_counter() - started, 1)}


async def _su_kien(dan_y: list[dict], lich: dict, an_toan: str | None, state, flags, generator):
    started = time.perf_counter()
    dem = {"goi_model": 0, "bo_khong_nguon": 0, "bo_qua_dai": 0, "bo_gio_gia": 0, "bo_qua_tran": 0}
    yield sse_event("dan_y", {"tieu_de": f"Sổ tay cho chuyến đi Huế {len(lich['ngay'])} ngày", "so_ngay": len(lich["ngay"]),
                              "muc": [st.ra_giao_dien(m) for m in dan_y]})
    khoa = asyncio.Semaphore(SONG_SONG)

    async def mot(muc: dict) -> dict:
        async with khoa:
            try:
                return await _dung_muc(muc, lich, an_toan, state, flags, generator, dem)
            except Exception:  # noqa: BLE001 — lưới cuối: `_dung_muc` đã tự bắt; còn lọt thì mục này ra `loi` rỗng, luồng vẫn tới `xong`
                logger.exception("so_tay section crashed")
                return {"id": muc["id"], "trang_thai": "loi", "doan": [], "nguon": [], "giay": 0.0}

    viec = [asyncio.create_task(mot(m)) for m in dan_y]
    loi = 0
    try:
        for xong in asyncio.as_completed(viec):
            ket_qua = await xong
            loi += ket_qua["trang_thai"] == "loi"
            yield sse_event("muc", ket_qua)
    finally:
        for v in viec:  # trình duyệt đóng luồng giữa chừng ⇒ không để lời gọi model chạy tiếp vô ích
            if not v.done():
                v.cancel()
        with anyio.CancelScope(shield=True):
            await asyncio.gather(*viec, return_exceptions=True)
    giay = round(time.perf_counter() - started, 1)
    logger.info("so_tay done %s", json.dumps({
        "sections": len(dan_y),
        "failed": loi,
        "seconds": giay,
        "llm_calls": dem["goi_model"],
        "input_tokens": dem.get("input_tokens", 0),
        "output_tokens": dem.get("output_tokens", 0),
        "cached_tokens": dem.get("cached_tokens", 0),
        "usd": round(dem.get("usd", 0.0), 6),
        "dropped": {k: v for k, v in dem.items() if k.startswith("bo_") and v},
    }, ensure_ascii=False))
    yield sse_event("xong", {"giay": giay, "so_muc": len(dan_y), "so_muc_loi": loi, "so_loi_goi_model": dem["goi_model"],
                             "y_bi_bo": {k[3:]: v for k, v in dem.items() if k.startswith("bo_")}, "so_dong_tro_an_toan": dem.get("tro_an_toan", 0)})


@router.post("/api/so_tay")
async def so_tay(request: Request, rev: str | None = Query(default=None, max_length=64)):
    state = request.app.state
    flags = _flags(state)
    if not getattr(flags, "so_tay", False):
        return error_response(404, "not_found", "Tính năng này chưa bật.")
    store = getattr(state, "conversations", None)
    cid = request.cookies.get(CONVERSATION_COOKIE)
    if store is None:
        luu, rev_hien_tai = None, None
    elif hasattr(store, "lay_lich_va_rev"):
        luu, rev_hien_tai = store.lay_lich_va_rev(cid)
    else:
        luu = store.lay_lich(cid)
        rev_hien_tai = store.lay_lich_rev(cid) if hasattr(store, "lay_lich_rev") else None
    if luu is None:
        return error_response(409, "khong_co_lich", CAU_KHONG_CO_LICH)
    loi_rev = kiem_tra_rev(store, cid, rev, hien_hanh=rev_hien_tai)
    if loi_rev is not None:
        return loi_rev
    chua_san = _retrieval_not_ready(state, None)
    if chua_san is not None:
        return chua_san
    generator = _ready_generator(state)
    if generator is None:
        return error_response(503, "generator_not_ready", "Không thể tạo sổ tay vào lúc này.")
    lich, _ = lich_tu_luu(luu, flags)
    return StreamingResponse(_su_kien(st.dan_y(lich), lich, luu.get("an_toan"), state, flags, generator), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})
