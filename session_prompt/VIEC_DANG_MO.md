# Việc đang mở — cập nhật `10:56 10/12/2026`: KẾT PHIÊN SẠCH A (`main`), XONG ĐỒNG BỘ GIÁO TRÌNH & BÀN GIAO KIỂM TOÁN + GÓP Ý HIẾU CHO B (`$0 USD`)

> Sổ điều phối; luật `Session_Prompt.md`, cách làm `WORKFLOW.md`. Hạn 60 dòng.

## A. Hiện trạng

- **Đã hoàn tất sáng `10/12/2026` (`$0 USD` API):**
  - **Đồng bộ Giáo trình `bai_hoc/giao_trinh/` lên mốc `10/12` & gộp `main @ c6ffc02a`:** `43` tệp cập nhật đầy đủ Phần 1–2 (`08/12`), Chương 4 (`a27e1087`) & Gói vá PA2 (`4135afeb`); kiểm toán độc lập 2 vòng `@reviewer` chốt **`APPROVED`** (`0` Giỏ 1, `0` Giỏ 2) tại `report_agent/2026-12-10/reviewer_giao_trinh_10_12.md`.
  - **Kiểm toán độc lập Báo cáo ĐATN Tiếng Việt 106 trang của Session B & Góp ý Hiếu (`ảnh của hiêu/1–3.png`):** tổng hợp tại `report_agent/2026-12-10/a_kiem_toan_bao_cao_datn_vi_cua_b.md` (`16` Giỏ 1, `20` Giỏ 2, `14` Giỏ 3, `8` câu hội đồng) và `report_agent/2026-12-10/a_gop_y_hieu_va_doi_chieu_tra_my_cho_b.md` (chốt sửa bìa/phụ bìa, bỏ Header, lời cảm ơn xưng `"em"`, cấp 4 `a., b., c.`, xóa sạch dấu vết code/SHA/`HueRAG` so với mẫu Trà My, kèm 4 câu thảo luận cùng B).
- **Mốc trước (`09/12`, `4135afe`):** Gói vá PA2 (`B01–B07`, `$0,158478 USD`, `TONG_HOP_GOI_VA_PA2_HAU_CHUONG4.md`) và gốc Chương 4 (`a27e1087`, `d60e6d5ca64a` bất biến). `tài liệu viêt bao cao/` đã khóa `.gitignore` & `.githooks/pre-commit`.

### A.1. Khối Session A — Điều phối, Kỹ thuật, Cải thiện/Tối ưu hệ thống

1. **Chấm tay người thật 20 ca (tùy Hiếu):** điền `Judge–Human` $\kappa$ ở Bảng 4.7 khi Hiếu chấm `data/thuc_nghiem_chuong4_2026-12-09/tong_hop/phieu_cham_tay_20_ca.md` (dòng chấm chéo LLM khác hãng Opus 5.5 đã điền tách riêng), rồi cập nhật 2–3 dòng vào giáo trình nếu cần.
2. **Tồn đọng nhẹ & thử nghiệm `0 USD`:** dọn 2 điểm nhỏ từ biên bản `@reviewer` khi có đợt bảo trì sau (`schedule_edit/parser.py:428` chặn cụm danh từ `"khu nghỉ dưỡng"` và `freeform_planning.py:118` cho `"Từ TP Hồ Chí Minh"`); đếm `0 USD` ý `#106` (`CLIP`/`SigLIP` trên `I=36`); tích hợp 4 ảnh nhóm sạch khi Hiếu cung cấp.
3. **Deploy AWS (`$100` credit, Phương án B):** chỉ chạy `terraform apply` khi Hiếu duyệt deploy.

### A.2. Khối Session B — Báo cáo ĐATN & Slide bảo vệ (việc riêng của B, A không can thiệp)

- Session B phụ trách nghiên cứu, soạn Báo cáo ĐATN (`.docx` Việt + Anh) & Slide bảo vệ (Khoa KHMT VKU — Định hướng KN & ĐMST) tại `/home/minhhieu/hue_rag/tài liệu viêt bao cao/`, tự do đọc/khám phá code & báo cáo, theo dõi riêng ở `session_prompt/sessions/STATUS_B.md` (**A ↔ B tự đọc ngữ cảnh chung, không bắt Hiếu chuyển tin**). **Việc mở phiên ngay của B:** tự đọc đủ `report_agent/2026-12-10/a_gop_y_hieu_va_doi_chieu_tra_my_cho_b.md`, `a_kiem_toan_bao_cao_datn_vi_cua_b.md` và 3 biên bản `audit_b_ch123.md`, `audit_b_ch45.md`, `audit_b_quy_chuan_vku.md`, rồi chủ động thảo luận trực tiếp với Hiếu `4` câu hỏi mở (mục 3) trước khi sửa lại `.docx`.

### A.3. Giới hạn theo dõi, vận hành & nhánh Git đang giữ

- **Giới hạn:** `F05` (theo dõi), `F07/F08/F12`, ảnh `unknown_giong_ma_khong_phai` giữ `mac_dinh` kèm cảnh giác `cauGhep`. **Vận hành:** `:8010`/`:6335` do Hiếu quản lý (hiện đều tắt, bật lại bằng `scripts/bat_he_thong.sh`).
- **Nhánh giữ:** `main` (`origin/main`), **9 nhánh hồ sơ** (`thu-b-mo-doc-tiep` · `thu-c-khung-truoc` · `thu-b-ba-duong-tim` · `thu-b-dem-loi-dan` · `p9-b-dem-y-go-tat-2` · `p9-c-ve-loi-nho` · `p9-c-sua-2-het-vong` · `p9-b-vong-cuoi-chu-2` · `p9-e-chi-sang-len-ke-hoach`), và nhánh local `tich-hop-spec-03-12`.
