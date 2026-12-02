# STATUS_A — ghi đè `13:51 02/12/2026`

1. Đang dở: tổng hợp kết quả test tay ngày `02/12` của chủ dự án (trên `main @ 6119266d`) và lưu toàn bộ log + chẩn đoán trước đợt sửa hậu test tay (`VIEC_DANG_MO.md` mục `A.1`).
2. Đã soạn / đã review, chưa gộp: không có nhánh code mở; đã lưu trọn log & chẩn đoán tại `data/test_tay_2026-12-02/TONG_HOP_TEST_TAY_VA_CHAN_DOAN.md` và báo cáo `report_agent/2026-12-02/TONG_HOP.md`.
3. Việc kế + "xong khi": đầu phiên sau trình lại 4 câu hỏi chốt sản phẩm với chủ dự án (`VIEC_DANG_MO.md` mục `A.1`) → nhắc bật `/swarm` sửa gộp 4 cụm + review chéo + kiểm chứng thật → khoá bản đóng băng → chấm Bộ B → Docker → AWS.
4. Ai chờ mình ↔ mình chờ ai: chờ chủ dự án chốt 4 quyết định sản phẩm ở đầu phiên sau (và cho biết đã test nốt Bản đồ / Hỏi bằng ảnh hay chưa).
5. Câu treo: (1) Định dạng xuất file cho Sổ tay (`pptx` / `pdf` / `docx`) và có áp bỏ `Dựng lại` + `In / Lưu PDF` cho Hồ sơ theo chủ đề không; (2) Đồng ý thay Agoda/Traveloka lỗi bằng Bản đồ + Tìm giá & đặt phòng (Google Search/Hotels) + Trang web chính chủ; (3) Bố cục ngang mới trang Lên kế hoạch tham khảo `6.png` giữ 5 sở thích kho + Homestay; (4) Kiểu hỏi lại khi thiếu thông tin cho lập lịch tự do & câu đặt phòng.
6. Thứ đang chạy / rác:
   - Máy chủ dự án vẫn giữ nguyên Qdrant `:6335` và uvicorn `:8010` đang chạy từ `scripts/bat_he_thong.sh` (chủ dự án yêu cầu giữ nguyên không tắt; trong sandbox cô lập `ss -ltn` không thấy socket host).
   - Thư mục log sao lưu mới: `data/test_tay_2026-12-02/` (`2.760` dòng log; không vào git). Ảnh test của chủ dự án: `report_agent/2026-12-02/ảnh hiếu gửi/` (`1.png`–`10.png`).
   - `git worktree list`: cây chính `/home/minhhieu/hue_rag` (`6119266d [main]`) + `18` worktree `/swarm` cũ của các đợt `p26`–`p30` chờ chủ dự án duyệt xoá ở cuối đợt.
7. Bẫy của phiên:
   - Không chạy lại `scripts/bat_he_thong.sh` nếu chưa cần vì script sẽ xoá trắng `/tmp/hue_rag_*_8010.log` (bản log của buổi test `11:24–13:41` đã được sao lưu an toàn sang `data/test_tay_2026-12-02/`).
   - Chủ dự án yêu cầu mở lại 2 quyết định cũ trong `HIEN_TRANG.md` mục 4 (`freeform_planning` mặc định `2 người lớn`, `noi_that_lam_thay` từ chối ngắn, và bỏ `.ics` / `In / Lưu PDF` ở Sổ tay): không tự xây trước khi chủ dự án chốt đủ 4 câu hỏi ở đầu phiên sau.
