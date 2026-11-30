# Guide 5 — Bật giám sát CloudWatch, Dashboard & 5 truy vấn Logs Insights (`04_giam_sat_va_quan_sat`)

- **Vị trí trong bộ deploy:** Tầng `04` (Terraform State 3). Guide trước: [`4_keo_goi_va_bat_he_thong.md`](../../03_mang_va_may_chu/guide/4_keo_goi_va_bat_he_thong.md). Guide kế: [`6_van_hanh_va_nang_cap.md`](../../05_van_hanh_va_pha_sach/guide/6_van_hanh_va_nang_cap.md).
- **Trạng thái kiểm chứng:** mã Terraform trong `deploy/04_giam_sat_va_quan_sat/terraform/` và mẫu `cw_agent_config.json.tftpl` đã qua kiểm tra `terraform fmt -check`, `terraform init -backend=false`, `terraform validate` và đối chiếu khớp cấu trúc dòng log `chat_metrics` của `backend/api/routes/chat.py`; chưa chạy `plan`/`apply` hoặc `aws logs test-metric-filter` lên tài khoản AWS thật.

---

## 1. Mục tiêu, chi phí & điều kiện vào

### Mục tiêu
Dựng toàn bộ lớp quan sát Production cho máy chủ `hue_rag` gồm **14 tài nguyên**, kiểm chứng 6 bộ lọc trên chính bộ phân tích AWS (`aws logs test-metric-filter`) và kích hoạt CloudWatch Agent trên EC2:
1. **CloudWatch Log Group:** đồng bộ từ biến Terraform (`${ssm_parameter_prefix}/application`, mặc định `/hue-rag/prod/application`, lưu giữ `14` ngày).
2. **SSM Parameter cấu hình Agent:** đồng bộ từ output `cw_agent_ssm_parameter_name` (mặc định `/hue-rag/prod/cloudwatch-agent-config`, render từ `cw_agent_config.json.tftpl` có `timestamp_format: "[%Y-%m-%d %H:%M:%S]"` và `timezone: "Local"` khớp giờ `Asia/Ho_Chi_Minh` của EC2), thu thập `cpu_usage_active`, `mem_used_percent`, `swap_used_percent`, `disk_used_percent` của `/` và đẩy `/srv/hue/logs/application.log` lên CloudWatch Logs.
3. **6 CloudWatch Metric Filters** (namespace `HueRag/LLMOps`) tự động đếm từ log `chat_metrics`:
   - `ChatRequests` (tổng lượt chat đi vào handler — **không** bao gồm lỗi `429` do middleware chặn trước và `422` sai định dạng đầu vào)
   - `ChatSystemErrors` (`outcome` thuộc `internal_error`, `generation_failed`, `stream_error_after_text` — **không** gồm lỗi `/health` hay lỗi validation trước stream)
   - `ChatRetracted` (`outcome: "retracted"` — bị rút sau kiểm nguồn)
   - `ChatRefusals` (`refusal: true` — từ chối ngoài kho)
   - `ChatCacheHits` (`cache: "trung"` — trúng cache trả lời)
   - `ChatWebFallbacks` (`has_web_section: true` — **chỉ** bật khi mục tham khảo web có nội dung trả về thật `outcome=co_muc`, không đếm lượt gọi tra web bị rỗng hay bị chặn)
   - *(Lưu ý vận hành: các alarm đang đặt `treat_missing_data = "notBreaching"` và metric filter đặt `default_value = "0"` — tức là nếu CloudWatch Agent ngừng hẳn không gửi log nào, alarm sẽ giữ trạng thái `OK` chứ không báo động mất dữ liệu; do đó luôn cần kiểm tra thêm trạng thái agent hoặc biểu đồ `ChatRequests`.)*
4. **5 CloudWatch Alarms** nối tới SNS `alert_topic_arn` của Tầng `01`:
   - `hue-rag-status-check-failed` (`StatusCheckFailed >= 1` trong 10 phút)
   - `hue-rag-cpu-high` (`CPUUtilization >= 85%` trong 15 phút)
   - `hue-rag-mem-high` (`mem_used_percent >= 85%` trong 15 phút)
   - `hue-rag-disk-high` (`disk_used_percent >= 80%` trong 10 phút)
   - `hue-rag-chat-system-errors` (`ChatSystemErrors >= 5` trong 5 phút)
5. **1 CloudWatch Dashboard:** `hue-rag-overview` tổng hợp cả chỉ số hạ tầng (CPU, **`EC2 CPUCreditBalance (Standard)`**, RAM, Swap, Disk) lẫn LLMOps & Logs Insights trên 1 màn hình AWS Console.

### Chi phí
- Nằm hoàn toàn trong **AWS Always-Free Tier** ở quy mô đồ án (`3` dashboard đầu miễn phí, `10` custom metric miễn phí, `10` alarm chuẩn miễn phí, `5 GB` log nạp + lưu + quét Logs Insights miễn phí mỗi tháng). Nếu dùng vượt Free Tier nhẹ: vài xu USD/tháng.

### Điều kiện vào
- Đã hoàn tất **Guide 1** (đã có `alert_topic_arn` và **đã bấm Confirm subscription trong email SNS**), **Guide 3** (đã có `instance_id`), và **Guide 4** (ứng dụng đang chạy và ghi log ra `/srv/hue/logs/application.log`).

---

## 2. Đầu vào cần chép từ bước trước

Lấy `account_id`, `instance_id` từ Tầng `03` và `alert_topic_arn` từ Tầng `01`:

```bash
export AWS_PROFILE=hue-rag-deploy
export AWS_REGION=ap-southeast-1
export AWS_DEFAULT_REGION=ap-southeast-1

ACCOUNT_ID=$(aws sts get-caller-identity --query 'Account' --output text)
ID=$(terraform -chdir=/home/minhhieu/hue_rag/deploy/03_mang_va_may_chu/terraform output -raw instance_id)
ALERT_ARN=$(terraform -chdir=/home/minhhieu/hue_rag/deploy/01_nen_tang_va_bi_mat/terraform output -raw alert_topic_arn)
echo "aws_account_id=$ACCOUNT_ID | instance_id=$ID | alert_topic_arn=$ALERT_ARN"
```

---

## 3. Từng lệnh chạy theo thứ tự (kèm giải thích vì sao)

### Bước 1 — Điền `terraform.tfvars` của Tầng `04`

```bash
cd /home/minhhieu/hue_rag/deploy/04_giam_sat_va_quan_sat/terraform
[ -e terraform.tfvars ] || cp terraform.tfvars.example terraform.tfvars
nano terraform.tfvars
```

Thay `3` giá trị `DIEN-...` bằng `ACCOUNT_ID` (`aws_account_id` 12 chữ số), `ID` và `ALERT_ARN` vừa lấy ở mục 2:

```hcl
aws_account_id  = "<12-chu-so-tai-khoan-aws-cua-ban>"
instance_id     = "<instance_id từ tầng 03>"
alert_topic_arn = "<alert_topic_arn từ tầng 01>"
```

Kiểm tra không còn chữ mẫu `DIEN-` và khoá quyền đọc:

```bash
grep -n 'DIEN-' terraform.tfvars || echo "OK: khong con chu mau"
chmod 600 terraform.tfvars
```

### Bước 2 — BẮT BUỘC: Kiểm chứng 6 Metric Filters trên bộ phân tích AWS (`test-metric-filter`) TRƯỚC khi dựng tầng `04`
*(Các pattern trong `04/terraform/main.tf` có dấu nháy lồng ghép trên dòng log có tiền tố `[YYYY-MM-DD HH:MM:SS] INFO - chat - chat_metrics {...}`. Phải kiểm chứng bằng chính API `aws logs test-metric-filter` với cả mẫu dương lẫn mẫu âm trước khi chạy `terraform apply`.)*

```bash
# Mẫu log giả lập đúng định dạng application.log:
# [0] success, cache=trung, has_web_section=false, refusal=false  -> khớp ChatRequests + ChatCacheHits
# [1] internal_error, refusal=false                               -> khớp ChatRequests + ChatSystemErrors
# [2] retracted, has_web_section=true, refusal=true               -> khớp ChatRequests + ChatRetracted + ChatRefusals + ChatWebFallbacks
# [3] dòng log khác không phải chat_metrics                        -> KHÔNG được khớp filter nào

MSG_OK='[2026-11-30 08:30:00] INFO - chat - chat_metrics {"outcome": "success", "cache": "trung", "refusal": false, "has_web_section": false}'
MSG_ERR='[2026-11-30 08:30:01] INFO - chat - chat_metrics {"outcome": "internal_error", "cache": "truot", "refusal": false, "has_web_section": false}'
MSG_RET='[2026-11-30 08:30:02] INFO - chat - chat_metrics {"outcome": "retracted", "cache": "truot", "refusal": true, "has_web_section": true}'
MSG_OTHER='[2026-11-30 08:30:03] INFO - api.app - Rate limited: ip=1.2.3.4 outcome=internal_error'

# Kiểm 6 pattern chính thức từ 04/terraform/main.tf:
for PAIR in \
  'ChatRequests|"chat_metrics"' \
  'ChatSystemErrors|?"\"outcome\": \"internal_error\"" ?"\"outcome\": \"generation_failed\"" ?"\"outcome\": \"stream_error_after_text\""' \
  'ChatRetracted|"\"outcome\": \"retracted\""' \
  'ChatRefusals|"\"refusal\": true"' \
  'ChatCacheHits|"\"cache\": \"trung\""' \
  'ChatWebFallbacks|"\"has_web_section\": true"'
do
  NAME=${PAIR%%|*}
  PAT=${PAIR#*|}
  echo "=== $NAME ==="
  aws logs test-metric-filter \
    --filter-pattern "$PAT" \
    --log-event-messages "$MSG_OK" "$MSG_ERR" "$MSG_RET" "$MSG_OTHER" \
    --query 'matches[].eventNumber' --output text
done
```

- **Kỳ vọng BẮT BUỘC trước khi qua Bước 3:**
  - `ChatRequests`: khớp `0  1  2` (KHÔNG khớp `3`)
  - `ChatSystemErrors`: chỉ khớp `1`
  - `ChatRetracted`: chỉ khớp `2`
  - `ChatRefusals`: chỉ khớp `2`
  - `ChatCacheHits`: chỉ khớp `0`
  - `ChatWebFallbacks`: chỉ khớp `2`

### Bước 3 — Kiểm tra và dựng Tầng `04` (`fmt` → `init` → `validate` → `plan` → `apply`)

```bash
cd /home/minhhieu/hue_rag/deploy/04_giam_sat_va_quan_sat/terraform
terraform fmt -check
terraform init -lockfile=readonly
terraform validate
terraform plan -out=giam_sat.tfplan
```

- **Đọc kỹ dòng cuối của `plan`:** phải đúng **`Plan: 14 to add, 0 to change, 0 to destroy.`**.
- Áp dụng hạ tầng giám sát và xuất tên tham số SSM + Log Group từ Terraform output:

```bash
terraform apply giam_sat.tfplan
rm -f giam_sat.tfplan
terraform output
CW_SSM_PARAM=$(terraform output -raw cw_agent_ssm_parameter_name)
LOG_GROUP=$(terraform output -raw log_group_name)
echo "CW_SSM_PARAM=$CW_SSM_PARAM | LOG_GROUP=$LOG_GROUP"
```

### Bước 4 — Kích hoạt CloudWatch Agent trên máy chủ EC2
Vào máy chủ EC2 qua SSM Session Manager:

```bash
aws ssm start-session --target "$ID"
```

Bên trong EC2, nạp cấu hình bằng đúng tên tham số SSM vừa in ở `CW_SSM_PARAM` (mặc định `/hue-rag/prod/cloudwatch-agent-config`) và kiểm tra trạng thái dịch vụ CloudWatch Agent:

```bash
sudo bash -lc 'set -a; . /srv/hue/may.env; set +a; \
  /opt/aws/amazon-cloudwatch-agent/bin/amazon-cloudwatch-agent-ctl \
    -a fetch-config -m ec2 -s -c "ssm:${HUE_SSM_PREFIX%/}/cloudwatch-agent-config" && \
  /opt/aws/amazon-cloudwatch-agent/bin/amazon-cloudwatch-agent-ctl -a status'
exit
```

- *Vì sao:* lúc `cloud-init` ở Guide 3, gói `amazon-cloudwatch-agent` đã được cài sẵn nhưng chưa có cấu hình để đẩy log/RAM. Lấy tên từ `${HUE_SSM_PREFIX%/}/cloudwatch-agent-config` (khớp output `cw_agent_ssm_parameter_name`) giúp luôn đúng kể cả khi bạn đổi `ssm_parameter_prefix`. Lệnh `-s` tự tạo service chạy ngầm và khởi động lại cùng máy mỗi lần tắt/bật.

### Bước 5 — Kiểm tra bảng Dashboard `hue-rag-overview` và xem datapoint thật
Lấy đường dẫn trực tiếp từ Terraform output (trên máy WSL):

```bash
terraform -chdir=/home/minhhieu/hue_rag/deploy/04_giam_sat_va_quan_sat/terraform output -raw dashboard_url; echo
```

Mở link vừa in ra (bằng tài khoản Root hoặc tài khoản Console có quyền xem CloudWatch) → sau `2–3 phút` sẽ thấy đủ **6 ô biểu đồ**:
1. `EC2 CPU & Active CPU (%)`
2. `EC2 CPUCreditBalance (Standard)` *(theo dõi điểm CPU credit để phát hiện sớm nếu `t3a.medium` bị bóp CPU do hỏi liên tục)*
3. `RAM, Swap & Disk Usage (%)`
4. `LLMOps — Lưu lượng Chat, Từ chối, Cache & Tra web`
5. `LLMOps — Lỗi hệ thống & Lượt bị rút`
6. `Logs Insights — Mọi lượt chat_metrics, WARNING & ERROR gần đây`

*(Kiểm tra thêm bằng CLI để chắc chắn các chỉ số CWAgent & EC2 thật sự có datapoint với đúng dimension `InstanceId`:)*

```bash
START_UTC=$(date -u -d '15 minutes ago' '+%Y-%m-%dT%H:%M:%SZ')
END_UTC=$(date -u '+%Y-%m-%dT%H:%M:%SZ')
for M in mem_used_percent swap_used_percent disk_used_percent cpu_usage_active; do
  echo "=== CWAgent/$M ==="
  aws cloudwatch get-metric-statistics \
    --namespace CWAgent --metric-name "$M" \
    --dimensions "Name=InstanceId,Value=$ID" \
    --start-time "$START_UTC" --end-time "$END_UTC" --period 60 --statistics Average \
    --query 'Datapoints[-2:].[Timestamp,Average]' --output text
done
aws cloudwatch get-metric-statistics \
  --namespace AWS/EC2 --metric-name CPUCreditBalance \
  --dimensions "Name=InstanceId,Value=$ID" \
  --start-time "$START_UTC" --end-time "$END_UTC" --period 300 --statistics Average \
  --query 'Datapoints[-2:].[Timestamp,Average]' --output text
```

### Bước 6 — 5 câu truy vấn CloudWatch Logs Insights sẵn dùng (copy-paste)
Vào AWS Console → **CloudWatch** → **Logs Insights** → chọn Log Group ở `$LOG_GROUP` (mặc định **`/hue-rag/prod/application`**) → chọn khoảng thời gian (ví dụ `1 day` hoặc `7 days`) → dán từng câu dưới đây và bấm **Run query**.

*(Lưu ý kỹ thuật: mỗi dòng log trong `/srv/hue/logs/application.log` có tiền tố `[YYYY-MM-DD HH:MM:SS] INFO - chat - chat_metrics {...}`, nên mọi câu truy vấn đều bắt buộc tách phần JSON bằng regex `/chat_metrics\s+(?<json_str>\{.*\})/` rồi gọi `jsonParse(json_str) as js` trước khi thống kê.)*

#### Truy vấn 1 — TTFT (`first_text_ms`) và Tổng thời gian phản hồi (`p50` / `p95`) theo tuyến
```text
filter @message like /chat_metrics /
| parse @message /chat_metrics\s+(?<json_str>\{.*\})/
| fields jsonParse(json_str) as js
| filter ispresent(js.outcome)
| stats count(*) as luot,
        avg(js.first_text_ms) as ttft_tb_ms,
        pct(js.first_text_ms, 50) as ttft_p50_ms,
        pct(js.first_text_ms, 95) as ttft_p95_ms,
        pct(js.total_ms, 50) as tong_p50_ms,
        pct(js.total_ms, 95) as tong_p95_ms
  by js.route
| sort luot desc
```

#### Truy vấn 2 — Chi phí OpenAI (`usd`) và Token (`input`, `cached`, `output`, `reasoning`) theo ngày
```text
filter @message like /chat_metrics /
| parse @message /chat_metrics\s+(?<json_str>\{.*\})/
| fields jsonParse(json_str) as js
| filter ispresent(js.usd)
| stats count(*) as luot,
        sum(js.usd) as tong_usd,
        avg(js.usd) as tb_usd_moi_luot,
        sum(js.input_tokens) as tong_input,
        sum(js.cached_tokens) as tong_cached,
        sum(js.output_tokens) as tong_output,
        sum(js.reasoning_tokens) as tong_reasoning
  by bin(1d) as ngay, js.model
| sort ngay desc
```

#### Truy vấn 3 — Tỉ lệ trúng bộ nhớ đệm câu trả lời (`cache = "trung"` vs `"truot"`)
```text
filter @message like /chat_metrics /
| parse @message /chat_metrics\s+(?<json_str>\{.*\})/
| fields jsonParse(json_str) as js
| filter ispresent(js.cache)
| stats count(*) as luot_duoc_tra,
        sum(if(js.cache = "trung", 1, 0)) as luot_trung,
        sum(if(js.cache = "truot", 1, 0)) as luot_truot,
        (sum(if(js.cache = "trung", 1, 0)) * 100.0 / count(*)) as ti_le_trung_pct
```

#### Truy vấn 4 — Phân rã độ trễ từng khâu (Định tuyến → Tìm kho → Dense → Ngữ cảnh → Sinh chữ → Kiểm trích dẫn)
```text
filter @message like /chat_metrics /
| parse @message /chat_metrics\s+(?<json_str>\{.*\})/
| fields jsonParse(json_str) as js
| filter js.outcome = "success"
| stats count(*) as luot,
        avg(js.routing_ms) as dinh_tuyen_ms,
        avg(js.search_ms) as tim_kho_ms,
        avg(js.dense_ms) as dense_ms,
        avg(js.context_ms) as ngu_canh_ms,
        avg(js.generation_ms) as sinh_chu_ms,
        avg(js.citation_ms) as kiem_trich_dan_ms,
        avg(js.total_ms) as tong_ms
  by js.route
```

#### Truy vấn 5 — Theo dõi lỗi hệ thống, từ chối ngoài kho & lượt bị rút câu (`loi_kiem`)
```text
filter @message like /chat_metrics /
| parse @message /chat_metrics\s+(?<json_str>\{.*\})/
| fields jsonParse(json_str) as js
| filter js.outcome != "success" or js.refusal = true or (ispresent(js.loi_kiem) and js.loi_kiem != "")
| fields js.outcome, js.refusal, coalesce(js.loi_kiem, "(khong)") as ma_loi_kiem, coalesce(js.status_code, 0) as http_status
| stats count(*) as so_luot by js.outcome, ma_loi_kiem, js.refusal, http_status
| sort so_luot desc
```

### Bước 7 — Kiểm chứng đường cảnh báo `Alarm → SNS → Email`
*(Bắt buộc thử 1 lần để chắc chắn khi máy treo thật thì email sẽ tới.)*

```bash
aws cloudwatch set-alarm-state \
  --alarm-name hue-rag-status-check-failed \
  --state-value ALARM \
  --state-reason "thu duong truyen canh bao email"
```

- Kiểm tra hộp thư: trong khoảng 1 phút sẽ nhận được email cảnh báo từ SNS `hue-rag-alerts` (chụp/ghi lại bằng chứng đã nhận được thư thật). Sau ~5–10 phút, CloudWatch tự đánh giá lại và đưa alarm về trạng thái `OK`.

---

## 4. Đầu ra đúng phải thấy

- `aws logs test-metric-filter`: cả 6 bộ lọc khớp đúng các mẫu dương và **không** khớp các mẫu âm.
- `terraform apply giam_sat.tfplan`: `Apply complete! Resources: 14 added, 0 changed, 0 destroyed.`
- Trên EC2: `amazon-cloudwatch-agent-ctl -a status` trả về JSON `"status": "running"`.
- Trên AWS CloudWatch:
  - Log Group `$LOG_GROUP` (mặc định `/hue-rag/prod/application`) có Log Stream `<instance_id>/application` chứa các dòng `chat_metrics` đúng mốc giờ `Asia/Ho_Chi_Minh`.
  - `get-metric-statistics` và Dashboard `hue-rag-overview` vẽ đủ datapoint thật cho `mem_used_percent`, `swap_used_percent`, `disk_used_percent`, `cpu_usage_active`, `CPUCreditBalance` và LLMOps.
  - 5 truy vấn Logs Insights chạy không lỗi cú pháp và trả về số liệu khi có lượt chat.
  - Hộp thư nhận được email báo động thử từ `hue-rag-alerts`.

---

## 5. Lệnh tự kiểm tra PASS / FAIL

```bash
export AWS_PROFILE=hue-rag-deploy AWS_REGION=ap-southeast-1 AWS_DEFAULT_REGION=ap-southeast-1
cd /home/minhhieu/hue_rag/deploy/04_giam_sat_va_quan_sat/terraform
LOG_GROUP=$(terraform output -raw log_group_name)

# 1. State khớp hạ tầng (PASS khi in "No changes.")
terraform plan

# 2. Log Group & Log Stream tồn tại (PASS khi thấy $LOG_GROUP và stream)
aws logs describe-log-groups --log-group-name-prefix "$LOG_GROUP" \
  --query 'logGroups[].[logGroupName,retentionInDays]' --output text
aws logs describe-log-streams --log-group-name "$LOG_GROUP" \
  --query 'logStreams[].logStreamName' --output text

# 3. Đủ 6 Metric Filters và 5 Alarms (PASS khi đếm đủ 6 và 5)
aws logs describe-metric-filters --log-group-name "$LOG_GROUP" \
  --query 'metricFilters[].filterName' --output text
aws cloudwatch describe-alarms --alarm-name-prefix "hue-rag-" \
  --query 'MetricAlarms[].[AlarmName,StateValue]' --output text

# 4. Dashboard tồn tại (PASS khi in hue-rag-overview)
aws cloudwatch list-dashboards --dashboard-name-prefix "hue-rag-" \
  --query 'DashboardEntries[].DashboardName' --output text
```

---

## 6. Cách lùi, gỡ lỗi hay gặp & lệnh huỷ riêng tầng này

### Gỡ lỗi hay gặp

| Thấy gì | Vì sao | Làm gì |
|---|---|---|
| `CWAgent` chạy nhưng không thấy `mem_used_percent` hoặc không có log | Quên chạy `fetch-config` ở Bước 4, hoặc `/srv/hue/logs/application.log` chưa có dòng nào (chưa ai chat) | Hỏi 1 câu trên web rồi chạy lại `fetch-config` với đúng `ssm:${HUE_SSM_PREFIX%/}/cloudwatch-agent-config`; kiểm tra `/opt/aws/amazon-cloudwatch-agent/logs/amazon-cloudwatch-agent.log`. |
| Ép `set-alarm-state` thành công nhưng không nhận được email | Chưa bấm link `"Confirm subscription"` ở Guide 1 Bước 5 | Kiểm tra `aws sns list-subscriptions-by-topic`, tìm email xác nhận trong Spam rồi bấm confirm. |
| Dashboard hiển thị `No data available` ở ô `LLMOps` | `Metric Filters` chỉ tính từ thời điểm tạo filter trở về sau khi có log mới | Hỏi 2–3 câu mới qua `https://<sslip_domain>` rồi chờ 1–2 phút và bấm nút Refresh trên Dashboard. |
| Logs Insights báo lỗi cú pháp khi dùng `js.field` | Gõ `jsonParse()` trực tiếp trong `stats` thay vì tách bước `fields jsonParse(json_str) as js`, hoặc cộng giá trị Boolean | Copy nguyên văn 5 mẫu query ở Bước 6 (đã dùng regex `/chat_metrics\s+(?<json_str>\{.*\})/` và `sum(if(..., 1, 0))`). |

### Lệnh huỷ riêng tầng `04`
*(Tầng `04` hoàn toàn độc lập: huỷ tầng `04` KHÔNG làm tắt máy chủ hay gián đoạn trang web ở tầng `03`, nhưng **bắt buộc dừng CloudWatch Agent trên EC2 trước khi `destroy`** để agent không tự tạo lại Log Group! Xem chi tiết ở Guide 7 Bước 1.)*

```bash
export AWS_PROFILE=hue-rag-deploy AWS_REGION=ap-southeast-1 AWS_DEFAULT_REGION=ap-southeast-1
terraform -chdir=/home/minhhieu/hue_rag/deploy/04_giam_sat_va_quan_sat/terraform plan -destroy
terraform -chdir=/home/minhhieu/hue_rag/deploy/04_giam_sat_va_quan_sat/terraform destroy
```
