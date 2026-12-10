# Bài 6 — Kiến trúc: các khối, vì sao đặt như vậy, và khi một khối hỏng thì sao

*Cập nhật 10:15, ngày 10/12/2026 · khớp hiện trạng hệ thống (`75` tính năng mở, `10` tắt; kho `269` bài / **`9.540` đoạn**; bảng hoạt động `65` mục / `63` toạ độ lịch / `47` ảnh lịch; bảng lưu trú **`176` cơ sở** gồm `136` khách sạn và `40` homestay; model OpenAI đang chạy là `gpt-6-luna` trả chữ dần; kiến trúc `5` tầng ghi nhận `1` ngoại lệ tầng và `8` chỗ nhập chéo nội bộ được ghim trong danh sách kiểm ranh giới; **`24` đường API + cổng kiểm sức khoẻ + trang chủ (`26` điểm vào HTTP)**, cổng sức khoẻ trả `503` khi hỏng; **`138` file test / `1.499` hàm kiểm**) · các mốc trước: Nguồn.*

**Bài trước đã biết:** người dùng thấy bảy trang trên giao diện Mẫu 3; ở khung Trợ lý họ gõ câu hỏi hoặc gửi ảnh và nhận câu trả lời có nguồn.
**Bài này thêm:** phía sau màn hình có những khối nào, một câu hỏi đi qua chúng theo thứ tự nào, **vì sao** các khối được đặt như vậy, và **một khối hỏng thì sao**. Bài mở bằng vài khái niệm về trang web và máy chủ, giảng từ đầu.

## Ý chính

- Hệ thống có **năm khối**: giao diện trong trình duyệt, máy chủ, cơ sở dữ liệu tìm kiếm (Qdrant), kho cùng các bảng dữ liệu, và các dịch vụ bên ngoài (model viết, thời tiết, tìm web).
- **Máy chủ là trung tâm, tổ chức theo 5 tầng một chiều và tách ba vai qua cấu trúc hành trình chuẩn.** Toàn bộ mã nguồn máy chủ đi từ tầng lõi lên tầng giao tiếp và vận hành (với **`1` ngoại lệ tầng** và **`8` chỗ nhập chéo nội bộ** được ghim rõ để kiểm soát, không tự ý mở rộng). Bên trong máy chủ tách ranh giới: phần hỏi đáp & lập lịch chỉ đọc kho và bảng chuẩn; phần xuất **PowerPoint (`.pptx`)** và **Sổ tay Word (`.docx`)** nhận cấu trúc hành trình / JSON đã chuẩn hoá dùng chung khoá giới hạn xử lý song song; phần gợi ý chỗ ở dùng `2` nút tìm kiếm xác định (`Google Khách sạn` và `Google Maps`) không gọi model. Đã bỏ hoàn toàn phần xuất `.ics`, và từ `08/12/2026` đã tắt tính năng **Hồ sơ theo chủ đề** ở ứng dụng chính (bài 44).
- Chỉ **bốn thứ** được gửi ra ngoài từ máy chủ: lời gọi model viết (`gpt-6-luna` OpenAI đang chạy), ảnh hỏi bằng ảnh, yêu cầu dự báo thời tiết, câu tra web. Tìm trong kho chạy trọn trên máy của dự án.
- Một câu hỏi đi qua sáu bước: xếp loại câu, tìm, ghép ngữ cảnh, model viết, kiểm, hiện (`gpt-6-luna` trả chữ dần nên hiện chữ trong lúc viết rồi kiểm trích dẫn từng câu ở cuối). Ở ví dụ chính: 3,7 giây, trong đó model viết chiếm phần lớn thời gian.
- Khi có thứ hỏng, hệ thống xử lý theo **hai tầng**. Khối chính hỏng (model viết, Qdrant, chỉ mục): dừng và nói thật, bằng lời báo kèm nút **"Thử lại"** (cổng kiểm tra sức khoẻ trả mã `503` khi Qdrant chưa sẵn sàng, kiểm tra lại định kỳ mỗi `10` giây). Khối phụ hỏng (xếp loại câu, thời tiết, tìm web): bỏ phần đó và trả lời tiếp.

## Từ dùng trong bài

| Tên trong bài | Tên gốc | Nghĩa |
|---|---|---|
| trình duyệt | **browser** | chương trình trên máy của người dùng để mở trang web (Chrome, Safari…) |
| giao diện | **frontend** | phần của ứng dụng chạy trong trình duyệt: các trang, nút bấm, ô gõ |
| máy chủ | **backend**, **server** | chương trình chạy trên máy của dự án, nhận yêu cầu từ giao diện và làm mọi việc phía sau |
| dịch vụ bên ngoài | **external service**, **API** | chương trình của một bên khác, chạy trên máy của họ; muốn dùng thì gửi yêu cầu qua mạng |
| khoá | **API key** | một chuỗi bí mật, như mật khẩu, mà dịch vụ bên ngoài cấp cho dự án để biết ai đang gọi và tính tiền ai |
| hạn giờ | **timeout** | thời gian chờ dài nhất cho một lần gọi; quá thì coi như lần gọi đó lỗi |
| bộ nhớ của máy chủ | **RAM**, **in-memory** | chỗ máy chủ giữ dữ liệu trong lúc đang chạy; tắt hay khởi động lại máy chủ là mất |
| sổ số đo | **log**, **metrics** | file ghi mỗi lượt hỏi một dòng số: thời gian từng bước, tiền, kết cục |

## Trình duyệt, máy chủ, và dịch vụ bên ngoài: ai ở đâu

Phần này dành cho người chưa làm trang web bao giờ. Năm ý dưới đây là đủ để đọc cả bài.

**Một ứng dụng web có hai nửa chạy trên hai máy khác nhau.** Nửa thứ nhất là giao diện, chạy trong trình duyệt, trên máy của người dùng. Nửa thứ hai là máy chủ, chạy trên máy của dự án. Người dùng gõ câu hỏi và bấm gửi; giao diện gửi câu hỏi đó qua mạng tới máy chủ, rồi chờ. Máy chủ làm việc và gửi kết quả về; giao diện vẽ kết quả lên màn hình.

**Thứ gì nằm ở giao diện thì người dùng xem được và sửa được.** Trình duyệt nào cũng cho người dùng mở xem chương trình của trang đang chạy và đổi nó. Thứ nằm ở máy chủ thì người dùng không chạm tới được. Ý này quyết định nhiều lựa chọn ở dưới.

**Máy chủ không tự làm hết mọi việc; có việc nó phải nhờ bên ngoài.** hue_rag không có model viết của riêng mình. Mỗi lần cần viết, máy chủ gửi một yêu cầu qua mạng tới máy của hãng model (`gpt-6-luna` qua OpenAI), kèm khoá của dự án, rồi chờ câu trả lời. Dự báo thời tiết và tìm web cũng vậy. Nhờ bên ngoài thì có ba điều phải chấp nhận: phải chờ, phải trả tiền (với model và tìm web), và **bên đó có thể hỏng** vào lúc mình đang cần. Vì vậy mỗi lần gọi ra ngoài đều có một hạn giờ.

**Máy chủ là một chương trình chạy liên tục.** Nó được bật lên một lần rồi chạy suốt, chờ câu hỏi. Lúc bật, nó nạp sẵn và kiểm một số thứ đúng một lần: nạp model embedding, nối tới Qdrant, so kho với chỉ mục, đọc file cấu hình. Riêng cổng kiểm tra sức khoẻ hiện nay kiểm tra lại kết nối Qdrant theo chu kỳ `10` giây để kịp phát hiện khi Qdrant ngừng giữa chừng và báo mã chưa sẵn sàng (`503`). Khởi động lại máy chủ vẫn xoá sạch dữ liệu đang giữ trong bộ nhớ tạm của máy chủ (cuộc trò chuyện, lịch đang mở, câu trả lời và tệp JSON đệm).

**Chữ của câu trả lời được gửi dần.** Với model `gpt-6-luna` đang chạy mặc định, máy chủ mở một đường nối với trình duyệt và gửi từng phần ngay khi model sinh chữ: dòng trạng thái, tên các bài đang tìm, rồi từng đoạn chữ, nguồn và công cụ đã dùng. Cuối lượt, máy chủ kiểm tra lại mã trích dẫn từng câu; nếu vi phạm thì thu hồi chữ vừa hiện và báo rõ.

## Năm khối của hệ thống

```mermaid
flowchart LR
  U["Giao diện<br/>trong trình duyệt"] <--> S["Máy chủ (5 tầng)"]
  S <--> Q["Qdrant<br/>9.540 đoạn đã lập chỉ mục"]
  K["Kho 269 bài<br/>+ các bảng dữ liệu"] --> S
  S <--> M["Model viết OpenAI<br/>gpt-6-luna"]
  S <--> X["Thời tiết, tìm web<br/>(bên ngoài)"]
```

| Khối | Làm gì | Làm bằng gì | Chạy ở đâu |
|---|---|---|---|
| **Giao diện** | bảy trang người dùng thấy theo giao diện Mẫu 3 (bài 5) | React, đóng gói bằng Vite; bản đồ bằng Leaflet + nền Esri `3` lớp | trình duyệt của người dùng |
| **Máy chủ** | nhận câu hỏi, tìm, gọi model, chạy công cụ, kiểm trích dẫn, xếp lịch, dựng PowerPoint (`.pptx`) và Sổ tay Word (`.docx`), ghi sổ số đo | Python, FastAPI; phần hỏi đáp dùng OpenAI Agents SDK / API OpenAI; xuất slide mặc định chạy bản code `0` đồng | máy của dự án |
| **Qdrant** | cất vector của mọi đoạn kèm chữ và thông tin của đoạn đó; trả về `30` đoạn gần câu hỏi nhất | Qdrant, chạy trong một hộp Docker | máy của dự án |
| **Kho và các bảng dữ liệu** | `269` bài viết (`9.540` đoạn); bảng `65` mục hoạt động, `63` toạ độ lịch, `47` ảnh lịch, bảng khoảng cách, **`176` cơ sở lưu trú** (`136` khách sạn + `40` homestay), quán ăn và bảng sự kiện theo ngày | file chữ và file bảng JSON | máy của dự án |
| **Dịch vụ bên ngoài** | model viết (`gpt-6-luna` qua OpenAI đang chạy mặc định; Amazon Bedrock là cấu hình dự phòng đang tắt); dự báo thời tiết (Open-Meteo); tìm web (Serper) | dịch vụ web công khai và hãng AI | máy của các bên đó |

Một model nữa chạy ngay trong máy chủ: model embedding nhỏ (`multilingual-e5-small`), dùng để đổi câu hỏi thành vector `384` chiều (bài 10). Nó chạy trên CPU máy dự án, không gọi ra ngoài.

Máy chủ chỉ gửi ra ngoài bốn thứ: lời gọi model viết (`gpt-6-luna`, gồm cả bóc tham số lập lịch tự do), ảnh của chức năng hỏi bằng ảnh, yêu cầu dự báo thời tiết (không kèm chữ nào của người dùng), và câu tra web (chỉ khi kho đã từ chối cả câu hỏi). Trình duyệt cũng tải các ô nền bản đồ từ máy chủ Esri (ẩn dòng ghi nguồn).

## Một câu hỏi đi qua sáu bước

Ví dụ chính: *"Giá vé tham quan Đại Nội Huế là bao nhiêu?"*. Thời gian dưới đây đo trên một lượt hỏi thật.

| Bước | Ai làm | Việc | Thời gian |
|---|---|---|---|
| 1. Xếp loại câu | model, một lần gọi ngắn | câu này thuộc tuyến "về Huế" (bài 22) | `~0,74` giây, chạy song song với các bước 2–4 |
| 2. Tìm | máy chủ, model embedding, Qdrant | chọn `10` đoạn trong kho bằng RRF `k = 60` (bài 13) | `~0,04` giây |
| 3. Ghép ngữ cảnh | máy chủ | xếp `10` đoạn thành `10` khối có số nguồn (bài 15) | dưới `0,01` giây |
| 4. Viết | model viết (`gpt-6-luna`) | đọc `10` đoạn, viết câu trả lời có số nguồn cấp từng câu | `~3,63` giây (chiếm phần lớn thời gian chờ) |
| 5. Kiểm | máy chủ | kiểm luật số nguồn; đạt thì chốt dòng **Nguồn tham khảo** và **Công cụ đã dùng**; hỏng thì rút câu trả lời (bài 16) | dưới `0,01` giây |
| 6. Hiện | giao diện | vẽ chữ chạy dần trong lúc nhận, sau đó gắn nguồn/ảnh nếu có | ngay khi nhận từng gói dữ liệu |

Hai điều đọc được từ bảng:

- **Gần như toàn bộ thời gian chờ là model viết.** Phần chương trình tự chạy trên máy dự án (tìm, ghép, kiểm) chưa tới `0,1` giây.
- **Bước xếp loại chạy song song** với việc tìm và viết nên không cộng thêm toàn bộ thời gian chờ ở câu hỏi về Huế.

## Quyết định và lý do

### 1. Vì sao mọi việc của câu trả lời nằm ở máy chủ, mà giao diện không gọi thẳng model?

- **Đã chọn:** giao diện chỉ nói chuyện với máy chủ của dự án. Chỉ máy chủ gọi model, Qdrant và các dịch vụ bên ngoài.
- **Vì sao:** gọi hãng model phải kèm khoá bí mật của dự án; khoá đặt ở giao diện thì ai mở trang cũng lấy được. Mọi luật gốc của đồ án ("chỉ trả lời từ kho", "kiểm số nguồn", giới hạn tần suất) cũng phải nằm ở máy chủ nơi người dùng không sửa được.
- **Cách khác:** giao diện gọi thẳng hãng model (chưa thử; hở khoá và mất kiểm soát nguồn).
- **Cái giá:** máy chủ ngừng thì ô hỏi đáp, lập lịch và xuất tài liệu ngừng theo, dù trang web tĩnh vẫn mở được.

### 2. Vì sao khối chính hỏng thì dừng và báo, còn khối phụ hỏng thì trả lời tiếp?

- **Đã chọn:** khối chính lỗi (model viết, Qdrant) thì lượt hỏi dừng, người dùng thấy lời báo và nút **"Thử lại"**; khối phụ lỗi (thời tiết, tìm web, xếp loại câu) thì giữ an toàn (không bịa số thời tiết, không bịa web, coi mặc định là câu về Huế) và đi tiếp.
- **Vì sao:** không thể trả lời có nguồn nếu mất Qdrant hoặc model viết; ngược lại mất dự báo thời tiết hay phân loại sai một câu về Huế không đáng làm chết cả lượt.
- **Cách khác:** báo lỗi cả lượt khi bất kỳ khối phụ nào hỏng (chưa thử; sẽ giảm độ ổn định không cần thiết).
- **Cái giá:** câu trả lời có thể thiếu một phần thông tin phụ kèm dòng báo chưa lấy được thời tiết hoặc chưa tra được web.

### 3. Vì sao dịch vụ bên ngoài lỗi thì máy chủ không âm thầm gọi lại nhiều lần, và không tự đổi sang model khác?

- **Đã chọn:** không tự động chuyển sang hãng model dự phòng khi hãng chính lỗi; tắt việc tự gọi lại ẩn trong thư viện chuẩn; chỉ gọi lại đúng `1` lần khi nhà cung cấp model báo lỗi tạm thời phía máy chủ (5xx hoặc rớt kết nối trước khi luồng trả chữ đã bắt đầu phát cho người dùng). Hạn tổng phần viết một lượt hỏi là `45` giây; bộ thiết kế slide AI có hạn riêng `30` giây.
- **Vì sao:** chủ dự án duyệt nguyên tắc không gọi lại âm thầm ở tầng ứng dụng và không dự phòng khác hãng khi chốt chạy OpenAI: khác hãng đòi hỏi đo lại lời dặn và ngưỡng chất lượng (ví dụ khi thử đổi sang model khác trước đây, bước xếp loại từng xếp nhầm `2` đến `4` trên `56` câu so với `0/56` ở `gpt-6-luna`), còn nếu gọi lại sau khi chữ đã chạy ra màn hình sẽ phát trùng chữ.
- **Cách khác:** tự gọi lại nhiều lần khi quá hạn hay tự nhảy hãng khác (chưa làm).
- **Cái giá:** nếu OpenAI trục trặc kéo dài hoặc hết hạn mức, ô hỏi đáp dừng cho tới khi có người đổi cấu hình hoặc khắc phục khoá.

### 4. Vì sao `gpt-6-luna` trả chữ dần rồi kiểm sau, thay vì giữ toàn bộ chữ mới kiểm?

- **Đã chọn:** hệ thống đang chạy thống nhất **`gpt-6-luna` của OpenAI** với chế độ **chữ chạy dần (streaming)**: từng chữ hiện ngay trên màn hình để người dùng đọc sớm, cuối lượt chương trình kiểm tra số nguồn từng câu. Nếu bước kiểm hỏng hoặc có câu mang số lạ bị gỡ, máy chủ gửi tín hiệu thay thế hoặc thu hồi và hiện nút **"Thử lại"**. (Trong bốn ngày đổi tạm sang Claude qua Bedrock cuối tháng 11, do tài khoản thử nghiệm không chạy stream chữ dần nên máy chủ từng áp dụng giữ chữ tới khi kiểm xong; nay cấu hình đó đang tắt và giữ làm dự phòng.)
- **Vì sao:** phép đo trên trình duyệt với `gpt-6-luna` cho thấy chữ đầu tới sớm hơn (`~1,23` giây trung vị), giúp người dùng không phải nhìn màn hình đứng yên `15–25` giây ở câu hỏi dài.
- **Cách khác:** giữ kín toàn bộ câu trả lời tới khi kiểm nguồn xong mới hiện một lần trên mọi model (bỏ cho đường `gpt-6-luna` vì làm tăng cảm giác chờ lâu).
- **Cái giá:** trong một số ít lượt vi phạm luật trích dẫn ở cuối luồng, chữ đang hiện dở trên màn hình sẽ bị thu hồi và thay bằng câu báo lỗi kèm nút **"Thử lại"**.

### 5. Vì sao khi kho và chỉ mục lệch nhau, máy chủ từ chối mọi câu hỏi?

- **Đã chọn:** lúc bật, máy chủ đối chiếu dấu kiểm của kho `269` bài và chỉ mục `9.540` đoạn trong Qdrant; nếu lệch nhau, máy chủ vẫn lên nhưng mọi câu hỏi trả về `"Dữ liệu tra cứu cần được lập chỉ mục lại."`.
- **Vì sao:** đảm bảo tuyệt đối luật "chỉ trả lời từ kho hiện hành" — không để một chỉ mục cũ trả lời sai giá vé hay giờ mở cửa vừa sửa trong bài viết (bài 12).
- **Cách khác:** trả lời tạm bằng chỉ mục cũ kèm cảnh báo (không làm).
- **Cái giá:** sửa bài kho mà quên chạy bước cập nhật chỉ mục thì lần bật sau ô hỏi đáp dừng tới khi lập chỉ mục lại.

## Nếu… thì sao

Một tình huống kể trọn. Giả sử Qdrant ngừng chạy giữa lúc máy chủ đang phục vụ. Người dùng ở Trang chủ, Bản đồ hay Chỗ ở vẫn duyệt dữ liệu bình thường; nhưng khi ai đó gửi câu hỏi mới không trúng bộ nhớ câu trả lời `24` giờ, máy chủ nhận lỗi từ Qdrant và trả `"Hệ thống tra cứu tạm thời không khả dụng."` kèm nút **"Thử lại"**. Đồng thời, cổng kiểm tra sức khoẻ `/health` (nhờ cơ chế kiểm tra định kỳ mỗi `10` giây) chuyển sang báo chưa sẵn sàng (`503`) để hệ thống giám sát bên ngoài phát hiện ngay. Khi bật lại Qdrant, máy chủ tự phục hồi cho câu hỏi tiếp theo.

| Nếu | Người dùng thấy gì | Muốn hết lỗi thì ai làm gì |
|---|---|---|
| hãng OpenAI lỗi hoặc phần viết quá `45` giây | *"Không thể tạo câu trả lời vào lúc này."* và nút **"Thử lại"** | người dùng bấm **"Thử lại"**; sập lâu thì người vận hành kiểm khoá hoặc đổi cấu hình |
| Qdrant ngừng giữa lúc máy chủ đang chạy | *"Hệ thống tra cứu tạm thời không khả dụng."* ở câu mới; cổng sức khoẻ trả `503` (cập nhật trong `10` giây); câu đã nhớ `24` giờ vẫn trả | người vận hành bật lại Qdrant; máy chủ tự hồi |
| Qdrant tắt sẵn lúc khởi động máy chủ | cổng sức khoẻ trả `503`; hỏi đáp và danh sách bài Khám phá báo lỗi | bật Qdrant rồi **khởi động lại máy chủ** |
| kho đã sửa mà chỉ mục chưa cập nhật lúc khởi động | *"Dữ liệu tra cứu cần được lập chỉ mục lại."* | tắt máy chủ, chạy cập nhật chỉ mục (bài 12), rồi bật lại |
| dịch vụ phụ hỏng (thời tiết, tìm web, xếp loại câu) | vẫn có câu trả lời; thiếu phần phụ kèm dòng báo rõ (ví dụ *"Mình chưa tra được web lúc này."*) | tự hồi khi dịch vụ ngoài chạy lại |
| máy chủ khởi động lại giữa cuộc trò chuyện | lịch và cuộc hội thoại mất trong bộ nhớ máy chủ; sửa lịch không nhận diện lịch cũ | người dùng tải lại trang và xếp lại lịch (riêng Sổ tay có JSON đệm trong cùng phiên trước khi khởi động lại) |

## Dễ nhầm

- **"Hệ thống chậm vì tìm trong kho lâu."** Không. Bước tìm mất khoảng `0,04` giây; thời gian chờ nằm ở model viết.
- **"Máy chủ hiện tại chạy Claude giữ chữ và tạm dừng `gpt-6-luna`."** Sai — đó là trạng thái tạm thời cuối tháng 11; hệ thống hiện chạy thống nhất **`gpt-6-luna` của OpenAI** với chữ chạy dần, còn Bedrock chỉ là cấu hình dự phòng tắt.
- **"Kiến trúc phân tầng có `0` ngoại lệ và `0` nhập chéo nội bộ."** Chưa hẳn `0`: phép kiểm tự động hiện ghim sẵn **`1` ngoại lệ tầng** (giữa bước kiểm cập nhật kho và lớp truy xuất) cùng **`8` chỗ nhập chéo nội bộ** để kiểm soát không phát sinh thêm.

## Câu hỏi tự kiểm

Thử trả lời bằng lời của mình trước khi bấm mở đáp án.

<details>
<summary>1. Vì sao giao diện không gọi thẳng OpenAI cho nhanh?</summary>

Gọi model cần khoá bí mật của dự án và cần thực thi các luật kiểm trích dẫn, giới hạn lượt; giao diện chạy trên trình duyệt người dùng nên mọi bí mật và kiểm tra bắt buộc nằm ở máy chủ.

</details>

<details>
<summary>2. Với `gpt-6-luna` đang chạy mặc định, bước kiểm trích dẫn chạy trước hay sau khi chữ hiện trên màn hình?</summary>

Chạy sau khi chữ phát dần để người dùng đọc được sớm (`~1,23` giây có chữ đầu); nếu cuối lượt kiểm phát hiện sai luật nguồn thì máy chủ rút lại phần chữ đã phát và hiện nút **"Thử lại"**.

</details>

<details>
<summary>3. Khi Qdrant ngừng giữa chừng, cổng kiểm tra sức khoẻ `/health` có tiếp tục trả "ok" mãi không?</summary>

Không. Hiện tại cổng sức khoẻ kiểm tra kết nối Qdrant theo bộ nhớ đệm `10` giây và trả mã `503` khi hỏng.

</details>

<details>
<summary>4. Kiến trúc 5 tầng của máy chủ tổ chức theo thứ tự nào và còn ngoại lệ nào không?</summary>

Đi một chiều từ dưới lên: lõi (`core`) → truy xuất (`retrieval`) → mô hình (`llm`) → cổng giao tiếp (`api`) → vận hành (`ops`), hiện ghim **`1` ngoại lệ tầng** và **`8` chỗ nhập chéo nội bộ** trong bộ kiểm ranh giới.

</details>

## Cấu hình đang chạy

| Mục | Giá trị | Dùng để làm gì, vì sao là giá trị này | Đã thử giá trị khác chưa |
|---|---|---|---|
| Ngôn ngữ & khung máy chủ | Python + FastAPI + OpenAI Agents SDK | Gọn, đồng nhất giữa hỏi đáp, bóc tham số và thiết kế slide | — |
| Model viết mặc định | OpenAI **`gpt-6-luna`** (chữ chạy dần; `reasoning_effort` `medium` cho hỏi đáp chính, `low` cho sửa lịch, Hồ sơ & Slide Designer) | Cân bằng chất lượng bám nguồn, tốc độ và chi phí | từng dùng tạm Claude qua Bedrock (nay làm dự phòng tắt) |
| Công tắc tính năng | **`75` mở / `10` tắt** (`84` cờ bool dưới `assistant:` + bật ảnh); `ho_so_chu_de` và nhánh thiết kế slide bằng AI đều đang tắt | Tắt các cơ chế thử nghiệm chưa đạt ngưỡng hoặc đã rút gọn, mở phần tính năng ổn định | nhiều đợt đo A/B từng tính năng |
| Cơ sở dữ liệu tìm kiếm | Qdrant (`hue_full_corpus_7a2_e5_small_384`), `269` bài / **`9.540` đoạn**, vector `384` chiều (`e5-small`) + BM25 + RRF (`k = 60`), giữ `10` đoạn | Kết hợp tìm ngữ nghĩa và từ khoá hoàn toàn trên máy dự án | giữ nguyên sau khi thử bỏ rerank model |
| Các hạn giờ chính | `45` giây phần viết · `45` giây mục web · **`30` giây** Slide Designer AI · `30` giây Qdrant · `20` giây nhận ảnh · `10` giây xếp loại câu / sửa lịch · `5` giây tìm web · `3` giây thời tiết | Chặn treo luồng khi dịch vụ ngoài chậm | nâng Slide Designer từ `20s` lên `30s` |
| Cổng API & kiểm sức khoẻ | **`24` đường API + cổng kiểm sức khoẻ + trang chủ (`26` điểm vào HTTP)** (`503` khi degraded, kiểm Qdrant định kỳ `10` giây); bỏ đường `.ics`, thêm đường đổi lịch ngày mưa | Đủ giao tiếp cho 7 trang, xuất `.pptx` và `.docx` | trước có đường `.ics` nay trả `404` |
| Bộ nhớ máy chủ & giới hạn tải | Hội thoại **`5` lượt** (`30` phút, tối đa `500` cuộc); bộ nhớ câu trả lời `24` giờ; bộ nhớ JSON cho Sổ tay; trần kết nối đồng thời `64`, khoá `2` lượt xuất file/ảnh song song, `20.000` IP theo dõi | Giữ ổn định khi có nhiều lượt cùng lúc, tránh tốn lại chi phí model khi tải lại Sổ tay trong phiên | — |
| Ranh giới & kiểm tự động | Kiến trúc `5` tầng (`core → retrieval → llm → api → ops`), **`138` file test (`1.499` hàm kiểm)**; `1` ngoại lệ tầng + `8` chỗ nhập nội bộ có ghi nhận | Ngăn phụ thuộc vòng và lọt lỗi khi nhiều phiên cùng sửa code | chưa có bộ chạy test JS tự động ở frontend |

## Bốn thứ được gửi ra ngoài

| Thứ ra ngoài | Gửi đi đâu | Gửi những gì |
|---|---|---|
| lời gọi model viết (`gpt-6-luna`) | OpenAI | lời dặn, câu hỏi, lịch sử tối đa `5` lượt gần nhất, `10` đoạn kho và kết quả công cụ |
| ảnh hỏi bằng ảnh | OpenAI | ảnh người dùng gửi đã thu nhỏ cạnh dài `1.024` điểm ảnh (ảnh gốc tối đa `10 MB`) |
| yêu cầu dự báo thời tiết | Open-Meteo | toạ độ cố định trung tâm Huế (xin dự báo `7` ngày; không gửi chữ của người dùng) |
| câu tra web | Serper | câu hỏi đã lọc thông tin liên hệ và thêm ngữ cảnh Huế (chỉ gọi khi kho từ chối cả câu) |

Tìm kiếm trong kho (`e5-small`, Qdrant, BM25) chạy hoàn toàn trên máy chủ dự án. Phía trình duyệt tải trực tiếp các ô nền bản đồ từ dịch vụ **Esri** `3` lớp.

## Mọi tình huống hỏng của bài này

Xem thêm bảng tình huống ở bài 5 và bảng tổng hợp ở mục "Nếu… thì sao" phía trên. Riêng phần xuất tài liệu: bản xuất PowerPoint mặc định chạy thẳng bản code `0` đồng (~`0,25` giây) để ổn định và không phụ thuộc model; khi phần Sổ tay gặp mục chưa ghi được, giao diện hiện nhãn **"Mục chưa ghi được"** và cho phép bấm **"Thử lại"**.

## Giới hạn đã biết

- **Một máy, một tiến trình bộ nhớ dùng chung:** khởi động lại máy chủ làm mất lịch đang mở, lịch sử hội thoại và bộ nhớ đệm JSON (chưa lưu xuống cơ sở dữ liệu bền vững).
- **Cổng giới hạn lượt (`rate_limit`) tắt mặc định khi chạy thử trên máy cá nhân** và bật bằng biến môi trường khi đưa lên máy chủ chia sẻ (`MAX_TRACKED_IPS = 20.000`, trả `Retry-After` trên mã `429`).
- **Kiểm tra ranh giới kiến trúc còn `1` ngoại lệ tầng và `8` chỗ nhập chéo nội bộ** được ghim trong danh sách cho phép để tránh vỡ cấu trúc khi dọn dần.
- **Chưa có bộ test runner JavaScript tự động phía trình duyệt** (`138` file test hiện tại kiểm toàn bộ tầng Python và API).

## Chi tiết để tra

- **Thống kê chi phí OpenAI:** sổ số đo gom đủ `5` nguồn gọi có phí (`tro_ly_hue` chat, hỏi bằng ảnh `anh`, Sổ tay `so_tay`, Hồ sơ `ho_so`, và `slide_designer`).
- **Tài sản & bảng dữ liệu chuẩn:** `65` mục hoạt động (`41` điểm tham quan + `22` quán cà phê + `2` mục tối là AEON Mall và công viên ven sông), `63` toạ độ bản đồ lịch, `47` ảnh lịch, **`176` cơ sở lưu trú** (`136` khách sạn + `40` homestay), bản đồ toàn trang `41` điểm + `55` quán + `166` chỗ ở (`40/40` homestay).
- **`24` đường API + cổng kiểm sức khoẻ + trang chủ (`26` điểm vào HTTP):** gồm nhóm hội thoại/chat (`conversation/new`, `chat`, `chat/stream`), ảnh (`anh/ung_vien` GET/POST), phản hồi (`feedback`, `bao_sai`), cổng dữ liệu (`kham_pha`, `kham_pha/bai`, `thoi_tiet`, `tinh_nang`, `lich_mau`, `ban_do`, `cho_o`), xuất PowerPoint (`lich/pptx` GET/POST), Sổ tay (`so_tay`, `so_tay/docx`), hoàn tác & đổi lịch mưa (`lich/hoan_tac`, `lich/doi_mua`), theo dõi (`theo_doi`), cổng kiểm sức khoẻ (`/health`), trang chủ (`/`), cùng 3 đường Hồ sơ (`ho_so/chu_de`, `ho_so`, `ho_so/docx`) còn trong router nhưng đã tắt ở cấu hình mặc định từ `08/12/2026`. Đường `/api/lich/ics` đã bị xoá và trả `404`.

**Bài sau (bài 7):** bắt đầu chặng 2, giai đoạn chuẩn bị kho: `269` bài viết về Huế được thu thập, kiểm tra và tổ chức ra sao.

<details>
<summary>Nguồn (để giữ bài đúng — anh không cần đọc)</summary>

- **Cấu hình & model đang chạy:** `backend/config/settings.yaml` + `backend/core/settings_loader.py` (`provider: openai`, `model: gpt-6-luna`, **`75` mở / `10` tắt** gồm `ho_so_chu_de: false`, `slide_designer_cfg.use_llm: false`, `slide_designer_cfg.timeout_seconds: 30`, `lich_trinh_bang_v2: diem_v17.json`, `lich_trinh_toa_do: diem_toa_do_v12.json`).
- **Kiến trúc 5 tầng, kiểm ranh giới & số lượng test:** `backend/tests/test_boundaries.py` (`ALLOWED_LAYER_VIOLATIONS` gồm `("ingestion/verify_incremental_update.py", "retrieval.full_corpus")`, `ALLOWED_PRIVATE_IMPORTS` gồm `8` mục across `nearby_places.py`, `place_comparison.py`, `topic_profiles.py`, `weather_alternatives.py`), đếm `backend/tests/test_*.py` (`138` file, `1.499` hàm kiểm gồm `1.491` `def test_` + `8` `async def test_`), `backend/api/conversations.py` (`MAX_TURNS = 5`), `backend/llm/itinerary_lodging.py` (`ALLOWED_OTA_HOSTS = {"www.google.com"}`).
- **Đồng bộ `10/12/2026`:** đối chiếu trực tiếp `main @ eb0122b1` (`0 USD`).
- **Tổ chức module máy chủ theo tên tiếng Anh chuẩn:** `backend/core/{constants,debug_trace,pptx_contract,pptx_deck,prompt_messages,settings_loader}.py`, `backend/retrieval/full_corpus.py`, `backend/llm/{assistant,bedrock_model,generator_openai_full_corpus,itinerary_lodging,itinerary_dining,lodging_recommendations,openai_retry_model,slide_designer,topic_profiles,trip_handbook,weather_forecast,web_fallback}.py` cùng các gói `backend/llm/assistant_parts/`, `backend/llm/schedule_edit/`, `backend/llm/itinerary_v2/`, `backend/llm/generation/`, `backend/api/{app,answer_cache,canonical_itinerary,conversations,health,monitoring,pptx_canvas,pptx_export,pptx_v2,rate_limit,route_deps}.py`, `backend/api/routes/{chat,chat_metrics,chat_stream,export,feedback,handbook,images,portal,profiles,undo}.py`, `backend/ops/preflight.py`.
- **Cổng kiểm sức khoẻ, giới hạn tải & chi phí:** `backend/api/health.py` (`QDRANT_PROBE_TTL_S = 10.0`, `503`), `backend/api/rate_limit.py` (`FILE_DOWNLOAD_PATHS`, `MAX_TRACKED_IPS = 20_000`, `Retry-After`), `backend/api/routes/export.py` (`EXPORT_SEMAPHORE(2)`, không còn `/api/lich/ics`), `scripts/dem_chat_metrics.py` (`METRIC_PREFIXES` gồm `chat`, `anh`, `so_tay`, `ho_so`, `slide_designer`).
- **Đóng gói Docker & giới hạn đồng thời:** `deploy/02_dong_goi_va_day_len/docker/{Caddyfile,compose.yml,dong_goi.sh,thu_o_may.sh}` (`--limit-concurrency 64`, `12MB`/`64KB`, `HUE_MO_SO_TAY_HO_SO=1`).
- **Đối chiếu rà giáo trình:** `session_prompt/HIEN_TRANG.md`, `data/danh_gia_carbon_2026-12-03/nhap_06_verifier_thesis.md`.

</details>
