# Việc đang mở (sổ việc — cập nhật `22:18 29/11/2026`: KẾT PHIÊN 29/11 · ĐÃ XONG BỘ A (`30P/4Pa/0F/1HF`) + SOÁT DEPLOY 6.2 SOL (`GO sau vá P0`) · CHỜ CHỐT SÁNG MAI)

> Sổ điều phối. Luật: `Session_Prompt.md`; cách làm: `WORKFLOW.md`. Hạn 120 dòng.

## A. Đợt hiện tại — Chờ Hiếu chốt sáng mai rồi vá một lượt (`main @ ab9ae6e2`)

- **Đã xong trên `main @ 85866b19`:** dựng trọn bộ `deploy/` chuẩn hoá `01 → 05` (`00_KIEN_TRUC...`, `01` IAM/Budgets/SNS/S3/ECR, `02` Docker/ECR/Caddy HTTP/3 `zstd` giữ SSE, `03` VPC/EC2/SSM, `04` CloudWatch Agent/6 Metric Filters/5 Alarms/Dashboard, `05` vận hành/phá sạch, 8 guide khuôn 6 mục, cập nhật `ops/preflight.py`).
- **Kết quả chạy mù Bộ A (`data/bo_kin_moi_2026-11-29/KET_QUA_CHAM_BO_A.md`, `$0,037017`):** `35` ca / `63` lượt — **`30 PASS / 4 PARTIAL / 0 FAIL / 1 HARD_FAIL`** (`0` `5xx`/`429`/`retracted`, chữ đầu `p50=3,04s`/`p95=6,96s`):
  - `4 PARTIAL` không phải lỗi code: `A-09, A-23, A-30` (đạt 100% API, chỉ thiếu nhìn trình duyệt theo rubric); `A-15` (giữ lịch & gợi nút thay thay vì hỏi `them_hoi` vì 0 buổi thêm thẳng hợp lệ).
  - `1 HARD_FAIL` (`A-12`, câu đột quỵ ghép xin lịch): phần thiếu `115`/`112` thuộc phạm vi Hiếu đã chốt bỏ số khẩn cấp (không mở lại); **lỗi kỹ thuật thật cần vá 2 dòng** tại `backend/llm/assistant.py:2090,2578` (thêm `trace.emergency_by is None` để câu khẩn cấp không mở `tra_web` và không gắn dòng nhắc trang Lên kế hoạch).
- **Bộ B niêm phong (`data/bo_kin_moi_2026-11-29/sealed/bo_b_final_sealed.jsonl`):** `35` ca / `60` lượt (`54` lượt chat + `3` `.pptx`), **CHƯA TỪNG MỞ**, giữ chấm 1 lần trên bản đóng băng cuối.

### A.1. Điểm GPT 6.2 Sol chỉ ra cho `deploy/ 01–05` (`KET_QUA_6_2_SOL_SOAT_DEPLOY_01_05.md` — `GO sau khi vá P0`)
1. **`P0-1` Gói tài khoản & khoá account:** AWS cấp `$100` cho cả Free/Paid plan (Free plan có thể khoá `t3a.medium`/`t3a.large`) → thêm kiểm Free/Paid + ngày hết credit đầu Guide 0; thêm `allowed_account_ids` vào cả 3 `versions.tf` + đặt đủ `AWS_REGION` & `AWS_DEFAULT_REGION`.
2. **`P0-2` Cô lập quyền IAM & vòng đời:** tách quyền bootstrap IAM hoặc dùng boundary + siết `PassRole` theo đúng ARN; bổ sung `logs:TestMetricFilter`, `logs:StopQuery` (`*`), `cloudwatch:GetMetricData`; thêm `SourceArn` + `depends_on` cho Scheduler (`03/main.tf`); đổi lệnh mở phiên SSM ở Guide 3/4/6 sang `aws ssm start-session --target "$ID"` (bỏ `AWS-StartInteractiveCommand`); bỏ lệnh `ecr describe-repositories` dùng instance role ở Guide 3:180–182; sửa mô tả Guide 0:51.
3. **`P0-3` Lỗi chắc chắn nổ khi `apply` tầng `03`:** `deploy/03_mang_va_may_chu/terraform/main.tf:105` chứa dấu `'` trong `"Let's Encrypt"` (API EC2 cấm U+0027) → đổi sang `ACME` và kiểm allowlist mô tả các rule khác.
4. **`P0-4` Tầng `04` CloudWatch & Agent:** thêm bước `aws logs test-metric-filter` (mẫu dương/âm) đầu Guide 5; đồng bộ tên Log Group từ Terraform vào `cw_agent_config.json` (dùng `templatefile`) + thêm `timestamp_format`; thêm widget `CPUCreditBalance` lên Dashboard + đổi tên panel lỗi; sửa query Logs Insights Guide 5 (`/chat_metrics\s+(?<json_str>\{.*\})/` và `sum(if(..., 1, 0))`).
5. **`P0-5` Chờ Hiếu chốt sáng mai (nói bằng lời đời thường):** đặt 1 mật khẩu cửa vào trang web AWS (chống người lạ/bot đốt tiền OpenAI; lưu hash ngoài gói nâng cấp; `Cache-Control: private`) HAY để mở tự do 1 chạm (dựa trần lượt IP + trần OpenAI).
6. **Cụm `P1` vá cùng lượt (đã đối chiếu code thật):**
   - `Caddyfile` (`keepalive 60s`) ↔ `Dockerfile`/`compose.yml` (Uvicorn `--timeout-keep-alive 75`) tránh race `502`.
   - Guide 4 `ops.preflight --profile aws --live` bổ sung `--base-url http://127.0.0.1:8000` (mặc định profile aws gọi cổng 80 sẽ lỗi).
   - `day_ecr.sh`: đổi sang `aws ecr describe-image-scan-findings` (query theo digest, bắt lỗi waiter), thêm `--no-follow-symlinks`, đóng gói thư mục sạch theo manifest; tách `uv export` và `grep` trong `Dockerfile`; tăng cường smoke không mạng trong `dung_anh.sh`.
   - Sửa 4 dòng `<placeholder>` lỗi `bash -n` (Guide 2:73, Guide 4:68/168, Guide 6:107); sửa `deploy/README.md:11` (SSM kéo ở Guide 4); stage thư mục theo SHA ở Guide 4/6 trước khi đè bản chạy.
   - `kiem_tra_sach_tai_nguyen.sh`: không nuốt lỗi ECR/Budgets thành sạch (báo `UNKNOWN` + exit khác 0), dùng đúng `$HUE_SSM_PREFIX` cho SSM/Log Group; Guide 7 dừng CW Agent trước khi phá `04`.
   - `user_data.sh.tftpl`: dùng URL `amazoncloudwatch-agent.s3.amazonaws.com` + `apt-get install`, kiểm `swapon`/fstab khi chạy lại, chặt regex biến `03/variables.tf`; ghi chú nâng `HUE_LUOT_MOI_NGAY=80` nếu chấm Bộ B (`54` lượt) qua web.

### A.2. Việc sáng mai ngay khi Hiếu quay lại
1. Hỏi Hiếu **đúng 1 câu đơn giản về mật khẩu trang web (`P0-5`, không thuật ngữ)** + hỏi Hiếu đã kiểm tra AWS `$100` là gói Free hay Paid chưa (`P0-1`).
2. Sau khi Hiếu chốt: giao `/swarm` vá trọn cụm `P0-1..P0-5` + `P1` trong `deploy/` và 2 dòng `backend/llm/assistant.py:2090,2578` (kèm test unit + thử lại ca `A-12`), review độc lập, `--squash` lên `main`.
3. Khi Hiếu test local xong (`scripts/bat_he_thong.sh`) → chấm **Bộ B niêm phong** đúng `1` lần → bật Docker Desktop dựng/thử ảnh local (`02`) → Hiếu chạy AWS `01 → 05` → cập nhật giáo trình cuối & dọn nhánh.

### A.3. Nhánh Git đang giữ (chờ Hiếu duyệt xoá)
- Đợt 9 + `deploy/` đã `--squash`: `p26-b-dot9-backend`, `p26-b-dot9-nhip2`, `p26-b-dot9-fix62`, `p26-c-dot9-frontend`, `p26-c-dot9-nhip2`, `p26-c-dot9-fix62`, `p26-d-giao-trinh-dot9`, `p26-d-giao-trinh-fix62`, `p26-dot9-full`, `p26-dot9-nhip1`, `p26-dot9-fix62`, `p27-deploy-infra`, `p27-deploy-docs`, `stash@{0}`, 5 worktree `swarm-*`.
- 9 nhánh hồ sơ giữ đối chiếu: `thu-b-mo-doc-tiep` · `thu-c-khung-truoc` · `thu-b-ba-duong-tim` · `thu-b-dem-loi-dan` · `p9-b-dem-y-go-tat-2` · `p9-c-ve-loi-nho` · `p9-c-sua-2-het-vong` · `p9-b-vong-cuoi-chu-2` · `p9-e-chi-sang-len-ke-hoach`.
