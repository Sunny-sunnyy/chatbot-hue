# Việc đang mở (sổ việc — cập nhật `08:38 30/11/2026`: ĐÃ GỘP `--squash` VÁ TRỌN GÓI `deploy 01–05` (`9dd1c863`) + `A-12` (`9ad1c283`) LÊN `main` · CHỜ QUYẾT ĐỊNH SOÁT VÒNG 2 / TEST LOCAL / CHẤM BỘ B)

> Sổ điều phối. Luật: `Session_Prompt.md`; cách làm: `WORKFLOW.md`. Hạn 120 dòng.

## A. Đợt hiện tại — Đã gộp xong đợt vá `30/11/2026` (`main @ 9ad1c283`)

- **Đã chốt & gộp xong sáng `30/11/2026`:**
  - `main @ 9dd1c863` (`fix(deploy): vá trọn gói P0-1..P0-5 và P1 cho deploy AWS 01-05 sau soát 6.2 Sol` — gộp `--squash` từ `p27-fix-deploy-infra` @ `81e90a84` và `p27-fix-deploy-docs` @ `27409f6e`, 34 file trong `deploy/`).
  - `main @ 9ad1c283` (`fix(assistant): chặn tra web và nhắc lập lịch khi định tuyến khẩn cấp (Bộ A A-12)` — gộp `--squash` từ `p27-fix-bo-a` @ `c457bde6`, 3 file `backend/llm/assistant.py`, `test_b6_tra_web.py`, `test_len_lich_dan_trang.py`).
- **Bộ B niêm phong (`data/bo_kin_moi_2026-11-29/sealed/bo_b_final_sealed.jsonl`):** `35` ca / `60` lượt (`54` lượt chat + `3` `.pptx`), **CHƯA TỪNG MỞ**, giữ chấm 1 lần trên bản đóng băng cuối.

### A.1. Các hạng mục `P0-1..P0-5`, `P1` & `A-12` ĐÃ VÁ XONG & KIỂM CHÉO ĐẠT
1. **`P0-1` Paid plan & khoá tài khoản:** xác nhận gói trả phí (`Paid plan`) trong README/Guide 0; thêm `aws_account_id` (`^\d{12}$`) + `allowed_account_ids` vào cả 3 tầng `01`, `03`, `04`; export đủ `AWS_REGION` & `AWS_DEFAULT_REGION` trong scripts & `may.env`.
2. **`P0-2` Cô lập quyền IAM & SSM chuẩn:** tách `deploy/01_nen_tang_va_bi_mat/iam/hue-rag-bootstrap-policy.json` (`HueRagBootstrapIAMAccess`) và thu hẹp `hue-rag-deploy-policy.json` (`PassRole` đúng 2 ARN role dự án, bỏ `ec2:*` thay bằng quyền cụ thể tại `ap-southeast-1`, bổ sung `logs:TestMetricFilter`, `logs:StopQuery`, `cloudwatch:GetMetricData`); `03/main.tf` thêm `aws:SourceArn` + `depends_on` cho Scheduler; Guide 0/1/3/4/6/7 dùng `aws ssm start-session --target "$ID"`, bỏ `ecr describe-repositories` bằng instance role.
3. **`P0-3` Tầng `03` allowlist:** `03/terraform/main.tf:105` đổi `"Let's Encrypt"` → `ACME` (0 dấu `'`, 6/6 mô tả qua allowlist EC2).
4. **`P0-4` Tầng `04` CloudWatch & Agent:** thay bằng `cw_agent_config.json.tftpl` qua `templatefile` (`log_group_name`, `$${aws:InstanceId}`, `timestamp_format`, `timezone: Local`), thêm widget `EC2 CPUCreditBalance (Standard)` & query `\n|`, đồng bộ `aws logs test-metric-filter` và 5 query Logs Insights ở Guide 5.
5. **`P0-5` Mật khẩu cửa vào web AWS (`/srv/hue/config/auth.caddy`):** `user_data.sh.tftpl` tạo `/srv/hue/config`, `Caddyfile` `import /etc/caddy/auth.caddy` + `Cache-Control: private`, `compose.yml` bind `:ro` (`create_host_path: false`), Guide 4 tạo hash qua prompt (`600`) + kiểm `401`/`200`, Guide 6 mục `3.6` hướng dẫn ~1 phút gỡ/bật sát ngày demo.
6. **`P1` Toàn bộ cụm kỹ thuật:** `keepalive 60s` ↔ Uvicorn `--timeout-keep-alive 75`; `Dockerfile` tách `uv export` & `grep`; `dong_goi.sh` ép `$RA` trống + kiểm YAML bằng `yaml.safe_load`; `dung_anh.sh` smoke không mạng (`PIL`/`tiktoken`/`pptx`/`torch`/`e5-small`/`.pptx`); `day_ecr.sh` kiểm `describe-image-scan-findings` theo digest + `aws s3 cp --no-follow-symlinks` theo `SHA256SUMS`; `user_data.sh.tftpl` idempotent + URL S3 chính thức; `03/variables.tf` siết regex; `kiem_tra_sach_tai_nguyen.sh` dùng `$HUE_SSM_PREFIX` + `[UNKNOWN]` exit `2`; Guide 4 dùng `--base-url http://127.0.0.1:8000` & stage theo `$SHA`; Guide 6 ghi chú `HUE_LUOT_MOI_NGAY=80` cho Bộ B; Guide 7 dừng CW Agent trước khi destroy `04`.
7. **`A-12` (`backend/llm/assistant.py`):** thêm `trace.emergency_by is None` ở `_before_model` (`2090`), `web_gate_open` (`2579`), `set_notice` (`2062`) và xử lý đường chạy song song `spec` ở `_merge_spec` (`3350–3354`), kèm unit test khoá cả 3 đường (`turn`, `stream`, `parallel`).

### A.2. Việc đang triển khai / bước kế (`30/11/2026`)
1. **Đang hỏi Hiếu:** Có gửi GPT 6.2 Sol **soát nhanh vòng 2** (chủ yếu kiểm kỹ bộ quyền IAM mới tách + cơ chế `auth.caddy`) trước khi test/deploy hay bỏ qua luôn.
2. **Bước kế:** Hiếu tự test local (`scripts/bat_he_thong.sh`) → vá gọn lần cuối (nếu có) → chấm **Bộ B niêm phong** đúng `1` lần → bật Docker Desktop dựng/thử ảnh local (`02`) → Hiếu chạy AWS `01 → 05` → cập nhật giáo trình cuối & dọn nhánh.

### A.3. Nhánh Git đang giữ (chờ Hiếu duyệt xoá)
- Đợt 9 + `deploy/` đã `--squash`: `p26-b-dot9-backend`, `p26-b-dot9-nhip2`, `p26-b-dot9-fix62`, `p26-c-dot9-frontend`, `p26-c-dot9-nhip2`, `p26-c-dot9-fix62`, `p26-d-giao-trinh-dot9`, `p26-d-giao-trinh-fix62`, `p26-dot9-full`, `p26-dot9-nhip1`, `p26-dot9-fix62`, `p27-deploy-infra`, `p27-deploy-docs`, `p27-fix-deploy-infra`, `p27-fix-deploy-docs`, `p27-fix-bo-a`, `stash@{0}`, 8 worktree `swarm-*`.
- 9 nhánh hồ sơ giữ đối chiếu: `thu-b-mo-doc-tiep` · `thu-c-khung-truoc` · `thu-b-ba-duong-tim` · `thu-b-dem-loi-dan` · `p9-b-dem-y-go-tat-2` · `p9-c-ve-loi-nho` · `p9-c-sua-2-het-vong` · `p9-b-vong-cuoi-chu-2` · `p9-e-chi-sang-len-ke-hoach`.
