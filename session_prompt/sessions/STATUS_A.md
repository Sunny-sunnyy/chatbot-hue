# Trạng thái Session A (`Điều phối`, `15:48 01/12/2026` — Kết phiên chiều `01/12`, `main @ 4c854a70`)

## 1. Đang ở đâu
- Hoàn tất nghiên cứu 3 tuần AI FDE (`data/nghien_cuu_fde_2026-12-01/01..04`, `0 USD`), tạo `session_prompt/REVIEWER.md` + quy tắc `/compact` (`08ea221a`), và gộp nhánh sửa 5 lỗi Giỏ 1 + nâng cấp Hỏi bằng ảnh đi thẳng kiểu ChatGPT/Gemini web + dọn sạch chữ sót `p29` (`4c854a70`, qua `@reviewer` theo `REVIEWER.md`).
- Đã kiểm chứng toàn diện trước buổi test tối của Hiếu: `240` pytest offline PASS + `ops.preflight 7/7` + `61` pytest Qdrant PASS (`0 USD`) + dựng mới `frontend/dist/` + chạy E2E Chromium thật phủ `0, 1, 2.4 → 9` (`19` lượt, **`$0,02042`**, `0` lỗi 500/`Traceback`, lưu tại `data/e2e_2026-12-01_ket_qua.md`).
- Để riêng mục `4.2–4.3` (Lập lịch câu tự do) và cập nhật `guides/KICH_BAN_TEST_E2E_TOAN_BO_DU_AN.md` sang phiên sau theo quyết định của Hiếu.

## 2. Thứ đang chạy & Vệ sinh máy (`WORKFLOW.md §8`)
```text
15:48 01/12/2026
/home/minhhieu/hue_rag                                                                                                 4c854a70 [main]
/home/minhhieu/.gemini/antigravity-cli/worktrees/0c49d654-63c9-4f44-a1a0-270490f70071/swarm-backend-trace-00a6272b     6f53cce2 [p29-backend-trace]
/home/minhhieu/.gemini/antigravity-cli/worktrees/0c49d654-63c9-4f44-a1a0-270490f70071/swarm-diagram-builder-7a498e52   6f36b423 [p29-pipeline-diagrams]
/home/minhhieu/.gemini/antigravity-cli/worktrees/0c49d654-63c9-4f44-a1a0-270490f70071/swarm-ui-polish-669fd46c         0e27b21a [p29-ui-polish]
/home/minhhieu/.gemini/antigravity-cli/worktrees/564f23e7-108a-4ad2-b3ed-f1aefa76d45b/swarm-docs-bc26ca85              c52d05bf [p28-giao-trinh-ui-bando]
/home/minhhieu/.gemini/antigravity-cli/worktrees/564f23e7-108a-4ad2-b3ed-f1aefa76d45b/swarm-homestay-scraper-ad03af2f  5b44b3a0 [p28-homestay-huetripo]
/home/minhhieu/.gemini/antigravity-cli/worktrees/564f23e7-108a-4ad2-b3ed-f1aefa76d45b/swarm-map-upgrade-85a5d32b       93f84ce0 [p28-ban-do-nang-cap]
/home/minhhieu/.gemini/antigravity-cli/worktrees/564f23e7-108a-4ad2-b3ed-f1aefa76d45b/swarm-ui-chat-motion-c1581506    ad202994 [p28-ui-chat-hieu-ung]
/home/minhhieu/.gemini/antigravity-cli/worktrees/67e5ac21-883b-4e56-ab48-dc2cd6cae76f/swarm-deploy-docs-d20ff435       239f1796 [p27-deploy-docs]
/home/minhhieu/.gemini/antigravity-cli/worktrees/67e5ac21-883b-4e56-ab48-dc2cd6cae76f/swarm-deploy-infra-bea3eb57      dc142f1d [p27-deploy-infra]
/home/minhhieu/.gemini/antigravity-cli/worktrees/7d433421-e042-4c54-a1a0-270490f70071/swarm-backend-5042546d           fc9bd90d [p26-b-dot9-fix62]
/home/minhhieu/.gemini/antigravity-cli/worktrees/7d433421-e042-4c54-a1a0-270490f70071/swarm-docs-a78826b9              ce805c60 [p26-d-giao-trinh-fix62]
/home/minhhieu/.gemini/antigravity-cli/worktrees/7d433421-e042-4c54-a1a0-270490f70071/swarm-frontend-ff951c28          d921de32 [p26-c-dot9-fix62]
/home/minhhieu/.gemini/antigravity-cli/worktrees/c93a6947-0c77-4cbd-9785-01b9a732a5ab/swarm-backend-828cf228           f9f2a2e2 [p27-fix2-bo-a]
/home/minhhieu/.gemini/antigravity-cli/worktrees/c93a6947-0c77-4cbd-9785-01b9a732a5ab/swarm-deploy-docs-20e9e01f       d91aafe6 [p27-e2e-test-guide]
/home/minhhieu/.gemini/antigravity-cli/worktrees/c93a6947-0c77-4cbd-9785-01b9a732a5ab/swarm-deploy-infra-58cc7876      94cb9747 [p27-fix2-deploy-infra]
NO_TMP_HR
LISTEN 0 4096 127.0.0.1:6335 0.0.0.0:*
```
- Qdrant `:6335` đang bật sẵn (`9.540` điểm) cho Hiếu test tối nay; cổng `8010` và các cổng `80xx` khác đều trống.
- Đã xoá `/tmp/undercover_study`, `/tmp/ai_fde_summaries/` và toàn bộ file tạm test E2E.

## 3. Việc giao / trạng thái worker `/swarm`
- Toàn bộ 6 worker (`doc-summary`, `doc-undercover`, `review-huerag`, `verifier`, `reviewer`, `monitor`) ở trạng thái `waiting`; giữ nguyên 15 worktree cũ tới khi Hiếu duyệt xoá.

## 4. Thay đổi cấu hình & chi phí
- `backend/config/settings.yaml`: không đổi (`76` mở / `9` tắt, `gpt-6-luna`).
- Phí OpenAI cả phiên `01/12`: **`$0,02042`** (~`511` đồng) cho `19` lượt E2E thật trên trình duyệt (nghiên cứu, `REVIEWER.md`, vá Giỏ 1 và `301` ca pytest đều `0 USD`).

## 5. Bẫy ghi nhận (cho `SO_CAI_TIEN_CACH_LAM.md`)
- Playwright MCP lỗi thiếu `/opt/google/chrome/chrome` ⇒ chạy E2E trình duyệt thật ổn định qua Python `playwright.sync_api` + `chromium-1208` đã có trong `.venv`.
- Chạy pytest/build trên worktree tạm phải nối symlink `data/`, `.venv/`, `frontend/node_modules` và gỡ trước khi commit; cookie cuộc là `CONVERSATION_COOKIE = "hue_conversation"` (không phải `"hue_cid"`).
- Mục `4.2–4.3`: câu mẫu `4.2` trong guide thiếu chữ `"lịch/kế hoạch"` nên không trúng `co_the_lap_lich`, còn câu `4.3` khi đã có lịch rẽ sang `sua_lich_v2`.

## 6. Việc dở / Tồn đọng sang phiên sau
- Đón kết quả Hiếu test tối `01/12`, xử lý mục **`4.2–4.3` (Lập lịch câu tự do)**, cập nhật `guides/KICH_BAN_TEST_E2E_TOAN_BO_DU_AN.md` (`1.1`, `1.2`, `4.2–4.3`, `7.1`), đồng bộ `bai_hoc/giao_trinh/` (`p29` + `01/12`) → chấm **Bộ B niêm phong** (`1` lần) → Docker `02` → AWS `01 → 05`.

## 7. Ghi chú mở phiên mới
- Mở bằng `START_SESSION.md` vai **A**; đọc `HIEN_TRANG.md`, `VIEC_DANG_MO.md`, `CURRENT_HANDOFF.md`, `data/bo_nho_agent/MEMORY.md`.
