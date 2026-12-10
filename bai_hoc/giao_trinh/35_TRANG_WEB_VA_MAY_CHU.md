# Bài 35 — Trang web, trình duyệt và máy chủ nói chuyện thế nào

*Cập nhật 10:05, ngày 10/12/2026 · khớp hệ thống hiện hành (`75` tính năng mở, `10` tắt, kho `269` bài / `9.540` đoạn, bảng điểm `65` mục; OpenAI `gpt-6-luna` trả chữ dần).*

**Bài trước đã biết:** cuộc trò chuyện, mã lượt và cách giữ mạch hội thoại trên máy chủ (bài 34); giao diện người dùng thấy trên các trang (bài 5, 27, 30, 43, và hồ sơ đã gỡ ở bài 44).
**Bài này thêm:** kiến trúc kỹ thuật nối trình duyệt với máy chủ: giao diện **Mẫu 3** (giao diện Đêm ↔ Ban Ngày và tờ giấy đọc sáng), thanh điều hướng **7 mục**, **4 thẻ lối vào nhanh** trên Trang chủ, **chuyển trang tức thì** kết hợp bộ nhớ trình duyệt và tiêu đề nhớ tạm từ máy chủ, hiệu ứng cuộn CSS hiện đại kết hợp theo dõi vùng nhìn thấy, bản đồ **Esri 3 lớp**, **`24` đường API + điểm kiểm tra sức khoẻ + trang chủ (`26` điểm vào HTTP, gồm cả đường đổi điểm mưa và `3` đường Hồ sơ đang tắt cờ mặc định)**, đường tải **Word (`.docx`, `0 USD`)** cho Sổ tay thay cho tệp lịch cũ đã xoá, các lớp rào bảo mật đầu vào/đầu ra và thống kê chi phí OpenAI đủ `5` nguồn.

## Ý chính

- **Hai phần tách rời hoàn toàn.** Một phần là ứng dụng web dựng sẵn thành gói tĩnh để gửi cho trình duyệt; phần kia là máy chủ FastAPI nhận yêu cầu dữ liệu và phát luồng chữ. Khi đưa lên mạng, lớp cổng web đứng trước để làm HTTPS và kiểm soát kích thước gói gửi vào.
- **Mặt tiền Mẫu 3 chuyển trang tức thì, đọc sáng rõ chữ.** Giao diện chạy theo chủ đề ngày/đêm, riêng các trang đọc dài (Bài viết, Sổ tay) nằm trên **tờ giấy đọc sáng**. Thanh điều hướng có **7 mục** (`Trang chủ`, `Khám phá`, `Bản đồ`, `Lên kế hoạch`, `Chỗ ở`, `Trợ lý Huế`, `Giới thiệu`) cùng nút đổi **Sáng/Tối**. Trang chủ có **4 thẻ lối vào nhanh** cùng khối **Mùa này ở Huế** theo mùa hiện tại (đã bỏ lối dẫn dạng dòng sông, bỏ dải chủ đề cũ và bỏ nút đính ảnh ở ô hỏi đầu trang).
- **Hiển thị nhanh nhờ hai tầng nhớ và hiệu ứng cuộn tiết kiệm máy.** Chuyển trang diễn ra **tức thì** (đã bỏ hiệu ứng trễ chuyển cảnh); dữ liệu bản đồ, chỗ ở và tối đa `40` bài đọc được giữ lại trong bộ nhớ trình duyệt, đi kèm tiêu đề nhớ tạm trình duyệt từ máy chủ. Hiệu ứng hiện khối khi cuộn gắn thẳng vào thanh cuộn CSS trên trình duyệt mới và dùng bộ theo dõi khung nhìn làm nền (tôn trọng tuỳ chọn giảm chuyển động của hệ điều hành).
- **`24` đường API + điểm kiểm tra sức khoẻ (`503` khi thiếu thành phần lõi), thêm Word `.docx` (`0 USD`) và xoá `.ics`.** Máy chủ có `24` đường API (gồm đường đổi điểm mưa khi xem lịch, đường tải Word `.docx` cho Sổ tay, và `3` đường của Hồ sơ theo chủ đề hiện đang tắt mặc định từ `08/12/2026`; đã bỏ hoàn toàn đường tải tệp lịch `.ics` cũ — nay trả `404`), đường kiểm tra tình trạng trả mã **`503`** khi mất kho vector hoặc thiếu thành phần lõi (kiểm tra kho vector được nhớ tạm `10 giây`), cộng trang chủ gốc.
- **Rào bảo mật và giới hạn tải đa tầng.** Máy chủ tự gắn tiêu đề chống đoán kiểu tệp, khoá quyền camera/micro/vị trí và chính sách nguồn tài nguyên riêng cho trang bản đồ **Esri** (cửa vào cổng web khi triển khai gắn thêm chống nhúng khung và kiểm soát thông tin chuyển trang); trình duyệt lọc hai lớp chống chèn mã HTML khi hiện chữ (tên miền đặt phòng chỉ cho phép `www.google.com`); giới hạn lượt theo trọng số có trả tiêu đề hẹn giờ thử lại khi vượt ngưỡng (`429`), giới hạn tối đa `20.000` địa chỉ mạng theo dõi trong RAM, khoá tối đa `2` lượt xuất tệp đồng thời, trần lượt tải tệp mỗi ngày, và thống kê chi phí OpenAI gộp đủ `5` nguồn (gồm `4` nguồn đang chạy thật và kênh Hồ sơ đã tắt mặc định).

## Từ dùng trong bài

| Tên trong bài | Tên gốc | Nghĩa |
|---|---|---|
| gói giao diện dựng sẵn | **built static bundle** | mã giao diện đã biên dịch sẵn thành các tệp tĩnh để máy chủ phát ngay cho trình duyệt |
| luồng gửi dần | **Server-Sent Events (SSE)** | cơ chế máy chủ giữ mở một kết nối và đẩy từng mẩu chữ hay sự kiện ngay khi vừa có |
| chính sách tài nguyên | **Content-Security-Policy (CSP)** | tiêu đề HTTP quy định trình duyệt chỉ được tải ảnh, bản đồ hay chạy mã từ các nguồn cho phép |
| nhớ tạm kết quả đọc | **HTTP cache & client cache** | giữ dữ liệu tĩnh hoặc dữ liệu ít đổi ở trình duyệt để chuyển trang không phải chờ tải lại |
| chuyển động theo cuộn | **scroll-driven animation** | hiệu ứng gắn trực tiếp vào thanh cuộn của trình duyệt mà không cần vòng lặp JS nặng máy |
| tờ giấy đọc sáng | **reading-paper** | vùng nền sáng chuyên biệt đặt giữa màn hình cho các trang đọc dài để giữ độ tương phản chữ |

## Tổng quan kiến trúc trang web và máy chủ

```mermaid
flowchart LR
  B["Trình duyệt<br/>Mẫu 3 · 7 mục nav · bộ nhớ đệm"] -->|"Gói tĩnh (nhớ tạm 1 năm / 1 ngày)"| F["FastAPI (1 tiến trình)"]
  B -->|"Luồng chữ dần: Chat, Sổ tay"| F
  B -->|"Yêu cầu dữ liệu & xuất .pptx / .docx"| F
  B -.->|"Ô bản đồ 3 lớp (HTTPS)"| E["Bản đồ nền Esri"]
  F -->|"Tìm ngữ nghĩa + từ khoá"| Q["Kho vector Qdrant (9.540 đoạn)"]
  F -->|"Sinh chữ & nhận diện ảnh"| O["OpenAI gpt-6-luna"]
```

Trình duyệt chạy ứng dụng một trang dùng địa chỉ sau dấu `#`:
- **Trang chủ**: ô hỏi lớn trung tâm (chỉ hỏi chữ, đã bỏ nút đính ảnh đầu trang) kèm **4 thẻ lối vào nhanh**, khối **Mùa này ở Huế** theo mùa hiện tại và khung nổi bật theo lĩnh vực (đã bỏ dải chủ đề cũ).
- **Khám phá**: danh sách `269` bài viết, tìm kiếm theo tiêu đề + tóm tắt + từ khoá, nút "Xem thêm" căn giữa, và trang đọc bài trên nền tờ giấy đọc sáng (kèm nút báo bài sai sót; đã bỏ dải chủ đề cũ).
- **Bản đồ**: bản đồ tương tác **Esri 3 lớp** (bản đồ địa hình sáng cho ban ngày; hai lớp nền tối ghép chữ nổi cho ban đêm, tắt dòng ghi nguồn mặc định), hiện `41` điểm tham quan, `55` quán cà phê/ăn uống và `166` cơ sở lưu trú (gồm đủ `40/40` homestay); thẻ chi tiết ưu tiên ảnh chụp thật trước, thiếu mới rơi về ảnh đại diện nhóm.
- **Lên kế hoạch**: biểu mẫu ngang gọn (`7` ô nhập, `1–7` ngày, tối đa `5` sở thích), giao diện tách đôi danh sách và bản đồ lịch (có vẽ đường nét đứt nối thứ tự điểm và đồng bộ bấm hai chiều), nạp lịch mẫu nhanh, đổi điểm dự phòng khi gặp mưa, xuất PowerPoint `.pptx` và nút mở Sổ tay.
- **Chỗ ở**: tra cứu `176` cơ sở (`136` khách sạn + `40` homestay), thẻ đúng **2 nút** (*Tìm giá* mở tìm kiếm đặt phòng Google với tên miền cho phép `www.google.com`, và *Xem bản đồ*; đã bỏ hẳn nút `Booking.com`, Agoda, Traveloka và Chép mẫu hỏi phòng).
- **Trợ lý Huế**: hỏi đáp luồng chữ dần (khi tra web ngầm chỉ hiện chấm nhảy nhịp nhẹ, ẩn câu từ chối kho lặp phía trên nếu có kết quả web), kèm lối tải ảnh hoặc chọn `3` ảnh mẫu (ảnh #1 là Ngọ Môn – Kinh thành Huế), chip gợi ý, nút chép câu trả lời dưới chân khung, và nút **Thử lại** giữ nguyên ảnh khi lỗi (khi thẻ lỗi ảnh đang mở thì chặn gửi câu trống để không phát sinh lượt chat nhầm).
- **Giới thiệu**: giới thiệu hệ thống, nguồn tư liệu và phạm vi phục vụ.
- **Sổ tay chuyến đi**: hiển thị trên **tờ giấy đọc sáng**, nút **Tải Word (`.docx`)** miễn phí (`0 USD`), đã bỏ `In / Lưu PDF` và `Dựng lại` khi đã viết xong. Tính năng **Hồ sơ theo chủ đề** đã **gỡ khỏi giao diện và tắt cờ mặc định từ `08/12/2026`** (bài 44).

Ngoài thanh điều hướng **7 mục** trên cùng, người dùng còn có nút chuyển **Sáng / Tối** (lưu chọn lựa trong trình duyệt) và **khung Trợ lý Huế nổi** có thể bật ở mọi trang con trừ khi đang ở thẳng trang Trợ lý.

## Chuyển trang tức thì, bộ nhớ trình duyệt và hiệu ứng cuộn

1. **Chuyển trang đồng bộ tức thì:** trình duyệt chuyển thẳng giữa các trang ngay khi bấm liên kết (đã bỏ hiệu ứng trễ chuyển cảnh cũ), tránh cảm giác khựng hay trắng màn hình trên thiết bị yếu hoặc khi bấm liên tục.
2. **Hai tầng nhớ tạm dữ liệu:** ở phía trình duyệt, dữ liệu bản đồ, danh sách lưu trú và nội dung tối đa **`40` bài đọc** được giữ lại trong phiên làm việc (và tải ngầm trước khi rảnh hoặc khi rê chuột vào thanh điều hướng). Ở phía máy chủ, các tệp gói tĩnh gắn mã băm được cho phép trình duyệt nhớ trong **`1` năm**, còn ảnh địa điểm được nhớ trong **`1` ngày** (trang chủ gốc luôn kiểm tra bản mới).
3. **Hiệu ứng cuộn hai tầng:** trình duyệt hỗ trợ CSS cuộn hiện đại chạy thanh tiến độ và chuyển động mượt ngay trên luồng hiển thị; việc mở dần các khối nội dung và chế độ dự phòng cho trình duyệt cũ dùng bộ theo dõi khung nhìn (tôn trọng cài đặt giảm chuyển động của người dùng).

## Toàn bộ `26` điểm vào HTTP của máy chủ (`24` API + sức khoẻ + trang chủ)

Tổng cộng trong mã nguồn máy chủ có **`26` điểm vào HTTP**: trang chủ dựng sẵn (`1`), điểm kiểm tra sức khoẻ (`1`), và **`24` đường API** chia theo 9 nhóm chức năng (trong đó `3` đường Hồ sơ theo chủ đề đang tắt mặc định từ `08/12/2026`; danh sách đường dẫn kỹ thuật đầy đủ nằm ở khối Nguồn bên dưới):

| Nhóm | Số điểm gọi | Phương thức | Làm gì chính |
|---|---|---|---|
| **Trang chủ** | `1` | `GET` | Trả trang mở đầu của giao diện web kèm chính sách bảo mật tài nguyên |
| **Sức khoẻ** | `1` | `GET` | Kiểm tra mô hình, chỉ mục và Qdrant (kết quả kiểm Qdrant được nhớ tạm **`10 giây`**); đủ trả **`200`**, thiếu thành phần lõi trả **`503`** |
| **Cuộc trò chuyện** | `1` | `POST` | Tạo cuộc mới, cấp hoặc làm mới cookie định danh cuộc |
| **Hỏi đáp & Lập lịch** | `4` | `POST` | Hỏi đáp một lượt đầy đủ; phát luồng chữ dần kèm lịch/ảnh/nguồn; hoàn tác một bước sửa lịch (`0 USD`); và đổi sang điểm dự phòng khi trời mưa |
| **Phản hồi & Báo sai** | `2` | `POST` | Lưu đánh giá thích/không thích cho một lượt trả lời, và ghi nhận báo sai sót từ người dùng cho một bài Khám phá |
| **Hỏi bằng ảnh** | `2` | `GET`, `POST` | Báo trạng thái bật/tắt tính năng ảnh, và nhận ảnh tải lên (giới hạn `10 MB`) để nhận diện địa điểm ứng viên |
| **Cổng thông tin & Bản đồ** | `7` | `GET` | Cờ tính năng đang mở/tắt, danh sách bài & chi tiết bài Khám phá, thời tiết Huế, lịch mẫu khởi đầu, dữ liệu bản đồ (`41` điểm + `55` quán + `166` chỗ ở), và danh sách `176` chỗ ở |
| **Xuất PowerPoint** | `2` | `GET`, `POST` | Xuất bộ slide PowerPoint `.pptx` (đường tải nhanh luôn ép chế độ `0 USD`; đường tuỳ chọn theo cờ mẫu/AI — mặc định giữ tắt gọi mô hình cho slide; dùng chung khoá `2` lượt xuất đồng thời) |
| **Sổ tay chuyến đi** | `2` | `POST`, `GET` | Phát luồng dựng Sổ tay (trúng bộ nhớ máy chủ phát lại ở mức **`0 USD`**) và xuất tài liệu Word **`.docx` (`0 USD`)** |
| **Hồ sơ theo chủ đề *(tắt mặc định)*** | `3` | `GET`, `POST` | Vẫn còn trong mã nguồn dưới cờ tắt từ `08/12/2026` (khi tắt mặc định không phục vụ cho người dùng; bài 44) |
| **Theo dõi vận hành** | `1` | `GET` | Trả bảng tổng hợp số liệu theo ngày khi đặt khoá quản trị hợp lệ (khớp sai khoá khoá tạm 15 phút) |

> **Lưu ý về đường cũ đã bỏ:** đường xuất tệp lịch kiểu `.ics` đã bị xoá hoàn toàn khỏi máy chủ và trả `404`; các đường cũ không còn dùng (xoá cuộc trò chuyện từ máy chủ, giải thích "Vì sao trả lời vậy?", lý do phản hồi mẫu, danh sách ảnh mẫu qua API, lấy điểm/tuỳ biến lịch riêng) cũng đã được dọn bỏ hoặc gộp gọn vào luồng chính.

## Dữ liệu đẩy qua luồng chữ dần và rào bảo mật đầu vào/đầu ra

Trong luồng hỏi đáp chính, máy chủ đẩy tuần tự các sự kiện trạng thái (bước tìm kho, tra cứu, đọc bài, viết chữ), từng mẩu chữ câu trả lời, danh sách nguồn kho/web đã trích dẫn, thẻ nơi kèm ảnh hoặc thẻ chỗ ở, thẻ lịch đã xếp hoặc hộp **Hỏi lại 3 tầng** (khi người dùng xin lịch tự do nhưng thiếu số ngày/sở thích), và tín hiệu kết thúc kèm mã lượt hoặc báo lỗi có cấu trúc.

Về bảo mật và ổn định vận hành:
1. **Tiêu đề bảo mật và chống tải tài nguyên lạ:** lớp bảo vệ của máy chủ ứng dụng tự gắn tiêu đề chống đoán kiểu tệp và khoá quyền camera/micro/vị trí, đồng thời gắn chính sách nguồn tài nguyên riêng cho trang bản đồ **Esri**. Khi triển khai qua cổng web ngoài, cổng web gắn thêm chính sách chống nhúng khung trang và hạn chế thông tin nguồn chuyển trang.
2. **Hai lớp làm sạch nội dung Markdown:** trước khi trình duyệt gắn chữ của model vào giao diện, bộ dựng kiểm tra liên kết và loại bỏ thẻ HTML thô nguy hiểm; bộ lọc tên miền đặt phòng kiểm tra chặt danh sách cho phép (`www.google.com`, đã bỏ `www.booking.com`).
3. **Giới hạn lượt công bằng và bảo vệ RAM:** bộ giới hạn lượt tính trọng số theo loại yêu cầu (hỏi thường `1`, xuất PowerPoint `3`, dựng Sổ tay `10`), **không trừ lượt** khi Sổ tay trả từ bộ nhớ máy chủ `0 USD`, trả tiêu đề hẹn giờ thử lại cùng mã `429` khi vượt ngưỡng, giữ tối đa **`20.000` địa chỉ mạng** trong bảng đếm để tránh phình RAM, giới hạn **`30` lượt tải tệp mỗi ngày**, và khoá tối đa **`2` lượt xuất `.pptx`/`.docx` chạy song song**.
4. **Thống kê chi phí OpenAI theo từng kênh:** nhật ký hệ thống ghi đầy đủ token và chi phí USD cho cả các kênh gọi model gồm **Trợ lý Huế**, **Hỏi bằng ảnh**, **Sổ tay**, cùng với **Hồ sơ** (hiện tắt mặc định) và **Thiết kế slide AI** (mặc định giữ tắt).

## Giới hạn đã biết

- **Giao diện kiểm bằng E2E trình duyệt thật thay cho bộ test đơn vị JS độc lập:** phía máy chủ có **`138` file kiểm thử (`1.499` hàm kiểm**, gồm `1.491` hàm đồng bộ và `8` hàm bất đồng bộ, cộng bài kiểm ranh giới kiến trúc giữ nguyên `1` ngoại lệ tầng và `8` đường import nội bộ trong danh sách nền); phía giao diện được kiểm bằng bộ kiểm cấu trúc tĩnh và các đợt chạy kiểm thử trình duyệt Chromium thật (đạt `17/18` ca toàn bộ luồng chính và `0/5` lỗi tràn màn hình di động ở mốc kiểm tra gần nhất).
- **Một tiến trình giữ trạng thái trong RAM:** cuộc trò chuyện, lịch trình phiên làm việc, bộ nhớ tạm của Sổ tay và bảng đếm lượt nằm trong bộ nhớ của một tiến trình máy chủ; khi khởi động lại máy chủ thì trạng thái phiên sẽ làm mới.
- **Một số chi tiết vận hành phía trước máy chủ:** giới hạn kích thước gói gửi vào (`12 MB` cho ảnh và `64 KB` cho JSON), cấu hình tắt nén cho các đường phát luồng chữ và lớp mật khẩu cửa vào nằm ở cổng web khi đóng gói triển khai (xem bài 36).

<details>
<summary>Nguồn và bảng 26 điểm vào HTTP chính xác (để giữ bài đúng — anh không cần đọc)</summary>

- **Danh sách đầy đủ `26` điểm vào HTTP (đối chiếu từ `backend/api/`):**
  - Trang chủ: `GET /` (`backend/api/app.py`)
  - Sức khoẻ: `GET /health` (`backend/api/health.py`, `QDRANT_PROBE_TTL_S = 10.0`, HTTP `200`/`503`)
  - Cuộc trò chuyện: `POST /api/conversation/new` (`backend/api/routes/chat.py`)
  - Hỏi đáp & Lập lịch: `POST /api/chat` (`routes/chat.py`), `POST /api/chat/stream` (`routes/chat_stream.py`), `POST /api/lich/hoan_tac` và `POST /api/lich/doi_mua` (`routes/undo.py`)
  - Phản hồi & Báo sai: `POST /api/feedback`, `POST /api/bao_sai` (`backend/api/feedback.py`)
  - Hỏi bằng ảnh: `GET /api/anh/ung_vien`, `POST /api/anh/ung_vien` (`backend/api/routes/images.py`)
  - Cổng thông tin & Bản đồ: `GET /api/tinh_nang`, `GET /api/kham_pha`, `GET /api/kham_pha/bai`, `GET /api/thoi_tiet`, `GET /api/lich_mau`, `GET /api/ban_do`, `GET /api/cho_o` (`backend/api/routes/portal.py`)
  - Xuất PowerPoint: `GET /api/lich/pptx`, `POST /api/lich/pptx` (`backend/api/routes/export.py`, đã xoá `.ics`; `slide_designer_cfg.use_llm: false`)
  - Sổ tay chuyến đi: `POST /api/so_tay`, `GET /api/so_tay/docx` (`backend/api/routes/handbook.py`)
  - Hồ sơ theo chủ đề (đã tắt cờ mặc định `ho_so_chu_de: false` từ `08/12/2026`): `GET /api/ho_so/chu_de`, `POST /api/ho_so`, `GET /api/ho_so/docx` (`backend/api/routes/profiles.py`)
  - Theo dõi vận hành: `GET /api/theo_doi` (`backend/api/monitoring.py`)
- **Chính sách tên miền đặt phòng & kiểm tra UI mới:** `backend/api/routes/portal.py` / `frontend/src/ChoO.jsx` (`ALLOWED_BOOKING_HOSTS` chỉ giữ `www.google.com`, bỏ `Booking.com`); `frontend/src/TrangChu.jsx` (`Mùa này ở Huế`, bỏ dải chủ đề và nút đính ảnh hero).
- **Middleware bảo mật & Static `Cache-Control`:** `backend/api/app.py` (`SecurityHeadersMiddleware` gắn `x-content-type-options: nosniff` và `permissions-policy`; `FrontendStaticFiles` gắn `FRONTEND_CSP` / `FRONTEND_CSP_BAN_DO` dùng `TILE_TEMPLATE` từ `backend/core/constants.py`, cùng `Cache-Control: public, max-age=31536000, immutable` cho `/static/assets/*` và `max-age=86400` cho `/static/anh/*`); `Referrer-Policy` và `X-Frame-Options: DENY` gắn ở `deploy/02_dong_goi_va_day_len/docker/Caddyfile`.
- **Xuất file & khoá đồng thời:** `backend/api/concurrency.py` (`EXPORT_SEMAPHORE = PerLoopSemaphore(2)`), `backend/api/routes/export.py`, `backend/api/routes/handbook.py`, `backend/api/routes/profiles.py`.
- **Giới hạn lượt & `MAX_TRACKED_IPS` & `Retry-After`:** `backend/api/rate_limit.py` (`ROUTE_WEIGHTS`, `FILE_DOWNLOAD_PATHS`, `MAX_FILE_DOWNLOADS_PER_DAY = 30`, `MAX_TRACKED_IPS = 20_000`, `_is_zero_cost_cache_hit`).
- **Thống kê 5 nguồn chi phí OpenAI:** `scripts/dem_chat_metrics.py` (`METRIC_PREFIXES`).
- **Giao diện Mẫu 3, chuyển trang tức thì, bộ nhớ & hiệu ứng cuộn:** `frontend/src/App.jsx`, `frontend/src/route.js`, `frontend/src/TrangChu.jsx`, `frontend/src/KhamPha.jsx`, `frontend/src/TrangBanDo.jsx`, `frontend/src/BanDoLich.jsx`, `frontend/src/LenKeHoach.jsx`, `frontend/src/LichV2.jsx`, `frontend/src/ChoO.jsx`, `frontend/src/SoTay.jsx`, `frontend/src/HoSo.jsx`, `frontend/src/duLieuCache.js`, `frontend/src/hieuUng.js`, `frontend/src/hieu_ung.css`, `frontend/src/index.css` (bản đồ Esri: `World_Topo_Map`, `Canvas/World_Dark_Gray_Base`, `Canvas/World_Dark_Gray_Reference`, `attributionControl: false`).
- **Quy mô kiểm thử & ranh giới:** `backend/tests/test_boundaries.py` (`ALLOWED_LAYER_VIOLATIONS = 1`, `ALLOWED_PRIVATE_IMPORTS = 8`) và đếm trên `backend/tests/test_*.py` (`138` file, `1.499` hàm test = `1.491` `def test_` + `8` `async def test_`).

</details>
