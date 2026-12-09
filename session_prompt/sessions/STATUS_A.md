# STATUS_A — KẾT PHIÊN SẠCH (`12:29 09/12/2026`, `main @ a0f07465` / code `a27e1087`)

1. Đang dở: Không còn việc code nào dang dở (`TRACKED_CLEAN`). Toàn bộ gói vá `F01–F04`, `F06`, `F10`, `F13` + đồng bộ UI Phương án 1 đã qua review độc lập Vòng 2 (`APPROVED`), gộp `--squash` vào `main @ a27e1087`, và kiểm hồi quy thật trên `:8010` đạt **`GO` (9/9 PASS)**.
2. Đã hoàn thành trong phiên trưa `09/12/2026` (`$0,0129 USD` kiểm hồi quy của A + `$0,158027505 USD` Codex QA đã sao lưu):
   - Tạo thư mục `report_agent/2026-12-09/`, soạn prompt E2E toàn diện v2 (13 nhóm + tự do khám phá + UI) cho Codex chạy trên `36b210f2` (`codex_ket_qua_toan_dien_v2.md`, 194 POST chat, 43 ảnh), và sao lưu trọn bộ log + hiện vật tại `data/codex_e2e_toan_dien_v2_2026-12-09/` (29 MB).
   - Vá 7 lỗi mục tiêu (`F01–F04`, `F06`, `F10`, `F13`) + cập nhật đặc tả `V2-10B` (`GET /api/lich/pptx`) + đồng bộ UI Phương án 1 (`kp.css`, `gt.css`, `so_tay.css`) được Hiếu chốt, review 2 vòng `APPROVED` (`56 passed` + `check_fast` `28 passed`, `npm run build` `776ms`, `ruff` `0` lỗi) → `a27e1087`.
   - Tự chạy kiểm hồi quy thật trên `:8010` (`20` lượt, `$0,0129 USD`, lưu hiện vật tại `data/kiem_hoi_quy_p37_2026-12-09/` và báo cáo `report_agent/2026-12-09/a_kiem_hoi_quy_p37.md`): đạt 100% (`9/9` ca + đọc kiểm 8 ảnh UI Sáng/Tối) → chốt `GO` sẵn sàng đóng băng mã nguồn (`a0f07465`).
3. Việc kế tiếp + "xong khi":
   - Mở phiên mới đọc `report_agent/2026-12-08/codex_de2_research_khung_danh_gia.md` và lập + triển khai **Bộ Thực Nghiệm Chương 4 bản tinh gọn** (4 trục: truy hồi/qrels & ablation 60 câu, hỏi đáp/web/từ chối 80 câu, E2E đa lượt `pass^3` & assertion lịch, ảnh/an toàn 36 ảnh + 12 cặp sạch–tấn công).
4. Ai chờ mình ↔ mình chờ ai: Không có ai chờ; phiên mới bắt đầu luôn từ bước lập kế hoạch & chạy Bộ Thực Nghiệm Chương 4 cùng Hiếu.
5. Câu treo: 4 ảnh đại diện nhóm sạch (chưa có file); `terraform apply` AWS `$100` Phương án B (chỉ chạy khi Hiếu duyệt); cập nhật `bai_hoc/giao_trinh/` sau khi có số liệu thực nghiệm Chương 4.
6. Thứ đang chạy / rác (`12:29 09/12/2026`):
   - `git worktree list`: `/home/minhhieu/hue_rag  a0f07465 [main]`
   - `ls -d /tmp/hr_*`: `NO_TMP_HR` (không còn worktree hay script tạm)
   - `ss -ltn | grep -E ':80[0-9][0-9]|:6335'`: Qdrant `127.0.0.1:6335` + server `127.0.0.1:8010` đang bật (do Hiếu quản lý, không tắt)
   - Subagent đang chạy: `0` (đã dọn `512c32cc-3c62-4abd-9ec9-5b078b7e1ffa`).
7. Bẫy của phiên:
   - Event `lich_khung` trong SSE của `/api/chat/stream` chứa `ngay` và `an` trực tiếp ở cấp 1 (`lich_khung["ngay"]`), không bọc trong `"lich"`.
   - Khi tạo worktree tạm để test/build, nhớ symlink tạm `data/` và `frontend/node_modules/` rồi tháo symlink trước khi `git worktree remove`; đồng thời khi dùng `--hero-scrim` cho banner ngắn như `gt.css`, phải kéo dải tối scrim phủ qua phần chữ mô tả rồi mới fade xuống `#FAF8F4` ở Light mode.
