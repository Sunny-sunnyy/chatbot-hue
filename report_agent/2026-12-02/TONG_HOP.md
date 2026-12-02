# Tổng hợp phiên 02/12/2026 (Test tay & Chẩn đoán trước đợt sửa cuối local)

> Cập nhật: `13:51 02/12/2026` (giờ `date`). Bản đang chạy trên máy chủ dự án lúc test: `main @ 6119266d` (`gpt-6-luna`, Qdrant `:6335`, server `:8010`).

## 1. Kết quả kiểm chứng và lưu log test tay

- **Phạm vi chủ dự án đã test:** từ Phần 0 đến Phần 5 & một phần Phần 8 (Trang chủ, Khung nổi, Hỏi đáp kho, An toàn/tiêm lệnh, Lập lịch tự do, Trang Lên kế hoạch, Sửa lịch, Chỗ ở, Khám phá, Sổ tay); chưa hoàn tất bấm hết Phần 6 (Bản đồ), Phần 7 (Hỏi bằng ảnh), Phần 8.4–8.5.
- **Số liệu log thật (`11:24–13:41 02/12/2026`):** `39` lượt hỏi đáp/lịch (`chat_metrics`), `3` lượt dựng Sổ tay (`so_tay`), `3` lượt thiết kế slide (`slide_designer`); tổng chi phí OpenAI của buổi test tay là **`$0,041263 USD`** (dưới trần `$1,00 USD`).
- **Kho lưu log đầy đủ ngoài Git (`data/test_tay_2026-12-02/`):**
  - `hue_rag_pipeline_8010.log` (`1.366` dòng)
  - `hue_rag_server_8010.log` (`620` dòng)
  - `application_2026-12-02.log` (`716` dòng)
  - `application_test_tay_1124_end.log` (`58` dòng)
  - Hồ sơ chẩn đoán chi tiết từng ca & `file:dòng`: `data/test_tay_2026-12-02/TONG_HOP_TEST_TAY_VA_CHAN_DOAN.md`
  - Bộ `10` ảnh chụp màn hình của chủ dự án: `report_agent/2026-12-02/ảnh hiếu gửi/` (`1.png`–`10.png`).

## 2. Tóm tắt 4 cụm vấn đề đã xác minh nguyên nhân gốc

| Cụm | Vấn đề đã thấy (ảnh / log) | Nguyên nhân gốc trong code / dữ liệu |
|---|---|---|
| **1. Giao diện, lưu trú & xuất tệp** | `1.png` lệch icon `Chỗ ở Huế`; `3.png` ô nhập chat 1 dòng không giãn; `4.png` nút `Chép mẫu hỏi phòng` thừa; `6.png` & `8.png` trang Lên kế hoạch câu hỏi chưa thân thiện & nút sửa bị đẩy xuống đáy; `7.png` link Booking/Agoda/Traveloka lỗi chung; bỏ `.ics`; `9.png` câu chữ còn mang tính nội bộ; `10.png` Sổ tay nên bỏ `Dựng lại` và thay `In / Lưu PDF` | `Song.jsx` đặt `T_RONG[4]=0.80` đúng khúc cua sông `250 px`; `chat.jsx` cố định `rows={1}`; `itinerary_lodging.py` dùng mẫu URL tìm kiếm Agoda/Traveloka sai cấu trúc hiện hành và ghép tiền tố `"Khách sạn ..."` trên Booking; `LichV2.jsx` đặt nút sửa biểu mẫu ở cuối trang và ẩn `.ics` khi trống ngày đi; `KhamPha.jsx`/`HoSo.jsx`/`SoTay.jsx` còn chữ nội bộ và nút `window.print()` / `Dựng lại`. |
| **2. Harness hỏi đáp & tra web** | Câu `"Kể chi tiết lịch sử 7 lăng tẩm triều Nguyễn ở Huế"` bị từ chối trắng dù kho có đủ `8` bài; `"Cơm Hến Siêu Nhân trên mặt trăng"` tự tra web ra Quán Nở; (rà thêm từ log) `"giá vàng hôm nay bao nhiêu"` bị kéo nhầm vào tìm kho + Serper | Hỏi gộp nhiều địa danh làm model gọi `tim_kho` chạm trần 3 lượt (`het_luot`), gặp `TOOL_LIMIT_TEXT` + luật từ chối đơn nên bỏ sạch > 40 đoạn đã tìm để từ chối trắng; `web_fallback.py` vẫn mở khối web khi kết quả chỉ nói phủ định; `ROUTER_INSTRUCTIONS` kéo câu hỏi "giá" thiếu tên tỉnh vào `tro_ly_hue`. |
| **3. Bảng điểm lịch & Sửa lịch liên mạch** | `2.png` không đổi được sang `CỦI Coffee` dù kho có `24` quán cà phê; chuỗi `"đề xuất quán gì"` → `"vậy đổi đi"` không đổi được lịch; `"đổi Đồi Vọng Cảnh thành Đồi Thiên An"` bị chặn cứng; `"Thêm một ngày đi Nha Trang"` không từ chối riêng ngoài phạm vi Huế | `diem_v16.json` (`47` điểm) chỉ có `4` quán cà phê (`CỦI Coffee` và `Đề-Pô Cafe` đều chưa có); `planning_service.py` gọi `sua_lich` không kèm lịch sử chat (`1 items`) còn trợ lý không gợi ý trong bảng lịch và không có công cụ sửa; `schedule_edit/apply.py` chặn cứng khi vượt ngưỡng buổi thay vì hỏi chọn hướng xử lý; `planning_service.py` chưa kiểm `co_dia_danh_ngoai_hue` để từ chối nhánh ngoài Huế. |
| **4. Mở lại quyết định cũ (hỏi lại khi thiếu thông tin)** | `"Đặt giúp mình 2 phòng khách sạn..."` từ chối ngắn, chưa gợi ý & hỏi lại tiêu chí; `5.png` `"Lên lịch Huế 3 ngày cho gia đình"` (và `"cho nhóm bạn"`) tự mặc định `2 người lớn · đi cân bằng` | `delegated_action_guard.py` thay cứng bằng 1 câu khuôn trỏ `#/cho-o`; `freeform_planning.py` chỉ hỏi khi thiếu `so_ngay` và tự điền mặc định các trường còn thiếu. |

## 3. Việc chờ đầu phiên sau

Chủ dự án có việc tạm dừng lúc `13:49 02/12` (giữ nguyên server `:8010` và Qdrant `:6335` đang bật trên máy). Đầu phiên sau sẽ chốt **4 quyết định sản phẩm** (định dạng xuất file cho Sổ tay; phương án thay 3 link OTA lỗi; bố cục ngang + tiêu chí cho trang Lên kế hoạch; cách hỏi lại khi thiếu thông tin & có test thêm Bản đồ/Ảnh không) trước khi bật `/swarm` sửa gộp `1` đợt rồi mới đóng băng và chấm Bộ B.
