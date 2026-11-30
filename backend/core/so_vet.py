"""Sổ vết debug CÓ NỘI DUNG — chỉ cho máy local (User 15/11/2026: báo lỗi khi thử mà `chat_metrics` không có nội dung ⇒ nhóm phải đoán + tái tạo).

Cờ `assistant.so_vet` (mặc định TẮT; biến môi trường `HUE_SO_VET=true` bật). Bật ⇒ mỗi lượt ghi MỘT dòng JSON vào
`data/debug_trace/<YYYY-MM-DD>.jsonl` (`data/` không vào git): câu hỏi, lịch sử gửi model, tuyến, từng lần tìm kho, ngữ cảnh, từng lần gọi model,
câu trả lời + nguồn, phần web, sửa lịch, lỗi — kèm NGUYÊN dòng số đo `chat_metrics` của lượt (để nối: cùng `git_sha`, `turn_id`, giờ) và in khung
pipeline tiếng Việt ra terminal (hoặc file `HUE_SO_VET_LOG` khi chạy `scripts/bat_he_thong.sh`).
KHÔNG ghi cookie, IP, khoá. `chat_metrics` giữ nguyên (không nội dung). Bản Docker / công khai: KHÔNG bật (chữ người dùng nằm trên đĩa).
Ghi/in hỏng không được làm hỏng lượt trả lời: mọi lỗi ở đây chỉ thành một dòng cảnh báo."""
import datetime as dt
import json
import logging
import os
from pathlib import Path
import sys

logger = logging.getLogger("chat")
THU_MUC = Path(__file__).resolve().parents[2] / "data" / "debug_trace"
TOP_TIM = 10  # số kết quả mỗi lần tìm được ghi (= số đoạn tối đa vào ngữ cảnh)


def _diem_thanh_phan(retrieval_trace) -> dict[str, dict[str, float]]:
    """Đọc điểm dense / bm25 / rrf từ `RetrievalTrace.stages` theo `chunk_id` (nhẹ, không ném lỗi)."""
    stages = getattr(retrieval_trace, "stages", None)
    if not isinstance(stages, dict):
        return {}
    ra: dict[str, dict[str, float]] = {}
    for k in ("dense", "bm25", "sparse", "rrf"):
        entries = stages.get(k)
        if not isinstance(entries, list):
            continue
        for item in entries:
            if isinstance(item, dict) and item.get("chunk_id") and item.get("score") is not None:
                ra.setdefault(item["chunk_id"], {})[k] = round(float(item["score"]), 4)
    return ra


def vet_tim(
    queries: list[str],
    by: str,
    documents,
    packed,
    *,
    retrieval_trace=None,
    search_ms: float | None = None,
    dense_ms: float | None = None,
) -> dict:
    """Một lần tìm kho (lõi gọi ở `search_into_trace`; chỉ giữ trong RAM của lượt): câu tìm, top kết quả (mã đoạn, file, điểm), đoạn vào ngữ cảnh."""
    try:  # gọi trong `finally` của lần tìm, cả khi cờ tắt ⇒ không bao giờ được ném (lỗi ở đây sẽ đè lỗi gốc của lần tìm — review B M-1)
        thanh_phan = _diem_thanh_phan(retrieval_trace)
        ket_qua = []
        for d in (documents or [])[:TOP_TIM]:
            item = {
                "chunk_id": d.id,
                "source": d.metadata.get("source"),
                "title": d.metadata.get("title"),
                "diem": round(float(d.score), 4),
            }
            if d.id in thanh_phan:
                item.update(thanh_phan[d.id])
            ket_qua.append(item)
        out: dict = {
            "cau": list(queries),
            "by": by,
            "ket_qua": ket_qua,
            "vao_ngu_canh": None if packed is None else list(packed.document_ids),
        }
        if search_ms is not None:
            out["search_ms"] = search_ms
        if dense_ms is not None:
            out["dense_ms"] = dense_ms
        timings = getattr(retrieval_trace, "timings_ms", None)
        if isinstance(timings, dict):
            for k in ("treatment_ms", "rrf_ms"):
                if timings.get(k) is not None:
                    out[k] = round(float(timings[k]), 1)
        return out
    except Exception as exc:
        return {"cau": list(queries), "by": by, "loi": type(exc).__name__}


def ban_ghi(duong: str, metrics: dict, trace=None, cau_go: str | None = None, cau_model: str | None = None, them: dict | None = None) -> dict:
    """Bản ghi của một lượt. `trace` = `AnswerTrace` (đọc bằng `getattr` ⇒ module này không phụ thuộc lõi); `them` = phần riêng của route (ảnh)."""
    ra = {"gio": dt.datetime.now().isoformat(timespec="seconds"), "duong": duong, "cau_go": cau_go, "cau_gui_model": cau_model,
          "so_do": {k: v for k, v in metrics.items()}}
    if trace is not None:
        lay = lambda ten, mac_dinh=None: getattr(trace, ten, mac_dinh)  # noqa: E731
        vet = lay("vet", {}) or {}
        ra.update(
            lich_su=[list(cap) for cap in lay("history", ())],
            tuyen={"route": lay("route"), "loi": lay("route_error"), "khan_cap_boi": lay("emergency_by"),
                   "cau_tim_dinh_tuyen": lay("cau_tim"), "routing_ms": lay("routing_ms")},
            tim_kho=vet.get("tim", []),
            cau_tim_model=list(lay("model_queries", [])),
            ngu_canh=list(lay("context_parts", [])),
            the_noi=list(lay("the_noi", [])),  # công tắc `the_noi`: tên các nơi được gắn thẻ trong lượt (chữ thẻ nằm trong `ngu_canh`)
            cong_cu=list(lay("tools", [])),
            cong_cu_chi_tiet=list(vet.get("tools", [])),
            goi_model=list(lay("llm_calls", [])),
            goi_model_chi_tiet=list(vet.get("llm_calls", [])),
            tra_loi={"chu": lay("answer"), "ket_qua_co_dinh": lay("fixed_outcome"), "ghi_chu": lay("notice"),
                     "nguon_trich": None if lay("cited") is None else [{"id": s.id, "title": s.title, "source": s.source,
                                                                         "heading_path": list(s.heading_path)} for s in lay("cited")],
                     "loi_trich_dan": None if lay("citation_error") is None else str(lay("citation_error"))[:500],
                     "nhieu_y": lay("nhieu_y"), "chi_y_thieu": lay("chi_y_thieu"), "hoi_lai": lay("clarify")},
            web=None if lay("web") is None else {**lay("web"), **(vet.get("web") or {})},
            sua_lich=None if lay("sua") is None and "sua" not in vet else {"so_dem": lay("sua"), **(vet.get("sua") or {})},
            lich={"bieu_mau": lay("bieu_mau"), "truong": lay("truong"), "buoc": lay("buoc_lich"), "kiem": lay("lich_kiem"),
                  "khung": (lay("lich") or {}).get("khung"), "v2_loi_khung": (lay("lich_v2") or {}).get("loi_khung"),
                  "v2_so_cau_du_phong": (lay("lich_v2") or {}).get("so_cau_du_phong"),
                  "v2_cau_bi_loai": (lay("lich_v2") or {}).get("cau_bi_loai"),  # nguyên văn câu model viết bị `kiem_cau` loại + mã lỗi
                  # lịch bản 2 giữ khung ở `trace.lich_v2` (điểm nào ngày / buổi nào — thứ cần khi "lịch xếp lạ"); khoá của `mua` là ngày ⇒ đổi ra chữ
                  "v2_khung": (lay("lich_v2") or {}).get("khung"), "v2_ngay_di": (lay("lich_v2") or {}).get("ngay_di"),
                  "v2_mua": {str(k): v for k, v in ((lay("lich_v2") or {}).get("mua") or {}).items()} or None} if lay("lich") or lay("lich_v2") or lay("bieu_mau") else None,
            thoi_tiet=lay("thoi_tiet"),
            loi=vet.get("loi") or (None if lay("tool_error") is None else repr(lay("tool_error"))[:500]),
        )
    if them:
        ra.update(them)
    return ra


def _fmt_ms(v) -> str:
    return "-" if v is None else f"{float(v):.1f} ms"


def _fmt_usd(v) -> str:
    return "-" if v is None else f"${float(v):.6f}"


def _fmt_tok(call: dict) -> str:
    in_t = call.get("input_tokens")
    cached = call.get("cached_tokens")
    out_t = call.get("output_tokens")
    reas = call.get("reasoning_tokens")
    in_s = f"{in_t}" if cached in (None, 0) else f"{in_t} (cached={cached})"
    out_s = f"{out_t}" if reas in (None, 0) else f"{out_t} (reas={reas})"
    return f"in={in_s} | out={out_s} | usd={_fmt_usd(call.get('usd'))}"


def _cat_hien(text: object, max_len: int = 500) -> str:
    s = " ".join(str(text or "").split())
    return s if len(s) <= max_len else s[: max_len - 1] + "…"


def dinh_dang_terminal(rec: dict) -> str:
    """Định dạng bản ghi thành khung log tiếng Việt gọn, dễ đọc cho terminal backend local."""
    try:
        so_do = rec.get("so_do") or {}
        duong = rec.get("duong") or "-"
        gio = rec.get("gio") or "-"
        outcome = so_do.get("outcome") or "-"
        turn_id = so_do.get("turn_id") or "-"
        lines = [
            "=" * 84,
            f"[HUE_RAG PIPELINE] {gio} | duong={duong} | turn={turn_id} | outcome={outcome}",
            "-" * 84,
        ]
        if duong == "anh":
            anh = rec.get("anh") or {}
            lines.append(f"  Ảnh gợi ý: {anh.get('ten_goi_y') or []}")
            for idx, call in enumerate(anh.get("goi_model") or (), start=1):
                lines.append(f"  LLM #{idx}: {_fmt_ms(call.get('ms'))} | {_fmt_tok(call)}")
            lines.append(
                f"  Tổng kết: {_fmt_ms(so_do.get('ms_tong'))} | in={so_do.get('input_tokens')} "
                f"(cached={so_do.get('cached_tokens')}) | out={so_do.get('output_tokens')} "
                f"(reas={so_do.get('reasoning_tokens')}) | usd={_fmt_usd(so_do.get('usd'))}"
            )
            lines.append("=" * 84)
            return "\n".join(lines)

        # 1. Câu hỏi & định tuyến
        tuyen = rec.get("tuyen") or {}
        lines.append("1. CÂU HỎI & ĐỊNH TUYẾN")
        lines.append(f"   Câu hỏi        : {rec.get('cau_go') or '-'}")
        if rec.get("cau_gui_model") and rec.get("cau_gui_model") != rec.get("cau_go"):
            lines.append(f"   Câu gửi model  : {rec.get('cau_gui_model')}")
        lich_su = rec.get("lich_su") or []
        if lich_su:
            lines.append(f"   Lịch sử        : {len(lich_su)} lượt trước")
        routing_ms = tuyen.get("routing_ms") if tuyen.get("routing_ms") is not None else so_do.get("routing_ms")
        route_parts = [f"route={tuyen.get('route') or so_do.get('route') or '-'}", f"routing_ms={_fmt_ms(routing_ms)}"]
        if tuyen.get("cau_tim_dinh_tuyen") is not None:
            route_parts.append(f"cau_tim={tuyen.get('cau_tim_dinh_tuyen')}")
        if tuyen.get("khan_cap_boi"):
            route_parts.append(f"khan_cap_boi={tuyen.get('khan_cap_boi')}")
        if tuyen.get("loi"):
            route_parts.append(f"loi={tuyen.get('loi')}")
        lines.append(f"   Định tuyến     : {' | '.join(route_parts)}")

        model_calls = rec.get("goi_model_chi_tiet") or rec.get("goi_model") or []
        router_calls = [c for c in model_calls if c.get("route") == "router"]
        if router_calls:
            for idx, rc in enumerate(router_calls, start=1):
                lines.append(f"   Token định tuyến #{idx}: {_fmt_tok(rc)}")

        # 2. Truy xuất (retrieval)
        tim_list = rec.get("tim_kho") or []
        lines.append(f"2. TRUY XUẤT ({len(tim_list)} lần tìm)")
        if not tim_list:
            lines.append("   (không chạy truy xuất kho)")
        for idx, tim in enumerate(tim_list, start=1):
            t_parts = [f"by={tim.get('by') or '-'}"]
            if tim.get("search_ms") is not None:
                t_parts.append(f"search_ms={_fmt_ms(tim.get('search_ms'))}")
            if tim.get("dense_ms") is not None:
                t_parts.append(f"dense_ms={_fmt_ms(tim.get('dense_ms'))}")
            if tim.get("treatment_ms") is not None:
                t_parts.append(f"bm25_ms={_fmt_ms(tim.get('treatment_ms'))}")
            if tim.get("rrf_ms") is not None:
                t_parts.append(f"rrf_ms={_fmt_ms(tim.get('rrf_ms'))}")
            lines.append(f"   Lần #{idx} [{' | '.join(t_parts)}]")
            lines.append(f"     Câu tìm: {tim.get('cau') or []}")
            if tim.get("loi"):
                lines.append(f"     Lỗi tìm: {tim.get('loi')}")
                continue
            vao_ctx = list(tim.get("vao_ngu_canh") or ())
            vao_set = set(vao_ctx)
            kq = tim.get("ket_qua") or []
            lines.append(f"     Top đoạn trả về ({len(kq)} đoạn):")
            for rank, ch in enumerate(kq, start=1):
                cid = ch.get("chunk_id") or "-"
                mark = "✓ context" if cid in vao_set else "  lọc bỏ "
                title = ch.get("title") or ch.get("source") or "-"
                sc_parts = [f"diem={ch.get('diem')}"]
                for k in ("dense", "bm25", "sparse", "rrf"):
                    if ch.get(k) is not None:
                        sc_parts.append(f"{k}={ch.get(k)}")
                lines.append(f"       #{rank} [{mark}] {cid} | {title} | {', '.join(sc_parts)}")
            lines.append(f"     Đã chọn vào context LLM ({len(vao_ctx)} đoạn): {', '.join(vao_ctx) if vao_ctx else '(không có)'}")

        # 3. Các vòng gọi LLM
        lines.append(f"3. CÁC VÒNG GỌI LLM ({len(model_calls)} vòng)")
        if not model_calls:
            lines.append("   (không gọi LLM)")
        for idx, c in enumerate(model_calls, start=1):
            head = [c.get("route") or "-"]
            if c.get("agent"):
                head.append(c["agent"])
            if c.get("model"):
                head.append(c["model"])
            lines.append(f"   Vòng #{idx} [{' | '.join(head)}] {_fmt_ms(c.get('ms'))} | {_fmt_tok(c)}")
            dv = c.get("dau_vao")
            if isinstance(dv, dict) and dv:
                tt_str = " ; ".join(dv.get("tom_tat") or ())
                lines.append(f"     Đầu vào : sys={dv.get('system_chars', 0)} chars, {dv.get('n_items', 0)} items | {_cat_hien(tt_str, 260)}")
            dr = c.get("dau_ra")
            if isinstance(dr, list) and dr:
                out_parts = []
                for o in dr:
                    if o.get("type") == "function_call":
                        out_parts.append(f"[tool_call] {o.get('name')}({o.get('arguments', '')})")
                    elif o.get("type") == "message":
                        out_parts.append(f"[message] {o.get('text', '')}")
                    else:
                        out_parts.append(f"[{o.get('type')}]")
                lines.append(f"     Đầu ra  : {_cat_hien(' ; '.join(out_parts), 360)}")
            elif c.get("kind") is not None:
                lines.append(f"     Đầu ra  : kind={c.get('kind')}")

        # 4. Công cụ đã chạy
        tool_calls = rec.get("cong_cu_chi_tiet") or rec.get("cong_cu") or []
        lines.append(f"4. CÔNG CỤ ĐÃ CHẠY ({len(tool_calls)} lần)")
        if not tool_calls:
            lines.append("   (không chạy công cụ)")
        for idx, t in enumerate(tool_calls, start=1):
            ten = t.get("name") or "-"
            ms_s = _fmt_ms(t.get("ms"))
            if "tham_so" in t or "ket_qua" in t:
                ts_s = json.dumps(t.get("tham_so"), ensure_ascii=False, default=str) if t.get("tham_so") else "{}"
                kq_s = t.get("ket_qua") or "-"
                lines.append(f"   #{idx} {ten} | {ms_s} | tham_so={_cat_hien(ts_s, 180)} | ket_qua={_cat_hien(kq_s, 180)}")
            else:
                extra = {k: v for k, v in t.items() if k not in ("name", "ms")}
                lines.append(f"   #{idx} {ten} | {ms_s} | {json.dumps(extra, ensure_ascii=False, default=str)}")
        if rec.get("the_noi"):
            lines.append(f"   Thẻ nơi gắn thêm: {rec.get('the_noi')}")
        if rec.get("web"):
            w = rec["web"]
            lines.append(
                f"   Tra web: cau={w.get('cau_gui_tra_web')!r} | outcome={w.get('outcome')} | "
                f"n_ket_qua={w.get('n_ket_qua')} | n_ma={w.get('n_ma')} | kiem={w.get('kiem')}"
            )

        # 5. Kiểm trích dẫn & phản hồi cuối + tổng kết
        tra_loi = rec.get("tra_loi") or {}
        lines.append("5. KIỂM TRÍCH DẪN & PHẢN HỒI CUỐI")
        loi_td = tra_loi.get("loi_trich_dan") or so_do.get("loi_kiem")
        nguon_trich = tra_loi.get("nguon_trich")
        if loi_td:
            lines.append(f"   Kiểm trích dẫn : LỖI ({loi_td})")
        elif tra_loi.get("ket_qua_co_dinh"):
            lines.append(f"   Kiểm trích dẫn : BỎ QUA (ket_qua_co_dinh={tra_loi.get('ket_qua_co_dinh')})")
        else:
            n_src = len(nguon_trich) if nguon_trich is not None else 0
            lines.append(f"   Kiểm trích dẫn : ĐẠT ({n_src} nguồn trích)")
        if nguon_trich:
            src_s = " | ".join(f"[{s.get('id')}] {s.get('title')} ({s.get('source')})" for s in nguon_trich)
            lines.append(f"   Nguồn trích    : {_cat_hien(src_s, 360)}")
        if tra_loi.get("hoi_lai"):
            lines.append(f"   Hỏi lại        : {tra_loi.get('hoi_lai')}")
        if tra_loi.get("ghi_chu"):
            lines.append(f"   Ghi chú        : {_cat_hien(tra_loi.get('ghi_chu'), 220)}")
        if rec.get("loi"):
            lines.append(f"   Lỗi lượt       : {rec.get('loi')}")
        lines.append(f"   Phản hồi       : {_cat_hien(tra_loi.get('chu') or '', 600)}")

        # Tổng kết thời gian, token, USD
        in_tot = so_do.get("input_tokens")
        cached_tot = so_do.get("cached_tokens")
        out_tot = so_do.get("output_tokens")
        reas_tot = so_do.get("reasoning_tokens")
        usd_tot = so_do.get("usd")
        if in_tot is None and model_calls:
            vals = [c.get("input_tokens") for c in model_calls if c.get("input_tokens") is not None]
            in_tot = sum(vals) if vals else None
        if cached_tot is None and model_calls:
            vals = [c.get("cached_tokens") for c in model_calls if c.get("cached_tokens") is not None]
            cached_tot = sum(vals) if vals else None
        if out_tot is None and model_calls:
            vals = [c.get("output_tokens") for c in model_calls if c.get("output_tokens") is not None]
            out_tot = sum(vals) if vals else None
        if reas_tot is None and model_calls:
            vals = [c.get("reasoning_tokens") for c in model_calls if c.get("reasoning_tokens") is not None]
            reas_tot = sum(vals) if vals else None
        if usd_tot is None and model_calls:
            vals = [c.get("usd") for c in model_calls if c.get("usd") is not None]
            usd_tot = sum(vals) if vals else None

        sub_ms = []
        for lbl, key in (("search", "search_ms"), ("ctx", "context_ms"), ("gen", "generation_ms"), ("cit", "citation_ms")):
            if so_do.get(key) is not None:
                sub_ms.append(f"{lbl}={_fmt_ms(so_do.get(key))}")
        sub_s = f" ({' | '.join(sub_ms)})" if sub_ms else ""
        lines.append(
            f"   Tổng kết       : total={_fmt_ms(so_do.get('total_ms'))}{sub_s} | "
            f"token: in={in_tot} (cached={cached_tot}), out={out_tot} (reas={reas_tot}) | usd={_fmt_usd(usd_tot)}"
        )
        lines.append("=" * 84)
        return "\n".join(lines)
    except Exception as exc:
        return f"[HUE_RAG PIPELINE] (format failed: {type(exc).__name__})"


def _xuat_terminal(rec: dict) -> None:
    """In khung pipeline ra file `HUE_SO_VET_LOG` (hoặc stdout khi chạy trực tiếp) — lỗi không bao giờ làm hỏng lượt trả lời."""
    try:
        khung = dinh_dang_terminal(rec)
        log_path = os.getenv("HUE_SO_VET_LOG", "").strip()
        if log_path:
            p = Path(log_path)
            p.parent.mkdir(parents=True, exist_ok=True)
            with open(p, "a", encoding="utf-8") as f:
                f.write(khung + "\n")
        elif os.getenv("HUE_SO_VET_TERMINAL", "").strip().lower() in ("1", "true") or sys.stdout.isatty():
            print(khung, flush=True)
    except Exception as exc:
        logger.warning("so_vet terminal failed: %s", type(exc).__name__)


def ghi(bat: bool, duong: str, metrics: dict, trace=None, cau_go: str | None = None, cau_model: str | None = None, them: dict | None = None,
        thu_muc: Path = THU_MUC) -> None:
    try:
        if not bat:
            return
        rec = ban_ghi(duong, metrics, trace, cau_go, cau_model, them)
        dong = json.dumps(rec, ensure_ascii=False, default=str)
        thu_muc.mkdir(parents=True, exist_ok=True)
        with open(thu_muc / f"{dt.date.today().isoformat()}.jsonl", "a", encoding="utf-8") as f:
            f.write(dong + "\n")
    except Exception as exc:  # sổ vết là công cụ debug — không bao giờ làm hỏng lượt trả lời
        logger.warning("so_vet failed: %s", type(exc).__name__)
        return
    _xuat_terminal(rec)
