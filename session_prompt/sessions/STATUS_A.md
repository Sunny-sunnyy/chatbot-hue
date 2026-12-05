# STATUS_A — ĐÓNG TRỌN NHỊP 2 (`2A..2E` VÀO `main`), SẴN SÀNG NHỊP 3 `3A` (`21:42 05/12/2026`)

1. Đang dở: **ĐÃ XONG & GỘP TRỌN NHỊP 2 (`2A..2E`, `v_review_nhip2.md` `APPROVED` Vòng 2, `$0,0048 USD`).** Phiên tiếp theo bắt đầu **`3A`** (nhánh p35-nhip3-f2-sotay sẽ tạo trong `/tmp/hr_3a`).
2. Đã hoàn thành trong phiên (`2B + 2C + 2D + 2E`):
   - `2B` (`c252b6d5`): `SentenceStreamBuffer + CiteFix`, `UUID5 O(1)` + `vocab_map` + gỡ 2 tokenizer chết + mở `the_noi` đơn ý + vá lỗi nhớ `#62`, `context_manifest.yaml` + `test_context_sync.py` + Haversine, `ly_do_ngan` + `SuaLichOutputChuan` + neo quán ăn + `parallel_tool_calls=True`.
   - `2C` (`c81a9a69`): `settings.yaml` `47` dòng (`preset: v1`), sửa Eval `[11+]`, `.github/workflows/ci_tier1.yml`, `handover_criteria.py`, kéo 1 ngón `TrangBanDo.jsx`, xoắn ốc vàng `tachGhim`, `React.lazy` & gỡ bão prefetch 4G.
   - `2D` (`v_review_nhip2.md`): sub-agent ngữ cảnh trắng độc lập kiểm toán Vòng 1 (bắt 2 Giỏ 1 trên `2C`) và Vòng 2 (**`APPROVED`**, `0` blocker / `0` major).
   - `2E`: gộp `--squash` `2A → 2B → 2C` vào `main`, `npm run build` (`6.39s`), `ruff` 0 lỗi, `scripts/check_fast.sh` (`13.70s`, `28 passed`), `49 passed` bộ hợp nhất Nhịp 2, đo live `:8023` (`$0,0048 USD`, `500k–1tr` `5` thẻ `0` từ chối `0` web, `TTFT p50=2,63s`, `total p50=3,79s`), tắt sạch `:8023`.
3. Việc kế + "xong khi":
   - Mở `/tmp/hr_3a` từ `main` tạo nhánh p35-nhip3-f2-sotay thi công **`3A`** (`F2` link nén `#s=...` + QR góc bìa `.pptx`/`.docx` + mục *Nơi ở gợi ý* cuối `#/so-tay` & `.docx` + danh mục nguồn), tiếp theo `3B` (`F5`) và `3C` (review chéo + gộp `--squash`).
4. Ai chờ mình ↔ mình chờ ai: Hiếu đã duyệt `"làm đi"` cho phần code/test/đóng gói local `1A..4D`; chỉ dừng hỏi trước `terraform apply` AWS thật, xóa nhánh Git cũ §A.2, hoặc lượt đo `> $1,00 USD`.
5. Câu treo: Duyệt xoá nhánh Git cũ ở `VIEC_DANG_MO.md` §A.2; lệnh `terraform apply` lên AWS thật (cuối Nhịp 4).
6. Thứ đang chạy / rác (`21:42 05/12/2026`): `git worktree list`: `/home/minhhieu/hue_rag [main]`; `/tmp/hr_*`: `NONE`; cổng `:80xx`: `NONE`; Qdrant `127.0.0.1:6335`: `9540 points green`; chi phí đo live Nhịp 2: **`$0,0048 USD`**.
7. Bẫy của phiên:
   - Nhớ symlink/unlink `data/` & `frontend/node_modules` ở `/tmp/hr_*`; cấm `pytest -n auto`; cấm xóa `itinerary_v1.py`, `ics_export.py`, `lich_ics.js`; giữ `attributionControl: false` và không ghi công ảnh.
