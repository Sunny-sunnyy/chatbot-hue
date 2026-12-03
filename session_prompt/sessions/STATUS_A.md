# STATUS_A — ghi đè `17:46 03/12/2026`

1. Đang dở: không có nhánh code mở; đã chốt xong toàn bộ giai đoạn nghiên cứu UI/UX và ban hành Master Spec `docs/superpowers/specs/2026-12-03-nang-cap-ui-mau-3-va-4-cum-hau-test-tay.md` (`sha: 7da2b950b60d`) cho đợt thi công ở phiên sau (`VIEC_DANG_MO.md` mục `A.1`).
2. Đã soạn / đã review, chưa gộp: Spec `2026-12-03-nang-cap-ui-mau-3-va-4-cum-hau-test-tay.md`, `report_agent/2026-12-03/TONG_HOP.md` và bộ tài liệu bàn giao `session_prompt/` đã được kiểm chéo bởi `@ui-audit` và đẩy lên `origin/main`; `3` báo cáo nghiên cứu + `3` bản mẫu HTML lưu ngoài git ở `data/thiet_ke_ui_2026-12-03/`.
3. Việc kế + "xong khi": đầu phiên sau nhắc chủ dự án gõ `/swarm` để chia `4` luồng code (`be-rag`, `be-docx-plan`, `fe-design-system`, `fe-pages`), `reviewer` và `d` thi công trọn Spec `7da2b950b60d` — xong khi đạt đủ 4 lớp nghiệm thu ở Mục 4 của Spec → gộp `main` → mở phiên **Carbon** đánh giá độc lập → khoá bản đóng băng → chấm Bộ B → Docker → AWS.
4. Ai chờ mình ↔ mình chờ ai: không có câu hỏi mở chờ chủ dự án; phiên sau chỉ cần chủ dự án bật `/swarm` để bắt đầu thi công ngay.
5. Câu treo: không còn câu treo.
6. Thứ đang chạy / rác:
   - Cổng preview mẫu HTML `:8015` (`task-158`) đã tắt sạch; `ss -ltn | grep -E ':80[0-9][0-9]'` trên máy chủ dự án giữ nguyên Qdrant `:6335` và uvicorn `:8010` từ buổi test `02/12` (trong sandbox cô lập không thấy socket host).
   - Thư mục nghiên cứu mới (ngoài git): `data/thiet_ke_ui_2026-12-03/` (gồm `01_*`, `02_*`, `03_*` và `mau_html/` có symlink `anh -> frontend/public/anh`); log test tay `02/12` vẫn giữ ở `data/test_tay_2026-12-02/`.
   - `git worktree list`: cây chính `/home/minhhieu/hue_rag` (`[main]`) + `18` worktree `/swarm` cũ của các đợt `p26`–`p30` chờ chủ dự án duyệt xoá cuối đợt.
7. Bẫy của phiên:
   - **Không dùng CARTO basemaps** (`basemaps.cartocdn.com`) vì 2025–2026 đã đòi API key hoặc đóng watermark; dùng **Esri** cho `TILE_TEMPLATE`.
   - **Không dùng `motion/react` và phải bỏ `url("data:image/svg+xml,...")` ở `so_tay.css:68`** để sạch 100% dưới CSP `style-src 'self'` và `img-src 'self' blob:`; tận dụng `<ViewTransition>` có sẵn trong `react@19.3.1` + CSS Scroll-Driven.
   - Khi cập nhật `diem_v17`, **tuyệt đối loại `Nhà Cũ Bistro`** (đã đóng cửa vĩnh viễn) và `Ki-ốt Trà Huế` (take-away); trên bản đồ chỗ ở ghi rõ `"115 cơ sở có vị trí"` (vì `61` cơ sở gồm `40` homestay chưa có toạ độ).
   - Không chạy lại `scripts/bat_he_thong.sh` khi chưa bắt đầu thi công/kiểm chứng thật để không xáo trộn log cũ (đã sao lưu ở `data/test_tay_2026-12-02/`).
