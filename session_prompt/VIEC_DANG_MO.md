# Việc đang mở (sổ việc — cập nhật `10:58 04/12/2026`: ĐÃ XONG GÓI VÁ A1 + A2 VÀO `main @ 9121154e`, MỞ GÓI VÁ A3 GIÁO TRÌNH)

> Sổ điều phối. Luật: `Session_Prompt.md`; cách làm: `WORKFLOW.md`. Hạn 120 dòng.

## A. Hiện trạng sau Gói Vá A1 + A2 (`10:58 04/12/2026`)

- **Đã hoàn tất & gộp `--squash` vào `main @ 9121154e` (`68` file rời, `$0,0216 USD` OpenAI, `reviewer` ngữ cảnh trắng `APPROVED`, `live-tester` kiểm lại `100% PASS`):**
  - Toàn bộ `3 P0` (`M-P0-01/02/03`), `25/26 P1` (còn `M-P1-26` giáo trình ở Gói Vá A3), cụm tối ưu `P2` (`M-P2-02..11`), và giữ nguyên `attributionControl: false` (`M-P2-01` theo chốt `09:31 04/12`).
  - `HUE_MO_SO_TAY_HO_SO=1` đã đặt mặc định trong `dong_goi.sh` & `thu_o_may.sh` (`M-P1-24`) sau khi khoá xong `M-P1-19` & `M-P1-20`.
- **Bộ B niêm phong (`data/bo_kin_moi_2026-11-29/sealed/bo_b_final_sealed.jsonl`):** `35` ca / `60` lượt (`54` chat + `3` `.pptx`), **CHƯA TỪNG MỞ**.

### A.1. Lộ trình thực thi tiếp theo (từ `main @ 9121154e`)

1. **Gói Vá A3 — Đồng bộ Giáo trình `bai_hoc/giao_trinh/` (`M-P1-26`, 1 lượt, thuộc hàng "Tự làm"):**
   - Giao worker `d` (hoặc mở mới trong `/swarm` sau `/compact`) viết lại kịch bản 18 bước `41_KE_LAI_TOAN_BO.md`, sửa mâu thuẫn nội bộ ở `06, 27, 30`, cập nhật `00, 05, 22, 25, 26, 31, 35, 36, 37, 38, 43, 44` và `guides/RUNBOOK_BAN_GIAO.md` khớp 100% bản code `main @ 9121154e` (Mẫu 3 Sáng↔Tối, Esri 3 lớp không credit, `.docx` `0 USD`, Sổ tay/Hồ sơ mặc định bật, 166/176 chỗ ở gồm 40 Homestay, Hỏi lại 3 tầng, ảnh mẫu #1 Ngọ Môn `kinh_thanh`, sửa lịch trên `POST /api/chat`).
   - Đối chiếu số & khẳng định với code bằng agent con / phiên ngữ cảnh sạch trước khi gộp `--squash` vào `main`.
2. **Khoá bản đóng băng (`tag` Git) → Chấm Bộ B niêm phong (`1` lần duy nhất, trần `$1,00 USD`) + chạy bù `1` lượt sửa lịch mức 1.**
3. **Kiểm gói Docker (`deploy/02_*`: `dung_anh.sh` + `thu_o_may.sh`) → Triển khai AWS (`01 → 05`, theo Kịch bản 4 `~$63,16 / 45 ngày`)** → xin chủ dự án duyệt xoá các worktree/nhánh cũ ở mục `A.2`.

### A.2. Nhánh Git đang giữ (chờ chủ dự án duyệt xoá)
- Đợt 9 + `deploy/` + `p28-*` + `p29-*` + `p30-*` + `p31-goi-va-a1-a2` (`9121154e`) + `refactor-2a-main` (`60a679b9`) + `tich-hop-spec-03-12` (`349c5cc8`) đã `--squash`: `p26-*` (11), `p27-*` (9), `p28-*` (4), `p29-*` (3), `p30-*` (3), `p31-goi-va-a1-a2` (1), `stash@{0}`, các nhánh `refactor-2a-*` và `swarm-*` cũ.
- 9 nhánh hồ sơ giữ đối chiếu: `thu-b-mo-doc-tiep` · `thu-c-khung-truoc` · `thu-b-ba-duong-tim` · `thu-b-dem-loi-dan` · `p9-b-dem-y-go-tat-2` · `p9-c-ve-loi-nho` · `p9-c-sua-2-het-vong` · `p9-b-vong-cuoi-chu-2` · `p9-e-chi-sang-len-ke-hoach`.
