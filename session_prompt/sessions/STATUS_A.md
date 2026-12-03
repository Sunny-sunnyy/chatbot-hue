# STATUS_A — ghi đè `23:24 03/12/2026`

1. Đang dở: không còn nhánh code mở của phiên tối `03/12`; toàn bộ Spec `7da2b950b60d` + vá `F1–F7`/`M1–M6` đã gộp `--squash` vào `main @ 820960a7` (cùng 1 commit tài liệu kết phiên kế tiếp), chưa `git push origin main` (gác sáng mai theo ý chủ dự án).
2. Đã soạn / đã review, chưa gộp: không còn nhánh code chưa gộp; đề bài đánh giá toàn diện cho **`Gemini 4 Carbon (High)`** đã hoàn tất ngoài git tại `data/danh_gia_carbon_2026-12-03/DE_BAI_CARBON_HIGH.md` (chỉ còn cập nhật `sha` commit tài liệu cuối cùng trước khi kết thúc phiên).
3. Việc kế + "xong khi":
   - Ngay đêm `03/12`: chủ dự án mở phiên mới **`Gemini 4 Carbon (High)`** (`agy --dangerously-skip-permissions` + `/swarm`) chạy xuyên đêm, xuất kết quả vào `data/danh_gia_carbon_2026-12-03/KET_QUA_DANH_GIA_CARBON_HIGH.md`.
   - Phiên sau (sáng `04/12`): `git push origin main` → đọc `KET_QUA_DANH_GIA_CARBON_HIGH.md` → đối chiếu & vá `P0/P1` nếu có → cập nhật giáo trình `bai_hoc/giao_trinh/` (`d`) → khoá đóng băng → chấm Bộ B → Docker `02` → AWS `01 → 05`.
4. Ai chờ mình ↔ mình chờ ai: không còn câu hỏi mở; chủ dự án nhận prompt mở phiên Carbon High rồi nghỉ, sáng mai quay lại xem báo cáo Carbon.
5. Câu treo: không còn câu treo (chỉ giữ danh sách `18` worktree + nhánh cũ từ `p26–p30` chờ chủ dự án duyệt xoá cuối đợt).
6. Thứ đang chạy / rác:
   - `git worktree list`: cây chính `/home/minhhieu/hue_rag` (`[main]`) + `18` worktree cũ (`p26–p30`) vẫn giữ nguyên theo yêu cầu chưa xoá; các worktree `/swarm` của phiên tối `03/12` (`be-rag`, `be-docx-plan`, `fe-design-system`, `fe-pages`, `integrator`) được `kill` sạch ngay sau khi commit tài liệu kết phiên.
   - `ss -ltn | grep -E ':80[0-9][0-9]'`: `NO_LOCAL_80XX_IN_SANDBOX` (server tạm `:8019` của `reviewer` đã tắt sạch; server `:8010` và Qdrant `:6335` trên máy host nếu còn chạy từ `02/12` cần bật lại bằng `scripts/bat_he_thong.sh` để nạp bản `main` mới).
   - Thư mục mới ngoài git: `data/danh_gia_carbon_2026-12-03/` (chứa `DE_BAI_CARBON_HIGH.md`) và 2 bảng mới `data/phase_9/lich_trinh/diem_v17.json` + `diem_toa_do_v12.json`.
7. Bẫy của phiên:
   - Trên máy thật, server `:8010` cũ từ `02/12` chưa tự nạp code mới — phải chạy lại `scripts/bat_he_thong.sh` (hoặc server test cổng `8011–8099`) trước khi kiểm chứng online.
   - `22` ca pytest phụ thuộc Qdrant `:6335`, tile ảnh Esri qua internet thật, và hành vi `gpt-6-luna` thật ở Cụm 2–4 chưa chạy được trong sandbox (đã giao vào phạm vi test thật của phiên **Carbon High** dưới trần `$2,00–$2,50 USD`).
   - `.git/` ở cây chính bị chặn ghi trong sandbox chuẩn — mọi lệnh `git merge` / `git commit` trên `main` cần `BypassSandbox: true`.
