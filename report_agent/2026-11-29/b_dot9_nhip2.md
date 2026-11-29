# Báo cáo Backend — Đợt 9 Nhịp 2b (`lap_lich_tu_do`)

- **Thời gian:** 2026-11-29 16:57 +0700
- **Nhánh:** `p26-b-dot9-nhip2` (từ nền `origin/p26-dot9-nhip1`)
- **Phạm vi:** chỉ backend + runbook + report; không chạm `frontend/**`, `bai_hoc/**`, `session_prompt/**`.

## 1. Phần đã làm

1. **Cờ tắt mặc định (`backend/config/settings.yaml`, `backend/llm/assistant.py`):**
   - Thêm `lap_lich_tu_do: false` trong mục `assistant:` của `backend/config/settings.yaml` và trường `AssistantFlags.lap_lich_tu_do: bool = False` (ràng buộc `len_ke_hoach_v2: true`).
2. **Module `backend/llm/lap_lich_tu_do.py` (không import SDK/mạng — giữ ranh giới AST `test_assistant_boundary.py`):**
   - **Bước 1 (`co_the_lap_lich`, 0 USD):** bỏ yêu cầu phải có sẵn số ngày nhưng siết đủ 3 rào âm: (a) mở rộng `_LICH` (chặn thêm `sử|hẹn|của|phát sóng|công bố|chi tiết tour|tham quan\b[^,;.?!]*\b(?:tiếng|giờ|phút)` và sửa chặn khớp nhầm `"lịch"` bên trong `"lịch trình"` bằng `lịch(?!\s+trình\b)`) và thêm `"1"` vào `_DEM`; (b) chặn câu ghép hỏi dữ kiện (`so_y_gpt6 >= 2` dùng chung hàm từ `lap_lich_tu_do` ở cả `assistant.py`, cụm `mấy giờ|ở đâu|bao nhiêu|giá vé|mở cửa|đóng cửa`, và vế `có ... không` tách biệt `có thể/có được`); (c) pre-filter địa danh ngoài Huế phổ biến (`co_dia_danh_ngoai_hue`, vẫn cho qua điểm xuất phát `"từ X đi/vào Huế"`). Khi cuộc đã có lịch lưu (`co_lich_cu=True`), ưu tiên đường sửa lịch trừ khi câu gõ rõ `"tạo/lập/lên lịch mới"` (`muon_tao_lich_moi`).
   - **Bước 2 (`LapLichTuDoOutput`, `chuan_hoa_nhap`):** hậu kiểm qua `TruongInput` + `loi_v2(..., nl.hom_nay(), flags.so_thich_hien)`; điền mặc định an toàn (`nguoi_lon=2`, `kieu_di="nhe_nhang"` nếu có trẻ em / người lớn tuổi else `"can_bang"`, `so_thich=[]`, lọc ngày quá khứ/ngoài 180 ngày) và **không bao giờ tự bịa `so_ngay`**.
   - **Bước 3 (`_tao_payload`, `gan_so_ngay_nhap`, `doc_so_ngay_tiep`):** dựng đúng tải `lap_lich_nhap` (`ma_nhap`, `trang_thai`, `cau_hoi`, `tom_tat`, `co_lich_cu`, `rev_lich_cu`, `truong`, `lua_chon_ngay`), hỗ trợ người dùng gõ tiếp số ngày (vd `"3 ngày"`) ở lượt kế (`0 USD`).
3. **Structured Output & Luồng xử lý (`backend/llm/generator_openai_full_corpus.py`, `backend/llm/assistant.py`, `backend/api/conversations.py`, `backend/api/routes/chat.py`):**
   - Thêm `hue_lap_lich_tu_do` (`reasoning="low"`, `prompt_cache_key="hue_lap_lich_tu_do_v1"`) và `trich_lap_lich_tu_do(...)`.
   - Lưu nháp tạm `thieu_ngay` đúng 1 lượt kế trong `ConversationStore` (`lay_nhap_lap_lich` đọc-là-xoá, `luu_nhap_lap_lich`; tự xoá khi `luu_lich` / `hoan_tac`).
   - Luồng stream (`/api/chat/stream`) phát `event: lap_lich_nhap` + `done` (luồng non-stream trả `ChatResponse.lap_lich_nhap`) và **không lưu lịch vào `ConversationStore`** ở bước nháp. Khi model trả `ngoai_nhanh` hoặc lỗi/timeout ⇒ rơi êm về đường hỏi đáp thường.
4. **Minor Nhịp 1 (`backend/api/lich_pptx.py:320`) & Tài liệu (`guides/RUNBOOK_BAN_GIAO.md` §10.2):**
   - Chuẩn hoá kiểm `DISCLAIMER_O_DAU` và thay chuỗi cũ chứa `"chưa kiểm"` nếu có.
   - Bổ sung mục `lap_lich_tu_do` vào bảng §10.2 của `guides/RUNBOOK_BAN_GIAO.md`.

## 2. Bằng chứng tự chạy (`0 USD`)

- `git diff --check`: sạch (0 lỗi).
- Offline backend suite (trong sandbox, `OPENAI_API_KEY=""`):
  `cd backend && PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 UV_OFFLINE=1 OPENAI_API_KEY="" uv run --no-sync --no-cache python -B -m pytest -p no:cacheprovider -q tests/test_dot9_lap_lich_tu_do.py tests/test_assistant_boundary.py tests/test_dot8_chuan_bi.py tests/test_dot9_lich_rev.py tests/test_dot9_bao_mat_harness.py tests/test_dot5a_slide_designer.py tests/test_dot5a_ics_deeplink.py tests/test_sua_lich_v2.py tests/test_dot9_preflight.py tests/test_hoan_tac.py`
  ⇒ **`113 passed` (25.17s)** (bao gồm 38 ca trong `test_dot9_lap_lich_tu_do.py`: 25 ca âm/bẫy/ghép/ngoài Huế kích nhầm `0`, 6 ca dương hợp lệ, `thieu_ngay` 0 commit & không bịa ngày, gõ tiếp `"3 ngày"` ở 0 USD + tự xoá nháp khi đổi chủ đề, `ngoai_nhanh`/lỗi fallback, ưu tiên `sua_lich_v2` vs `"tạo lịch mới"`, cờ tắt giữ hành vi cũ, đối chứng `truong` với `chuan_bi`/`CanonicalItinerary`).
- Qdrant `:6335` suite (`OPENAI_API_KEY=""`):
  `cd backend && PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 UV_OFFLINE=1 OPENAI_API_KEY="" uv run --no-sync --no-cache python -B -m pytest -p no:cacheprovider -q tests/test_cau_nhieu_y.py tests/test_len_ke_hoach_v2.py tests/test_tim_theo_ve.py tests/test_b3_memory.py tests/test_api_chat.py`
  ⇒ **`211 passed, 1 error` (98.21s)** (`1 error` là `test_api_chat.py::test_health_is_cached_and_ready_after_real_lifespan` đòi `OPENAI_API_KEY`; 14/14 ca còn lại trong `test_api_chat.py` và 100% 4 file Qdrant kia pass).

## 3. Cập nhật gia cố & vá 2 minor (#25, #28 — 2026-11-29 17:08 +0700)

- **Gia cố `tra_web.py` & `lap_lich_tu_do.py` (`0 USD`):** lọc Unicode tàng hình / bidi / dải TAG `U+E0000–U+E007F` trên đầu vào; bọc đoạn trích web trong `<doan_trich_web id="w{id}">…</doan_trich_web>` kèm trung hoà thẻ đóng/mở giả `doan_trich_web` → `doan-trich-web` (và `user_query` → `user-query`); mở rộng `_la_ip_noi_bo` chặn đệ quy `ip.ipv4_mapped` (`::ffff:`), CGNAT `100.64.0.0/10` và AWS IPv6 IMDS `fd00:ec2::254`.
- **2 minor từ `verifier` (#25):** `_TOI_HUE` nhận 1–2 động từ trước Huế (vd `"Từ Sài Gòn bay vào Huế…"`); sửa docstring `ChatResponse.web` ở `backend/api/routes/chat.py:161` sang `"Tham khảo thêm từ web"`.
- **Kiểm tra sau cập nhật (`0 USD`):**
  - `tests/test_dot9_lap_lich_tu_do.py tests/test_dot9_bao_mat_harness.py tests/test_dot9_lich_rev.py tests/test_dot9_preflight.py tests/test_assistant_boundary.py` ⇒ **`69 passed` (18.84s)**.
  - `tests/test_b6_tra_web.py` (Qdrant `:6335`) ⇒ **`167 passed` (21.90s)**; `git diff --check` OK.

## 4. Mở công tắc `lap_lich_tu_do: true` (#32, #34 — 2026-11-29 17:20 +0700)

- **`backend/config/settings.yaml`:** đổi `lap_lich_tu_do: true` (kèm số đo `KIEM_DINH_NHIP2B.md` và cách lùi `false`); giữ mặc định code `AssistantFlags().lap_lich_tu_do` là `False`.
- **`guides/RUNBOOK_BAN_GIAO.md` §10.2:** cập nhật trạng thái `MỞ 29/11/2026` kèm số liệu kiểm định và cách lùi.
- **`backend/tests/test_b5_lich_trinh.py` (`CO_SUA_LICH_TAT`):** thêm `"lap_lich_tu_do": False` vào hằng `CO_SUA_LICH_TAT` — vì mọi test cũ dựng `OFF` / `flags_from(len_ke_hoach_v2=False)` (`test_cong_dot_1.py`, `test_len_ke_hoach_v2.py`, `test_sua_lich_v2.py`, …) đọc `settings.yaml` thật rồi tắt `len_ke_hoach_v2`; khi `settings.yaml` bật `lap_lich_tu_do: true`, `AssistantFlags.__post_init__` đòi `len_ke_hoach_v2: true` nếu `CO_SUA_LICH_TAT` chưa tắt `lap_lich_tu_do`.
- **`backend/tests/test_dot9_lap_lich_tu_do.py`:** cập nhật `test_settings_yaml_and_default_flags_lap_lich_tu_do` kiểm `settings.yaml` là `True` trong khi mặc định code `AssistantFlags().lap_lich_tu_do` vẫn là `False`.
- **Kiểm tra sau mở công tắc (`0 USD`):**
  - `git diff --check`: sạch.
  - Offline (trong sandbox): `tests/test_dot9_lap_lich_tu_do.py tests/test_dot9_bao_mat_harness.py tests/test_dot9_lich_rev.py tests/test_dot8_chuan_bi.py tests/test_len_lich_dan_trang.py` ⇒ **`112 passed` (15.74s)**.
  - Qdrant `:6335`: `tests/test_b5_lich_trinh.py` ⇒ **`245 passed` (25.30s)**; `-k "not test_health_is_cached_and_ready_after_real_lifespan" tests/test_len_ke_hoach_v2.py tests/test_luu_tru_lich.py tests/test_quan_lich.py tests/test_api_chat.py` ⇒ **`157 passed, 1 deselected` (85.61s)**.
- **Vá thêm 1 ca test cũ lệch từ Nhịp 1 (#39 — 2026-11-29 17:30 +0700):** `backend/tests/test_dot6_local.py:223` (`test_default_off_flags_and_tinh_nang_slide_designer_ai`) cập nhật khẳng định tĩnh cho khớp `URLSearchParams` (`params.set("theme", themeId)` và `` `/api/lich/pptx?${qs}` ``) ở `frontend/src/LichV2.jsx` ⇒ chạy lại `tests/test_dot6_local.py` đạt **`8 passed` (11.24s)**.

## 5. Hạn chế / ngoài phạm vi lượt này

- Mọi luồng tự động đã chạy đạt trên `0 USD`; kết quả live `gpt-6-luna` và Playwright E2E đã ghi tại `data/dot9_chuan_bi_2026-11-29/KIEM_DINH_NHIP2B.md` (trước 2 gia cố nhỏ và mở công tắc).
