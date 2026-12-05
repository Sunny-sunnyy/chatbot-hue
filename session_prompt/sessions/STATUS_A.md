# STATUS_A — KẾT PHIÊN NHẸ CHUYỂN TIẾP SỨC PHIÊN ĐƠN GÓI PRO `11:24 05/12/2026`

1. Đang dở: **KẾT PHIÊN NHẸ (`$0,00 USD`, `0` sửa code/`deploy/` trên `main`).** Đã cứu lưu 3 nhánh Nhịp 1 (`p33-nhip1-fe-ui @ ba289205`, `p33-nhip1-sec-api @ c956da2d`, `p33-nhip1-llm-data @ 29e94754`), dọn sạch 3 worktree mồ côi (cộng `18` worktree cũ từ phiên trước), lập lộ trình `16` bước con (`1A..4D`) tại `report_agent/2026-12-05/LO_TRINH_4_NHIP_CHIA_NHO.md` (đã đẩy `origin/main @ e0c25650` + commit kết phiên này).
2. Đã soạn / đã review, chưa gộp: `p33-nhip1-fe-ui` (`ba289205`, `14` tệp + `e_nhip1_fe_ui.md`) đã xong code + build + Playwright, chờ cùng `1A` (`c956da2d`) và `1B` (`29e94754`) đi qua bước review chéo `1C` rồi gộp `--squash` ở `1D`.
3. Việc kế + "xong khi":
   - **Ngay khi mở phiên mới bằng `START_SESSION.md` (vai A, phiên đơn, KHÔNG `/swarm`):** đọc `report_agent/2026-12-05/LO_TRINH_4_NHIP_CHIA_NHO.md` và **làm thẳng bước đang gắn `[KẾ TIẾP]` = `1A`** (`p33-nhip1-sec-api`: sửa nốt 6 route + `test_nhip1_sec_api.py` + `b_nhip1_sec_api.md`, `ruff` + pytest chạm đường đổi, commit cục bộ trong worktree tạm `/tmp/hr_1a`, xóa worktree tạm).
   - Sau mỗi bước con: cập nhật trạng thái trong `LO_TRINH_4_NHIP_CHIA_NHO.md` + `STATUS_A.md`; còn quota thì làm nối bước kế (`1B` → `1C` sub-agent ngữ cảnh trắng → `1D` → Nhịp 2..4); hết quota thì dừng sạch để phiên sau tiếp sức.
4. Ai chờ mình ↔ mình chờ ai: Chủ dự án đã duyệt `"làm đi"` cho phần code/test/đóng gói local của cả 4 Nhịp theo lộ trình chia nhỏ; phiên mới tự làm ngay từ **`1A`** (KHÔNG hỏi lại). Chỉ dừng hỏi Hiếu trước khi `terraform apply` tạo tài nguyên AWS thật ở Nhịp 4, xóa nhánh Git cũ ở `VIEC_DANG_MO.md` §A.2, hoặc lượt đo `> $1,00 USD`.
5. Câu treo: Duyệt xoá nhánh Git cũ ở `VIEC_DANG_MO.md` mục `A.2` (giữ nguyên `9` nhánh hồ sơ đối chiếu); lệnh `terraform apply` lên AWS thật (cuối Nhịp 4).
6. Thứ đang chạy / rác (kiểm bằng máy lúc `11:24 05/12/2026`):
   - `git worktree list`: `/home/minhhieu/hue_rag  e0c25650 [main]` (`1` dòng duy nhất); `/tmp/hr_*`: `NONE`; cổng `:80xx`: `NONE`.
   - Qdrant `127.0.0.1:6335`: `"points_count":9540` (`hue_full_corpus_7a2_e5_small_384`); RAM: `15Gi total / 2.9Gi used / 12Gi available`; 3 nhánh cứu lưu: `p33-nhip1-fe-ui -> ba289205`, `p33-nhip1-sec-api -> c956da2d`, `p33-nhip1-llm-data -> 29e94754`; chi phí phiên `10:54–11:24 05/12`: **`$0,00 USD`**.
7. Bẫy của phiên:
   - Làm việc trong worktree tạm `/tmp/hr_<mã>` để giữ `/home/minhhieu/hue_rag` luôn ở `main`; nhớ `unlink` symlink tạm (`data`, `frontend/node_modules`) trước khi commit/xóa worktree; riêng `data/phase_9/lich_trinh/diem_v17.json` sửa thẳng tại cây chính (đã có `diem_v17.bak_20261205_nhip1.json`).
   - Giữ đủ **4 Bẫy Thi công** (`usd_bo` không cộng đúp trên `sua_lich`, `\u200b` lọc trước `min_length=1` trả `422`, `theKhachSan.js:34` đã vá trên `fe-ui`, `undo.py` + `route_deps.py` giữ `[n]` & `dong_du_bao`) và **CẤM** xóa `itinerary_v1.py`, `ics_export.py`, `lich_ics.js`.
   - TUYỆT ĐỐI không tự duyệt nhánh mình vừa viết ở `1C, 2D, 3C, 4C` (gọi 1 sub-agent ngữ cảnh trắng hoặc để phiên mới kiểm).
