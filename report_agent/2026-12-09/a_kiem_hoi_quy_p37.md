# Kiểm Hồi Quy Sau Gói Vá `p37` (`a27e1087`) — Hệ Thống Thật `:8010`

- **Thời gian:** `12:22 09/12/2026` (giờ `date`)
- **Mục tiêu:** Xác minh trực tiếp trên server thật `http://127.0.0.1:8010` + Qdrant `:6335` (`9.540` điểm, bản `a27e1087`) toàn bộ 7 điểm vừa vá từ Codex E2E v2 (`F01–F04`, `F06`, `F10`, `F13`), đặc tả `V2-10B` (`GET /api/lich/pptx`) và giao diện Phương án 1 ở cả chế độ Sáng/Tối.
- **Hiện vật lưu ngoài git:** `data/kiem_hoi_quy_p37_2026-12-09/` (`api_summary.json`, `ui_summary.json`, `f06_partial_edit.json`, và 8 ảnh PNG trong `ui/`).
- **Chi phí thật (`scripts/dem_chat_metrics.py --sha a27e1087 --ca-luot-0-dong`):** `20` lượt (`18` chat `p50=2,82s` / `p95=7,15s`, `1` sổ tay, `1` slide code thuần `$0,00`), tổng **`$0,0129 USD`**.

## 1. Bảng kết quả kiểm hồi quy từng hạng mục

| Mục | Cách kiểm trên hệ thống thật `:8010` | Kết quả đo thật | Trạng thái |
|---|---|---|---|
| **F01** (tinh chỉnh 6–7 ngày) | Playwright desktop `1536×695`: `#/len-ke-hoach` → `7 ngày` → `Xếp lịch 7 ngày` → bấm chip `Nhẹ nhàng hơn` | Request mang `"so_ngay": "7"`, trả **HTTP 200** (hết 422) | **PASS** |
| **F02** (giữ 4 sở thích) | Playwright desktop `1536×695`: `3 ngày` + bật đủ 4 sở thích → `Xếp lịch 3 ngày` → bấm `Nhẹ nhàng hơn` | Request mang đủ 4 giá trị `["di_tich", "am_thuc", "thien_nhien", "le_hoi_nghe_thuat"]`, **HTTP 200** | **PASS** |
| **F03** (giờ tối nhẹ & ăn uống trong hỏi lịch) | API/SSE: tạo lịch 3 ngày có `tre_em: 1, lon_tuoi: true` → hỏi giờ tối ngày 1 & bữa ăn ngày 2 | Đáp ngày 1: `18:30`–`19:45` (hết lệch `22:00`); đáp ngày 2 nêu đúng `Bánh ép Huệ`, `Maison Trang 2`, `AEON Mall Huế` (`tu_choi_kho` không xuất hiện) | **PASS** |
| **F04** (`V2-02B` 6 lượt có `khoang_cach`) | API/SSE: chạy trọn chuỗi 6 lượt `V2-02B` cùng cookie | Lượt 6 tóm tắt đủ bà ngoại/ăn chay/bỏ Lăng Khải Định + giữ nguyên giờ tham khảo (`07:00`/`08:00`) & khoảng cách `4,8 km` / `13 phút` của Chùa Thiên Mụ | **PASS** |
| **F06** (sửa một phần không báo "lịch giữ nguyên") | API/SSE: lịch 2 ngày → `"Đổi sang kiểu đi nhẹ nhàng hơn, và nghỉ trưa lâu hơn mỗi ngày"` | 2 mục `duoc: true` + mục `duoc: false` ghi *"— các thay đổi ở trên vẫn đã được áp dụng."* (không còn *"lịch giữ nguyên"*) | **PASS** |
| **F10** (double-click gửi nhanh) | Playwright mobile `390×844`: `#/tro-ly`, double-click nút **Hỏi** cách `50 ms` | Phát đúng `1` POST, không hiện *"Đã dừng trả lời"*, trả lời hoàn chỉnh kèm nguồn | **PASS** |
| **F13** (nhãn popup Bản đồ) | Playwright desktop: `#/ban-do` → bật `Chỗ ở` → tìm `vinpearl` → mở popup | Đúng 2 link ngoài: `Tìm giá`, `Xem bản đồ` (không còn `Google Maps` / `Booking.com`) | **PASS** |
| **V2-10B** (`GET /api/lich/pptx`) | API: gọi `GET /api/lich/pptx` trên phiên có lịch 2 ngày | **HTTP 200**, `685.677 bytes`, đúng MIME `.pptx` | **PASS** |
| **UI Phương án 1** (Sáng/Tối) | Playwright + đọc trực tiếp ảnh chụp `trang_chu_light`, `kham_pha_light/dark`, `gioi_thieu_light`, `bai_viet_light`, `so_tay_light/dark` | `.hero-wrap` == `.kp2-dau` (`695 px`), ô tìm Khám phá Light `rgba(255, 255, 255, 0.94)`, chữ `.gt-dan` trên scrim tối đọc rõ, đầu trang Bài viết & Sổ tay Sáng hài hòa, Dark mode giữ nguyên | **PASS** |

## 2. Kết luận

**`GO`** cho việc **đóng băng mã nguồn và bước sang dựng Bộ Thực Nghiệm Chương 4** (toàn bộ 7 điểm vá từ Codex E2E v2 và gói đồng bộ giao diện Phương án 1 đều đã vượt qua kiểm tra trực tiếp trên hệ thống thật `:8010`). Các giới hạn đã chốt giữ nguyên (`F05`, `F07/F08/F12`) và theo dõi nhỏ (`F09`, `F11`) tiếp tục theo dõi / đo trung thực trong Chương 4.
