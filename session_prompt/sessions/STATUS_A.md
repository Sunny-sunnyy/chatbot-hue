# Trạng thái Session A (`Điều phối`, `22:18 29/11/2026` — Kết phiên cuối ngày)

## 1. Đang ở đâu
- Đã hoàn tất kết phiên cuối ngày `29/11/2026` sau khi gộp `deploy/` `01 → 05` lên `main @ 85866b19`, gửi & nhận phản hồi soát độc lập `KET_QUA_6_2_SOL_SOAT_DEPLOY_01_05.md` (`GO sau khi vá P0`), và chạy + chấm độc lập Bộ A (`30 PASS / 4 PARTIAL / 0 FAIL / 1 HARD_FAIL`, `$0,037017` — giữ kín hoàn toàn Bộ B).

## 2. Thứ đang chạy & Vệ sinh máy (`WORKFLOW.md §8`)
```text
/home/minhhieu/hue_rag                                                                                             ab9ae6e2 [main]
/home/minhhieu/.gemini/antigravity-cli/worktrees/67e5ac21-883b-4e56-ab48-dc2cd6cae76f/swarm-deploy-docs-d20ff435   239f1796 [p27-deploy-docs]
/home/minhhieu/.gemini/antigravity-cli/worktrees/67e5ac21-883b-4e56-ab48-dc2cd6cae76f/swarm-deploy-infra-bea3eb57  dc142f1d [p27-deploy-infra]
/home/minhhieu/.gemini/antigravity-cli/worktrees/7d433421-e042-4c54-a132-db834d3361df/swarm-backend-5042546d       fc9bd90d [p26-b-dot9-fix62]
/home/minhhieu/.gemini/antigravity-cli/worktrees/7d433421-e042-4c54-a132-db834d3361df/swarm-docs-a78826b9          ce805c60 [p26-d-giao-trinh-fix62]
/home/minhhieu/.gemini/antigravity-cli/worktrees/7d433421-e042-4c54-a132-db834d3361df/swarm-frontend-ff951c28      d921de32 [p26-c-dot9-fix62]
NO_TMP_HR
PORTS_CLEAN
```
- Qdrant `:6335` (`hue_full_corpus_7a2_e5_small_384`): `9.540` điểm; cổng `:8019` của Bộ A đã tắt sạch (`PORTS_CLEAN`); `git status` sạch.

## 3. Việc giao / trạng thái worker `/swarm`
- Toàn bộ worker (`sol-brief`, `deploy-infra`, `deploy-docs`, `eval-a`, `verifier`, `monitor`): đã xong việc, giữ ở trạng thái `waiting` (để giữ nguyên worktree/nhánh `p27-*` tới khi Hiếu duyệt xoá).

## 4. Thay đổi cấu hình & chi phí
- `settings.yaml`: giữ nguyên `76 MỞ / 9 TẮT`, `gpt-6-luna`, `anh.che_do_tu_choi: mac_dinh` (`A0`).
- Phí đợt khuya `29/11`: dựng `deploy/` `01 → 05` + đề bài 6.2 Sol (`0 USD`); chạy thật Bộ A `35` ca / `63` lượt trên `:8019`: **`$0,037017` USD** (`$0,032017` OpenAI + `$0,005000` Serper).

## 5. Bẫy ghi nhận (cho `SO_CAI_TIEN_CACH_LAM.md`)
- Câu hỏi chốt với Hiếu có kèm thuật ngữ (`basic_auth`, `Cache-Control`, `sslip.io`) khiến Hiếu không hiểu ("tôi không hiểu câu này") → phải hỏi bằng ngôn ngữ và ví dụ đời thường hoàn toàn.
- Dấu nháy đơn `'` trong mô tả EC2 Security Group (`03/main.tf:105`), lệch timeout keepalive `Caddy 90s` vs `Uvicorn 5s`, và `sed ... | bash -n` bắt lỗi `<placeholder>` trong guide.

## 6. Việc dở / Tồn đọng sang ngày mai
- Chưa vá cụm `P0/P1` của `deploy/` `01 → 05` và 2 dòng `assistant.py:2090,2578` (chờ sáng mai Hiếu chốt `P0-5` đặt mật khẩu web hay mở tự do và kiểm gói AWS Free/Paid `P0-1`).
- Chưa chạy `docker build` (Docker Desktop tắt), chưa chấm Bộ B niêm phong.

## 7. Ghi chú mở phiên mới
- Đọc đủ `HIEN_TRANG.md`, `VIEC_DANG_MO.md`, `CURRENT_HANDOFF.md`, `MEMORY.md`, hỏi Hiếu câu `P0-5` bằng 2 dòng đời thường siêu dễ hiểu + gói tài khoản AWS `P0-1`, rồi vá trọn gói và tiếp tục test local + chấm Bộ B.
