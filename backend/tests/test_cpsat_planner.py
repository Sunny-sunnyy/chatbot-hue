"""Kiểm thử $0 cho `B1-Lite` (OSRM + hoán vị nội ngày `4!`) và `B1-Full` (`OR-Tools CP-SAT` + `MUS`)."""
from __future__ import annotations

import asyncio
import builtins
import copy
import datetime as dt
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
from llm import distances as kc
from llm import itinerary_v2 as lt2
from llm import planning_service as ps
from llm import schedule_edit as sl
from llm.assistant import AnswerTrace, AssistantFlags

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
LT_DIR = DATA_DIR / "phase_9" / "lich_trinh"


def _load_real_tables():
    bang = lt2.nap_bang_v2(LT_DIR / "diem_v17.json")
    bkc = kc.nap_bang(LT_DIR / "khoang_cach_v1.json", LT_DIR / "diem_v17.json", LT_DIR / "diem_toa_do_v12.json")
    phut = lt2.bu_phut_khu(bang, kc.bang_phut(bkc))
    return bang, bkc, phut


@pytest.fixture(scope="module")
def bang_that():
    return _load_real_tables()


@pytest.fixture
def phut_khu_tam(bang_that):
    _, _, phut = bang_that
    cu = lt2.PHUT_KHU
    lt2.dat_phut_khu(phut)
    yield phut
    lt2.dat_phut_khu(cu)


def _tong_km(bkc: kc.BangKhoangCach, khung: dict) -> float:
    tot = 0.0
    for ng in khung["ngay"]:
        seq = ng["buoi"]["sang"] + ng["buoi"]["chieu"]
        for a, b in zip(seq, seq[1:]):
            entry = bkc.cap.get(f"{a}|{b}") or bkc.cap.get(f"{b}|{a}")
            if entry:
                tot += float(entry["km"])
    return tot


def test_phut_di_thuc_osrm_haversine_and_fallback(bang_that):
    """OSRM giữ chiều đi thật (`bach_ma -> deo_hai_van = 135p`), dự phòng Haversine khi có tọa độ, rồi cụm."""
    bang, _, phut = bang_that
    by_id = bang.theo_id
    # `phut_di` gốc vẫn giữ hằng 15/30 để không phá `greedy_v2` và `schedule_edit`.
    assert lt2.phut_di(by_id["bach_ma"], by_id["deo_hai_van"]) == lt2.DI_CUNG_CUM
    assert lt2.phut_di_thuc(by_id["bach_ma"], by_id["deo_hai_van"], phut_bang=phut) == 135
    assert lt2.phut_di_thuc(by_id["dai_noi"], by_id["dai_noi"], phut_bang=phut) == 0

    # Haversine kích hoạt khi cặp thiếu trong bảng OSRM nhưng truyền tọa độ (ví dụ `kg_le_ba_dang`).
    raw_without_bu = {k: v for k, v in phut.items() if "kg_le_ba_dang" not in k}
    coords = {"kg_le_ba_dang": (16.415, 107.560), "lang_tu_duc": (16.4335, 107.5651)}
    h_min = lt2.phut_di_thuc(by_id["kg_le_ba_dang"], by_id["lang_tu_duc"], phut_bang=raw_without_bu, toa_do=coords)
    assert h_min is not None and h_min % 5 == 0 and h_min >= 5

    # Khi thiếu cả OSRM lẫn tọa độ, trả về `phut_di` nếu `bu_cum=True`, `None` nếu `bu_cum=False`.
    assert lt2.phut_di_thuc(by_id["kg_le_ba_dang"], by_id["lang_tu_duc"], phut_bang={}) == lt2.DI_CUNG_CUM
    assert lt2.phut_di_thuc(by_id["kg_le_ba_dang"], by_id["lang_tu_duc"], phut_bang={}, bu_cum=False) is None
    # Không biến giá trị 0 phút tường minh thành mặc định.
    assert lt2.phut_di_thuc(by_id["dai_noi"], by_id["kinh_thanh"], phut_bang={"dai_noi|kinh_thanh": 0}) == 0


def test_la_qua_song_huong(bang_that):
    by_id = bang_that[0].theo_id
    assert lt2.la_qua_song(by_id["dai_noi"], by_id["quoc_hoc"]) is True
    assert lt2.la_qua_song(by_id["chua_thien_mu"], by_id["lang_tu_duc"]) is True
    assert lt2.la_qua_song(by_id["dai_noi"], by_id["chua_thien_mu"]) is False
    assert lt2.la_qua_song(by_id["quoc_hoc"], by_id["lang_tu_duc"]) is False
    assert lt2.la_qua_song(by_id["dai_noi"], by_id["kinh_thanh"]) is False


def test_b1_lite_removes_intraday_zigzag_and_respects_locks(bang_that, phut_khu_tam):
    """`B1-Lite` cắt đi vòng nội ngày trên ví dụ 5 ngày `kham_pha` và giữ nguyên ngày khóa/điểm ghim."""
    bang, bkc, phut = bang_that
    by_id = bang.theo_id
    ts = lt2.ThamSoV2(5, kieu_di="kham_pha", so_thich=("di_tich", "thien_nhien"))
    g = lt2.xep_v2(bang, ts)
    b1 = lt2.plan_itinerary(bang, ts, engine="b1_lite", phut_bang=phut)
    assert lt2.kiem_khung_v2(bang, b1) == []
    assert set(lt2.diem_ban_ngay(b1)) == set(lt2.diem_ban_ngay(g))
    assert _tong_km(bkc, b1) < _tong_km(bkc, g)
    assert b1["planner_meta"]["engine_used"] == "b1_lite"
    assert b1["planner_meta"]["days_reordered"] >= 1

    # Ngày 4 mẫu Thủy Xuân bị đi vòng khi chưa đảo: Tự Đức -> Vọng Cảnh -> Khải Định -> Đồng Khánh.
    zigzag = ["lang_tu_duc", "doi_vong_canh", "lang_khai_dinh", "lang_dong_khanh"]
    kq = lt2.toi_uu_thu_tu_ngay(by_id, zigzag, kieu="kham_pha", han_che=False, phut_bang=phut)
    assert kq is not None
    seq = kq[0] + kq[1]
    assert set(seq) == set(zigzag)
    km_new = sum(bkc.cap[f"{a}|{b}"]["km"] for a, b in zip(seq, seq[1:]))
    km_old = sum(bkc.cap[f"{a}|{b}"]["km"] for a, b in zip(zigzag, zigzag[1:]))
    assert km_new < km_old

    # Khóa ngày 1..5 ⇒ không thay đổi bất kỳ ngày nào.
    locked = lt2.plan_itinerary(bang, ts, engine="b1_lite", locked_days={1, 2, 3, 4, 5}, phut_bang=phut)
    assert locked["ngay"] == g["ngay"]
    assert locked["planner_meta"]["days_reordered"] == 0

    # Ghim 2 điểm trong cùng buổi ⇒ giữ nguyên buổi và thứ tự tương đối.
    kq_pin = lt2.toi_uu_thu_tu_ngay(
        by_id,
        zigzag,
        kieu="kham_pha",
        han_che=False,
        giu_sang=("lang_tu_duc", "doi_vong_canh"),
        phut_bang=phut,
    )
    assert kq_pin is not None and tuple(kq_pin[0]) == ("lang_tu_duc", "doi_vong_canh")


@pytest.mark.parametrize("so_ngay", [1, 2, 3, 4, 5, 6, 7])
@pytest.mark.parametrize("kieu", ["nhe_nhang", "can_bang", "kham_pha"])
def test_cpsat_valid_across_days_1_to_7(bang_that, phut_khu_tam, so_ngay, kieu):
    bang, _, phut = bang_that
    ts = lt2.ThamSoV2(so_ngay, kieu_di=kieu, so_thich=("di_tich", "thien_nhien"))
    khung = lt2.plan_itinerary(bang, ts, engine="cpsat", phut_bang=phut, random_seed=42)
    assert lt2.kiem_khung_v2(bang, khung) == []
    assert khung["planner_meta"]["engine_used"] == "cpsat"
    assert khung["planner_meta"]["solver_status"] in ("OPTIMAL", "FEASIBLE")
    assert khung["planner_meta"]["solve_ms"] < 1500.0  # trần solver 150 ms + đệm tránh flaky trên WSL dùng chung
    # `nam_xa` chỉ được xuất hiện từ ngày 2 của chuyến >= 3 ngày.
    by_id = bang.theo_id
    for ng in khung["ngay"]:
        for j in ng["buoi"]["sang"] + ng["buoi"]["chieu"]:
            if by_id[j]["cum"] == lt2.CUM_XA:
                assert so_ngay >= 3 and ng["ngay"] >= 2


def test_cpsat_han_che_and_weekday_seasonal_and_rain(bang_that, phut_khu_tam):
    bang, _, phut = bang_that
    by_id = bang.theo_id
    # Đoàn hạn chế: tuyệt đối không tự xếp `bac_thang == "nhieu"`.
    for kw in ({"tre_em": 1}, {"lon_tuoi": True}):
        k = lt2.plan_itinerary(
            bang, lt2.ThamSoV2(5, **kw, so_thich=("di_tich", "thien_nhien")),
            engine="cpsat", phut_bang=phut,
        )
        assert lt2.kiem_khung_v2(bang, k) == []
        assert all(by_id[j]["bac_thang"] != "nhieu" for j in lt2.diem_v2(k))

    # Thứ Hai (`2026-12-14`): `kg_le_ba_dang` đóng cửa; tháng 12: `thac_nhi_ho` tạm dừng mùa.
    k_date = lt2.plan_itinerary(
        bang, lt2.ThamSoV2(4, kieu_di="kham_pha", so_thich=("thien_nhien", "le_hoi_nghe_thuat")),
        ngay_bat_dau=dt.date(2026, 12, 14), engine="cpsat", phut_bang=phut,
    )
    assert lt2.kiem_khung_v2(bang, k_date) == []
    assert "kg_le_ba_dang" not in (k_date["ngay"][0]["buoi"]["sang"] + k_date["ngay"][0]["buoi"]["chieu"])
    assert "thac_nhi_ho" not in lt2.diem_v2(k_date)

    # Ngày mưa >= 60%: khung vẫn hợp lệ và ưu tiên điểm trong nhà/có phần trong nhà khi có thể.
    d0 = dt.date(2026, 12, 20)
    k_rain = lt2.plan_itinerary(
        bang, lt2.ThamSoV2(1, kieu_di="can_bang", so_thich=("le_hoi_nghe_thuat",)),
        ngay_bat_dau=d0, mua={d0: 90}, engine="cpsat", phut_bang=phut,
    )
    assert lt2.kiem_khung_v2(bang, k_rain) == []
    assert any(by_id[j]["trong_nha"] != "ngoai_troi" for j in lt2.diem_ban_ngay(k_rain))


def test_cpsat_bat_buoc_khong_muon_and_locked_days(bang_that, phut_khu_tam):
    bang, _, phut = bang_that
    ts = lt2.ThamSoV2(3, kieu_di="can_bang", so_thich=("di_tich",))
    k = lt2.plan_itinerary(
        bang, ts, engine="cpsat", bat_buoc=("cung_an_dinh", "chua_thien_mu"),
        khong_muon=("dai_noi", "kinh_thanh"), phut_bang=phut,
    )
    assert lt2.kiem_khung_v2(bang, k) == []
    ids = set(lt2.diem_v2(k))
    assert {"cung_an_dinh", "chua_thien_mu"} <= ids
    assert not ({"dai_noi", "kinh_thanh"} & ids)

    # Khóa ngày 1 từ `khung_cu` khi lập lại với `khong_muon` một điểm ngày 2/3.
    day1_orig = copy.deepcopy(k["ngay"][0]["buoi"])
    k2 = lt2.plan_itinerary(
        bang, ts, engine="cpsat", locked_days={1}, khung_cu=k,
        khong_muon=("dai_noi", "kinh_thanh", "quoc_hoc"), phut_bang=phut,
    )
    assert lt2.kiem_khung_v2(bang, k2) == []
    assert k2["ngay"][0]["buoi"]["sang"] == day1_orig["sang"]
    assert k2["ngay"][0]["buoi"]["chieu"] == day1_orig["chieu"]


def test_cpsat_mus_conflicts_and_valid_fallback(bang_that, phut_khu_tam):
    """Mâu thuẫn ⇒ `INFEASIBLE` + rút `MUS` tiếng Việt chuẩn, fallback luôn qua `kiem_khung_v2` & `dung_lich`."""
    bang, _, phut = bang_that

    def _check_presentable(khung: dict) -> None:
        assert lt2.kiem_khung_v2(bang, khung) == []
        lich = lt2.dung_lich(bang, khung, {i: n for n, i in enumerate(lt2.diem_v2(khung), start=1)})
        assert isinstance(lich["ghi_chu"], list)

    # 1. Vừa `bat_buoc` vừa `khong_muon` cùng điểm.
    k1 = lt2.plan_itinerary(
        bang, lt2.ThamSoV2(2, kieu_di="can_bang"),
        engine="cpsat", bat_buoc=("dai_noi",), khong_muon=("dai_noi",), phut_bang=phut,
    )
    m1 = k1["planner_meta"]
    assert m1["solver_status"] == "INFEASIBLE"
    assert "bat_buoc:dai_noi" in m1["mus_codes"] and "khong_muon:dai_noi" in m1["mus_codes"]
    assert "dai_noi" not in lt2.diem_v2(k1)
    _check_presentable(k1)

    # 2. Quá nhiều điểm `bat_buoc` trong 1 ngày.
    k2 = lt2.plan_itinerary(
        bang, lt2.ThamSoV2(1, kieu_di="nhe_nhang"),
        engine="cpsat", bat_buoc=("dai_noi", "kinh_thanh", "quoc_hoc", "cung_an_dinh"), phut_bang=phut,
    )
    m2 = k2["planner_meta"]
    assert m2["solver_status"] == "INFEASIBLE"
    assert "suc_chua" in m2["mus_codes"] and len(m2["mus_reasons"]) >= 2
    assert k2["khong_xep"]
    _check_presentable(k2)

    # 3. `nam_xa` (`bach_ma`) trong chuyến < 3 ngày.
    k3 = lt2.plan_itinerary(
        bang, lt2.ThamSoV2(2, kieu_di="can_bang"),
        engine="cpsat", bat_buoc=("bach_ma",), phut_bang=phut,
    )
    assert k3["planner_meta"]["solver_status"] == "INFEASIBLE"
    assert "cum_xa:bach_ma" in k3["planner_meta"]["mus_codes"]
    assert "bach_ma" not in lt2.diem_v2(k3)
    _check_presentable(k3)

    # 4. Đoàn hạn chế nhưng ép điểm nhiều bậc thang (`lang_khai_dinh`).
    k4 = lt2.plan_itinerary(
        bang, lt2.ThamSoV2(2, lon_tuoi=True),
        engine="cpsat", bat_buoc=("lang_khai_dinh",), phut_bang=phut,
    )
    assert k4["planner_meta"]["solver_status"] == "INFEASIBLE"
    assert "han_che_bac_thang:lang_khai_dinh" in k4["planner_meta"]["mus_codes"]
    assert "lang_khai_dinh" not in lt2.diem_v2(k4)
    _check_presentable(k4)

    # 5. Đóng cửa theo thứ (`kg_le_ba_dang` thứ Hai) + 1 điểm lạ ngoài bảng.
    k5 = lt2.plan_itinerary(
        bang, lt2.ThamSoV2(1, kieu_di="can_bang"),
        ngay_bat_dau=dt.date(2026, 12, 14),
        engine="cpsat", bat_buoc=("kg_le_ba_dang", "khong_ton_tai_xyz"), phut_bang=phut,
    )
    assert "dong_cua:kg_le_ba_dang" in k5["planner_meta"]["mus_codes"]
    assert "ngoai_bang:khong_ton_tai_xyz" in k5["planner_meta"]["mus_codes"]
    _check_presentable(k5)

    # 6. Hai cụm không liền kề trong 1 ngày (`kinh_thanh` vs `lang_xa`).
    k6 = lt2.plan_itinerary(
        bang, lt2.ThamSoV2(1, kieu_di="can_bang"),
        engine="cpsat", bat_buoc=("dai_noi", "lang_minh_mang"), phut_bang=phut,
    )
    assert k6["planner_meta"]["solver_status"] == "INFEASIBLE"
    assert "quy_tac_cum" in k6["planner_meta"]["mus_codes"]
    _check_presentable(k6)


def test_cpsat_missing_ortools_and_timeout_and_determinism(bang_that, phut_khu_tam, monkeypatch):
    bang, _, phut = bang_that
    ts = lt2.ThamSoV2(2, kieu_di="can_bang", so_thich=("di_tich",))

    # Tái lập khi chạy 2 lần cùng `random_seed` trên nghiệm tối ưu (`n=2`).
    a = lt2.plan_itinerary(bang, ts, engine="cpsat", phut_bang=phut, random_seed=42, num_search_workers=1)
    b = lt2.plan_itinerary(bang, ts, engine="cpsat", phut_bang=phut, random_seed=42, num_search_workers=1)
    assert a["ngay"] == b["ngay"] and a["gio"] == b["gio"]

    # Trần thời gian quá nhỏ ⇒ fallback mượt về `greedy_v2`.
    k_to = lt2.plan_itinerary(bang, ts, engine="cpsat", phut_bang=phut, max_time_in_seconds=0.0001)
    assert k_to["planner_meta"]["engine_used"] == "greedy_v2"
    assert k_to["planner_meta"]["fallback_reason"] == "timeout_budget"
    assert lt2.kiem_khung_v2(bang, k_to) == []

    # Thiếu `ortools` ⇒ fail-open mượt về `greedy_v2`.
    real_import = builtins.__import__

    def _fake_import(name, *args, **kwargs):
        if name == "ortools" or name.startswith("ortools."):
            raise ImportError("mock missing ortools")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", _fake_import)
    monkeypatch.delitem(sys.modules, "ortools.sat.python.cp_model", raising=False)
    k_miss = lt2.plan_itinerary(bang, ts, engine="cpsat", phut_bang=phut)
    assert k_miss["planner_meta"]["engine_used"] == "greedy_v2"
    assert k_miss["planner_meta"]["fallback_reason"] == "ortools_missing"
    assert lt2.kiem_khung_v2(bang, k_miss) == []

    with pytest.raises(ValueError, match="engine không hợp lệ"):
        lt2.plan_itinerary(bang, ts, engine="gurobi")


def test_planning_service_gate_and_schedule_edit_compat(bang_that, phut_khu_tam, monkeypatch):
    bang, _, phut = bang_that

    from core.schema import RetrievedDocument

    def _make_doc(d: dict, doc_id: str) -> RetrievedDocument:
        return RetrievedDocument(
            id=doc_id,
            text=f"{d['ten']} là điểm tham quan tại Huế.",
            score=1.0,
            metadata={"source": d["nguon"], "title": d["ten"], "heading_path": [d["ten"]], "relative_path": d["nguon"]},
        )

    by_chunk = {d["doan_mo_ta"]: _make_doc(d, d["doan_mo_ta"]) for d in bang.diem if d.get("doan_mo_ta")}

    class _FakeRetrieval:
        def lay_doan(self, ids):
            return {c: by_chunk[c] for c in ids if c in by_chunk}

        def search(self, query, **_kw):
            docs = [_make_doc(d, f"stub:{d['id']}") for d in bang.diem if d["ten"] in query]
            return SimpleNamespace(documents=docs, trace=SimpleNamespace(timings_ms={"dense_ms": 0.0}))

    class _FakeContextBuilder:
        def build(self, _q, docs, **kw):
            from retrieval.full_corpus_context import PackedContext, PackedSource

            srcs = tuple(
                PackedSource(
                    id=idx,
                    title=doc.metadata["title"],
                    heading_path=tuple(doc.metadata["heading_path"]),
                    excerpts=(doc.text,),
                    source=doc.metadata["relative_path"],
                )
                for idx, doc in enumerate(docs, start=1)
            )
            return PackedContext(
                text=kw.get("prior_context", ""), sources=srcs, input_tokens=10, document_ids=tuple(d.id for d in docs),
            )

    # Tạo `AssistantFlags` tối giản cho luồng v2 mà không bật Qdrant.
    from llm import itinerary_v1 as lt1

    bang_v1 = lt1.nap_bang(LT_DIR / "diem_v3.json")
    flags = AssistantFlags(lich_trinh_bieu_mau=True, bang_lich=bang_v1, len_ke_hoach_v2=True, bang_lich_v2=bang)
    truong = {"so_ngay": "3", "nguoi_lon": 2, "kieu_di": "can_bang", "so_thich": ["di_tich", "thien_nhien"]}

    # Mặc định (không set `HUE_PLANNER_ENGINE`) ⇒ `greedy_v2` khớp 100% `xep_v2`.
    monkeypatch.delenv("HUE_PLANNER_ENGINE", raising=False)
    tr_def = AnswerTrace(bieu_mau=True, truong=copy.deepcopy(truong))
    asyncio.run(ps.chuan_bi("Lập lịch Huế", _FakeRetrieval(), _FakeContextBuilder(), tr_def, flags, None))
    assert tr_def.lich_v2["khung"] == lt2.xep_v2(bang, lt2.tu_truong(truong))
    assert "planner_meta" not in tr_def.lich_v2["khung"]

    # Bật `HUE_PLANNER_ENGINE=cpsat` ⇒ gọi CP-SAT, khung hợp lệ và tương thích `schedule_edit`.
    monkeypatch.setenv("HUE_PLANNER_ENGINE", "cpsat")
    tr_cp = AnswerTrace(bieu_mau=True, truong=copy.deepcopy(truong))
    asyncio.run(ps.chuan_bi("Lập lịch Huế", _FakeRetrieval(), _FakeContextBuilder(), tr_cp, flags, None))
    khung = tr_cp.lich_v2["khung"]
    assert tr_cp.lich_v2["loi_khung"] == []
    assert khung["planner_meta"]["engine_used"] == "cpsat"
    luu = sl.luu_tu_lich(khung, None, None)
    first_id = lt2.diem_ban_ngay(khung)[0]
    kq_edit = sl.ap(bang, luu, [sl.HanhDong(loai="bo_diem", ten=bang.theo_id[first_id]["ten"])])
    assert lt2.kiem_khung_v2(bang, kq_edit["khung"]) == []


def test_cpsat_evening_bat_buoc_and_empty_slot_mus(bang_that, phut_khu_tam):
    """Kiểm `bat_buoc` điểm tối (đạt & xung đột `han_che`/`khong_muon`) và `trong` ép buổi trống."""
    bang, _, phut = bang_that
    # Điểm tối hợp lệ với đoàn thường.
    k_eve = lt2.plan_itinerary(
        bang, lt2.ThamSoV2(2, kieu_di="nhe_nhang"),
        engine="cpsat", bat_buoc=("pho_nguyen_dinh_chieu",), phut_bang=phut,
    )
    assert lt2.kiem_khung_v2(bang, k_eve) == []
    assert "pho_nguyen_dinh_chieu" in lt2.diem_v2(k_eve)

    # Điểm tối bị xung đột với `khong_muon`.
    k_ec = lt2.plan_itinerary(
        bang, lt2.ThamSoV2(2, kieu_di="nhe_nhang"),
        engine="cpsat", bat_buoc=("pho_nguyen_dinh_chieu",), khong_muon=("pho_nguyen_dinh_chieu",), phut_bang=phut,
    )
    assert "bat_buoc:pho_nguyen_dinh_chieu" in k_ec["planner_meta"]["mus_codes"]
    assert "khong_muon:pho_nguyen_dinh_chieu" in k_ec["planner_meta"]["mus_codes"]
    assert "pho_nguyen_dinh_chieu" not in lt2.diem_v2(k_ec)
    assert lt2.kiem_khung_v2(bang, k_ec) == []

    # 1 ngày `nhe_nhang` nhưng để trống buổi chiều ⇒ chỉ còn 1 suất, ép 2 điểm phải báo `INFEASIBLE` + `MUS`.
    k_tr = lt2.plan_itinerary(
        bang, lt2.ThamSoV2(1, kieu_di="nhe_nhang"),
        trong=frozenset({(1, "chieu")}),
        engine="cpsat", bat_buoc=("dai_noi", "kinh_thanh"), phut_bang=phut,
    )
    assert k_tr["planner_meta"]["solver_status"] == "INFEASIBLE"
    assert "suc_chua" in k_tr["planner_meta"]["mus_codes"] or "trong:1:chieu" in k_tr["planner_meta"]["mus_codes"]
    assert k_tr["ngay"][0]["buoi"]["chieu"] == []
    assert lt2.kiem_khung_v2(bang, k_tr) == []


def test_g1_1_oserror_import_and_runtime_error_fail_open(bang_that, phut_khu_tam, monkeypatch):
    """G1-1: `OSError` khi nạp `ortools` và `RuntimeError` trong `solve()` đều fail-open về `greedy_v2`."""
    from llm.itinerary_v2 import cpsat_solver as cs
    from ortools.sat.python import cp_model

    bang, _, phut = bang_that
    ts = lt2.ThamSoV2(2, kieu_di="can_bang", so_thich=("di_tich",))

    real_import = builtins.__import__

    def _oserror_import(name, *args, **kwargs):
        if name == "ortools" or name.startswith("ortools."):
            raise OSError("libortools.so missing")
        return real_import(name, *args, **kwargs)

    with monkeypatch.context() as mp:
        mp.setattr(builtins, "__import__", _oserror_import)
        mp.delitem(sys.modules, "ortools.sat.python.cp_model", raising=False)
        k_os = lt2.plan_itinerary(bang, ts, engine="cpsat", phut_bang=phut)
    assert k_os["planner_meta"]["engine_used"] == "greedy_v2"
    assert k_os["planner_meta"]["solver_status"] == "UNAVAILABLE"
    assert k_os["planner_meta"]["fallback_reason"] == "ortools_missing"
    assert lt2.kiem_khung_v2(bang, k_os) == []

    def _boom(_self, _model):
        raise RuntimeError("boom")

    monkeypatch.setattr(cp_model.CpSolver, "solve", _boom)
    k_err = lt2.plan_itinerary(bang, ts, engine="cpsat", phut_bang=phut, bat_buoc=("khong_ton_tai_xyz",))
    assert k_err["planner_meta"]["engine_used"] == "greedy_v2"
    assert k_err["planner_meta"]["solver_status"] == "ERROR"
    assert k_err["planner_meta"]["fallback_reason"] == "exception:RuntimeError"
    assert any(x["ma_luat"] == "ngoai_bang" for x in k_err["khong_xep"])
    assert lt2.kiem_khung_v2(bang, k_err) == []
    assert cs._load_cp_model() is not None


def test_g1_2_fallback_preserves_locked_days_and_khong_xep(bang_that, phut_khu_tam, monkeypatch):
    """G1-2: fallback (`timeout_budget` và `UNKNOWN`) giữ nguyên ngày khóa (ngày+tối) và điền `khong_xep`."""
    from llm.itinerary_v1 import CAU_KHONG_XEP
    from ortools.sat.python import cp_model

    bang, _, phut = bang_that
    ts = lt2.ThamSoV2(2, kieu_di="kham_pha", so_thich=("di_tich",))
    k_prev = lt2.plan_itinerary(bang, ts, engine="cpsat", phut_bang=phut)
    d1_buoi = copy.deepcopy(k_prev["ngay"][0]["buoi"])
    locked_first = d1_buoi["sang"][0] if d1_buoi["sang"] else d1_buoi["chieu"][0]

    # 1. `timeout_budget` với `locked_days={1}`, `khong_muon` đụng điểm đã khóa, và `bat_buoc`.
    k_to = lt2.plan_itinerary(
        bang, ts, engine="cpsat", locked_days={1}, khung_cu=k_prev,
        khong_muon=(locked_first,), bat_buoc=("khong_ton_tai_xyz", "cung_an_dinh"),
        phut_bang=phut, max_time_in_seconds=0.0001,
    )
    assert k_to["planner_meta"]["fallback_reason"] == "timeout_budget"
    assert k_to["ngay"][0]["buoi"] == d1_buoi
    assert {"diem": "khong_ton_tai_xyz", "ma_luat": "ngoai_bang"} in k_to["khong_xep"]
    assert all(x["ma_luat"] in CAU_KHONG_XEP for x in k_to["khong_xep"])
    if "cung_an_dinh" not in lt2.diem_v2(k_to):
        assert any(x["diem"] == bang.theo_id["cung_an_dinh"]["ten"] for x in k_to["khong_xep"])
    assert lt2.kiem_khung_v2(bang, k_to) == []

    # 2. `UNKNOWN` từ `CpSolver.solve`.
    monkeypatch.setattr(cp_model.CpSolver, "solve", lambda _self, _m: cp_model.UNKNOWN)
    k_unk = lt2.plan_itinerary(
        bang, ts, engine="cpsat", locked_days={1}, khung_cu=k_prev,
        bat_buoc=("khong_ton_tai_xyz", "bach_ma"), phut_bang=phut,
    )
    assert k_unk["planner_meta"]["solver_status"] == "UNKNOWN"
    assert k_unk["ngay"][0]["buoi"] == d1_buoi
    assert {x["diem"] for x in k_unk["khong_xep"]} >= {"khong_ton_tai_xyz", bang.theo_id["bach_ma"]["ten"]}
    assert lt2.kiem_khung_v2(bang, k_unk) == []


def test_g1_3_hint_symmetry_bitmask_zero_violations_on_168(bang_that, phut_khu_tam):
    """G1-3: `_apply_hint_from_greedy` sắp theo bitmask tập cụm phân biệt ⇒ `0/168` vi phạm phá đối xứng."""
    import itertools

    from llm.itinerary_v2 import cpsat_solver as cs
    from ortools.sat.python import cp_model

    bang, _, phut = bang_that
    days_6 = (1, 2, 3, 4, 5, 7)
    profiles = (("can_bang", 0, False), ("kham_pha", 0, False), ("nhe_nhang", 1, False))
    interests = (
        (), ("di_tich",), ("thien_nhien",), ("am_thuc",),
        ("di_tich", "thien_nhien"), ("di_tich", "le_hoi_nghe_thuat"),
    )
    cfgs = list(itertools.product(days_6, profiles, interests))
    cfgs += [(6, p, st) for p, st in itertools.product(profiles, interests)]
    cfgs += [(n, ("nhe_nhang", 0, False), st) for n, st in itertools.product(range(1, 8), interests)]
    assert len(cfgs) == 168

    violations = 0
    for n, (kieu, te, lt_), st in cfgs:
        ts = lt2.ThamSoV2(n, tre_em=te, lon_tuoi=lt_, kieu_di=kieu, so_thich=st)
        prob, _ = cs._build_problem(
            bang, ts, ngay_1_khong_xa=True, ngay_bat_dau=None, mua=None, giu=None,
            loai_all=frozenset(), trong=frozenset(), bat_buoc=(), locked_days=frozenset(),
            khung_cu=None, phut_bang=phut, toa_do=None,
        )
        hint = lt2.xep_v2(bang, ts)
        model, _, _ = cs._build_assignment_model(cp_model, prob, soft_bat_buoc=False, hint_khung=hint)
        proto_hint = dict(zip(model.proto.solution_hint.vars, model.proto.solution_hint.values))
        # Chỉ số biến `y[c, d]` nằm ngay sau `n_pts * n_days` biến `x[i, d]`.
        n_pts = len(prob.ids)
        base_y = n_pts * n
        cum_bit = {c: 1 << k for k, c in enumerate(prob.cums)}
        masks = [
            sum(cum_bit[c] * proto_hint[base_y + k * n + d] for k, c in enumerate(prob.cums))
            for d in range(n)
        ]
        for d in range(1, n):
            kp, kc_ = cs._day_sym_key(prob.days[d - 1]), cs._day_sym_key(prob.days[d])
            if kp is not None and kp == kc_ and masks[d - 1] > masks[d]:
                violations += 1
                break
    assert violations == 0


def test_g1_4_mus_trong_two_half_day_places_d1(bang_that, phut_khu_tam):
    """G1-4 (probe D1): khóa trống buổi sáng + ép 2 điểm `nua_buoi` trong 1 ngày `can_bang` ⇒ MUS đủ mã."""
    bang, _, phut = bang_that
    k = lt2.plan_itinerary(
        bang, lt2.ThamSoV2(1, kieu_di="can_bang"),
        trong=frozenset({(1, "sang")}),
        engine="cpsat", bat_buoc=("dai_noi", "dam_chuon"), phut_bang=phut,
    )
    meta = k["planner_meta"]
    assert meta["solver_status"] == "INFEASIBLE"
    assert {"bat_buoc:dai_noi", "bat_buoc:dam_chuon", "suc_chua", "trong:1:sang"} <= set(meta["mus_codes"])
    assert "infeasible" not in meta["mus_codes"]
    assert k["ngay"][0]["buoi"]["sang"] == []
    assert lt2.kiem_khung_v2(bang, k) == []


def test_g1_5_evening_bat_buoc_avoids_locked_toi_chon_and_far_day(bang_that, phut_khu_tam):
    """G1-5 (probes D3, D4, D22): điểm tối `bat_buoc` né `old_toi`, `toi_chon`, `CUM_XA` và báo khi hết tối."""
    bang, _, phut = bang_that

    # D3: `locked_days={1}` đã có `pho_nguyen_dinh_chieu`, ép `pho_tay` phải sang ngày 2.
    ts2 = lt2.ThamSoV2(2, kieu_di="nhe_nhang")
    k_cu = lt2.plan_itinerary(bang, ts2, engine="cpsat", phut_bang=phut)
    k_cu["ngay"][0]["buoi"]["toi"] = ["pho_nguyen_dinh_chieu"]
    k_d3 = lt2.plan_itinerary(
        bang, ts2, engine="cpsat", locked_days={1}, khung_cu=k_cu,
        bat_buoc=("pho_tay",), phut_bang=phut,
    )
    assert k_d3["ngay"][0]["buoi"]["toi"] == ["pho_nguyen_dinh_chieu"]
    assert "pho_tay" in lt2.diem_v2(k_d3)
    assert lt2.kiem_khung_v2(bang, k_d3) == []

    # D4: `toi_chon=((1, 'pho_nguyen_dinh_chieu'),)`, ép `pho_tay` phải sang ngày 2.
    ts2_pin = lt2.ThamSoV2(2, kieu_di="nhe_nhang", toi_chon=((1, "pho_nguyen_dinh_chieu"),))
    k_d4 = lt2.plan_itinerary(bang, ts2_pin, engine="cpsat", bat_buoc=("pho_tay",), phut_bang=phut)
    assert k_d4["ngay"][0]["buoi"]["toi"] == ["pho_nguyen_dinh_chieu"]
    assert "pho_tay" in lt2.diem_v2(k_d4)
    assert lt2.kiem_khung_v2(bang, k_d4) == []

    # D22: 3 ngày, `toi_trong=(1, 2)`, ép `bach_ma` + `pho_tay` ⇒ `bach_ma` ngày 2, `pho_tay` tối ngày 3.
    ts3 = lt2.ThamSoV2(3, kieu_di="nhe_nhang", toi_trong=(1, 2))
    k_d22 = lt2.plan_itinerary(bang, ts3, engine="cpsat", bat_buoc=("bach_ma", "pho_tay"), phut_bang=phut)
    assert {"bach_ma", "pho_tay"} <= set(lt2.diem_v2(k_d22))
    assert k_d22["ngay"][2]["buoi"]["toi"] == ["pho_tay"]
    assert lt2.kiem_khung_v2(bang, k_d22) == []

    # Hết sạch tối hợp lệ (ngày 1 khóa tối khác, ngày 2 `toi_trong`) ⇒ phát `toi_khong_xep:pho_tay`.
    ts2_full = lt2.ThamSoV2(2, kieu_di="nhe_nhang", toi_trong=(2,))
    k_none = lt2.plan_itinerary(
        bang, ts2_full, engine="cpsat", locked_days={1}, khung_cu=k_cu,
        bat_buoc=("pho_tay",), phut_bang=phut,
    )
    assert "toi_khong_xep:pho_tay" in k_none["planner_meta"]["mus_codes"]
    assert lt2.kiem_khung_v2(bang, k_none) == []


def test_g1_6_and_g1_7_runtime_env_fail_open_and_to_thread(bang_that, phut_khu_tam, monkeypatch, caplog):
    """G1-6: `HUE_PLANNER_ENGINE=gurobi` fail-open `greedy_v2`; G1-7: `cpsat` chạy qua `asyncio.to_thread`."""
    from llm import itinerary_v1 as lt1

    bang, _, _ = bang_that
    flags = AssistantFlags(
        lich_trinh_bieu_mau=True, bang_lich=lt1.nap_bang(LT_DIR / "diem_v3.json"),
        len_ke_hoach_v2=True, bang_lich_v2=bang,
    )
    monkeypatch.setenv("HUE_PLANNER_ENGINE", "gurobi")
    with caplog.at_level("WARNING"):
        assert ps._resolve_planner_engine(flags) == "greedy_v2"
    assert any("planner_engine" in r.message for r in caplog.records)

    calls: list[object] = []
    real_to_thread = asyncio.to_thread

    async def _spy_to_thread(func, *args, **kwargs):
        calls.append(func)
        return await real_to_thread(func, *args, **kwargs)

    class _StubRet:
        def lay_doan(self, _ids):
            return {}

        def search(self, _q, **_kw):
            return SimpleNamespace(documents=[], trace=SimpleNamespace(timings_ms={"dense_ms": 0.0}))

    class _StubCB:
        def build(self, *_a, **kw):
            from retrieval.full_corpus_context import PackedContext

            return PackedContext(text="", sources=(), input_tokens=0, document_ids=())

    monkeypatch.setattr(ps.asyncio, "to_thread", _spy_to_thread)
    truong = {"so_ngay": "2", "nguoi_lon": 2, "kieu_di": "nhe_nhang", "so_thich": ["di_tich"]}

    monkeypatch.delenv("HUE_PLANNER_ENGINE", raising=False)
    tr1 = AnswerTrace(bieu_mau=True, truong=dict(truong))
    asyncio.run(ps.chuan_bi("Lập lịch", _StubRet(), _StubCB(), tr1, flags, None))
    assert lt2.plan_itinerary not in calls

    calls.clear()
    monkeypatch.setenv("HUE_PLANNER_ENGINE", "cpsat")
    tr2 = AnswerTrace(bieu_mau=True, truong=dict(truong))
    asyncio.run(ps.chuan_bi("Lập lịch", _StubRet(), _StubCB(), tr2, flags, None))
    assert lt2.plan_itinerary in calls


def test_m1_m2_invalid_coords_and_lazy_cut_status(bang_that, phut_khu_tam, monkeypatch):
    """M-1: `_toa_do_hop_le` loại `nan`/`inf`/`bool`/`str`; M-2: hết `MAX_LAZY_CUTS` không gắn nhãn `INFEASIBLE`."""
    from llm.itinerary_v2 import cpsat_solver as cs

    bang, _, phut = bang_that
    by_id = bang.theo_id
    for bad in ((float("nan"), 107.5), (float("inf"), 107.5), (True, False), ("abc", "def")):
        coords = {"kg_le_ba_dang": bad, "lang_tu_duc": (16.4335, 107.5651)}
        assert lt2.phut_di_thuc(
            by_id["kg_le_ba_dang"], by_id["lang_tu_duc"], phut_bang={}, toa_do=coords, bu_cum=False,
        ) is None

    # M-2: ép `_route_solution` luôn báo lỗi dù solver trả `FEASIBLE` ⇒ `lazy_cuts_exhausted`, không `INFEASIBLE`.
    monkeypatch.setattr(cs, "_solve_with_cuts", lambda *_a, **_kw: ("FEASIBLE", None, None, {}, cs.MAX_LAZY_CUTS))
    k = lt2.plan_itinerary(
        bang, lt2.ThamSoV2(2, kieu_di="can_bang"),
        engine="cpsat", bat_buoc=("dai_noi",), phut_bang=phut,
    )
    assert k["planner_meta"]["solver_status"] == "FEASIBLE"
    assert k["planner_meta"]["fallback_reason"] == "lazy_cuts_exhausted"
    assert k["planner_meta"]["engine_used"] == "greedy_v2"
    assert lt2.kiem_khung_v2(bang, k) == []


def test_m7_assistant_flags_planner_engine_and_precedence(monkeypatch, caplog):
    """M-7: `AssistantFlags.planner_engine` mặc định/settings/invalid và ưu tiên `env > flags > default`."""
    from core.settings_loader import VALID_PLANNER_ENGINES, apply_env_overrides, load_settings
    from llm.assistant import BOOL_FIELDS

    assert "planner_engine" not in BOOL_FIELDS
    assert set(VALID_PLANNER_ENGINES) == {"greedy_v2", "b1_lite", "cpsat"}

    # Mặc định và `from_settings` (thiếu khóa / `None` / tường minh).
    monkeypatch.delenv("HUE_PLANNER_ENGINE", raising=False)
    fl_default = AssistantFlags()
    assert fl_default.planner_engine == "greedy_v2"
    assert ps._resolve_planner_engine(fl_default) == "greedy_v2"
    assert AssistantFlags.from_settings({"assistant": {}}).planner_engine == "greedy_v2"
    assert AssistantFlags.from_settings({"assistant": {"planner_engine": None}}).planner_engine == "greedy_v2"
    for eng in ("greedy_v2", "b1_lite", "cpsat"):
        fl = AssistantFlags.from_settings({"assistant": {"planner_engine": eng}})
        assert fl.planner_engine == eng
        assert ps._resolve_planner_engine(fl) == eng

    # Giá trị mặc định truthy `"greedy_v2"` KHÔNG che `HUE_PLANNER_ENGINE`, và `env` thắng `settings/flags`.
    for eng in ("cpsat", "b1_lite", "  CpSaT "):
        monkeypatch.setenv("HUE_PLANNER_ENGINE", eng)
        assert ps._resolve_planner_engine(fl_default) == eng.strip().lower()
    fl_cpsat = AssistantFlags(planner_engine="cpsat")
    monkeypatch.setenv("HUE_PLANNER_ENGINE", "greedy_v2")
    assert ps._resolve_planner_engine(fl_cpsat) == "greedy_v2"
    monkeypatch.setenv("HUE_PLANNER_ENGINE", "b1_lite")
    assert ps._resolve_planner_engine(fl_cpsat) == "b1_lite"
    # Chuỗi trắng ở env runtime không ghi đè `flags.planner_engine`.
    monkeypatch.setenv("HUE_PLANNER_ENGINE", "   ")
    assert ps._resolve_planner_engine(fl_cpsat) == "cpsat"

    # Đường `load_settings` -> `apply_env_overrides` -> `AssistantFlags.from_settings`.
    monkeypatch.setenv("HUE_PLANNER_ENGINE", "b1_lite")
    cfg = load_settings(validate_private_paths=False)
    assert cfg["assistant"]["planner_engine"] == "b1_lite"
    apply_env_overrides(cfg, {"HUE_PLANNER_ENGINE": "cpsat"})
    assert cfg["assistant"]["planner_engine"] == "cpsat"
    fl_cfg = AssistantFlags.from_settings({"assistant": {"planner_engine": cfg["assistant"]["planner_engine"]}})
    assert fl_cfg.planner_engine == "cpsat"

    # Giá trị không hợp lệ: `AssistantFlags` fail-closed; `_resolve_planner_engine` fail-open có cảnh báo.
    for bad in ("gurobi", "", "CPSAT"):
        with pytest.raises(ValueError, match="planner_engine"):
            AssistantFlags(planner_engine=bad)
        with pytest.raises(ValueError, match="planner_engine"):
            AssistantFlags.from_settings({"assistant": {"planner_engine": bad}})
    monkeypatch.setenv("HUE_PLANNER_ENGINE", "gurobi")
    with caplog.at_level("WARNING"):
        assert ps._resolve_planner_engine(fl_cpsat) == "greedy_v2"
    assert any("planner_engine" in r.message for r in caplog.records)


def test_m5_cpsat_deterministic_time_and_monotonic_cap(bang_that, phut_khu_tam, monkeypatch):
    """M-5: `max_deterministic_time` tái lập trên ca `FEASIBLE` `n=7`, tránh `CLOCK_REALTIME` và giữ trần monotonic."""
    import math
    import time

    from llm.itinerary_v2.planner import DEFAULT_CPSAT_DET_TIME
    from ortools.sat.python import cp_model

    bang, _, phut = bang_that
    ts7 = lt2.ThamSoV2(7, kieu_di="can_bang", so_thich=("di_tich", "le_hoi_nghe_thuat"))

    seen_params: list[tuple[float, float]] = []
    real_solve = cp_model.CpSolver.solve

    def _spy_solve(self, model, *args, **kwargs):
        seen_params.append((self.parameters.max_deterministic_time, self.parameters.max_time_in_seconds))
        return real_solve(self, model, *args, **kwargs)

    monkeypatch.setattr(cp_model.CpSolver, "solve", _spy_solve)
    a = lt2.plan_itinerary(bang, ts7, engine="cpsat", phut_bang=phut, random_seed=42)
    b = lt2.plan_itinerary(bang, ts7, engine="cpsat", phut_bang=phut, random_seed=42)
    assert seen_params
    for det_lim, wall_lim in seen_params:
        assert 0.0 < det_lim <= DEFAULT_CPSAT_DET_TIME + 1e-9
        assert math.isinf(wall_lim), f"Không đặt max_time_in_seconds hữu hạn lên OR-Tools (CLOCK_REALTIME): {wall_lim}"
    assert seen_params[0][0] == pytest.approx(DEFAULT_CPSAT_DET_TIME)
    assert a["ngay"] == b["ngay"] and a["gio"] == b["gio"]
    assert a["planner_meta"]["solver_status"] == b["planner_meta"]["solver_status"]
    assert a["planner_meta"]["engine_used"] == "cpsat"
    assert lt2.kiem_khung_v2(bang, a) == []

    # `max_deterministic_time <= 0` hoặc `nan` ⇒ fallback mượt `timeout_budget`.
    for bad_det in (0.0, -0.01, float("nan")):
        k_bad = lt2.plan_itinerary(bang, ts7, engine="cpsat", phut_bang=phut, max_deterministic_time=bad_det)
        assert k_bad["planner_meta"]["engine_used"] == "greedy_v2"
        assert k_bad["planner_meta"]["fallback_reason"] == "timeout_budget"

    # Trần monotonic tường minh vẫn cắt sớm `n=7` nặng thay vì chờ hết `max_deterministic_time`.
    monkeypatch.undo()
    t0 = time.perf_counter()
    k_cap = lt2.plan_itinerary(
        bang, ts7, engine="cpsat", phut_bang=phut, max_time_in_seconds=0.03, max_deterministic_time=2.0,
    )
    elapsed = time.perf_counter() - t0
    assert elapsed < 0.25
    assert lt2.kiem_khung_v2(bang, k_cap) == []

    # Hồi quy #22 Giỏ 1 #1: trễ 25 ms trước khi vào `CpSolver.solve()` với `cap=10 ms` vẫn phải cắt sớm.
    import os
    import threading

    from llm.itinerary_v2 import cpsat_solver as cs

    prob, _ = cs._build_problem(
        bang, ts7, ngay_1_khong_xa=True, ngay_bat_dau=None, mua=None, giu=None,
        loai_all=frozenset(), trong=frozenset(), bat_buoc=(), locked_days=frozenset(),
        khung_cu=None, phut_bang=phut, toa_do=None,
    )
    model, _, _ = cs._build_assignment_model(cp_model, prob, soft_bat_buoc=False, hint_khung=lt2.xep_v2(bang, ts7))
    solver = cp_model.CpSolver()
    solver.parameters.num_search_workers = 1
    solver.parameters.random_seed = 42
    solver.parameters.max_deterministic_time = 0.30

    def _delayed_solve(self, mdl, *args, **kwargs):
        time.sleep(0.025)
        return real_solve(self, mdl, *args, **kwargs)

    fds_before = len(os.listdir("/proc/self/fd"))
    threads_before = threading.active_count()
    monkeypatch.setattr(cp_model.CpSolver, "solve", _delayed_solve)
    t1 = time.perf_counter()
    cs._solve_with_monotonic_cap(solver, model, 0.010)
    elapsed_delayed = time.perf_counter() - t1
    assert solver.deterministic_time < 0.15
    assert elapsed_delayed < 0.25
    assert len(os.listdir("/proc/self/fd")) == fds_before
    assert threading.active_count() == threads_before


def test_g1_v4_no_forbidden_acronym():
    """G1-V4: cấm nhãn cũ trong mã nguồn, script lập lịch và cả bytecode `.pyc`."""
    forbidden = bytes.fromhex("4465436f5354").decode("ascii")
    root = Path(__file__).resolve().parents[2]
    targets = [
        root / "backend" / "llm" / "itinerary_v2" / "__init__.py",
        root / "backend" / "llm" / "itinerary_v2" / "catalog.py",
        root / "backend" / "llm" / "itinerary_v2" / "planner.py",
        root / "backend" / "llm" / "itinerary_v2" / "cpsat_solver.py",
        root / "backend" / "llm" / "planning_service.py",
        root / "scripts" / "bench_cpsat_108.py",
    ]
    for path in targets:
        assert forbidden not in path.read_text(encoding="utf-8"), path


def test_qa390_l06_drop_day1_does_not_autofill_preexisting_empty_slot_on_day5(bang_that, phut_khu_tam):
    """L06_06 / Y0_06: bỏ Đồi Thiên An ngày 1 KHÔNG tự chèn Đèo Hải Vân vào buổi sáng ngày 5 vốn trống sẵn."""
    bang, bkc, phut = bang_that
    ts = lt2.ThamSoV2(
        7,
        nguoi_lon=4,
        kieu_di="can_bang",
        so_thich=("thien_nhien",),
    )
    toa_do = {k: tuple(v) for k, v in bkc.toa_do.items()} if hasattr(bkc, "toa_do") else None
    khung_cu = lt2.plan_itinerary(
        bang,
        ts,
        ngay_bat_dau=dt.date(2027, 1, 7),
        engine="cpsat",
        phut_bang=phut,
        toa_do=toa_do,
    )
    # Tái hiện hình dạng L06_01: ngày 1 sáng có doi_thien_an, ngày 5 sang=[], chieu=['bach_ma'], chưa có buoi_trong.
    day1 = next(ng for ng in khung_cu["ngay"] if ng["ngay"] == 1)
    day5 = next(ng for ng in khung_cu["ngay"] if ng["ngay"] == 5)
    assert "doi_thien_an" in day1["buoi"]["sang"]
    assert day5["buoi"]["sang"] == [] and day5["buoi"]["chieu"] == ["bach_ma"]
    assert not khung_cu.get("buoi_trong")

    luu = sl.luu_tu_lich(khung_cu, "2027-01-07", None)
    kq = sl.ap(
        bang,
        luu,
        [sl.HanhDong(loai="bo_diem", ten="doi_thien_an")],
        them_hoi_truoc=True,
    )
    khung_moi = kq["khung"]
    assert lt2.kiem_khung_v2(bang, khung_moi) == []
    assert kq["da_ap"] and kq["da_ap"][0]["loai"] == "bo_diem"
    assert "lap" not in kq["da_ap"][0]
    assert khung_moi["ngay"][0]["buoi"]["sang"] == []
    assert khung_moi["ngay"][4]["buoi"] == day5["buoi"]
    assert "deo_hai_van" not in lt2.diem_ban_ngay(khung_moi)
    for idx in range(1, 7):
        assert khung_moi["ngay"][idx]["buoi"] == khung_cu["ngay"][idx]["buoi"]

    # Trên cùng lịch đó: vẫn cho phép chủ đích thêm điểm vào (5, "sang") (không bị trong_san khóa nhầm)
    # và bo_buoi_nghi trên ngày 1 vẫn giữ nguyên ngày 5 trống sáng.
    luu_add = sl.luu_tu_lich(khung_cu, "2027-01-07", None)
    kq_add = sl.ap(
        bang,
        luu_add,
        [sl.HanhDong(loai="them_diem", ten="Đèo Hải Vân", ngay=5, buoi="sang")],
        them_hoi_truoc=True,
    )
    assert kq_add["da_ap"] and kq_add["da_ap"][0]["loai"] == "them_diem"
    assert "deo_hai_van" in kq_add["khung"]["ngay"][4]["buoi"]["sang"]

    luu_nghi = sl.luu_tu_lich(khung_cu, "2027-01-07", None)
    kq_nghi = sl.bo_buoi_nghi(bang, luu_nghi, 1, "sang")
    assert kq_nghi["da_ap"]
    assert kq_nghi["khung"]["ngay"][0]["buoi"]["sang"] == []
    assert kq_nghi["khung"]["ngay"][4]["buoi"] == day5["buoi"]
