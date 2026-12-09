# Việc đang mở — cập nhật `20:51 09/12/2026`: KẾT PHIÊN SẠCH (`main @ 4135afe`), XONG CHƯƠNG 4 & GÓI VÁ PHƯƠNG ÁN 2 (`B01–B07`)

> Sổ điều phối; luật `Session_Prompt.md`, cách làm `WORKFLOW.md`. Hạn 60 dòng.

## A. Hiện trạng

- **Đã hoàn tất & gộp `main` Gói vá Phương án 2 hậu Chương 4 (`B01–B07`, 29 tệp `+983/-209`, build lại `frontend/dist`, `$0,158478 USD`):**
  - **Báo cáo tổng hợp trước/sau & bảng ablation ảnh `I=36`:** `report_agent/2026-12-09/TONG_HOP_GOI_VA_PA2_HAU_CHUONG4.md` (hiện vật tách riêng tại `data/kiem_chung_goi_va_pa2_2026-12-09/`).
  - **Kiểm toán độc lập `@reviewer` (`gemini-4-neon-high`):** chốt **`APPROVED`** (`0` Giỏ 1, `2` nợ cũ Giỏ 2, `3` ghi chú nhỏ Giỏ 3) tại `report_agent/2026-12-09/reviewer_goi_va_pa2_audit.md`.
  - **Kết quả chính đo sống trên `:8016` & Chromium thật (`1536×695` / `390×844`):** `M=14` `3/14 → 8/14` strict PASS (`59/66` lượt sạch, `0` vi phạm `bac_thang="nhieu"`, `0` raw slug `.docx`); `B02_nghi_buoi` & `B05` đổi mưa Đại Nội → Bảo tàng Cổ vật PASS; `B03` web paired `1/8 → 7/8` (`0/6` bịa) & live SSE `4/4` `co_muc` (`0` `transient_exposure`); `B04` `3/3` seq + `5/5` concurrent (`0` retraction, `0` leak); `B06a` giữ `mac_dinh` theo sàn `>=21/24` + trung tính `cauGhep`; `B06b` & `B07` `0 pageerror`, `0/5` tràn ngang mobile.
  - **Toàn vẹn mốc Chương 4 gốc (`a27e1087`):** `tables_4_1_to_4_8.json` giữ nguyên SHA-256 `d60e6d5ca64a...`; bản chuẩn hóa `tables_4_1_to_4_8_reconciled_v2.json` (`9e19263f70eb`) và `TONG_HOP_THUC_NGHIEM_CHUONG4.md` giữ nguyên bảng số gốc.
  - **Rào an toàn repo public:** `tài liệu viêt bao cao/` đã khóa trong `.gitignore` và `.githooks/pre-commit`.

### A.1. Khối Session A — Điều phối, Kỹ thuật, Cải thiện/Tối ưu hệ thống

1. **Chấm tay người thật 20 ca (tùy Hiếu):** điền `Judge–Human` $\kappa$ ở Bảng 4.7 khi Hiếu chấm `data/thuc_nghiem_chuong4_2026-12-09/tong_hop/phieu_cham_tay_20_ca.md` (dòng chấm chéo LLM khác hãng Opus 5.5 đã điền tách riêng).
2. **Đồng bộ giáo trình & tồn đọng nhẹ:** cập nhật `bai_hoc/giao_trinh/` (Chương 4 + PA2); dọn 2 điểm nhỏ từ biên bản `@reviewer` khi có đợt bảo trì sau (`schedule_edit/parser.py:428` chặn cụm danh từ `"khu nghỉ dưỡng"` và `freeform_planning.py:118` cho `"Từ TP Hồ Chí Minh"`); đếm `0 USD` ý `#106` (`CLIP`/`SigLIP` trên `I=36`); tích hợp 4 ảnh nhóm sạch khi Hiếu cung cấp.
3. **Deploy AWS (`$100` credit, Phương án B):** chỉ chạy `terraform apply` khi Hiếu duyệt deploy.

### A.2. Khối Session B — Báo cáo ĐATN & Slide bảo vệ (việc riêng của B, A không can thiệp)

- Session B phụ trách nghiên cứu, soạn Báo cáo ĐATN (`.docx` Việt + Anh) & Slide bảo vệ (Khoa KHMT VKU — Định hướng KN & ĐMST) tại `/home/minhhieu/hue_rag/tài liệu viêt bao cao/`, tự do đọc/khám phá code & báo cáo, theo dõi riêng ở `session_prompt/sessions/STATUS_B.md`.

### A.3. Giới hạn theo dõi, vận hành & nhánh Git đang giữ

- **Giới hạn:** `F05` (theo dõi), `F07/F08/F12`, ảnh `unknown_giong_ma_khong_phai` giữ `mac_dinh` kèm cảnh giác `cauGhep`. **Vận hành:** `:8010`/`:6335` do Hiếu quản lý (hiện đều tắt lúc `20:51 09/12`, bật lại bằng `scripts/bat_he_thong.sh`); cổng tạm `:8016` đã tắt sạch.
- **Nhánh giữ:** `main` (`origin/main`), **9 nhánh hồ sơ** (`thu-b-mo-doc-tiep` · `thu-c-khung-truoc` · `thu-b-ba-duong-tim` · `thu-b-dem-loi-dan` · `p9-b-dem-y-go-tat-2` · `p9-c-ve-loi-nho` · `p9-c-sua-2-het-vong` · `p9-b-vong-cuoi-chu-2` · `p9-e-chi-sang-len-ke-hoach`), và nhánh local `tich-hop-spec-03-12`.
