# STATUS_A — KẾT PHIÊN SẠCH (`22:38 08/12/2026`, `~$0,097 USD` tổng thực nghiệm < trần `$2,00 USD`)

1. Đang dở: **Không còn việc code nào dang dở.** Toàn bộ gói vá `P2QA-01..05`, 2 thực nghiệm đối chứng và bộ kịch bản E2E v2 đã qua review độc lập (`APPROVED`, Vòng 2), gộp squash vào `main @ 64a65c44`, build mới `frontend/dist` (`913ms`) và vượt `scripts/check_fast.sh` (`28 passed`).
2. Đã hoàn thành trong đợt tối `08/12/2026` (`~$0,097 USD`):
   - **Vá `P2QA-03/04/05` (`64a65c44`):** gỡ sạch Booking.com khỏi BE (`itinerary_lodging.py`, `lodging_recommendations.py`) và FE (`TheKhachSan.jsx`, `markdown.js`) còn 2 nút `Tìm giá` / `Xem bản đồ`; thêm `_sync_item_source_ids` trong `undo.py` giữ đủ `item["nguon"]` khi đổi mưa & hoàn tác; thêm câu từ chối thân thiện theo ngữ cảnh trong `chat.jsx`.
   - **Thực nghiệm 1 `P2QA-02` (`$0.004342 USD`, 20 câu × 2 lượt LLM):** `B0` đạt `4/12` vs `H1` đạt `12/12` ở cả 2 lượt chạy, `0/8` dương tính giả, p50 `2.170,7 ms`; tích hợp LLM Structured Output `LapLichTuDoOutput.rang_buoc_chua_loc` + fallback regex mở rộng (`tránh/bỏ chùa/lăng/...`) chỉ khi LLM trả rỗng.
   - **Thực nghiệm 2 `P2QA-01` (`$0.047796 USD` lượt sạch + ~$0.045 lượt đầu timeout, 6 chuỗi / 24 lượt mỗi biến thể):** chọn `M1` (`MAX_TURNS=5`, `giu_dap_rut_gon=700`, `tom_tat_hoi_thoai` chỉ chạy khi `trace.route in (None, ROUTE_TRO_LY_HUE)`, `lich_luu is None` và không hỏi thêm dữ kiện mới); vượt 3/3 sàn an toàn (`S04–S06`), xử lý dứt điểm tóm tắt đa lượt (`S01 T5`: `3,49s` vs `37,01s`) và nhớ ràng buộc lượt 1 qua 5 lượt (`S02 T5`).
   - **Tài liệu & kịch bản (`report_agent/2026-12-08/`):** `a_thu_nghiem_p2qa01_p2qa02.md` và `kich_ban_test_toan_dien_v2.md` (13 nhóm gồm Cache +5 phút, 4 người dùng song song, SSE ngắt giữa chừng, `pass^3`).
   - **Kiểm thử sau chỉnh cuối (`daf2022b` / `64a65c44`):** `ruff check backend/` (0 lỗi), `test_phan2_fixes.py` + `test_freeform_planning.py` (`96 passed`), `test_b3_memory.py` (`14 passed`), `test_api_chat.py` + `test_chat_stream.py` (`55 passed, 1 skipped`), `check_fast.sh` (`28 passed`). *(Ghi chú ngoài phạm vi: `test_previous_answer_memory.py` còn 1 fail cũ sẵn có `False5` từ `origin/main`.)*
3. Việc kế tiếp + "xong khi":
   - Hiếu restart `:8010` (`scripts/bat_he_thong.sh`) để nạp `64a65c44` + `frontend/dist` mới, rồi giao `report_agent/2026-12-08/kich_ban_test_toan_dien_v2.md` cho Codex chạy E2E v2.
   - Phiên mới xử lý kết quả E2E v2 (nếu còn lỗi) rồi triển khai Bộ Thực Nghiệm Chương 4 bản tinh gọn.
4. Ai chờ mình ↔ mình chờ ai: Chờ Hiếu restart `:8010` và gửi báo cáo Codex E2E v2.
5. Câu treo: 4 ảnh đại diện nhóm sạch ở `frontend/public/anh/mac_dinh/`; lệnh `terraform apply` AWS `$100`; cập nhật `bai_hoc/` sau khi chạy thực nghiệm Chương 4.
6. Thứ đang chạy / rác (`22:43 08/12/2026`):
   - `git worktree list`: `/home/minhhieu/hue_rag  8d2b60c8 [main]` (`ls -d /tmp/hr_*`: trống, đã xóa `/tmp/hr_a_p36` và nhánh `p36-p2qa-fixes-exp`); đã dọn subagent (`0` đang chạy).
   - `ss -ltn | grep -E ':80[0-9][0-9]'`: rỗng (chưa bật `:8010`); Qdrant `:6335` bật (`9.540` điểm).
7. Bẫy của phiên:
   - Khi chạy `pytest` chạm Qdrant `:6335` hoặc OpenAI API, Sandbox mặc định chặn localhost/mạng ⇒ chạy bằng `BypassSandbox: true`, giữ `npm run build` / `ruff` / unit test trong sandbox.
   - `AssistantFlags.uses_tools` là `@property`, không phải tham số khởi tạo; và nhánh `tom_tat_hoi_thoai` phải kiểm `trace.route in (None, ROUTE_TRO_LY_HUE)` + `trace.lich_luu is None` để không cướp lượt `tro_chuyen` hay bỏ sót lịch đang sửa.
