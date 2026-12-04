# STATUS_A — ghi đè `10:58 04/12/2026`

1. Đang dở: không còn việc dở; **Gói Vá A1 + A2** đã hoàn tất, kiểm chéo, chạy thật và gộp `--squash` lên `origin/main @ 9121154e`.
2. Đã soạn / đã review, chưa gộp: không có; nhánh tích hợp `p31-goi-va-a1-a2` (`b0464abc`) đã gộp sạch vào `main`.
3. Việc kế + "xong khi":
   - **Gói Vá A3 (`M-P1-26`):** giao worker `d` cập nhật 1 lượt `bai_hoc/giao_trinh/` (`41_KE_LAI_TOAN_BO.md` + các bài lệch) và `guides/RUNBOOK_BAN_GIAO.md` khớp `main @ 9121154e`, đối chiếu code/số đo xong trước khi gộp `--squash` vào `main`.
   - Khoá `tag` đóng băng → chấm Bộ B niêm phong (`<= $1,00 USD`) + chạy bù 1 lượt sửa lịch mức 1 → kiểm Docker `02_*` → AWS `01 → 05`.
4. Ai chờ mình ↔ mình chờ ai: chờ Hiếu xác nhận mở Gói Vá A3 (nên `/compact` nhẹ trước nếu tiếp tục ngay trong `/swarm`).
5. Câu treo: danh sách `19` worktree/nhánh cũ (`p26–p31`, ghi ở `VIEC_DANG_MO.md` mục `A.2`) chờ duyệt xoá cuối đợt.
6. Thứ đang chạy / rác:
   - Cổng `:8010` và `:8019` đều đã tắt sạch (`ss -ltn | grep -E ':80[0-9][0-9]'` rỗng); container `hue_rag-qdrant-1` (`:6335`, `9.540` điểm) giữ nguyên vẹn; script tạm `/tmp/` đã xoá.
   - Đã giải phóng 5 worker của Gói Vá A1 + A2 (`fe-map`, `be-rag`, `sec-deploy`, `reviewer`, `live-tester`) sau khi `main` đã đẩy lên remote; giữ `monitor` yên lặng trên bảng tin.
   - Chi phí OpenAI thực tế đã dùng trong Gói Vá A1 + A2: **`$0,0216 USD`** (`$0,0144` đợt 1 + `$0,0072` đợt 2).
7. Bẫy của phiên:
   - `frontend/dist/` nằm trong `.gitignore`: luôn chạy lại `cd frontend && npm run build` tại cây chính sau khi gộp các nhánh worktree `share` để đủ ảnh riêng và khớp bản mới nhất.
   - `test_multi_part_queries.py:100,176` kiểm chặt không có `CAU_Y_THIEU` trong `ASSISTANT_TOOL_NOTE` (chỉ đặt trong `TOOL_LIMIT_TEXT`, `VIET_LAI_NHIEU_Y_TEXT`, `_LUAT_NHIEU_Y`).
   - Nút ảnh mẫu #1 `dau_trang_ngo_mon_nho.jpg` chụp Ngọ Môn – Kỳ Đài nên khớp nhãn `kinh_thanh`, không gán `dai_noi`.
