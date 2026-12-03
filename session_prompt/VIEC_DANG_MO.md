# Việc đang mở (sổ việc — cập nhật `17:46 03/12/2026`: CHỐT SPEC MẪU 3 SÁNG↔TỐI & 4 CỤM, SẴN SÀNG `/swarm` THI CÔNG)

> Sổ điều phối. Luật: `Session_Prompt.md`; cách làm: `WORKFLOW.md`. Hạn 120 dòng.

## A. Hiện trạng khi kết phiên `17:46 03/12/2026` (`origin/main` + Spec `7da2b950b60d`)

- **Đã xong hôm nay (`03/12`, `$0 USD`):**
  - Kiểm toán đủ 8 lớp toàn bộ `frontend/src/`, nghiên cứu chuẩn UX/animation/tile bản đồ 2026 (`React 19.3 <ViewTransition>`, `lucide-react`, Esri basemap, cảnh báo Carto đòi API key), rà Phần 6 (Bản đồ) & Phần 7 (Hỏi bằng ảnh) + đếm `24` quán cà phê kho, dựng `3` bản mẫu HTML tương tác (`data/thiet_ke_ui_2026-12-03/`).
  - Chủ dự án chọn **Mẫu 3 (Điện ảnh Cố Đô Đêm + nút chuyển Sáng↔Tối)** và chốt trọn **5 quyết định sản phẩm & UX** thành Master Spec: `docs/superpowers/specs/2026-12-03-nang-cap-ui-mau-3-va-4-cum-hau-test-tay.md` (**sha: `7da2b950b60d`**).
- **Trạng thái máy:** Qdrant `:6335` + server `:8010` vẫn giữ từ test tay `02/12` (log sao lưu ở `data/test_tay_2026-12-02/`); cổng preview mẫu `:8015` đã tắt; trần OpenAI hiện tại **`$1,00 USD`**.
- **Bộ B niêm phong (`data/bo_kin_moi_2026-11-29/sealed/bo_b_final_sealed.jsonl`):** `35` ca / `60` lượt (`54` chat + `3` `.pptx`), **CHƯA TỪNG MỞ**.

### A.1. Bước kế tiếp cho session mới (lần lượt)
1. **Nhắc chủ dự án gõ `/swarm` ngay sau bước mở phiên** để thi công song song trọn gói Master Spec `docs/superpowers/specs/2026-12-03-nang-cap-ui-mau-3-va-4-cum-hau-test-tay.md` (`sha: 7da2b950b60d`, mỗi worker sửa code dùng `workspace: "share"`):
   - **`be-rag`:** Cụm 2 (7 lăng tẩm `TOOL_LIMIT_TEXT`, `web_fallback.py` ẩn web khi phủ định, `giá vàng` trong `ROUTER_INSTRUCTIONS`) + Cụm 3 (bảng cà phê `diem_v17` loại `Nhà Cũ Bistro` & `Ki-ốt Trà Huế`, `sua_lich` 1–2 lượt lịch sử, `thay_bi_chan` sang hỏi chọn hướng, từ chối ngoài Huế `Nha Trang`) + Cụm 4 (`freeform_planning.py` & `delegated_action_guard.py`).
   - **`be-docx-plan`:** `python-docx` + `api/docx_export.py` + cache JSON Sổ tay & Hồ sơ (`0 USD`), sửa `_booking_url` + bỏ Agoda/Traveloka, bỏ `.ics`, đổi `TILE_TEMPLATE` sang Esri, mở rộng `/api/ban_do` đa lớp + `diem_gan` (`khoang_cach_v1`).
   - **`fe-design-system`:** `Cormorant Garamond` + `lucide-react`, hệ token Mẫu 3 Tối/Sáng (`data-theme` + `localStorage`), dọn 3 tầng CSS & bỏ `data:image/svg+xml` ở `so_tay.css:68`, `<ViewTransition>` + CSS Scroll-Driven sạch CSP, Lightbox `<dialog>`, đảo nav Sáng/Tối + Trang chủ `1536×695` + `TheKhachSan` 3 nút.
   - **`fe-pages`:** form ngang Lên kế hoạch + Homestay + Split-View đồng bộ 2 chiều + `BanDoLich` 1 instance `L.map` + nét đứt nối ngày, `TrangBanDo` đa lớp + `tachGhim`, Chat textarea tự giãn + thẻ hỏi lại + chip hỏi tiếp `0 USD`, Hỏi ảnh Drag&Drop + 3 ảnh mẫu + *Thử lại*, Khám phá/Hồ sơ/Sổ tay/Chỗ ở/Thời kỳ/Giới thiệu gọt 100% chữ nội bộ & nối `.docx`.
   - **`reviewer`:** kiểm đối chiếu Spec (`pytest`, `npm run build`, Playwright `1536×695` & `390×844` ở cả `dark` & `light`, `0` CSP/Console error, `0` từ cấm, `0` ghi công ảnh).
   - **`d`:** cập nhật `bai_hoc/giao_trinh/` sau khi gộp xong vào `main` (`--squash`).
2. **Đánh giá độc lập bằng phiên Carbon:** sau khi gộp xong vào `main`, soạn gói brief đầy đủ để chủ dự án gửi sang **Carbon** soi toàn bộ hệ thống → đối chiếu & vá nếu có `P0/P1`.
3. **Khoá bản đóng băng → ước tính chi phí so với trần `$1` → chấm Bộ B niêm phong (`1` lần duy nhất) + chạy bù kiểm chứng còn nợ.**
4. **Kiểm gói Docker local (`deploy/02_*`) → triển khai AWS (`01 → 05`)** theo `deploy/HUONG_DAN_AGENT_DEPLOY.md` → xin duyệt dọn `18` worktree và nhánh cũ dưới đây.

### A.2. Nhánh Git đang giữ (chờ chủ dự án duyệt xoá)
- Đợt 9 + `deploy/` + `p28-*` + `p29-*` + `p30-*` + `refactor-2a-main` (`60a679b9`) đã `--squash`: `p26-*` (11), `p27-*` (9), `p28-*` (4), `p29-*` (3), `p30-*` (3), `stash@{0}`, các nhánh `refactor-2a-*` và `swarm-*` cũ.
- 9 nhánh hồ sơ giữ đối chiếu: `thu-b-mo-doc-tiep` · `thu-c-khung-truoc` · `thu-b-ba-duong-tim` · `thu-b-dem-loi-dan` · `p9-b-dem-y-go-tat-2` · `p9-c-ve-loi-nho` · `p9-c-sua-2-het-vong` · `p9-b-vong-cuoi-chu-2` · `p9-e-chi-sang-len-ke-hoach`.
