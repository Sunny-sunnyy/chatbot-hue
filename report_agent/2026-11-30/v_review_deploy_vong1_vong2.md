# Biên bản kiểm chéo độc lập Vòng 1 & Vòng 2 — Deploy `01 → 05` & `assistant.py` (`30/11/2026`)

- **Người kiểm:** `@verifier` (độc lập, chỉ đọc, không sửa mã nguồn)
- **Điều phối ghi nhận:** Session A (`09:45 30/11/2026`)
- **Kết luận:** Cả hai vòng đều **ĐẠT (`ready`)**, đã gộp `--squash` lên `main`.

---

## 1. Vòng 1 (`main @ a8abefbc` → `9dd1c863` & `9ad1c283`)

- **Nhánh đã kiểm:**
  - `p27-fix-deploy-infra` (`81e90a84`, `24` file trong `deploy/01..05`)
  - `p27-fix-deploy-docs` (`27409f6e`, `10` file trong `deploy/README.md`, `00_KIEN_TRUC...`, `guide/0..7`)
  - `p27-fix-bo-a` (`c457bde6`, `3` file `backend/llm/assistant.py`, `test_b6_tra_web.py`, `test_len_lich_dan_trang.py`)

| Hạng mục | Bằng chứng đã kiểm | Kết quả |
|---|---|---|
| **`P0-1` (`Paid plan`, `aws_account_id`, vùng)** | `01`/`03`/`04` có `aws_account_id` (`^\d{12}$`), `allowed_account_ids = [var.aws_account_id]` trong 3 `versions.tf`, `tfvars.example` khớp; scripts & `may.env` + Guide `0–7` đặt đủ `AWS_REGION` & `AWS_DEFAULT_REGION`; `README`/`00_KIEN_TRUC`/Guide `0–1` ghi rõ `Paid plan`, kiểm credit & quota | **ĐẠT** |
| **`P0-2` (Tách bootstrap IAM, `PassRole`, Scheduler, SSM)** | `hue-rag-bootstrap-policy.json` (4 statement) tách riêng cho `HueRagBootstrapIAMAccess`; `hue-rag-deploy-policy.json` (19 statement) bỏ tạo/sửa/xoá IAM role/trust, `PassRole` khoá đúng 2 ARN role dự án, thay `ec2:*` bằng action cụ thể tại `ap-southeast-1`, thêm `logs:TestMetricFilter`, `logs:StopQuery` (`*`), `cloudwatch:GetMetricData`, `iam:ListInstanceProfiles`; `03/main.tf` thêm `aws:SourceArn` + `depends_on`; Guide `0/1/3/4/6/7` dùng `aws ssm start-session --target "$ID"`, bỏ `ecr describe-repositories` bằng instance role | **ĐẠT** |
| **`P0-3` (`03/main.tf` allowlist EC2)** | `03/main.tf:105` đổi `"Let's Encrypt"` → `ACME`; kiểm Python: `0` dấu `'`, `6/6` `description` qua allowlist EC2 | **ĐẠT** |
| **`P0-4` (Tầng `04`, CWAgent template, Dashboard, Guide 5)** | `cw_agent_config.json.tftpl` render qua `templatefile` (`log_group_name`, `$${aws:InstanceId}`, `timestamp_format`, `timezone: Local`); `04/main.tf` thêm `EC2 CPUCreditBalance (Standard)`, sửa nhãn & query `\n|`; `6` pattern khớp `100%` lệnh `aws logs test-metric-filter` ở Guide 5; Guide 5 sửa `5` query Logs Insights | **ĐẠT** |
| **`P0-5` (Mật khẩu chung `/srv/hue/config/auth.caddy`)** | `user_data.sh.tftpl` tạo `/srv/hue/config` (`0750`); `Caddyfile` `import /etc/caddy/auth.caddy`, `Cache-Control: private`; `compose.yml` bind `:ro` (`create_host_path: false`); Guide 4 tạo hash qua prompt (`600`) + kiểm `401`/`200`; Guide 6 mục `3.6` hướng dẫn ~1 phút mở tự do & bật lại | **ĐẠT** |
| **`P1` (Keepalive, packaging, smoke, manifest, preflight, Guide 0–7, script sạch)** | `keepalive 60s` ↔ `--timeout-keep-alive 75`; `Dockerfile` tách `uv export` & `grep`; `dong_goi.sh` ép `$RA` trống + `yaml.safe_load`; `dung_anh.sh` thêm smoke `PIL`/`tiktoken`/`pptx`/`torch`/`e5-small`/`.pptx`; `day_ecr.sh` dùng `describe-image-scan-findings` theo `imageDigest` + `aws s3 cp --no-follow-symlinks` theo `SHA256SUMS`; `user_data.sh.tftpl` idempotent + `timeout 300 snap wait`; `03/variables.tf` siết regex; `kiem_tra_sach_tai_nguyen.sh` dùng `$HUE_SSM_PREFIX` + `[UNKNOWN]`; Guide 4 `--base-url http://127.0.0.1:8000` & stage `$SHA`; Guide 6 `HUE_LUOT_MOI_NGAY=80`; Guide 7 dừng CW Agent trước khi phá `04` | **ĐẠT** |
| **`A-12` (`backend/llm/assistant.py` & tests)** | Thêm `trace.emergency_by is None` ở `_before_model` (`2090`), `web_gate_open` (`2579`), `set_notice` (`2062`), và `_merge_spec` (`3350–3354`) cho đường chạy song song `spec`; unit test khoá `turn`, `stream`, `parallel` | **ĐẠT** |

- **Lệnh kiểm Vòng 1 (`0 USD`):** `git diff --check` (`0` lỗi), `find deploy -name '*.sh' ... bash -n` (`ALL_SH_BASH_N_OK`), `terraform fmt -check -recursive deploy/` (`TF_FMT_OK`), kiểm `99` khối bash trong Guide `0–7` (`0` lỗi), `pytest` `144 passed` (6 file chính trên `main`) + `157 passed, 13 deselected` (`test_b6_tra_web.py` offline).

---

## 2. Vòng 2 (`main @ e01031e6` → `24552ed8` & `1f59ab97`)

- **Nhánh đã kiểm:**
  - `p27-fix2-deploy-infra` (`94cb9747`, `4` file trong `deploy/`)
  - `p27-fix2-deploy-docs` (`f7f65057`, `8` file trong `deploy/`)
  - `p27-fix2-bo-a` (`f9f2a2e2`, `6` file trong `backend/`)

| Hạng mục | Bằng chứng đã kiểm | Kết quả |
|---|---|---|
| **`G0` — Không in `env \| grep '^AWS_'`, ranh giới tài khoản riêng** | `0` lần xuất hiện `env \| grep '^AWS_'` trong 10 file docs; Guide 0 dùng `unset AWS_ACCESS_KEY_ID AWS_SECRET_ACCESS_KEY AWS_SESSION_TOKEN` + `compgen -v AWS_`, ghi rõ tài khoản `$100` dành riêng đồ án `hue_rag`, phạm vi EC2 & gắn/gỡ tạm `HueRagBootstrapIAMAccess` | **ĐẠT** |
| **`G4` & `G6` (`3.6`) — Auth fail-closed & mở demo 2 lần không mất khoá** | Guide 4 ghi qua tệp tạm `chmod 600` + kiểm `$2*` & `basic_auth` trước `mv -f`, dùng `curl -u "$AUTH_USER"`. Mô phỏng Bash trích đúng khối lệnh Guide 6 `3.6`: `khoá → mở → mở lại → khoá` giữ nguyên hash trong `auth.caddy.khoa` (`GUIDE6_3_6_SEQUENCE_OK`, thiếu backup thoát `1`, gọi `dc up -d --no-deps --force-recreate caddy`) | **ĐẠT** |
| **`Caddyfile` `401` không dính `immutable`** | `import /etc/caddy/auth.caddy` đặt đầu khối `route { ... }` trước `header @static_assets`/`@static_media`; `handle_errors 401` đặt `WWW-Authenticate` + `Cache-Control "no-store"` + `respond 401` | **ĐẠT** |
| **`day_ecr.sh --chi-s3` & `IFS=$'\t'` + `G2`** | Hỗ trợ `--chi-s3` (khớp Guide 2) và `IFS=$'\t'`. Mô phỏng cô lập: bỏ qua `docker`, parse đúng `Detail` nhiều từ + `Severity summary`, upload đúng manifest với `--no-follow-symlinks` | **ĐẠT** |
| **`G4/G6` stage `set -euo pipefail`, `--mode tar`, preflight** | Guide 4 & 6 bọc stage/copy/nâng/lùi trong `( set -euo pipefail; ... )` kèm kiểm hex SHA; Guide 4 `--mode tar` dùng `$HUE_IMAGE`; Guide 6 bỏ `--base-url` khi không `--live` + nhắc kiểm SSE + gắn/gỡ `HueRagBootstrapIAMAccess` cả khi tắt lịch | **ĐẠT** |
| **`G5` `test-metric-filter`, Query 5, `CPUCreditBalance`, series & disable agent** | Guide 5 kiểm đủ `6` filter với `7` mẫu (đủ `3` mã lỗi thật, `hoi_lai`, `anh_metrics`), ép `exit 1` khi lệch; Query 5 lọc đúng mã lỗi thật; chờ `5 phút` cho `CPUCreditBalance`; nêu rõ cần đếm `list-metrics`; huỷ `04` dùng `systemctl disable --now amazon-cloudwatch-agent` | **ĐẠT** |
| **`G7`, `kiem_tra_sach_tai_nguyen.sh` & `ec2:DeleteVolume`** | `hue-rag-deploy-policy.json` (`19` statement) thêm `ec2:DeleteVolume`; Guide 7 khớp `EXPECTED_ACCOUNT_ID`, `HUE_SSM_PREFIX`, `disable --now`, `describe-volumes`, `17` mục kiểm. Mô phỏng cô lập 5 ca: `sts-fail → 2`, `wrong-account → 1`, `mixed → 2`, `only-sot → 1`, `clean → 0` | **ĐẠT** |
| **Mũi 4 `backend` (retry, `lap_lich_tu_do`, cache)** | `assistant.py` giữ `emergency_by` qua `_co_the_thu_lap_lich` & retry trong `answer_turn_stream_parallel`; `lap_lich_tu_do.py` thêm `7` cụm triệu chứng cấp tính; `cache_tra_loi.py` loại `emergency_by is not None`. Pytest trực tiếp trên `main`: `151 passed, 1 warning in 17.13s` (+ `test_cache_tra_loi.py` `21 passed, 5 deselected`; `test_b6_tra_web.py` `157 passed, 13 deselected`) | **ĐẠT** |

- **Chưa kiểm (ranh giới máy/sandbox):** `caddy validate` trên Docker thật, `terraform validate`/`plan`/`apply`/`destroy`, `aws logs test-metric-filter`, `docker build`, và 18 ca pytest lọc bỏ cần Qdrant `:6335`.
