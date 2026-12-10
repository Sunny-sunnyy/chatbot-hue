# Bài 5 — Người dùng thấy gì: các trang của ứng dụng

*Cập nhật 10:05, ngày 10/12/2026 · khớp hiện trạng hệ thống (`75` tính năng mở, `10` tắt, kèm tắt gọi mô hình ở thiết kế slide mặc định; cấu hình `47` dòng; kho `269` bài / **`9.540` đoạn**, Khám phá `269/269`; bảng điểm `65` mục / `63` toạ độ lịch / `47` ảnh lịch; bảng lưu trú **`176` cơ sở** gồm `136` khách sạn và `40` homestay; model OpenAI `gpt-6-luna`; **`138` file test / `1.499` hàm kiểm**; giao diện **Mẫu 3** Cố Đô Đêm ↔ Ban Ngày, Trang chủ **Mùa này ở Huế** theo `4` mùa, gỡ **Hồ sơ theo chủ đề**, lập lịch **`1–7` ngày** với biểu mẫu `7` ô, thẻ chỗ ở **`2` nút** *Tìm giá* & *Xem bản đồ*, tra web ngầm ẩn câu từ chối tạm, bản đồ **Esri** `3` lớp `41`/`55`/`166` kéo `1` ngón trên di động, xuất **`.pptx` thuần code `0 đồng` + `.docx` kèm Mã QR & mục Nơi ở gợi ý**, chia sẻ link lịch nén không tài khoản và nút `1` chạm đổi buổi mưa + Hoàn tác) · các mốc trước: Nguồn.*

**Bài trước đã biết:** sản phẩm làm ba loại việc: hỏi đáp có nguồn, việc cần tính, và lên kế hoạch.
**Bài này thêm:** ba loại việc đó nằm ở đâu trên màn hình: một vòng qua bảy trang của giao diện Mẫu 3, một lượt hỏi, một lượt lập lịch; rồi vì sao giao diện thiết kế như vậy, và khi có thứ hỏng thì người dùng thấy gì.

## Ý chính

- Ứng dụng là một **trang web nhiều trang**, không chỉ là một khung chat. Thanh điều hướng có **bảy mục**: *Trang chủ*, *Khám phá*, *Bản đồ*, *Lên kế hoạch*, *Chỗ ở*, *Trợ lý Huế*, *Giới thiệu*, cộng thêm nút **đổi Sáng/Tối** chuyển ngay giữa hai chế độ màu **Cố Đô Đêm** (`#0E1113`) và **Ban Ngày** (`#FAF8F4`). Chuyển giữa các trang diễn ra tức thì (không có độ trễ chuyển cảnh), nhờ bộ nhớ tạm trên trình duyệt và tiêu đề lưu đệm từ máy chủ.
- Ở góc dưới bên phải mọi trang (trừ khi đang ở trang Trợ lý Huế trên máy tính) luôn có nút mở khung **Trợ lý Huế** nổi (`512×595 px` hoặc `512×660 px`) kèm nút **Phóng to / Thu gọn** (`672×602 px` hoặc `672×760 px`) giữ nguyên câu nháp, ảnh đính kèm và thẻ lịch đang mở; trên điện thoại khung nổi mở gọn toàn màn hình, khoá cuộn nền và giữ vòng tiêu điểm phím.
- **Trợ lý Huế** là nơi hỏi đáp có nguồn (tách riêng hai dòng **Nguồn tham khảo** và **Công cụ đã dùng** không kèm số đếm thừa dưới câu trả lời, đưa nút **Sao chép** xuống ngay chân bong bóng), tra web ngầm mượt mà (ẩn câu từ chối kho tạm để hiện `3` chấm chờ rồi mới trình bày nguồn web rõ ràng), gợi ý lưu trú với đúng **2 nút** (*Tìm giá*, *Xem bản đồ*) kèm nút lọc nhanh `0 đồng`, **nhớ `5` lượt** hội thoại nối tiếp, **lập lịch tự do với hỏi lại `3` tầng**, và **hỏi bằng ảnh** hỗ trợ kéo thả, **3 ảnh mẫu** (ảnh đầu là **Ngọ Môn – Kinh thành Huế**), chip gợi ý và giữ lại file ảnh để bấm **Thử lại** khi lỗi (đồng thời chặn gửi nhầm chữ thuần trên thẻ báo lỗi ảnh).
- **Lên kế hoạch** có biểu mẫu nằm ngang **`1–7` ngày** với **`7` ô chọn gọn** (có lựa chọn **Homestay** và chọn tự do tới **`5` sở thích**), thu gọn khi đã có lịch; khung **chia đôi** đặt lịch bên trái và **bản đồ Esri** bên phải (vẽ đường nét đứt nối các điểm theo thứ tự từng ngày và bấm đồng bộ hai chiều); mỗi buổi có dự báo mưa (`>= 60%`) hiện nút `1` chạm **"Đổi buổi này sang điểm có mái che"** (lọc ngày đóng cửa như thứ Hai) nối thẳng nút **Hoàn tác**; nút **Sao chép link chia sẻ** nén trọn lịch vào đường dẫn không cần tài khoản; xuất **PowerPoint (`.pptx`)** bản thuần code (`~0,25 giây`, `0 đồng`, có **Mã QR** góc bìa), mở **Sổ tay cho chuyến đi** trên **tờ giấy đọc sáng** (có mục **"Nơi ở gợi ý trong lịch"** `0 đồng` ở cuối kèm tên khu vực tiếng Việt) và **tải Word (`.docx`, `0 đồng`)** kèm Mã QR và danh mục bài nguồn — đã bỏ hoàn toàn tệp lịch `.ics`, nút in trình duyệt và nút dựng lại khi xong.
- **Khám phá**, **Bản đồ** và **Chỗ ở** mở thẳng kho `269` bài (đủ ảnh `269/269`, thanh tìm kiếm quét cả tiêu đề lẫn tóm tắt, mô tả, chủ đề và từ khoá, nút *"Xem thêm"* căn giữa, bài đọc nằm trên **tờ giấy đọc sáng** kèm tối đa `3` điểm gần đó dưới `15` phút), bản đồ **Esri** `3` lớp hiển thị **`41` điểm + `55` quán + `166` chỗ ở** (gồm đủ **`40/40` homestay**, ưu tiên điểm có ảnh thật và dùng ảnh đại diện nhóm cho điểm chưa có ảnh riêng, ẩn dòng ghi nguồn) và trang Chỗ ở lọc đủ `176` cơ sở sạch kèm đúng **`2` nút** mỗi thẻ (bỏ hẳn `Booking.com` và cụm `"& đặt phòng"`). **Hồ sơ theo chủ đề** đã được gỡ hoàn toàn khỏi ứng dụng từ ngày `08/12/2026`.

## Từ dùng trong bài

| Tên trong bài | Tên gốc | Nghĩa |
|---|---|---|
| trình duyệt | **browser** | chương trình trên máy của người dùng để mở trang web (Chrome, Safari…) |
| giao diện | **frontend**, **UI** | phần của ứng dụng chạy trong trình duyệt của người dùng: các trang, nút bấm, ô gõ |
| máy chủ | **backend**, **server** | chương trình chạy trên máy của dự án; nhận yêu cầu từ giao diện, tìm trong kho, gọi model, gửi kết quả về (bài 6) |
| thanh điều hướng | **navigation bar** | hàng bảy mục ở đầu trang để chuyển giữa các trang cùng nút đổi Sáng/Tối |
| bộ màu Cố Đô Đêm / Ban Ngày | **Dark / Light theme** | hai chế độ màu của giao diện Mẫu 3 (`#0E1113` nền tối và `#FAF8F4` nền sáng) |
| tờ giấy đọc sáng | **reading paper** | khung nền giấy sáng dịu (`.reading-paper`) dùng cho các trang chữ dài đang hoạt động: Bài viết Khám phá và Sổ tay chuyến đi |
| thẻ chờ | **loading state** | khung đứng thay câu trả lời trong lúc máy chủ xử lý (hiển thị `3` chấm nhảy mượt khi đang tra web ngầm, sau `4` giây hiện *"Đang tổng hợp thông tin…"*), cùng trạng thái công cụ và bài đã tìm |
| bộ theo dõi khung nhìn | **IntersectionObserver** | cơ chế sẵn của trình duyệt báo lúc một khối đi vào khung nhìn để hiện mượt một lần |
| tính năng đang mở | **feature flag** | một dòng trong cấu hình của máy chủ, ghi một tính năng đang được dùng hay đang tắt |

## Bảy mục trên thanh điều hướng

| Trang / Nút | Người dùng làm gì ở đó |
|---|---|
| **Trang chủ** | Màn đầu giao diện **Mẫu 3**: tiêu đề *"Khám phá Huế theo nhịp của riêng bạn"*, ô hỏi lớn *"Bạn muốn hỏi gì về Huế?"* (đã bỏ nút đính kèm ảnh ngay đầu trang), câu gợi ý, thời tiết (hiện biểu tượng mưa khi xác suất `>= 60%`) và **4 thẻ lối vào nhanh** (*Xếp lịch trình*, *Chỗ ở Huế*, *Bản đồ Huế*, *Khám phá Huế*). Kéo xuống có khối **"Mùa này ở Huế"** tự chọn nội dung theo `4` mùa thực tế theo tháng Việt Nam (thay cho mục *"Hôm nay ở Huế"* cũ), `6` điểm nổi bật, `5` ô **"Khám phá theo lĩnh vực"** và lối mở nhanh **Lên kế hoạch đi Huế** (không còn dải *Hồ sơ theo chủ đề*). Các khối hiện mượt một lần khi cuộn tới; chân trang tự ẩn liên kết Bản đồ nếu tính năng bản đồ đang tắt. |
| **Khám phá** | Chọn một trong năm lĩnh vực, gõ tìm không dấu lẫn có dấu (tìm trên cả **tên bài, tóm tắt, mô tả, chủ đề và thẻ từ khoá**), bấm nút **"Xem thêm"** (căn giữa) để mở thêm bài, đọc bài viết dài trên **tờ giấy đọc sáng** (màn máy tính căn đều hai lề), với dải ảnh đầu trang đồng bộ kích thước cùng Trang chủ và chữ tiêu đề đọc rõ cả ở chế độ Ban Ngày. Cuối bài có nút *"Hỏi trợ lý về điểm này"*, *"Báo thông tin chưa đúng"* và khối **"Gần đây (< 15 phút đi)"** liệt kê tối đa `3` điểm lân cận kèm nút **"Xem trên Bản đồ"**. Đã gỡ lối vào *Hồ sơ theo chủ đề*. |
| **Bản đồ** | Dùng nền **Esri** `3` lớp (bản địa hình khi sáng; nền xám tối và nhãn tối khi tối, ẩn dòng ghi nguồn). Hiển thị đồng thời **`41` điểm tham quan + `55` quán ăn/cà phê + `166` chỗ ở** (gồm đủ **`40/40` homestay** có toạ độ chính thức hoặc ước lượng). Hỗ trợ lọc theo loại, chống chồng ghim cùng toạ độ, ô tìm kiếm không dấu lẫn có dấu, bay mượt tới ghim, đẩy điểm có ảnh thật lên trước và dùng ảnh đại diện nhóm thay khung trống; mở khung nổi gọn kèm nút **"Đọc bài chi tiết"** / **"Mở Google Maps"** (hoặc `2` nút *Tìm giá* / *Xem bản đồ* với chỗ ở). |
| **Lên kế hoạch** | Biểu mẫu nằm ngang chọn **`1–7` ngày** với **`7` ô gọn** (số người lớn, số trẻ em, số ngày, ngày đi, kiểu đi, chọn tự do tối đa `5` sở thích trong `4` nhóm hiển thị chính, hạng sao gồm cả **Homestay**; ẩn ô người lớn tuổi trên biểu mẫu web chính), thu gọn lên trên khi đã có lịch. Khung **chia đôi** đặt thẻ lịch theo buổi bên trái và **bản đồ Esri** bên phải (**vẽ đường nét đứt** nối thứ tự các điểm từng ngày và bấm đồng bộ hai chiều). Dưới lịch có chỗ ở gợi ý (đúng **`2` nút** *Tìm giá* và *Xem bản đồ*), **Sao chép lịch**, nút chọn `3` bảng màu + tải **PowerPoint (`.pptx`)** (nút tải nhanh; nút AI ẩn khi tắt mặc định), và nút mở **Sổ tay cho chuyến đi** (đọc trên tờ giấy sáng và tải **Word `.docx`**, `0 đồng`). Không còn nút `.ics` hay `In / Lưu PDF`. |
| **Chỗ ở** | Duyệt đủ **`176` cơ sở lưu trú** (`136` khách sạn + `40` homestay sạch), lọc theo khu vực, hạng sao hoặc nút lọc **"Homestay"** và tìm kiếm tên. Mỗi thẻ cơ sở có đúng **`2` nút**: *Tìm giá* và *Xem bản đồ* (đã bỏ hoàn toàn nút *Booking.com*, chữ *"& đặt phòng"*, các sàn cũ hay giá phòng ảo). |
| **Trợ lý Huế** | Tiêu đề *"Hỏi đáp văn hoá, ẩm thực & lên lịch trình Huế"*, ô gõ *"Bạn muốn hỏi gì về Huế?"*, cột trái gọn gàng đưa `4` dòng *"Trợ lý làm được gì"* lên đầu (bỏ khẩu hiệu thừa và hộp nhắc thông tin cũ); khung chat trống hiện thẻ chào + chip gợi ý; giữ thanh nhập bám đáy ổn định trên di động (`0/5` tràn ngang). Khi tra web ngầm sẽ ẩn câu từ chối kho tạm để hiện `3` chấm chờ rồi mới trình bày nguồn web rõ ràng (bỏ tiêu đề *"Tham khảo thêm từ web"* và *"Bạn có thể thử:"*); giữ nút **Sao chép** ở chân bong bóng; gợi ý lưu trú kèm thẻ cấu trúc **`2` nút** và chip lọc nhanh `0 đồng`; **nhớ `5` lượt** hội thoại; **lập lịch tự do hỏi lại `3` tầng** (thiếu ngày -> cần bổ sung có nút *Xếp nhanh ngay* -> thẻ xác nhận *"Xác nhận thông tin lịch trình"* và giữ nguyên lịch cũ cho tới khi bấm *"Xếp lịch"*); **hỏi bằng ảnh** kéo thả hoặc chọn **`3` ảnh mẫu** (ảnh mẫu #1 **Ngọ Môn – Kinh thành Huế**) + chip gợi ý + giữ lại file để bấm **Thử lại** khi lỗi (đã bỏ khay *"Thử nhanh hỏi bằng ảnh"* cũ). |
| **Giới thiệu** | Mở đầu *"Về Trợ lý Huế"*, mục *"Trợ lý làm được gì"* (tự ẩn/hiện thẻ **Sổ tay cho chuyến đi** theo cấu hình; đã gỡ thẻ *Hồ sơ theo chủ đề*), phần *"Huế qua các thời kỳ"* và hộp gọn *"Lưu ý khi dùng"*. |
| **Nút đổi Sáng/Tối** | Nằm ngay trên thanh điều hướng: đổi tức thì giữa **Cố Đô Đêm** (`#0E1113`) và **Ban Ngày** (`#FAF8F4`), tự chuyển lớp bản đồ Esri sang giao diện sáng hoặc tối tương ứng, trong khi các trang đọc chữ dài vẫn giữ **tờ giấy đọc sáng** dễ đọc. |

## Một lượt hỏi trên trang Trợ lý

Người dùng gõ *"Giá vé tham quan Đại Nội Huế là bao nhiêu?"* rồi gửi. Trên màn hình lần lượt có:

1. **Thẻ chờ**: dòng trạng thái đổi theo từng bước máy chủ báo (*"Đang hiểu câu hỏi…"*, *"Đã tìm trong kho, đang chuẩn bị câu trả lời…"*, cùng tên các công cụ đang chạy); nếu kho thiếu dữ liệu và máy chủ chuyển sang tra web ngầm, câu từ chối kho tạm được ẩn đi để hiện `3` chấm chờ mượt (sau `4` giây đổi thành *"Đang tổng hợp thông tin…"*), giúp màn hình không nhấp nháy dòng chữ báo lỗi rồi tự biến mất.
2. **Câu trả lời.** Với model đang chạy là `gpt-6-luna` của OpenAI, chữ hiện dần ngay khi model viết (hoặc hiển thị mục kết quả web có cấu trúc rõ nguồn, luôn ghi chú giá phòng/vé từ web chỉ mang tính tham khảo).
3. **Ảnh minh hoạ**, chỉ hiện khi câu trả lời tập trung vào nơi hoặc món có ảnh được kiểm là đúng.
4. **Hai dòng nguồn dưới câu trả lời**: **Nguồn tham khảo** (những bài đọc trong kho, không in số đếm thừa bên cạnh, mỗi bài là một nút bấm để mở đoạn trích gốc và đọc cả bài) và **Công cụ đã dùng** (tên công cụ chạy để lấy dữ liệu, tách riêng khỏi bài kho), cùng nút **Sao chép** nằm gọn ở hàng chân bong bóng.
5. **Dòng ghi chú**, nếu có: nhắc kiểm tra lại giờ mở cửa, giá vé hoặc phòng trống trước khi đi.

Trong lúc chờ có nút **Dừng** (bấm sẽ huỷ luồng hiện tại và báo *"Đã dừng trả lời."*).

## Một lượt lập lịch trên trang Lên kế hoạch

Người dùng chọn `1–7` ngày, số người lớn/trẻ em, kiểu đi, chọn tự do tới `5` sở thích và hạng chỗ ở (có thể chọn **Homestay**) trên biểu mẫu ngang `7` ô gọn rồi bấm xếp lịch. Sau khoảng `0,2` giây khung lịch đã hiện, tiếp theo model điền câu mô tả cho từng điểm.

Giao diện chia đôi: bên trái là lịch từng ngày (sáng, chiều, tối, kèm gợi ý ăn trưa/tối và chỗ ở **`2` nút** *Tìm giá* & *Xem bản đồ*), bên phải là **bản đồ Esri** vẽ đường nét đứt nối các điểm theo thứ tự — bấm vào một điểm trong lịch là bản đồ chuyển tới ghim đó và ngược lại.

Nếu muốn sửa bằng lời, người dùng mở **Trợ lý Huế** và nhắn lệnh (ví dụ *"Bỏ Lăng Tự Đức khỏi lịch"*): model trích lệnh ở mức suy luận thấp, chương trình áp và kiểm `25` luật, giữ nguyên buổi trống hoặc hỏi lại bằng nút nếu thiếu thông tin, và sau khi đổi được lịch sẽ hiện nút **"Hoàn tác lần sửa này"** đưa lịch về ngay bản trước đó với `0 đồng`.

## Quyết định và lý do

### 1. Vì sao làm một trang web bảy trang, mà không chỉ làm một khung chat?

- **Đã chọn:** thanh điều hướng `7` trang tách rõ mục đích cùng nút **Trợ lý Huế** nổi ở mọi trang.
- **Vì sao:** chỉ có một khung chat thì người dùng không thấy hết năng lực của hệ thống (đọc bài viết, xem bản đồ đa lớp, lọc 176 cơ sở lưu trú, lập lịch chia đôi màn hình) cho tới khi đoán trúng câu lệnh.
- **Cách khác:** chỉ một khung chat (bản đầu tiên; đã bỏ).
- **Cái giá:** nhiều màn hình phải bảo trì đồng bộ; mỗi trang phải lấy dữ liệu chuẩn từ bảng hoặc API riêng của nó.

### 2. Vì sao việc nào làm ngay trong trình duyệt, việc nào phải gửi về máy chủ?

- **Đã chọn:** trình duyệt làm phần hiển thị, bộ nhớ tạm điều hướng trang, bỏ số `[n]` trong chữ hiển thị, lọc danh sách bài/chỗ ở đã tải và chọn mục **"Mùa này ở Huế"** theo `4` mùa thực tế; máy chủ làm tìm kho, gọi model, kiểm nguồn, xếp lịch, kiểm giới hạn và xuất `.pptx` / `.docx`.
- **Vì sao:** mã chạy trong trình duyệt có thể bị người dùng chỉnh sửa nên không được tin để giữ luật hay khoá API; còn các thao tác thuần hiển thị chạy ngay ở trình duyệt cho phản hồi tức thì và không tốn tài nguyên máy chủ.
- **Cách khác:** đưa mọi thao tác lọc/tìm nhỏ về máy chủ (chưa thử; sẽ tăng độ trễ không cần thiết).
- **Cái giá:** một số giới hạn như độ dài tối đa `500` ký tự của câu hỏi phải kiểm tra ở cả hai nơi.

### 3. Vì sao khi lỗi giữa chừng hay bấm Dừng, chữ đã hiện bị xoá hết?

- **Đã chọn:** nếu bước kiểm nguồn ở cuối lượt phát hiện sai số nguồn thì rút lại phần chữ đã hiện và báo rõ kèm nút **"Thử lại"**; đứt kết nối giữa chừng hoặc bấm **Dừng** cũng dừng hẳn câu chưa kiểm xong.
- **Vì sao:** bảo vệ luật gốc của đồ án — chữ hiện ra cho người dùng phải đi qua bước kiểm trích dẫn hợp lệ (bài 16).
- **Cách khác:** giữ chữ tới khi kiểm xong mới phát toàn bộ (từng thử ở mô hình khác; làm người dùng chờ trống quá lâu nên không dùng cho `gpt-6-luna`).
- **Cái giá:** người dùng mất phần chữ đang đọc dở nếu lượt đó vi phạm trích dẫn.

### 4. Vì sao dùng giao diện Mẫu 3 hai chế độ Sáng/Tối cùng tờ giấy đọc sáng và chuyển trang tức thì?

- **Đã chọn:** thống nhất giao diện **Mẫu 3** với hai bảng màu **Cố Đô Đêm** (`#0E1113`) và **Ban Ngày** (`#FAF8F4`), đặt riêng **tờ giấy đọc sáng** cho các màn hình chữ dài đang chạy (Bài viết Khám phá và Sổ tay chuyến đi), dùng **4 thẻ lối vào nhanh** trên Trang chủ thay cho nét sông và sáu bến cũ, và bỏ chuyển cảnh trễ để đổi trang tức thì kết hợp bộ nhớ tạm trình duyệt.
- **Vì sao:** người dùng cần đọc bài du lịch và sổ tay ở cả ban đêm lẫn ban ngày mà không mỏi mắt (chữ dài trên nền giấy sáng dịu đọc dễ hơn nền đen), đồng thời giao diện 4 thẻ lối vào gọn hơn ở nhiều kích thước màn hình và đổi trang tức thì loại bỏ cảm giác khựng khi chuyển mục.
- **Cách khác:** lớp nhìn *"Dòng sông dẫn đường"* cũ (đã dùng cuối tháng 11; bỏ để tránh rối mắt ở khung nhìn thấp và bỏ bến thừa) và hiệu ứng chuyển cảnh trì hoãn (gây cảm giác chậm khi bấm menu liên tiếp).
- **Cái giá:** phải duy trì đồng bộ hai bảng màu Sáng/Tối (bao gồm tự động chuyển lớp nền bản đồ Esri sáng ↔ tối) và kiểm tra tương phản cho cả hai chế độ.

### 5. Vì sao đổi thẻ "Hôm nay ở Huế" sang "Mùa này ở Huế" và gỡ Hồ sơ theo chủ đề khỏi giao diện?

- **Đã chọn:** thay mục xoay từng ngày *"Hôm nay ở Huế"* (`97` bài) bằng **"Mùa này ở Huế"** theo `4` mùa thực tế (Xuân tháng `1–3`, Hạ tháng `4–6`, Thu tháng `7–9`, Đông tháng `10–12`), đồng thời gỡ hẳn **Hồ sơ theo chủ đề** khỏi Trang chủ, Khám phá và Giới thiệu từ `08/12/2026`.
- **Vì sao:** thẻ xoay ngẫu nhiên theo ngày không gắn với mùa du lịch thực tế ở Huế lúc người dùng mở trang, còn Hồ sơ theo chủ đề trùng vai trò đọc sâu với Khám phá nhưng lại nặng và không gắn trực tiếp vào luồng tra cứu – lập lịch chính (bài 44 ghi lại hồ sơ đã thử và rút lại).
- **Cách khác:** giữ vòng xoay `97` bài cố định theo ngày và để cả `20` thẻ Hồ sơ trên trang chính (đã dùng ở bản trước `08/12`, bỏ để Trang chủ gọn và đúng ngữ cảnh mùa hơn).
- **Cái giá:** khối *"Mùa này ở Huế"* ít thay đổi mỗi ngày trong cùng một mùa, đổi lại đúng mùa du lịch hơn.

## Nếu… thì sao

Sáu tình huống hay gặp của ô chat và thao tác trang; bảng đầy đủ hơn ở nửa để tra.

| Nếu | Hệ thống làm gì | Người dùng thấy gì | Đã có chưa |
|---|---|---|---|
| không nối được tới máy chủ khi gửi câu hỏi | báo lỗi; câu hỏi giữ nguyên trong khung | *"Không kết nối được máy chủ. Vui lòng thử lại."* và nút **"Thử lại"** | đã có |
| đang nhận câu trả lời thì đứt kết nối | xoá phần chữ dở dang | *"Kết nối bị gián đoạn. Vui lòng thử lại."* và nút **"Thử lại"** | đã có |
| bước kiểm nguồn hỏng | rút lại câu trả lời chưa đạt chuẩn trích dẫn | *"Câu trả lời không đáp ứng yêu cầu trích dẫn."* và nút **"Thử lại"** (bài 16) | đã có |
| gửi ảnh hỏi bị lỗi mạng hay lỗi máy chủ | giữ nguyên file ảnh đang chọn, không bắt chọn lại | Thông báo lỗi kèm nút **"Thử lại"** để gửi lại ngay | đã có |
| bấm **Dừng** lúc đang trả lời | cắt luồng, không ghi lượt dở vào lịch sử | *"Đã dừng trả lời."* và nút **"Hỏi lại"** | đã có |
| tải lại trang (F5) trong Sổ tay | đọc từ bộ nhớ JSON trên máy chủ (cùng phiên làm việc với Sổ tay) | Phát lại ngay nội dung đầy đủ với **`0 đồng`**, không trừ lượt dùng | đã có |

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
<summary>2. Vì sao các trang Bài viết và Sổ tay giữ nền tờ giấy đọc sáng ngay cả ở chế độ Cố Đô Đêm?</summary>

Trang đọc nội dung dài nhiều chữ (bài viết Khám phá, sổ tay hành trình) đọc trên nền giấy sáng dịu đỡ mỏi mắt hơn nền đen toàn trang, trong khi các màn hình điều hướng xung quanh vẫn đồng bộ màu tối.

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
| Chỗ ở & Thẻ lưu trú | **`176` cơ sở** (`136` khách sạn + `40` homestay); mỗi thẻ đúng **`2` nút** (*Tìm giá*, *Xem bản đồ*) | Gọn, sạch, chỉ cho phép tên miền `www.google.com`, không bịa giá phòng ảo | đã bỏ `Booking.com`, Agoda, Traveloka và mẫu chép hỏi phòng |
| Biểu mẫu Lên kế hoạch | Biểu mẫu nằm ngang **`1–7` ngày**, **`7` ô gọn** (ẩn người lớn tuổi trên form web chính) + chọn tự do tối đa `5` sở thích + **Homestay** + khung chia đôi kèm bản đồ vẽ đường nét đứt 2 chiều | Đủ chỗ cho cả lịch chi tiết lẫn bản đồ tương tác, hợp chuyến đi dài hơn tới 1 tuần | trước đây là cột dọc cố định hoặc chỉ `1–5` ngày với `8` ô |
| Xuất tài liệu & Lịch | **PowerPoint (`.pptx`)** thuần code (`0đ`) và **Sổ tay Word (`.docx`, `0 USD`)** kèm tên khu vực lưu trú tiếng Việt | Đáp ứng đủ nhu cầu trình chiếu và in ấn văn bản chuẩn | đã bỏ tệp `.ics`, `In / Lưu PDF`, nút `Dựng lại` và Hồ sơ theo chủ đề |
| Hỏi bằng ảnh | Kéo thả / chọn ảnh + **3 ảnh mẫu** (ảnh #1 **Ngọ Môn – Kinh thành Huế**) + chip gợi ý + giữ file bấm **Thử lại** (chặn gửi chữ rời trên thẻ lỗi ảnh) | Dễ thử nhanh ngay cả khi chưa có ảnh sẵn, phục hồi mượt khi lỗi và tránh gửi nhầm câu chữ rời vào luồng chat | trước đây có khay *"Thử nhanh hỏi bằng ảnh"* thừa và từng cho gửi chữ khi thẻ ảnh lỗi |
| Hiệu ứng cuộn trang | Kết hợp CSS cuộn mượt (`animation-timeline: scroll(root)`) với bộ theo dõi khung nhìn (`IntersectionObserver`, chạy 1 lần, tôn trọng chế độ giảm chuyển động) | Mượt trên trình duyệt hỗ trợ và vẫn gọn ổn định trên trình duyệt cũ hơn | — |

## Thử trong 2 phút

Bật hệ thống bằng lệnh chuẩn rồi mở trang web trên trình duyệt:

1. **Thanh điều hướng 7 mục & Trang chủ Mùa này ở Huế:** thử bấm nút Sáng/Tối để thấy giao diện **Mẫu 3** chuyển mượt giữa Cố Đô Đêm và Ban Ngày; xem **4 thẻ lối vào nhanh**, khối **Mùa này ở Huế** theo mùa hiện tại (không còn nút đính kèm ảnh đầu trang hay dải Hồ sơ) và bấm thử *Khám phá* → *Chỗ ở* → *Trang chủ* để thấy chuyển trang tức thì.
2. **Trang Khám phá & Tờ giấy đọc sáng:** vào *Khám phá*, gõ *"bánh bèo"* để thấy kết quả tìm kiếm quét đủ tóm tắt/từ khoá (`3` bài), kéo xuống thấy nút *"Xem thêm"* căn giữa; mở một bài viết thấy chữ nằm trên **tờ giấy đọc sáng** và cuối bài có danh sách *"Gần đây (< 15 phút đi)"*.
3. **Trang Bản đồ Esri 3 lớp:** vào *Bản đồ*, xác nhận nền bản đồ **Esri** tự đổi theo chế độ Sáng/Tối và không có dòng ghi nguồn; gõ `dai noi` tìm ghim và thấy các điểm có ảnh thật đứng trước.
4. **Trang Chỗ ở & 2 nút:** vào *Chỗ ở*, lọc **Homestay** để thấy `40` cơ sở sạch kèm đúng **`2` nút** (*Tìm giá* và *Xem bản đồ*) trên mỗi thẻ.
5. **Lên kế hoạch `1–7` ngày & Sổ tay `.docx`:** vào *Lên kế hoạch*, chọn tới `6–7` ngày trên biểu mẫu gọn `7` ô hoặc bấm ví dụ để thấy khung chia đôi với bản đồ vẽ đường nét đứt đồng bộ hai chiều; thử mở **Sổ tay cho chuyến đi**, tải **Word (`.docx`)** (`0 đồng`) và nhấn F5 tải lại để kiểm tra bộ nhớ máy chủ.
6. **Hỏi bằng ảnh & tra web ngầm:** vào *Trợ lý Huế*, bấm chọn ảnh mẫu #1 (**Ngọ Môn – Kinh thành Huế**) và bấm một chip gợi ý câu hỏi; hoặc hỏi một thông tin động ngoài kho để thấy giao diện ẩn câu từ chối kho tạm sang `3` chấm chờ rồi mới hiện mục web rõ nguồn.

## Đã so

**Hình thức, độ xô lệch và rà soát trình duyệt thật (Chương 4 & hậu Chương 4).** Khi kiểm bằng trình duyệt Chromium tự động trên khung nhìn máy tính (`1440`/`1536 px`) và điện thoại (`390 px`), lượt đo Chương 4 đạt `17/18` kịch bản (`16` đạt hoàn toàn, `2` đạt một phần), `0` lỗi JavaScript và `0` lần chớp câu từ chối kho trước khi chuyển sang tra web ngầm. Sau gói vá hậu Chương 4, rà lại di động đạt `0/5` lỗi tràn ngang (thanh nhập bám đáy ổn định), tìm *"bánh bèo"* ở Khám phá ra `3` bài và nút đóng khung lỗi ảnh không gửi nhầm câu chữ rời.

**Nhóm "Mùa này ở Huế" (thay vòng xoay "Hôm nay ở Huế" từ `08/12/2026`):**

| Mùa (theo tháng Việt Nam) | Cách chọn và lý do |
|---|---|
| Xuân (`tháng 1–3`), Hạ (`tháng 4–6`), Thu (`tháng 7–9`), Đông (`tháng 10–12`) | Gắn trực tiếp bài gợi ý với đặc trưng thời tiết và cảnh sắc của `4` mùa ở Huế; **thay thế hoàn toàn** vòng xoay `97` bài cố định theo ngày trước đó |

**Giới hạn của các phép đo giao diện:** hiện chưa có bộ kiểm thử tự động phía JavaScript cho các linh kiện giao diện (bài 38); kiểm chứng màn hình dựa trên kiểm tra tĩnh, kiểm chứng từ phía API (`138` file test máy chủ) và các lượt kiểm tra bằng trình duyệt thật (`18` kịch bản Chương 4 + kiểm tra lặp lại sau gói vá).

## Quyết định nhỏ hơn

- **Vì sao giao diện hỏi máy chủ danh sách tính năng đang mở khi tải trang?** Để bật/tắt một chức năng chỉ cần sửa cấu hình máy chủ rồi khởi động lại mà không cần đóng gói lại toàn bộ phần giao diện.
- **Vì sao không hiện số `[1], [2]` ngay trong câu trả lời và bỏ số đếm `(2 bài)` ở chân bong bóng?** Chủ dự án chọn tách sạch câu trả lời cho dễ đọc, đưa toàn bộ bài đã trích xuống phần **Nguồn tham khảo** và tên công cụ ra dòng **Công cụ đã dùng** không kèm số đếm thừa; việc kiểm trích dẫn vẫn chạy đầy đủ ở máy chủ.
- **Vì sao tải lại trang hoàn toàn ở Trang chủ/Trợ lý lại bắt đầu cuộc trò chuyện mới (nhưng Sổ tay vẫn giữ)?** Để tránh câu hỏi đầu của phiên mới bị model hiểu nhầm là câu nối tiếp của cuộc trò chuyện cũ `30` phút trước; trong khi Sổ tay lưu sẵn bản dựng JSON trên máy chủ để tải lại trong phiên không tốn lại chi phí model.

## Mọi tình huống hỏng của bài này

| Nếu | Hệ thống làm gì | Người dùng thấy gì | Đã có chưa |
|---|---|---|---|
| không hỏi được máy chủ danh sách tính năng khi tải trang | mặc định coi các mục phụ là đang tắt | Ẩn bớt các lối phụ thuộc cờ tắt | đã có |
| không tải được danh sách bài ở Khám phá | hiện nút tải lại ngay tại trang | Thông báo lỗi kèm nút tải lại danh sách | đã có |
| không lấy được dữ liệu thời tiết ở Trang chủ | ẩn khối thời tiết thay vì bịa số | Khối thời tiết tự ẩn gọn | đã có |
| model viết câu sai luật trích dẫn | rút chữ đã phát | *"Câu trả lời không đáp ứng yêu cầu trích dẫn."* + nút **"Thử lại"** | đã có |
| bấm xuất trên thẻ lịch cũ sau khi đã sửa lịch | từ chối từ máy chủ (`409`) và ẩn nút ở thẻ cũ | Nhãn lịch cũ; thao tác ở thẻ lịch mới nhất | đã có |
| có mục lỗi trong Sổ tay chuyến đi | đánh dấu riêng từng mục lỗi | Nhãn **"Mục chưa ghi được"** kèm nút **"Thử lại"** | đã có |
| thẻ ảnh báo lỗi rồi người dùng vẫn gõ chữ gửi | giao diện chặn không gửi câu chữ rời khi đang ở chế độ thẻ lỗi ảnh | Không phát sinh yêu cầu chat sai luồng lên máy chủ | đã có |

## Giới hạn đã biết

- **Chưa có bộ test runner JavaScript tự động ở frontend:** kiểm thử tự động chính (`138` file / `1.499` hàm) nằm ở máy chủ Python; giao diện kiểm bằng cấu trúc tĩnh và trình duyệt Chromium.
- **40 homestay mới chưa có ảnh riêng** nên hiện ảnh đại diện theo nhóm thay thế, và `10/176` cơ sở lưu trú chưa có toạ độ chính thức/ước lượng nên bản đồ hiển thị `166/176` cơ sở.
- **Hai điểm trong bảng hoạt động lịch chưa có toạ độ trên bản đồ lịch** (Không gian lưu niệm Lê Bá Đảng và AEON Mall, còn `63/65` điểm).
- **Lịch và lịch sử trò chuyện giữ trong bộ nhớ máy chủ:** nếu máy chủ khởi động lại giữa cuộc thì mất lịch đang mở trong phiên; riêng Sổ tay trong cùng phiên còn máy chủ giữ bản đệm JSON.

## Chi tiết để tra

- **Bản đồ:** nền sáng dùng `World_Topo_Map`, nền tối dùng hai lớp `World_Dark_Gray_Base` + `World_Dark_Gray_Reference` của Esri; tắt dòng ghi nguồn theo xác nhận của chủ dự án (`29/11/2026`).
- **Tờ giấy đọc sáng:** kích hoạt thống nhất cho `Bai` (Khám phá) và `SoTay` (Sổ tay chuyến đi) trên cả hai chế độ màu (Hồ sơ theo chủ đề đã tắt từ `08/12/2026`).
- **Khung Trợ lý nổi:** máy tính `512×595 px` / `512×660 px`, phóng to `672×602 px` / `672×760 px`; điện thoại giữ một chế độ toàn màn hình kèm thanh nhập bám đáy (`overflow-x: clip`).
- **Hỏi bằng ảnh:** `3` ảnh mẫu có sẵn gồm ảnh #1 *Ngọ Môn – Kinh thành Huế*, *Bún bò Huế* và *Lăng Khải Định*, kèm `4` chip gợi ý hỏi nhanh.

**Bài sau (bài 6):** phía sau bảy trang này là những khối nào, model OpenAI `gpt-6-luna` chạy qua luồng nào, và kiến trúc `5` tầng tổ chức ra sao.

<details>
<summary>Nguồn (để giữ bài đúng — anh không cần đọc)</summary>

- **Thanh điều hướng 7 mục + Sáng/Tối, định tuyến tức thì & khung nổi:** `frontend/src/App.jsx` (`theme-toggle`, không `<ViewTransition>`), `frontend/src/route.js`, `frontend/src/duLieuCache.js` (`MAX_BAI_CACHE = 40`), `frontend/src/index.css`.
- **Trang chủ Mẫu 3 & Mùa này ở Huế:** `frontend/src/TrangChu.jsx` (`quick-doors`, `"Khám phá Huế theo nhịp của riêng bạn"`, `LINH_VUC`, `ThoiTiet`, `NGUONG_MUA = 60`, không nút đính kèm ảnh đầu trang, không dải Hồ sơ), `frontend/src/homNay.js` (`muaHienTai`), `frontend/src/tc.css`.
- **Khám phá, tìm từ khoá, tờ giấy đọc sáng & điểm gần đó:** `frontend/src/KhamPha.jsx` (nút `"Xem thêm"`, `.reading-paper`, `"Gần đây (< 15 phút đi)"`, kích thước hero đồng bộ Trang chủ), `frontend/src/timBai.js`, `backend/api/routes/portal.py` (`_nearby_points_for_article`).
- **Bản đồ Esri 3 lớp & ảnh đại diện nhóm:** `backend/core/constants.py` (`TILE_TEMPLATE`, `TILE_DARK_BASE_TEMPLATE`, `TILE_DARK_REF_TEMPLATE`), `backend/api/routes/portal.py` (`MAP_CONFIG`, `build_map_points`, `build_map_restaurants`, `build_map_lodging`), `frontend/src/nguonBanDo.js`, `frontend/src/chung.jsx` (`ANH_DAI_DIEN_NHOM`), `frontend/src/TrangBanDo.jsx`, `frontend/src/BanDoLich.jsx` (`attributionControl: false`, `L.polyline`, đồng bộ 2 chiều).
- **Chỗ ở 2 nút & Lên kế hoạch `1–7` ngày / Xuất:** `frontend/src/ChoO.jsx`, `frontend/src/TheKhachSan.jsx` (`ALLOWED_BOOKING_HOSTS = ["www.google.com"]`, `2` nút *Tìm giá* và *Xem bản đồ*), `frontend/src/LenKeHoach.jsx` (`SO_NGAY_TOI_DA = 7`, `7` ô gọn, `SO_THICH_TOI_DA = 5`, Split-View), `frontend/src/LichV2.jsx`, `backend/api/routes/export.py` (`.docx` tên khu vực tiếng Việt).
- **Trợ lý, Hỏi ảnh, Lập lịch tự do & Sổ tay:** `frontend/src/chat.jsx` (placeholder `"Bạn muốn hỏi gì về Huế?"`, `TypingDots` `4s` `"Đang tổng hợp thông tin…"`, `.bubble-foot-bar`, `LapLichTuDoCard`, `ChatKhachSan` `2` nút), `frontend/src/HoiBangAnh.jsx` (`ANH_MAU_HUYEN`, `GOI_Y_ANH`, chặn gửi chữ khi thẻ ảnh lỗi), `frontend/src/SoTay.jsx` (`.reading-paper`, `Tải Word (.docx)`), `frontend/src/GioiThieu.jsx` (đã bỏ Hồ sơ), `frontend/src/hieuUng.js`, `frontend/src/hieu_ung.css`.
- **Tổng hợp đối chiếu:** `session_prompt/HIEN_TRANG.md`, `report_agent/2026-12-08/` (Phần 1, Phần 2), `report_agent/2026-12-09/TONG_HOP_THUC_NGHIEM_CHUONG4.md`, `TONG_HOP_GOI_VA_PA2_HAU_CHUONG4.md`.

</details>
