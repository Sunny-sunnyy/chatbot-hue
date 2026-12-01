# Việc đang mở (sổ việc — cập nhật `17:44 01/12/2026`: ĐÃ XONG `4.2–4.3` + GUIDE E2E + GIÁO TRÌNH · `main @ 8e8f2a8b` · CHỜ HIẾU TEST TỐI `01/12` & CHẶNG BỘ B / DEPLOY)

> Sổ điều phối. Luật: `Session_Prompt.md`; cách làm: `WORKFLOW.md`. Hạn 120 dòng.

## A. Đợt kế tiếp — Đón test tối `01/12`, chấm Bộ B & Deploy (`main @ 8e8f2a8b`)

- **Đã hoàn tất & gộp `main` trong ngày `01/12`:**
  1. **Nghiên cứu AI FDE (`0 USD`) & `main @ 08ea221a` (`REVIEWER.md` + quy tắc `/compact`)** + **`main @ 4c854a70`** (vá 5 lỗi Giỏ 1, nâng cấp Hỏi ảnh đi thẳng, dọn chữ sót `p29`, rebuild `frontend/dist/`, `240` offline + `61` Qdrant + `preflight 7/7` + E2E Chromium `$0,02042`).
  2. **`main @ 34d60218` (`$0,000323`, qua `@reviewer` `0` Giỏ 1):** xử lý mục `4.2–4.3` (Lập lịch câu tự do: hỗ trợ `"hành trình"` không nới câu kể mơ hồ, mở rộng hẹp `_TAO_LICH_MOI` + `LAP_LICH_TU_DO_INSTRUCTIONS` cho đổi ý / tạo lại lịch mới toàn phần giữ nguyên rào sửa cục bộ `sua_lich_v2`; `37` ca test mới, `80 + 29 + 19` pytest PASS, `0/176` Golden, `3/3` live `gpt-6-luna`) + đồng bộ 4 chỗ lệch trong `guides/KICH_BAN_TEST_E2E_TOAN_BO_DU_AN.md` (`1.1`, `1.2`, `4.2–4.3`, `7.1–7.3`).
  3. **`main @ 8e8f2a8b` (`0 USD`, qua `@reviewer` `0` Giỏ 1):** đồng bộ trọn `28` file `bai_hoc/giao_trinh/` theo `p29`, `01/12`, E2E và bản vá `4.2–4.3` (`0` từ `"cờ"`).
- **Bộ B niêm phong (`data/bo_kin_moi_2026-11-29/sealed/bo_b_final_sealed.jsonl`):** `35` ca / `60` lượt (`54` chat + `3` `.pptx`), **CHƯA TỪNG MỞ**, giữ chấm đúng `1` lần trên bản đóng băng cuối.

### A.1. Lộ trình kế tiếp
1. Nhận phản hồi sau buổi Hiếu tự test tối `01/12` (`scripts/bat_he_thong.sh` — kiểm Hỏi ảnh mới, `4.2–4.3`, `Sao chép lịch` trên trình duyệt thường, xem sơ đồ HTML, chốt mẫu câu Trang chủ *"Khám phá Huế"* & `#34 Nhà nghỉ Mỹ Lem`).
2. Chấm **Bộ B niêm phong** đúng `1` lần trên bản đóng băng cuối → Docker local (`02`) → AWS `01 → 05` → duyệt dọn nhánh/worktree cũ.

### A.2. Nhánh Git đang giữ (chờ Hiếu duyệt xoá)
- Đợt 9 + `deploy/` + `p28-*` + `p29-*` + `p30-*` đã `--squash`: `p26-*` (11 nhánh), `p27-*` (9 nhánh), `p28-*` (4 nhánh), `p29-ui-polish`, `p29-backend-trace`, `p29-pipeline-diagrams`, `p30-lap-lich-tu-do-42-43`, `p30-docs-e2e`, `p30-giao-trinh`, `stash@{0}`, 18 worktree `swarm-*`.
- 9 nhánh hồ sơ giữ đối chiếu: `thu-b-mo-doc-tiep` · `thu-c-khung-truoc` · `thu-b-ba-duong-tim` · `thu-b-dem-loi-dan` · `p9-b-dem-y-go-tat-2` · `p9-c-ve-loi-nho` · `p9-c-sua-2-het-vong` · `p9-b-vong-cuoi-chu-2` · `p9-e-chi-sang-len-ke-hoach`.
