# STATUS_A — ĐÃ VÁ CODEX E2E V2 & ĐỒNG BỘ UI PHƯƠNG ÁN 1 (`11:42 09/12/2026`, `$0,00 USD` thêm)

1. Đang dở: Không còn việc code dang dở. Đã vá xong `F01–F04`, `F06`, `F10`, `F13` + đồng bộ UI Phương án 1, qua review độc lập Vòng 2 (`APPROVED`), gộp `--squash` vào `main`, dựng lại `frontend/dist` (`776ms`) và vượt `scripts/check_fast.sh` (`28 passed` in `14.96s`).
2. Đã hoàn thành trong trưa `09/12/2026`:
   - Tạo `report_agent/2026-12-09/`, gửi prompt QA v2 (13 nhóm + tự do khám phá + UI) cho Codex chạy trên `36b210f2` (`$0.158027505 USD`, 194 POST chat, 43 ảnh), sao lưu toàn bộ hiện vật & log từ `/tmp/codex_e2e_toan_dien_v2/` sang `data/codex_e2e_toan_dien_v2_2026-12-09/` (29 MB).
   - Vá Backend (`F03`, `F04`, `F06`) + unit tests (`presenter.py`, `itinerary_dining.py`, `conversations.py`, `messages.py`, `test_saved_itinerary_in_qa.py`, `test_previous_answer_memory.py`, `test_memory_answer_with_itinerary.py`, `test_schedule_edit_days_guard.py`).
   - Vá Frontend (`F01`, `F02`, `F10`, `F13`) + Đồng bộ UI Phương án 1 (`LichV2.jsx`, `chat.jsx`, `TrangBanDo.jsx`, `kp.css`, `gt.css`, `so_tay.css`) và cập nhật đặc tả `V2-10B` (`GET /api/lich/pptx`).
   - Reviewer độc lập Vòng 1 bắt 2 Major (`test_memory_answer_with_itinerary.py:47`, tương phản `.gt-dan` ở Light mode) + 1 Minor (`tom_tat_bua` phòng thủ trường thiếu) → đã vá hết, Vòng 2 `APPROVED` (`56 passed` + `check_fast` `28 passed`).
3. Việc kế tiếp + "xong khi":
   - Hiếu restart `:8010` (`scripts/bat_he_thong.sh`) để nạp `frontend/dist` & code mới, kiểm tra giao diện Light/Dark và retest các ca `F01–F04`, `F06`, `F10`, `F13` trước khi đóng băng mã nguồn dựng Bộ Thực Nghiệm Chương 4.
4. Ai chờ mình ↔ mình chờ ai: Chờ Hiếu restart `:8010` kiểm nhanh (và chốt có cần vá thêm `F09`/`F11` hay bắt đầu ngay Bộ Thực Nghiệm Chương 4).
5. Câu treo: 4 ảnh đại diện nhóm sạch (chưa có file); `terraform apply` AWS `$100`; cập nhật `bai_hoc/giao_trinh/` sau thực nghiệm Chương 4.
6. Thứ đang chạy / rác: Dọn sạch worktree `/tmp/hr_a_p37` và nhánh `p37-codex-v2-ui-fixes` ngay bước kế; server `:8010` + Qdrant `:6335` do Hiếu bật từ phiên sáng (không đụng tới).
7. Bẫy của phiên:
   - Worktree mới không tự có thư mục gitignored `data/` và `frontend/node_modules/` — khi test/build trong worktree nhớ symlink tạm và tháo symlink trước khi `git worktree remove`.
   - Khi kiểm tương phản Light mode với `--hero-scrim`, hero ngắn không có thanh tìm kiếm cao ở đáy (như `gt.css`) phải kéo dải tối scrim xuống qua phần chữ mô tả rồi mới fade xuống `#FAF8F4`.
