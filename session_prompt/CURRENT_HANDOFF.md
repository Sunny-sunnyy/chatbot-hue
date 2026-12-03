# Bàn giao hiện tại — hue_rag (`04:48 04/12/2026`, Kết phiên sau hoàn tất Đánh giá Độc lập Toàn hệ thống bằng `Gemini 4 Carbon (High)`)

## Phiên sau đọc trước (bắt buộc)
1. Đọc theo thứ tự `session_prompt/START_SESSION.md` → `HIEN_TRANG.md`, `VIEC_DANG_MO.md`, `data/bo_nho_agent/MEMORY.md`, `session_prompt/sessions/STATUS_A.md`.
2. **Đọc báo cáo kiểm toán của `Gemini 4 Carbon (High)`:**
   - Bản chính thức đầy đủ (`129 KB`): `data/danh_gia_carbon_2026-12-03/KET_QUA_DANH_GIA_CARBON_HIGH.md`.
   - Bảng danh mục gốc `40` mục đã thẩm định chéo (`3 P0 · 26 P1 · 11 P2`) + lộ trình 3 gói vá: `data/danh_gia_carbon_2026-12-03/nhap_08_final_master_list.md` (kèm chi tiết từng mảng ở `nhap_01..07.md`).
3. **Bàn nhanh 2 quyết định nhỏ thuộc quyền chủ dự án (`M-P1-24` & `M-P2-01`)** và bật `/swarm` chia luồng thi công **Gói Vá A1 + A2** (FE/Map, BE RAG/Lập-Sửa lịch, Security/Deploy) → review chéo + xanh 100% `pytest` + Playwright → **Gói Vá A3** cập nhật giáo trình `bai_hoc/giao_trinh/` (`d`) → đóng băng chấm Bộ B → Docker `02` & AWS `01 → 05`.

## 1. Kết quả chính từ phiên `Gemini 4 Carbon (High)` (`23:38 03/12 → 01:07 04/12/2026`)
- **Phạm vi & Chi phí:** 1 Điều phối viên + 7 worker `/swarm` (`Carbon High` + `Neon XHigh`), **`0` file code/kho/cấu hình bị sửa**, tổng chi phí OpenAI thực tế **`$0,0648 USD`** (`dem_chat_metrics`: `72` lượt = `$0,0527` + 4 nguồn ngoài `chat_metrics`: `12` lượt = `$0,0121`; cộng Serper `~$0,0738` trên trần `$2,00–$2,50`).
- **3 lỗi `P0` bắt sống cần vá đầu tiên:**
  1. `M-P0-01` (`co.css:76-84`): Popup trên cả `TrangBanDo` & `BanDoLich` ở Dark Mode mặc định bị chunk lazy `leaflet.css` đè nền `#FFFFFF` làm chữ `#F4F1EA` tàng hình (`1,13:1`).
  2. `M-P0-02` (`HoiBangAnh.jsx:11`, `image_recognition.py:139`): Nút ảnh mẫu #1 *"Đại Nội Huế"* (`dai_noi.jpg`) bị `gpt-6-luna` nhận nhầm thành *"Lăng Tự Đức"* `2/2` lần, tự gửi câu mâu thuẫn `"Giới thiệu về Đại Nội Huế (Trong ảnh: Lăng Tự Đức)"`.
  3. `M-P0-03` (`hue-rag-deploy-policy.json` & `HUONG_DAN_AGENT_DEPLOY.md`): IAM thiếu `ssm:SendCommand` / `GetCommandInvocation` và chờ sai marker `/var/lib/hue-bootstrap.done` (thực tế `user_data` tạo `/var/log/hue-may-chu-san-sang`).
- **Các điểm đinh & bẫy tích hợp bắt buộc lưu ý khi vá:**
  - **1 dòng cứu 51 ghim lưu trú (`M-P1-06`):** `portal.py:443` đổi sang `_valid_coords(c.get("toa_do") or c.get("toa_do_uoc"))` sẽ đưa đủ `40/40` Homestay và `6` resort biển lên bản đồ (`166/176` cơ sở!).
  - **2 bài `pytest` đang đỏ trên `main` (`M-P1-17`):** `test_boundaries.py:155` (`delegated_action_guard.py` gọi private `_km_den`, `_loc_co_so_chi_tiet`) và `test_schedule_edit_evening.py:142` (`"ANH KAFE"` nay có trong `diem_v17`).
  - **2 dương tính giả ĐÃ BÁC BỎ (đừng sửa nhầm):** `F-RAG-11` (`web_fallback.py` đã có `<doan_trich_web>` Spotlighting & lọc Unicode) và `P1-UI-2` (`#/tro-ly` `overlapPx = 0` nhờ `.noi-dung > .khung:first-child` có W3C specificity `(0,3,0) > (0,2,0)`).
  - **2 bẫy thứ tự vá:** (a) Ở `M-P1-22` (`markdown.js`), **CẤM** áp `WEB_SANITIZE_OPTIONS` cho `renderAnswerHtml` vì sẽ phá link nội bộ `[trang Chỗ ở](#/cho-o)` — chỉ lọc allowlist `#/` + Booking/Google; (b) Ở `M-P1-24` (`dong_goi.sh`), **CHỈ** bật `HUE_MO_SO_TAY_HO_SO=1` sau khi đã vá xong `M-P1-19` & `M-P1-20` (rate-limit `.docx`, lock `/api/ho_so`, bỏ trừ oan `weight=8` trên cache hit).
