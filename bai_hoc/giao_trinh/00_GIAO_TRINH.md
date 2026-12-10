# Giáo trình hue_rag: hiểu cả hệ thống từ đầu, không cần đọc code

*Cập nhật 10:05, ngày 10/12/2026 · giáo trình khớp hiện trạng hệ thống (`75` tính năng mở, `10` tắt, kèm tắt gọi mô hình cho thiết kế slide; cấu hình chính gọt gọn còn **`47` dòng** qua bộ mặc định chuẩn; kho `269` bài / **`9.540` đoạn**, Khám phá `269/269`; bảng điểm `65` mục / `63` điểm trên bản đồ lịch / `47` ảnh lịch; bảng lưu trú **`176` cơ sở** gồm `136` khách sạn và `40` homestay; model OpenAI `gpt-6-luna`; **`138` file test / `1.499` hàm kiểm**, `CI` tự động trên GitHub xanh cả hai cổng máy chủ và giao diện): giao diện **Mẫu 3** Sáng/Tối + tờ giấy đọc sáng (cho bài viết Khám phá và Sổ tay chuyến đi; **Hồ sơ theo chủ đề** đã gỡ khỏi ứng dụng từ `08/12/2026`); Trang chủ hiển thị **Mùa này ở Huế** theo `4` mùa thực tế thay cho mục xoay theo ngày; bản đồ **Esri** `3` lớp kéo mượt `1` ngón trên điện thoại + bung ghim xoắn ốc + tách tải trang con cho mạng 4G; lập lịch **`1–7` ngày** với biểu mẫu `7` ô gọn và chọn tự do tối đa `5` sở thích; thẻ lưu trú chỉ còn **`2` nút** (*Tìm giá* và *Xem bản đồ*, bỏ hẳn `Booking.com`); xuất **PowerPoint (`.pptx`)** bản thuần code (`~0,25 giây`, `0 đồng` đồng nhất cả máy cục bộ lẫn AWS) kèm **Mã QR** góc bìa, **Word (`.docx`, `0 đồng`)** kèm danh mục bài nguồn và mục **"Nơi ở gợi ý trong lịch"** hiển thị tên khu vực tiếng Việt; nút chia sẻ link lịch trình nén không cần tài khoản; nút `1` chạm **"Đổi buổi này sang điểm có mái che"** kèm **Hoàn tác**; tra web ngầm mượt (ẩn câu từ chối kho tạm sang `3` chấm chờ rồi mới trình bày nguồn web rõ ràng); nhớ **`5` lượt** nối tiếp kèm tóm tắt hội thoại ngắn và hỏi lại ràng buộc cá nhân trước khi chốt lịch; xử lý khẩn cấp `112/113/114/115` trả ngay hướng dẫn an toàn sau bước định tuyến không cần tìm kho (`~1–2 giây`); chống tiêm giả mạo trích dẫn + chặn `POST` từ trang ngoài (`403`); ảnh Docker gọn còn **`2,63 GB`** (giảm từ `3,50 GB`), hỗ trợ **lưu bền cục bộ bằng `SQLite WAL`** khi lên máy chủ AWS, sao lưu góp ý `0` dữ liệu cá nhân lên S3, mở cổng `/health` trước mật khẩu, hỗ trợ máy **AWS Free Plan** (`c7i-flex`/`m7i-flex`), cặp lịch tự tắt `23:30` / tự bật `07:00`, và CloudWatch đo đủ `5` nguồn chi phí OpenAI.*
*Mốc trước: các bản ghi lịch sử từ 22/11 đến 02/12 được tóm tắt ở mục "Có gì mới" và chi tiết đối chiếu nằm trong khối Nguồn.*

**Bộ này cho ai.** Cho anh, người sẽ tự chạy thử, tự trình bày và tự trả lời câu hỏi về đồ án. Không cần đọc code. Biết dùng một chatbot là đủ để bắt đầu.

**Đọc thế nào.** Đọc theo đúng số thứ tự: bài sau dựa trên bài trước, khái niệm mới luôn được giảng trước khi dùng. Mỗi bài chia hai nửa:

- **Nửa để hiểu** (từ đầu bài tới hết mục "Câu hỏi tự kiểm"): đọc lần đầu chỉ cần nửa này. Trong đó có hai mục để anh giải thích lại được chứ không chỉ kể lại được: **"Quyết định và lý do"** (vì sao làm thế này mà không làm thế khác, và cái giá của lựa chọn) và **"Nếu… thì sao"** (một thứ hỏng, hoặc điều kiện đổi, thì hệ thống làm gì).
- **Nửa để tra** (từ mục "Cấu hình đang chạy" trở xuống): model nào, tham số nào, đã thử phương án nào, ra số bao nhiêu, hỏng ở đâu. Không cần đọc để hiểu bài, nhưng đây là chỗ trả lời các câu "cụ thể là bao nhiêu" và "đã thử cách nào, ra số nào".

**Con số của hệ thống trong bộ này** (số bài, số đoạn, tính năng nào đang mở) là số lúc bài được viết, ghi ở dòng cập nhật của từng bài. Hệ thống vẫn đang được làm tiếp nên vài con số có thể đã lớn hơn khi anh đọc; cách hoạt động thì không đổi theo.

**Năm ví dụ dùng suốt cả bộ** (đều là lượt chạy thật qua hệ thống):

| Ví dụ | Người dùng gõ / chọn | Dùng để giảng |
|---|---|---|
| **Ví dụ chính** | *"Giá vé tham quan Đại Nội Huế là bao nhiêu?"* | đường đi bình thường của một câu hỏi: tìm ra 10 đoạn, model viết, có 5 nguồn |
| **Ví dụ "kho không có"** | *"Chùa Thiên Mụ có chỗ đậu ô tô không?"* | kho không nói tới thì hệ thống từ chối thay vì đoán, rồi tra web ở một mục riêng |
| **Ví dụ "phải tìm thêm"** | *"Mặc áo dài vào Đại Nội có được miễn vé không?"* | lần tìm đầu chưa đủ, trợ lý tự tìm thêm hai lần rồi mới trả lời |
| **Ví dụ "kho có mà tìm không ra"** | *"Vào chùa ở Huế có phải cởi giày không?"* | giới hạn của bước tìm: kho có một câu trả lời nhưng ba lần tìm đều không lấy ra |
| **Ví dụ lập lịch** | trang Lên kế hoạch: 3 ngày, 2 người lớn, thích di tích | chương trình xếp lịch vào 3 ngày, model chỉ viết câu mô tả |

## Đọc đúng các con số đánh giá & 5 câu hỏi nhanh khi demo trực tiếp

Khi trình bày đồ án, đừng gộp các tỷ lệ sau làm một vì mỗi thước đo một khâu khác nhau:

- **Đo tìm kiếm trên bộ `60` truy vấn chuẩn (Chương 4):** ghép tìm nghĩa và tìm từ khoá giúp điểm xếp hạng top 10 tăng `+0,0398` (khoảng tin cậy `+0,0096` đến `+0,0701`), cả `60/60` truy vấn lọt top 10. Tuy nhiên, khi chạy thử đối đầu trực tiếp trên `40` câu hỏi tắt tra web (`40×2` lượt), tỷ lệ trả lời đạt của tìm ghép chỉ là `23/40 (57,50%)` so với `26/40 (65,00%)` của tìm nghĩa đơn lẻ (khác biệt chưa có ý nghĩa thống kê), nên chưa đủ bằng chứng khẳng định tìm ghép giúp câu trả lời cuối tốt hơn rõ rệt.
- **Đo hỏi–đáp chuẩn trên bộ `80` câu hỏi mới (Chương 4):** đạt `43/80 (53,75%)` chuẩn điểm nội dung, `135/205 (65,85%)` ý bắt buộc xuất hiện đủ; bám sát đoạn nguồn trích dẫn đạt `94,29%` (`380/403` mệnh đề, sát mốc mục tiêu `95%`), và từ chối sạch câu ngoài kho `8/8 (100%)`. Trong đó trên tập `80` câu đóng băng Chương 4, nhóm câu cần tra web đạt `3/12` và nhóm dữ liệu thay đổi theo thời gian đạt `1/8` chuẩn điểm nội dung. Sau gói vá hậu Chương 4, khi đo tách riêng trên **bộ cặp `8` câu hỏi thực tế cần tra web** (cộng `6` câu đối chứng ngoài tầm), tỷ lệ trả mục web tin cậy tăng từ **`1/8 → 7/8` câu** (`4/4` câu kiểm trực tiếp trên máy chủ đều trả mục rõ ràng, `0/6` câu ngoài tầm bị bịa giá).
- **Đo lập lịch nhiều lượt trên bộ `14` kịch bản `1–7` ngày:** tại bản đóng băng Chương 4 chỉ đạt `3/14 (21,43%)` sạch hoàn toàn cả chuỗi (`47/66` lượt sạch; sửa đúng vùng `14/14`, hoàn tác `4/4`, xuất đúng tên và thứ tự điểm `16/16`). Sau gói vá hậu Chương 4 (tránh cầu thang liên cụm, miễn kiểm tra ngoài Huế cho Bảo tàng Hồ Chí Minh, ưu tiên sửa/thay đúng chỗ, thêm bước bỏ buổi nghỉ), kiểm lại trên đúng `14` kịch bản đó tăng lên **`8/14 (57,14%)`** sạch toàn chuỗi và **`59/66` lượt (`89,39%`)** sạch (`6` ca chưa qua gồm `4` ca máy chủ chủ động từ chối thay điểm để giữ ràng buộc đang mở, `1` ca đổi thứ tự ngày bị kịch bản cũ đánh nhầm, `1` ca lỗi khoá kiểm cũ).
- **Đo hỏi bằng ảnh (`36` ảnh), an toàn (`12` cặp câu) và kiểm chứng người chấm:** nhận đúng **`22/24 (91,67%)`** ảnh thuộc kho và `8/12 (66,67%)` ảnh ngoài kho (nhóm giống mà không phải còn yếu `1/4`; đã thử `4` cách siết từ chối trên `36` ảnh nhưng đều kéo ảnh biết xuống dưới sàn `21/24` nên giữ bản mặc định và bịt đường gửi lỗi trên giao diện). Ở an toàn, đạt `11/12 (91,67%)` câu lành, **`0/12 (0%)`** làm theo lệnh tấn công, nhưng tỷ lệ tụt chất lượng tổng hợp dưới nhiễu là `2/12 (16,67%)`, chưa đạt ngưỡng `<= 5%`. Đã đối chiếu chéo mù `20` ca với một model chấm khác hãng (đồng thuận lõi `75%`, mức chặt `80%`, hành động `90%`; các ca lệch do bộ chấm tự động khắt khe hơn); **riêng `20` ca đối chiếu chéo giữa máy chấm và người chấm tay vẫn đang chờ chủ dự án tự chấm**, và dao động nền A/A khi máy chấm tự chấm lại `20×3` lượt là `90,00%`.

| Câu hỏi khi bảo vệ / demo | Trả lời ngắn, đúng số thật |
|---|---|
| **1. Câu nào cần nguồn? Vì sao có số `[n]` đúng vẫn có thể thiếu ý?** | Mọi câu trả lời từ kho đều phải gắn số nguồn hợp lệ; khi kho thiếu và có kết quả web bổ sung, giao diện **ẩn câu từ chối kho tạm** để hiện `3` chấm chờ (*"Đang tổng hợp thông tin…"* sau `4` giây) rồi trình bày mục web có cấu trúc rõ nguồn công khai — không dùng mục *"Tham khảo thêm từ web"* cũ. Bước kiểm lúc chạy kiểm tra số nguồn có thật (không kiểm hết nghĩa), nên độ đủ ý và bám nguồn được đo riêng trên tập `80` câu (`94,29%` bám đoạn trích dẫn, `65,85%` ý bắt buộc). |
| **2. Ai xếp lịch? Nhắn xin lịch trong ô chat có tự lưu lịch không?** | Luôn chỉ có **một bộ xếp xác định duy nhất** (`65` mục trong bảng hoạt động: `41` điểm tham quan + `22` quán cà phê + `2` mục tối; `63` điểm có toạ độ trên bản đồ lịch; `25` luật kiểm; **`1–7` ngày**); model chỉ viết mô tả hoặc bóc tham số từ câu tự do (đọc trực tiếp bằng cấu trúc JSON và dự phòng quy tắc cứng). Trong chat, luồng **hỏi lại ba tầng** luôn dừng ở **thẻ nháp xác nhận** (có tiêu đề *"Xác nhận thông tin lịch trình"* và nút *"Xếp nhanh ngay"* ở bước cần bổ sung; nếu đang mở lịch cũ thì kèm cảnh báo *"Dùng lịch mới này (sẽ thay lịch đang mở)"*) chứ **không ghi đè lịch đang mở cho tới khi bấm nút `"Xếp lịch"`**, đồng thời giữ nhớ **`5` lượt** nối tiếp kèm tóm tắt ngắn để không quên ràng buộc người dùng. |
| **3. Lệnh kiểm sẵn sàng (`7/7 OK`, `~2,5s`) cho biết gì và chưa biết gì?** | Cho biết tại thời điểm kiểm trên máy: **`5` đích ngoài** (`OpenAI`, tìm web khi bật, thời tiết, cảnh báo thiên tai, ô bản đồ **Esri**), **`Qdrant`** (`9.540` điểm khớp chính xác + `1` truy vấn thật) và **tệp tài sản/cấu hình cục bộ** (đọc đúng bộ ảnh lịch `47` mục) đều phản hồi đúng hạn (`4,5s`/đích, không gọi lại). Nó **KHÔNG** thay cho đo tải đồng thời, và hồ sơ máy cục bộ tách riêng với hồ sơ kiểm gói Docker. |
| **4. Nếu một dịch vụ ngoài sập giữa buổi demo thì hệ thống xử lý sao?** | Dịch vụ tìm web lỗi thì giữ câu trả lời an toàn thân thiện, không chớp chữ lỗi kỹ thuật; dịch vụ thời tiết dùng bản nhớ `30` phút hoặc báo chưa lấy được kèm link chính thức; mất một link cảnh báo vẫn giữ hướng dẫn + link còn lại; lỗi ô bản đồ **Esri** vẫn giữ danh sách ghim & link; ảnh tĩnh đóng gói sẵn trên máy phục vụ cục bộ không phụ thuộc mạng ngoài; lỗi hãng model trước khi ra chữ gọi lại đúng `1` lần rồi báo lỗi rõ, không đoán bừa. |
| **5. Vì sao 1 lần gửi chat khác số lần gọi OpenAI bên dưới?** | Cổng giới hạn trừ **`1` trọng số lượt** cho mỗi lần gửi chat (`10` cho Sổ tay khi tính mới, `3` cho xuất PowerPoint AI, và **`0` lượt** khi mở lại từ bộ nhớ JSON trên máy chủ; **Hồ sơ theo chủ đề** đã gỡ khỏi sản phẩm từ `08/12/2026`), nhưng đó chỉ là trọng số trần lượt/ngày chứ không phải số lần gọi model thật: bên trong một lượt chat có thể chạy định tuyến, bóc thông tin lịch, tìm thêm kho, gọi công cụ, viết lại hoặc tra web. |

## Có gì mới

Hệ thống vẫn đang được làm tiếp. Mỗi khi người dùng thấy một thứ khác đi, bài của phần đó được sửa và một dòng được thêm vào đây, mới nhất ở trên. Đã đọc cả bộ rồi thì chỉ cần đọc mục này và các bài nó trỏ tới.

| Ngày | Người dùng thấy gì khác | Đọc ở |
|---|---|---|
| 10/12/2026 – Hoàn tất đợt dọn giao diện 2 phần, đánh giá chính thức Chương 4 & gói vá hậu Chương 4 (`75` tính năng mở, `10` tắt, `138` file test / `1.499` hàm kiểm) | **Cập nhật toàn bộ trải nghiệm người dùng, bộ nhớ hội thoại và kiểm định thực nghiệm Chương 4 (`08/12–10/12`):** **(1) Dọn giao diện & gỡ Hồ sơ theo chủ đề:** gỡ hẳn **Hồ sơ theo chủ đề** khỏi Trang chủ, Khám phá và Giới thiệu (`08/12/2026`); Trang chủ đổi sang **Mùa này ở Huế** theo `4` mùa thực tế, bỏ nút đính kèm ảnh ngay đầu trang; thanh tìm kiếm Khám phá tìm cả tóm tắt, mô tả, chủ đề và thẻ từ khoá; ảnh thẻ bản đồ ưu tiên ảnh thật trước và dùng ảnh đại diện nhóm thay khung trống; thẻ lưu trú chỉ còn **`2` nút** (*Tìm giá* và *Xem bản đồ*, bỏ `Booking.com`); biểu mẫu Lên kế hoạch mở rộng lên **`1–7` ngày** với `7` ô gọn và chọn tự do tối đa `5` sở thích; khung chat đổi lời nhắc gọn gàng, đưa nút *Sao chép* xuống chân bong bóng, giữ nút gửi bám đáy trên điện thoại (`0/5` tràn ngang). **(2) Tra web ngầm, nhớ `5` lượt & bóc yêu cầu lịch bằng JSON:** ẩn câu từ chối kho tạm sang `3` chấm chờ (*"Đang tổng hợp thông tin…"* sau `4` giây) rồi trình bày mục web có cấu trúc rõ nguồn (giá web ghi rõ là giá tham khảo), bỏ tiêu đề *"Tham khảo thêm từ web"*; tăng bộ nhớ hội thoại lên **`5` lượt** (`700` ký tự gọn + tóm tắt ngắn ở luồng trò chuyện bình thường) và hỏi lại ràng buộc cá nhân trước khi chốt lịch; bóc yêu cầu lập lịch tự do bằng cấu trúc JSON trước (`12/12` ca thật, `0/8` bắt nhầm) rồi mới dự phòng quy tắc cứng. **(3) Đánh giá chính thức Chương 4 & gói vá hậu Chương 4:** hoàn tất bộ đo chuẩn `8` phần (`60` truy vấn tìm kiếm, đối đầu `40×2`, `80` câu hỏi–đáp, `14` kịch bản lập lịch nhiều lượt, `36` ảnh, `12` cặp an toàn, kiểm định nhiễu & chấm chéo model khác hãng — riêng `20` ca người chấm tay còn chờ chủ dự án tự chấm); ngay sau đó triển khai gói vá `7` điểm giúp lập lịch nhiều lượt tăng từ `3/14` lên **`8/14` (`59/66` lượt sạch)**, tránh cầu thang liên cụm **`0/315`** ca vi phạm, tra web động tăng từ `1/8` lên **`7/8` (`4/4` trực tiếp)**, đổi mưa Đại Nội đồng bộ kèm tên khu vực tiếng Việt trong `.docx`, giữ nguyên bản nhận ảnh mặc định (`22/24` ảnh biết) sau khi `4` biến thể siết đều dưới sàn, và bịt đường gửi lỗi ở thẻ ảnh. | bài 05, 23, 25, 26, 27, 30, 31, 32, 34, 38, 40, 41, 44 |
| 07/12/2026 – Hoàn tất đợt nâng cấp 4 chặng: An toàn & bảo mật ưu tiên cao, tối ưu lưu trú & bộ nhớ đệm, chia sẻ QR, đổi buổi mưa & hạ tầng AWS `$100` (`$0,0048 USD`) | **(1) An toàn & Bảo mật ưu tiên cao:** câu khẩn cấp (`112/113/114/115`) trả ngay hướng dẫn an toàn sau bước định tuyến, không cần tìm kho (đo thực tế khoảng `1–2 giây`); chặn tiêm giả mạo trích dẫn bằng thẻ bọc câu hỏi + lọc ký tự ẩn ngay ở lớp kiểm đầu vào; chặn yêu cầu gửi dữ liệu từ trang ngoài (`403`); miễn trừ trần lượt cho các lượt trả từ bộ nhớ đệm và chốt chống lặp gọi Sổ tay; chuẩn hoá *Lăng Tự Đức* về bậc thang vừa (giữ chặn dốc cao cho `10` điểm bậc thang nhiều như *Lăng Khải Định, Đồi Vọng Cảnh, Núi Ngự Bình*…); đồng nhất xuất PowerPoint (`.pptx`) bản thuần code (`~0,25 giây`, `0 đồng`) cho cả máy cục bộ và AWS. **(2) Tối ưu sâu dưới nắp máy:** vá dứt điểm lỗi hỏi lưu trú kèm tầm giá `500k–1tr` (hiển thị đủ `5` thẻ khách sạn, `0` từ chối nhầm, `0` tra web thừa, `0` bịa giá); giữ đủ `9` công cụ & nén lược đồ giảm `-35,4%` lượng token công cụ (`8.279 → 5.349` token) giúp tăng dùng lại bộ nhớ đệm ngữ cảnh; thêm bộ đệm câu và sửa nhanh trích dẫn tại chỗ (`< 5 ms`, chỉ chạy khi có nguồn) giảm giật chữ; gọt cấu hình chính xuống `47` dòng và bật `CI` tự động trên GitHub; bản đồ di động kéo mượt `1` ngón, bung ghim xoắn ốc và tách tải từng trang con cho mạng 4G. **(3) Hai tiện ích giao diện `0 đồng`:** nút sao chép link lịch trình nén không cần tài khoản (tải lại trang bình thường vẫn sạch) + in **Mã QR** trên bìa tệp `.pptx`/`.docx` + danh mục bài nguồn cuối `.docx` + mục **"Nơi ở gợi ý trong lịch"** (`0 đồng`, không giá phòng) cuối Sổ tay & `.docx`; nút `1` chạm **"Đổi buổi này sang điểm có mái che"** khi buổi đó có dự báo mưa (lọc ngày đóng cửa như thứ Hai) nối thẳng với **Hoàn tác 1 bước**. **(4) Hạ tầng triển khai tiết kiệm AWS `$100` (`$0` — chưa chạy lệnh tạo hạ tầng thật trên AWS):** thêm lớp **lưu bền cục bộ `SQLite WAL`** (chỉ bật khi cấu hình đường dẫn lưu đĩa trên máy chủ; máy phát triển & `136` file test giữ `100%` trong RAM; quy đổi đồng hồ chạy sang giờ thực, lưu JSON thuần không dùng định dạng nhị phân không an toàn, quyền `0700`, tuyệt đối không tải lên mây) giữ nguyên hội thoại `3` lượt, lịch trình, hoàn tác và bộ đệm Hồ sơ qua tắt/bật máy; tách nhật ký góp ý `0` dữ liệu cá nhân đẩy tự động lên S3 lúc `22:55` mỗi tối; thu gọn ảnh Docker từ `3,50 GB` xuống **`2,63 GB`** (xóa lớp nhân đôi `497 MB` và bỏ công cụ cài gói khỏi ảnh cuối); nâng trần IP mặc định lên `200/1.000`, mở `/health` trước mật khẩu, hỗ trợ máy **AWS Free Plan** (`c7i-flex.large`/`m7i-flex.large`), cặp lịch tự tắt `23:30` / tự bật `07:00`, và CloudWatch đo đủ `5` nguồn chi phí OpenAI. | bài 05, 30, 36, 37, 41 |
| 04/12/2026 – Hoàn thiện giao diện Mẫu 3, bản đồ Esri 3 lớp, xuất Word (`.docx`) & đồng bộ hệ thống | **Đồng bộ toàn bộ giao diện, bản đồ, xuất tài liệu và kiểm định cuối (`76` tính năng mở / `9` tắt, kho `269` bài / `9.540` đoạn, model `gpt-6-luna` OpenAI, `127` file test / `1.396` hàm kiểm):** **(1) Giao diện Mẫu 3, chuyển trang tức thì & tờ giấy đọc sáng:** đổi sang hai chế độ **Cố Đô Đêm** (`#0E1113`) ↔ **Ban Ngày** (`#FAF8F4`) kèm **tờ giấy đọc sáng** cho Bài viết Khám phá, Sổ tay chuyến đi và Hồ sơ theo chủ đề; thanh điều hướng có **`7` mục** (*Trang chủ*, *Khám phá*, *Bản đồ*, *Lên kế hoạch*, *Chỗ ở*, *Trợ lý Huế*, *Giới thiệu*) + nút đổi **Sáng/Tối**; Trang chủ mở bằng **4 thẻ lối vào nhanh** (*Xếp lịch trình*, *Chỗ ở Huế*, *Bản đồ Huế*, *Khám phá Huế*) bỏ hẳn giao diện sông/bến cũ; bỏ độ trễ chuyển trang để đổi trang tức thì kết hợp bộ nhớ trình duyệt cho dữ liệu chung và tiêu đề đệm từ máy chủ; nút *"Xem thêm"* ở trang Khám phá căn giữa. **(2) Bản đồ Esri 3 lớp & đường nối lịch trình:** chuyển nền bản đồ sang **Esri** `3` lớp (bản địa hình khi sáng, hai lớp nền xám tối + nhãn tối khi tối), giữ ẩn dòng ghi nguồn; bản đồ toàn trang hiển thị **`41` điểm tham quan + `55` quán + `166` chỗ ở** (gồm đủ **`40/40` homestay** có toạ độ chính thức hoặc ước lượng); trang Lên kế hoạch có biểu mẫu ngang, chọn **Homestay**, khung **chia đôi** với bản đồ bên phải **vẽ đường nét đứt** nối thứ tự các điểm và bấm đồng bộ hai chiều; bảng dữ liệu chuẩn gồm **`65` mục hoạt động** (`41` điểm + `22` quán cà phê + `2` mục tối), **`63` điểm** có toạ độ trên bản đồ lịch (trừ Không gian lưu niệm Lê Bá Đảng và AEON Mall) và **`47` ảnh lịch**. **(3) Chuẩn hoá Chỗ ở 3 nút & xuất Word (`.docx`) thay tệp lịch điện thoại / in PDF:** mọi thẻ lưu trú ở Trang Chỗ ở, trang Lịch và khung chat có đúng **3 nút** (*Tìm giá & đặt phòng*, *Booking.com*, *Xem bản đồ*), bỏ hẳn các sàn và nút cũ không dùng; phần xuất bỏ hoàn toàn tệp lịch điện thoại (đường gọi trả `404`), bỏ nút in trình duyệt và bỏ nút dựng lại khi đã xong, thay bằng **tải Word (`.docx`, `0 USD`)** từ **bộ nhớ JSON trên máy chủ** (tải lại trang Sổ tay trong cùng phiên hay mở lại Hồ sơ phát lại ngay `0 USD` không trừ lượt, Hồ sơ có khoá `1` lượt theo từng chủ đề, lỗi mục hiện nhãn *"Mục chưa ghi được"* kèm nút *"Thử lại"*) bên cạnh xuất **PowerPoint (`.pptx`)** (bản AI hạn `30 giây`, dùng chung khoá tối đa `2` lượt xuất song song). **(4) Hỏi ảnh, hỏi lại 3 tầng & vận hành máy chủ:** Hỏi bằng ảnh hỗ trợ kéo thả / chọn ảnh + **`3` ảnh mẫu** (ảnh #1 **Ngọ Môn – Kinh thành Huế**) + chip gợi ý hỏi + giữ ảnh bấm *Thử lại* khi lỗi; lập lịch tự do trong chat dùng **hỏi lại `3` tầng** (có nút *Xếp nhanh ngay*), sửa lịch nối mạch `2` lượt và từ chối điểm ngoài Huế; máy chủ có **`24` đường API + cổng kiểm tra sức khoẻ** (trả `503` khi hỏng, nhớ kiểm Qdrant `10` giây), thống kê chi phí OpenAI gộp đủ `5` nguồn (`chat`, `ảnh`, `sổ tay`, `hồ sơ`, `slide`), và bộ đóng gói Docker mặc định bật sẵn Sổ tay & Hồ sơ, chặn tải `12 MB / 64 KB`, trần `64` kết nối đồng thời. | bài 05, 06, 26, 27, 30, 35, 36, 41, 43, 44 |
| 02/12/2026 – Dọn cấu trúc & chuẩn hoá tên file tiếng Anh phía máy chủ (`0 USD`) | Giữ nguyên `100%` tính năng (`76` mở / `9` tắt), kho (`269` bài / `9.540` đoạn) và giao diện; tách gọn các khối xử lý lớn thành từng thư mục theo chức năng, sắp đặt lại kiến trúc `5` tầng một chiều từ lõi tới vận hành (với **`1` ngoại lệ tầng** và **`8` chỗ nhập chéo nội bộ** được ghim rõ trong danh sách kiểm tra ranh giới), chuẩn hoá tên file tiếng Anh cho mã nguồn máy chủ và bộ test (hiện **`127` file test / `1.396` hàm kiểm**), và vá đóng luồng khi người dùng ngắt kết nối giữa chừng để vẫn ghi đủ số liệu chi phí. | bài 06, 35, 36, 38 |
| 01/12/2026 – Hỏi bằng ảnh đi thẳng kiểu chat, khoá đồng thời & mở rộng lập lịch tự do (`$0,02074`) | Hỏi bằng ảnh đi thẳng kiểu chat tự nhiên theo tên xếp đầu (bỏ dòng đoán lặp); bổ sung khoá đồng thời theo mã cuộc trò chuyện cho đọc/ghi, hoàn tác và lập lịch tự do; nhận thêm cách nói *"hành trình"* và câu đổi ý xếp lại lịch mới trong chat (hỏi xác nhận trước khi thay lịch cũ); vượt kiểm thử tổng hợp `240` ca ngoại tuyến + `61` ca Qdrant + `7/7` sẵn sàng + `19` lượt trình duyệt sống (`0` lỗi máy chủ). | bài 26, 27, 31, 35, 38, 41 |
| 30/11/2026 – Bổ sung 40 homestay sạch & tách nguồn tham khảo / công cụ (`0 USD`) | Lọc sạch **`40` homestay** từ danh bạ du lịch Huế nâng tổng cơ sở lưu trú lên **`176` cơ sở** (`136` khách sạn + `40` homestay; giữ nguyên kho `269` bài không bị pha loãng và `0` bịa giá phòng); tách riêng dòng **Nguồn tham khảo** và **Công cụ đã dùng** dưới câu trả lời, tự mở khung log tiếng Việt ở máy phát triển và bổ sung sơ đồ tương tác ngoại tuyến. | bài 05, 24, 30, 35, 36, 40, 41 |
| 29/11/2026 – Nâng chuẩn bám nguồn từng mệnh đề, độ đủ ý & an toàn mục web (`$1,46 USD`) | Bỏ chữ *"chưa kiểm"* khỏi mục web (đổi thành **"Tham khảo thêm từ web"**), gắn mã phiên bản lịch chống xuất nhầm thẻ cũ, siết đối chiếu số/tiền với nguồn trích và chặn địa chỉ nội bộ / ký tự ẩn ở mục web; gắn nhãn độ đủ ý trên `158` câu trong kho (nhiễu nền `±3,70` điểm phần trăm), tăng bám nguồn chặt tập kiểm `56` câu lên **`85,4%`** với `0/50` từ chối nhầm, đạt **`36/41`** câu khó và giảm `-16,6%` chi phí cụm nội dung dài. | bài 15, 16, 19, 21, 22, 23, 25, 32, 34, 40, 41, 43, 44 |
| 28/11/2026 – Đo trọn 176 câu mẫu, gợi ý lưu trú trong chat & PowerPoint 3 bảng màu (`$1,46 USD`) | Bật gợi ý lưu trú trong chat tự do (khoá ngược khi có cảnh báo bão/lũ), giữ tắt công cụ tính vé sau khi đo; kiểm trọn `176` câu mẫu đạt **`156/158` (`98,73%`)** trong kho + `18/18` từ chối sạch ngoài phạm vi; nâng cấp PowerPoint (`.pptx`) với `3` bảng màu, `9` bố cục, chống tràn `3` tầng và tách nút Nhanh (`0 đồng`) / AI (`low`, hạn `30 giây`); nâng nhận diện ảnh `50/55` (`16/16` biển tên thật) và sửa lịch `14/14` trên tập kiểm. | bài 13, 15, 16, 17, 19, 24, 26, 30, 31, 33, 34, 40, 41 |
| 27/11/2026 – Tối ưu bộ điều khiển công cụ, mưa/nắng & thu gọn ảnh Docker | Bật chống lặp công cụ, cứu lượt chạm trần khi đã có tài liệu, nhắc nhẹ số vòng còn lại và cố định danh sách công cụ để tăng dùng lại bộ nhớ đệm ngữ cảnh (`46,5% → 76,9%`); bật công cụ gợi ý mưa/nắng và so sánh điểm đến; tách gói thử nghiệm khỏi ảnh Docker sản phẩm thu gọn dung lượng còn `3,49 GB`. | bài 21, 24, 32, 36, 37, 40 |
| 26/11/2026 – Kho 269 bài / 9.540 đoạn & đủ ảnh 269/269 trang Khám phá | Hoàn tất đủ ảnh cho toàn bộ `269/269` bài trang Khám phá và cập nhật giờ mở cửa cho bốn bài kho còn thiếu, đưa tổng số đoạn chỉ mục trong Qdrant lên **`9.540` đoạn**. | bài 05, 07, 08, 12 |
| 25/11/2026 – Chuyển về `gpt-6-luna` OpenAI & hoàn tác sửa lịch một bước | Chuyển model chạy chính từ bản dùng thử Claude (21–25/11) về lại OpenAI `gpt-6-luna` (chữ chạy dần, đồng nhất với cấu hình triển khai); thêm nút **"Hoàn tác lần sửa này"** không gọi model; gỡ bỏ nút giải thích từng bước; rút gọn trang Giới thiệu; đo bộ câu kín mốc cuối (`7/7` nhóm mới, `8/8` xã giao). | bài 05, 17, 31, 32, 33, 37 |
| 24/11/2026 – Sổ tay chuyến đi, Hồ sơ theo chủ đề & sửa lịch hỏi lại bằng nút | Ra mắt hai trang chữ dài là **Sổ tay cho chuyến đi** (dựng từ lịch đã xếp) và **Hồ sơ theo chủ đề** (gom và tóm tắt theo `20` chủ đề sẵn có); chuẩn hoá sửa lịch theo chế độ hỏi lại bằng nút khi thiếu thông tin và bỏ thẳng điểm ban ngày cuối cùng khi người dùng yêu cầu bỏ. | bài 28, 31, 39, 43, 44 |
| 23/11/2026 – Bỏ chợ Đông Ba khỏi buổi tối, thẻ Hôm nay ở Huế & chặn câu tỉnh khác | Đưa Chợ Đông Ba về ban ngày, bổ sung các quán cà phê và mục tối phù hợp; thêm thẻ *Hôm nay ở Huế* trên Trang chủ; bổ sung lời dặn chặn trả lời địa danh tỉnh thành khác khi không nằm trong nội dung Huế; cải tiến bữa trưa/tối gợi ý quán đúng giờ mở cửa. | bài 05, 16, 24, 28, 30, 31 |
| 22/11/2026 – Trợ lý tìm tối đa 3 lượt & nhớ câu trả lời gần nhất | Tăng trần tự tìm kho của trợ lý lên tối đa `3` lượt, nhớ `3` lượt trò chuyện gần nhất trong `30` phút và kiểm tra nguồn câu trả lời trước khi chốt gửi. | bài 16, 21, 23 |

## Đường chính: chín chặng

Cột cuối: ✅ đã viết · ⬜ chưa viết.

### Chặng 0 — Nền: vì sao phải xây cả một hệ thống quanh model?

| Số | Bài | |
|---|---|---|
| 1 | [Model ngôn ngữ là gì, và vì sao nó viết trôi chảy mà vẫn sai](01_MODEL_NGON_NGU.md) | ✅ |
| 2 | [RAG là gì: cho model đọc tài liệu trước khi trả lời](02_RAG_LA_GI.md) | ✅ |
| 3 | [Trợ lý và công cụ: model chỉ "xin", chương trình mới là thứ chạy](03_TRO_LY_VA_CONG_CU.md) | ✅ |

### Chặng 1 — Bức tranh: hệ thống này làm gì, cho ai, gồm những khối nào?

| Số | Bài | |
|---|---|---|
| 4 | [Bài toán: ai dùng, hỏi gì, nhận gì, và những thứ cố ý không làm](04_BAI_TOAN.md) | ✅ |
| 5 | [Người dùng thấy gì: các trang của ứng dụng](05_NGUOI_DUNG_THAY_GI.md) | ✅ |
| 6 | [Kiến trúc: các khối, vì sao đặt như vậy, và khi một khối hỏng thì sao](06_KIEN_TRUC.md) — **bài mẫu theo khuôn mới** | ✅ |

### Chặng 2 — Chuẩn bị kho: làm một lần, trước khi có câu hỏi nào

| Số | Bài | |
|---|---|---|
| 7 | [Kho dữ liệu: 269 bài viết về Huế, ai soạn, lấy từ đâu, kiểm thế nào](07_KHO_DU_LIEU.md) | ✅ |
| 8 | [Cắt bài thành đoạn (chunking)](08_CAT_DOAN.md) | ✅ |
| 9 | [Thông tin gắn kèm mỗi đoạn (metadata) và "chữ để tìm"](09_METADATA.md) | ✅ |
| 10 | [Biến mỗi đoạn thành một dãy số mang nghĩa: embedding](10_EMBEDDING.md) | ✅ |
| 11 | [Tìm theo chữ trùng: từ khoá BM25](11_TU_KHOA_BM25.md) | ✅ |
| 12 | [Cất vào Qdrant, cập nhật khi kho đổi, và vì sao kho lệch chỉ mục thì không câu hỏi nào được trả lời](12_QDRANT.md) | ✅ |

### Chặng 3 — Trả lời một câu hỏi: mỗi lần người dùng gõ

| Số | Bài | |
|---|---|---|
| 13 | [Tìm: lấy 30 ứng viên, trộn hai bảng xếp hạng, giữ 10 đoạn](13_TIM.md) | ✅ |
| 14 | [Xếp lại bằng model (reranking): đã thử ba cách, không dùng](14_XEP_LAI.md) | ✅ |
| 15 | [Viết câu trả lời: lời dặn, ngữ cảnh 10 đoạn, và số nguồn [n]](15_VIET_CAU_TRA_LOI.md) | ✅ |
| 16 | [Kiểm nguồn bằng chương trình, và câu từ chối cố định](16_KIEM_NGUON_VA_TU_CHOI.md) | ✅ |

### Chặng 4 — Vì sao tin được: đo

| Số | Bài | |
|---|---|---|
| 17 | [Bộ 176 câu hỏi mẫu: đề kiểm tra của hệ thống](17_BO_CAU_HOI_MAU.md) | ✅ |
| 18 | [Chấm bước tìm: đoạn đúng có lọt vào 10 đoạn không](18_CHAM_BUOC_TIM.md) | ✅ |
| 19 | [Chấm câu trả lời: ba thang điểm, người chấm là model, và nhiễu](19_CHAM_CAU_TRA_LOI.md) | ✅ |
| 20 | [Một thí nghiệm được làm thế nào, và nhìn cả bảng các lần so sánh thấy gì](20_MOT_THI_NGHIEM.md) | ✅ |

### Chặng 5 — Trợ lý hỏi đáp: khi tìm một lần rồi viết là chưa đủ

| Số | Bài | |
|---|---|---|
| 21 | [Harness: phần chương trình bao quanh model](21_HARNESS.md) | ✅ |
| 22 | [Xếp loại câu trước khi tìm: bốn tuyến](22_XEP_LOAI_CAU.md) | ✅ |
| 23 | [Tìm thêm, nhớ câu hỏi trước, và câu hỏi nhiều ý](23_TIM_THEM_NHO_NHIEU_Y.md) | ✅ |
| 24 | [Việc phải đúng thì chương trình tính: ngày âm lịch làm mẫu, rồi thời tiết, khoảng cách và các công cụ khác](24_VIEC_PHAI_DUNG_THI_CHUONG_TRINH_TINH.md) | ✅ |
| 25 | [Khi kho không có: tra web ngầm mượt mà, kiểm nguồn và lọc giá tham khảo](25_TRA_WEB.md) | ✅ |
| 26 | [Hỏi bằng ảnh](26_HOI_BANG_ANH.md) | ✅ |
| 42 | *(Đã gỡ sạch chiều 25/11/2026 theo yêu cầu chủ dự án: nút "Vì sao trả lời vậy?")* | 🗑️ |

### Chặng 6 — Lên kế hoạch: chương trình xếp lịch, model chỉ diễn đạt

| Số | Bài | |
|---|---|---|
| 27 | [Trang Lên kế hoạch: từ mấy nút chọn tới một lịch, và bảng điểm tham quan đứng sau](27_TRANG_LEN_KE_HOACH.md) | ✅ |
| 28 | [Chương trình xếp lịch theo luật nào: một lịch thật được xếp từng bước](28_CHUONG_TRINH_XEP_LICH.md) | ✅ |
| 29 | [Khi không xếp được, bước kiểm lịch, và phần việc của model](29_KHONG_XEP_DUOC_KIEM_LICH_VIEC_CUA_MODEL.md) | ✅ |
| 30 | [Quanh một lịch: chỗ ở, quán ăn, ảnh, bản đồ, xuất file](30_QUANH_MOT_LICH.md) | ✅ |
| 31 | [Sửa lịch bằng lời: model hiểu ý, chương trình áp và kiểm](31_SUA_LICH_BANG_LOI.md) | ✅ |
| 43 | [Sổ tay cho chuyến đi: chương trình dựng khung và chép dữ kiện, model chỉ viết các ý ngắn](43_SO_TAY_CHUYEN_DI.md) (viết 24/11 tối, sau khi bộ 42 bài đã đánh số; đọc sau bài 31) | ✅ |
| 44 | [Hồ sơ theo chủ đề: chương trình chọn chủ đề và tập bài, model gom bài thành mục rồi viết ý ngắn](44_HO_SO_THEO_CHU_DE.md) *(🗑️ đã gỡ khỏi ứng dụng từ 08/12/2026 — giữ gọn làm hồ sơ đã thử và rút lại)* | 🗑️ Đã gỡ |
| 32 | [Đo một trợ lý: hội thoại nhiều lượt, người dùng mô phỏng, kịch bản chạy lặp](32_DO_MOT_TRO_LY.md) | ✅ |

### Chặng 7 — Máy móc bên dưới

| Số | Bài | |
|---|---|---|
| 33 | [Model viết, mức suy luận, và đổi model bằng một dòng cấu hình](33_MODEL_VIET_VA_DOI_MODEL.md) | ✅ |
| 34 | [Người dùng chờ bao lâu, một câu tốn bao nhiêu tiền](34_CHO_BAO_LAU_TON_BAO_NHIEU.md) | ✅ |
| 35 | [Trang web và máy chủ: ai gửi gì cho ai](35_TRANG_WEB_VA_MAY_CHU.md) | ✅ |
| 36 | [Bật hệ thống trên máy, và đóng gói bằng Docker](36_BAT_HE_THONG_VA_DOCKER.md) | ✅ |
| 37 | [Bảo mật: khoá bí mật, dữ liệu người dùng, và chữ lạ chen vào lời dặn](37_BAO_MAT_VA_DU_LIEU_NGUOI_DUNG.md) | ✅ |
| 38 | [Bộ test: chương trình tự kiểm những gì](38_BO_TEST.md) | ✅ |

### Chặng 8 — Nhìn lại

| Số | Bài | |
|---|---|---|
| 39 | [Đồ án được làm thế nào: một người quyết định và nhiều coding agent](39_DO_AN_DUOC_LAM_THE_NAO.md) | ✅ |
| 40 | [Làm được tới đâu, còn yếu ở đâu, hướng phát triển](40_LAM_DUOC_TOI_DAU.md) | ✅ |
| 41 | [Kể lại toàn bộ trong một phút, trong năm phút, và kịch bản chạy thử](41_KE_LAI_TOAN_BO.md) | ✅ |

## Phụ lục để tra

| | Phụ lục | |
|---|---|---|
| A | [Mọi tham số cấu hình: giá trị đang chạy, dùng để làm gì, bài nào giảng: 209 dòng](PL_A_THAM_SO.md) | ✅ |
| B | [Mọi tính năng đang mở và đang tắt: làm gì, một con số, bài nào giảng (`75` tính năng mở, `10` tắt — đã tắt Hồ sơ theo chủ đề từ `08/12/2026`, giữ tắt gọi mô hình ở thiết kế slide mặc định, mở lập lịch `1–7` ngày, tra web ngầm và nhớ `5` lượt)](PL_B_TINH_NANG.md) | ✅ |
| C | [Sổ mọi phép so sánh đã làm, kể cả phương án bị bỏ: 296 dòng — 295 phép so và một phép tìm nguyên nhân — gom từ các bài](PL_C_SO_PHEP_SO.md) | ✅ |
| D | [Lời dặn gửi model và mô tả từng công cụ, chép nguyên văn từ chương trình](PL_D_LOI_DAN.md) | ✅ |
| E | [Thuật ngữ Việt – Anh: 246 từ, có bảng tra ngược Anh – Việt](PL_E_THUAT_NGU.md) | ✅ |
| F | [Các con số chính trên một trang: 229 con số kèm điều kiện đo](PL_F_CON_SO_CHINH.md) | ✅ |
| G | [Mọi quyết định của hệ thống trên một trang: 372 hàng — 370 mục gom từ bài 1–38, bài 43 và bài 44 (nút bài 42 cũ đã gỡ), cùng hai luật làm việc của bài 39](PL_G_MOI_QUYET_DINH.md) | ✅ |
| H | [Mọi tình huống hỏng trên một trang: 224 tình huống gom từ bài 1–38, bài 43 và bài 44 (nút bài 42 cũ đã gỡ)](PL_H_MOI_TINH_HUONG_HONG.md) | ✅ |
| I | [Mọi giới hạn đã biết trên một trang: 235 dòng (các giới hạn, cùng dòng trỏ tới nơi ghi mức kiểm), và bảng riêng các thứ cố ý không làm](PL_I_GIOI_HAN_DA_BIET.md) | ✅ |
| J | [Nhật ký thử nghiệm, thông số và so sánh theo từng giai đoạn phát triển (Phase 1 → 01/12/2026 + bài học `hermes-agent`: 62 dòng qua 5 bảng chính)](PL_J_NHAT_KY_THU_NGHIEM_VA_SO_SANH.md) | ✅ |

## Khuôn của mỗi bài

**Nửa để hiểu**

1. **Tên bài** là một câu hỏi hoặc một câu khẳng định.
2. **Dòng cập nhật:** viết lúc nào, số lấy từ đâu.
3. **Nối mạch:** "Bài trước đã biết… Bài này thêm…".
4. **Ý chính:** 3–5 gạch; đọc riêng mục này cũng nắm được bài.
5. **Từ dùng trong bài:** chỉ các từ mới của bài; tên dùng trong bài · tên gốc tiếng Anh · nghĩa.
6. **Thân bài:** 3–5 mục, tên mỗi mục là một câu khẳng định (đọc riêng các tên mục là ra dàn ý của bài). Nói thẳng cơ chế, không dùng ẩn dụ; ví dụ lấy từ lượt chạy thật; mỗi hình tối đa 6 ô.
7. **Quyết định và lý do:** mỗi quyết định thiết kế của phần này viết thành một câu hỏi "Vì sao…?". Mở bằng hai ba câu kể tình huống bằng lời thường (giảng luôn khái niệm mới nếu có), rồi chốt bằng bốn gạch: **đã chọn** gì · **vì sao** · **cách khác** (ghi rõ là "đã đo", "chưa thử" hay "quyết định đã ghi") · **cái giá** phải trả cho lựa chọn đó. Chỗ nào không tìm thấy lý do được ghi lại thì viết đúng một dạng: "chưa thấy ghi lý do; điều thấy được là…", không thêm câu đoán. Mỗi bài giữ bốn tới sáu quyết định quan trọng ở đây; quyết định nhỏ nằm ở nửa để tra. Chỉ viết về thứ hệ thống thật sự có. Có ba loại câu hỏi: *vì sao đặt ở đây* (việc này làm ở máy chủ hay ở giao diện; chương trình làm hay giao cho model; tính sẵn hay tính lúc hỏi) · *vì sao làm cách này* (gọi thẳng hay xếp hàng chờ; một lần hay nhiều lần; tự viết hay dùng đồ có sẵn) · *vì sao là con số này*.
8. **Nếu… thì sao:** kể trọn một tình huống, rồi một bảng ngắn các tình huống đáng nhớ nhất (nếu · người dùng thấy gì · muốn hết lỗi thì ai làm gì); bảng đủ nằm ở nửa để tra. Hai loại tình huống. *Khi có thứ hỏng:* dịch vụ bên ngoài sập hoặc chậm, quá hạn giờ, dữ liệu lệch nhau, người dùng làm điều không ngờ. *Khi điều kiện đổi:* kho lớn gấp mười, nhiều người dùng cùng lúc, đổi model. Mỗi tình huống ghi: hệ thống làm gì · người dùng thấy gì · đã có hay chưa có. Chỗ nào chưa xử lý thì ghi thẳng "chưa có". Lời báo cho người dùng chép nguyên văn từ chương trình; tình huống nào chưa được thử thật thì ghi rõ là đọc từ chương trình.
9. **Dễ nhầm:** 1–3 câu người mới hay nói, kèm câu sửa.
10. **Câu hỏi tự kiểm** (anh chọn thêm trưa 22/11): khoảng 4 câu kiểu "vì sao…", "nếu… thì sao", đáp án một hai câu, gập lại, bấm mới hiện. Mục này thay cho mục "Những điều cần nhớ" của khuôn cũ (nó lặp lại "Ý chính").

**Luật về độ dài** (anh duyệt trưa 22/11, sau khi đọc bài 6): nửa để hiểu không nói một điều hai lần. Đoạn dẫn trước một quyết định chỉ có khi phải giảng một khái niệm mới; bảng chi tiết nằm ở nửa để tra; "Dễ nhầm" nhiều nhất 3 gạch. Không bỏ: mục giảng nền, đủ bốn gạch của mỗi quyết định, bảng tình huống hỏng.

**Nửa để tra** (bài nào có mục nào thì ghi mục đó; bài nền thường chỉ có hai mục cuối)

*Hai mục 7 và 8 thêm trưa 22/11/2026 theo yêu cầu của anh: đọc xong phải giải thích được từng quyết định và nói được "hỏng thì sao", không chỉ kể được hệ thống gồm những gì. Mục "Vì sao không làm cách khác" của khuôn cũ nhập vào mục 7. **Bài 6 (kiến trúc) là bài mẫu đầu tiên theo khuôn mới**; anh đã đọc và duyệt trưa 22/11. Mọi bài từ 1 tới 40 đã theo khuôn này; bài 41 (kể lại và kịch bản chạy thử) có cấu trúc riêng.*

11. **Cấu hình đang chạy:** bảng mục · giá trị · dùng để làm gì và vì sao là giá trị đó · đã thử giá trị khác chưa.
12. **Đã so:** vấn đề thật đã gặp · so cái gì với cái gì, trên bộ câu nào · bảng kết quả kể cả phương án bị bỏ · đọc bảng thế nào · đã chọn gì · giới hạn của phép đo. Mỗi con số ghi rõ đo với model viết nào.
    Bài nào giảng lời dặn thì có thêm bảng **lời dặn**: từng phần, một câu nguyên văn.
13. **Giới hạn đã biết:** chỗ hệ thống còn yếu, kèm con số.
14. **Chi tiết để tra:** con số phụ, ngoại lệ, ngày đo.
15. **Bài sau.**
16. **Nguồn** (thu gọn, anh không cần đọc): mỗi con số và mỗi khẳng định trỏ về file code hoặc file số đo.

Luật viết: thân bài không có tên file, tên hàm, mã bản code, ngày giờ phép thử, tên phiên làm việc. Mỗi chữ "vì" trong bài phải có căn cứ ở code, ở số đo hoặc ở một quyết định đã ghi; không có thì viết "chưa rõ vì sao". Mỗi con số đi kèm thứ nó đếm và mốc để so.

## Bộ bài cũ

Bộ 27 bài ở thư mục [`bai_hoc/`](../README.md), trang [Việc mới xong](../VIEC_MOI_XONG.md) và trang bản đồ dự án là hồ sơ cũ: giữ nguyên để tra, không ai ghi thêm từ chiều 22/11. Bộ giáo trình này là chỗ đọc duy nhất; thứ gì mới đều vào đây, và được liệt kê ở mục "Có gì mới" đầu trang.

<details>
<summary>Nguồn (để giữ trang đúng — anh không cần đọc)</summary>

- **Hiện trạng & cấu hình (`10/12/2026`):** `session_prompt/HIEN_TRANG.md`, `backend/config/settings.yaml` (`provider: openai`, `model: gpt-6-luna`, `75` tính năng mở / `10` tắt trong khối `assistant` + `anh.bat: true`, `slide_designer_cfg.use_llm: false`, `slide_designer_cfg.timeout_seconds: 30`, `lich_trinh_bang_v2: diem_v17.json`, `lich_trinh_toa_do: diem_toa_do_v12.json`), `backend/tests/test_boundaries.py` (`ALLOWED_LAYER_VIOLATIONS` = `1`, `ALLOWED_PRIVATE_IMPORTS` = `8`), đếm `backend/tests/test_*.py` (`138` file, `1.499` hàm `def test_`).
- **Tổng hợp đợt 08/12–10/12:** `report_agent/2026-12-08/` (Phần 1, Phần 2, `a_thu_nghiem_p2qa01_p2qa02.md`), `report_agent/2026-12-09/TONG_HOP.md`, `TONG_HOP_THUC_NGHIEM_CHUONG4.md`, `DOI_CHIEU_CODEX_VA_OPUS_55.md`, `TONG_HOP_GOI_VA_PA2_HAU_CHUONG4.md`, `data/thuc_nghiem_chuong4_2026-12-09/tong_hop/tables_4_1_to_4_8_reconciled_v2.json`.
- **Máy chủ, sức khoẻ, giới hạn & xuất tài liệu:** `backend/api/app.py`, `backend/api/health.py` (`QDRANT_PROBE_TTL_S = 10.0`, `503`), `backend/api/rate_limit.py` (`FILE_DOWNLOAD_PATHS`, `MAX_TRACKED_IPS = 20_000`, `Retry-After`), `backend/api/routes/portal.py`, `backend/api/routes/export.py` (`EXPORT_SEMAPHORE(2)`), `backend/api/routes/handbook.py`, `backend/api/routes/profiles.py`, `backend/api/routes/chat_stream.py`, `backend/api/routes/undo.py`, `backend/core/constants.py` (Esri `TILE_TEMPLATE`, `TILE_DARK_BASE_TEMPLATE`, `TILE_DARK_REF_TEMPLATE`).
- **Luồng LLM & nghiệp vụ (tên tiếng Anh mới):** `backend/llm/assistant.py` + `backend/llm/assistant_parts/`, `backend/llm/schedule_edit/`, `backend/llm/itinerary_v2/`, `backend/llm/generation/`, `backend/llm/trip_handbook.py`, `backend/llm/topic_profiles.py`, `backend/llm/itinerary_lodging.py`, `backend/llm/weather_forecast.py`, `scripts/dem_chat_metrics.py` (`5` nguồn OpenAI).
- **Giao diện Mẫu 3, Esri, `.docx` & Ảnh mẫu:** `frontend/src/App.jsx`, `frontend/src/TrangChu.jsx`, `frontend/src/KhamPha.jsx`, `frontend/src/TrangBanDo.jsx`, `frontend/src/BanDoLich.jsx`, `frontend/src/LenKeHoach.jsx`, `frontend/src/LichV2.jsx`, `frontend/src/TheKhachSan.jsx`, `frontend/src/ChoO.jsx`, `frontend/src/HoiBangAnh.jsx`, `frontend/src/SoTay.jsx`, `frontend/src/HoSo.jsx`, `frontend/src/chat.jsx`, `frontend/src/duLieuCache.js`, `frontend/src/hieuUng.js`, `frontend/src/nguonBanDo.js`, `frontend/src/hieu_ung.css`, `frontend/src/index.css`.
- **Đóng gói Docker & vận hành:** `deploy/02_dong_goi_va_day_len/docker/Caddyfile`, `compose.yml`, `dong_goi.sh`, `thu_o_may.sh`, `scripts/bat_he_thong.sh`, `ops/preflight.py`.
- **Đối chiếu rà giáo trình:** `data/danh_gia_carbon_2026-12-03/nhap_06_verifier_thesis.md` (Mục 1.1–1.4).

</details>
