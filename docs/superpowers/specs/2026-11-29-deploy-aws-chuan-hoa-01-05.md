# Bản thiết kế Deploy AWS chuẩn hoá `01 → 05` cho `hue_rag` (`29/11/2026`)

- **Ngày lập:** `20:29 29/11/2026` (giờ `date`)
- **Trạng thái:** **BẢN THIẾT KẾ CHỜ DUYỆT — CHƯA TẠO TÀI NGUYÊN AWS NÀO, CHƯA SỬA ĐÈ THƯ MỤC `deploy/` CŨ** (thay thế định hướng khi nâng cấp `deploy/2026-11-23-deploy-aws-design-ban-3.md` sang chuẩn 5 khối `01 → 05`).
- **Mốc mã nguồn tham chiếu:** `main @ 9ac6302d` (code vá hậu GPT 6.2 Sol `73a69e14` + giáo trình đồng bộ `9ac6302d`).

---

## 1. Chân dung kỹ thuật thật của `hue_rag` & Giới hạn vận hành

Mọi lựa chọn dịch vụ AWS trong bản thiết kế này xuất phát trực tiếp từ thông số đo thật trên cây mã nguồn hiện hành (không chọn công nghệ theo phong trào):

1. **Kho tri thức tĩnh, nhẹ:** `269` bài viết (`14 MB`) đã nạp thành **`9.540` điểm vector** trong Qdrant (tìm kiếm lai `dense` `384` chiều `intfloat/multilingual-e5-small` + `sparse` BM25 tiếng Việt, gộp RRF). Container Qdrant chạy thật tốn **`222 MiB` RAM** (`mem_limit: 768m`).
2. **Giao diện tĩnh đã đóng gói gọn:** toàn bộ `frontend/dist/` (bao gồm `269` ảnh Khám phá, `47` ảnh lịch, `70` ảnh khách sạn tự host) nặng **`17 MB`**.
3. **Lõi ứng dụng Python (`backend/`):** FastAPI + BM25 + mô hình nhúng `e5-small` (CPU, `HF_HUB_OFFLINE=1` từ build Docker) + `OpenAI Agents SDK` + `python-pptx`, chạy thật tốn **`1.021 MiB` RAM** (`mem_limit: 2g`).
4. **Ràng buộc kiến trúc sống còn của bản local hiện tại:**
   - **Phát chữ trực tiếp bằng SSE (Server-Sent Events):** lượt chat, Sổ tay hoặc Hồ sơ có thể giữ kết nối mở vài chục giây.
   - **Trạng thái nằm trong RAM của đúng `1` tiến trình FastAPI (`--workers` = 1):** lịch sử cuộc trò chuyện (`30` phút), `CanonicalItinerary` đang sửa, `lich_rev`, và bộ đếm giới hạn lượt (`GioiHanLuot`) nằm trong RAM.
5. **Bài toán kinh tế & thời gian của Hiếu:**
   - **Ngân sách AWS mới:** **`100 USD`** tín dụng (có thể nâng lên `140–160 USD` nếu cần, nhưng với kiến trúc này là **dư sức**), dùng **riêng cho `hue_rag`**.
   - **Thời gian dự kiến bật trên AWS:** tối đa **~1,5 tháng (`01/12/2026 → bảo vệ 12/01/2027`)**, ưu tiên trang web mở sẵn **24/7** trong giai đoạn giáo viên chấm / Hiếu thử nghiệm mà không sợ quên tắt máy, đồng thời **dễ từng bước copy-paste** cho cả Hiếu (lần đầu tự deploy dự án cá nhân) lẫn các model trợ giúp (như Gemini 4 Hydrogen, Gemini 3.8 Flash), và **có quy trình phá sạch 100%** sau ngày bảo vệ.

---

## 2. Lựa chọn công nghệ AWS cho TỪNG khâu RAG (kèm lý do chọn & loại)

*(Đơn giá AWS tại vùng Singapore **`ap-southeast-1`** dựa theo tra cứu ngày `23/11/2026` và `29/11/2026`; các hạng mục chưa chạy thật ghi rõ **[ước tham khảo]**).*

| Khâu trong hệ thống | Dịch vụ AWS **CHỌN DÙNG** | Dịch vụ đã đối chiếu & **LÝ DO KHÔNG CHỌN** |
|---|---|---|
| **1. Dữ liệu kho & Nạp chỉ mục** (`loader`, `chunking`, `embedding kho`, `ingestion`) | Nạp offline tạo `qdrant.snapshot` chuẩn hoá `SHA256SUMS` + cất trên **Amazon S3** (thùng riêng tư, mã hoá SSE-S3, `BlockPublicAccess`, rule dọn upload dở 3 ngày). | **Loại SQS + Lambda ingestion:** kho Huế là `269` bài tĩnh (nạp 1 lần vài phút), không có pipeline khách hàng đẩy tài liệu 24/7. |
| **2. Lưu trữ & Tìm kiếm Vector** (`9.540` điểm, `dense + sparse + RRF`) | **Qdrant container gắn ổ đĩa khối EBS `gp3`** (`$0,08–0,10/GB-tháng`, sẵn `3.000 IOPS` miễn phí) chạy cạnh container app (`< 10 ms`). | **Loại Aurora Serverless `pgvector`** (`~$40+/tháng`, buộc viết lại retrieval 9 đợt).<br>**Loại Amazon S3 Vectors (GA `02/12/2025`, có tại `ap-southeast-1`, `$0,066/GB-tháng`, `~$2,70/1M` truy vấn, `aws_s3vectors_*`):** cực hợp nếu chạy backend tách rời (ECS) hoặc hàng trăm nghìn vector để giảm chi phí, nhưng ở quy mô `9.540` điểm đã có sẵn EC2: độ trễ mạng `~100 ms – <1s` cho mỗi lần gọi (trong khi 1 tin nhiều ý của `hue_rag` tìm `3–6` lần) và buộc viết lại adapter kết hợp `sparse` BM25 tiếng Việt + đo lại từ đầu trên Golden `158` trước `12/01`.<br>**Loại ECS + EFS cho Qdrant:** EFS là NFS mạng, chậm với cơ chế `mmap` của Qdrant. |
| **3. Embedding câu hỏi** (`e5-small`) | Chạy CPU trực tiếp bên trong container app (`HF_HUB_OFFLINE=1` từ bước Docker build) → vài chục ms, **`$0`**. | **Loại SageMaker Endpoint:** tốn **[ước]** `$35–50/tháng` cho 1 model ~130 MB và thêm chặng mạng vô ích. |
| **4. Retrieval, Generation, Agent & SSE** | **Amazon EC2 `t3a.medium`** (`2 vCPU, 4 GB RAM`, **`$0,0472/giờ`** tại `ap-southeast-1`; có biến nâng nhanh lên **`t3a.large` `8 GB RAM` `$0,0944/giờ`** tuần bảo vệ) chạy Docker Compose (`qdrant` + `app` + `caddy`), gọi **OpenAI `gpt-6-luna`** qua HTTPS. | **Loại AWS App Runner:** chặn cứng **120 giây/request**, rất rủi ro cho SSE streaming và không chạy kèm Qdrant.<br>**Loại AWS Lambda:** cold start nặng với `torch + e5-small`, không giữ RAM conversation/lịch.<br>**Loại EC2 `t4g` (ARM):** máy build local là `x86_64`, cross-build chậm & dễ lệch wheel CPU.<br>**Chưa dùng ECS Fargate + ALB:** `ALB` thêm phí cứng `~$18,40/tháng`, buộc sửa lõi backend tách RAM sang DynamoDB và kéo dài gỡ lỗi trước `12/01`. |
| **5. Kho chứa ảnh Docker** *(mới so với `23/11`)* | **Amazon ECR Private** (`$0,10/GB-tháng`, pull trong cùng vùng `ap-southeast-1` = **`$0`**), bật `scan_on_push = true` + lifecycle giữ N ảnh mới nhất. | Thay thao tác nén `app_<sha>.tar.gz` đẩy S3 rồi giải nén tay: triển khai gọn bằng `docker pull` chuẩn Production và quay lui nhanh bằng tag commit SHA. |
| **6. Quản lý bí mật & Khoá API** *(mới so với `23/11`)* | **AWS Systems Manager (SSM) Parameter Store (`SecureString` cấp Standard — MIỄN PHÍ `$0`)** cho `OPENAI_API_KEY`, `SERPER_API_KEY`, `HUE_KHOA_THEO_DOI`, nạp lúc khởi động EC2 qua IAM Role. | Gọn và `$0` so với **Secrets Manager** (`$0,40/bí mật/tháng`, vốn mạnh ở xoay khoá RDS tự động); an toàn hơn chép tay `.env` và không lộ bí mật vào `terraform.tfstate`. |
| **7. Mạng, HTTPS & Giao diện tĩnh** | **VPC + Public Subnet + Security Group** (chỉ mở `80/443`, **cấm cổng `22`**) + **Elastic IP** + **SSM Session Manager** + **Caddy 2.11.7** (tự xin TLS + nén zstd/gzip loại SSE + phục vụ `17 MB` frontend). | **Không tách S3 + CloudFront** lúc này để tránh cấu hình CORS / 2 miền / xoá cache ngoài ý muốn cho `17 MB` ảnh/JS tĩnh. |
| **8. Giám sát, Quan sát & An toàn chi phí** *(mới nâng cấp mạnh)* | **Amazon CloudWatch Logs** (retention `14` hoặc `30` ngày, thu log cấu trúc không IP/không chữ người dùng) + **CloudWatch Agent** (CPU, RAM thật, Disk) + **CloudWatch Dashboard** (**miễn phí trong 3 dashboard đầu**) + **CloudWatch Alarms** (trạng thái máy, RAM/Disk cao) nối **Amazon SNS** email + **AWS Budgets** + **EventBridge Scheduler** (`auto_stop_enabled = false` mặc định nếu bật 24/7, bật `true` bất kỳ lúc nào để tự dừng `23:30 VN`). | Tận dụng thế mạnh ngân sách `100 USD` để có bảng điều khiển CloudWatch trực quan thật trên AWS Console khi trình bày hội đồng. |

---

## 3. Dự toán chi phí 45 ngày (`01/12/2026 → 12/01/2027`, `ap-southeast-1`)

- **Chạy `t3a.medium` 24/7 suốt 45 ngày (`1.080` giờ × `$0,0472`):** `~$50,98 USD`
- **EBS `40 GB gp3` (`~$3,84/tháng` đã tra 23/11 × `1,5`):** `~$5,76 USD`
- **Elastic IP (`1.080` giờ × `$0,005`):** `~$5,40 USD`
- **ECR (`~3–4 GB`), S3 snapshot (`~1 GB`), CloudWatch Logs (`<= 1–2 GB`), Alarms (`~4` alarm), Dashboard (3 đầu miễn phí), SSM Parameter Store (`$0`), Budgets/SNS:** **[ước]** `~$2–5 USD`
- **Tổng chạy 24/7 trọn 1,5 tháng:** **`~$64–68 USD`** — dư **`~$32–36 USD`** trong gói `100 USD` miễn phí để diễn tập dựng/phá hoặc nâng máy tạm lên `t3a.large` (`$0,0944/giờ`) riêng tuần chấm điểm.

---

## 4. Cấu trúc bộ `deploy/` chuẩn hoá mới (`01 → 05`)

Mỗi thư mục là **1 bước độc lập**, có **`terraform/`** (hoặc `docker/` / `scripts/`) riêng với **`terraform.tfstate` riêng** và **`guide/`** viết theo **khuôn 6 mục tự đủ** (*Mục tiêu & điều kiện vào → Đầu vào chép từ bước trước → Từng lệnh chạy theo thứ tự → Đầu ra đúng phải thấy → Lệnh tự kiểm tra PASS/FAIL → Cách lùi & lệnh huỷ riêng tầng này*) để Hiếu hay các model nhẹ (Gemini 4 Hydrogen / Gemini 3.8 Flash) đọc là làm đúng ngay:

```text
deploy/
├── 00_KIEN_TRUC_VA_CHON_CONG_NGHE.md       # Giải thích kiến trúc RAG → AWS, bảng chọn/loại (gồm S3 Vectors), ngân sách & sơ đồ phụ thuộc
├── 01_nen_tang_va_bi_mat/                  # TẦNG 1 (~$0, dựng 1 lần): IAM policy mẫu + S3 snapshot + ECR repo + Budgets/SNS + SSM Parameter Store
│   ├── guide/
│   │   ├── 0_chuan_bi_tai_khoan_iam.md     # Bật MFA root, tạo IAM user quyền hẹp, cấu hình AWS CLI profile, tạo OpenAI key trần cứng
│   │   └── 1_tao_nen_tang_va_bi_mat.md     # Init/Plan/Apply tầng 1 + nạp 3 tham số SSM SecureString + kiểm chứng + lệnh destroy riêng
│   └── terraform/                          # State riêng tầng 1
├── 02_dong_goi_va_day_len/                 # KHÂU 2 (máy local): dựng ảnh x86_64 sạch từ 1 commit, push ECR, chụp Qdrant snapshot đẩy S3, test trọn gói local
│   ├── guide/
│   │   └── 2_dong_goi_va_day_len.md
│   └── docker/                             # Dockerfile, compose.yml, Caddyfile, dung_anh.sh, dong_goi.sh, chup_chi_muc.sh, nap_chi_muc.sh, thu_o_may.sh
├── 03_mang_va_may_chu/                     # TẦNG 2 (bắt đầu tính tiền): VPC, Subnet, SG (80/443), EIP, EC2 t3a, SSM Session Manager, EventBridge Scheduler tùy chọn
│   ├── guide/
│   │   ├── 3_dung_may_chu_va_mang.md       # Init/Plan/Apply tầng 2 + kiểm chứng EC2 Online trên SSM
│   │   └── 4_keo_goi_va_bat_he_thong.md    # Nạp bí mật từ SSM → docker pull ECR → nap_chi_muc.sh → up -d → chạy ops.preflight --profile aws → HTTPS test
│   └── terraform/                          # State riêng tầng 2
├── 04_giam_sat_va_quan_sat/                # TẦNG 3 (Observability): CloudWatch Log Groups, CloudWatch Agent, Dashboard 1 màn hình, Alarms nối SNS
│   ├── guide/
│   │   └── 5_bat_giam_sat_va_kiem_tra.md   # Init/Plan/Apply tầng 3 + cấu hình agent đẩy log/metrics + xem Dashboard thật
│   └── terraform/                          # State riêng tầng 3
└── 05_van_hanh_va_pha_sach/                # KHÂU 5 (Vận hành + Gỡ lỗi + Phá sạch 100%)
    ├── guide/
    │   ├── 6_van_hanh_va_ngay_bao_ve.md    # Đổi t3a.medium ↔ t3a.large, lùi bản trong 30s, xử lý lỗi phổ biến, bật/tắt tự dừng 23:30 VN
    │   └── 7_pha_sach_ha_tang.md           # Phá NGƯỢC BẮT BUỘC: 04 → 03 → làm rỗng S3 & ECR → 01 → dọn IAM/OpenAI/SSM → kiểm bằng AWS CLI + hoá đơn
    └── scripts/
        └── kiem_tra_sach_tai_nguyen.sh     # Lệnh kiểm tổng quát Resource Groups Tagging API / CLI xác nhận 0 tài nguyên `Project = hue-rag` sót lại
```

---

## 5. Điểm chốt từ soát GPT 6.2 Sol & Xác nhận của Hiếu (`29/11/2026`) phải phản ánh vào bộ `deploy/` mới

1. **Chạy kiểm tra `ops.preflight --profile aws` ngay trong container đích** *(đã vá ở `73a69e14`)*:
   - Trước đây `ops/preflight.py` đòi tệp trong `deploy/` (vốn không có trong Docker image) và đọc nhầm khoá bảng ảnh. Sau bản vá `73a69e14`, tại guide bước `4_keo_goi_va_bat_he_thong.md`, ngay sau khi chạy `nap_chi_muc.sh` và `docker compose up -d`, người triển khai chạy trực tiếp trong container `app`:
     `docker compose exec app python -m ops.preflight --profile aws --strict-demo --json`
   - Bắt buộc nhận `7/7 OK` (OpenAI, Qdrant `9.540` điểm, Serper nếu bật, Open-Meteo, NCHMF, OSM tiles, cùng `frontend/dist/index.html` + `47` ảnh lịch + `136` cơ sở lưu trú) trước khi gửi link cho giảng viên.
2. **Bảo vệ RAM `2 GiB` & Giới hạn tải đồng thời** *(đã vá ở `73a69e14`)*:
   - Đã có `PerLoopSemaphore(2)` cho giải mã ảnh (`routes/anh.py`) và render PowerPoint (`routes/xuat.py`, chuyển sang `asyncio.to_thread`), tránh nghẽn event loop SSE hoặc bung nhiều ảnh 40 MP cùng lúc.
   - `dong_goi.sh` giữ nguyên ép tắt mặc định `so_tay: false`, `ho_so_chu_de: false`, `slide_designer_cfg.use_llm: false`, trong khi giữ mở `lap_lich_tu_do: true` (chú ý cấu hình thêm trọng số hoặc nhắc trong tài liệu vận hành về giới hạn đồng thời). Nếu chạy thử tải hỗn hợp thực tế trên container `2g` thấy sát ngưỡng RSS, nâng biến `instance_type` của tầng `03` lên `t3a.large` (`8 GB`) chỉ bằng 1 dòng `terraform.tfvars`.
3. **Bản đồ & Ảnh — CHỦ DỰ ÁN XÁC NHẬN (`20:19 29/11/2026`):**
   - Hiếu đã xác nhận trực tiếp: **giữ nguyên `attributionControl: false` trên 2 bản đồ (`BanDoLich.jsx`, `TrangBanDo.jsx`) và không hiện chữ ghi nguồn ảnh bài viết/lịch**, vì dự án chỉ deploy phục vụ trình bày đồ án tốt nghiệp với giảng viên, không thương mại hay phát triển công khai đại chúng. Ghi rõ lý do này trong `00_KIEN_TRUC_VA_CHON_CONG_NGHE.md`.
4. **Hợp nhất hoặc xoá bộ `deploy/` cũ (`1_nen_tang`, `2_may_chu`, `guides/0..7`) khi bắt đầu xây:**
   - Khi Hiếu chốt **"làm đi"**, nhóm sẽ thực hiện dứt điểm trên nhánh mới (chuyển đổi sạch `deploy/` sang cấu trúc `01 → 05`, kiểm tra đủ `terraform fmt -check`, `terraform validate` cho cả 3 thư mục Terraform, `bash -n` và đóng gói chạy thử Docker thật ở máy local, review chéo độc lập trước khi gộp `main`).
