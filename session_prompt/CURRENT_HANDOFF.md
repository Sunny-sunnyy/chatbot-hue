# Bàn giao hiện tại — hue_rag (`17:34 04/12/2026`, KẾT PHIÊN — Gói Vá B `b4d24ead` + Bộ 3 Đề bài Carbon High)

## Phiên sau đọc trước (bắt buộc)
1. Đọc theo thứ tự `session_prompt/START_SESSION.md` → `HIEN_TRANG.md`, `VIEC_DANG_MO.md`, `data/bo_nho_agent/MEMORY.md`, `session_prompt/sessions/STATUS_A.md`.
2. **Mốc code mới nhất:** `origin/main @ b4d24ead` (đã gộp **Gói Vá B** lên trên tag `freeze-2026-12-04 @ 8765110c`).
3. **Bước kế tiếp ngay:** Hiếu chạy **Đề bài 02 & 03** Carbon High ngay (`0 USD`) và chạy **Đề bài 01** vào nửa đêm (`<= $1,00 USD`) → phiên sau đọc 3 báo cáo tại `data/danh_gia_carbon_2026-12-04/KET_QUA_01..03*.md`, lọc bằng kiểm chứng thật rồi trình Hiếu chốt hướng nâng cấp hệ thống & chọn nền tảng deploy (Cloudflare vs VPS vs AWS vs PaaS).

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
