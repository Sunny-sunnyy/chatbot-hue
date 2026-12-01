# Tổng hợp phiên chiều `01/12/2026` (`main @ 4c854a70`)

## 1. Đã hoàn thành & đưa vào `main`
- **Nghiên cứu 3 tuần AI FDE & Review cấu trúc `hue_rag` (`0 USD`):** tổng hợp trọn 15 summary + 20 bản đồ tuần/ngày + 12 nhánh/commit repo `undercover`, đối chiếu cấu trúc thật của `hue_rag` và kiểm chứng độc lập 4/4 báo cáo tại `data/nghien_cuu_fde_2026-12-01/01..04`.
- **`08ea221a` — Chuẩn hoá quy trình review & ngữ cảnh (`0 USD`, qua `@verifier`):** tạo `session_prompt/REVIEWER.md` (thứ tự đọc bối cảnh, tư thế `request changes` + review mù, 10 nhóm kiểm đếm được, khuôn 3 giỏ + phản biện 2 chiều) và gắn con trỏ ở `AGENTS.md`, `START_SESSION.md` (kèm quy tắc `/compact` ở `35–50%` trong `/swarm`), `WORKFLOW.md`, `skills/risk-gated-agent-review/SKILL.md`.
- **`4c854a70` — Vá 5 lỗi Giỏ 1 & Hỏi bằng ảnh đi thẳng (`0 USD`, qua `@reviewer` theo `REVIEWER.md`):**
  1. Bọc `self._state_lock` cho đủ 9 method thiếu ở `backend/api/conversations.py`, thêm `co_nhap_lap_lich`, chặn cookie lạ tạo key rác trong `_locks`; đổi `backend/api/routes/hoan_tac.py` sang `async def` giữ `store.lay_lock(cid)`.
  2. Tách helper `_can_khoa_cuoc` ở `backend/api/routes/chat.py` khoá cả luồng `lap_lich_tu_do` trên `/api/chat` và `/api/chat/stream`.
  3. Chuyển **Hỏi bằng ảnh** về thẳng kiểu ChatGPT/Gemini web (`HoiBangAnh.jsx`, `chat.jsx`, `GioiThieu.jsx`, `index.css`): gửi ảnh kèm câu hỏi tự nhận diện và trả lời ngay, bỏ hẳn dòng đoán đầu bong bóng, nút `Hỏi lại với:`, thẻ chọn tên lúc bận và 3 CSS chết; dọn sạch `"có thể sai"`/`"kho tư liệu"`/`"trong kho"`/`"từ kho"`/`"bài kho"` trên UI mặt tiền và `backend/api/lich_pptx.py:19`.
  4. Ẩn link footer `#/ban-do` ở `frontend/src/App.jsx:269` khi tắt tính năng bản đồ.
  5. Thêm `ConfigDict(extra="forbid")` vào 6 lớp `SuaLichOutput*` ở `backend/llm/generator_openai_full_corpus.py`.
  6. Bổ sung `backend/tests/test_gio1_fixes.py` + dựng lại `frontend/dist/` (`240 passed, 2 deselected` offline).

## 2. Kiểm chứng Qdrant & E2E trước cho buổi test tối của Hiếu
- `ops.preflight --profile demo-local --strict-demo`: **ĐẠT `7/7`** · Pytest phụ thuộc Qdrant (`4` file): **`61 passed, 1 deselected`** (`0 USD`).
- E2E Chromium thật qua `playwright.sync_api` phủ `0, 1, 2.4 → 9` (`data/e2e_2026-12-01_ket_qua.md`): **`19` lượt `chat_metrics`**, **`$0,02042`** (~`511` đồng), `median_ms = 4.479,8 ms`, **`0` lỗi `500`**, **`0` `Traceback`**, **`0` `pageerror`**.
- **Trạng thái máy khi kết phiên:** Qdrant `:6335` giữ nguyên bật sẵn `9.540` điểm; server tạm `:8010` đã tắt; thư mục `/tmp/undercover_study` & `/tmp/ai_fde_summaries/` đã dọn.

## 3. Việc để sang phiên sau
- Đón kết quả Hiếu test tối `01/12` (`Sao chép lịch`, Hỏi ảnh mới, chốt câu Trang chủ & `#34 Nhà nghỉ Mỹ Lem`).
- Xử lý mục **`4.2–4.3` (Lập lịch câu tự do)** và đồng bộ 4 chỗ lệch trong `guides/KICH_BAN_TEST_E2E_TOAN_BO_DU_AN.md` (`1.1`, `1.2`, `4.2–4.3`, `7.1`).
- Đồng bộ `bai_hoc/giao_trinh/` (`p29` + `01/12`) → chấm Bộ B niêm phong (`1` lần) → Docker local `02` → AWS `01 → 05`.
