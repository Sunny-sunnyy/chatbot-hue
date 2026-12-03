# STATUS_A — ghi đè `04:48 04/12/2026`

1. Đang dở: không còn việc dở của phiên đánh giá xuyên đêm **`Gemini 4 Carbon (High)`**; báo cáo hoàn chỉnh (`129 KB`) và 8 tệp phân tích/bằng chứng đã lưu xong tại `data/danh_gia_carbon_2026-12-03/KET_QUA_DANH_GIA_CARBON_HIGH.md` và `nhap_01..08.md` (`0` file code/kho/cấu hình bị sửa).
2. Đã soạn / đã review, chưa gộp: không có nhánh code mới sinh ra trong phiên đánh giá; toàn bộ kết quả thẩm định chéo (`3 P0 · 26 P1 · 11 P2`, bác bỏ `2` dương tính giả) đã sẵn sàng cho phiên điều phối A kế tiếp thi công Gói Vá A1 → A2 → A3.
3. Việc kế + "xong khi":
   - Mở phiên điều phối A mới: trình chủ dự án chốt 2 quyết định nhỏ (`M-P1-24` bật mặc định Sổ tay/Hồ sơ trong gói AWS sau khi vá rate-limit/lock, và `M-P2-01` dòng credit nhỏ trên bản đồ Esri) + chia `/swarm` thi công **Gói Vá A1 + A2** → `reviewer` kiểm độc lập + `pytest` xanh 100% (`2.773+` ca) + Playwright `1536×695` sạch lỗi → gộp `--squash` vào `main`.
   - Giao worker `d` thực hiện **Gói Vá A3** cập nhật 1 lượt `bai_hoc/giao_trinh/` (`41_KE_LAI_TOAN_BO.md` + các bài lệch) & `RUNBOOK_BAN_GIAO.md`.
   - Khoá `tag` đóng băng → chấm Bộ B niêm phong (`<= $1,00 USD`) + chạy bù sửa lịch mức 1 → kiểm Docker `02_*` → triển khai AWS `01 → 05` (Kịch bản 4 `~$63,16 / 45 ngày`).
4. Ai chờ mình ↔ mình chờ ai: không ai bị nghẽn; chủ dự án đóng phiên đánh giá và mở phiên điều phối A khi bắt đầu ngày làm việc mới.
5. Câu treo: 2 ý nhỏ chờ chủ dự án xác nhận ở đầu phiên tới (`M-P1-24`, `M-P2-01`) + danh sách `18` worktree/nhánh cũ từ `p26–p30` chờ duyệt xoá cuối đợt.
6. Thứ đang chạy / rác:
   - `git worktree list`: cây chính `/home/minhhieu/hue_rag` (`[main]`) + `18` worktree cũ (`p26–p30`) giữ nguyên; 7 worker `/swarm` của phiên đánh giá đều dùng `workspace: "inherit"` chỉ đọc và đang ở trạng thái ngủ (`waiting`).
   - `ss -ltn | grep -E ':80[0-9][0-9]'`: rỗng hoàn toàn (`PORT_8019_CLEAN`, không có server `:8010` hay `:8019` chạy nền); container `hue_rag-qdrant-1` (`:6335`) giữ nguyên vẹn; các tệp tạm `/tmp/hue_rag_*` đã xoá sạch.
   - Chi phí OpenAI thực tế đã dùng trong phiên đánh giá: **`$0,0648 USD`** (`72` lượt `chat_metrics` = `$0,0527` + `12` lượt ngoài `chat_metrics` = `$0,0121`).
7. Bẫy của phiên (ghi nhớ cho phiên vá kế tiếp):
   - `scripts/dem_chat_metrics.py` hiện chưa cộng 4 nguồn chi phí OpenAI ngoài `chat_metrics` (`anh_metrics`, `so_tay done`, `ho_so done`, `slide_designer` — chiếm `18,7%` chi phí phiên thử) và 4 dòng log đó thiếu `git_sha`/`model` (`M-P2-04`).
   - CẤM dùng `WEB_SANITIZE_OPTIONS` cho `renderAnswerHtml` khi vá `M-P1-22` (sẽ làm chết link nội bộ `#/cho-o`), và CẤM bật `HUE_MO_SO_TAY_HO_SO=1` (`M-P1-24`) trước khi khoá xong `M-P1-19` + `M-P1-20`.
   - Không sửa nhầm `tl.css:3,183` vì tưởng `.nav-wrap` đè `#/tro-ly` (`P1-UI-2` đã chứng minh là dương tính giả trên Chromium thật, `overlapPx = 0`).
