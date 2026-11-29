# Bàn giao hiện tại — hue_rag (`22:18 29/11/2026`, Kết phiên cuối ngày — Đã xong Deploy `01 → 05`, chấm Bộ A & tiếp nhận soát 6.2 Sol)

## Phiên sau đọc trước
- **Bối cảnh chốt lại cuối ngày `29/11` (cần làm tiếp đầu phiên sáng mai):**
  1. **Deploy AWS `01 → 05` đã gộp lên `main @ 85866b19`** và vừa nhận báo cáo soát độc lập **`gửi chatgpt/2026-11-29/KET_QUA_6_2_SOL_SOAT_DEPLOY_01_05.md`** (`GO sau khi vá P0`). Các lỗi thật đã đối chiếu trên mã nguồn nằm đầy đủ trong `VIEC_DANG_MO.md` §A.1 (nổi bật: `P0-3` dấu nháy đơn `'` tại `03/main.tf:105` chắc chắn lỗi AWS, `P0-1` kiểm Free/Paid plan `$100` + `allowed_account_ids`, `P0-2` IAM boundary/quyền `TestMetricFilter`/`aws ssm start-session`, `P0-4` kiểm Metric Filter & đồng bộ CWAgent, lệch keepalive Caddy `90s` vs Uvicorn `5s`, sai cổng `127.0.0.1:8000` ở Guide 4 `ops.preflight`, 4 placeholder lỗi bash, `day_ecr.sh`, `kiem_tra_sach_tai_nguyen.sh`).
  2. **Chạy & chấm mù Bộ A (`data/bo_kin_moi_2026-11-29/KET_QUA_CHAM_BO_A.md`, `$0,037017`):** `35` ca / `63` lượt → **`30 PASS / 4 PARTIAL / 0 FAIL / 1 HARD_FAIL` (`A-12`)**. Bắt được **2 dòng lỗi kỹ thuật thật** tại `backend/llm/assistant.py:2090,2578` (thêm `trace.emergency_by is None` để câu khẩn cấp không mở `tra_web` và không gắn dòng nhắc Lên kế hoạch; giữ nguyên quyết định bỏ số cấp cứu ngoài phạm vi của Hiếu).
  3. **Bộ B (`data/bo_kin_moi_2026-11-29/sealed/bo_b_final_sealed.jsonl`, `35` ca / `60` lượt):** **CHƯA TỪNG MỞ**, giữ niêm phong chờ chấm đúng `1` lần trên bản đóng băng cuối.
- **Việc ĐẦU TIÊN khi mở phiên sáng mai (QUAN TRỌNG — nói bằng lời đời thường, TUYỆT ĐỐI KHÔNG dùng thuật ngữ như `basic_auth`, `Cache-Control`, `sslip.io` với Hiếu):**
  - Hiếu bảo đi ngủ trước khi hiểu câu hỏi về mật khẩu cửa vào trang web (`P0-5`). Mở phiên sáng mai hỏi lại Hiếu thật ngắn gọn, dễ hiểu:
    1. *Khi đưa trang web lên mạng, Hiếu muốn đặt 1 cái mật khẩu cửa vào (chỉ Hiếu và giảng viên biết để vào, tránh người lạ hay máy tự động bấm vào đốt tiền OpenAI), hay muốn để mở cửa tự do ai bấm link cũng vào thẳng luôn?*
    2. *Nhắc nhẹ Hiếu xem trên tài khoản AWS `$100` mới là gói Free hay gói Paid (`P0-1`).*
  - Ngay khi Hiếu chốt 1 câu đó, triển khai vá một lượt trọn bộ `P0/P1` trong `deploy/` `01 → 05` + 2 dòng `assistant.py:2090,2578`, rồi chờ Hiếu test local (`scripts/bat_he_thong.sh`) và chấm Bộ B niêm phong.
