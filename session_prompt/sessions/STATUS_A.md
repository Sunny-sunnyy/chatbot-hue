# STATUS_A — KẾT PHIÊN SẠCH SAU BƯỚC `2A` (`52fdc822`), SẴN SÀNG `2B` (`15:38 05/12/2026`)

1. Đang dở: **KẾT PHIÊN SẠCH — ĐÃ XONG Nhịp 1 (`cd6612b6` trên `main`) + Bước `2A` cục bộ (`p34-nhip2-luutru-cache @ 52fdc822`, `$0,00 USD`, chưa gộp `main`).** Phiên sau mở bằng `START_SESSION.md` (vai A) làm thẳng **`2B`** (nhánh p34-nhip2-citefix-harness sẽ tạo trong `/tmp/hr_2b`).
2. Đã hoàn thành trong Bước `2A` (`p34-nhip2-luutru-cache @ 52fdc822`, `25` tệp, chưa gộp `main`):
   - Hạng `#1` vá tam giác lưu trú `500k–1tr` (`postprocess.py`, `rewrite.py`, `lodging_recommendations.py`, `full_corpus_prompt.py`, `web_gate.py`).
   - Hạng `#3` nén schema 9 tool (`8.279t → 5.349t`, `-2.930t/lượt`, `$defs/$ref` trên `khoang_cach`, chuẩn hóa mờ `distances.py`/`place_comparison.py`/`tools_place.py`/`tools_trip.py`) + khóa 4 lỗ rò Prompt Cache (`ROUTER_INSTRUCTIONS_GPT6` `1.216t`, `LICH_V2_LOI_DAN_GPT6` `1.084t`, `HO_SO_MUC_LOI_DAN_GPT6` `1.098t`, `goi_viet_lai` tái sử dụng `turn_agent` với `tool_choice="none"`, hợp nhất 4 biến thể `linh_hoat` về `hue_assistant_lh_v2*`, *Mask, Don't Remove*).
   - Kiểm chứng offline trên `/tmp/hr_2a`: `ruff check backend/` (`0` lỗi), `14` tệp pytest (`215 passed` in `35.07s`), `scripts/check_fast.sh` (`28 passed` in `16.07s`), báo cáo a_nhip2_luutru_cache.md nằm trên nhánh `p34-nhip2-luutru-cache`.
3. Việc kế + "xong khi":
   - Mở `/tmp/hr_2b` từ `main` tạo nhánh p34-nhip2-citefix-harness thi công **`2B`** (`SentenceStreamBuffer + CiteFix`, `UUID5` + `context_manifest` + Haversine, `ly_do_ngan` + `SuaLich` + neo quán ăn) theo `report_agent/2026-12-05/LO_TRINH_4_NHIP_CHIA_NHO.md`, rồi `2C`, rồi `2D` (review chéo bởi sub-agent ngữ cảnh trắng độc lập + đo cặp `< $0,10 USD`) và `2E` (gộp `--squash`).
4. Ai chờ mình ↔ mình chờ ai: Chủ dự án đã duyệt `"làm đi"` cho phần code/test/đóng gói local của cả 4 Nhịp; phiên mới tự làm tiếp `2B`. Chỉ dừng hỏi Hiếu trước `terraform apply` AWS thật ở Nhịp 4, xóa nhánh Git cũ `VIEC_DANG_MO.md` §A.2, hoặc lượt đo `> $1,00 USD`.
5. Câu treo: Duyệt xoá nhánh Git cũ ở `VIEC_DANG_MO.md` mục `A.2` (giữ nguyên `9` nhánh hồ sơ đối chiếu); lệnh `terraform apply` lên AWS thật (cuối Nhịp 4).
6. Thứ đang chạy / rác (`15:38 05/12/2026`): `git worktree list`: `/home/minhhieu/hue_rag [main]`; `/tmp/hr_*`: `NONE`; cổng `:80xx`: `NONE`; Qdrant `127.0.0.1:6335`: `9540 points green`; chi phí Bước `2A`: **`$0,00 USD`**; nhánh Nhịp 2 đang chờ gộp: `p34-nhip2-luutru-cache @ 52fdc822`.
7. Bẫy của phiên:
   - Nhớ symlink/unlink `data/` & `frontend/dist` khi chạy test ở worktree `/tmp/hr_*`; cấm `pytest -n auto`; giữ 4 Bẫy Thi công; **CẤM** xóa `backend/llm/itinerary_v1.py`, `backend/api/ics_export.py`, `frontend/src/lich_ics.js`.
   - Bước `2D` review chéo bắt buộc gọi 1 sub-agent ngữ cảnh trắng độc lập (khác agent viết code) đọc cả 3 nhánh Nhịp 2 (`p34-nhip2-luutru-cache @ 52fdc822`, nhánh `2B`, nhánh `2C`).
