# STATUS_A — KẾT PHIÊN SẠCH SAU NHỊP 3 (`d06f157a`), SẴN SÀNG NHỊP 4 `4A` (`22:28 05/12/2026`)

1. Đang dở: **ĐÃ XONG & GỘP TRỌN NHỊP 1..3 (`1A..3C`, `origin/main @ d06f157a`, `$0,0048 USD` tổng Nhịp 2+3).** Không có việc đang dở giữa chừng. Phiên tiếp theo mở **`4A`** (nhánh p36-nhip4-b1-b2-state trong `/tmp/hr_4a`).
2. Đã hoàn thành trong phiên tối `05/12/2026` (Nhịp 2 `2B..2E` + Nhịp 3 `3A..3C`, tổng `$0,0048 USD`):
   - **Nhịp 2 (`5b4fb25c`, `$0,0048 USD`):** `2B` (`c252b6d5`: CiteFix + `SentenceStreamBuffer`, UUID5 O(1) `lay_doan`, `context_manifest.yaml`, Haversine dự phòng, `SuaLich` neo quán ăn), `2C` (`c81a9a69`: `settings.yaml` 47 dòng `preset: v1`, Eval `[11+]`, `.github/workflows/ci_tier1.yml` Hiếu chốt giữ chạy tự động, bản đồ 1 ngón + `tachGhim` + `React.lazy`), `2D` (`v_review_nhip2.md` `APPROVED` Vòng 2), `2E` (gộp `--squash`, `49 passed`, đo sống 4 ca `:8023` đạt sàn).
   - **Nhịp 3 (`d06f157a`, `$0,00 USD`):** `3A` (`26b5f705`: `F2` link nén `#s=...` stateless, QR bìa `.pptx`/`.docx` qua `segno==1.6.6`, nguồn cuối `.docx`, *"Nơi ở gợi ý trong lịch"*), `3B` (`39622ae4`: `F5` chip 1-chạm đổi buổi mưa `POST /api/lich/doi_mua` + lọc `dung_thu`/`tam_dung` + `Hoàn tác`), `3C` (`v_review_nhip3.md` `APPROVED` Vòng 2, gộp `--squash`, `npm build 680ms`, `ruff` 0 lỗi, `check_fast` `28 passed`, `59 passed`).
3. Việc kế + "xong khi":
   - Đọc `data/danh_gia_carbon_2026-12-04/KE_HOACH_DEPLOY_AWS_100USD_PHUONG_AN_B.md` (§4 & §6) → mở `/tmp/hr_4a` từ `main` tạo nhánh p36-nhip4-b1-b2-state thi công **`4A`** (Gói `B.1` `state_sqlite.py` + `B.2` `feedback_events.jsonl`), tiếp theo `4B` (Gói `B.3` vá `deploy/` tầng 01..05 & Guides — KHÔNG tự chạy `terraform apply`), `4C` (review chéo + gộp `--squash`), `4D` (cập nhật 1 lượt `bai_hoc/giao_trinh/` + đối soát 100% số liệu).
4. Ai chờ mình ↔ mình chờ ai: Hiếu đã duyệt `"làm đi"` cho phần code/test/đóng gói local `1A..4D` & xác nhận giữ `ci_tier1.yml`; chỉ dừng hỏi trước `terraform apply` AWS thật, xóa nhánh Git cũ §A.2, hoặc lượt đo `> $1,00 USD`.
5. Câu treo: Duyệt xoá nhánh Git cũ ở `VIEC_DANG_MO.md` §A.2 (cộng thêm các nhánh đã gộp xong của Nhịp 1–3); lệnh `terraform apply` lên AWS thật (sau `4C`).
6. Thứ đang chạy / rác (`22:28 05/12/2026`):
   - `git worktree list`: `/home/minhhieu/hue_rag  d06f157a [main]` (0 worktree phụ)
   - `/tmp/hr_*`: trống (`NONE`)
   - `ss -ltn | grep -E ':80[0-9]{2}|:6335'`: chỉ có `127.0.0.1:6335` (Qdrant `9.540` điểm `green`); `:80xx` trống (`NONE`)
   - Sub-agent / tiến trình nền: `0`; chi phí phiên tối: **`$0,0048 USD`** (`Nhịp 2` `$0,0048` + `Nhịp 3` `$0,00`).
7. Bẫy của phiên:
   - Nhớ symlink/unlink `data/` & `frontend/node_modules` ở `/tmp/hr_*`; cấm `pytest -n auto`; cấm xóa `itinerary_v1.py`, `ics_export.py`, `lich_ics.js`; giữ `attributionControl: false` và không ghi công ảnh.
   - `SentenceStreamBuffer` phải giữ chốt `has_citation` (không sửa lượt `0` nguồn); `settings.yaml` giữ tường minh các khóa mà `dong_goi.sh` (`sed`) và `dung_ngu_canh.py` quét; `coMua` ở `F5` phải lọc `/^Nếu mưa\b/i` và `!/đều trong nhà/i` vì dòng ngày nắng vẫn có chữ `"mưa"`; trong file sổ không bọc backtick tên nhánh tương lai chưa tạo để `scripts/mo_ngay.sh kiem` luôn `0 chỗ lệch`.
