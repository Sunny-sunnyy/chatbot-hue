# Hue RAG — Trợ lý Văn hóa & Du lịch Huế

Hệ thống hỏi đáp, nhận diện ảnh và lập lịch trình du lịch Huế dựa trên **Retrieval-Augmented Generation (RAG)** kết hợp công cụ tất định bằng code. Kho tri thức tiếng Việt đã biên soạn gồm **269 bài Markdown** thuộc **5 lĩnh vực** (ẩm thực, di tích, lễ hội, nghệ thuật biểu diễn, du lịch), được chia thành **9.540 đoạn** trên Qdrant.

Nguyên tắc thiết kế cốt lõi: **phép tính, ngày tháng, khoảng cách, tối ưu lịch trình và kiểm trích dẫn do code đảm nhiệm**; mô hình ngôn ngữ (LLM) chỉ đảm nhận hiểu ý người dùng và diễn đạt tự nhiên.

---

## Tính năng chính

### 1. Hỏi đáp & Tìm kiếm tri thức (Closed-world RAG)
- **Kiểm chứng trích dẫn bằng code:** backend đối chiếu mọi mã nguồn `[n]` trước khi trả câu trả lời (`citation_check`). Giao diện khách giữ văn bản sạch, không chèn `[n]` thô giữa câu; toàn bộ bằng chứng nguồn và log kiểm trích dẫn được chuyển sang trang quản trị `#/theo-doi`.
- **Phân loại & chạy song song:** bước định tuyến (`phân loại` trò chuyện · câu hỏi về Huế · ngoài phạm vi · khẩn cấp `112/113/114/115`) chạy song song với nhánh tìm kho để giảm độ trễ ký tự đầu tiên (`TTFT`).
- **Tìm kiếm lai & nhiều vòng:** mặc định cấu hình YAML chạy `dense_bm25_rrf` (`intfloat/multilingual-e5-small` Top-30 + BM25 tiếng Việt, hợp nhất RRF k=60), tối đa 6 vòng công cụ, 10 đoạn/vòng. Môi trường triển khai có thể bật qua biến môi trường: `native_hybrid_rrf` (1-RPC trên Qdrant) + mở rộng truy vấn `H3` + **ONNX Cross-Encoder Reranker INT8**.
- **Tra web ngầm khi kho thiếu dữ liệu:** khi cả câu không đủ bằng chứng trong kho, hệ thống tự tra web qua Serper (`<= 2` truy vấn `zip_longest`, kiểm `du_thong_tin`) và ẩn bong bóng từ chối thừa.
- **Trí nhớ hội thoại & bộ nhớ đệm:** nhớ tối đa `5` lượt gần nhất (`MAX_TURNS=5`, rút gọn câu trả lời trước để hiểu câu hỏi nối tiếp) kèm cache câu hỏi lặp.
- **Nhận diện ảnh 55 địa danh/món ăn:** hỗ trợ tầng lọc **ONNX DINOv3-B OOD (`VisionCascade`)** chạy CPU kết hợp VLM dự phòng (`tu_do_truoc`, timeout `30s`) để từ chối ảnh ngoài miền và trả lời trực tiếp vào khung chat không chèn thẻ đoán rườm rà.

### 2. Lập lịch trình 1–7 ngày & Tối ưu lộ trình (OR-Tools CP-SAT)
- **Dữ liệu có cấu trúc:** **65 điểm tham quan** (`63` điểm có tọa độ), **467 quán ăn** (`41` quán có bài kho + dữ liệu OSM), **176 cơ sở lưu trú** (`133` khách sạn, `40` homestay, `2` biệt thự, `1` loại khác).
- **Tối ưu hóa & giải thích xung đột:** bộ giải **OR-Tools CP-SAT** tự xếp lộ trình theo khung giờ, buổi, cụm khu vực và hạn chế số lần qua sông Hương, kèm giải thích xung đột (MUS) khi không thỏa hết ràng buộc.
- **Chỉnh sửa hội thoại:** sửa lịch bằng lời nói tự nhiên, đổi phương án khi trời mưa, **hoàn tác 1 bước** (giữ nguyên quán ăn đã chọn).
- **Xuất tệp & chia sẻ:** xuất **PowerPoint (`.pptx`)** dựng bằng code thuần (`0 USD`, không tốn lượt LLM), **Word (`.docx`)**, liên kết chia sẻ `#s=...` và mã QR.

### 3. Cổng thông tin Sơn Mài & Bản đồ
- Giao diện **React 19 + Vite 8** theo phong cách **Sơn Mài Di Sản**, hỗ trợ **Sáng / Tối** và hiển thị responsive (`390px–1536px`).
- Các trang chính: **Trang chủ** (kèm *Mùa này ở Huế* — 4 mùa), **Khám phá** (đọc đủ 269 bài), **Bản đồ** (Leaflet + nền bản đồ Esri), **Lên kế hoạch**, **Chỗ ở**, **Cẩm nang lưu trú QR**, **Sổ tay**, **Trợ lý AI**, và **Giới thiệu** (6 mốc *Huế qua các thời kỳ* kèm 6 cặp video minh họa; toàn cổng Sơn Mài dùng bộ ảnh 2K và 17 cặp video `720p` `5s`).
- *Lưu ý:* tính năng `Hồ sơ theo chủ đề` hiện tắt mặc định trong `backend/config/settings.yaml`.

### 4. Trang theo dõi X-Ray v2 (`#/theo-doi`) & Vận hành
- **4 tab phẳng:** **Tổng quan**, **Lịch sử hỏi đáp**, **Góp ý & Kho bài**, **Đối tác QR** — dữ liệu lưu trên **SQLite WAL** (`trace_logs`, `llm_turns`).
- **Live Trace X-Ray:** xem biểu đồ Waterfall theo từng khâu, nguồn trích dẫn (`cited_sources`), kiểm trích dẫn, công cụ đã dùng kèm tham số & bản tóm tắt kết quả, từng lần gọi LLM, token, prompt cache và chi phí USD.
- **Bảo vệ khóa quản trị:** bắt buộc header `X-Khoa-Theo-Doi` khớp `HUE_KHOA_THEO_DOI` (`>= 16` ký tự), chống brute-force **5 lần sai / 15 phút** (`429`); chưa cấu hình khóa thì fail-closed (`GET /api/theo_doi` trả `404`, các route `/api/theo_doi/*` khác trả `503`). Lời gọi dò chế độ không kèm header khi mở/F5 trang trả `403` và **không** cộng vào bộ đếm khóa IP. Môi trường local hỗ trợ `HUE_THEO_DOI_KHONG_KHOA_LOCAL=1` (chỉ loopback trực tiếp, chặn header proxy).
- **Cập nhật kho & triển khai:** luồng `ops.de_xuat_sua_kho` → `ops.duyet_sua_kho` → `ingestion.cap_nhat_rieng` (chỉ nhúng lại đoạn thay đổi). Hạ tầng đóng gói **Docker không PyTorch** và **Terraform 3 tầng** sẵn sàng tại `deploy/`.

---

## Kiến trúc hệ thống

### Luồng hỏi đáp chính

```mermaid
flowchart TD
    U["Người dùng (Web / Mobile)"] --> FE["React 19 · Sơn Mài"]
    FE -->|SSE / REST| API["FastAPI Backend"]
    API --> R{"Định tuyến song song"}
    API --> RET["Hybrid Retrieval (Qdrant e5-small + BM25 RRF)"]
    RET --> RER["ONNX Reranker INT8 (tùy chọn env)"]
    RER --> GEN["LLM (gpt-6-luna) + Công cụ tất định"]
    R --> GEN
    GEN --> CIT["Kiểm trích dẫn & con số bằng code"]
    CIT -->|Thiếu bằng chứng kho| WEB["Tra web ngầm (Serper)"]
    WEB --> OUT["Phản hồi sạch tới khách"]
    CIT --> OUT
    API -.-> DB["SQLite WAL (X-Ray trace_logs)"]
    GEN -.-> PLAN["OR-Tools CP-SAT + Xuất PPTX / DOCX"]
```

### Công nghệ sử dụng

| Thành phần | Công nghệ / Cấu hình |
|---|---|
| Backend | Python 3.13, FastAPI, Server-Sent Events (SSE), SQLite WAL |
| Dense & Sparse Retrieval | `intfloat/multilingual-e5-small` (384 chiều) + BM25 tiếng Việt |
| Vector Database | Qdrant (Docker, cổng `6335` / gRPC `6336`, `9.540` điểm) |
| Reranking & Vision OOD | ONNX Runtime CPU (`reranker_int8_all_pc`, `d2_v3` DINOv3-B — bật qua env) |
| Lập lịch & Tối ưu | OR-Tools CP-SAT + MUS conflict explanation |
| LLM & Provider | OpenAI Agents SDK (`gpt-6-luna`, mặc định); giữ đường đổi 1 dòng `provider` sang Amazon Bedrock và dự phòng OpenRouter (tắt mặc định) |
| Frontend & Bản đồ | React 19, Vite 8, Tailwind CSS 4, Leaflet + Esri |
| Công cụ & Hạ tầng | `uv`, Docker (không PyTorch), Terraform (`deploy/`) |

---

## Đánh giá & kết quả thực nghiệm chính

| Hạng mục đo | Kết quả nổi bật |
|---|---|
| **Hybrid Retrieval & Reranker (`R60`)** | `dense_bm25_rrf` (`e5-small` + BM25) `0,7440` → `1-RPC k=61` `0,7628` → `+H3` `0,7703` → **ONNX Reranker INT8 `0,8406`** (`+0,0943` so với mốc `0,7463` sau chấm bù 159 cặp) |
| **Vision OOD ONNX (`clean_1265`)** | `d2_v3` (`DINOv3-B`, `343,8 MB`): `raw = 83,04%`, `FPR95 = 8,11%`, tiết kiệm **`73,36%`** lượt gọi VLM ở độ chính xác `95,95%` |
| **Tối ưu lịch trình `CP-SAT` (108 cấu hình)** | Giảm quãng đường **`-28,39%`**, giảm số lần qua sông Hương **`-78,98%`**, trung vị **`45,37 ms`** |
| **Streaming `TTFT-Content` (`gpt-6-luna`)** | Trung vị **`740,7 ms`** (`reasoning: low`) / **`857,0 ms`** (`reasoning: medium`) |
| **Đóng gói Docker (không PyTorch)** | Kích thước ảnh **`1,11 GB`** (`-68%`), đỉnh RAM PID 1 `VmHWM` **`1,76 GiB`** |
| **Bộ câu hỏi & chấm mù** | Bộ chuẩn `176` câu mẫu + chấm mù đôi Benchmark v2 (`2.044` dòng) + bộ câu kín mốc `25/11` (`report_agent/2026-11-25/`) |

*(Lưu ý: cấu hình commit mặc định trong `backend/config/settings.yaml` tắt sẵn reranker và `VisionCascade` để chạy nhẹ; khi đo hoặc triển khai AWS có thể bật qua biến môi trường tương ứng.)*

---

## Cài đặt & chạy local

### Yêu cầu
- Python 3.13 và [`uv`](https://docs.astral.sh/uv/)
- Node.js (khuyến nghị bản 20.19+ / 22.12+ / 24 cho Vite 8)
- Docker (để chạy Qdrant)
- Khóa API OpenAI (`OPENAI_API_KEY`) trong `.env`; tùy chọn `SERPER_API_KEY` cho tra web ngầm.

> **Lưu ý về dữ liệu:** kho Markdown (`knowledge-base-hue/`), bộ câu mẫu và tài sản giao diện đều nằm trong repo. Các bảng dữ liệu có cấu trúc trong `data/` (65 điểm lịch, tọa độ, khoảng cách, quán ăn, chỗ ở, sự kiện, 55 tên nhận diện ảnh), trọng số ONNX và chỉ mục Qdrant **không** commit vào repo public — cần có thư mục `data/` cục bộ để khởi động đầy đủ toàn bộ chức năng.

### Các bước chạy

```bash
# 1. Cài môi trường Python
uv sync

# 2. Khai báo khóa API (.env đã nằm trong .gitignore)
echo "OPENAI_API_KEY=sk-..." > .env

# 3. Khởi động Qdrant (HTTP 6335, gRPC 6336)
docker compose up -d qdrant

# 4. Lập chỉ mục lần đầu
cd backend
HF_HUB_OFFLINE=1 uv run python -m ingestion.full_corpus_pipeline build --candidate e5-small-384

# 5. Dựng giao diện web
cd ../frontend && npm ci && npm run build

# 6. Chạy hệ thống (mặc định YAML, cổng 8010)
cd .. && scripts/bat_he_thong.sh
```

Mở trình duyệt tại `http://127.0.0.1:8010` (trang quản trị tại `http://127.0.0.1:8010/#/theo-doi`).

**Một số biến môi trường thường dùng (local / AWS):**
- `HUE_THEO_DOI_KHONG_KHOA_LOCAL=1` — mở thẳng `#/theo-doi` ở loopback local (không proxy header).
- `HUE_KHOA_THEO_DOI=<>=16 ký tự>` — khóa quản trị bắt buộc khi tắt chế độ loopback.
- `HUE_STATE_DB_PATH=<đường dẫn .sqlite>` — nơi lưu bảng SQLite WAL (`trace_logs`, `llm_turns`).
- `HUE_RERANK_ENABLED`, `HUE_RERANK_MODE`, `HUE_RERANK_POOL`, `HUE_VISION_CASCADE_ENABLED` — bật/tắt mô hình ONNX nâng cao.

**Cập nhật chỉ mục sau khi sửa kho:**

```bash
cd backend
HF_HUB_OFFLINE=1 uv run python -m ingestion.cap_nhat_rieng --chi-xem   # kiểm tra thay đổi
HF_HUB_OFFLINE=1 uv run python -m ingestion.cap_nhat_rieng             # cập nhật tại chỗ
```

---

## Danh sách API chính

| Nhóm | Endpoint | Mô tả |
|---|---|---|
| **Hỏi đáp** | `POST /api/chat`, `POST /api/chat/stream`, `POST /api/conversation/new` | Hỏi đáp JSON/SSE, đặt lại cuộc trò chuyện |
| **Cổng thông tin** | `GET /api/kham_pha`, `GET /api/kham_pha/bai`, `GET /api/ban_do`, `GET /api/cho_o`, `GET /api/lich_mau`, `GET /api/thoi_tiet`, `GET /api/tinh_nang` | Dữ liệu bài viết, bản đồ, chỗ ở, lịch mẫu, thời tiết, cờ tính năng |
| **Lịch trình & Xuất tệp** | `POST /api/lich/hoan_tac`, `POST /api/lich/doi_mua`, `GET/POST /api/lich/pptx`, `POST /api/so_tay`, `GET /api/so_tay/docx` | Hoàn tác, đổi lịch mưa, xuất `.pptx` / `.docx` |
| **Cẩm nang đối tác & Hồ sơ** | `GET /api/cam_nang/{ma}`, `POST /api/cam_nang/{ma}/loi_chao`, `GET /api/cam_nang/{ma}/qr.png`, `GET /api/ho_so/chu_de`, `POST /api/ho_so`, `GET /api/ho_so/docx` | Cẩm nang lưu trú QR, hồ sơ chủ đề (tắt mặc định) |
| **Nhận diện ảnh & Phản hồi** | `GET/POST /api/anh/ung_vien`, `POST /api/feedback`, `POST /api/bao_sai` | Nhận diện ảnh 55 tên, góp ý và báo sai bài |
| **Theo dõi quản trị** | `GET /api/theo_doi`, `GET /api/theo_doi/runtime`, `GET/DELETE /api/theo_doi/traces`, `GET /api/theo_doi/sessions`, `GET /api/theo_doi/llm_turns`, `GET /api/theo_doi/knowledge_gaps`, `GET /api/theo_doi/knowledge_gaps/de_xuat.md`, `GET /api/theo_doi/qr_scans`, `POST /api/theo_doi/partners/{ma}/token`, `POST /api/theo_doi/partners/{ma}/revoke` | Dashboard X-Ray v2, xuất đề xuất kho, quản lý token đối tác QR (bắt buộc khóa quản trị hoặc loopback opt-in) |
| **Hệ thống** | `GET /health` | Trạng thái API và kết nối Qdrant |

---

## Kiểm thử & cấu trúc thư mục

```bash
bash scripts/check_fast.sh                                          # ruff + kiểm tra nhanh
uv run python -m pytest backend/tests/test_monitoring.py -q         # chạy từng suite
```

```text
backend/
  api/               FastAPI routes, Live Trace X-Ray, monitoring, partner store
  core/              Cấu hình, logging, kiểu dữ liệu chung
  ingestion/         Chia đoạn kho, lập và cập nhật chỉ mục tại chỗ
  embedding/         Dense embedding (e5-small / ONNX)
  scoring/           BM25 tiếng Việt
  vectorstore/       Kết nối Qdrant (dense + sparse)
  retrieval/         Hybrid Retrieval, dựng ngữ cảnh
  reranking/         ONNX Cross-Encoder Reranker
  llm/               Định tuyến, prompt, công cụ tất định, CP-SAT, xuất PPTX/DOCX
  ops/               Quy trình đề xuất & duyệt sửa kho
  config/            settings.yaml, logging.yaml
  tests/             Bộ kiểm thử backend
frontend/            Giao diện React 19 + Vite 8 + Sơn Mài Di Sản
knowledge-base-hue/  Kho tri thức Markdown (269 bài)
deploy/              Dockerfile (không PyTorch) & Terraform 3 tầng
bai_hoc/             Giáo trình giải thích hệ thống
guides/ docs/        Tài liệu thiết kế & sổ tay vận hành
scripts/             bat_he_thong.sh, check_fast.sh, commit_push.sh, grep_kb.sh
```

---

## Giới hạn hiện tại

- Chỉ hỗ trợ truy vấn **tiếng Việt có dấu**; các câu hỏi tổng hợp nhiều nguồn hoặc so sánh dài vẫn khó hơn câu hỏi một dữ kiện.
- Thông tin mang tính thời điểm (giá vé, giờ mở cửa, lịch lễ hội) chỉ mang tính tham khảo và có thể thay đổi ngoài thực tế.
- Các phần "Từ web" dựa trên kết quả tìm kiếm Serper nên không được kiểm chứng chặt như dữ liệu đóng trong kho.
- Do repo ở chế độ **public**, thư mục `data/`, `.env`, câu kín và mô hình ONNX nặng không đi kèm mã nguồn; chạy trọn hệ thống cần chuẩn bị dữ liệu tương ứng.
- Một số nâng cấp tối ưu (`native_hybrid_rrf`, `ONNX Reranker INT8`, `VisionCascade`) mặc định tắt trong `settings.yaml` và bật qua biến môi trường khi triển khai.
