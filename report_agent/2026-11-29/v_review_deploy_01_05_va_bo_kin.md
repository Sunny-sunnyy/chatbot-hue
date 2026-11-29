# Review: Deploy AWS chuẩn hoá `01 → 05` & Đề bài bộ test kín GPT 6.2 Sol

Decision: ready_for_user_confirmation
Người kiểm: verifier (phiên kiểm độc lập)
Date: 21:34 29/11/2026
Canonical guide: `docs/superpowers/specs/2026-11-29-deploy-aws-chuan-hoa-01-05.md`, `session_prompt/HIEN_TRANG.md`, `guides/khung/GOI_REVIEW_KHAC_HANG.mau.md`
Implementation report: bài đăng bảng tin swarm `#6`, `#8`, `#10` (`sol-brief`); `#11`, `#12`, `#14` (`deploy-infra`); `#15` (`deploy-docs`)

## 1. Phạm vi đã review

1. **Mảng `sol-brief` (3 file ngoài git):**
   - `/home/minhhieu/hue_rag/gửi chatgpt/2026-11-29/DE_BAI_6_2_SOL_TAO_BO_TEST_BI_MAT.md`
   - `/home/minhhieu/hue_rag/data/bo_kin_moi_2026-11-29/tools/kiem_tra_schema_bo_de.py`
   - `/home/minhhieu/hue_rag/data/bo_kin_moi_2026-11-29/tools/chay_bo_de.py`
   - Đối chiếu với `session_prompt/HIEN_TRANG.md`, `backend/config/settings.yaml`, `backend/api/routes/chat.py`, `xuat.py`, `so_tay.py`, `hoan_tac.py`, `backend/llm/hoi_lai.py`, `backend/llm/pricing.py`, `frontend/src/chat.jsx`.
2. **Mảng `deploy-infra` (38 file trên nhánh `p27-deploy-infra` commit `dc142f1d`):**
   - `deploy/01_nen_tang_va_bi_mat/iam/hue-rag-deploy-policy.json` và `terraform/*`
   - `deploy/02_dong_goi_va_day_len/docker/*` (14 file)
   - `deploy/03_mang_va_may_chu/terraform/*` (7 file)
   - `deploy/04_giam_sat_va_quan_sat/terraform/*` (7 file)
   - `deploy/05_van_hanh_va_pha_sach/scripts/kiem_tra_sach_tai_nguyen.sh`
   - `backend/ops/preflight.py` và `backend/tests/test_dot9_preflight.py`.
3. **Mảng `deploy-docs` (10 file Markdown trên nhánh `p27-deploy-docs` commit `239f1796`):**
   - `deploy/README.md`, `deploy/00_KIEN_TRUC_VA_CHON_CONG_NGHE.md`, và toàn bộ 8 guide (`0_chuan_bi_tai_khoan_iam.md` đến `7_pha_sach_ha_tang.md`).

## 2. Findings

- **Blocker:** `0`
- **Major:** `0` (1 điểm `major` và 1 điểm `minor` phát hiện ở lượt đầu trên `sol-brief` tại `#7` đã được tác giả sửa xong và kiểm lại đạt tại `#8`–`#9`: `DE_BAI_6_2_SOL_TAO_BO_TEST_BI_MAT.md:56` đã đổi đường dẫn không tồn tại `len_ke_hoach_v2.py` thành `len_ke_hoach.py` và `lich_trinh_v2.py`; `chay_bo_de.py:_parse_sse_stream` đã gom thêm `status`, `lich_khung`, `lich_cau`, `lich_xong`, `sua_the` vào `assembled`).
- **Minor:** `0` tồn đọng.

## 3. Cách người kiểm chạy lại thật

- **Mảng `sol-brief` `[đã chạy]`:**
  - Script Python kiểm `0` từ `"cờ"` và tồn tại mọi đường dẫn `/home/minhhieu/hue_rag/...` trong `DE_BAI_6_2_SOL_TAO_BO_TEST_BI_MAT.md`.
  - Tạo dữ liệu JSONL giả lập (7 nhóm Đợt 6–9, kèm ca trùng A↔B và chuỗi `lich_rev` `409`) trong thư mục tạm `/tmp` (đã tự động xoá sạch):
    - `python3 data/bo_kin_moi_2026-11-29/tools/kiem_tra_schema_bo_de.py --suite-a ... --suite-b ...` (cả ca đạt lẫn ca bắt trùng `overlap_a_b`).
    - `python3 data/bo_kin_moi_2026-11-29/tools/chay_bo_de.py --suite ... --dry-run --no-server`.
    - `python3 data/bo_kin_moi_2026-11-29/tools/chay_bo_de.py --suite ... --live --endpoint stream --base-url http://127.0.0.1:<mock_port> --out ...` trên mock HTTP/SSE server cục bộ ở `/tmp` (kiểm nhận `status`, `lich_khung`, `lich_cau`, `lich_xong`, `sua_the`, `409` rev cũ và khẳng định không in nội dung câu/đáp án ra stdout/stderr).
- **Mảng `deploy-infra` `[đã chạy]`:**
  - `terraform fmt -check -recursive` cho `01`, `03`, `04` trong worktree `p27-deploy-infra`.
  - Sao chép riêng 3 thư mục `terraform/` sang `/tmp` rồi chạy `terraform init -backend=false -no-color && terraform validate -no-color` (giữ nguyên trạng thái sạch của worktree tác giả; dọn `/tmp` sau khi chạy).
  - `bash -n` trên toàn bộ 8 file `.sh`; `python3 -m json.tool` trên 2 file JSON; parse YAML bằng PyYAML trên 3 file `compose*.yml`; `git diff --check f62cd519..HEAD`.
  - Sao chép `backend/`, `deploy/` của worktree `p27-deploy-infra` sang `/tmp` nối symlink `data/` và `frontend/{public,dist}` từ cây chính, chạy `UV_PROJECT_ENVIRONMENT=/home/minhhieu/hue_rag/.venv uv run --no-sync python -m pytest tests/test_dot9_preflight.py -v`.
  - Chạy `uv run --no-sync python .../dung_ngu_canh.py --ref HEAD --du-lieu /home/minhhieu/hue_rag/data --chi-kiem`.
  - Kiểm tra Python mô phỏng dòng log `[2026-11-29 21:00:00] INFO - chat - chat_metrics {...}` đối chiếu 6 pattern Metric Filter trong `04/main.tf` và chạy mock `aws` CLI trong `/tmp` cho `keo_bi_mat_ssm.sh` + `kiem_tra_sach_tai_nguyen.sh`.
  - `[chỉ đọc code + tra cứu search_web]`: đối chiếu IAM policy `hue-rag-deploy-policy.json` với mọi resource ở `01`/`03`/`04`, SG, IMDSv2 `hop_limit=1`, `0` bí mật trong Terraform, `cw_agent_config.json`, `Caddyfile` (`encode @nen zstd gzip` loại 3 route SSE + `flush_interval -1`).
- **Mảng `deploy-docs` `[đã chạy + đối chiếu chéo]`:**
  - Kiểm tra `git status -s`, `git show --stat 239f1796`, `git diff --check f62cd519..HEAD`.
  - Script Python kiểm toàn bộ 10 file: `0` từ `"cờ"`, `0` tiền Bedrock, `0` `"sếp"`/`"công ty"`, đủ 6 mục chuẩn ở cả 8 guide, đối chiếu chéo 100% tên output Terraform, tên biến `terraform.tfvars`, tên tham số SSM, ECR repo, Log Group, Dashboard, đường dẫn script với mã thật của `deploy-infra`.
  - Chạy kiểm thực tế `grep -o '\.\./data/[^"[:space:]]*' backend/config/settings.yaml | sort -u` và kiểm tra cú pháp CloudWatch Logs Insights (`parse`, `jsonParse`, `sum(...)` có điều kiện) qua `search_web`.

## 4. Kết quả quan sát

- **Mảng `sol-brief`:**
  - Đường dẫn trong `DE_BAI_6_2_SOL_TAO_BO_TEST_BI_MAT.md` tồn tại đủ; `0` từ `"cờ"`, `0` lộ bí mật/`*sealed*`.
  - `kiem_tra_schema_bo_de.py` PASS (`0` errors, `0` overlaps trên bộ hợp lệ; quét `21` file / `1.111` mẫu công khai trong `knowledge-base-hue/evaluation/`; bắt được ca trùng A↔B trả exit `1` và không in câu hỏi/đáp án).
  - `chay_bo_de.py` PASS `--dry-run --no-server` (`0` USD, đếm ca/lượt + ước phí) và PASS `--live` với mock HTTP/SSE server (`git_sha`, cookie, `409` rev cũ, SSE `lich_khung`/`sua_the`, `0` lộ nội dung câu ra stdout/stderr).
- **Mảng `deploy-infra`:**
  - `terraform fmt -check -recursive` (`01`, `03`, `04`): exit `0`.
  - `terraform init -backend=false && terraform validate` (`01`, `03`, `04` trên `/tmp`): cả 3 đều `Success! The configuration is valid.`.
  - `bash -n` (8 `.sh`), `json.tool` (2 JSON), YAML parse (3 `compose*.yml`), `git diff --check`: exit `0`.
  - `pytest tests/test_dot9_preflight.py`: `6 passed in 0.65s`.
  - `dung_ngu_canh.py --chi-kiem`: `HEAD: settings.yaml trỏ tới 9 file riêng tư trong data/ · thiếu 0`.
  - Mock `aws` cho `keo_bi_mat_ssm.sh`: tạo file quyền `0600`, không in giá trị bí mật ra stdout/stderr; `kiem_tra_sach_tai_nguyen.sh`: exit `0` khi sạch, exit `1` khi còn tài nguyên giả lập.
- **Mảng `deploy-docs`:**
  - Đủ 10 file trên nhánh `p27-deploy-docs` (`239f1796`), `0` file code/TF/SH bị sửa ngoài phạm vi; `0` từ `"cờ"`, `0` Bedrock, `0` `"sếp"`/`"công ty"`, `0` bí mật.
  - Đủ 6 mục tại cả 8 guide; thứ tự phá ngược bắt buộc (`04 → 03 → rỗng S3 & ECR → 01 → SSM → IAM/OpenAI`) nhất quán ở `README.md`, `00_...md`, Guide 1, Guide 3, Guide 5, Guide 7; giải thích rõ giữ ẩn ghi nguồn OSM (`attributionControl: false`).
  - Toàn bộ tên output Terraform (`10/10` tên gọi), biến, SSM, Log Group, Dashboard, cờ script khớp `deploy-infra`.
  - Không còn thư mục tạm `/tmp/verify_*` sót lại trên máy.

## 5. Giới hạn hoặc phần chưa chạy

- Chưa chạy `terraform plan` / `terraform apply` / `terraform destroy` lên tài khoản AWS thật, chưa build image Docker thật (`dung_anh.sh`) và chưa chạy thử `thu_o_may.sh` / `ops.preflight --profile aws` trên container EC2 thật (ngoài phạm vi 0 tài nguyên AWS của đợt chuẩn bị này).
- Chưa đọc `.env` hay `*sealed*` cũ theo đúng ranh giới cấm; `chay_bo_de.py --live` mới kiểm trên mock HTTP/SSE server cục bộ ở `/tmp`, chưa gọi OpenAI thật (`gpt-6-luna`).

## 6. Decision và bước tiếp theo

- **Kết luận:** `ready_for_user_confirmation` — cả 3 mảng `sol-brief`, `deploy-infra` (`p27-deploy-infra @ dc142f1d`), và `deploy-docs` (`p27-deploy-docs @ 239f1796`) đều đạt `READY (0 blocker, 0 major)`.
- **Bước tiếp theo cho phiên điều phối / User:**
  1. Gộp `p27-deploy-infra` và `p27-deploy-docs` lên `main` (chú ý xoá hoặc chuyển thư mục `deploy/{docker,guides,terraform}` cũ nếu chọn dọn sạch trong bước gộp theo kế hoạch).
  2. Chủ dự án gửi `gửi chatgpt/2026-11-29/DE_BAI_6_2_SOL_TAO_BO_TEST_BI_MAT.md` cho GPT 6.2 Sol sinh Bộ A & Bộ B niêm phong.
  3. Khi bắt đầu dựng hạ tầng thật trên AWS, thực thi tuần tự Guide 0 → Guide 7 và xác nhận lại thực tế qua `ops.preflight --profile aws --strict-demo --json` cùng 1 lượt SSE thật.

Lượt review này KHÔNG cho biết gì: hành vi thật của `terraform apply`, CloudWatch Agent thực tế trên Ubuntu 24.04 EC2, hay độ khó thực sự của Bộ A/Bộ B khi GPT 6.2 Sol sinh câu hỏi · hướng rộng hơn tôi thấy: khi gộp `p27-deploy-infra` và `p27-deploy-docs` vào `main`, nên dứt điểm dọn hoặc lưu trữ rõ phần `deploy/{docker,guides,terraform}` cũ để tránh người dùng mở nhầm hướng dẫn cũ.
