# Bài 30 — Quanh một lịch: chỗ ở, quán ăn, ảnh, bản đồ nét đứt, xuất `.pptx` và `.docx`

*Cập nhật 10:05, ngày 10/12/2026 · khớp hiện trạng hệ thống (`75` tính năng mở, `10` tắt; kho `269` bài / **`9.540` đoạn**; bảng hoạt động `65` mục / `63` toạ độ lịch / **`47` ảnh lịch**; bảng lưu trú **`176` cơ sở** gồm `136` khách sạn và `40` homestay, với **`166` cơ sở có vị trí** trên bản đồ; nền **Esri** `3` lớp; thẻ chỗ ở rút gọn còn **`2` nút** *Tìm giá* và *Xem bản đồ*, bỏ hẳn `Booking.com` và `"& đặt phòng"`; xuất **PowerPoint `.pptx` bản thuần code `0 đồng` (`~0,25 giây`)** — cấu hình mặc định giữ tắt gọi mô hình cho slide — và **Sổ tay Word `.docx` (`0 đồng`)** kèm **Mã QR**, danh mục bài nguồn & mục **"Nơi ở gợi ý trong lịch"** hiển thị **tên khu vực tiếng Việt** sạch mã thô, đạt `16/16` ca kiểm tên và thứ tự điểm; đổi buổi mưa cho Đại Nội đồng bộ sang **Bảo tàng Cổ vật Cung đình Huế**; bỏ hoàn toàn `.ics`, `In / Lưu PDF` và **Hồ sơ theo chủ đề**) · các mốc trước: Nguồn.*

**Bài trước đã biết:** chương trình xếp lịch, kiểm `25` luật, model viết mỗi điểm một mô tả (bài 27–29).
**Bài này thêm:** những thành phần đi kèm quanh một lịch: khối **"Nơi ở"** (`176` cơ sở với đúng **`2` nút**), gợi ý quán ăn trưa/tối, **`47` ảnh lịch**, **bản đồ Esri vẽ đường nét đứt đồng bộ hai chiều**, đổi buổi mưa chuẩn và các đường xuất còn dùng (**Sao chép lịch**, **PowerPoint `.pptx`**, mở **Sổ tay** tải **Word `.docx`**). Mọi phần chọn dữ liệu trong bài đều do chương trình làm (quyết định 1).

## Ý chính

- **Chỗ ở quanh lịch (`176` cơ sở):** gồm `136` khách sạn (`1–5` sao) và **`40` homestay sạch** (`0` giá phòng, `0` số điện thoại/email, không ảnh ngoài). Trong bảng, có **`166` cơ sở có vị trí** (gồm đủ `40/40` homestay nhờ đọc toạ độ chính thức hoặc ước lượng). Trên trang **Lên kế hoạch** (có lựa chọn **Homestay**), **Chỗ ở** và trong chat, mỗi thẻ cơ sở nay chỉ hiển thị đúng **`2` nút**: *Tìm giá* và *Xem bản đồ* (chỉ cho phép tên miền Google; từ `08/12/2026` đã bỏ hoàn toàn nút `Booking.com` và cụm `"& đặt phòng"`, bên cạnh việc đã bỏ Agoda, Traveloka và mẫu chép hỏi phòng). Luật chọn khu cho khách sạn vẫn xét **buổi tối trước**: mọi hoạt động tối ở trung tâm thì chọn trung tâm.
- **Quán ăn:** mỗi bữa tối đa `2` quán cùng cụm, cách điểm trong `2` km, ưu tiên quán có bài kho; `7` quán ghi giờ rõ không hợp bữa sẽ bị loại khỏi bữa đó; khi điểm cuối buổi sáng không có quán kho, bữa trưa xét sang điểm kế trên đường đi có quán kho. Dưới danh sách hiện câu nhắc tự kiểm giờ mở cửa và giá trước khi đi.
- **Ảnh và bản đồ nét đứt hai chiều:** bảng ảnh lịch có **`47` ảnh** tự lưu trên máy dự án (`18` quán cà phê mới dùng ảnh dự phòng từ bài kho khi cần; không hiện dòng ghi công ảnh trên web lẫn PowerPoint). **Bản đồ lịch** dùng nền **Esri** `3` lớp (ẩn dòng ghi nguồn; ở bản đồ toàn trang còn đẩy cơ sở có ảnh thật lên trước và dùng ảnh đại diện nhóm thay khung trống), đọc `63` toạ độ hợp lệ (`63/65` mục, thiếu Không gian lưu niệm Lê Bá Đảng và AEON Mall), **có vẽ đường nét đứt** nối các điểm theo thứ tự từng ngày và hỗ trợ **bấm đồng bộ hai chiều** giữa thẻ lịch với ghim trên bản đồ.
- **Xuất tài liệu, chia sẻ QR & đổi buổi mưa (`0 đồng`):** người dùng có thể bấm **Sao chép lịch**, **Sao chép link chia sẻ** (nén lịch vào đường dẫn không cần tài khoản; tải lại trang bình thường vẫn sạch), bấm nút `1` chạm **"Đổi buổi này sang điểm có mái che"** trên buổi có dự báo mưa (`>= 60%`, lọc ngày đóng cửa như thứ Hai; với Đại Nội Huế đổi đồng bộ sang **Bảo tàng Cổ vật Cung đình Huế** kèm đủ giờ mở cửa, mô tả và giữ nguồn khi hoàn tác), tải **PowerPoint (`.pptx`)** bản thuần code đồng nhất (`~0,25 giây`, `0 đồng`, có **Mã QR** góc bìa; cấu hình gọi mô hình cho thiết kế slide đang giữ tắt mặc định), hoặc mở **Sổ tay cho chuyến đi** (có mục **"Nơi ở gợi ý trong lịch"** `0 đồng` in **tên khu vực tiếng Việt** rõ ràng thay vì mã thô, đạt `16/16` ca kiểm xuất Chương 4 đúng tên & thứ tự điểm) để tải **Word (`.docx`, `0 đồng`)** kèm Mã QR và danh mục bài nguồn. Hệ thống **đã bỏ hoàn toàn** tệp lịch `.ics` (đường gọi trả `404`), nút `In / Lưu PDF` và **Hồ sơ theo chủ đề** (`08/12/2026`).

## Từ dùng trong bài

| Tên trong bài | Tên gốc | Nghĩa |
|---|---|---|
| khu ở | **lodging zone** | một trong ba vùng gợi ý: trung tâm hai bờ sông Hương, phía tây yên tĩnh, ven biển – đầm phá |
| cơ sở lưu trú | **lodging** | `176` cơ sở gồm `136` khách sạn (`1–5` sao) và `40` homestay sạch |
| bản đồ Esri | **Esri basemap** | dịch vụ nền bản đồ `3` lớp (bản đồ địa hình sáng ban ngày; nền xám tối ghép nhãn nổi ban đêm) |
| đường nối nét đứt | **dashed polyline** | đường nét đứt vẽ nối các điểm tham quan theo đúng thứ tự trong ngày trên bản đồ lịch |
| đồng bộ hai chiều | **two-way sync** | bấm vào điểm trong thẻ lịch thì bản đồ nổi ghim đó, bấm ghim trên bản đồ thì lịch làm nổi điểm tương ứng |
| cấu trúc hành trình chuẩn | **canonical itinerary** | khuôn dữ liệu lịch đã làm sạch mã `[n]` và ghi công ảnh để chuyển sang xuất `.pptx` và Sổ tay `.docx` |

## Chỗ ở: `176` cơ sở, chọn khu theo buổi tối và đúng **`2` nút**

Khối **"Nơi ở"** dưới lịch hiện khi người dùng chọn hạng sao hoặc **Homestay** trên biểu mẫu (hoặc nhắn yêu cầu tương ứng). Chương trình xét ba khu theo thứ tự: (1) lịch có hoạt động buổi tối và mọi hoạt động tối đều ở trung tâm ⇒ chọn khu trung tâm; (2) ngược lại đếm tỷ lệ điểm ban ngày theo cụm (từ `60%` ở ven biển ⇒ ven biển; hơn `50%` ở phía tây ⇒ phía tây, trừ khi có trẻ nhỏ hoặc người lớn tuổi thì về trung tâm); (3) còn lại ⇒ trung tâm.

Trong khu đã chọn, chương trình lấy tối đa `5` cơ sở đúng hạng (hoặc Homestay; thiếu thì trải đều). Bảng lưu trú tổng có **`176` cơ sở** (`136` khách sạn + `40` homestay), trong đó **`166` cơ sở có vị trí** hiển thị trên bản đồ toàn trang (gồm đủ `40/40` homestay nhờ đọc toạ độ chính thức hoặc toạ độ ước lượng).

Dù ở khối Nơi ở dưới lịch, trang **Chỗ ở** hay thẻ lưu trú trong ô chat, mỗi cơ sở luôn hiển thị gọn đúng **`2` nút** (từ `08/12/2026`):
1. **Tìm giá** (tìm nhanh qua Google với tên, khu vực và ngày nhận/trả nếu có),
2. **Xem bản đồ** (mở vị trí trên Google Maps).

Tên miền của các liên kết được kiểm tra chặt ở cả máy chủ lẫn trình duyệt (chỉ cho phép `www.google.com`). Hệ thống đã bỏ hoàn toàn nút `Booking.com`, cụm chữ `"& đặt phòng"`, nút `Agoda`, `Traveloka` và nút `Chép mẫu hỏi phòng`.

## Quán ăn: tối đa hai quán mỗi bữa, cùng cụm, trong `2` km

Với mỗi ngày, chương trình tìm quán cho hai bữa (không lặp quán trong cả chuyến):

- **Bữa trưa** gần điểm cuối buổi sáng; nếu vòng chọn đầu chỉ ra quán nguồn mở ngoài kho thì chương trình xét các điểm khác trong ngày theo đường đi để ưu tiên điểm có quán trong kho trước (nhưng giữ nguyên ghi chú ăn đặc thù riêng của điểm như làng nón Tây Hồ hay đầm Lập An). Ngày bị người dùng xoá hết điểm ban ngày thì không xếp bữa trưa.
- **Bữa tối** gần hoạt động buổi tối (hoặc gần điểm cuối buổi chiều nếu tối để trống). Khi người dùng đổi mục tối bằng lời, quán ăn tối có thể đổi theo; nếu kéo theo quán ngày khác đổi theo để khỏi trùng thì hệ thống báo rõ. Tối ở AEON Mall dùng câu gợi ý ăn tại chỗ lấy từ bài kho.

Bộ chọn luôn ưu tiên quán có bài kho (có link mở bài), rồi dữ liệu mở của thành phố, rồi bản đồ mở; `7` quán ghi giờ rõ không phủ bữa trưa (`11:00–13:30`) hoặc bữa tối (`18:00–20:30`) đã được gắn dấu loại khỏi bữa đó. Cuối danh sách luôn có lời khuyên người dùng tự kiểm tra giờ mở cửa và giá trước khi đi.

## Ảnh và bản đồ Esri vẽ đường nét đứt đồng bộ hai chiều

**Ảnh lịch (`47` ảnh):** bảng ảnh lịch gồm **`47` ảnh** cho `41` điểm tham quan và `6` mục tối ban đầu, đều lưu trực tiếp trên máy chủ dự án (`18` quán cà phê bổ sung sau dùng ảnh dự phòng từ bài kho tương ứng khi cần). Cả trên web lẫn trong file PowerPoint đều không hiện dòng chữ ghi công ảnh.

**Bản đồ lịch Esri & đường nối nét đứt:**
- Dùng nền **Esri** `3` lớp (bản đồ sáng cho chế độ Ban Ngày; hai lớp nền tối ghép chữ cho chế độ Cố Đô Đêm), ẩn dòng ghi nguồn theo xác nhận của chủ dự án.
- Hiển thị **`63` điểm** có toạ độ hợp lệ trong bảng toạ độ lịch (`63/65` mục, hiện thiếu Không gian lưu niệm Lê Bá Đảng và AEON Mall Huế — mục thiếu toạ độ hiện ghi chú *"chưa có trên bản đồ"*).
- **Vẽ đường nét đứt nối các điểm theo thứ tự tham quan** trong từng ngày, cho phép chọn xem từng ngày (trên khung chia đôi trang Lên kế hoạch, bản đồ còn tự theo ngày người dùng đang cuộn đọc).
- **Đồng bộ hai chiều:** bấm tên hoặc thẻ một điểm trong lịch sẽ đưa bản đồ tới đúng ghim; bấm vào một ghim trên bản đồ cũng làm nổi bật điểm tương ứng trong danh sách lịch.

## Các đường xuất quanh một lịch: Sao chép, `.pptx` và `.docx`

Hệ thống hiện giữ đúng ba lối giữ và mang lịch đi gọn gàng (đã xoá hoàn toàn đường xuất `.ics` và nút `In / Lưu PDF`):

| Nút / Hành động | Dựng ở đâu | Cách hoạt động và giới hạn |
|---|---|---|
| **Sao chép lịch** | trình duyệt | chép bản chữ sạch của lịch đang mở vào khay nhớ tạm để dán sang tin nhắn/ghi chú |
| **Tải PowerPoint nhanh** / **Tải PowerPoint (.pptx)** | máy chủ | dựng từ cấu trúc hành trình chuẩn gắn mã phiên bản lịch; người dùng chọn `1` trong `3` bảng màu (*Di sản trầm*, *Sông Hương xanh*, *Cố đô hiện đại*), `9` bố cục theo mật độ ngày, trang tổng quan, trang chỗ ở gợi ý, chống tràn `3` tầng, cắt ảnh trung tâm không méo và giữ nguyên cảnh báo thiên tai `112`. Bản nhanh chạy bằng code (`< 1` giây, `0 đồng`); bản AI dùng `gpt-6-luna` mức suy luận thấp với hạn tối đa **`30 giây`** (tự ẩn nút AI nếu cấu hình tắt; nếu quá `30 giây` tự rơi về bản code và không lưu bản rơi vào đệm AI). Dùng chung khoá tối đa `2` lượt xuất song song và giới hạn lượt tải file mỗi ngày |
| **Mở Sổ tay (.docx)** | máy chủ | mở trang **Sổ tay cho chuyến đi** trên **tờ giấy đọc sáng**, từ đó bấm **Tải Word (`.docx`)** (`0 USD` từ bộ nhớ JSON trên máy chủ, bài 43) |

Mỗi lịch có một mã phiên bản gắn kèm: nếu lịch vừa được sửa bằng lời hoặc xếp lại, các thẻ lịch cũ trong khung chat tự ẩn nút xuất cũ để tránh tải nhầm lịch đã lỗi thời.

## Quyết định và lý do

### 1. Vì sao chỗ ở, quán, ảnh, toạ độ đều do chương trình chọn, và model không thấy chúng?

- **Đã chọn:** chương trình chọn khu, cơ sở lưu trú, quán ăn, ảnh và toạ độ từ các bảng chuẩn; các dữ kiện này không đưa vào ngữ cảnh viết câu trả lời của model (trừ tên mục tối trong bảng hoạt động để model viết mô tả).
- **Vì sao:** ngăn model bịa tên quán chưa kiểm, bịa giá phòng, tự ghép đường link đặt phòng không an toàn hoặc chọn ảnh sai địa điểm.
- **Cách khác:** để model tự gợi ý khách sạn/quán ăn từ văn xuôi trong kho khi lập lịch (không dùng).
- **Cái giá:** gợi ý phụ thuộc vào độ phủ của các bảng dữ liệu (`176` chỗ ở, `467` quán, `63/65` toạ độ lịch).

### 2. Vì sao khu ở chọn theo buổi tối trước, rồi mới đếm điểm ban ngày?

- **Đã chọn:** nếu mọi hoạt động buổi tối đều ở khu trung tâm thì gợi ý chỗ ở tại trung tâm trước.
- **Vì sao:** phép thử nội bộ cho thấy khi đếm điểm ban ngày trước, một số lịch đi lăng ở phía tây vào ban ngày bị gợi ý ở phía tây dù buổi tối nào khách cũng quay về trung tâm đi bộ/cà phê (`10/10` người đánh giá chọn quy tắc ưu tiên buổi tối).
- **Cách khác:** tính điểm tối ngang điểm ngày (`8/10`, dưới sàn `9` ⇒ bỏ).
- **Cái giá:** khu phía tây hiếm khi được tự động chọn cho cả chuyến nếu lịch có hoạt động tối ở trung tâm.

### 3. Vì sao không hiện giá phòng mà chỉ đưa **`2` nút** tìm giá và bản đồ?

- **Đã chọn:** không hiển thị giá phòng ước lượng hay số điện thoại cá nhân; mỗi thẻ chỉ cung cấp đúng **`2` nút** (*Tìm giá*, *Xem bản đồ*) gắn qua danh sách tên miền an toàn (`www.google.com`).
- **Vì sao:** giá phòng biến động từng ngày và theo loại phòng; danh bạ tĩnh không thể cam kết còn phòng trống, nên người dùng bấm sang Google để xem giá thực tế từ nhiều kênh đặt phòng.
- **Cách khác:** gắn thêm nút `Booking.com` (đã giữ tới trước `08/12/2026`, nay bỏ để thẻ lưu trú tối giản còn `2` nút và không thiên vị một sàn), cũng như `Agoda`, `Traveloka` và mẫu chép hỏi phòng (đã tinh giản bỏ hết).
- **Cái giá:** người dùng cần mở liên kết ngoài để xem giá phòng chính xác theo ngày.

### 4. Vì sao bản đồ lịch vẽ đường nét đứt nối các điểm thay vì tính đường giao thông từng ngã rẽ?

- **Đã chọn:** vẽ đường thẳng nét đứt nối các điểm có toạ độ trong ngày (`L.polyline`) kết hợp bấm đồng bộ hai chiều với danh sách lịch, không tự gọi dịch vụ dẫn đường trực tuyến.
- **Vì sao:** đường nét đứt đủ giúp người dùng hình dung thứ tự di chuyển giữa các cụm sáng – chiều – tối trong ngày mà `0 đồng`, không chậm và không phụ thuộc API chỉ đường ngoài; nếu cần chỉ đường chi tiết từng ngã rẽ, người dùng bấm mở thẳng Google Maps ở mỗi điểm.
- **Cách khác:** không vẽ đường nối nào (bản cũ) hoặc gọi API dẫn đường trực tiếp (tốn chi phí/độ trễ).
- **Cái giá:** đường nét đứt biểu diễn thứ tự kết nối giữa các điểm chứ không phải tuyến phố thật.

### 5. Vì sao bỏ `.ics` và `In / Lưu PDF`, chuyển sang giữ PowerPoint (`.pptx`) và Word (`.docx`)?

- **Đã chọn:** gỡ bỏ hoàn toàn đường xuất `.ics` (trả `404`), nút `In / Lưu PDF` và **Hồ sơ theo chủ đề** (`08/12/2026`), tập trung vào xuất **PowerPoint (`.pptx`)** từ hành trình chuẩn và xuất **Word (`.docx`, `0 USD`)** từ Sổ tay chuyến đi (hiển thị tên khu vực lưu trú bằng tiếng Việt sạch sẽ).
- **Vì sao:** thống nhất chuẩn tài liệu sạch đẹp và dễ chỉnh sửa, loại bỏ sự trùng lặp và lỗi vỡ khung khi trình duyệt tự in trang web ra PDF hoặc tệp lịch lệch múi giờ.
- **Cách khác:** duy trì cả năm nút như giai đoạn đầu (tăng phức tạp bảo trì và lộ nhiều điểm kẹt ở bản in).
- **Cái giá:** người dùng muốn đưa giờ vào ứng dụng lịch điện thoại sẽ dùng nút **Sao chép lịch** hoặc xem trên file Word / PowerPoint.

### 6. Vì sao PowerPoint tách nút nhanh và nút AI với hạn `30` giây?

- **Đã chọn:** tách hai nút (bản nhanh `0 đồng` dưới `1` giây bằng code và bản AI `gpt-6-luna` mức suy luận thấp với hạn **`30 giây`**), tự ẩn nút AI khi cấu hình tắt (như trong gói Docker mặc định), dùng chung khoá tối đa `2` lượt xuất song song.
- **Vì sao:** tầng dựng code đã sạch tràn `100%` nên làm phương án mặc định nhanh và ổn định; nâng hạn AI từ `20` giây lên `30` giây và giữ tiền tố tĩnh giúp giảm hẳn tỷ lệ quá hạn ở lịch dài `4–5` ngày trong khi vẫn giữ tầng code làm lưới rơi an toàn nếu AI trễ.
- **Cách khác:** đặt hạn `20` giây (dễ rơi ở lịch 5 ngày) hoặc dùng mức suy luận vừa (chậm và đắt hơn đáng kể).
- **Cái giá:** lượt dùng AI lần đầu cho một lịch + bảng màu mới vẫn chờ khoảng `16–24` giây trước khi được lưu vào bộ nhớ đệm.

## Nếu… thì sao

| Nếu | Hệ thống làm gì | Người dùng thấy gì |
|---|---|---|
| không có quán nào trong `2` km cùng cụm | bỏ gợi ý quán cho bữa đó; các nơi xa hiện câu ghi chú riêng từ kho | lời khuyên ăn trước hoặc sau khi ghé điểm xa |
| khu ven biển chưa có cơ sở phù hợp | quay về khu trung tâm | câu báo khu trung tâm thay thế |
| Slide Designer AI lỗi hoặc quá **`30` giây** | tự rơi an toàn về chế độ code `0 đồng` (không lưu bản rơi vào đệm AI) | vẫn tải được file `.pptx` sạch tràn, có ghi chú bản theo mẫu |
| bấm nút xuất PowerPoint AI khi AI tắt | từ chối ngay trước khi trừ lượt (`409`) | giao diện vốn đã tự ẩn nút AI, chỉ còn nút tải nhanh |
| bấm nút xuất trên thẻ lịch cũ sau khi đã sửa lịch | từ chối theo mã phiên bản lịch (`409`) | thẻ lịch cũ đã ẩn nút xuất; thao tác trên thẻ mới nhất |
| yêu cầu đường tải tệp lịch `.ics` cũ | không còn tồn tại | máy chủ trả `404` |

## Dễ nhầm

- **"Bản đồ lịch không vẽ đường nối nào."** Sai với bản hiện tại: bản đồ lịch **có vẽ đường nét đứt** nối các điểm có toạ độ theo thứ tự tham quan trong ngày và bấm đồng bộ hai chiều với danh sách thẻ lịch (chỉ cần nhớ đó là đường nối thứ tự tham quan, không phải chỉ đường giao thông từng ngã rẽ).
- **"Trang web vẫn còn nút tải `.ics`, `In / Lưu PDF` và 3 sàn `Booking / Agoda / Traveloka`."** Không. Hệ thống đã bỏ hoàn toàn `.ics`, `In / Lưu PDF`, `Booking.com`, `Agoda`, `Traveloka` và `Chép mẫu hỏi phòng`; mỗi chỗ ở nay chỉ còn đúng **`2` nút** (*Tìm giá*, *Xem bản đồ*), còn xuất tài liệu là **PowerPoint (`.pptx`)** và **Sổ tay Word (`.docx`)**.
- **"Model AI tự chọn khách sạn và quán ăn cho lịch."** Không. Chương trình chọn toàn bộ từ bảng **`176` chỗ ở** và **`467` quán ăn**.

## Câu hỏi tự kiểm

Thử trả lời bằng lời của mình trước khi bấm mở đáp án.

<details>
<summary>1. Mỗi thẻ chỗ ở hiện có đúng mấy nút, và hệ thống cho phép những tên miền nào?</summary>

Đúng **`2` nút**: *Tìm giá*, *Xem bản đồ*, chỉ cho phép tên miền `www.google.com` (đã bỏ `Booking.com`, `Agoda`, `Traveloka` và mẫu chép hỏi phòng).

</details>

<details>
<summary>2. Trong `176` cơ sở lưu trú, có bao nhiêu homestay và bao nhiêu cơ sở hiển thị vị trí trên bản đồ?</summary>

Gồm `136` khách sạn + `40` homestay = **`176` cơ sở**; trên bản đồ có **`166` cơ sở có vị trí** (gồm đủ **`40/40` homestay** nhờ đọc toạ độ chính thức hoặc ước lượng).

</details>

<details>
<summary>3. Khi xuất PowerPoint AI, nếu model chờ quá 30 giây thì người dùng có mất file không?</summary>

Không. Hệ thống rơi an toàn về bộ dựng bằng code `0 đồng` để vẫn trả file `.pptx` sạch tràn, không lưu bản rơi vào bộ nhớ đệm AI.

</details>

<details>
<summary>4. Bản đồ cạnh lịch hiện vẽ đường gì và đồng bộ với thẻ lịch thế nào?</summary>

Bản đồ dùng nền **Esri** `3` lớp (ẩn dòng ghi nguồn), **vẽ đường nét đứt** nối các điểm theo thứ tự đi trong ngày (`63/65` mục có toạ độ) và đồng bộ hai chiều khi bấm giữa danh sách lịch với ghim trên bản đồ.

</details>

## Cấu hình đang chạy

| Mục | Giá trị | Dùng để làm gì, vì sao là giá trị này | Đã thử giá trị khác chưa |
|---|---|---|---|
| Bảng lưu trú tổng | **`176` cơ sở** (`136` khách sạn `1–5` sao + `40` homestay sạch) | Nguồn dữ liệu cho khối Nơi ở (gồm lựa chọn Homestay), trang Chỗ ở và công cụ gợi ý trong chat | trước đây chỉ có `136` khách sạn |
| Nút trên mỗi thẻ lưu trú | Đúng **`2` nút** (*Tìm giá*, *Xem bản đồ*) | Tên miền cho phép chỉ giữ `www.google.com` | đã bỏ `Booking.com` (`08/12`), Agoda, Traveloka và mẫu chép hỏi phòng |
| Bảng quán ăn | `467` quán (`41` bài kho + `4` dữ liệu mở + `422` bản đồ mở), `7` quán đánh dấu không hợp bữa | Gợi ý tối đa `2` quán/bữa trong bán kính `2` km cùng cụm | đã sửa lỗi quán đóng buổi tối/trưa |
| Bảng ảnh lịch | **`47` ảnh** tự lưu trên máy chủ | Hiển thị ảnh trên thẻ lịch và PowerPoint (`18` quán cà phê mới dùng ảnh dự phòng từ bài kho) | trước là `45/47` |
| Bảng toạ độ bản đồ lịch | **`63` điểm** có vị trí hợp lệ (`63/65` mục) | Vẽ ghim và **đường nét đứt** nối thứ tự điểm trên bản đồ Esri `3` lớp | thiếu Không gian lưu niệm Lê Bá Đảng và AEON Mall |
| Bản đồ lịch trình | Nền **Esri** `3` lớp, ẩn dòng ghi nguồn, vẽ đường nét đứt + đồng bộ 2 chiều | Chuyển Sáng/Tối đồng bộ với Mẫu 3, phản hồi trực quan khi bấm lịch hoặc ghim | trước dùng OSM một lớp sáng |
| Bộ xuất PowerPoint (`.pptx`) | `3` bảng màu, `9` bố cục, chống tràn `3` tầng, cắt ảnh trung tâm; nút nhanh (`0đ`) + cấu hình gọi AI mặc định tắt (`use_llm: false`, hạn `30 giây` nếu mở) | Đẹp, không vỡ khung, có trang chỗ ở và giữ nguyên cảnh báo `112` | bản thuần code mặc định ổn định và `0` đồng |
| Bộ xuất Word (`.docx`) | Xuất từ bộ nhớ JSON của Sổ tay chuyến đi với **`0 USD`**, tên khu vực lưu trú bằng tiếng Việt | Thay thế cho `.ics` và `In / Lưu PDF` đã loại bỏ; Hồ sơ theo chủ đề đã gỡ từ `08/12` | dùng chung khoá `2` lượt xuất song song |

## Đã so

- **Chọn khu ở theo buổi tối:** ưu tiên buổi tối đạt `10/10` trên lượt đánh giá so với `8/10` khi đếm điểm tối ngang điểm ngày.
- **Chữa lệch bữa ăn (`23/11`, `0 USD`):** gắn dấu không hợp bữa loại bỏ hoàn toàn tình trạng gợi ý quán bán tối vào bữa trưa (`766/960 → 0/960` tổ hợp biểu mẫu) và loại Cơm Tấm Okla khỏi bữa tối (`504/960 → 0/960`).
- **PowerPoint mới (`n = 24`) & nâng cấp Slide Designer (`n = 10`):** chuyển từ bản cũ `0%` sạch bố cục (`277` tràn chữ) lên **`100%` sạch tràn** ở cả bản code (`p50/p95 = 0,211s / 0,358s`, `0 USD`) lẫn AI (`low`, hạn **`30 giây`**, `p50 = 16,00s`, giữ tiền tố tĩnh ăn `96–98%` bộ nhớ đệm); loại bỏ mức suy luận `medium` (chậm gần gấp đôi) và bản rút gọn lời dặn (rớt bộ nhớ đệm về `0`).
- **Kiểm xuất Chương 4 & đồng bộ hậu Chương 4 (`09/12`):** kiểm tra `16/16` tệp `.pptx` và `.docx` qua `14` kịch bản nhiều lượt ở Chương 4 đạt **`16/16` đúng tên và thứ tự điểm**; bản vá hậu Chương 4 giữ nguyên **`16/16`** sau kiểm tra, đồng bộ đổi buổi mưa Đại Nội Huế sang **Bảo tàng Cổ vật Cung đình Huế** (đủ giờ mở cửa, mô tả và giữ nguồn khi hoàn tác) và chuyển tên khu vực lưu trú trong `.docx` sang tiếng Việt (**`0`** mã khu vực thô bị lọt).

## Giới hạn đã biết

- **Còn `2` mục trong bảng hoạt động chưa có toạ độ trên bản đồ lịch (`63/65`):** Không gian lưu niệm Lê Bá Đảng và AEON Mall Huế; còn `10/176` chỗ ở chưa có toạ độ nên bản đồ hiển thị `166/176` cơ sở (đủ `40/40` homestay).
- **40 homestay mới chưa có ảnh riêng** và không bịa giá phòng / SĐT; một số quán nguồn bản đồ mở không có giờ mở cửa rõ nên người dùng vẫn cần tự kiểm lại trước khi đi.
- **Đường nối nét đứt trên bản đồ lịch biểu diễn thứ tự tham quan**, không phải chỉ dẫn đường bộ từng ngã rẽ.

## Chi tiết để tra

- **Phân bố `176` cơ sở lưu trú:** `136` khách sạn (`121` trung tâm, `5` phía tây, `10` ven biển; `70` cơ sở có ảnh, nhóm `4–5` sao đạt `24/24`) + `40` homestay sạch (`28` trung tâm, `5` phía tây, `2` ven biển bắc, `5` phía nam). Trên bản đồ toàn trang có `166` chỗ ở có vị trí (gồm đủ `40/40` homestay).
- **Đếm `7` quán có dấu không hợp bữa:** Bún bò Bà Nga, Bánh mì Trường Tiền O Tho, Quán Bánh Chi (tránh bữa trưa); Bún bò O Nhơn, Cơm hến - bún hến Lành, Quán Nhỏ (tránh cả trưa và tối); Cơm Tấm Okla (tránh bữa tối).

**Bài sau (bài 31):** sửa lịch bằng lời: model trích danh sách lệnh ở mức suy luận thấp, chương trình áp lệnh và kiểm `25` luật.

<details>
<summary>Nguồn (để giữ bài đúng — anh không cần đọc)</summary>

- **Lưu trú `176` cơ sở, `40` homestay, `166` có vị trí & đúng `2` nút:** `backend/llm/itinerary_lodging.py`, `backend/llm/lodging_recommendations.py`, `backend/api/routes/portal.py`, `frontend/src/TheKhachSan.jsx` (`ALLOWED_BOOKING_HOSTS = {"www.google.com"}`, `2` nút *Tìm giá* và *Xem bản đồ*), `frontend/src/ChoO.jsx`, `frontend/src/LenKeHoach.jsx`, `data/cao_huetripo_homestay_2026-11-30/bang_luu_tru_lich_v8_homestay.json`.
- **Quán ăn & bữa hợp giờ:** `backend/llm/itinerary_dining.py` (`SO_QUAN`, `KM_TOI_DA`, `an_uong`), `backend/config/settings.yaml` (`lich_trinh_bang_quan`).
- **Ảnh lịch `47`, toạ độ lịch `63`, nền bản đồ Esri `3` lớp & đường nét đứt 2 chiều:** `backend/config/settings.yaml` (`lich_trinh_bang_v2: diem_v17.json`, `lich_trinh_toa_do: diem_toa_do_v12.json`, `bang_anh_v10.json`), `backend/core/constants.py`, `frontend/src/BanDoLich.jsx` (`attributionControl: false`, `L.polyline(..., { dashArray: "6 6" })`, `onSelectItem` / `activeItemKey`), `frontend/src/nguonBanDo.js`.
- **Xuất `.pptx`, `.docx` tiếng Việt & đổi buổi mưa Đại Nội:** `backend/config/settings.yaml` (`slide_designer_cfg.use_llm: false`, `timeout_seconds: 30`), `backend/llm/slide_designer.py`, `backend/api/canonical_itinerary.py`, `backend/api/pptx_export.py`, `backend/api/pptx_canvas.py`, `backend/core/pptx_deck.py`, `backend/api/routes/export.py` (tên khu vực tiếng Việt `.docx`), `backend/api/routes/handbook.py`, `backend/llm/schedule_edit/` (đổi mưa Đại Nội sang Bảo tàng Cổ vật Cung đình Huế), `frontend/src/LichV2.jsx`.
- **Tổng hợp đối chiếu:** `session_prompt/HIEN_TRANG.md`, `report_agent/2026-12-08/` (Phần 1), `report_agent/2026-12-09/TONG_HOP_THUC_NGHIEM_CHUONG4.md`, `TONG_HOP_GOI_VA_PA2_HAU_CHUONG4.md`.

</details>
