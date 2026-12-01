# Tổng hợp ngày `01/12/2026` (`main @ 137d42d7` → kết phiên sẵn sàng mở Refactor Mức 2A)

## 1. Đã hoàn thành & đưa vào `main`
- **Nghiên cứu 3 tuần AI FDE & Review cấu trúc `hue_rag` (`0 USD`):** tổng hợp trọn 15 summary + 20 bản đồ tuần/ngày + 12 nhánh/commit repo `undercover`, đối chiếu cấu trúc thật của `hue_rag` và kiểm chứng độc lập 4/4 báo cáo tại `data/nghien_cuu_fde_2026-12-01/01..04`.
- **`08ea221a` — Chuẩn hoá quy trình review & ngữ cảnh (`0 USD`, qua `@verifier`):** tạo `session_prompt/REVIEWER.md` (thứ tự đọc bối cảnh, tư thế `request changes` + review mù, 10 nhóm kiểm đếm được, khuôn 3 giỏ + phản biện 2 chiều) và gắn con trỏ ở `AGENTS.md`, `START_SESSION.md` (kèm quy tắc `/compact` ở `35–50%` trong `/swarm`), `WORKFLOW.md`, `skills/risk-gated-agent-review/SKILL.md`.
- **`4c854a70` — Vá 5 lỗi Giỏ 1 & Hỏi bằng ảnh đi thẳng (`0 USD`, qua `@reviewer` theo `REVIEWER.md`):**
  1. Bọc `self._state_lock` cho đủ 9 method thiếu ở `backend/api/conversations.py`, thêm `co_nhap_lap_lich`, chặn cookie lạ tạo key rác trong `_locks`; đổi `backend/api/routes/hoan_tac.py` sang `async def` giữ `store.lay_lock(cid)`.
  2. Tách helper `_can_khoa_cuoc` ở `backend/api/routes/chat.py` khoá cả luồng `lap_lich_tu_do` trên `/api/chat` và `/api/chat/stream`.
  3. Chuyển **Hỏi bằng ảnh** về thẳng kiểu ChatGPT/Gemini web (`HoiBangAnh.jsx`, `chat.jsx`, `GioiThieu.jsx`, `index.css`), dọn sạch chữ sót `p29` trên UI mặt tiền & `backend/api/lich_pptx.py:19`.
  4. Ẩn link footer `#/ban-do` ở `frontend/src/App.jsx:269` khi tắt tính năng bản đồ; thêm `ConfigDict(extra="forbid")` vào 6 lớp `SuaLichOutput*`; thêm `backend/tests/test_gio1_fixes.py` + rebuild `frontend/dist/` (`240 passed` offline).
- **Kiểm Qdrant + E2E trước (`$0,02042`, `data/e2e_2026-12-01_ket_qua.md`):** `ops.preflight 7/7`, `61 passed` Qdrant (`0 USD`), `19` lượt Chromium thật `0, 1, 2.4 → 9` (`0` lỗi `500`/`Traceback`/`pageerror`).
- **`34d60218` — Xử lý mục `4.2–4.3` & Đồng bộ Guide E2E (`$0,000323`, qua `@reviewer` `0` Giỏ 1):**
  - `backend/llm/lap_lich_tu_do.py`: thêm `"hành trình"` giữ rào âm câu kể mơ hồ; mở rộng hẹp `_TAO_LICH_MOI` + `LAP_LICH_TU_DO_INSTRUCTIONS` nhận đổi ý / bỏ lịch cũ / làm lại từ đầu / `lịch ... mới|khác`, chặn sửa cục bộ về `sua_lich_v2`. Thêm `37` ca test mới (`80 + 29 + 19` pytest PASS, `0/176` Golden, `3/3` lượt thật `gpt-6-luna`).
  - `guides/KICH_BAN_TEST_E2E_TOAN_BO_DU_AN.md`: đồng bộ đủ 4 chỗ lệch (`1.1`, `1.2`, `4.2–4.3`, `7.1–7.3`).
- **`8e8f2a8b` — Đồng bộ giáo trình (`0 USD`, qua `@reviewer` `0` Giỏ 1):** cập nhật `28` file trong `bai_hoc/giao_trinh/` phủ `p29` + `01/12` + `4.2–4.3` (`0` từ `"cờ"`).
- **Nghiên cứu 2 tuần AI SDLC & Chốt khung kỹ thuật Refactor Mức 2A (`0 USD`, qua `@reviewer` `0` Giỏ 1):** đọc trọn `35/35` file (`9.288` dòng) và soi `13/13` ref repo `ed-donner/accountable`, hợp nhất với AI FDE thành bản thiết kế 5 chặng Mức 2A + quy chuẩn `150–400` dòng + cơ chế chạy song song Session A ↔ Session B tại `data/nghien_cuu_sdlc_2026-12-01/01..04`.

## 2. Trạng thái máy & chi phí ngày `01/12`
- Tổng chi phí OpenAI cả ngày `01/12`: **`$0,020743`** (`$0,02042` E2E + `$0,000323` kiểm `4.2–4.3`).
- Qdrant `:6335` và uvicorn `:8010` đang tắt; đã dọn sạch `/tmp/undercover_study`, `/tmp/ai_fde_summaries/`, `/tmp/ai_sdlc_docs`, `/tmp/ai_sdlc_accountable`. Bộ B niêm phong giữ nguyên chưa mở.

## 3. Việc để sang phiên sau
- Mở Session A mới làm **Refactor Mức 2A** (trần OpenAI `$5`, chốt PA1/PA2 đặt tên tiếng Anh, gắn tag mốc `main`, chạy `/tmp/hr_a_refactor_2a` theo 5 chặng) song song với **Session B** đi cùng Hiếu test trên `main` (`:8010`, ghi góp ý vào `data/nhan_xet_test_hieu_2026-12-01.md`).
- Sau khi `--squash` Mức 2A & xử lý nhận xét (nếu có): chấm Bộ B niêm phong (`1` lần) → Docker local `02` → AWS `01 → 05`.
