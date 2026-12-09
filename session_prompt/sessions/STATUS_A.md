# STATUS_A — ĐÃ XONG & GỘP `main` GÓI VÁ PHƯƠNG ÁN 2 (`B01–B07`, `19:58 09/12/2026`, `@reviewer APPROVED`)

1. Đang dở:
   - Không còn việc dở trong đợt Thực nghiệm Chương 4 (`a27e1087`) lẫn Gói vá Phương án 2 (`B01–B07`).
2. Đã hoàn thành trong phiên `/swarm` ngày `09/12/2026`:
   - **Đợt 1 — Bộ Thực Nghiệm Chương 4 (`a27e1087`, `$0,494103 USD`):** Pilot + Formal 4 trục (`R=60`, `Q=80`, `E2 40×2`, `QA A/A 10×3`, `M=14`, `pass^3 5×3`, `I=36`, `S=12`) + UX Chromium 18 ca + 2 đề bài Codex/Opus 5.5 + `reviewer` `APPROVED` Cổng Pha 1–2–3 (`TONG_HOP_THUC_NGHIEM_CHUONG4.md`, `reviewer_chuong4_audit.md`).
   - **Đợt 2 — Đối chiếu Codex + Claude Opus 5.5 & chuẩn hóa Ch.4 (`$0 USD`):** `DOI_CHIEU_CODEX_VA_OPUS_55.md` (3 cột + `file:dòng` cho `B01–B07`), `tables_4_1_to_4_8_reconciled_v2.json` (`9e19263f70eb`; bản gốc `tables_4_1_to_4_8.json` giữ nguyên `d60e6d5ca64a`), khóa `tài liệu viêt bao cao/` trong `.gitignore` & `.githooks/pre-commit`.
   - **Đợt 3 — Gói vá Phương án 2 (`B01–B07`, `$0,158478 USD` formula / `$0,158358 USD` recorded):**
     - `fix-planner` (`B01`/`B02`/`B05`), `fix-chat-web` (`B03`/`B04`, `web_probe_b03.json` `1/8 → 7/8` giữ `0/6` bịa), `fix-vision-ui` (`B06a`/`B06b`/`B07`, 4-variant `vision_ablation_I36.json` giữ `mac_dinh` + trung tính `cauGhep` + UI fixes) gộp sạch `29` tệp (`+983/-209`, `0` xung đột).
     - Kiểm chứng sống trên `:8016` & Chromium thật (`1536×695` / `390×844`): `M=14` `3/14 → 8/14` strict PASS (`59/66` lượt sạch, `0` `bac_thang="nhieu"`, `0` raw slug `.docx`, `16/16` export), `B02_nghi_buoi` & `B05` đổi mưa Đại Nội → Bảo tàng Cổ vật PASS, `B03` live SSE `4/4` `co_muc` + `2/2` `Q_UNANS` `khong_tin_cay` (`0` `transient_exposure`), `B04` `3/3` seq + `5/5` concurrent (`0` retraction, `0` leak), `B06a`/`B06b`/`B07` đạt (`0 pageerror`, `0/5` tràn ngang mobile).
     - `@reviewer` (`gemini-4-neon-high`) chốt **`APPROVED`** (`0` Giỏ 1) tại `report_agent/2026-12-09/reviewer_goi_va_pa2_audit.md` (vét cạn `315` tổ hợp `B01`, đối soát raw log khớp `$0,158478`).
     - Squash-merge lên `main`, rebuild `frontend/dist` (`766ms`), `bash scripts/check_fast.sh` (`28 passed`), `441/441` unit test PA2 pass, viết `report_agent/2026-12-09/TONG_HOP_GOI_VA_PA2_HAU_CHUONG4.md`, push sạch (giữ nguyên tệp Session B).
3. Việc kế tiếp + "xong khi":
   - Chờ Hiếu quyết định bước tiếp theo (chấm tay `phieu_cham_tay_20_ca.md` nếu muốn bổ sung `Judge–Human`, đồng bộ `bai_hoc/giao_trinh/`, 4 ảnh nhóm sạch, hoặc deploy AWS `$100`).
4. Ai chờ mình ↔ mình chờ ai: Toàn bộ worker `/swarm` đã hoàn tất (`waiting`); mình báo cáo xong cho Hiếu.
5. Câu treo: 4 ảnh đại diện nhóm sạch; `terraform apply` AWS `$100` Phương án B; 2 điểm nhỏ Giỏ 3/Giỏ 2 (`parser.py:428`, `freeform_planning.py:118`).
6. Thứ đang chạy / rác (`19:58 09/12/2026`):
   - `git worktree list`: đã gỡ `/tmp/hr_a_pa2_int` và xóa nhánh tạm `fix-pa2-integrated`.
   - `ss -ltn | grep -E ':8016|:6335'`: `:8016` đã tắt sạch (`PORT_8016=0`); Qdrant `127.0.0.1:6335` đang bật (`9.540` điểm); `:8010` do Hiếu quản lý.
7. Bẫy của phiên:
   - Quota bên thứ 3 của `claude-opus-5-5-high` có cửa sổ 5 giờ riêng (`RESOURCE_EXHAUSTED 429`); nên điều phối model worker linh hoạt trên Gemini 4 (`hydrogen-high` / `neon-high`) khi cần.
   - `POST /api/anh/ung_vien` nhận raw bytes với `Content-Type: image/jpeg` (không phải multipart `/api/anh/nhan-dien`); `POST /api/lich/doi_mua` chỉ nhận `{"ngay": int}` (`extra="forbid"`).
