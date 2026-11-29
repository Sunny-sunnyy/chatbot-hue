# Guide 5 — Bật giám sát CloudWatch, Dashboard & 5 truy vấn Logs Insights (`04_giam_sat_va_quan_sat`)

- **Vị trí trong bộ deploy:** Tầng `04` (Terraform State 3). Guide trước: [`4_keo_goi_va_bat_he_thong.md`](../../03_mang_va_may_chu/guide/4_keo_goi_va_bat_he_thong.md). Guide kế: [`6_van_hanh_va_nang_cap.md`](../../05_van_hanh_va_pha_sach/guide/6_van_hanh_va_nang_cap.md).
- **Trạng thái kiểm chứng:** mã Terraform trong `deploy/04_giam_sat_va_quan_sat/terraform/` và cấu hình `cw_agent_config.json` đã qua kiểm tra `terraform fmt -check`, `terraform init -backend=false`, `terraform validate`, `python3 -m json.tool` và đối chiếu khớp cấu trúc dòng log `chat_metrics` của `backend/api/routes/chat.py`; chưa chạy `plan`/`apply` lên tài khoản AWS thật.

---

## 1. Mục tiêu, chi phí & điều kiện vào

### Mục tiêu
Dựng toàn bộ lớp quan sát Production cho máy chủ `hue_rag` gồm **14 tài nguyên** và kích hoạt CloudWatch Agent trên EC2:
1. **CloudWatch Log Group:** `/hue-rag/prod/application` (lưu giữ mặc định `14` ngày).
2. **SSM Parameter cấu hình Agent:** `/hue-rag/prod/cloudwatch-agent-config` (lưu nội dung `cw_agent_config.json` thu thập `cpu_usage_active`, `mem_used_percent`, `swap_used_percent`, `disk_used_percent` của `/` và đẩy file `/srv/hue/logs/application.log` lên CloudWatch Logs).
3. **6 CloudWatch Metric Filters** (namespace `HueRag/LLMOps`) tự động đếm từ log `chat_metrics`:
   - `ChatRequests` (tổng lượt chat)
   - `ChatSystemErrors` (`internal_error`, `generation_failed`, `stream_error_after_text`)
   - `ChatRetracted` (`outcome: "retracted"` — bị rút sau kiểm nguồn)
   - `ChatRefusals` (`refusal: true` — từ chối ngoài kho)
   - `ChatCacheHits` (`cache: "trung"` — trúng cache trả lời)
   - `ChatWebFallbacks` (`has_web_section: true` — có mục tham khảo web)
4. **5 CloudWatch Alarms** nối tới SNS `alert_topic_arn` của Tầng `01`:
   - `hue-rag-status-check-failed` (`StatusCheckFailed >= 1` trong 10 phút)
   - `hue-rag-cpu-high` (`CPUUtilization >= 85%` trong 15 phút)
   - `hue-rag-mem-high` (`mem_used_percent >= 85%` trong 15 phút)
   - `hue-rag-disk-high` (`disk_used_percent >= 80%` trong 10 phút)
   - `hue-rag-chat-system-errors` (`ChatSystemErrors >= 5` trong 5 phút)
5. **1 CloudWatch Dashboard:** `hue-rag-overview` tổng hợp cả chỉ số hạ tầng (CPU, RAM, Swap, Disk) lẫn LLMOps trên 1 màn hình AWS Console.

### Chi phí
- Nằm hoàn toàn trong **AWS Always-Free Tier** ở quy mô đồ án (`3` dashboard đầu miễn phí, `10` custom metric miễn phí, `10` alarm chuẩn miễn phí, `5 GB` log nạp + lưu + quét Logs Insights miễn phí mỗi tháng). Nếu dùng vượt Free Tier nhẹ: vài xu USD/tháng.

### Điều kiện vào
- Đã hoàn tất **Guide 1** (đã có `alert_topic_arn` và **đã bấm Confirm subscription trong email SNS**), **Guide 3** (đã có `instance_id`), và **Guide 4** (ứng dụng đang chạy và ghi log ra `/srv/hue/logs/application.log`).

---

## 2. Đầu vào cần chép từ bước trước

Lấy `instance_id` từ Tầng `03` và `alert_topic_arn` từ Tầng `01`:

```bash
export AWS_PROFILE=hue-rag-deploy
export AWS_REGION=ap-southeast-1

ID=$(cd /home/minhhieu/hue_rag/deploy/03_mang_va_may_chu/terraform && terraform output -raw instance_id)
ALERT_ARN=$(cd /home/minhhieu/hue_rag/deploy/01_nen_tang_va_bi_mat/terraform && terraform output -raw alert_topic_arn)
echo "instance_id=$ID"
echo "alert_topic_arn=$ALERT_ARN"
```

---

## 3. Từng lệnh chạy theo thứ tự (kèm giải thích vì sao)

### Bước 1 — Điền `terraform.tfvars` của Tầng `04`

```bash
cd /home/minhhieu/hue_rag/deploy/04_giam_sat_va_quan_sat/terraform
[ -e terraform.tfvars ] || cp terraform.tfvars.example terraform.tfvars
nano terraform.tfvars
```

Thay `2` giá trị `DIEN-...` bằng `ID` và `ALERT_ARN` vừa lấy ở mục 2:

```hcl
instance_id     = "<instance_id từ tầng 03>"
alert_topic_arn = "<alert_topic_arn từ tầng 01>"
```

Kiểm tra không còn chữ mẫu `DIEN-`:

```bash
grep -n 'DIEN-' terraform.tfvars || echo "OK: khong con chu mau"
```

### Bước 2 — Kiểm tra và dựng Tầng `04` (`fmt` → `init` → `validate` → `plan` → `apply`)

```bash
terraform fmt -check
terraform init
terraform validate
terraform plan -out=giam_sat.tfplan
```

- **Đọc kỹ dòng cuối của `plan`:** phải đúng **`Plan: 14 to add, 0 to change, 0 to destroy.`**.
- Áp dụng hạ tầng giám sát:

```bash
terraform apply giam_sat.tfplan
rm -f giam_sat.tfplan
terraform output
```

### Bước 3 — Kích hoạt CloudWatch Agent trên máy chủ EC2
Vào máy chủ EC2 qua SSM Session Manager:

```bash
aws ssm start-session --target "$ID"
```

Bên trong EC2, nạp file cấu hình từ SSM `/hue-rag/prod/cloudwatch-agent-config` và khởi động dịch vụ CloudWatch Agent:

```bash
sudo /opt/aws/amazon-cloudwatch-agent/bin/amazon-cloudwatch-agent-ctl \
  -a fetch-config -m ec2 -s -c ssm:/hue-rag/prod/cloudwatch-agent-config

sudo /opt/aws/amazon-cloudwatch-agent/bin/amazon-cloudwatch-agent-ctl -a status
exit
```

- *Vì sao:* lúc `cloud-init` ở Guide 3, gói `amazon-cloudwatch-agent` đã được cài sẵn nhưng chưa có cấu hình để đẩy log/RAM. Lệnh `-a fetch-config -m ec2 -s -c ssm:/hue-rag/prod/cloudwatch-agent-config` đọc cấu hình mới nhất từ SSM, tự tạo service chạy ngầm và khởi động lại cùng máy mỗi lần tắt/bật.

### Bước 4 — Kiểm tra bảng Dashboard `hue-rag-overview`
Lấy đường dẫn trực tiếp từ Terraform output (trên máy WSL):

```bash
cd /home/minhhieu/hue_rag/deploy/04_giam_sat_va_quan_sat/terraform
terraform output -raw dashboard_url; echo
```

Mở link vừa in ra (bằng tài khoản Root hoặc tài khoản Console có quyền xem CloudWatch) → sau `2–3 phút` sẽ thấy đủ 5 ô biểu đồ:
1. `EC2 CPU & Active CPU (%)`
2. `RAM, Swap & Disk Usage (%)`
3. `LLMOps — Lưu lượng Chat, Từ chối, Cache & Tra web`
4. `LLMOps — Lỗi hệ thống & Lượt bị rút`
5. `Logs Insights — Lượt lỗi / rút / chat_metrics gần đây`

### Bước 5 — 5 câu truy vấn CloudWatch Logs Insights sẵn dùng (copy-paste)
Vào AWS Console → **CloudWatch** → **Logs Insights** → chọn Log Group **`/hue-rag/prod/application`** → chọn khoảng thời gian (ví dụ `1 day` hoặc `7 days`) → dán từng câu dưới đây và bấm **Run query**.

*(Lưu ý kỹ thuật: mỗi dòng log trong `/srv/hue/logs/application.log` có tiền tố `[YYYY-MM-DD HH:MM:SS] INFO - chat - chat_metrics {...}`, nên mọi câu truy vấn đều bắt buộc tách phần JSON sau `chat_metrics ` bằng `parse` + `jsonParse()` rồi mới thống kê.)*

#### Truy vấn 1 — TTFT (`first_text_ms`) và Tổng thời gian phản hồi (`p50` / `p95`) theo tuyến
```text
filter @message like /chat_metrics /
| parse @message "chat_metrics *" as json_str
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
| parse @message "chat_metrics *" as json_str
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
| parse @message "chat_metrics *" as json_str
| fields jsonParse(json_str) as js
| filter ispresent(js.cache)
| stats count(*) as luot_duoc_tra,
        sum(js.cache = "trung") as luot_trung,
        sum(js.cache = "truot") as luot_truot,
        (sum(js.cache = "trung") * 100.0 / count(*)) as ti_le_trung_pct
```

#### Truy vấn 4 — Phân rã độ trễ từng khâu (Định tuyến → Tìm kho → Dense → Ngữ cảnh → Sinh chữ → Kiểm trích dẫn)
```text
filter @message like /chat_metrics /
| parse @message "chat_metrics *" as json_str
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
| parse @message "chat_metrics *" as json_str
| fields jsonParse(json_str) as js
| filter js.outcome != "success" or js.refusal = true or ispresent(js.loi_kiem)
| stats count(*) as so_luot by js.outcome, js.loi_kiem, js.refusal, js.status_code
| sort so_luot desc
```

### Bước 6 — Kiểm chứng đường cảnh báo `Alarm → SNS → Email`
*(Bắt buộc thử 1 lần để chắc chắn khi máy treo thật thì email sẽ tới.)*

```bash
aws cloudwatch set-alarm-state \
  --alarm-name hue-rag-status-check-failed \
  --state-value ALARM \
  --state-reason "thu duong truyen canh bao email"
```

- Kiểm tra hộp thư: trong khoảng 1 phút sẽ nhận được email cảnh báo từ SNS `hue-rag-alerts`. Sau ~5–10 phút, CloudWatch tự đánh giá lại và đưa alarm về trạng thái `OK`.

---

## 4. Đầu ra đúng phải thấy

- `terraform apply giam_sat.tfplan`: `Apply complete! Resources: 14 added, 0 changed, 0 destroyed.`
- Trên EC2: `amazon-cloudwatch-agent-ctl -a status` trả về JSON `"status": "running"`.
- Trên AWS CloudWatch:
  - Log Group `/hue-rag/prod/application` có Log Stream `<instance_id>/application` chứa các dòng `chat_metrics`.
  - Dashboard `hue-rag-overview` vẽ đủ dữ liệu RAM (`mem_used_percent`), Disk (`disk_used_percent`), CPU và LLMOps.
  - 5 truy vấn Logs Insights chạy không lỗi cú pháp và trả về số liệu khi có lượt chat.

---

## 5. Lệnh tự kiểm tra PASS / FAIL

```bash
export AWS_PROFILE=hue-rag-deploy AWS_REGION=ap-southeast-1
cd /home/minhhieu/hue_rag/deploy/04_giam_sat_va_quan_sat/terraform

# 1. State khớp hạ tầng (PASS khi in "No changes.")
terraform plan

# 2. Log Group & Log Stream tồn tại (PASS khi thấy /hue-rag/prod/application và stream)
aws logs describe-log-groups --log-group-name-prefix "/hue-rag/prod" \
  --query 'logGroups[].[logGroupName,retentionInDays]' --output text
aws logs describe-log-streams --log-group-name "/hue-rag/prod/application" \
  --query 'logStreams[].logStreamName' --output text

# 3. Đủ 6 Metric Filters và 5 Alarms (PASS khi đếm đủ 6 và 5)
aws logs describe-metric-filters --log-group-name "/hue-rag/prod/application" \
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
| `CWAgent` chạy nhưng không thấy `mem_used_percent` hoặc không có log | Quên chạy `fetch-config` ở Bước 3, hoặc `/srv/hue/logs/application.log` chưa có dòng nào (chưa ai chat) | Hỏi 1 câu trên web rồi chạy lại lệnh `amazon-cloudwatch-agent-ctl -a fetch-config ... -s`; kiểm tra log agent tại `/opt/aws/amazon-cloudwatch-agent/logs/amazon-cloudwatch-agent.log`. |
| Ép `set-alarm-state` thành công nhưng không nhận được email | Chưa bấm link `"Confirm subscription"` ở Guide 1 Bước 5 | Kiểm tra `aws sns list-subscriptions-by-topic`, tìm email xác nhận trong Spam rồi bấm confirm. |
| Dashboard hiển thị `No data available` ở ô `LLMOps` | `Metric Filters` chỉ tính từ thời điểm tạo filter trở về sau khi có log mới | Hỏi 2–3 câu mới qua `https://<sslip_domain>` rồi chờ 1–2 phút và bấm nút Refresh trên Dashboard. |
| Logs Insights báo lỗi cú pháp khi dùng `js.field` | Gõ `jsonParse()` trực tiếp trong `stats` thay vì tách bước `fields jsonParse(json_str) as js` | Copy nguyên văn 5 mẫu query ở Bước 5 (đã tách đủ 2 bước). |

### Lệnh huỷ riêng tầng `04`
*(Tầng `04` hoàn toàn độc lập: huỷ tầng `04` KHÔNG làm tắt máy chủ hay gián đoạn trang web ở tầng `03`, và đây cũng là bước ĐẦU TIÊN trong quy trình phá sạch ở Guide 7.)*

```bash
export AWS_PROFILE=hue-rag-deploy AWS_REGION=ap-southeast-1
cd /home/minhhieu/hue_rag/deploy/04_giam_sat_va_quan_sat/terraform
terraform plan -destroy
terraform destroy
```
