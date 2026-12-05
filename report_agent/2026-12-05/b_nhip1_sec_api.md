# Báo cáo Bước 1A (`p33-nhip1-sec-api`) — Nhịp 1 Bảo mật, API & Chống tràn

Cập nhật: `11:43 05/12/2026` (giờ `date`) — Chi phí API: `$0,00 USD`.

## 1. Bảng người dùng làm được / chưa làm được

| Hạng mục | Người dùng làm được gì sau bản sửa này | Còn chưa làm được / Ràng buộc |
|---|---|---|
| Chống giả mạo ngữ cảnh & Unicode tàng hình (`E2E-P0-01` / `SEC-05`) | Câu hỏi vào `/api/chat` và `/api/chat/stream` được lọc Unicode tàng hình ngay ở `ChatRequest` (gửi `\u200b` trả sạch `422` thay vì nổ `500`), đồng thời bọc thẻ `<cau_hoi_nguoi_dung>` và bóc nhãn giả `[Nguồn n]` / `Ngữ cảnh truy xuất:`. | Chưa kiểm trực tiếp qua mô hình OpenAI sống trên nhánh này (chờ smoke `1D` và đo cặp Nhịp 2). |
| Bảo vệ hạn ngạch & Cross-Site (`E2E-P0-02`, `SEC-03`, `SEC-06`) | Bấm lặp Sổ tay `409`, trúng cache Hồ sơ (`ma` hoặc `topic_code`), trúng `slide_cache` hoặc `AnswerCache` không bị trừ oan lượt ngày; `POST /api/conversation/new` và mọi `POST /api/*` chặn yêu cầu `Sec-Fetch-Site: cross-site` (`403`); góp ý `/api/bao_sai`, `/api/feedback` có trần 10 lượt/ngày/IP; `ConversationStore` ưu tiên đuổi phiên rỗng trước phiên có lịch. | Chỉ mới kiểm qua `TestClient` offline. |
| Cảnh báo an toàn & thẻ sửa lịch Sync/SSE (`E2E-P1-01`, `sua_the`) | `POST /api/chat` giữ nguyên cảnh báo bão lũ `112` kế thừa từ lịch đang lưu (`apply_safety_to_notice`), trả đủ trường `sua_the` và lưu `goi_y_moi` cả ở Sync lẫn SSE `/api/chat/stream`. | Phía LLM gán `trace.sua_the` cần kiểm khớp khi gộp cùng `p33-nhip1-llm-data` ở `1D`. |
| Hoàn tác lịch (`E2E-P1-02`) | Khi 2 điểm dùng chung 1 bài Markdown, `POST /api/lich/hoan_tac` đồng bộ lại toàn bộ chỉ số `[n]` trong `cau_muc` và `van_ban` khớp 1-1 với `nguon`, đồng thời giữ nguyên dòng dự báo thời tiết và chip `tinh_chinh`. | Cần kiểm thêm kịch bản trình duyệt thật sau khi gộp cùng `fe-ui` ở `1D`. |
| Lịch mẫu & Sổ tay (`portal.py`, `handbook.py`) | `/api/lich_mau` có đủ tọa độ điểm khi bật bản đồ; sự kiện `dan_y` của `/api/so_tay` (cả tạo mới và phát lại từ cache) có `lich_rev` và không đếm gộp dòng mùa mưa vào `so_dong_tro_an_toan`. | Chờ kiểm end-to-end với giao diện `#/len-ke-hoach` và `#/so-tay` ở `1D`. |
| Hỏi bằng ảnh (`E2E-P2-07`, `images.py`) | Upload ảnh dạng chunked thiếu `Content-Length` không còn bị chặn nhầm `413`; mọi lỗi của `/api/anh/ung_vien` trả đồng nhất khung chuẩn `{"error": {"code", "message"}}`. | Vẫn giữ tương thích cho request không mang header `Sec-Fetch-Site` và `Origin` (theo test cũ `curl`/test nội bộ). |

## 2. Chưa làm & Tự hoãn + lý do

- **Chưa làm trong bước 1A:** Không sửa phần dữ liệu/LLM (`diem_v17.json`, `usd_bo`, `check_fast.sh`) vì thuộc bước `1B` (`p33-nhip1-llm-data`); không chạy cả bộ `backend/tests/` (`2.798+` test) ở bước lẻ này mà để ở mốc gộp `1D`.
- **Tự hoãn:** Test `test_health_is_cached_and_ready_after_real_lifespan` trong `test_api_chat.py` bị loại khỏi lượt chạy offline (`-k "not test_health_is_cached_and_ready_after_real_lifespan"`) vì đòi `OPENAI_API_KEY` thật (trái nguyên tắc `$0,00 USD` của bước `1A`).
- **Ràng buộc đã giữ:** `0` chồng lấn file với `p33-nhip1-fe-ui` (`ba289205`) và `p33-nhip1-llm-data` (`29e94754`).

## 3. Phạm vi thay đổi trên nhánh `p33-nhip1-sec-api`

- Kế thừa từ `c956da2d`: `backend/api/app.py`, `backend/api/conversations.py`, `backend/api/docx_export.py`, `backend/api/rate_limit.py`, `backend/api/route_deps.py`, `backend/api/routes/profiles.py`, `backend/core/prompt_messages.py`.
- Hoàn thiện ở bước `1A`: `backend/api/routes/chat.py`, `backend/api/routes/chat_stream.py`, `backend/api/routes/undo.py`, `backend/api/routes/portal.py`, `backend/api/routes/images.py`, `backend/api/routes/handbook.py`, `backend/api/app.py` (format comment), `backend/api/rate_limit.py` (tách helper giảm complexity `C901`), `backend/tests/test_nhip1_sec_api.py` (mới), cập nhật assertion khớp hợp đồng mới ở `backend/tests/test_image_recognition.py`, `backend/tests/test_wave9_security_harness.py`, `backend/tests/test_wave9_concurrency_and_guards.py`, `backend/tests/test_portal_routes.py`, `backend/tests/test_sec_deploy_patches.py`.

## 4. Lệnh kiểm & đầu ra thật (trong worktree `/tmp/hr_1a`)

1. `VIRTUAL_ENV=/home/minhhieu/hue_rag/.venv uv run --active ruff check backend/api/ backend/core/prompt_messages.py backend/tests/test_nhip1_sec_api.py backend/tests/test_image_recognition.py backend/tests/test_wave9_security_harness.py backend/tests/test_wave9_concurrency_and_guards.py backend/tests/test_portal_routes.py backend/tests/test_sec_deploy_patches.py`
   - Đầu ra: `All checks passed!`
2. `VIRTUAL_ENV=/home/minhhieu/hue_rag/.venv uv run --active pytest -q -k "not test_health_is_cached_and_ready_after_real_lifespan" backend/tests/test_nhip1_sec_api.py backend/tests/test_image_recognition.py backend/tests/test_deploy_guards.py backend/tests/test_wave9_security_harness.py backend/tests/test_wave9_concurrency_and_guards.py backend/tests/test_schedule_edit_undo.py backend/tests/test_portal_routes.py backend/tests/test_api_chat.py backend/tests/test_chat_stream.py backend/tests/test_basket1_fixes.py backend/tests/test_itinerary_revision.py backend/tests/test_sec_deploy_patches.py backend/tests/test_docx_export_and_map.py backend/tests/test_trip_handbook.py backend/tests/test_topic_profiles.py backend/tests/test_feedback.py`
   - Đầu ra: `256 passed, 1 deselected, 1 warning in 103.35s (0:01:43)` (gồm `9/9` test mới tại `backend/tests/test_nhip1_sec_api.py`).

Phép này không kiểm giao diện React thật và không gọi model OpenAI thật · hướng rộng hơn: chạy đủ Playwright + 5 smoke trên `:8022` ở bước `1D` sau khi gộp cả 3 nhánh · đếm rẻ nhất tiếp theo: hoàn tất `1B` (`p33-nhip1-llm-data`) và kiểm mô phỏng `960` lịch `$0`.
