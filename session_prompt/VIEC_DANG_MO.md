# Việc đang mở (sổ việc — cập nhật `21:59 30/11/2026`: KẾT PHIÊN TỐI `30/11` · ĐÃ XONG ĐỢT `p29` Ở `main @ c7bed740` · CHỜ HIẾU TEST TIẾP E2E `2.4 → 9`)

> Sổ điều phối. Luật: `Session_Prompt.md`; cách làm: `WORKFLOW.md`. Hạn 120 dòng.

## A. Đợt kế tiếp — Hiếu test tiếp E2E `2.4 → 9`, vá gọn (nếu có), đồng bộ giáo trình, chấm Bộ B & Deploy (`main @ c7bed740`)

- **Đã hoàn tất & gộp `main` trong ngày `30/11` (`0 USD` OpenAI):**
  1. **Trưa `30/11` (`3221956f`, `03de6b1e`, `ff5be449`):** nâng cấp khung chat nổi (`512px`/`672px`), tiêu đề Trang chủ PA A `"Khám phá Huế"` (`[cách đọc, CHƯA xác nhận]`), cuộn mượt 1 lần (`IntersectionObserver`), Bản đồ tìm không dấu + popup ảnh/link bài `45/45`, tích hợp **40 Homestay sạch** (`v8_homestay.json`: `176` cơ sở), đồng bộ 14 file giáo trình, kiểm `dung_ngu_canh.py --chi-kiem` đủ `9/9` bảng riêng tư.
  2. **Tối `30/11` — Hiếu test E2E `0 → 2.3` và góp ý `2.png–10.png`; `/swarm` xử lý xong đợt `p29`:**
     - **`main @ 153bd400` (21 file UI + Backend):** đổi placeholder Trang chủ *"Bạn muốn hỏi gì về Huế?"*, thay bến *Hỏi bằng ảnh* thành **Chỗ ở Huế** (`#/cho-o`), bỏ khối 3 bước *Trợ lý trả lời thế nào*, dọn sạch chữ `"trong kho"`/`"kho tư liệu"`/`"đồ án tốt nghiệp"`/`"có thể sai"`/`"code"` ở mặt tiền & tên nguồn công cụ, đổi footer kiểu sản phẩm, tách `Nguồn tham khảo (N bài)` ↔ `Công cụ đã dùng (N)` ở `SourceLine`, sửa CSS căn đều `justify` cho cả `<li>` (`>= 641 px`), chỉnh lời chào tự nhiên Trợ lý Huế, và nâng cấp `core/so_vet.py` + `scripts/bat_he_thong.sh` in khung log pipeline chi tiết ra terminal khi chạy local (`settings.yaml` giữ `so_vet: false`, `chat_metrics` giữ nguyên).
     - **`main @ c7bed740` (1 file tự chứa):** dựng sơ đồ kiến trúc & pipeline HTML tương tác (`guides/so_do_kien_truc/kien_truc_va_pipeline_hue_rag.html`, 3 tab: Tổng thể · RAG & Agent drill-down + path-tracing · Lập lịch & Xuất tài liệu).
     - **Kiểm chứng độc lập (`verifier`, `0 USD`):** `142 passed, 0 failed, 31 errors` (31 error đều do Qdrant `:6335` tắt) + Playwright `1536×695` & `390×844` + kiểm sơ đồ HTML `0` console error.
- **Bộ B niêm phong (`data/bo_kin_moi_2026-11-29/sealed/bo_b_final_sealed.jsonl`):** `35` ca / `60` lượt (`54` chat + `3` `.pptx`), **CHƯA TỪNG MỞ**, giữ chấm đúng `1` lần trên bản đóng băng cuối.

### A.1. Lộ trình phiên sau (`01/12`)
1. Hiếu chạy lại `scripts/bat_he_thong.sh` xem giao diện + khung log pipeline terminal mới, mở xem `guides/so_do_kien_truc/kien_truc_va_pipeline_hue_rag.html`, rồi **test tiếp `guides/KICH_BAN_TEST_E2E_TOAN_BO_DU_AN.md` từ mục `2.4 → 9`** (đồng thời chốt giữ/đổi mẫu câu Trang chủ *"Khám phá Huế"* và giữ/bỏ `#34 Nhà nghỉ Mỹ Lem`).
2. Vá gọn (nếu phát sinh thêm từ `2.4 → 9`) + đồng bộ giáo trình `bai_hoc/giao_trinh/` cho đợt `p29` → chấm **Bộ B niêm phong** đúng `1` lần → Docker local (`02`) → AWS `01 → 05` → duyệt dọn nhánh/worktree cũ.

### A.2. Nhánh Git đang giữ (chờ Hiếu duyệt xoá)
- Đợt 9 + `deploy/` + `p28-*` + `p29-*` đã `--squash`: `p26-*` (11 nhánh), `p27-*` (9 nhánh), `p28-*` (4 nhánh), `p29-ui-polish`, `p29-backend-trace`, `p29-pipeline-diagrams`, `stash@{0}`, 15 worktree `swarm-*`.
- 9 nhánh hồ sơ giữ đối chiếu: `thu-b-mo-doc-tiep` · `thu-c-khung-truoc` · `thu-b-ba-duong-tim` · `thu-b-dem-loi-dan` · `p9-b-dem-y-go-tat-2` · `p9-c-ve-loi-nho` · `p9-c-sua-2-het-vong` · `p9-b-vong-cuoi-chu-2` · `p9-e-chi-sang-len-ke-hoach`.
