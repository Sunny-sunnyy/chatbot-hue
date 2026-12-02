# Bàn giao hiện tại — hue_rag (`13:51 02/12/2026`, Kết phiên sau test tay `02/12`)

## Phiên sau đọc trước (bắt buộc)
1. Đọc theo thứ tự `session_prompt/START_SESSION.md` → `HIEN_TRANG.md`, `VIEC_DANG_MO.md`, `data/bo_nho_agent/MEMORY.md`, `session_prompt/sessions/STATUS_A.md`.
2. Đọc trọn hồ sơ chẩn đoán test tay hôm nay: `data/test_tay_2026-12-02/TONG_HOP_TEST_TAY_VA_CHAN_DOAN.md` (kèm `10` ảnh `report_agent/2026-12-02/ảnh hiếu gửi/1.png`–`10.png` và log đã sao lưu tại `data/test_tay_2026-12-02/`).
3. Chốt **4 quyết định sản phẩm** với chủ dự án ở đầu phiên sau (không tự sửa code trước khi chốt, đặc biệt vì có 2 mục mở lại quyết định cũ ở `HIEN_TRANG.md` mục 4), rồi **nhắc chủ dự án gõ `/swarm`** để sửa gộp 4 cụm trong `1` đợt sạch trước khi đóng băng và chấm Bộ B.

## 1. Mốc mã nguồn, log & chi phí thật ngày `02/12`
- **Bản mã nguồn:** `main @ 6119266d` (cộng bản commit tài liệu bàn giao kết phiên này), tag lùi `truoc-refactor-2a-2026-12-01` tại `e24250dd`.
- **Trạng thái máy khi kết phiên (`13:51 02/12`):** chủ dự án vẫn giữ nguyên Qdrant `:6335` và uvicorn `:8010` đang chạy từ `scripts/bat_he_thong.sh` (**không** chạy lại script đó khi chưa cần kẻo xoá trắng `/tmp/hue_rag_*_8010.log`).
- **Bản sao lưu log buổi test tay (`11:24–13:41 02/12`) tại `data/test_tay_2026-12-02/`:**
  - `hue_rag_pipeline_8010.log` (`1.366` dòng)
  - `hue_rag_server_8010.log` (`620` dòng)
  - `application_2026-12-02.log` (`716` dòng)
  - `application_test_tay_1124_end.log` (`58` dòng: `39` `chat_metrics`, `3` `so_tay`, `3` `slide_designer`, **`$0,041263 USD`**, `0` `Traceback`).
- **Trần OpenAI hiện tại:** **`$1,00 USD`**.

## 2. Tóm tắt 4 cụm cần sửa sau test tay & 4 quyết định mở

- **4 cụm đã xác minh nguyên nhân gốc (`TONG_HOP_TEST_TAY_VA_CHAN_DOAN.md` mục 2):**
  - **Cụm 1 (UI, lưu trú & xuất tệp):** lệch icon `Chỗ ở Huế` (`Song.jsx:44,75-76`); textarea chat cố định `rows={1}` (`chat.jsx:463`); bỏ nút `Chép mẫu hỏi phòng` (`ChoO.jsx:61`, `LichV2.jsx:321,386`); cải tạo trang Lên kế hoạch theo bố cục ngang gọn & câu chữ thân thiện kiểu `6.png` + thêm Homestay + đưa nút sửa yêu cầu lên đầu thẻ lịch (`8.png`); sửa lỗi chung link Agoda/Traveloka/Booking trên `176` cơ sở (`itinerary_lodging.py:76-158`); bỏ `.ics`; gọt câu chữ nội bộ ở `9.png` / Hồ sơ / Sổ tay; bỏ `Dựng lại` & thay `In / Lưu PDF` (`10.png`).
  - **Cụm 2 (Harness hỏi đáp & tra web):** sửa lỗi câu nhiều đối tượng (`"Kể chi tiết lịch sử 7 lăng tẩm triều Nguyễn ở Huế"`, kho đủ 8 bài nhưng chạm trần 3 lượt `tim_kho` rồi vứt bằng chứng để từ chối trắng và tra web); ẩn khối web khi câu tóm tắt web khẳng định không xác nhận đối tượng hỏi (`Cơm Hến Siêu Nhân` ra `Quán Nở`); siết `ROUTER_INSTRUCTIONS` không kéo `"giá vàng hôm nay bao nhiêu"` vào `tro_ly_hue`.
  - **Cụm 3 (Bảng điểm & sửa lịch liên mạch):** bổ sung các quán cà phê/điểm nổi bật từ `24` bài kho vào bảng điểm lịch (`CỦI Coffee`, `Đề-Pô Cafe`… chưa có trong `diem_v16.json` gồm 47 điểm / 4 quán cà phê); truyền 1–2 lượt lịch sử chat vào `sua_lich` + đồng bộ gợi ý trong bảng lịch để `"vậy đổi đi"` chạy được; đổi chặn cứng `"quá kín"` (`Đồi Thiên An`) sang hỏi người dùng chọn hướng; từ chối thẳng ngoài Huế cho `"Thêm một ngày đi Nha Trang vào lịch"`.
  - **Cụm 4 (Mở lại quyết định cũ — hỏi lại khi thiếu thông tin):** bỏ tự mặc định `2 người lớn · đi cân bằng` (`5.png` `"gia đình"`, `"nhóm bạn"`) và câu từ chối ngắn `"Đặt giúp mình 2 phòng..."` để hỏi bổ sung tiêu chí + gợi ý từ dữ liệu thật.
- **4 câu cần hỏi chủ dự án chốt ở đầu phiên sau (`TONG_HOP_TEST_TAY_VA_CHAN_DOAN.md` mục 3):**
  1. Định dạng xuất file cho Sổ tay (`pptx` / `pdf` / `docx`) & có áp bỏ `Dựng lại` + `In / Lưu PDF` sang cả Hồ sơ theo chủ đề không?
  2. Đồng ý thay Agoda/Traveloka lỗi bằng `Bản đồ` + `Tìm giá & đặt phòng` (Google Search/Hotels) + `Trang web` chính chủ (nếu có) không?
  3. Chốt bố cục ngang mới của trang Lên kế hoạch (`6.png` kết hợp bản sắc Sông Hương, giữ 5 sở thích kho + Homestay + chọn nhóm đi) — có thêm/bớt ô nào không?
  4. Chốt cách hỏi lại khi thiếu thông tin (Cụm 4) & hỏi chủ dự án có test thêm Phần 6 (Bản đồ) / Phần 7 (Hỏi bằng ảnh) trước khi bật `/swarm` không?
