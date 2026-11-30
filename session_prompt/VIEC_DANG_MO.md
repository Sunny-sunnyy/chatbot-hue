# Việc đang mở (sổ việc — cập nhật `09:33 30/11/2026`: ĐÃ XONG ĐỢT VÁ VÒNG 2 SAU SOÁT 6.2 SOL (`24552ed8` + `1f59ab97`) · SẴN SÀNG TEST LOCAL → CHẤM BỘ B → DOCKER/AWS)

> Sổ điều phối. Luật: `Session_Prompt.md`; cách làm: `WORKFLOW.md`. Hạn 120 dòng.

## A. Đợt hiện tại — Đã hoàn tất trọn gói 2 vòng soát 6.2 Sol (`main @ 1f59ab97`)

- **Đã gộp xong trên `main` sáng `30/11/2026`:**
  - Vòng 1: `9dd1c863` (`deploy/ 01–05`, `34` file) và `9ad1c283` (`assistant.py` `A-12`, `3` file).
  - Vòng 2 (từ `KET_QUA_6_2_SOL_SOAT_VONG_2_DEPLOY.md`):
    - `main @ 24552ed8` (`fix(deploy): vá trọn gói các điểm vòng 2 từ soát 6.2 Sol` — gộp `--squash` từ `p27-fix2-deploy-infra` @ `94cb9747` và `p27-fix2-deploy-docs` @ `f7f65057`, `12` file trong `deploy/`).
    - `main @ 1f59ab97` (`fix(assistant): giữ dấu khẩn cấp qua retry, chặn triệu chứng cấp tính và bỏ cache` — gộp `--squash` từ `p27-fix2-bo-a` @ `f9f2a2e2`, `6` file trong `backend/`).
- **Bộ B niêm phong (`data/bo_kin_moi_2026-11-29/sealed/bo_b_final_sealed.jsonl`):** `35` ca / `60` lượt (`54` lượt chat + `3` `.pptx`), **CHƯA TỪNG MỞ**, giữ chấm 1 lần trên bản đóng băng cuối.

### A.1. Các hạng mục vòng 2 ĐÃ VÁ XONG & KIỂM CHÉO ĐẠT
1. **`G0` & `IAM` (`P0`/`P1`):** bỏ `env | grep '^AWS_'` thay bằng `unset` + `compgen -v AWS_`, ghi rõ tài khoản `$100` dành riêng đồ án `hue_rag`, phạm vi EC2 & gắn/gỡ tạm `HueRagBootstrapIAMAccess` (cả khi bật/tắt lịch ở `G6`); thêm `ec2:DeleteVolume` vào `hue-rag-deploy-policy.json`.
2. **`Caddyfile`, `G4`, `G6 3.6` (`P0`/`P1`):** `import /etc/caddy/auth.caddy` đầu `route { ... }` + `handle_errors 401` (`no-store`); Guide 4 ghi `auth.caddy` fail-closed qua tệp tạm `chmod 600`, `curl -u "$AUTH_USER"`, nhánh `--mode tar` dùng `$HUE_IMAGE`; Guide 6 `3.6` chịu chạy mở demo 2 lần (`khoá → mở → mở lại → khoá` kiểm `401 → 200 → 200 → 401` qua bash mô phỏng), bọc stage/copy/nâng/lùi trong `( set -euo pipefail; ... )` kèm kiểm hex SHA.
3. **`G2` & `day_ecr.sh` (`P1`):** thêm `--chi-s3` (resume upload S3 theo `SHA256SUMS` bỏ qua `docker push` tránh vướng `IMMUTABLE`) + tách cột findings bằng `IFS=$'\t'`.
4. **`G5` & `G7` & `kiem_tra_sach_tai_nguyen.sh` (`P0`/`P1`):** Guide 5 kiểm đủ 6 filter với 3 mã lỗi thật (`internal_error`, `generation_failed`, `stream_error_after_text`) + `exit 1` khi lệch, sửa Query 5, chờ `5 phút` `CPUCreditBalance`, nêu rõ cần đếm `list-metrics`, huỷ `04` dùng `systemctl disable --now`; Guide 7 & `kiem_tra_sach_tai_nguyen.sh` hỗ trợ `EXPECTED_ACCOUNT_ID`, `HUE_SSM_PREFIX`, ưu tiên thoát `2` (`UNKNOWN`) trước `1` (`CON_SOT`), `describe-volumes`, sửa trỏ bước & `17` mục kiểm.
5. **`backend` Mũi 4 (`P1`/`P2`):** `assistant.py` giữ `emergency_by` qua `_co_the_thu_lap_lich` và retry trong `answer_turn_stream_parallel` (lượt sau vẫn sạch); `lap_lich_tu_do.py` thêm 7 cụm triệu chứng cấp tính; `cache_tra_loi.py` loại `emergency_by is not None` (`151 passed` trên `main`, `0 USD`).

### A.2. Bước kế (`30/11/2026`)
1. **Hiếu tự test bản trên máy (`scripts/bat_he_thong.sh`)** → vá gọn lần cuối (nếu có).
2. **Chấm Bộ B niêm phong** đúng `1` lần trên bản đóng băng cuối → bật Docker Desktop dựng/thử ảnh local (`02`) → Hiếu chạy AWS `01 → 05` → cập nhật giáo trình cuối & dọn nhánh.

### A.3. Nhánh Git đang giữ (chờ Hiếu duyệt xoá)
- Đợt 9 + `deploy/` đã `--squash`: `p26-b-dot9-backend`, `p26-b-dot9-nhip2`, `p26-b-dot9-fix62`, `p26-c-dot9-frontend`, `p26-c-dot9-nhip2`, `p26-c-dot9-fix62`, `p26-d-giao-trinh-dot9`, `p26-d-giao-trinh-fix62`, `p26-dot9-full`, `p26-dot9-nhip1`, `p26-dot9-fix62`, `p27-deploy-infra`, `p27-deploy-docs`, `p27-fix-deploy-infra`, `p27-fix-deploy-docs`, `p27-fix-bo-a`, `p27-fix2-deploy-infra`, `p27-fix2-deploy-docs`, `p27-fix2-bo-a`, `p27-e2e-test-guide`, `stash@{0}`, 8 worktree `swarm-*`.
- 9 nhánh hồ sơ giữ đối chiếu: `thu-b-mo-doc-tiep` · `thu-c-khung-truoc` · `thu-b-ba-duong-tim` · `thu-b-dem-loi-dan` · `p9-b-dem-y-go-tat-2` · `p9-c-ve-loi-nho` · `p9-c-sua-2-het-vong` · `p9-b-vong-cuoi-chu-2` · `p9-e-chi-sang-len-ke-hoach`.
