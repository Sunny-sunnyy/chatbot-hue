# Bài 5 — Người dùng thấy gì: các trang của ứng dụng

*Cập nhật 11:35, ngày 07/12/2026 · khớp hiện trạng hệ thống (`76` tính năng mở, `9` tắt; cấu hình `47` dòng; kho `269` bài / **`9.540` đoạn**, Khám phá `269/269`; bảng điểm `65` mục / `63` toạ độ lịch / `47` ảnh lịch; bảng lưu trú **`176` cơ sở** gồm `136` khách sạn và `40` homestay; model OpenAI `gpt-6-luna`; giao diện **Mẫu 3** Cố Đô Đêm ↔ Ban Ngày, bản đồ **Esri** `3` lớp `41`/`55`/`166` kéo `1` ngón trên di động, xuất **`.pptx` thuần code `0 đồng` + `.docx` kèm Mã QR & mục Nơi ở gợi ý**, chia sẻ link lịch nén không tài khoản và nút `1` chạm đổi buổi mưa + Hoàn tác) · các mốc trước: Nguồn.*

**Bài trước đã biết:** sản phẩm làm ba loại việc: hỏi đáp có nguồn, việc cần tính, và lên kế hoạch.
**Bài này thêm:** ba loại việc đó nằm ở đâu trên màn hình: một vòng qua bảy trang của giao diện Mẫu 3, một lượt hỏi, một lượt lập lịch; rồi vì sao giao diện thiết kế như vậy, và khi có thứ hỏng thì người dùng thấy gì.

## Ý chính

- Ứng dụng là một **trang web nhiều trang**, không chỉ là một khung chat. Thanh điều hướng có **bảy mục**: *Trang chủ*, *Khám phá*, *Bản đồ*, *Lên kế hoạch*, *Chỗ ở*, *Trợ lý Huế*, *Giới thiệu*, cộng thêm nút **đổi Sáng/Tối** chuyển ngay giữa hai chế độ màu **Cố Đô Đêm** (`#0E1113`) và **Ban Ngày** (`#FAF8F4`). Chuyển giữa các trang diễn ra tức thì (không có độ trễ chuyển cảnh), nhờ bộ nhớ tạm trên trình duyệt và tiêu đề lưu đệm từ máy chủ.
- Ở góc dưới bên phải mọi trang (trừ khi đang ở trang Trợ lý Huế trên máy tính) luôn có nút mở khung **Trợ lý Huế** nổi (`512×595 px` hoặc `512×660 px`) kèm nút **Phóng to / Thu gọn** (`672×602 px` hoặc `672×760 px`) giữ nguyên câu nháp, ảnh đính kèm và thẻ lịch đang mở; trên điện thoại khung nổi mở gọn toàn màn hình, khoá cuộn nền và giữ vòng tiêu điểm phím.
- **Trợ lý Huế** là nơi hỏi đáp có nguồn (tách riêng hai dòng **Nguồn tham khảo** và **Công cụ đã dùng** dưới câu trả lời), gợi ý lưu trú với đúng **3 nút** (*Tìm giá & đặt phòng*, *Booking.com*, *Xem bản đồ*) kèm nút lọc nhanh `0 đồng`, **lập lịch tự do với hỏi lại 3 tầng**, và **hỏi bằng ảnh** hỗ trợ kéo thả, **3 ảnh mẫu** (ảnh đầu là **Ngọ Môn – Kinh thành Huế**), chip gợi ý và giữ lại file ảnh để bấm **Thử lại** khi lỗi.
- **Lên kế hoạch** có biểu mẫu nằm ngang (có lựa chọn **Homestay**), thu gọn khi đã có lịch; khung **chia đôi** đặt lịch bên trái và **bản đồ Esri** bên phải (vẽ đường nét đứt nối các điểm theo thứ tự từng ngày và bấm đồng bộ hai chiều); mỗi buổi có dự báo mưa hiện nút `1` chạm **"Đổi buổi này sang điểm có mái che"** (lọc ngày đóng cửa như thứ Hai) nối thẳng nút **Hoàn tác**; nút **Sao chép link chia sẻ** nén trọn lịch vào đường dẫn không cần tài khoản; xuất **PowerPoint (`.pptx`)** bản thuần code (`~0,25 giây`, `0 đồng`, có **Mã QR** góc bìa), mở **Sổ tay cho chuyến đi** trên **tờ giấy đọc sáng** (có mục **"Nơi ở gợi ý trong lịch"** `0 đồng` ở cuối) và **tải Word (`.docx`, `0 đồng`)** kèm Mã QR và danh mục bài nguồn — đã bỏ hoàn toàn tệp lịch `.ics`, nút in trình duyệt và nút dựng lại khi xong.
- **Khám phá**, **Bản đồ** và **Chỗ ở** mở thẳng kho `269` bài (đủ ảnh `269/269`, nút *"Xem thêm"* căn giữa, bài đọc nằm trên **tờ giấy đọc sáng** kèm tối đa `3` điểm gần đó dưới `15` phút), bản đồ **Esri** `3` lớp hiển thị **`41` điểm + `55` quán + `166` chỗ ở** (gồm đủ **`40/40` homestay**, ẩn dòng ghi nguồn) và trang Chỗ ở lọc đủ `176` cơ sở sạch kèm đúng `3` nút mỗi thẻ.

## Từ dùng trong bài

| Tên trong bài | Tên gốc | Nghĩa |
|---|---|---|
| trình duyệt | **browser** | chương trình trên máy của người dùng để mở trang web (Chrome, Safari…) |
| giao diện | **frontend**, **UI** | phần của ứng dụng chạy trong trình duyệt của người dùng: các trang, nút bấm, ô gõ |
| máy chủ | **backend**, **server** | chương trình chạy trên máy của dự án; nhận yêu cầu từ giao diện, tìm trong kho, gọi model, gửi kết quả về (bài 6) |
| thanh điều hướng | **navigation bar** | hàng bảy mục ở đầu trang để chuyển giữa các trang cùng nút đổi Sáng/Tối |
| bộ màu Cố Đô Đêm / Ban Ngày | **Dark / Light theme** | hai chế độ màu của giao diện Mẫu 3 (`#0E1113` nền tối và `#FAF8F4` nền sáng) |
| tờ giấy đọc sáng | **reading paper** | khung nền giấy sáng dịu (`.reading-paper`) dùng cho ba trang chữ dài: Bài viết Khám phá, Sổ tay chuyến đi, Hồ sơ theo chủ đề |
| thẻ chờ | **loading state** | khung đứng thay câu trả lời trong lúc máy chủ xử lý, hiện trạng thái từng công cụ và bài đã tìm |
| bộ theo dõi khung nhìn | **IntersectionObserver** | cơ chế sẵn của trình duyệt báo lúc một khối đi vào khung nhìn để hiện mượt một lần |
| tính năng đang mở | **feature flag** | một dòng trong cấu hình của máy chủ, ghi một tính năng đang được dùng hay đang tắt |

## Bảy mục trên thanh điều hướng

| Trang / Nút | Người dùng làm gì ở đó |
|---|---|
| **Trang chủ** | Màn đầu giao diện **Mẫu 3**: tiêu đề *"Khám phá Huế theo nhịp của riêng bạn"*, ô hỏi lớn *"Bạn muốn hỏi gì về Huế?"*, câu gợi ý, thời tiết và **4 thẻ lối vào nhanh** (*Xếp lịch trình*, *Chỗ ở Huế*, *Bản đồ Huế*, *Khám phá Huế*). Kéo xuống có thẻ **"Hôm nay ở Huế"** (một bài mới mỗi ngày theo giờ Việt Nam), `6` điểm nổi bật, `5` ô **"Khám phá theo lĩnh vực"**, dải **"Hồ sơ theo chủ đề"** và lối mở nhanh **Lên kế hoạch đi Huế**. Các khối hiện mượt một lần khi cuộn tới; chân trang tự ẩn liên kết Bản đồ nếu tính năng bản đồ đang tắt. |
| **Khám phá** | Chọn một trong năm lĩnh vực, gõ tìm không dấu lẫn có dấu, bấm nút **"Xem thêm"** (căn giữa) để mở thêm bài, đọc bài viết dài trên **tờ giấy đọc sáng** (màn máy tính căn đều hai lề). Cuối bài có nút *"Hỏi trợ lý về điểm này"*, *"Báo thông tin chưa đúng"* và khối **"Gần đây (< 15 phút đi)"** liệt kê tối đa `3` điểm lân cận kèm nút **"Xem trên Bản đồ"**. Phía trên cũng có lối vào **Hồ sơ theo chủ đề** (`20` chủ đề). |
| **Bản đồ** | Dùng nền **Esri** `3` lớp (bản địa hình khi sáng; nền xám tối và nhãn tối khi tối, ẩn dòng ghi nguồn). Hiển thị đồng thời **`41` điểm tham quan + `55` quán ăn/cà phê + `166` chỗ ở** (gồm đủ **`40/40` homestay** có toạ độ chính thức hoặc ước lượng). Hỗ trợ lọc theo loại, chống chồng ghim cùng toạ độ, ô tìm kiếm không dấu lẫn có dấu, bay mượt tới ghim và mở khung nổi gọn có ảnh tự lưu trên máy (không chữ ghi công) kèm nút **"Đọc bài chi tiết"** và **"Mở Google Maps"**. |
| **Lên kế hoạch** | Biểu mẫu nằm ngang chọn số ngày, số người lớn/trẻ em/người lớn tuổi, kiểu đi, sở thích, ngày đi và hạng sao (gồm cả **Homestay**); thu gọn lên trên khi đã có lịch. Khung **chia đôi** đặt thẻ lịch theo buổi bên trái và **bản đồ Esri** bên phải (**vẽ đường nét đứt** nối thứ tự các điểm từng ngày và bấm đồng bộ hai chiều). Dưới lịch có chỗ ở gợi ý (đúng **3 nút**), **Sao chép lịch**, nút chọn `3` bảng màu + tải **PowerPoint (`.pptx`)** (tách nút nhanh và nút AI `<= 30 giây`, ẩn nút AI nếu tắt), và nút mở **Sổ tay cho chuyến đi** (đọc trên tờ giấy sáng và tải **Word `.docx`**, `0 USD`). Không còn nút `.ics` hay `In / Lưu PDF`. |
| **Chỗ ở** | Duyệt đủ **`176` cơ sở lưu trú** (`136` khách sạn + `40` homestay sạch), lọc theo khu vực, hạng sao hoặc nút lọc **"Homestay"** và tìm kiếm tên. Mỗi thẻ cơ sở có đúng **3 nút**: *Tìm giá & đặt phòng*, *Booking.com*, *Xem bản đồ*; không có nút Agoda, Traveloka, mẫu chép hỏi phòng hay giá phòng ảo. |
| **Trợ lý Huế** | Hỏi đáp có nguồn (lời chào tự nhiên theo vai hướng dẫn viên Huế); gợi ý lưu trú kèm thẻ cấu trúc **3 nút** và chip lọc nhanh `0 đồng`; **lập lịch tự do hỏi lại 3 tầng** (thiếu ngày -> cần bổ sung có nút *Xếp nhanh ngay* -> thẻ xác nhận *"Xác nhận thông tin lịch trình"* và giữ nguyên lịch cũ cho tới khi bấm *"Xếp lịch"*); **hỏi bằng ảnh** kéo thả hoặc chọn **3 ảnh mẫu** (ảnh mẫu #1 **Ngọ Môn – Kinh thành Huế**) + chip gợi ý + giữ lại file để bấm **Thử lại** khi lỗi. |
| **Giới thiệu** | Mở đầu *"Về Trợ lý Huế"*, mục *"Trợ lý làm được gì"* (tự ẩn/hiện thẻ **Sổ tay cho chuyến đi** và **Hồ sơ theo chủ đề** theo cấu hình), phần *"Huế qua các thời kỳ"* và hộp gọn *"Lưu ý khi dùng"*. |
| **Nút đổi Sáng/Tối** | Nằm ngay trên thanh điều hướng: đổi tức thì giữa **Cố Đô Đêm** (`#0E1113`) và **Ban Ngày** (`#FAF8F4`), tự chuyển lớp bản đồ Esri sang giao diện sáng hoặc tối tương ứng, trong khi các trang đọc chữ dài vẫn giữ **tờ giấy đọc sáng** dễ đọc. |

## Một lượt hỏi trên trang Trợ lý

Người dùng gõ *"Giá vé tham quan Đại Nội Huế là bao nhiêu?"* rồi gửi. Trên màn hình lần lượt có:

1. **Thẻ chờ**: dòng trạng thái đổi theo từng bước máy chủ báo (*"Đang hiểu câu hỏi…"*, *"Đã tìm trong kho, đang chuẩn bị câu trả lời…"*, cùng tên các công cụ đang chạy như thời tiết, khoảng cách, điểm gần, so sánh điểm đến, gợi ý mưa/nắng hay lưu trú); kèm tên các bài đã tìm thấy để bấm đọc trong lúc chờ.
2. **Câu trả lời.** Với model đang chạy là `gpt-6-luna` của OpenAI, chữ hiện dần ngay khi model viết (trước đây trong giai đoạn đổi tạm sang Claude qua Bedrock, chữ hiện một lần sau khi kiểm xong).
3. **Ảnh minh hoạ**, chỉ hiện khi câu trả lời tập trung vào nơi hoặc món có ảnh được kiểm là đúng.
4. **Hai dòng nguồn dưới câu trả lời**: **Nguồn tham khảo** (những bài đọc trong kho, mỗi bài là một nút bấm để mở đoạn trích gốc và đọc cả bài) và **Công cụ đã dùng** (tên công cụ chạy để lấy dữ liệu, tách riêng khỏi bài kho).
5. **Dòng ghi chú**, nếu có: nhắc kiểm tra lại giờ mở cửa, giá vé hoặc phòng trống trước khi đi.

Trong lúc chờ có nút **Dừng** (bấm sẽ huỷ luồng hiện tại và báo *"Đã dừng trả lời."*).

## Một lượt lập lịch trên trang Lên kế hoạch

Người dùng chọn số ngày, người đi cùng, kiểu đi, sở thích và hạng chỗ ở (có thể chọn **Homestay**) trên biểu mẫu ngang rồi bấm xếp lịch. Sau khoảng `0,2` giây khung lịch đã hiện, tiếp theo model điền câu mô tả cho từng điểm.

Giao diện chia đôi: bên trái là lịch từng ngày (sáng, chiều, tối, kèm gợi ý ăn trưa/tối và chỗ ở **3 nút**), bên phải là **bản đồ Esri** vẽ đường nét đứt nối các điểm theo thứ tự — bấm vào một điểm trong lịch là bản đồ chuyển tới ghim đó và ngược lại.

Nếu muốn sửa bằng lời, người dùng mở **Trợ lý Huế** và nhắn lệnh (ví dụ *"Bỏ Lăng Tự Đức khỏi lịch"*): model trích lệnh ở mức suy luận thấp, chương trình áp và kiểm `25` luật, giữ nguyên buổi trống hoặc hỏi lại bằng nút nếu thiếu thông tin, và sau khi đổi được lịch sẽ hiện nút **"Hoàn tác lần sửa này"** đưa lịch về ngay bản trước đó với `0 đồng`.

## Quyết định và lý do

### 1. Vì sao làm một trang web bảy trang, mà không chỉ làm một khung chat?

- **Đã chọn:** thanh điều hướng `7` trang tách rõ mục đích cùng nút **Trợ lý Huế** nổi ở mọi trang.
- **Vì sao:** chỉ có một khung chat thì người dùng không thấy hết năng lực của hệ thống (đọc bài viết, xem bản đồ đa lớp, lọc 176 cơ sở lưu trú, lập lịch chia đôi màn hình) cho tới khi đoán trúng câu lệnh.
- **Cách khác:** chỉ một khung chat (bản đầu tiên; đã bỏ).
- **Cái giá:** nhiều màn hình phải bảo trì đồng bộ; mỗi trang phải lấy dữ liệu chuẩn từ bảng hoặc API riêng của nó.

### 2. Vì sao việc nào làm ngay trong trình duyệt, việc nào phải gửi về máy chủ?

- **Đã chọn:** trình duyệt làm phần hiển thị, bộ nhớ tạm điều hướng trang, bỏ số `[n]` trong chữ hiển thị, lọc danh sách bài/chỗ ở đã tải và chọn bài *"Hôm nay ở Huế"*; máy chủ làm tìm kho, gọi model, kiểm nguồn, xếp lịch, kiểm giới hạn và xuất `.pptx` / `.docx`.
- **Vì sao:** mã chạy trong trình duyệt có thể bị người dùng chỉnh sửa nên không được tin để giữ luật hay khoá API; còn các thao tác thuần hiển thị chạy ngay ở trình duyệt cho phản hồi tức thì và không tốn tài nguyên máy chủ.
- **Cách khác:** đưa mọi thao tác lọc/tìm nhỏ về máy chủ (chưa thử; sẽ tăng độ trễ không cần thiết).
- **Cái giá:** một số giới hạn như độ dài tối đa `500` ký tự của câu hỏi phải kiểm tra ở cả hai nơi.

### 3. Vì sao khi lỗi giữa chừng hay bấm Dừng, chữ đã hiện bị xoá hết?

- **Đã chọn:** nếu bước kiểm nguồn ở cuối lượt phát hiện sai số nguồn thì rút lại phần chữ đã hiện và báo rõ kèm nút **"Thử lại"**; đứt kết nối giữa chừng hoặc bấm **Dừng** cũng dừng hẳn câu chưa kiểm xong.
- **Vì sao:** bảo vệ luật gốc của đồ án — chữ hiện ra cho người dùng phải đi qua bước kiểm trích dẫn hợp lệ (bài 16).
- **Cách khác:** giữ chữ tới khi kiểm xong mới phát toàn bộ (từng áp dụng trong bốn ngày thử nghiệm Claude; làm người dùng chờ trống quá lâu nên không dùng cho `gpt-6-luna`).
- **Cái giá:** người dùng mất phần chữ đang đọc dở nếu lượt đó vi phạm trích dẫn.

### 4. Vì sao dùng giao diện Mẫu 3 hai chế độ Sáng/Tối cùng tờ giấy đọc sáng và chuyển trang tức thì?

- **Đã chọn:** thống nhất giao diện **Mẫu 3** với hai bảng màu **Cố Đô Đêm** (`#0E1113`) và **Ban Ngày** (`#FAF8F4`), đặt riêng **tờ giấy đọc sáng** cho ba màn hình chữ dài (Bài viết Khám phá, Sổ tay, Hồ sơ), dùng **4 thẻ lối vào nhanh** trên Trang chủ thay cho nét sông và sáu bến cũ, và bỏ chuyển cảnh trễ để đổi trang tức thì kết hợp bộ nhớ tạm trình duyệt.
- **Vì sao:** người dùng cần đọc bài du lịch, sổ tay và bản đồ ở cả ban đêm lẫn ban ngày mà không mỏi mắt (chữ dài trên nền giấy sáng dịu đọc dễ hơn nền đen), đồng thời giao diện 4 thẻ lối vào gọn hơn ở nhiều kích thước màn hình và đổi trang tức thì loại bỏ cảm giác khựng khi chuyển mục.
- **Cách khác:** lớp nhìn *"Dòng sông dẫn đường"* cũ (đã dùng cuối tháng 11; bỏ để tránh rối mắt ở khung nhìn thấp và bỏ bến thừa) và hiệu ứng chuyển cảnh trì hoãn (gây cảm giác chậm khi bấm menu liên tiếp).
- **Cái giá:** phải duy trì đồng bộ hai bảng màu Sáng/Tối (bao gồm tự động chuyển lớp nền bản đồ Esri sáng ↔ tối) và kiểm tra tương phản cho cả hai chế độ.

### 5. Vì sao thẻ "Hôm nay ở Huế" chọn bài theo ngày trong 97 bài?

- **Đã chọn:** trình duyệt tính số ngày theo giờ Việt Nam (`UTC+7`) chia lấy dư cho `97` trong nhóm điểm đến, di tích – di sản và đặc sản có ảnh chắc.
- **Vì sao:** không tốn lời gọi model, cùng ngày mọi người đều thấy một bài, loại quán ăn (tránh trông như quảng cáo) và lễ hội (tránh gây hiểu nhầm hôm nay có lễ hội thật).
- **Cách khác:** vòng xoay `208` bài hoặc `141` bài (đã kiểm rồi thu gọn về `97` bài).
- **Cái giá:** thẻ không phản ánh thời tiết hay sự kiện thật của ngày hôm đó.

## Nếu… thì sao

Sáu tình huống hay gặp của ô chat và thao tác trang; bảng đầy đủ hơn ở nửa để tra.

| Nếu | Hệ thống làm gì | Người dùng thấy gì | Đã có chưa |
|---|---|---|---|
| không nối được tới máy chủ khi gửi câu hỏi | báo lỗi; câu hỏi giữ nguyên trong khung | *"Không kết nối được máy chủ. Vui lòng thử lại."* và nút **"Thử lại"** | đã có |
| đang nhận câu trả lời thì đứt kết nối | xoá phần chữ dở dang | *"Kết nối bị gián đoạn. Vui lòng thử lại."* và nút **"Thử lại"** | đã có |
| bước kiểm nguồn hỏng | rút lại câu trả lời chưa đạt chuẩn trích dẫn | *"Câu trả lời không đáp ứng yêu cầu trích dẫn."* và nút **"Thử lại"** (bài 16) | đã có |
| gửi ảnh hỏi bị lỗi mạng hay lỗi máy chủ | giữ nguyên file ảnh đang chọn, không bắt chọn lại | Thông báo lỗi kèm nút **"Thử lại"** để gửi lại ngay | đã có |
| bấm **Dừng** lúc đang trả lời | cắt luồng, không ghi lượt dở vào lịch sử | *"Đã dừng trả lời."* và nút **"Hỏi lại"** | đã có |
| tải lại trang (F5) trong Sổ tay hoặc mở lại Hồ sơ | đọc từ bộ nhớ JSON trên máy chủ (cùng phiên làm việc với Sổ tay) | Phát lại ngay nội dung đầy đủ với **`0 đồng`**, không trừ lượt dùng | đã có |

## Dễ nhầm

- **"Đây chỉ là một khung chatbot."** Chatbot chỉ là một trong bảy mục. Khám phá, Bản đồ, Chỗ ở và Lên kế hoạch đều dùng trực tiếp mà không cần gõ câu hỏi nào.
- **"Số [1], [2] hiện ngay trong đoạn văn trả lời."** Không. Số `[n]` được dùng ở máy chủ để kiểm chứng; trên màn hình hiển thị tách thành **Nguồn tham khảo** và **Công cụ đã dùng**.
- **"Trang Bản đồ chỉ hiển thị 45 điểm du lịch."** Sai với bản hiện tại: trang Bản đồ hiện hiển thị **`41` điểm tham quan + `55` quán ăn/cà phê + `166` chỗ ở** (gồm đủ **`40/40` homestay**) trên nền Esri `3` lớp.

## Câu hỏi tự kiểm

Thử trả lời bằng lời của mình trước khi bấm mở đáp án.

<details>
<summary>1. Vì sao ứng dụng có bảy mục trên thanh điều hướng, không chỉ một khung chat?</summary>

Chỉ có khung chat thì người dùng không biết hệ thống đọc được `269` bài, xem được bản đồ đa lớp `41/55/166`, lọc được `176` chỗ ở hay xếp được lịch nhiều ngày chia đôi màn hình.

</details>

<details>
<summary>2. Vì sao các trang Bài viết, Sổ tay và Hồ sơ giữ nền tờ giấy đọc sáng ngay cả ở chế độ Cố Đô Đêm?</summary>

Trang đọc nội dung dài nhiều chữ (bài nghiên cứu, sổ tay hành trình, hồ sơ chủ đề) đọc trên nền giấy sáng dịu đỡ mỏi mắt hơn nền đen toàn trang, trong khi các màn hình điều hướng xung quanh vẫn đồng bộ màu tối.

</details>

<details>
<summary>3. Khi hỏi bằng ảnh gặp lỗi, người dùng có phải chọn lại ảnh từ đầu không?</summary>

Không. Giao diện giữ lại file ảnh đã chọn cùng nút **"Thử lại"** (bên cạnh `3` ảnh mẫu có sẵn với ảnh #1 là Ngọ Môn – Kinh thành Huế và các chip gợi ý hỏi).

</details>

<details>
<summary>4. Vì sao luật "câu hỏi dài nhất 500 ký tự" phải đặt ở cả trình duyệt lẫn máy chủ?</summary>

Trình duyệt chặn để người dùng thấy báo ngay, nhưng mã chạy trên trình duyệt có thể bị sửa đổi nên máy chủ luôn phải kiểm lại.

</details>

## Cấu hình đang chạy

| Mục | Giá trị | Dùng để làm gì, vì sao là giá trị này | Đã thử giá trị khác chưa |
|---|---|---|---|
| Công nghệ giao diện | React + Vite đóng gói tĩnh, do máy chủ Python phục vụ trực tiếp kèm tiêu đề `Cache-Control` | Không cần máy chủ frontend riêng; tệp tài nguyên tĩnh lưu đệm dài hạn | đã cân React vs JS thuần và thư viện linh kiện sẵn |
| Bảng màu & tờ giấy đọc | **Mẫu 3**: Cố Đô Đêm (`#0E1113`) ↔ Ban Ngày (`#FAF8F4`) + tờ giấy đọc sáng | Đọc chữ dài thoải mái ở cả hai chế độ, dễ đổi nút Sáng/Tối trên thanh điều hướng | thay cho giao diện sông/bến cũ |
| Chuyển trang | Định tuyến tức thì (bỏ độ trễ chuyển cảnh) + bộ nhớ tạm trình duyệt cho bản đồ, chỗ ở, tối đa `40` bài đọc gần nhất | Loại bỏ cảm giác khựng khi chuyển qua lại giữa các trang | trước đây có hiệu ứng chuyển cảnh trì hoãn |
| Bản đồ | Leaflet + nền **Esri** `3` lớp (`World_Topo_Map` sáng; `World_Dark_Gray_Base` + `World_Dark_Gray_Reference` tối), tắt dòng ghi nguồn | Không cần khoá API, khớp hai chế độ Sáng/Tối và trình bày gọn theo xác nhận chủ dự án | trước dùng một lớp sáng OpenStreetMap |
| Dữ liệu Bản đồ toàn trang | **`41` điểm + `55` quán + `166` chỗ ở** (gồm đủ **`40/40` homestay** có toạ độ chính thức hoặc ước lượng) | Người dùng lọc và tra cứu đồng bộ trên một bản đồ | trước đây chỉ có điểm tham quan lẻ |
| Chỗ ở & Thẻ lưu trú | **`176` cơ sở** (`136` khách sạn + `40` homestay); mỗi thẻ đúng **3 nút** (*Tìm giá & đặt phòng*, *Booking.com*, *Xem bản đồ*) | Gọn, sạch, chỉ cho phép tên miền `www.booking.com` và `www.google.com`, không bịa giá | đã bỏ Agoda, Traveloka và mẫu chép hỏi phòng |
| Biểu mẫu Lên kế hoạch | Biểu mẫu nằm ngang (thu gọn khi có lịch) + **Homestay** + khung chia đôi kèm bản đồ vẽ đường nét đứt 2 chiều | Đủ chỗ cho cả lịch chi tiết và bản đồ tương tác cùng lúc | trước đây là cột dọc cố định |
| Xuất tài liệu & Lịch | **PowerPoint (`.pptx`)** (nhanh `0đ` + AI `low` hạn `30s`) và **Sổ tay / Hồ sơ Word (`.docx`, `0 USD`)** | Đáp ứng đủ nhu cầu trình chiếu và in ấn văn bản chuẩn | đã bỏ tệp `.ics`, `In / Lưu PDF` và nút `Dựng lại` khi xong |
| Hỏi bằng ảnh | Kéo thả / chọn ảnh + **3 ảnh mẫu** (ảnh #1 **Ngọ Môn – Kinh thành Huế**) + chip gợi ý + giữ file bấm **Thử lại** | Dễ thử nhanh ngay cả khi chưa có ảnh sẵn và phục hồi mượt khi lỗi mạng | trước đây chỉ có nút chọn file và từng có thẻ đoán/chọn tên |
| Hiệu ứng cuộn trang | Kết hợp CSS cuộn mượt (`animation-timeline: scroll(root)`) với bộ theo dõi khung nhìn (`IntersectionObserver`, chạy 1 lần, tôn trọng chế độ giảm chuyển động) | Mượt trên trình duyệt hỗ trợ và vẫn gọn ổn định trên trình duyệt cũ hơn | — |

## Thử trong 2 phút

Bật hệ thống bằng lệnh chuẩn rồi mở trang web trên trình duyệt:

1. **Thanh điều hướng 7 mục & nút Sáng/Tối:** thử bấm nút Sáng/Tối để thấy giao diện **Mẫu 3** chuyển mượt giữa Cố Đô Đêm và Ban Ngày; xem **4 thẻ lối vào nhanh** ở Trang chủ và bấm thử qua lại *Khám phá* → *Chỗ ở* → *Trang chủ* để thấy chuyển trang tức thì.
2. **Trang Khám phá & Tờ giấy đọc sáng:** vào *Khám phá*, kéo xuống thấy nút *"Xem thêm"* căn giữa; mở một bài viết thấy chữ nằm trên **tờ giấy đọc sáng** và cuối bài có danh sách *"Gần đây (< 15 phút đi)"*.
3. **Trang Bản đồ Esri 3 lớp:** vào *Bản đồ*, xác nhận nền bản đồ **Esri** tự đổi theo chế độ Sáng/Tối và không có dòng ghi nguồn; gõ `dai noi` tìm ghim và bật tắt các lớp `41` điểm / `55` quán / `166` chỗ ở.
4. **Trang Chỗ ở & 3 nút:** vào *Chỗ ở*, lọc **Homestay** để thấy `40` cơ sở sạch kèm đúng **3 nút** đặt phòng / bản đồ trên mỗi thẻ.
5. **Lên kế hoạch & Sổ tay `.docx`:** vào *Lên kế hoạch*, chọn **Homestay** hoặc bấm ví dụ để thấy khung chia đôi với bản đồ vẽ đường nét đứt đồng bộ hai chiều; thử mở **Sổ tay cho chuyến đi**, tải **Word (`.docx`)** (`0 đồng`) và nhấn F5 tải lại để kiểm tra bộ nhớ máy chủ.
6. **Hỏi bằng ảnh:** vào *Trợ lý Huế*, bấm chọn ảnh mẫu #1 (**Ngọ Môn – Kinh thành Huế**) và bấm một chip gợi ý câu hỏi để nhận câu trả lời tự nhiên kèm nguồn.

## Đã so

**Hình thức và độ xô lệch giao diện.** Khi thiết kế và tinh chỉnh giao diện qua các đợt kiểm bằng trình duyệt tự động trên khung nhìn máy tính (`1440`/`1536 px`) và điện thoại (`390 px`), độ tương phản chữ/nền đạt chuẩn tiếp cận (`>= 4,5:1`) và độ xô lệch khi tải danh sách giữ ở mức tối thiểu (`<= 0,045` dưới ngưỡng `0,1`).

**Thẻ "Hôm nay ở Huế": ba vòng lọc danh sách bài.**

| Vòng xoay | Số bài | Giữ / bỏ, vì sao |
|---|---|---|
| Mọi nhóm có ảnh chắc | 208 | Bỏ: có 48 bài quán ăn và 19 bài quán cà phê dễ trông như quảng cáo |
| Bỏ quán ăn, quán cà phê | 141 | Bỏ: còn 33 bài lễ hội và 11 bài biểu diễn dễ gây hiểu nhầm hôm nay có lễ hội đó |
| Điểm đến (`40`), di tích (`38`), đặc sản (`19`) | 97 | **Giữ** |

**Giới hạn của các phép đo giao diện:** hiện chưa có bộ kiểm thử tự động phía JavaScript cho các linh kiện giao diện (bài 38); kiểm chứng màn hình dựa trên kiểm tra tĩnh, kiểm chứng từ phía API (`127` file test máy chủ) và các lượt kiểm tra bằng trình duyệt thật.

## Quyết định nhỏ hơn

- **Vì sao giao diện hỏi máy chủ danh sách tính năng đang mở khi tải trang?** Để bật/tắt một chức năng chỉ cần sửa cấu hình máy chủ rồi khởi động lại mà không cần đóng gói lại toàn bộ phần giao diện.
- **Vì sao không hiện số `[1], [2]` ngay trong câu trả lời?** Chủ dự án chọn tách sạch câu trả lời cho dễ đọc và đưa toàn bộ bài đã trích xuống phần **Nguồn tham khảo**, đồng thời tách tên công cụ ra dòng **Công cụ đã dùng**; việc kiểm trích dẫn vẫn chạy đầy đủ ở máy chủ.
- **Vì sao tải lại trang hoàn toàn ở Trang chủ/Trợ lý lại bắt đầu cuộc trò chuyện mới (nhưng Sổ tay/Hồ sơ vẫn giữ)?** Để tránh câu hỏi đầu của phiên mới bị model hiểu nhầm là câu nối tiếp của cuộc trò chuyện cũ `30` phút trước; trong khi Sổ tay và Hồ sơ lưu sẵn bản dựng JSON trên máy chủ để tải lại hay mở lại trong phiên không tốn lại chi phí model.

## Mọi tình huống hỏng của bài này

| Nếu | Hệ thống làm gì | Người dùng thấy gì | Đã có chưa |
|---|---|---|---|
| không hỏi được máy chủ danh sách tính năng khi tải trang | mặc định coi các mục phụ là đang tắt | Ẩn bớt các lối phụ thuộc cờ tắt | đã có |
| không tải được danh sách bài ở Khám phá | hiện nút tải lại ngay tại trang | Thông báo lỗi kèm nút tải lại danh sách | đã có |
| không lấy được dữ liệu thời tiết ở Trang chủ | ẩn khối thời tiết thay vì bịa số | Khối thời tiết tự ẩn gọn | đã có |
| model viết câu sai luật trích dẫn | rút chữ đã phát | *"Câu trả lời không đáp ứng yêu cầu trích dẫn."* + nút **"Thử lại"** | đã có |
| bấm xuất trên thẻ lịch cũ sau khi đã sửa lịch | từ chối từ máy chủ (`409`) và ẩn nút ở thẻ cũ | Nhãn lịch cũ; thao tác ở thẻ lịch mới nhất | đã có |
| có mục lỗi trong Sổ tay hoặc Hồ sơ | đánh dấu riêng từng mục lỗi | Nhãn **"Mục chưa ghi được"** kèm nút **"Thử lại"** | đã có |

## Giới hạn đã biết

- **Chưa có bộ test runner JavaScript tự động ở frontend:** kiểm thử tự động chính (`127` file / `1.396` hàm) nằm ở máy chủ Python; giao diện kiểm bằng cấu trúc tĩnh và trình duyệt.
- **40 homestay mới chưa có ảnh riêng** nên hiện khung nền gọn thay thế và `10/176` cơ sở lưu trú chưa có toạ độ chính thức/ước lượng nên bản đồ hiển thị `166/176` cơ sở.
- **Hai điểm trong bảng hoạt động lịch chưa có toạ độ trên bản đồ lịch** (Không gian lưu niệm Lê Bá Đảng và AEON Mall, còn `63/65` điểm).
- **Lịch và lịch sử trò chuyện giữ trong bộ nhớ máy chủ:** nếu máy chủ khởi động lại giữa cuộc thì mất lịch đang mở trong phiên; riêng Sổ tay và Hồ sơ trong cùng phiên còn máy chủ giữ bản đệm JSON.

## Chi tiết để tra

- **Bản đồ:** nền sáng dùng `World_Topo_Map`, nền tối dùng hai lớp `World_Dark_Gray_Base` + `World_Dark_Gray_Reference` của Esri; tắt dòng ghi nguồn theo xác nhận của chủ dự án (`29/11/2026`).
- **Tờ giấy đọc sáng:** kích hoạt thống nhất cho `Bai` (Khám phá), `SoTay` (Sổ tay chuyến đi) và `HoSoChuDe` (Hồ sơ theo chủ đề) trên cả hai chế độ màu.
- **Khung Trợ lý nổi:** máy tính `512×595 px` / `512×660 px`, phóng to `672×602 px` / `672×760 px`; điện thoại giữ một chế độ toàn màn hình.
- **Hỏi bằng ảnh:** `3` ảnh mẫu có sẵn gồm ảnh #1 *Ngọ Môn – Kinh thành Huế*, *Bún bò Huế* và *Lăng Khải Định*, kèm `4` chip gợi ý hỏi nhanh.

**Bài sau (bài 6):** phía sau bảy trang này là những khối nào, model OpenAI `gpt-6-luna` chạy qua luồng nào, và kiến trúc `5` tầng tổ chức ra sao.

<details>
<summary>Nguồn (để giữ bài đúng — anh không cần đọc)</summary>

- **Thanh điều hướng 7 mục + Sáng/Tối, định tuyến tức thì & khung nổi:** `frontend/src/App.jsx` (`theme-toggle`, không `<ViewTransition>`), `frontend/src/route.js`, `frontend/src/duLieuCache.js` (`MAX_BAI_CACHE = 40`), `frontend/src/index.css`.
- **Trang chủ Mẫu 3 & 4 thẻ lối vào nhanh:** `frontend/src/TrangChu.jsx` (`quick-doors`, `"Khám phá Huế theo nhịp của riêng bạn"`, `LINH_VUC`, `ThoiTiet`, `{homNay}`, `{dai}`), `frontend/src/homNay.js`, `frontend/src/tc.css`.
- **Khám phá, tờ giấy đọc sáng & điểm gần đó:** `frontend/src/KhamPha.jsx` (nút `"Xem thêm"`, `.reading-paper`, `"Gần đây (< 15 phút đi)"`), `backend/api/routes/portal.py` (`_nearby_points_for_article`).
- **Bản đồ Esri 3 lớp & đường nối lịch:** `backend/core/constants.py` (`TILE_TEMPLATE`, `TILE_DARK_BASE_TEMPLATE`, `TILE_DARK_REF_TEMPLATE`), `backend/api/routes/portal.py` (`MAP_CONFIG`, `build_map_points`, `build_map_restaurants`, `build_map_lodging`), `frontend/src/nguonBanDo.js`, `frontend/src/TrangBanDo.jsx`, `frontend/src/BanDoLich.jsx` (`attributionControl: false`, `L.polyline`, đồng bộ 2 chiều).
- **Chỗ ở 3 nút & Lên kế hoạch / Xuất:** `frontend/src/ChoO.jsx`, `frontend/src/TheKhachSan.jsx` (`ALLOWED_BOOKING_HOSTS`, `3` nút), `frontend/src/LenKeHoach.jsx` (form ngang, `Homestay`, Split-View), `frontend/src/LichV2.jsx` (`XuatLich`, `Tải PowerPoint nhanh`, `Tải PowerPoint (.pptx)`, `Mở Sổ tay (.docx)`, không `.ics` / `In / Lưu PDF`), `backend/api/routes/export.py`.
- **Trợ lý, Hỏi ảnh, Lập lịch tự do, Sổ tay & Hồ sơ:** `frontend/src/chat.jsx` (`LapLichTuDoCard`, `ChatKhachSan`), `frontend/src/HoiBangAnh.jsx` (`ANH_MAU_HUYEN`, `GOI_Y_ANH`, kéo thả, giữ file khi lỗi), `frontend/src/SoTay.jsx` (`.reading-paper`, `Tải Word (.docx)`, `"Mục chưa ghi được:"`), `frontend/src/HoSo.jsx` (`.reading-paper`, `Tải Word (.docx)`, `"Thử lại"`), `frontend/src/GioiThieu.jsx`, `frontend/src/hieuUng.js`, `frontend/src/hieu_ung.css`.
- **Đối chiếu rà giáo trình:** `session_prompt/HIEN_TRANG.md`, `data/danh_gia_carbon_2026-12-03/nhap_06_verifier_thesis.md`.

</details>
