# Bàn giao hiện tại — hue_rag (`18:59 04/12/2026`, KẾT PHIÊN — XONG ĐỀ BÀI 02 & 03 CARBON HIGH + CHỐT PHƯƠNG ÁN B DEPLOY AWS `$100`)

## Phiên sau đọc trước (bắt buộc)
1. Đọc theo thứ tự `session_prompt/START_SESSION.md` → `HIEN_TRANG.md`, `VIEC_DANG_MO.md`, `data/bo_nho_agent/MEMORY.md`, `session_prompt/sessions/STATUS_A.md`.
2. **Mốc code sản phẩm mới nhất:** `origin/main` (code tại `b4d24ead` — đã gộp **Gói Vá B** lên trên tag `freeze-2026-12-04 @ 8765110c`; chưa sửa thêm code/deploy nào trong phiên DevOps).
3. **Bước kế tiếp ngay:**
   - Đã có sẵn kết quả **Đề bài 03** (`data/danh_gia_carbon_2026-12-04/KET_QUA_03_DEVOPS_DEPLOY.md`), đặc tả **Phương án B Deploy AWS `$100` Credit đã chốt** (`data/danh_gia_carbon_2026-12-04/KE_HOACH_DEPLOY_AWS_100USD_PHUONG_AN_B.md`) và kết quả **Đề bài 02** (`data/danh_gia_carbon_2026-12-04/KET_QUA_02_DINH_HUONG_NANG_CAP.md`).
   - Sau khi Hiếu chạy nốt **Đề bài 01 E2E** vào nửa đêm (`<= $1,00 USD` → `KET_QUA_01_DANH_GIA_E2E.md`): phiên sau tổng hợp & đối chứng `0 USD` (`KET_QUA_01 + KET_QUA_02`), trình Hiếu chốt gói nâng cấp Agent/Harness/RAG/Eval, rồi thi công cùng **Phương án B Deploy AWS** khi Hiếu nói `"làm đi"`.

## 1. Tóm tắt Gói Vá B & Công việc cuối ngày `04/12/2026` (`16:20 → 17:18`)
- **Gói Vá B (`p32-goi-va-b` → `origin/main @ b4d24ead`, 14 file):**
  - `be-fix-b` (`workspace: "share"`) triển khai 2 cụm:
    1. `B-P0-01` (Phương án A Hiếu chốt — gọn, không over-engineer): thêm `EMERGENCY_ANSWER` (`112/113/114/115`, không đưa vào `REFUSAL_ANSWERS`), `pick_route` đặt `emergency_by="router"` + `set_fixed(trace, EMERGENCY_ANSWER, "emergency")`, `chat_stream.py` miễn `tu_choi_kho` cho `"emergency"`, `assistant.py` xoá `sua_dong`/`goi_y_moi` khi có `fixed_outcome`, cập nhật `settings.yaml` và tests (`answer_turn`, `stream`, `parallel`, `sua_song_song`).
    2. `B-P1-01` (Harness & `goi_y_luu_tru`): `citations.py` gỡ nhãn `ltl.NHAN` đầu/cuối dòng kể cả Markdown mà không nuốt câu thiếu `[n]`; `lodging_recommendations.py` nhắc ngắn gọn gắn `[n]`, không nêu giá/còn phòng, giữ `NHAN`; `rewrite.py` bổ sung `_cuu_luu_tru_du_phong` giữ nguyên thẻ `luu_tru` (chặn `viet_lai_trich_dan_cau` chạy lại).
  - `reviewer-b` ngữ cảnh trắng (`workspace: "inherit"`): vòng 1 bắt `[P1]` kẽ hở `startswith` ở `citations.py` khi nhãn lưu trú đứng đầu dòng + `[P2]` ở `_eligible_sentence_rewrite`; `be-fix-b` vá ở `7baaeea`; vòng 2 **`APPROVED`** (`8/8 GOOD + 7/7 BAD PASS`, `162 passed`).
  - **Kiểm trên `main @ b4d24ead`:** `uv run pytest -q backend/tests/` → **`2.798 passed`** (5 lỗi thiếu key không nạp `.env` + 1 lỗi cũ có sẵn `test_wave8_generation.py:507`). Kiểm 4 câu công khai trên `:8019` (`$0,0087 USD`): `0 retracted`, `0 cit_cau_viet_lai`, khẩn cấp y tế -> `emergency` (`3,88s`), homestay sông Hương -> `8,15s`, khách sạn trung tâm -> `12,17s`, khách sạn kèm ngân sách `500k–1tr` -> không `retracted` nhưng vẫn rơi từ chối kho + web `17,41s` (giữ đủ 5 thẻ `luu_tru`). Đã tắt `:8019` sạch.
- **Bộ 3 đề bài Carbon High (`data/danh_gia_carbon_2026-12-04/`):**
  - `DE_BAI_01_DANH_GIA_E2E.md` (API + Playwright E2E, trần `$1 USD`, cổng `:8021`, nửa đêm)
  - `DE_BAI_02_DINH_HUONG_NANG_CAP.md` (`0 USD`, mở tối đa không bó hướng, gắn tên đề tài B2C RAG + đánh giá khách quan B2C vs yếu tố cận SaaS nhẹ, 4 skill AI FDE + AI SDLC + papers/repos 2025–2026, chạy ngay với `/swarm` 3 worker chỉ đọc)
  - `DE_BAI_03_DEVOPS_DEPLOY.md` (`0 USD`, mở tối đa không bó nền tảng, Cloudflare vs VPS vs AWS vs PaaS & nền tảng khác + embedding local vs API, chạy 1 phiên đơn)
- **Đề tài đăng ký (`17:20 04/12`):** *Xây dựng ứng dụng hỗ trợ trải nghiệm văn hóa và du lịch Huế dựa trên Retrieval-Augmented Generation* (ứng dụng B2C RAG công khai; không biến thành B2B SaaS thu phí/đa thuê bao).


## 2. Hoàn tất Đề bài 03 DevOps (`0 USD`) & Chủ dự án chốt Phương án B Deploy AWS `100 USD` Credit (`17:21 → 18:59`)
- **Đề bài 03 (`KET_QUA_03_DEVOPS_DEPLOY.md`, `0 USD`, `0` sửa code):** Hoàn tất so sánh chi tiết 5 nhóm nền tảng (Cloudflare Containers/Workers/R2/DO, Qdrant Cloud, VPS Singapore Hetzner/OVH/DO/Vultr, AWS `deploy/01 → 05` & Lightsail, Fly.io/Railway/Render/Google Cloud Run) theo 3 mức tải và phân tích nút thắt `e5-small` cục bộ (`3,5 GB`) vs ONNX vs OpenAI Embedding API.
- **Kiểm toán chuyên sâu `deploy/01 → 05` trên tài khoản AWS `$100` credit đã có sẵn & Quyết định `CHỦ DỰ ÁN XÁC NHẬN`:**
  - Chủ dự án xác nhận đã có tài khoản AWS riêng kèm **`100 USD` credit** và chốt chọn **Phương án B** (chỉ ghi hồ sơ đầy đủ tại `data/danh_gia_carbon_2026-12-04/KE_HOACH_DEPLOY_AWS_100USD_PHUONG_AN_B.md`, chưa sửa code hay `deploy/`):
    1. **Gói B.1 (`backend/`):** Lưu bền `ConversationStore` + cache Hồ sơ xuống `SQLite WAL` (`/srv/hue/state/hue_state.sqlite3`) chỉ khi đặt `HUE_STATE_DB_PATH` (quy đổi TTL `monotonic` sang Unix epoch, JSON thuần cho `tuple`, cục bộ `0700`, không tải lên mây) + tách `_file_counts` & đuổi LRU cho `DailyRateLimiter`.
    2. **Gói B.2 (Sao lưu góp ý):** Ghi riêng `feedback_events.jsonl` (`chat_bao_sai` + `chat_feedback`, `0` PII) và đồng bộ lên `s3://hue-rag-artifacts-*/feedback-backups/*`, tải về máy trước khi chạy phá sạch ở Guide 7.
    3. **Gói B.3 (`deploy/01 → 05`):** Bỏ layer `chown` trùng `497 MB` + nhị phân `uv` (`56,8 MB`) trong `Dockerfile`; mở rộng tầng `04` CloudWatch đo đủ 5 nguồn OpenAI (`so_tay`, `ho_so`, `anh_metrics`, `slide_designer`) + đưa `/health` ra trước `auth.caddy`; nâng trần IP mặc định `200/1000` chống `429` Wi-Fi phòng bảo vệ; thêm cặp lịch `auto_stop` `23:30` / `auto_start` `07:00` + dời IAM Role lịch về tầng `01`; sửa regex `variables.tf:39` mở khoá dòng máy AWS Free Plan `c7i-flex.large` (`4 GiB`) / `m7i-flex.large` (`8 GiB`), chờ Qdrant `green`, và hướng dẫn cài `session-manager-plugin` + tên miền `.id.vn` miễn phí.
