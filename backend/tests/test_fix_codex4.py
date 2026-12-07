"""Kiểm khóa 4 bản vá sau đánh giá độc lập Codex 07/12/2026:
1. QA02-P1-01: `dong_neu_mua` tôn trọng `lon_tuoi`/`tre_em` (`bac_thang == "nhieu"`), ngày mở cửa & nhãn `ca_hai`.
2. QA02-P1-02: `theKhachSan.js` đồng bộ thẻ lưu trú với các cơ sở trợ lý thật sự nhắc trong câu trả lời.
3. QA02-P1-03: `la_bo_sung_nhap_lap_lich` + `thu_lap_lich_tu_do` giữ nhánh nháp khi câu bổ sung dài (> 48 ký tự).
4. UX05: `laBaiCuThe` trong `frontend/src/chat.jsx` loại nguồn công cụ không có `bai_id`.
"""
import asyncio
import json
import shutil
import subprocess
from pathlib import Path
from types import SimpleNamespace

from llm import planning_service as ps
from llm.assistant_parts.flags import AssistantFlags
from llm.assistant_parts.planning_flow import co_the_thu_lap_lich, thu_lap_lich_tu_do
from llm.assistant_parts.trace import AnswerTrace
from llm.freeform_planning import LapLichTuDoOutput, la_bo_sung_nhap_lap_lich

REPO_ROOT = Path(__file__).resolve().parents[2]
NODE = shutil.which("node")


def _bang_gia(diem: list[dict]):
    return SimpleNamespace(diem=diem, theo_id={d["id"]: d for d in diem})


def test_qa02_p1_01_dong_neu_mua_loc_bac_thang_va_nhan_ca_hai():
    diem = [
        {
            "id": "lang_thieu_tri", "ten": "Lăng Thiệu Trị", "cum": "lang",
            "trong_nha": "ngoai_troi", "buoi": ["sang"], "bac_thang": "it",
        },
        {
            "id": "lang_khai_dinh", "ten": "Lăng Khải Định", "cum": "lang",
            "trong_nha": "ca_hai", "buoi": ["sang"], "bac_thang": "nhieu",
        },
        {
            "id": "lang_tu_duc", "ten": "Lăng Tự Đức", "cum": "lang",
            "trong_nha": "ca_hai", "buoi": ["sang"], "bac_thang": "vua",
        },
    ]
    bang = _bang_gia(diem)
    ng = {"ngay": 3, "buoi": {"sang": ["lang_thieu_tri"], "chieu": [], "toi": []}}
    khung_cao_tuoi = {
        "tham_so": {"lon_tuoi": True, "tre_em": 0},
        "ngay_thang": ["2026-12-08", "2026-12-09", "2026-12-10"],
        "ngay": [ng],
    }

    cau = ps.dong_neu_mua(bang, khung_cao_tuoi, ng)
    assert "Lăng Khải Định" not in cau
    assert "Lăng Tự Đức (có phần trong nhà)" in cau


def test_qa02_p1_01_dong_neu_mua_uu_tien_trong_nha_va_tranh_ngay_dong_cua():
    diem = [
        {
            "id": "ngoai", "ten": "Điểm Ngoài Trời", "cum": "c1",
            "trong_nha": "ngoai_troi", "buoi": ["sang"], "bac_thang": "it",
        },
        {
            "id": "dong_t2", "ten": "Bảo Tàng Đóng Thứ Hai", "cum": "c1",
            "trong_nha": "trong_nha", "buoi": ["sang"], "bac_thang": "it",
            "dong_cua_thu": [0],
        },
        {
            "id": "mo_t2", "ten": "Nhà Hát Mở Cửa", "cum": "c1",
            "trong_nha": "trong_nha", "buoi": ["sang"], "bac_thang": "it",
        },
    ]
    bang = _bang_gia(diem)
    ng = {"ngay": 1, "buoi": {"sang": ["ngoai"], "chieu": [], "toi": []}}
    # 2026-12-14 là thứ Hai (weekday 0, isoweekday 1)
    khung = {
        "tham_so": {"lon_tuoi": False, "tre_em": 0},
        "ngay_thang": ["2026-12-14"],
        "ngay": [ng],
    }

    cau = ps.dong_neu_mua(bang, khung, ng)
    assert "Bảo Tàng Đóng Thứ Hai" not in cau
    assert "Nhà Hát Mở Cửa (trong nhà)" in cau


def test_qa02_p1_02_the_khach_san_dong_bo_voi_loi_khuyen():
    assert NODE is not None
    luu_tru = {
        "co_so": [
            {"ten": "Khách sạn Thành Nội", "xep_hang": "2 sao"},
            {"ten": "Khách sạn Thành Lợi", "xep_hang": "2 sao"},
            {"ten": "Khách sạn Silk Path Grand Huế", "xep_hang": "5 sao"},
            {"ten": "Khách sạn TTC Imperial", "xep_hang": "5 sao"},
        ]
    }
    js_uri = (REPO_ROOT / "frontend/src/theKhachSan.js").as_uri()
    js = (
        f"import {{ theKhachSan }} from '{js_uri}';\n"
        f"const lt = {json.dumps(luu_tru, ensure_ascii=False)};\n"
        "const tKhuyen = { phase: 'done', outcome: 'success', "
        "text: 'Tầm 500k–1tr bạn xem Khách sạn Thành Nội và Khách sạn Thành Lợi nhé.', luuTru: lt };\n"
        "const tChung = { phase: 'done', outcome: 'success', "
        "text: 'Bạn có thể xem danh sách bên dưới.', luuTru: lt };\n"
        "console.log(JSON.stringify({ "
        "khuyen: theKhachSan(tKhuyen, []).map(x => x.ten), "
        "chung: theKhachSan(tChung, []).map(x => x.ten) }));\n"
    )
    res = subprocess.run([NODE, "--input-type=module", "-e", js], capture_output=True, text=True, check=True)
    out = json.loads(res.stdout.strip())
    assert out["khuyen"] == ["Khách sạn Thành Nội", "Khách sạn Thành Lợi"]
    assert len(out["chung"]) == 4


def test_qa02_p1_03_bo_sung_nhap_dai_sau_thieu_ngay():
    assert la_bo_sung_nhap_lap_lich("2 ngày cho 2 người lớn, thích di tích và ẩm thực, đi nhẹ nhàng") is True
    assert la_bo_sung_nhap_lap_lich("Đại Nội mở cửa mấy giờ?") is False
    assert la_bo_sung_nhap_lap_lich("Đi Đà Nẵng 2 ngày thì đi đâu?") is False

    flags = AssistantFlags(
        lich_trinh_bieu_mau=True,
        bang_lich=SimpleNamespace(),
        len_ke_hoach_v2=True,
        bang_lich_v2=SimpleNamespace(loai_hien=("di_tich", "am_thuc")),
        lap_lich_tu_do=True,
    )
    q = "2 ngày cho 2 người lớn, thích di tích và ẩm thực, đi nhẹ nhàng"
    trace = AnswerTrace()
    trace.nhap_lap_lich_truoc = {"buoc": "thieu_ngay", "cau_goc": "Lên lịch đi Huế giúp mình với"}
    assert co_the_thu_lap_lich(q, trace, flags) is True

    captured = {}

    class _FakeGen:
        async def trich_lap_lich_tu_do(self, cau, today=None, call_log=None):
            captured["q"] = cau
            return LapLichTuDoOutput(
                intent="tao_lich",
                so_ngay="2",
                nguoi_lon=2,
                so_thich=["di_tich", "am_thuc"],
                kieu_di="nhe_nhang",
            )

    ok = asyncio.run(thu_lap_lich_tu_do(q, _FakeGen(), trace, flags))
    assert ok is True
    assert trace.lap_lich_nhap is not None
    assert trace.lap_lich_nhap["truong"]["so_ngay"] == "2"
    assert "Lên lịch đi Huế giúp mình với" in captured["q"]
    assert "Bổ sung:" in captured["q"]

    # Lượt 2 là câu lập lịch độc lập mới ⇒ không ghép ràng buộc cũ của `cau_goc`
    captured.clear()
    trace2 = AnswerTrace()
    trace2.nhap_lap_lich_truoc = {"buoc": "thieu_ngay", "cau_goc": "Lên lịch đi Huế cho gia đình có ông bà"}
    q_moi = "Tạo lịch đi Huế 2 ngày cho cặp đôi khám phá nhiều"
    ok2 = asyncio.run(thu_lap_lich_tu_do(q_moi, _FakeGen(), trace2, flags))
    assert ok2 is True
    assert captured["q"] == q_moi


def test_ux05_chat_jsx_la_bai_cu_the_chan_nguon_khong_co_bai_id():
    src = (REPO_ROOT / "frontend/src/chat.jsx").read_text(encoding="utf-8")
    assert 'if (typeof src.bai_id !== "string" || !src.bai_id) return false;' in src
