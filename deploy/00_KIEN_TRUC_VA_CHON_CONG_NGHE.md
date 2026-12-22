# Kiến trúc Deploy AWS `01 → 05`, Chọn Công nghệ & Dự toán Chi phí (`hue_rag`)

- **Cập nhật:** `22/12/2026` (mốc tra cứu giá & đặc tính dịch vụ: `11–12/2026`, vùng Singapore `ap-southeast-1`)
- **Trạng thái:** tài liệu thiết kế & giải thích kiến trúc cho bộ `deploy/` mới (`01 → 05`). Nhóm agent chưa tạo tài nguyên AWS nào; người triển khai tự chạy lệnh theo từng guide từ `01` đến `05`.
- **Đối tượng đọc:** chủ dự án (mới làm quen DevOps/MLOps/LLMOps/AIOps) và giảng viên chấm đồ án tốt nghiệp.

---

## 1. Giải thích DevOps / MLOps / LLMOps / AIOps bằng lời thường & Từ điển thuật ngữ

Nếu bạn mới làm quen mảng triển khai hệ thống AI, bốn chữ *"-Ops"* dưới đây thực chất chỉ là bốn góc nhìn cho cùng một câu hỏi: **"Làm sao đưa ứng dụng từ máy mình lên mạng chạy ổn định, đo được, sửa được, và kiểm soát được tiền?"**

1. **DevOps (Phát triển + Vận hành phần mềm truyền thống):** lo phần đóng gói code thành hộp chạy đồng nhất (`Docker`), dựng máy chủ và mạng bằng file cấu hình (`Terraform`), mở cổng HTTPS an toàn (`Caddy`), xem CPU/RAM/ổ đĩa có khoẻ không (`CloudWatch Agent`).
2. **MLOps (Vận hành mô hình Học máy truyền thống):** lo dữ liệu tri thức và mô hình nhúng (*embedding*) — đóng gói chỉ mục vector Qdrant thành bản chụp (*snapshot*) kèm mã kiểm băm (`SHA256SUMS`), kiểm tra đúng mô hình `intfloat/multilingual-e5-small` chạy offline ổn định bên trong container mà không lệch phiên bản với lúc lập chỉ mục.
3. **LLMOps (Vận hành Mô hình Ngôn ngữ Lớn / Trợ lý AI):** phần riêng biệt của ứng dụng dùng LLM như `hue_rag` — làm sao chữ trả lời chảy ra từng nhịp qua **SSE** (*Server-Sent Events*) không bị proxy gom lại, tính được **TTFT** (*Time To First Token* — thời gian chờ tới chữ đầu tiên), đếm được tiền từng câu hỏi (`usd`), tỉ lệ dùng lại bộ đệm prompt (`cached_tokens`), kiểm soát giới hạn lượt gọi để không cháy tiền API, và bảo vệ khoá API.
4. **AIOps (Dùng tự động hoá & quan sát thông minh để phát hiện sự cố):** thu thập log cấu trúc `chat_metrics`, lọc ra các chỉ số bất thường (lỗi gọi model, lượt bị rào kiểm chứng rút lại, RAM/CPU/Disk vượt ngưỡng) để tự động gửi cảnh báo về email trước khi người dùng kịp phàn nàn.

### Từ điển thuật ngữ tra nhanh

| Thuật ngữ | Nghĩa bằng lời thường | Trong `hue_rag` là gì |
|---|---|---|
| **Docker image (Ảnh)** | Bản đóng gói "đóng băng" gồm hệ điều hành gọn, Python, code và giao diện đã dựng sẵn, chạy ở máy nào cũng giống nhau. | `hue-rag-app:<sha>` chứa backend FastAPI, `frontend/dist` (`75 MB`), runtime ONNX (không mang `torch`) và `269` bài kho; `7` tệp mô hình ONNX gắn chỉ-đọc ở `/app/models/`. |
| **Container (Hộp)** | Một bản đang chạy thật từ ảnh Docker (một ảnh có thể bật thành một hoặc nhiều hộp). | Ba hộp chạy cùng nhau qua Docker Compose: `qdrant`, `app`, `caddy`. |
| **VPC / Subnet / Security Group** | Mạng riêng ảo trên AWS / dải địa chỉ con trong mạng đó / "bức tường lửa" quy định cổng nào được phép đi vào máy. | VPC riêng, Public Subnet, Security Group chỉ mở cổng `80` (HTTP), `443` (HTTPS + HTTP/3 QUIC) và **khoá hẳn cổng `22` (SSH)**. |
| **Elastic IP (IP tĩnh)** | Địa chỉ IP công khai cố định gắn vào máy ảo; tắt máy bật lại địa chỉ vẫn không đổi. | Gắn vào EC2 để tên trang `<ip-gach-ngang>.sslip.io` luôn trỏ đúng máy và giữ chứng chỉ HTTPS. |
| **IAM Role / Instance Profile** | "Thẻ quyền" gắn thẳng vào máy chủ AWS để máy tự xin khoá tạm dùng các dịch vụ AWS được phép, không cần chép khoá AWS dài hạn lên đĩa. | Vai của EC2 chỉ được đọc thùng S3 chứa snapshot, kéo ảnh từ ECR, ghi log/chỉ số CloudWatch, đọc tham số SSM và nhận phiên Session Manager. |
| **SSM Session Manager** | Cách mở cửa sổ dòng lệnh vào máy EC2 thông qua AWS (kèm kiểm soát quyền IAM), không cần mở cổng SSH `22` ra internet. | Dùng lệnh `aws ssm start-session` từ máy cá nhân để vào máy chủ bảo trì. |
| **SSM Parameter Store** | Kho lưu cấu hình và bí mật có mã hoá của AWS; cấp Standard miễn phí hoàn toàn (`$0`). | Cất tối đa `6` chuỗi bí mật (`3` cơ bản: `OPENAI_API_KEY`, `SERPER_API_KEY`, `HUE_KHOA_THEO_DOI`; `3` tuỳ chọn failover A5: `OPENROUTER_API_KEY`, `HUE_FALLBACK_MODEL`, `HUE_CB_ENABLED`) dưới `/hue-rag/prod/`. |
| **Amazon ECR Private** | Kho chứa ảnh Docker riêng tư trên AWS (cùng vùng `ap-southeast-1` kéo ảnh về EC2 miễn phí lưu lượng). | Kho lưu các phiên bản ảnh `hue-rag-app:<sha>`, lùi bản hỏng trong ~30 giây. |
| **Terraform & `terraform.tfstate`** | Công cụ mô tả hạ tầng AWS bằng file code (IaC); file `.tfstate` là "sổ ghi nhớ" của Terraform xem nó đã tạo những gì. | Chia làm 3 tầng độc lập (`01`, `03`, `04`), mỗi tầng có file state riêng để dựng/phá sạch không vướng nhau. |
| **SSE (Server-Sent Events)** | Kiểu truyền dữ liệu một chiều liên tục từ máy chủ xuống trình duyệt để chữ AI hiện dần từng cụm thay vì đợi xong cả bài. | Đường `/api/chat/stream`; bắt buộc Caddy đặt `flush_interval -1` và **không nén** để chữ ra ngay. |
| **HTTP/3 (QUIC) & `zstd`/`gzip`** | Giao thức web thế hệ mới chạy trên UDP cổng `443` (giảm nghẽn khi tải nhiều tài nguyên song song) + thuật toán nén file tĩnh (`zstd` nhanh và gọn hơn `gzip`). | Caddy `2.11.7` tự bật HTTP/3 qua UDP `443` và nén trang/JS/CSS bằng `zstd gzip` (loại trừ các luồng SSE). |
| **TTFT & `p50` / `p95`** | **TTFT**: thời gian từ lúc bấm gửi tới khi chữ đầu tiên hiện ra (`first_text_ms`). **`p50` / `p95`**: 50% hoặc 95% số lượt nhanh hơn ngưỡng đó. | Xem trực tiếp qua 5 câu truy vấn mẫu trong CloudWatch Logs Insights. |
| **Embedding & Hybrid Search (RRF)** | Đổi câu chữ thành dãy số (`dense` vector 384 chiều) để tìm theo nghĩa, kết hợp tìm khớp từ khoá (`sparse` BM25) rồi trộn hạng (**RRF**). | Mô hình `intfloat/multilingual-e5-small` + BM25 tìm trong `9.540` đoạn của Qdrant, lấy `10` đoạn tốt nhất. |
| **Prompt Cache (`cached_tokens`)** | Phần lời dặn và ngữ cảnh lặp lại được OpenAI lưu tạm phía máy chủ để các lượt kế đọc lại với giá rẻ hơn `90%` (`$0,01` vs `$0,10` / 1M token). | Theo dõi qua trường `cached_tokens` trên mỗi dòng `chat_metrics`. |

---

## 2. Chân dung kỹ thuật thật của `hue_rag` & Ràng buộc kiến trúc

Mọi lựa chọn hạ tầng AWS trong bộ `deploy/` đều xuất phát từ số đo thực tế trên mã nguồn hiện hành (không chọn công nghệ theo phong trào):

1. **Kho tri thức tĩnh, gọn nhẹ:** `269` bài viết Markdown (`~14 MB`) đã nạp thành **`9.540` điểm vector** trong Qdrant (tìm kiếm lai `dense` `384` chiều `intfloat/multilingual-e5-small` + `sparse` BM25 tiếng Việt, gộp RRF). Container Qdrant đo thực tế tốn **`222 MiB` RAM** (giới hạn Pha 1 `HUE_QDRANT_MEM_LIMIT=1536m`, Pha 2 `3072m`).
2. **Giao diện tĩnh tự host gọn:** toàn bộ `frontend/dist/` (đã gồm bộ media ảnh/video xác thực 21/12) nặng **`75 MB`**, được phục vụ trực tiếp từ hộp `app` qua `Caddy`.
3. **Lõi ứng dụng Python (`backend/`):** FastAPI + BM25 + runtime ONNX (`onnxruntime`, `sentencepiece`, `ortools` — **không mang `torch`/nhóm `ml`**; `7` tệp mô hình `e5-small`, `reranker_int8_all_pc.onnx`, `d2_v3` `vision-ood` gắn chỉ-đọc tại `/app/models/`) + `OpenAI Agents SDK` + `python-pptx` + `python-docx`. Ảnh Docker đo thực tế **`1,11 GB`** (`-68,2%` so với bản cũ có `torch`), PID 1 `VmHWM` **`1,76 GiB`** (`HUE_APP_MEM_LIMIT=4500m` Pha 1, `9000m` Pha 2). Đã tích hợp `EXPORT_SEMAPHORE(2)` dùng chung cho xuất `.pptx`/`.docx` và `IMAGE_SEMAPHORE(2)` cho giải mã ảnh để giữ ổn định RAM.
4. **Cấu hình (`backend/config/settings.yaml`):** sinh câu trả lời mặc định qua OpenAI `gpt-6-luna` (`provider: openai`), `so_tay: true`, **`ho_so_chu_de: false`** (đã gỡ Hồ sơ chủ đề từ `08/12`), `slide_designer_cfg.use_llm: false`, `anh.che_do_tu_choi: tu_do_truoc`, `anh.timeout: 30`, có cổng kiểm `python -m ops.preflight --profile aws --strict-demo --json` kiểm tra đủ `7` hạng mục (OpenAI, Qdrant `9.540` điểm, Serper nếu bật, Open-Meteo, NCHMF, 3 lớp ô bản đồ Esri Sáng/Tối, cùng `frontend/dist`, `python-docx`, `anh_bai_map.json` & bảng ảnh).
5. **Hai ràng buộc kiến trúc sống còn của bản local hiện tại:**
   - **Phát chữ liên tục qua SSE:** một lượt chat nhiều ý hoặc lập lịch có thể giữ kết nối mở vài chục giây; proxy phía trước không được cắt sớm ở ngưỡng 30s/120s và không được gom bộ đệm nén.
   - **Chạy đúng `1` tiến trình FastAPI (`--workers = 1`):** khi bật `HUE_STATE_DB_PATH` (`/app/state/hue_state.sqlite3` gắn từ `/srv/hue/state` quyền `0700`, `10001:10001`), lịch sử `trace_logs` của `#/theo-doi` (Live Trace X-Ray) và trạng thái bền vững được ghi xuyên thấu xuống SQLite WAL. Tuy nhiên kết nối SSE đang chảy và bộ đếm lượt rate-limit vẫn nằm trong RAM của đúng 1 tiến trình nên không restart giữa lúc giảng viên đang chấm.
6. **Bối cảnh ngân sách & lịch trình của chủ dự án:**
   - Tài khoản AWS mới thuộc **gói trả phí (`Paid plan`)** với **`$100 USD` tín dụng** (Pha 1 mặc định `m7i-flex.large` `$0,1197/h`, Pha 2 `m7i-flex.xlarge` `$0,2394/h`).
   - **Ngày bảo vệ `09/01/2027`**, ưu tiên trang luôn sẵn sàng cho giảng viên chấm điểm, mặc định bật 1 mật khẩu chung bảo vệ toàn bộ cửa vào web (kèm hướng dẫn ~1 phút mở tự do sát ngày demo), dễ thao tác từng bước, và phá sạch 100% sau khi bảo vệ xong.

---

## 3. Sơ đồ kiến trúc tổng thể & Dòng phụ thuộc `01 → 05`

```text
Người dùng / Giảng viên (Trình duyệt)
   │  HTTPS / HTTP3 QUIC (TCP 80, TCP/UDP 443)
   ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ VPC Public Subnet — Security Group (chỉ mở 80, 443; CẤM cổng 22 SSH)    │
│ ┌─────────────────────────────────────────────────────────────────────┐ │
│ │ EC2 m7i-flex.large (x86_64, 2 vCPU, 8 GiB RAM, Swap 4 GB, EBS 50 GB gp3) │ │
│ │  ┌─────────────┐    HTTP :8000    ┌──────────────┐    ┌───────────┐ │ │
│ │  │ Caddy 2.11  │ ───────────────► │  app (1.76G) │ ─► │ Qdrant    │ │ │
│ │  │ zstd/gzip   │   (không đệm)    │  FastAPI +   │    │ (222 MiB) │ │ │
│ │  │ flush -1    │                  │  ONNX (ro) + │    │ 9.540 đ.  │ │ │
│ │  └─────────────┘                  │  SQLite WAL  │    └───────────┘ │ │
│ │         │                         └──────┬───────┘                  │ │
│ │         │ (chỉ gửi log cấu trúc)         │ ./logs/application.log   │ │
│ │         ▼                                ▼                          │ │
│ │  [CloudWatch Agent] ──► Amazon CloudWatch Logs / Metrics / Alarms   │ │
│ └─────────┬──────────────────────────────┬─────────────────┬──────────┘ │
└───────────┼──────────────────────────────┼─────────────────┼────────────┘
            │ HTTPS                        │ IAM Role        │ IAM Role
            ▼                              ▼                 ▼
     OpenAI API                    Amazon ECR Private   Amazon S3 (snapshot)
    (`gpt-6-luna`)                + SSM Parameter Store + SNS Email Alerts
```

### Kiến trúc phân tầng Terraform & Thứ tự chạy (`01 → 05`)

Thay vì nhồi tất cả vào một thư mục Terraform (dễ đụng lỗi phụ thuộc vòng hoặc lỡ tay phá nhầm kho dữ liệu khi chỉ muốn tắt máy ảo), bộ `deploy/` chia thành **5 bước tuần tự** với **3 file state Terraform độc lập**:

| Khối | Thư mục | Loại | Vai trò & Trạng thái chi phí |
|---|---|---|---|
| **01** | `01_nen_tang_va_bi_mat/` | Terraform (State 1) + IAM | Dựng 1 lần gần `$0` (`20` tài nguyên): tách quyền bootstrap & vận hành IAM, khoá đúng `aws_account_id`, S3 bucket snapshot, ECR Private repo, SNS topic + AWS Budgets, IAM Role EC2 & Scheduler, và nơi người dùng tự nạp tối đa `6` tham số SSM (`SecureString`). |
| **02** | `02_dong_goi_va_day_len/` | Docker + Script local | Build ảnh `linux/amd64` ONNX (`1,11 GB`, không `torch`) sạch từ đúng 1 commit trên máy local, test trọn gói (`thu_o_may.sh`), đóng gói vào thư mục sạch kèm manifest, đẩy ảnh lên ECR Private (kiểm quét `describe-image-scan-findings`), chụp `qdrant.snapshot` + kiểm băm đẩy lên S3. |
| **03** | `03_mang_va_may_chu/` | Terraform (State 2) | **Bắt đầu tính tiền giờ EC2 + IP tĩnh + EBS (`14` tài nguyên mặc định):** VPC, Subnet, Security Group, Elastic IP, EC2 `m7i-flex.large`/`m7i-flex.xlarge`, SSM Session Manager, và cặp lịch tự dừng/bật ban đêm EventBridge Scheduler (`auto_stop_enabled = true`, `auto_start_enabled = true` mặc định). |
| **04** | `04_giam_sat_va_quan_sat/` | Terraform (State 3) | Lớp quan sát Production (`17` tài nguyên): CloudWatch Log Group (`/hue-rag/prod/application`), **9 Metric Filters** rút số đo từ log (kiểm trước bằng `aws logs test-metric-filter`), CloudWatch Dashboard (`hue-rag-overview`, có widget `EC2 CPU & RAM Peak (%, 5 phút — m7i-flex)`), 5 Alarms nối tới SNS của tầng `01`. |
| **05** | `05_van_hanh_va_pha_sach/` | Hướng dẫn + Script kiểm sạch | Dừng/bật máy, đổi `m7i-flex.large` ↔ `m7i-flex.xlarge`, stage & nâng cấp/lùi bản qua ECR giữ nguyên `/srv/hue/config/auth.caddy`, tắt/bật mật khẩu cửa vào ~1 phút sát ngày demo, và **phá sạch theo thứ tự ngược bắt buộc `04 → 03 → rỗng S3 & ECR → 01`**. |

> **Lý do tách 3 state thay vì dùng `-target` hay Terraform workspaces:**
> - Tầng `01` giữ thứ bền vững (ECR repo, S3 snapshot, email cảnh báo đã bấm xác nhận).
> - Tầng `03` chứa máy ảo tính tiền theo giờ: bạn có thể phá riêng `03` (sau khi phá `04`) khi nghỉ dài ngày mà vẫn giữ nguyên gói ảnh/snapshot ở `01`.
> - Tầng `04` có thể bật/tắt hoặc chỉnh sửa bảng Dashboard/Alarms độc lập mà không bao giờ đụng chạm hay vô tình khởi động lại máy chủ EC2 ở tầng `03`.

---

## 4. So sánh lựa chọn công nghệ cho TỪNG khâu (mốc `11/2026`, vùng `ap-southeast-1`)

*(Đơn giá dưới đây tham chiếu giá công khai vùng Singapore `ap-southeast-1` kiểm chứng tháng `11/2026`; các hạng mục phụ thuộc dung lượng thực tế được đánh dấu **[ước tham khảo]**).*

### Khâu 1 — Kho dữ liệu & Nạp chỉ mục (`ingestion`)
- **Chọn:** Đóng gói offline trên máy local → tạo `qdrant.snapshot` + `SHA256SUMS` → tải lên **Amazon S3** riêng tư (chặn truy cập công khai, mã hoá SSE-S3, tự huỷ mảnh upload dở sau 3 ngày).
- **Đối chiếu & loại:** **SQS + AWS Lambda ingestion** (chỉ phù hợp khi có người dùng đẩy tài liệu mới liên tục 24/7; kho `hue_rag` có `269` bài tĩnh, nạp 1 lần hết vài phút).
- **Đánh đổi:** Muốn thêm bài mới vào kho trên AWS phải chạy đóng gói lại snapshot ở local rồi nạp lên S3/EC2 — nhưng đổi lại kiểm soát được chất lượng tìm kiếm và khớp 100% mã băm `SHA256` với ảnh ứng dụng.

### Khâu 2 — Lưu trữ & Tìm kiếm Vector (`9.540` điểm, `dense + sparse + RRF`)
| Phương án | Chi phí tại `ap-southeast-1` | Độ trễ truy vấn | Mức độ phù hợp với `hue_rag` |
|---|---|---|---|
| **Qdrant container gắn EBS `gp3` (CHỌN)** | Đã nằm trong máy EC2; EBS `gp3` `~$0,096/GB-tháng` (50 GB `~$4,80/tháng`), sẵn `3.000 IOPS` & `125 MB/s` miễn phí. | **`< 10 ms`** (gọi qua mạng Docker nội bộ `http://qdrant:6333`). | **Khớp 100%:** giữ nguyên tìm kiếm lai `dense` + `sparse` BM25 tiếng Việt + trộn RRF đã đo qua 9 đợt. |
| **Amazon S3 Vectors** *(GA `12/2025`, có tại `ap-southeast-1`)* | Lưu trữ thấp (`~$0,02–0,07/GB-tháng`), truy vấn `~$2,50–2,70 / 1 triệu lượt`. | `~100 ms` (thường xuyên) tới `< 1s` (ít truy vấn). | **Loại cho quy mô hiện tại:** rất tốt cho kho hàng chục triệu vector phi tập trung, nhưng `hue_rag` chỉ có `9.540` điểm và một câu hỏi nhiều ý gọi tìm `3–6` lần (sẽ đội tổng độ trễ), đồng thời buộc viết lại adapter ghép `sparse` BM25 và đo lại từ đầu bộ Golden `158`. |
| **Amazon Aurora PostgreSQL `pgvector`** | Serverless v2 tính theo ACU (`~$0,12–0,15+/ACU-giờ` ở châu Á) + lưu trữ/I/O, thực tế tối thiểu `~$40+/tháng`. | `~5–20 ms`. | **Loại:** quá đắt cho ngân sách `$100` và buộc bỏ Qdrant để viết lại tầng retrieval. |
| **Qdrant Cloud** | Gói miễn phí `1 GB` RAM không đủ an toàn nếu tăng tải; gói trả phí từ `~$25+/tháng` trở lên + độ trễ đi ra ngoài internet. | `~20–60 ms` qua mạng ngoài. | **Loại:** tốn thêm một tài khoản ngoài AWS và không tận dụng được `$100` tín dụng AWS. |
| **ECS + EFS cho Qdrant** | EFS trả theo GB (~`$0,30+/GB-tháng`), chia sẻ qua NFS. | Chậm hơn ổ khối cục bộ. | **Loại:** Qdrant dùng cơ chế ánh xạ bộ nhớ (`mmap`), chạy trên NFS mạng (EFS) dễ nghẽn I/O hơn ổ khối EBS `gp3`. |

### Khâu 3 — Embedding câu hỏi (`intfloat/multilingual-e5-small`)
- **Chọn:** Chạy CPU trực tiếp bên trong container `app` (`HF_HUB_OFFLINE=1`, tải sẵn lúc build Docker) → **`$0`**, độ trễ vài chục mili-giây.
- **Đối chiếu & loại:** **Amazon SageMaker Endpoint** (tốn **[ước]** `$35–50/tháng` để treo một model chỉ ~130 MB và thêm một chặng gọi mạng vô ích).

### Khâu 4 — Máy chủ chạy ứng dụng, Agent & Luồng SSE
| Phương án | Chi phí tại `ap-southeast-1` | Giới hạn kỹ thuật quyết định | Kết luận |
|---|---|---|---|
| **EC2 `m7i-flex.large` (`2 vCPU, 8 GiB`) + biến nâng `m7i-flex.xlarge` (`16 GiB`) (CHỌN)** | **`$0,1197/giờ`** (`m7i-flex.large`) / **`$0,2394/giờ`** (`m7i-flex.xlarge`). | Chạy đủ 3 hộp Docker (`qdrant` + `app` + `caddy`) cùng bộ ONNX `e5-small` + `reranker_int8_all_pc` (`AVX-512 VNNI`) + `d2_v3` `vision-ood`, giữ nguyên 1 worker & SQLite WAL, không giới hạn SSE. | **Chọn:** hỗ trợ `AVX-512 VNNI` tăng tốc ONNX, không bị bóp CPU credit như họ `t*`, đổi `large` ↔ `xlarge` chỉ mất 1 dòng `terraform.tfvars`. |
| **ECS Fargate + ALB** | Fargate (`~$0,0505/vCPU-h` + `$0,0055/GB-h`) + **ALB cố định `~$18,40/tháng`** (chưa kể NAT Gateway nếu subnet kín). | Phức tạp khi gộp Qdrant dùng ổ khối bền vững, ALB tốn phí cứng hàng tháng. | **Loại:** đội chi phí cố định và kéo dài thời gian sửa/gỡ lỗi trước ngày bảo vệ. |
| **AWS App Runner** | `$0,064/vCPU-h` + `$0,007/GB-h` (đã chuyển sang chế độ bảo trì với khách mới, AWS khuyến nghị sang ECS Express Mode). | **Chặn cứng `120 giây/request`** (rủi ro cắt luồng SSE/xuất hồ sơ dài) và không chạy kèm hộp Qdrant cùng máy. | **Loại.** |
| **AWS Lambda** | `$0,20 / 1M request` + `$0,00001667 / GB-s`. | **Cold start nặng** khi nạp `torch + e5-small`, không giữ được lịch sử/lịch đang sửa trong RAM, không chứa Qdrant. | **Loại.** |
| **EC2 `t4g` (ARM Graviton)** | Rẻ hơn ~20% so với `t3a`. | Máy dựng local là `x86_64` (`amd64`), cross-build Docker `arm64` chậm và dễ lệch wheel Python CPU. | **Loại:** giữ `x86_64` để tránh lỗi ngầm khi gấp rút bảo vệ. |

- **Đánh đổi của chọn EC2 đơn:** Dừng/bật/nâng cấp máy sẽ ngắt kết nối SSE đang chảy và đặt lại bộ đếm lượt trong RAM (trong khi `trace_logs` và trạng thái bền vững đã ghi xuống SQLite WAL `/srv/hue/state/hue_state.sqlite3`). Khác với họ `t*` dùng cơ chế CPU credits, dòng **`m7i-flex`** chạy CPU ổn định hơn và theo dõi đỉnh 5 phút trực tiếp qua widget **`EC2 CPU & RAM Peak (%, 5 phút — m7i-flex)`** trên Dashboard `hue-rag-overview`.

### Khâu 5 — Kho chứa ảnh Docker (`Container Registry`)
- **Chọn:** **Amazon ECR Private** (`$0,10/GB-tháng`; kéo ảnh từ ECR về EC2 trong cùng vùng `ap-southeast-1` là **`$0`** lưu lượng), bật tự động quét lỗ hổng lúc đẩy ảnh (`scan_on_push = true`) và chính sách tự dọn ảnh cũ (`lifecycle policy`).
- **Đối chiếu & loại:** Nén ảnh thành `app_<sha>.tar.gz` (~1 GB) đẩy lên S3 rồi giải nén tay `docker load` (như bản thiết kế cũ).
- **Lý do nâng cấp:** Ảnh Docker của `hue_rag` chứa 11 file bảng dữ liệu riêng tư nên không được đẩy lên Docker Hub công khai; dùng ECR Private vừa bảo mật vừa chuyên nghiệp chuẩn Production (`docker pull` nhanh, đổi bản/lùi bản bằng tag SHA trong ~30 giây, không phải giữ file `.tar.gz` cồng kềnh).

### Khâu 6 — Quản lý bí mật & Khoá API
- **Chọn:** **AWS Systems Manager (SSM) Parameter Store (`SecureString`, cấp Standard — MIỄN PHÍ `$0`)** lưu tối đa `6` chuỗi bí mật (`3` cơ bản: `/hue-rag/prod/OPENAI_API_KEY`, `/hue-rag/prod/SERPER_API_KEY`, `/hue-rag/prod/HUE_KHOA_THEO_DOI`; `3` tuỳ chọn failover A5: `OPENROUTER_API_KEY`, `HUE_FALLBACK_MODEL=qwen/qwen4-35b-a3b`, `HUE_CB_ENABLED`). Người triển khai nạp tay qua AWS CLI sau khi chạy tầng `01`; ở Guide 4 bạn chạy `keo_bi_mat_ssm.sh` trên máy EC2 để kéo về `/srv/hue/hue.khoa.env` (quyền `600`) bằng IAM Role của EC2 — **không lưu bí mật trong code, trong ảnh Docker, trong `user_data`, hay trong `terraform.tfstate`**.
- **Đối chiếu & loại:** **AWS Secrets Manager** (`$0,40/bí mật/tháng` + phí API; thế mạnh là tự động xoay mật khẩu cơ sở dữ liệu RDS — tính năng mà khoá API OpenAI không dùng được). Với `3` bí mật, SSM Parameter Store tiết kiệm `~$1,20/tháng` và giữ chi phí tầng `01` ở mức `$0`.

### Khâu 7 — Mạng, HTTPS, Proxy cửa vào & Tài nguyên tĩnh
- **Chọn:** VPC + 1 Public Subnet + Security Group (chỉ mở `80/443`, cấm `22`) + Elastic IP + SSM Session Manager + **Caddy `2.11.7`**.
- **Vì sao dùng Caddy thay Nginx + Certbot hay S3 + CloudFront:**
  1. **Tự động xin & gia hạn chứng chỉ HTTPS (Let's Encrypt / ACME)** mà không cần cài thêm cronjob Certbot; tên trang dùng `<ip-gach-ngang>.sslip.io` khi chưa mua tên miền riêng (lưu ý giới hạn 5 chứng chỉ/tuần cùng tên miền nếu dựng/phá liên tục với tên miền riêng hoặc giới hạn dùng chung của `sslip.io`).
  2. **Hỗ trợ sẵn HTTP/3 (QUIC) qua UDP `443`**, giảm nghẽn khi trình duyệt tải đồng thời CSS/JS/ảnh bản đồ và giữ kết nối SSE chat.
  3. **Nén thông minh + không đệm SSE + đồng bộ keepalive:** Caddy bật `encode zstd gzip` cho trang/JS/CSS nhưng loại trừ `@nen not path /api/chat/stream /api/so_tay /api/ho_so`, đặt `flush_interval -1` ở `reverse_proxy`, và giữ kết nối tới upstream `keepalive 60s` (thấp hơn `--timeout-keep-alive 75` của Uvicorn để tránh lỗi `502` khi tái dùng kết nối).
  4. **Mặc định bật mật khẩu cửa vào ngoài gói nâng cấp:** Caddy đọc tệp `/etc/caddy/auth.caddy` gắn từ `/srv/hue/config/auth.caddy` (`chmod 600`) trên host EC2 để bảo vệ toàn bộ trang web bằng 1 mật khẩu chung (`basic_auth`), kèm `Cache-Control: private` cho tài nguyên tĩnh sau cửa khoá. Vì tệp nằm tách riêng khỏi thư mục gói, nâng cấp/lùi bản không làm mất mật khẩu, và sát ngày demo bạn chỉ mất ~1 phút để gỡ khoá mở tự do hoặc bật lại.
  5. **Không tách S3 + CloudFront** cho `75 MB` giao diện tĩnh lúc này để tránh phát sinh lỗi CORS, cấu hình 2 tên miền và bước xoá cache CloudFront mỗi lần cập nhật giao diện trước ngày bảo vệ.

### Khâu 8 — Giám sát, Quan sát (`Observability`) & An toàn chi phí
| Công cụ | Chi phí (`ap-southeast-1`, 11/2026) | Lý do chọn / loại |
|---|---|---|
| **CloudWatch Agent + Metric Filters + Logs Insights + Dashboard + Alarms + SNS + Budgets (CHỌN)** | **Trong Free Tier hàng tháng:** `5 GB` log (nhận + lưu + quét), `10` custom metrics, `3` dashboard đầu (tối đa 50 metric), `10` alarms chuẩn = **`$0`** nếu dùng gọn; vượt Free Tier: `~$0,50/GB` log nạp, `$0,005/GB` Insights quét, `$0,30/metric`, `$0,10/alarm`. | Tận dụng ngân sách `$100` để có bảng điều khiển CloudWatch thật trên AWS Console khi trình bày hội đồng; đo đủ cả **hệ thống** (RAM, Disk, CPU credit) lẫn **LLMOps** (TTFT, `p95`, USD OpenAI, tỉ lệ trúng cache, lỗi) mà không cần dựng thêm container tốn RAM trên `t3a.medium`. |
| **Prometheus + Grafana tự host** | Tốn thêm `~300–500 MB RAM` trên EC2 (hoặc thuê Amazon Managed Grafana tính phí theo người dùng). | **Loại:** làm chật RAM `4 GB` của `t3a.medium` đang chạy `app` + `qdrant` và tăng khối lượng cấu hình bảo trì. |
| **Langfuse / Arize Phoenix** | Cloud miễn phí giới hạn lượt (gửi prompt người dùng ra bên thứ ba) hoặc tự host cần thêm PostgreSQL/ClickHouse (rất nặng RAM). | **Loại:** `hue_rag` đã tự ghi log cấu trúc `chat_metrics` không chứa nội dung chữ người dùng hay IP; đẩy qua CloudWatch Logs Insights đáp ứng đủ nhu cầu quan sát an toàn riêng tư mà không tốn thêm máy chủ hay gửi dữ liệu ra ngoài. |

---

## 5. Tối ưu Tốc độ, Chi phí & Quan sát trong thiết kế

1. **Tối ưu tốc độ cảm nhận của người dùng:**
   - Giữ Qdrant ngay trên cùng máy EC2 (`< 10 ms`) vì mỗi tin nhiều ý gọi tìm kiếm `3–6` vòng.
   - Caddy nén `zstd`/`gzip` cho tài nguyên tĩnh (`Cache-Control: private, max-age=31536000, immutable` cho `/static/assets/*` có hash, `private, max-age=86400` cho `/static/anh/*`), mở HTTP/3 (UDP `443`), đặt `keepalive 60s` khớp với Uvicorn `--timeout-keep-alive 75`, và tắt đệm (`flush_interval -1`) + tắt nén cho SSE để giữ TTFT sát bản local.
   - Giới hạn song song giải mã ảnh / xuất PPTX bằng `PerLoopSemaphore(2)` trong code để không làm treo vòng lặp SSE khi nhiều người bấm cùng lúc.
2. **Tối ưu chi phí trong trần `$100 USD`:**
   - SSM Parameter Store Standard (`$0`), CloudWatch tận dụng Free Tier (`3` dashboard, `< 5 GB` log, `10` custom metric đầu — cần đếm series thực tế gồm raw disk/CPU sau khi chạy để kiểm soát phần vượt nếu có), kéo ảnh ECR cùng vùng (`$0`).
   - File `dong_goi.sh` mặc định `HUE_MO_SO_TAY_HO_SO=1` (giữ nguyên giá trị trong `settings.yaml`: `so_tay: true`, **`ho_so_chu_de: false`** — đã gỡ Hồ sơ chủ đề từ `08/12`; vẫn giữ công tắc `HUE_MO_SO_TAY_HO_SO=0` khi cần tắt khẩn cấp), và luôn ép `slide_designer_cfg.use_llm: false` (`0 USD`) trên bản deploy.
   - Trần lượt theo IP (`HUE_LUOT_MOI_NGAY=200`, `HUE_LUOT_MOI_PHUT=15`) và toàn máy (`HUE_LUOT_TONG_MOI_NGAY=1000`) đứng chặn trước API OpenAI; phía OpenAI đặt thêm **trần cứng tháng (`Enforce a hard limit`)** và tắt tự nạp tiền.
   - Mặc định ở Pha 1, EventBridge Scheduler bật cặp lịch tự dừng máy `23:30` & tự bật `07:00` giờ Việt Nam (`auto_stop_enabled = true`, `auto_start_enabled = true`). Trên `Paid plan`, có thể đặt `auto_start_enabled = false` để tiết kiệm credit (tự bật đúng hôm cần test).
3. **Tối ưu quan sát mà giữ riêng tư:**
   - Chỉ đẩy lên CloudWatch các dòng log `/srv/hue/logs/application.log` (chứa `chat_metrics` JSON không chữ người dùng, không IP) vào Log Group đồng bộ theo biến Terraform (`/hue-rag/prod/application`) cùng thông số OS (CPU, RAM, Swap, Disk `/`) từ CloudWatch Agent (render cấu hình từ `cw_agent_config.json.tftpl` có `timestamp_format` nạp qua `/hue-rag/prod/cloudwatch-agent-config`).
   - Lưu giữ log `14` ngày (`log_retention_days = 14`), tổng hợp trực tiếp qua **`9` Metric Filters** (`HueRag/LLMOps`), `5` Alarms nối SNS và Dashboard `hue-rag-overview` (gồm widget `EC2 CPU & RAM Peak (%, 5 phút — m7i-flex)`).

---

## 6. Dự toán chi phí 2 pha (`18/12/2026 → 10/01/2027`, `ap-southeast-1`, `Paid plan`)

*(Đơn giá EC2 lấy từ `03/variables.tf`; chi phí cố định 24 ngày ≈ `$8–$10` gồm EBS `50 GB gp3` `~$4,80/tháng`, Elastic IP `~$3,60/tháng`, CloudWatch `13` series `~$0,90–$2/tháng`, S3/ECR `< $1/tháng`; chưa tính OpenAI API.)*

| Kịch bản | EC2 (`24` ngày) | Tổng AWS ước tính | Ghi chú Paid plan |
|---|---:|---:|---|
| **Mặc định** (`19` ngày Pha 1 `m7i-flex.large` `16,5h/ngày` + `5` ngày Pha 2 `xlarge` `24/7`) | `$37,53 + $28,73 = $66,25` | **`~$74–$76`** | T12 `~$33` + T1 `~$43`: không tháng nào chạm `$50` Budget vì reset `01/01/2027`! |
| **Tiết kiệm (Khuyến nghị Paid plan)** (`auto_start_enabled = false` ở Pha 1, bật tay khi test + `3` ngày `xlarge` `24/7` + `2` ngày `xlarge` `16,5h/ngày`) | `$9,58 + $17,24 + $7,90 = $34,71` | **`~$43–$45`** | An toàn nhất nếu muốn chừa đệm credit rộng trên Paid plan |
| **Chỉ Pha 1 suốt 24 ngày** (`m7i-flex.large` `16,5h/ngày`) | `$47,40` | **`~$55–$57`** | Đủ cho test & bảo vệ nếu không cần `xlarge` |

- **Chi phí gọi model (`gpt-6-luna` của OpenAI):** trả riêng ở tài khoản OpenAI (không trừ vào tín dụng `$100` của AWS), rất rẻ (~`$0,0004 – $0,002 USD/câu`).

---

## 7. Giải thích giữ ẩn ghi nguồn trên bản đồ (`attributionControl: false`)

Trên cả hai màn hình bản đồ (`frontend/src/BanDoLich.jsx` và `frontend/src/TrangBanDo.jsx` dùng chung `TUY_CHON_BAN_DO`), hệ thống dùng nguồn ô bản đồ **Esri ArcGIS Online** (`World_Topo_Map` cho Sáng; `World_Dark_Gray_Base` + `World_Dark_Gray_Reference` cho Tối) và giữ thiết lập:

```javascript
export const TUY_CHON_BAN_DO = { scrollWheelZoom: false, dragging: !L.Browser.mobile, attributionControl: false };
```

và không hiển thị dòng chữ ghi công tác giả/giấy phép trên ảnh bài viết/lịch hay bản đồ.

- **Lý do giữ nguyên trên bản deploy AWS này:** theo xác nhận trực tiếp của chủ dự án (`20:19 29/11/2026` và `09:31 04/12/2026`), bản deploy lên AWS chỉ phục vụ **trình bày đồ án tốt nghiệp với giảng viên**, tuyệt đối **không thương mại hoá và không phát triển công khai đại chúng** (mặc định bật mật khẩu cửa vào `/srv/hue/config/auth.caddy` trên Caddy chỉ cấp cho giảng viên khi chấm, và chỉ mở cửa tự do tạm thời sát ngày demo).
- **Lưu ý khi chuyển sang mở công khai thật sau này:** theo điều khoản sử dụng dịch vụ bản đồ của Esri ArcGIS Online, nếu sản phẩm được mở rộng phục vụ công chúng hoặc thương mại, cần bật lại `attributionControl: true` kèm dòng ghi nguồn Esri theo ToS trước khi phát hành công khai.
