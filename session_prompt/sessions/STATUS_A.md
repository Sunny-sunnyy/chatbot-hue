# STATUS_A — ĐÓNG TRỌN NHỊP 3 (`3A..3C` VÀO `main`), SẴN SÀNG NHỊP 4 `4A` (`22:24 05/12/2026`)

1. Đang dở: **ĐÃ XONG & GỘP TRỌN NHỊP 1..3 (`1A..3C`, `v_review_nhip3.md` `APPROVED` Vòng 2, `$0,00 USD` cho Nhịp 3).** Phiên tiếp theo bắt đầu **`4A`** (nhánh p36-nhip4-b1-b2-state sẽ tạo trong `/tmp/hr_4a`).
2. Đã hoàn thành trong Nhịp 3 (`3A + 3B + 3C`, `$0,00 USD`):
   - `3A` (`26b5f705`): `F2` link nén `#s=...` stateless (`share_link.py`, `chiaSeLich.jsx`, `route.js`, `App.jsx`, `LichV2.jsx`), QR góc bìa `.pptx` & `.docx` (`segno==1.6.6`), nguồn cuối `.docx`, mục *"Nơi ở gợi ý trong lịch"* (`trip_handbook.py`, `handbook.py`).
   - `3B` (`39622ae4`): `F5` chip 1-chạm đổi buổi mưa có mái che (`POST /api/lich/doi_mua` trong `undo.py` + lọc `dung_thu`/`tam_dung` + `LichV2.jsx` + `chat.jsx` + `App.jsx` kèm `Hoàn tác`).
   - `3C`: review chéo ngữ cảnh trắng (`v_review_nhip3.md` `APPROVED` Vòng 2), gộp `--squash` vào `main`, `npm run build` (`680ms`), `ruff` 0 lỗi, `scripts/check_fast.sh` (`14.15s`, `28 passed`), `59 passed` bộ hợp nhất Nhịp 3.
3. Việc kế + "xong khi":
   - Mở `/tmp/hr_4a` từ `main` tạo nhánh p36-nhip4-b1-b2-state thi công **`4A`** (Gói `B.1` `state_sqlite.py` + `B.2` `feedback_events.jsonl`), tiếp theo `4B` (Gói `B.3` vá `deploy/` tầng 01..05 & Guides — KHÔNG tự chạy `terraform apply`), `4C` (review chéo + gộp `--squash`), `4D` (cập nhật 1 lượt `bai_hoc/giao_trinh/`).
4. Ai chờ mình ↔ mình chờ ai: Hiếu đã duyệt `"làm đi"` cho phần code/test/đóng gói local `1A..4D` & xác nhận giữ `ci_tier1.yml`; chỉ dừng hỏi trước `terraform apply` AWS thật, xóa nhánh Git cũ §A.2, hoặc lượt đo `> $1,00 USD`.
5. Câu treo: Duyệt xoá nhánh Git cũ ở `VIEC_DANG_MO.md` §A.2; lệnh `terraform apply` lên AWS thật (sau `4C`).
6. Thứ đang chạy / rác (`22:24 05/12/2026`): `git worktree list`: `/home/minhhieu/hue_rag [main]`; `/tmp/hr_*`: `NONE`; cổng `:80xx`: `NONE`; Qdrant `127.0.0.1:6335`: `9540 points green`; chi phí Nhịp 3: **`$0,00 USD`** (tổng cả phiên Nhịp 2 + Nhịp 3: **`$0,0048 USD`**).
7. Bẫy của phiên:
   - Nhớ symlink/unlink `data/` & `frontend/node_modules` ở `/tmp/hr_*`; cấm `pytest -n auto`; cấm xóa `itinerary_v1.py`, `ics_export.py`, `lich_ics.js`; giữ `attributionControl: false` và không ghi công ảnh.
