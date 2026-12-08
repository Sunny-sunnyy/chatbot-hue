# STATUS_A — KẾT PHIÊN SẠCH (`18:23 08/12/2026`, `$0,00 USD` phía A)

1. Đang dở: **Không còn việc code nào dang dở.** Toàn bộ Phần 1 (`cb069937`), Phần 2 + 12 lỗi Codex Đề 1 (`8e793822` + `bffb7948`) và 4 điểm gọn UI chat (`c0f07a29`) đã qua review độc lập (`APPROVED`), gộp vào `origin/main`, build mới `frontend/dist` (`635ms`) và vượt `scripts/check_fast.sh` (`28 passed`).
2. Đã hoàn thành trong ngày `08/12/2026` (`$0,00 USD` phía A):
   - **Phần 1 UI/Copy & Lịch 1–7 ngày (`cb069937` + docs `f79e90cd`):** làm mới giọng văn 7 trang, gỡ Hồ sơ theo chủ đề, *Mùa này ở Huế* 4 mùa, đẩy mục có ảnh thật lên đầu + cơ chế ảnh đại diện nhóm, tối giản Lên kế hoạch (`1–7` ngày, `Người lớn` + `Trẻ em`, chọn thoải mái trải nghiệm).
   - **Đọc & phản biện 2 báo cáo Codex `08/12`:** `codex_de1_test_tu_do_tro_ly.md` (`F01–F12`) và `codex_de2_research_khung_danh_gia.md` (blueprint Bộ Thực Nghiệm Chương 4).
   - **Phần 2 Trợ lý Huế + vá trọn 12 lỗi Đề 1 (`8e793822` + `bffb7948`, review Vòng 2 `APPROVED`, `312 passed`):** đồng bộ `1–7` ngày & đổi mưa ngày `6–7` cập nhật ăn uống (`F02/F03`), khai báo ràng buộc chưa lọc (`F01`), sửa chuyển điểm không chèn chỗ lạ (`F04`), hoàn tác khôi phục cả ăn uống (`F05`), chặn web cho câu cấm (`F06`), giữ nháp chưa xếp lịch (`F07`), đặt phòng trung thực (`F08`), hỏi lại 0 đồng câu mơ hồ (`F09`), nêu rõ trần 7 ngày (`F10`), `WebSectionOutput.du_thong_tin` & tra web ngầm 3 dấu chấm + Serper song song `zip_longest` + bỏ `Booking.com` & `"2 người lớn"` (`F11` & Phần 2).
   - **4 điểm gọn UI chat (`c0f07a29`, review `APPROVED`):** chuyển nút Chép xuống chân bong bóng (`.bubble-foot-bar`), đổi tiêu đề/câu chào, gọn cột trái đẩy `"Trợ lý làm được gì"` lên trên, bật lại chip gợi ý trong màn hình chào desktop.
   - **Soạn 2 kịch bản E2E mới (`report_agent/2026-12-08/`):** `kich_ban_test_e2e_tro_ly.md` (11 kịch bản cho Codex) và `kich_ban_hieu_test_e2e.md` (checklist tự test cho Hiếu).
3. Việc kế tiếp + "xong khi":
   - Hiếu restart `:8010` (`scripts/bat_he_thong.sh`), chạy Codex theo `kich_ban_test_e2e_tro_ly.md` và gửi kết quả (`codex_ket_qua_e2e_phan2.md`) + phản hồi test tay vào phiên mới.
   - Phiên mới kiểm báo cáo E2E (vá nếu còn lỗi sót) rồi dựng **Bộ Thực Nghiệm Chương 4 bản tinh gọn** từ thiết kế Codex Đề 2 (bắt đầu từ module E2E đa lượt + retrieval ablation).
4. Ai chờ mình ↔ mình chờ ai: Chờ Hiếu mở phiên mới gửi kết quả Codex E2E và nhận xét test tay.
5. Câu treo: 4 ảnh đại diện nhóm sạch ở `frontend/public/anh/mac_dinh/`; lệnh `terraform apply` AWS `$100`; cập nhật `bai_hoc/` sau khi chạy thực nghiệm Chương 4.
6. Thứ đang chạy / rác (`18:23 08/12/2026`):
   - `git worktree list`: sẽ sạch chỉ còn `/home/minhhieu/hue_rag [main]` sau khi gộp nhánh docs này; Qdrant `:6335` bật (`9.540` điểm); `:8010` do Hiếu quản lý (cần Hiếu restart để nạp bản `c0f07a29`).
7. Bẫy của phiên:
   - Khi giao subagent review/test, luôn yêu cầu đọc thêm `AGENTS.md` và mục 4 `session_prompt/HIEN_TRANG.md` (không cho đọc `START_SESSION.md`).
   - Khi ghép 2 truy vấn Serper song song, phải xen kẽ bằng `itertools.zip_longest` (không nối tuần tự vì sẽ làm query 1 chiếm hết 8 slot).
   - `rain_swap_schedule` phải tính lại `saved_new["an"]` giống luồng sửa lịch, nếu không ăn uống sẽ lệch sau khi đổi điểm mưa.
