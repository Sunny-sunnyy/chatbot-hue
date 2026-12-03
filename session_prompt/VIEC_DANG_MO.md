# Việc đang mở (sổ việc — cập nhật `23:24 03/12/2026`: ĐÃ GỘP `--squash` VÀO `main @ 820960a7`, CHỜ ĐẨY GITHUB & PHIÊN CARBON HIGH)

> Sổ điều phối. Luật: `Session_Prompt.md`; cách làm: `WORKFLOW.md`. Hạn 120 dòng.

## A. Hiện trạng khi kết phiên `23:24 03/12/2026` (`main @ 820960a7`, chưa push `origin/main`)

- **Đã xong trọn vẹn tối `03/12` (`$0 USD` OpenAI):**
  - Thi công song song 4 luồng (`be-rag`, `be-docx-plan`, `fe-design-system`, `fe-pages`) + tích hợp (`integrator`) + kiểm độc lập 2 vòng bởi `reviewer` (kết luận **`Đạt`**, đóng sạch `F1–F7` + `M1–M6` + `profiles.py`) → gộp `--squash` vào **`main @ 820960a7`** (84 file).
  - Đã đồng bộ trên cây chính: `uv sync --offline` (`python-docx 1.2.0`), `npm --prefix frontend ci --offline && npm --prefix frontend run build` (`831ms`), `ruff check` sạch, kiểm nhanh 5 file pytest (`116 passed`).
  - Đã soạn sẵn đề bài chi tiết cho phiên **`Gemini 4 Carbon (High)`** chạy xuyên đêm tại `data/danh_gia_carbon_2026-12-03/DE_BAI_CARBON_HIGH.md` (trần test thật OpenAI **`$2,00–$2,50 USD`**).
- **Trạng thái máy:** `main` cục bộ đang đi trước `origin/main` (chủ dự án chọn đẩy sáng mai); nếu server `:8010` cũ từ `02/12` vẫn đang chạy thì cần khởi động lại bằng `scripts/bat_he_thong.sh` để nạp code mới.
- **Bộ B niêm phong (`data/bo_kin_moi_2026-11-29/sealed/bo_b_final_sealed.jsonl`):** `35` ca / `60` lượt (`54` chat + `3` `.pptx`), **CHƯA TỪNG MỞ**.

### A.1. Bước kế tiếp cho session mới (lần lượt)
1. **Đẩy `main` lên GitHub (`git push origin main`):** làm ngay đầu buổi sáng (đêm `03/12` đã gác để chủ dự án nghỉ sớm).
2. **Đọc kết quả đánh giá của `Gemini 4 Carbon (High)`:** đọc `data/danh_gia_carbon_2026-12-03/KET_QUA_DANH_GIA_CARBON_HIGH.md` (và các file nháp kèm theo nếu có), đối chiếu lại từng phát hiện trên hệ thống thật → trình chủ dự án và vá các lỗi `P0/P1` + cân nhắc các đề xuất tối ưu được duyệt.
3. **Cập nhật Giáo trình `bai_hoc/giao_trinh/` (1 lượt):** sau khi xong bước 2, giao worker `d` cập nhật trọn vẹn cả đợt `03/12` + phần vá từ Carbon vào giáo trình và `00_GIAO_TRINH.md`.
4. **Khoá bản đóng băng → Chấm Bộ B niêm phong (`1` lần duy nhất, trần `$1,00 USD`) + chạy bù kiểm chứng còn nợ.**
5. **Kiểm gói Docker local (`deploy/02_*`) → triển khai AWS (`01 → 05`)** theo `deploy/HUONG_DAN_AGENT_DEPLOY.md` → xin duyệt dọn `18` worktree và nhánh cũ dưới đây.

### A.2. Nhánh Git đang giữ (chờ chủ dự án duyệt xoá)
- Đợt 9 + `deploy/` + `p28-*` + `p29-*` + `p30-*` + `refactor-2a-main` (`60a679b9`) + `tich-hop-spec-03-12` đã `--squash`: `p26-*` (11), `p27-*` (9), `p28-*` (4), `p29-*` (3), `p30-*` (3), `stash@{0}`, các nhánh `refactor-2a-*` và `swarm-*` cũ (`tich-hop-spec-03-12` vẫn giữ ở `349c5cc8` nếu chưa xoá nhánh).
- 9 nhánh hồ sơ giữ đối chiếu: `thu-b-mo-doc-tiep` · `thu-c-khung-truoc` · `thu-b-ba-duong-tim` · `thu-b-dem-loi-dan` · `p9-b-dem-y-go-tat-2` · `p9-c-ve-loi-nho` · `p9-c-sua-2-het-vong` · `p9-b-vong-cuoi-chu-2` · `p9-e-chi-sang-len-ke-hoach`.
