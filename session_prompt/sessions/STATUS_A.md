# STATUS_A — XONG `4A..4C` (VÀO `main`, `$0,00 USD`), KẾ TIẾP `4D` GIÁO TRÌNH (`11:27 07/12/2026`)

1. Đang dở: Vừa hoàn tất và gộp `--squash` trọn **`4A + 4B + 4C`** (Gói `B.1` SQLite WAL + `B.2` `feedback_events.jsonl` + `B.3` `deploy/` tầng 01..05 & Guides, `v_review_nhip4.md` `APPROVED` Vòng 2, `$0,00 USD`). Bước cuối còn lại của lộ trình 4 Nhịp là **`4D`** (cập nhật 1 lượt `bai_hoc/giao_trinh/`).
2. Đã hoàn thành trong phiên sáng `07/12/2026` (`$0,00 USD`):
   - **`4A` (`p36-nhip4-b1-b2-state @ b768eca8`):** `state_sqlite.py` + `conversations.py` + `profiles.py` + `app.py` + `feedback.py` + `test_sqlite_state_persistence.py` (`43 passed`, `check_fast` `17.31s`).
   - **`4B` (`p36-nhip4-b3-deploy @ ce53c8ca` → vá Vòng 2 `fb64c3bc`):** `Dockerfile` (ảnh `2,63 GB`, layer `chown` `28,7 kB`, bỏ `uv`), `compose.yml` (`./state`, `200/1000`, chờ Qdrant `green`), `Caddyfile` (`/health` trước `auth.caddy`), tầng `01`/`03` (`scheduler-role` ở tầng `01`, `s3:PutObject` `feedback-backups/*`, mở `c7i-flex.large`/`m7i-flex.large` + `dynamic credit_specification`, cặp lịch `23:30`/`07:00`, `user_data.sh.tftpl` AWS CLI v2 `.zip` + timer `22:55`), tầng `04` (9 Metric Filters + Truy vấn 2 đủ 5 nguồn OpenAI + `status_check_treat_missing_data`), Guides `0, 1, 3, 4, 5, 6, 7`.
   - **`4C` (`v_review_nhip4.md` `APPROVED` Vòng 2):** gộp `--squash` vào `main`, `ruff` 0 lỗi, `43 passed`, `check_fast` `15.22s` (`28 passed`), đẩy `origin/main`.
3. Việc kế + "xong khi":
   - Thi công **`4D`** (cập nhật 1 lượt `bai_hoc/giao_trinh/` + `00_GIAO_TRINH.md` cho toàn bộ Nhịp 1..4, 1 sub-agent ngữ cảnh mới đối chiếu 100% số liệu, gộp `--squash` vào `main`, `mo_ngay.sh kiem` = `0 chỗ lệch`).
4. Ai chờ mình ↔ mình chờ ai: Hiếu đã duyệt `"làm đi"` cho `1A..4D` local; dừng hỏi trước `terraform apply` AWS thật và trước khi xóa nhánh Git cũ ở `VIEC_DANG_MO.md` §A.2.
5. Câu treo: Duyệt xoá nhánh Git cũ (`VIEC_DANG_MO.md` §A.2 + các nhánh đã gộp Nhịp 1..4); lệnh `terraform apply` lên AWS thật (sau khi xong `4D`).
6. Thứ đang chạy / rác (`11:27 07/12/2026`):
   - `git worktree list`: chỉ còn `/home/minhhieu/hue_rag [main]` (`0` worktree phụ)
   - `/tmp/hr_*`: trống (`NONE`); container Docker thử: `0`; `:80xx` trống; Qdrant `:6335` đang tắt; chi phí phiên sáng: **`$0,00 USD`**.
7. Bẫy của phiên:
   - Khi dùng `edit_file` trên file Terraform có nhiều resource giống nhau (như 5 alarm), luôn bao thêm dòng tên resource để tránh thay lan sang alarm khác.
