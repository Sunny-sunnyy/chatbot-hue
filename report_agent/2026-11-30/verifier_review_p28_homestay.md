# Review & Kiểm thử live — Tích hợp 40 Homestay sạch từ `huetripo.hue.gov.vn`

- **Thời điểm:** `11:57 30/11/2026` (giờ `date`)
- **Người kiểm:** worker `verifier` (phiên kiểm độc lập, không sửa code tác giả)
- **Phạm vi kiểm:** nhánh `p28-homestay-huetripo` (`5b44b3a0`) sau khi gộp vào cây chính `/home/minhhieu/hue_rag` + bản build `frontend/dist/` + dữ liệu ngoài git `/home/minhhieu/hue_rag/data/cao_huetripo_homestay_2026-11-30/`
- **Kết luận:** `ready_for_user_confirmation` — **0 blocker, 0 major**, 1 minor quan sát (không chặn).

---

## 1. Giai đoạn 1 — Review diff & dữ liệu `[chỉ đọc code + kiểm JSON]`

- **Phạm vi & vệ sinh git:** Chỉ sửa đúng 7 file được giao (`backend/llm/luu_tru_lich.py`, `backend/llm/goi_y_luu_tru.py`, `backend/config/settings.yaml`, `backend/tests/test_luu_tru_lich.py`, `backend/tests/test_dot6_local.py`, `frontend/src/ChoO.jsx`, `guides/RUNBOOK_BAN_GIAO.md` dòng 188); `git diff --check` sạch; `git ls-tree -r` không có symlink mới, `data/`, `frontend/dist/`, `node_modules`; `git grep -i "chưa kiểm"` trong `frontend/src/` trả về 0.
- **Kiểm tra độc lập `bang_luu_tru_lich_v8_homestay.json` (`md5 = 16e601bafe00`):**
  - `136/136` cơ sở đầu trùng khớp hoàn toàn với `bang_luu_tru_lich_v7.json` (`v7` không bị ghi đè).
  - `40` bản ghi mới: `xep_hang = "Homestay"`, `anh = None`, `bad_keys = []` (0 trường giá/SĐT/email/review thô), `phia_bien` đúng (`"bac"` cho `dong_bien`, `"nam"` cho `nam_xa`, `None` cho cụm còn lại), 100% trong `KHUNG_HUE` (`16.0..16.8`, `107.0..108.25`), `min(km_toi_cum) <= 25.0`, phân bố khu `149 / 10 / 17` (`28 / 5 / 2 / 5` Homestay).
  - **Minor:** Mục #34 có tên `"Nhà nghỉ Mỹ Lem"` (do API `huetripo.hue.gov.vn` tự gắn `tenLinhVuc == "Homestay"`, vẫn đạt đủ bộ lọc sạch, `<= 25 km`, không trùng).
- **Logic & ranh giới:**
  - `luu_tru_lich.py`: `MUC_HANG`, `SO_THEO_MUC`, `MUC_NGAN_SACH` giữ nguyên nên `o_dau()` và `chon_co_so()` không chọn Homestay; `nap_bang_luu_tru()` dùng `XEP_HANG_HOP_LE = set(MUC_HANG) | {HANG_HOMESTAY}` và vẫn kiểm `phia_bien` + `/anh/khach_san/*.jpg`; `trang_cho_o()` dùng helper chung `_item_cho_o` và thêm mục `"Homestay"`.
  - `goi_y_luu_tru.py`: thêm `hang_sao = "homestay"` vào `HANG_LUA_CHON`, `_HANG_TAP`, `_HANG_NHAN`, `_HANG_RANK`; giữ ưu tiên khách sạn có sao khi `hang_sao == "tat_ca"` hoặc khi nới hạng (trừ khi khu không có khách sạn); bỏ chuỗi cứng `"136 cơ sở"` khỏi thông báo lỗi và `_MO_TA_CACH_DUNG`. `assistant.py` nhận động `Literal[gylt.HANG_LUA_CHON]` và `gylt.mo_ta_cong_cu`.

---

## 2. Giai đoạn 2 — Pytest & Playwright live trên cây chính `[đã chạy]`

### 2.1 Pytest (0 USD)
- Lệnh: `cd /home/minhhieu/hue_rag/backend && uv run python -m pytest tests/test_luu_tru_lich.py tests/test_dot5a_ics_deeplink.py tests/test_dot6_local.py tests/test_dot7_cum1.py tests/test_dot8_chuan_bi.py tests/test_dot9_bao_mat_harness.py tests/test_static_ui.py tests/test_ban_do_lich.py -v`
- Kết quả: **`102 passed, 11 warnings in 30.21s`**.

### 2.2 API & Playwright Chromium thật trên `:8018` (`HF_HUB_OFFLINE=1`, không `.env`, 0 USD)
- **`GET /api/cho_o`:** trả HTTP `200`, tổng **`176` cơ sở** (`136` khách sạn + `40` Homestay), `bad_keys = []` (không trường giá/SĐT/email/review). Phân nhóm mục `Homestay`: `28` (Trung tâm), `5` (Phía tây), `2` (Ven biển bắc), `5` (Phía nam).
- **`#/cho-o` trên `1536x695` và `390x844`:**
  - Nút lọc `"Homestay"` hiển thị; bấm lọc `"Homestay"` hiện đúng 4 nhóm `28 / 5 / 2 / 5` = `40` cơ sở.
  - `40/40` cơ sở có đủ link `Bản đồ`, `Booking`, `Agoda`, `Traveloka` và nút `Chép mẫu hỏi phòng`; `0` giá phòng giả (`150k`/`200k`/`350k`/`400k`/`đ/đêm`), `0` từ `"chưa kiểm"`.
  - Không tràn ngang ở cả `1536x695` (`1536 <= 1536`) lẫn `390x844` (`390 <= 390`).
- **Ảnh chụp (`1536x695`, không crop):**
  - `/home/minhhieu/.gemini/antigravity-cli/brain/77bd8314-927f-4474-8219-835021e6c677/shot_4_cho_o_homestay_1536x695.png` — Trang Chỗ ở lọc nhóm Homestay mới

---

## 3. Chưa kiểm & Dọn dẹp
- **Chưa kiểm trong phiên này:** chưa chạy gọi LLM `gpt-6-luna` trả phí để kiểm tool-call `goi_y_luu_tru(hang_sao="homestay")` đầu–cuối trên chat live (giữ trần 0 USD; logic lọc và hợp đồng `Literal[gylt.HANG_LUA_CHON]` đã được kiểm qua `test_goi_y_luu_tru_homestay_mode_and_hotel_preservation`).
- **Dọn dẹp:** đã dừng server `:8018`, xoá `/tmp/verify_homestay.py`, xác nhận `ss -ltn | grep 8018` rỗng (`exit 1`).

---

Lượt review này KHÔNG cho biết hành vi chọn tham số `hang_sao="homestay"` của model `gpt-6-luna` trong cuộc hội thoại thật; hướng rộng hơn: phần dữ liệu sạch, phân tách lịch khách sạn ↔ danh mục Homestay và giao diện `#/cho-o` đã đạt cổng kiểm 0 đồng và sẵn sàng để chủ dự án tự kiểm thêm trên bản chạy thật.
