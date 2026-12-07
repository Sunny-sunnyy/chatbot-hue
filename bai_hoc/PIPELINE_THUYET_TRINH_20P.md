# Pipeline thuyết trình 20 phút + 10 phút Hỏi đáp — Đồ án tốt nghiệp

*Cập nhật: 12:55, ngày 07/12/2026 · Mốc mã nguồn: `origin/main` (`8fe2f6c9`) · Tách biệt hoàn toàn khỏi bộ giáo trình lý thuyết (`bai_hoc/giao_trinh/`).*

- **Tên đề tài (Tiếng Việt):** *Xây dựng ứng dụng hỗ trợ trải nghiệm văn hóa và du lịch Huế dựa trên Retrieval-Augmented Generation*
- **Tên đề tài (Tiếng Anh):** *Developing a Retrieval-Augmented Generation-Based Application for Cultural and Tourism Experiences in Hue*
- **Cấu trúc thời lượng:** **20 phút trình bày** (luyện nói hoàn tất ở phút **18–19** để có 1–2 phút dự phòng) + **10 phút hỏi đáp phản biện**.
- **Quy mô slide đề xuất:** **17 slide chính** (~1 phút/slide) + **4 slide phụ lục ẩn (A1–A4)** phục vụ 10 phút Q&A.
- **Cách dùng file này:** Bộ `bai_hoc/giao_trinh/` là nơi học hiểu toàn bộ lý thuyết dự án; file này là **kịch bản trình chiếu, dàn ý làm slide và khung đồng bộ sang báo cáo đồ án**.

---

## Phần 1. Tổng hợp kết quả nghiên cứu chuẩn trình bày đồ án tốt nghiệp CNTT & AI/RAG

*(Tổng hợp từ tra cứu thực tế ngày 07/12/2026 về chuẩn bảo vệ đồ án tốt nghiệp CNTT tại Việt Nam và chuẩn Computer Science Thesis Defense cho ứng dụng AI/RAG.)*

### 1.1. Bốn nguyên tắc vàng để ghi điểm trước Hội đồng
1. **Không giảng lại "LLM / ChatGPT là gì":** Giảng viên trong hội đồng đã nắm vững nền tảng. Bỏ qua phần định nghĩa dài dòng, đi thẳng vào **bài toán thực tế tại Huế**, khoảng trống của chatbot phổ thông và ràng buộc chất lượng của đồ án.
2. **Dành tối thiểu 50% thời lượng cho phần mình tự làm:** Trọng tâm phải nằm ở **Kiến trúc hệ thống, Giải pháp kỹ thuật lõi, Thực nghiệm đánh giá và Demo trực tiếp** (tối thiểu 11–12 phút trong tổng 20 phút).
3. **Đặt tiêu đề slide theo chuẩn *Assertion–Evidence* (Kết luận + Bằng chứng):**
   - *Tránh:* Tiêu đề chung chung kiểu `"Đánh giá hệ thống"`, `"Kiến trúc RAG"`, `"Tìm kiếm"`.
   - *Nên:* Dùng chính kết luận quan trọng làm tiêu đề slide, ví dụ: `"Tìm kiếm lai Vector + BM25 đạt độ phủ 98,73% và bám nguồn chặt 85,4%"` — phần thân slide chỉ chứa sơ đồ/bảng số chứng minh tiêu đề đó.
4. **Tách riêng đánh giá Retrieval (tìm kiếm) với Generation (sinh câu trả lời), không dán khối code dài lên slide:**
   - Lỗi phổ biến của đồ án RAG sinh viên là đổ lỗi cho LLM khi thực chất khâu tìm kiếm bị trượt. Cần chỉ rõ thước đo từng khâu.
   - Không chụp/dán đoạn Python hay JSON dài lên slide (ngồi xa không đọc được). Thay bằng **sơ đồ khối, sơ đồ luồng dữ liệu, bảng so sánh số liệu**; giữ sẵn **bản đồ mở code nhanh** (Mục 5 bên dưới) để mở trực tiếp khi hội đồng yêu cầu xem code trong 10 phút Q&A.

### 1.2. Chuẩn phân bổ thời gian & Mẹo giữ nhịp 20 phút
- **Tỷ lệ chuẩn 16–18 slide / 20 phút:**
  - Mở đầu & Bài toán: ~12–15% (2,5 phút)
  - Kiến trúc, Dữ liệu & Giải pháp kỹ thuật lõi: ~35–40% (7,5 phút)
  - Thực nghiệm đánh giá & Demo sống: ~25–30% (5–6 phút)
  - Giới hạn, Vận hành thực tế & Kết luận: ~10–15% (2–3 phút)
  - Dự phòng chuyển slide / tương tác: 1–2 phút
- **Kiểm soát đồng hồ:** Đặt đồng hồ bấm giờ im lặng ngay trước mặt. Không sa đà ở phần Mở đầu / Công nghệ để tránh bị cắt xén phần **Thực nghiệm & Demo** ở cuối.
- **Xử lý câu hỏi Q&A (10 phút):**
  - Nghe hết câu hỏi, không ngắt lời, cảm ơn trước khi trả lời.
  - Trả lời theo công thức 30 giây: **Đã chọn gì → Vì sao (kèm số đo) → Cái giá / Giới hạn chấp nhận**.
  - Nếu thầy cô chỉ ra hạn chế thật sự (chưa tối ưu, chưa kịp làm), thẳng thắn thừa nhận và ghi nhận vào hướng phát triển — tuyệt đối không cãi cố.

### 1.3. Nguồn tham khảo đã tra cứu
- Chuẩn bảo vệ đồ án tốt nghiệp CNTT (bố cục 15–20 slide, phân bổ 15–20 phút trình bày + 5–10 phút Q&A, quy tắc ưu tiên sản phẩm & demo): *hcmute.edu.vn*, *kietlaptrinh.com*, *codesinhvien.vn*, *studocu.vn*.
- Chuẩn Computer Science Thesis Defense 20 phút cho ứng dụng AI / RAG (cấu trúc 16 slide, quy tắc *Assertion–Evidence*, tách đánh giá Retrieval vs Generation, chuẩn bị Backup Slides cho Q&A): *scid.ai*, *2slides.com*, *acadwrite.cn*, *noxi.ai*.

---

## Phần 2. Bảy con số mỏ neo cần nhớ (không học vẹt 20 con số)

Trong cả 20 phút trình bày, chỉ cần nhớ chắc **7 con số cốt lõi** sau (mọi con số phụ đưa vào bảng trên slide hoặc phụ lục):

1. **Kho tư liệu:** `269` bài viết về văn hoá – du lịch Huế → cắt cấu trúc thành **`9.540` đoạn** (lấy `10` đoạn ngữ cảnh/lượt).
2. **Dữ liệu chuẩn hoá đi kèm:** **`65` mục hoạt động** (`25` luật kiểm lịch) + **`176` cơ sở lưu trú** (`136` khách sạn, `40` homestay).
3. **Bộ đề đánh giá:** `176` câu hỏi mẫu tách **`120` phát triển / `56` kiểm tra** (nhiễu nền A/A `±3,70%`).
4. **Kết quả RAG:** Độ phủ **`98,73%`** (`156/158` trong kho + `18/18` ngoài kho từ chối sạch) · Bám nguồn từng mệnh đề tập kiểm **`85,4%`** (`0` gán nhầm nguồn).
5. **Hội thoại nhiều lượt & Sửa lịch:** **`36/41`** ca đa lượt khó (`0/41` chạm trần/rút chữ) · **`14/14`** sửa lịch tập kiểm.
6. **Kiểm thử tự động:** **`136` file test** phía máy chủ + **CI GitHub Actions xanh** cả máy chủ & giao diện.
7. **Đóng gói vận hành:** Ảnh Docker gọn **`2,63 GB`** (giảm từ `3,50 GB`), lưu bền **`SQLite WAL`**, thiết kế chạy tiết kiệm trên **AWS `$100` credit**.

---

## Phần 3. Pipeline chi tiết 20 phút (17 Slide chính + 4 Slide phụ lục)

### Chặng A — Mở đầu & Đặt bài toán (Slide 1–3 · `2,5 phút`)

#### Slide 1 — Trang bìa (`0,5 phút`)
- **Hiển thị:** Tên trường/Khoa · Tên đề tài (Tiếng Việt & Tiếng Anh) · Sinh viên thực hiện · Giảng viên hướng dẫn · Ngày bảo vệ.
- **Lời dẫn ngắn:** Chào Hội đồng, giới thiệu tên đề tài và mục tiêu chung: xây dựng một ứng dụng web du lịch–văn hoá Huế lấy RAG làm lõi, nhưng không dừng ở hỏi đáp văn bản mà hỗ trợ trọn vẹn hành trình trải nghiệm.

#### Slide 2 — Tiêu đề: *"Chatbot phổ thông thất bại ở bài toán du lịch Huế vì 3 lỗ hổng: bịa sự kiện, thiếu nguồn kiểm chứng và mù thông tin thời gian thực"* (`1,0 phút`)
- **Nội dung slide (3 cột trực quan):**
  1. *Bịa thông tin nhạy cảm:* Giá vé di tích, giờ mở cửa, giá phòng dễ bị mô hình đoán sai.
  2. *Không có nguồn đối chiếu:* Du khách không biết câu trả lời lấy từ đâu để tin.
  3. *Thiếu dữ liệu động & ràng buộc thực tế:* Thời tiết, bão/lũ, khoảng cách di chuyển, giờ đóng cửa theo thứ trong tuần khi xếp lịch.
- **Trỏ giáo trình:** `01_MODEL_NGON_NGU.md`, `02_RAG_LA_GI.md`, `04_BAI_TOAN.md`.

#### Slide 3 — Tiêu đề: *"Đặt rõ luật chơi ngay từ đầu: sai cảnh báo an toàn là lỗi nặng nhất, từ chối nhầm là lỗi nhẹ nhất"* (`1,0 phút`)
- **Nội dung slide:**
  - **Đối tượng & Phạm vi:** Du khách và người dân hỏi tiếng Việt về văn hoá, di tích, ẩm thực, lưu trú và lập lịch tại Huế.
  - **Luật gốc:** Chỉ trả lời từ kho đã biên soạn; kho không có thì từ chối thẳng, không đoán.
  - **Thang ưu tiên lỗi (từ nặng → nhẹ):**
    1. Sai cảnh báo an toàn / bão lũ (`112/113/114/115`)
    2. Bịa thông tin / gán sai nguồn
    3. Từ chối nhầm câu có trong kho *(chấp nhận đánh đổi để bảo vệ hai mức trên)*
  - **Cố ý không làm:** Không tự đặt phòng thay người dùng, không bịa giá phòng động.
- **Trỏ giáo trình:** `04_BAI_TOAN.md`.

---

### Chặng B — Kiến trúc hệ thống & Dữ liệu (Slide 4–6 · `3,5 phút`)

#### Slide 4 — Tiêu đề: *"Kiến trúc 5 khối tách biệt rõ vai trò: tìm kiếm chạy cục bộ, máy chủ kiểm soát toàn bộ luật lõi"* (`1,5 phút`)
- **Hình ảnh trung tâm:** Sơ đồ khối **5 khối** (Trình duyệt React/Leaflet ↔ Máy chủ FastAPI 5 tầng ↔ Qdrant cục bộ + Kho 269 bài & Bảng JSON ↔ Dịch vụ ngoài: OpenAI `gpt-6-luna`, Open-Meteo, Serper).
- **3 ý chốt trên slide:**
  - Mọi khoá API và luật kiểm nguồn nằm ở máy chủ (trình duyệt không gọi thẳng model).
  - Tìm kiếm kho chạy hoàn toàn cục bộ (`e5-small` + Qdrant, `~0,04 giây`).
  - Xử lý lỗi 2 tầng: khối chính hỏng (Qdrant/OpenAI) → dừng & báo thật (`503` / nút *Thử lại*); khối phụ hỏng (thời tiết/web) → đi tiếp an toàn.
- **Trỏ giáo trình & code:** `06_KIEN_TRUC.md` · `backend/api/app.py`, `backend/api/health.py`.

#### Slide 5 — Tiêu đề: *"Chuẩn hóa 269 bài viết thành 9.540 đoạn theo cấu trúc văn bản để giữ trọn ngữ cảnh"* (`1,0 phút`)
- **Nội dung slide:**
  - Nguồn dữ liệu: `269` bài tiếng Việt (`5` lĩnh vực: Ẩm thực, Di tích, Lễ hội, Nghệ thuật, Du lịch) + bộ bảng chuẩn hoá (`65` điểm hoạt động, `176` cơ sở lưu trú).
  - **Cắt đoạn theo cấu trúc (structure-aware chunking):** không cắt mù theo số ký tự; mỗi đoạn văn, mục danh sách, bảng ngắn là 1 đoạn; bảng dài tách theo từng dòng kèm tiêu đề cột.
  - **Metadata & kiểm lệch chỉ mục:** Mỗi đoạn gắn tên bài + tên mục; máy chủ đối chiếu dấu băm kho ↔ Qdrant lúc khởi động, lệch là chặn trả lời ngay.
- **Trỏ giáo trình & code:** `07_KHO_DU_LIEU.md`, `08_CAT_DOAN.md`, `09_METADATA.md`, `12_QDRANT.md`.

#### Slide 6 — Tiêu đề: *"Ngăn xếp công nghệ tinh gọn: ưu tiên tốc độ phản hồi, dễ kiểm soát và chi phí tối ưu"* (`1,0 phút`)
- **Nội dung slide (dạng bảng icon 4 hàng):**
  - *Giao diện:* React + Vite, Leaflet + nền bản đồ Esri 3 lớp, giao diện Sáng/Tối.
  - *Máy chủ & AI:* Python FastAPI, OpenAI `gpt-6-luna` (streaming chữ chạy dần), embedding `multilingual-e5-small` (`384` chiều chạy CPU), BM25.
  - *Lưu trữ:* Qdrant (vector), JSON bảng chuẩn, `SQLite WAL` (lưu bền phiên khi lên máy chủ).
  - *Kiểm thử & Đóng gói:* `pytest` (`136` file test), GitHub Actions CI, Docker (`2,63 GB`), Terraform AWS.
- **Trỏ giáo trình:** `06_KIEN_TRUC.md`, `33_MODEL_VIET_VA_DOI_MODEL.md`, `35_TRANG_WEB_VA_MAY_CHU.md`.

---

### Chặng C — Giải pháp kỹ thuật lõi 1: RAG chống bịa (Slide 7–8 · `3,5 phút`)

#### Slide 7 — Tiêu đề: *"Tìm kiếm lai Vector + BM25 (RRF k=60, giữ 10 đoạn) thắng ổn định; chủ động bỏ Reranker sau khi đo 3 phương án"* (`2,0 phút`)
- **Sơ đồ luồng tìm kiếm:** Câu hỏi → lấy `30` ứng viên gần nghĩa (`e5-small`) + chấm lại từ khoá (`BM25`) → trộn bảng xếp hạng bằng **RRF (`k = 60`)** → giữ **`10` đoạn** (~`0,04 giây`).
- **Điểm sáng tư duy khoa học (highlight trên slide):**
  - Đã thử nghiệm **3 cách Reranking bằng model** nhưng **chủ động không đưa vào sản phẩm**: cách tốt nhất tăng điểm tìm kiếm nhưng làm `5` câu trả lời cuối tệ đi (vượt ngưỡng cho phép `4` câu ghi trước khi chạy thí nghiệm) và tăng độ trễ.
  - Đã so sánh giữ `5`, `10`, `15` đoạn và cả bài: `10` đoạn cân bằng tốt nhất giữa đủ ý và ít nhiễu.
- **Trỏ giáo trình & code:** `10_EMBEDDING.md`, `11_TU_KHOA_BM25.md`, `13_TIM.md`, `14_XEP_LAI.md` · `backend/retrieval/`.

#### Slide 8 — Tiêu đề: *"Hậu kiểm trích dẫn bằng chương trình chặn bịa nguồn; câu ngoài kho tách riêng sang nhánh tra web có kiểm soát"* (`1,5 phút`)
- **Nội dung slide (2 nhánh rõ ràng):**
  1. **Kiểm nguồn bằng code (`< 10 ms`):** Sau khi model trả chữ dần kèm mã `[n]`, chương trình kiểm 3 luật cứng: phải có số nguồn hợp lệ trong `[1..10]`, không gán số ảo, câu từ chối không gắn số. Vi phạm → sửa tại chỗ (`CiteFix < 5 ms`) hoặc thu hồi câu trả lời, hiện nút *Thử lại*.
  2. **Nhánh ngoài kho ("Kho luôn thắng"):** Chỉ khi kho trả đúng câu từ chối cố định, hệ thống mới tra web 1 lần (Serper) và hiển thị tách biệt trong mục **"Tham khảo thêm từ web"** kèm link công khai + kiểm đối chiếu con số/tiền với đoạn trích.
- **Trỏ giáo trình & code:** `15_VIET_CAU_TRA_LOI.md`, `16_KIEM_NGUON_VA_TU_CHOI.md`, `25_TRA_WEB.md` · `backend/assistant/citations.py`, `backend/llm/web_fallback.py`.

---

### Chặng D — Giải pháp kỹ thuật lõi 2: Code làm việc phải đúng, LLM chỉ diễn đạt (Slide 9–11 · `4,0 phút`)

#### Slide 9 — Tiêu đề: *"Kiến trúc Trợ lý có rào chắn (Harness): model chỉ 'xin' gọi công cụ, chương trình tính và kiểm soát giới hạn"* (`1,5 phút`)
- **Nội dung slide:**
  - **Định tuyến 4 nhánh trước khi tìm:** về Huế / ngoài Huế (từ chối ngay) / xã giao / khẩn cấp `112/113/114/115` (trả ngay hướng dẫn an toàn `~1–2 giây`).
  - **Rào chắn Harness:** tối đa `3` lần tự tìm thêm kho, trần `6` vòng gọi model, hạn `45` giây, chống lặp công cụ, nhớ `3` lượt gần nhất (`30` phút).
  - **Công cụ xác định:** Thời tiết & cảnh báo bão/lũ `112` (tự khoá gợi ý lưu trú khi có bão), ngày âm lịch, khoảng cách, gợi ý mưa/nắng, so sánh điểm đến, gợi ý **`176` cơ sở lưu trú** (chỉ 3 nút xác định, không bịa giá).
  - *Minh chứng tư duy:* Công cụ tính vé được đo thử rồi **tắt** vì tra bảng vé trong kho đã đạt `14/14` mà bật công cụ làm tăng `+7,8%` chi phí.
- **Trỏ giáo trình & code:** `03_TRO_LY_VA_CONG_CU.md`, `21_HARNESS.md`, `22_XEP_LOAI_CAU.md`, `24_VIEC_PHAI_DUNG_THI_CHUONG_TRINH_TINH.md` · `backend/assistant/assistant.py`, `backend/llm/lodging_recommendations.py`.

#### Slide 10 — Tiêu đề: *"Lập lịch & sửa lịch bằng kiến trúc lai: chương trình xếp theo 25 luật cứng, model chỉ bóc tham số và diễn đạt"* (`1,5 phút`)
- **Sơ đồ 2 lối vào → 1 bộ xếp duy nhất:**
  - Lối 1: Biểu mẫu trực quan trên trang Lên kế hoạch (ngày, nhóm khách, sở thích, ngân sách/Homestay).
  - Lối 2: Nhắn tự do trong chat → luồng **hỏi lại 3 tầng** → dừng ở thẻ **Xác nhận** (không tự ghi đè lịch đang mở).
- **Lõi xác định:** `65` mục hoạt động + `25` luật kiểm (giờ mở cửa, ngày đóng cửa như thứ Hai, phân cụm địa lý, chặn dốc cao cho người lớn tuổi, thời lượng di chuyển).
- **Sửa lịch bằng lời & Hoàn tác:** Model chỉ xuất danh sách lệnh có cấu trúc (mức suy luận thấp, đạt `14/14` tập kiểm); chương trình áp, kiểm lại 25 luật, và hỗ trợ **Hoàn tác 1 bước (`0 đồng`)**.
- **Trỏ giáo trình & code:** `27_TRANG_LEN_KE_HOACH.md`, `28_CHUONG_TRINH_XEP_LICH.md`, `29_KHONG_XEP_DUOC_KIEM_LICH_VIEC_CUA_MODEL.md`, `31_SUA_LICH_BANG_LOI.md` · `backend/planning/`.

#### Slide 11 — Tiêu đề: *"Trải nghiệm du lịch đầu cuối: từ hỏi đáp, bản đồ tương tác đến Sổ tay và PowerPoint/Word kèm QR"* (`1,0 phút`)
- **Hình ảnh:** 2–3 ảnh chụp màn hình sắc nét (Trang Bản đồ Esri + Khung chia đôi Lịch–Bản đồ có đường nét đứt + Sổ tay/slide xuất ra).
- **4 tiện ích thực tế `0 đồng`:**
  - Bản đồ nền Esri 3 lớp (kéo 1 ngón trên di động, bung ghim xoắn ốc, đồng bộ 2 chiều với lịch).
  - Nút 1 chạm **"Đổi buổi mưa sang điểm có mái che"** nối thẳng với Hoàn tác.
  - Chia sẻ lịch bằng **đường dẫn nén `#s=...`** không cần tài khoản + **Mã QR** góc bìa tệp xuất.
  - Xuất **PowerPoint (`.pptx`, `~0,25s`, `0 đồng`)** & **Word Sổ tay / Hồ sơ (`.docx`, `0 đồng`)** kèm danh mục bài nguồn và nơi ở gợi ý.
- **Trỏ giáo trình:** `05_NGUOI_DUNG_THAY_GI.md`, `30_QUANH_MOT_LICH.md`, `43_SO_TAY_CHUYEN_DI.md`, `44_HO_SO_THEO_CHU_DE.md`.

---

### Chặng E — Thực nghiệm, Đánh giá & Demo sống (Slide 12–15 · `5,0 phút`)

#### Slide 12 — Tiêu đề: *"Quy trình đánh giá chặt chẽ: tách tập phát triển 120 / tập kiểm 56, đo nhiễu nền A/A trước khi kết luận"* (`1,0 phút`)
- **Nội dung slide:**
  - Bộ `176` câu hỏi mẫu thực tế (`158` trong kho + `18` ngoài kho) tách rạch ròi **`120` câu phát triển** và **`56` câu kiểm tra** (tránh học thuộc đề).
  - Ghi tiêu chí giữ/bỏ **trước khi chạy**, mỗi lần chỉ đổi 1 biến, so sánh theo cặp.
  - Đo độ dao động nền của người chấm LLM (A/A test): **`±3,70` điểm phần trăm** → mọi cải tiến phải vượt mức nhiễu mới được giữ.
- **Trỏ giáo trình:** `17_BO_CAU_HOI_MAU.md`, `18_CHAM_BUOC_TIM.md`, `19_CHAM_CAU_TRA_LOI.md`, `20_MOT_THI_NGHIEM.md`.

#### Slide 13 — Tiêu đề: *"Kết quả định lượng: độ phủ 98,73%, bám nguồn chặt 85,4%, đa lượt 36/41 và 136 file test tự động xanh"* (`1,0 phút`)
- **Bảng tổng hợp số liệu thật:**

| Hạng mục đo | Quy mô | Kết quả đạt được | Ghi chú |
|---|---|---|---|
| Độ phủ trả lời / Từ chối ngoài kho | `176` câu mẫu | **`156/158` (`98,73%`)** · `18/18` ngoài kho | `0` bịa ngoài phạm vi |
| Bám nguồn chặt từng mệnh đề | `56` câu tập kiểm | **`85,4%`** (`0` gán nhầm nguồn, `0/50` từ chối nhầm) | Tách riêng với độ phủ |
| Hội thoại nhiều lượt (mô phỏng) | `41` kịch bản khó | **`36/41`** (`0/41` chạm trần / rút chữ) | Nối tiếp, sửa lịch, giữ ràng buộc |
| Sửa lịch bằng lời & Nhận diện ảnh | `14` ca sửa / `55` ảnh | **`14/14` sửa lịch** · **`50/55` ảnh** (`16/16` biển tên) | Không sửa nhầm câu thường |
| Kiểm thử phần mềm & CI | Toàn mã nguồn | **`136` file test** · **CI GitHub Actions xanh** | Cả backend & frontend build |

- **Trỏ giáo trình:** `19_CHAM_CAU_TRA_LOI.md`, `32_DO_MOT_TRO_LY.md`, `38_BO_TEST.md`, `40_LAM_DUOC_TOI_DAU.md`.

#### Slide 14–15 — Tiêu đề: *"Demo trực tiếp hệ thống: 4 tình huống chứng minh độ tin cậy của kiến trúc"* (`3,0 phút`)
*(Chuyển thẳng sang trình duyệt `http://127.0.0.1:8010` hoặc tên miền AWS khi đã deploy; giữ sẵn 1 slide ảnh chụp dự phòng nếu mạng phòng bảo vệ trục trặc.)*

**Kịch bản Demo đúng 3 phút (4 tình huống ăn tiền nhất — không bấm lan man):**
1. **Hỏi trong kho + Nối tiếp đại từ (~45 giây):**
   - Gõ *"Lăng Tự Đức có gì đặc biệt?"* → chỉ chữ chạy dần, dòng **Nguồn tham khảo** và **Công cụ đã dùng**.
   - Gõ tiếp *"Vé vào đó bao nhiêu tiền?"* → chứng minh máy chủ nhớ ngữ cảnh, hiểu đại từ *"đó"*.
2. **Ngoài kho → Chuyển sang nhánh Web + An toàn bão/khẩn cấp (~45 giây):**
   - Gõ *"Chùa Thiên Mụ có chỗ đậu ô tô không?"* → chứng minh kho không có thì không bịa, tách sang mục **"Tham khảo thêm từ web"** có link công khai.
   - Gõ *"Ngày mai Huế có bão không?"* → chứng minh cảnh báo thiên tai `112` cố định bằng luật cứng.
3. **Lập lịch + Bản đồ chia đôi + Sửa lịch bằng lời + Hoàn tác (~60 giây):**
   - Bấm **Xếp lịch như ví dụ** → chỉ khung chia đôi Lịch + Bản đồ đường nét đứt.
   - Nhắn *"Bỏ <điểm đầu ngày 2> khỏi lịch"* → lịch cập nhật tức thì + bấm **Hoàn tác lần sửa này** (`0 đồng`) trả về như cũ.
4. **Xuất PowerPoint / Sổ tay (~30 giây):**
   - Bấm **Tải PowerPoint** (`~0,25 giây`, `0 đồng`, mở nhanh thấy **Mã QR** góc bìa) hoặc mở nhanh Sổ tay trên tờ giấy đọc sáng.

---

### Chặng F — Giới hạn, Vận hành thực tế & Kết luận (Slide 16–17 · `2,0 phút`)

#### Slide 16 — Tiêu đề: *"Bảo mật, đóng gói gọn 2,63 GB và nhìn thẳng vào 4 giới hạn còn tồn tại"* (`1,0 phút`)
- **Cột trái — Sẵn sàng vận hành & Bảo mật:**
  - Chống tiêm giả mạo trích dẫn (bọc thẻ câu hỏi + lọc ký tự ẩn), chặn `POST` từ trang ngoài (`403`), nhật ký góp ý `0` dữ liệu cá nhân sao lưu S3.
  - Đóng gói Docker gọn **`2,63 GB`** (giảm từ `3,50 GB`), lưu bền **`SQLite WAL`** qua tắt/bật máy, tự tắt `23:30` / tự bật `07:00`, CloudWatch đo đủ `5` nguồn chi phí OpenAI trên AWS `$100`.
- **Cột phải — 4 giới hạn nhìn thẳng:**
  1. Bước kiểm lúc chạy mới kiểm tính hợp lệ của số nguồn, chưa tự kiểm hết ngữ nghĩa (tập kiểm còn `9` chi tiết nhỏ chưa khớp tuyệt đối).
  2. Trần kiến thức nằm ở `269` bài kho; `2` ca hỏi bắc cầu / trùng tên vẫn từ chối nhầm.
  3. Nhận diện ảnh còn `7/18` ảnh ngoài Huế dễ nhận nhầm.
  4. Chưa có bộ test tự động phía JavaScript giao diện.
- **Trỏ giáo trình:** `36_BAT_HE_THONG_VA_DOCKER.md`, `37_BAO_MAT_VA_DU_LIEU_NGUOI_DUNG.md`, `40_LAM_DUOC_TOI_DAU.md`.

#### Slide 17 — Tiêu đề: *"Kết luận, đóng góp chính & Hướng phát triển"* (`1,0 phút`)
- **3 đóng góp chính của đồ án:**
  1. Xây dựng hoàn chỉnh ứng dụng RAG tiếng Việt cho du lịch–văn hoá Huế có kiểm chứng nguồn và tách nhánh web an toàn.
  2. Chứng minh hiệu quả kiến trúc lai **"Code làm việc xác định, LLM làm ngôn ngữ"** cho lập lịch, sửa lịch, lưu trú và cảnh báo thiên tai.
  3. Hoàn thiện quy trình đánh giá định lượng (tách 120/56, nhiễu A/A) và đóng gói vận hành tiết kiệm chi phí thực tế.
- **Hướng phát triển:** Kiểm chứng ngữ nghĩa mức mệnh đề nhẹ lúc chạy; mở rộng kho đa phương tiện & tiếng Anh/Nhật/Hàn; bổ sung bộ test E2E tự động trên CI cho giao diện; mở rộng quy mô đa vùng.
- **Lời cảm ơn & Mời Hội đồng đặt câu hỏi.**

---

### Bốn Slide Phụ lục Ẩn (chỉ mở khi Hội đồng hỏi trong 10 phút Q&A)
- **Slide A1:** Bảng so sánh 3 phương án Reranking đã thử và lý do loại bỏ (kèm ngưỡng ghi trước `<= 4` ca tụt).
- **Slide A2:** Phân tích độ trễ (`~0,04s` tìm kho vs `~3,6s` model viết, streaming chữ đầu `~1,23s`) và tối ưu chi phí (nén lược đồ công cụ giảm `-35,4%` token `8.279 → 5.349`, bộ nhớ đệm câu trả lời `24h`, bộ nhớ JSON Sổ tay/Hồ sơ `0 đồng`).
- **Slide A3:** Bảng ma trận sự cố khi dịch vụ ngoài sập (OpenAI, Qdrant, Serper, Open-Meteo, Esri) & cơ chế bảo mật chống tiêm lệnh / `cross-site`.
- **Slide A4:** Kiến trúc 5 tầng mã nguồn máy chủ (kèm danh sách file lõi để mở nhanh khi giảng viên yêu cầu xem code).

---

## Phần 4. Bộ 10 câu hỏi phản biện hóc búa nhất & Khung trả lời 30 giây

| # | Câu Hội đồng hay vặn | Khung trả lời 30 giây (Chọn gì → Vì sao → Cái giá) | Mở slide phụ / bài |
|---|---|---|---|
| 1 | **Sao không fine-tune LLM về Huế luôn cho nhanh mà phải làm RAG?** | Chọn RAG vì giá vé, giờ mở cửa, sự kiện Huế thay đổi theo mùa — cập nhật RAG chỉ sửa bài kho và lập lại chỉ mục (~vài chục giây), lại trích được nguồn gốc từng câu; fine-tune tốn kém, khó cập nhật và không chống được bịa. Cái giá: phụ thuộc chất lượng bước tìm kiếm. | Bài 2, 12 |
| 2 | **Sao không dùng Reranker (Cross-Encoder) như các bài báo RAG hay khuyên?** | Đã thử 3 cách reranker khác nhau với tiêu chí ghi trước; cách tốt nhất cải thiện bước tìm nhưng làm `5` câu trả lời cuối tệ đi (vượt ngưỡng `4`) và tăng độ trễ nên chủ động bỏ. Đây là minh chứng quyết định theo số đo thật chứ không theo phong trào. | Slide A1 · Bài 14 |
| 3 | **Tại sao `98,73%` phủ mà bám nguồn chặt chỉ `85,4%`?** | Hai thước đo 2 mức độ khác nhau: `98,73%` đo có trả lời đúng hướng & từ chối sạch ngoài kho hay không; `85,4%` chấm khắt khe từng mệnh đề nhỏ so với đoạn nguồn. Tách riêng 2 số giúp nhìn thật điểm yếu thay vì làm đẹp báo cáo. | Bài 19, 40 |
| 4 | **Nếu người dùng cố tình chèn lệnh giả mạo `[Nguồn 1]` để lừa chatbot bịa thì sao?** | Đã phát hiện lỗ hổng này qua kiểm thử thực chiến và vá ngay: bọc câu hỏi người dùng trong thẻ tách biệt, bóc nhãn giả mạo nguồn và lọc ký tự ẩn ngay từ lớp kiểm đầu vào `ChatRequest`. | Slide A3 · Bài 37 |
| 5 | **Tại sao không để LLM tự xếp lịch trình luôn cho linh hoạt?** | LLM rất dễ xếp nhầm giờ đóng cửa (ví dụ thứ Hai), trùng tuyến đường xa nhau hoặc không đảm bảo nhất quán. Chương trình xếp theo `25` luật cứng trên `65` điểm chuẩn đảm bảo đúng 100% logic; LLM chỉ bóc tham số và diễn đạt tự nhiên. | Bài 3, 28, 29 |
| 6 | **Tại sao lại chạy `e5-small` trên CPU máy chủ thay vì gọi OpenAI Embedding API?** | Kho 269 bài rất gọn (`9.540` đoạn); chạy `e5-small` cục bộ chỉ tốn `~0,04s/lượt`, `0 đồng` phí embedding, không gửi dữ liệu tìm kiếm ra ngoài và không sợ đứt mạng ở khâu tìm. Cái giá: ảnh Docker nặng hơn một chút (đã tối ưu còn `2,63 GB`). | Slide A2 · Bài 10, 36 |
| 7 | **Nếu giữa lúc chạy thật OpenAI hoặc Qdrant bị sập thì hệ thống ra sao?** | Phân 2 tầng: khối chính (Qdrant/OpenAI) sập → dừng ngay, cổng `/health` báo `503` (kiểm định kỳ `10s`), màn hình báo lỗi rõ + nút *Thử lại*, tuyệt đối không bịa. Khối phụ (thời tiết/web) sập → bỏ qua phần phụ và vẫn trả lời phần kho. | Slide A3 · Bài 6 |
| 8 | **Hệ thống có mở rộng được nếu kho tăng từ 269 bài lên 10.000 bài không?** | Kiến trúc đã sẵn sàng: Qdrant dùng chỉ mục HNSW tìm gần đúng tốc độ cao, pipeline cắt đoạn và lập chỉ mục tự động hóa qua script. Khi lên quy mô lớn hơn cần nâng RAM cho Qdrant và tách lớp lọc metadata theo địa phương/chủ đề. | Bài 12, 13 |
| 9 | **Chi phí vận hành thực tế cho 1 người dùng / 1 tháng là bao nhiêu?** | Rất thấp nhờ nén lược đồ công cụ (`-35,4%` token), cache ngữ cảnh, cache câu trả lời 24h, xuất PPTX/DOCX thuần code `0 đồng` và lịch tự tắt máy `23:30` / bật `07:00` trên AWS; có bảng CloudWatch theo dõi đủ 5 nguồn gọi OpenAI. | Slide A2 · Bài 34, 36 |
| 10 | **Nếu giảng viên yêu cầu mở code kiểm chứng, mở ở đâu?** | Dùng bảng Bản đồ mở code nhanh ở Phần 5 bên dưới (mở trực tiếp trong 5 giây). | Slide A4 |

---

## Phần 5. Bản đồ mở code nhanh (khi Hội đồng hỏi "Em mở code chỗ X xem thử")

| Khi Hội đồng hỏi về… | Mở đúng file này | Điểm cần chỉ trên màn hình |
|---|---|---|
| **Kiến trúc máy chủ & vòng đời khởi động** | `backend/api/app.py` | Hàm `lifespan`: nạp cấu hình, nối Qdrant, kiểm băm kho, mở `StateSQLite` (khi bật). |
| **Tìm kiếm lai Vector + BM25 + RRF** | `backend/retrieval/` | Đường tìm `e5-small` 30 ứng viên, chấm lại BM25, trộn RRF `k=60` lấy `10` đoạn. |
| **Kiểm trích dẫn nguồn bằng code** | `backend/assistant/citations.py` | Các luật kiểm mã `[n]` hợp lệ, loại nguồn ảo, và `CiteFix` sửa tại chỗ. |
| **Vòng lặp Trợ lý (Harness) & giới hạn** | `backend/assistant/assistant.py` | Trần tìm kho `3` lần, trần `6` vòng, chống lặp công cụ, cố định mảng tool. |
| **Chống tiêm lệnh giả mạo trích dẫn** | `backend/api/route_deps.py` & `backend/llm/prompt_messages.py` | Lọc ký tự ẩn ở `@field_validator` `ChatRequest` + thẻ bọc `<cau_hoi_nguoi_dung>`. |
| **Bộ xếp lịch xác định & 25 luật kiểm** | `backend/planning/` | Bộ xếp lịch từ `diem_v17.json`, kiểm giờ mở/đóng cửa, lọc bậc thang. |
| **Gợi ý lưu trú không bịa giá** | `backend/llm/lodging_recommendations.py` & `frontend/src/theKhachSan.js` | Đọc bảng `176` cơ sở, hậu kiểm chặn giá bịa, dựng đúng 3 nút xác định. |
| **Lưu bền SQLite WAL & góp ý 0 PII** | `backend/api/state_sqlite.py` & `backend/api/feedback.py` | Quy đổi `monotonic` ↔ Unix epoch, JSON thuần, Fail-Open, ghi `feedback_events.jsonl`. |
| **Đóng gói Docker & hạ tầng AWS** | `deploy/02_dong_goi_va_day_len/docker/Dockerfile` & `deploy/03_may_chu_ec2/terraform/` | Multi-stage `2,63 GB`, Caddy mở `/health`, lịch tự tắt/bật EC2 & CloudWatch 5 nguồn. |

---

## Phần 6. Gợi ý khung Báo cáo đồ án tốt nghiệp (đồng bộ 1-1 với Pipeline 20 phút)

Để lúc làm báo cáo và làm slide không bị vênh số liệu hay cấu trúc, có thể chia báo cáo thành **5 chương** khớp thẳng với các chặng trên:
- **Chương 1 — Tổng quan & Đặt bài toán:** Bối cảnh du lịch Huế, hạn chế chatbot phổ thông, mục tiêu, phạm vi, thang ưu tiên lỗi *(Chặng A)*.
- **Chương 2 — Cơ sở lý thuyết & Công nghệ sử dụng:** RAG, Embedding tiếng Việt (`e5-small`), Hybrid Search (BM25 + RRF), Agent Harness & Tool Calling, Vector DB (Qdrant) *(chọn lọc từ Chặng 0, 2, 3, 5 giáo trình)*.
- **Chương 3 — Phân tích & Thiết kế hệ thống:** Kiến trúc 5 khối, chuẩn hoá kho `269` bài / `9.540` đoạn, thiết kế luồng RAG + hậu kiểm trích dẫn, thiết kế bộ xếp lịch xác định `25` luật + sửa lịch + lưu bền `SQLite WAL` & bảo mật *(Chặng B, C, D)*.
- **Chương 4 — Xây dựng, Thực nghiệm & Đánh giá:** Phương pháp đo (tách `120/56`, nhiễu A/A), kết quả định lượng (độ phủ, bám nguồn chặt, đa lượt, sửa lịch, ảnh), thí nghiệm loại bỏ Reranker, kiểm thử `136` file test + CI, đóng gói Docker `2,63 GB` & phương án AWS *(Chặng E, F)*.
- **Chương 5 — Kết luận & Hướng phát triển:** Đóng góp chính, giới hạn nhìn thẳng, hướng mở rộng *(Slide 16–17)*.
