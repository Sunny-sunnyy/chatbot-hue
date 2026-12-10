# Bài 27 — Trang Lên kế hoạch: từ biểu mẫu ngang tới lập lịch tự do trong chat, và bảng dữ liệu đứng sau

*Cập nhật 10:05, ngày 10/12/2026 · khớp hiện trạng hệ thống (`75` tính năng mở, `10` tắt; kho `269` bài / **`9.540` đoạn**; bảng hoạt động **`65` mục**, bảng toạ độ bản đồ lịch **`63` điểm**, bảng ảnh lịch **`47` ảnh**, bảng lưu trú **`176` cơ sở** gồm `136` khách sạn và `40` homestay; model `gpt-6-luna`; mở rộng lên **`1–7` ngày**, biểu mẫu web gọn **`7` ô** với chọn tự do tới **`5` sở thích**, bóc yêu cầu lập lịch tự do bằng **khuôn JSON có cấu trúc** đạt `12/12` ca thật & `0/8` bắt nhầm, và sửa triệt để **tránh nhiều bậc thang liên cụm** đạt `0/315` tổ hợp vi phạm) · các mốc trước: Nguồn.*

**Bài trước đã biết:** trợ lý trả lời câu hỏi từ kho; việc phải đúng (ngày âm lịch, thời tiết, khoảng cách) do chương trình tính (bài 24). Bài 5 đã tả trang Lên kế hoạch trông ra sao.
**Bài này thêm:** cách hệ thống tiếp nhận và kiểm tra yêu cầu lập lịch từ cả **biểu mẫu ngang** lẫn **ô chat tự do (hỏi lại ba tầng)**, cấu trúc **bảng `65` mục hoạt động** đứng sau, và cách khung chia đôi hiện lịch kèm bản đồ nét đứt đồng bộ hai chiều.

## Ý chính

- Người dùng lập lịch theo **hai lối nhưng đi qua một bộ xếp xác định duy nhất**: (1) điền **biểu mẫu ngang** trên trang Lên kế hoạch (gồm lựa chọn **Homestay**), hoặc (2) nhắn tự do ngay trong **ô chat** qua luồng **hỏi lại ba tầng** (thiếu ngày → cần bổ sung với nút *"Xếp nhanh ngay"* → thẻ xác nhận *"Xác nhận thông tin lịch trình"* và giữ nguyên lịch cũ tới khi bấm *"Xếp lịch"*).
- Máy chủ kiểm chặt từng giá trị gửi lên theo tập hợp cho phép; sai một giá trị thì cả yêu cầu bị từ chối.
- Mọi lịch đều được xếp từ **bảng chuẩn `65` mục hoạt động** (`41` điểm tham quan chính + `22` quán cà phê dùng tối/ăn uống + `2` mục chỉ dùng buổi tối là AEON Mall Huế và công viên ven sông Hương), đi cùng **`63` toạ độ hợp lệ** trên bản đồ lịch (trừ Không gian lưu niệm Lê Bá Đảng và AEON Mall) và **`47` ảnh lịch** (`18` quán cà phê mới mượn ảnh bài kho khi cần).
- Một lượt lập lịch gọi model viết câu mô tả một lần; việc chọn điểm, chia ngày, tính giờ và kiểm `25` luật là của chương trình. Ở trang Lên kế hoạch, sau khi xếp xong biểu mẫu thu gọn lên đầu và mở **khung chia đôi**: danh sách lịch bên trái, bản đồ Esri vẽ đường nét đứt đồng bộ hai chiều bên phải.
- Đã có lịch thì câu hỏi tiếp trong ô chat được trả lời trên **đúng lịch đó**, đồng thời dưới lịch có thể tinh chỉnh nhanh `0 đồng` theo chip, sửa lịch bằng lời, hoàn tác, mở Sổ tay (`.docx`) hoặc xuất PowerPoint (`.pptx`).

## Từ dùng trong bài

| Tên trong bài | Tên gốc | Nghĩa |
|---|---|---|
| biểu mẫu | **form** | nhóm ô chọn nằm ngang để người dùng bấm giá trị và gửi một lần |
| khung chia đôi | **Split-View** | bố cục chia trang thành hai nửa cạnh nhau: danh sách lịch bên trái và bản đồ lịch trình tương tác bên phải |
| kiểm khuôn | **validation**, **schema** | máy chủ đối chiếu mỗi giá trị gửi lên với tập giá trị được phép; sai là từ chối |
| bảng hoạt động | **itinerary catalog** | `65` mục (`41` điểm tham quan + `22` quán cà phê + `2` mục buổi tối) dùng để xếp lịch; nằm ngoài kho bài viết |
| cụm | **cluster** | nhóm các điểm nằm cùng khu vực (như Kinh thành, bờ nam sông Hương, khu lăng Thủy Xuân); có `8` cụm |
| hỏi lại ba tầng | **3-tier clarify** | ba nấc hội thoại khi nhắn xin lập lịch tự do: thiếu ngày → cần bổ sung (có nút *Xếp nhanh ngay*) → sẵn sàng xác nhận xếp lịch |
| lịch đã lưu | **saved itinerary** | bản khung lịch mới nhất gắn mã phiên bản của cuộc trò chuyện, máy chủ giữ trong bộ nhớ |

## Người dùng chọn bảy ô gọn trên biểu mẫu ngang, máy chủ kiểm lại chặt chẽ

Biểu mẫu trên trang Lên kế hoạch bố trí nằm ngang gọn ở đầu trang (khi đã xếp xong lịch sẽ tự thu gọn lên trên để nhường chỗ cho khung chia đôi, bấm để mở lại khi cần), gồm **`7` ô hiển thị gọn** (bỏ ô *Có người lớn tuổi* khỏi giao diện web chính để gọn hơn — dù máy chủ và hội thoại chat vẫn hỗ trợ đầy đủ tham số người lớn tuổi) và có lựa chọn **Homestay**. Chỉ số ngày là bắt buộc.

| Ô | Giá trị được phép | Làm đổi lịch thế nào |
|---|---|---|
| Số ngày | **`1` tới `7`** (nâng từ `1–5` từ `08/12/2026`) | số ngày của lịch |
| Người lớn | `1` tới `10` (trong chat không tự điền ngầm `2` nếu chưa nói) | **không** làm đổi khung lịch; hiển thị ở dòng tóm tắt đầu lịch |
| Trẻ em | `0` tới `6` | có trẻ em ⇒ lịch nhẹ: mỗi buổi `1` điểm, buổi tối `1` hoạt động nhẹ, tránh điểm nhiều bậc thang **xuyên cả các cụm khác nhau** (`0/315` tổ hợp vi phạm); đầu thẻ ghi *"nhẹ nhàng"* dù chọn kiểu đi nào (bài 28) |
| Có người lớn tuổi *(trên máy chủ & chat)* | có / không | tương tự có trẻ em (ẩn khỏi biểu mẫu web chính, vẫn giữ ở dữ liệu máy chủ & lập lịch tự do) |
| Kiểu đi | nhẹ nhàng · cân bằng · khám phá nhiều | số điểm tối đa mỗi buổi (bài 28) |
| Sở thích | chọn tự do tối đa **`5`** loại (ẩn lựa chọn chụp ảnh trên web chính còn `4` nhóm hiển thị) | ưu tiên các điểm đúng sở thích lên trước; khi tinh chỉnh vẫn giữ đủ từ `3` sở thích trở lên |
| Ngày đi | từ hôm nay tới `180` ngày sau; được bỏ trống | thứ trong tuần, mùa, dự báo mưa |
| Hạng chỗ ở | `1` sao · `2–3` sao · `4–5` sao · **Homestay**; được bỏ trống | đổi nhóm lưu trú gợi ý ở khối **"Nơi ở"** (bài 30) |

Khi bấm xếp lịch, máy chủ kiểm từng giá trị theo đúng kiểu dữ liệu và tập cho phép; sai một trường là từ chối ngay với câu *"Yêu cầu không hợp lệ."*. Lượt từ biểu mẫu đi đường thẳng vào bộ xếp lịch: không qua bước xếp loại câu, không tra web và không dùng bộ nhớ câu trả lời `24` giờ.

## Bảng hoạt động `65` mục, `63` toạ độ và `47` ảnh lịch

Lịch không xếp trực tiếp từ văn xuôi của `269` bài kho mà từ các bảng chuẩn có cấu trúc:

- **Bảng hoạt động (`65` mục):** gồm **`41` điểm tham quan chính** + **`22` quán cà phê mở rộng** + **`2` mục chỉ dùng buổi tối** (AEON Mall Huế và công viên ven sông Hương). Mỗi dòng mang tên, tên gọi tắt, cụm khu vực, loại sở thích, thời lượng (`75` phút hoặc `150` phút), buổi hợp lệ, giờ mở cửa, trong nhà/ngoài trời, mức độ bậc thang, thứ/mùa hoạt động và mã bài kho dẫn nguồn. Hầu như mọi ô giờ mở cửa và thời lượng đều có dòng ghi căn cứ (từ kho, trang chính thức hoặc ước lượng).
- **Bảng toạ độ bản đồ lịch (`63` điểm):** giữ vị trí địa lý hợp lệ cho `63` trên `65` mục (hiện thiếu vị trí riêng cho Không gian lưu niệm Lê Bá Đảng và AEON Mall Huế).
- **Bảng ảnh lịch (`47` ảnh):** giữ `47` ảnh lịch tự lưu trên máy chủ cho `41` điểm chính và `6` mục tối cũ (`18` quán cà phê mới hơn dùng ảnh dự phòng từ bài kho tương ứng khi cần).
- **Bảng lưu trú (`176` cơ sở):** gồm `136` khách sạn (`1–5` sao) và `40` homestay sạch dùng cho khối Nơi ở theo hạng đã chọn.

Toàn bộ các bảng này được máy chủ kiểm tra tính hợp lệ ngay lúc khởi động (quyết định 4).

## Một lượt lập lịch thật và khung chia đôi hai chiều

Khi bấm xếp lịch: (1) máy chủ kiểm các giá trị đầu vào (`1–7` ngày); (2) bộ xếp xác định chọn điểm (lọc tránh điểm nhiều bậc thang xuyên cả các cụm khi nhóm có trẻ em/người lớn tuổi), chia buổi, tính giờ và kiểm qua `25` luật; (3) lấy đoạn trích kho cho từng điểm; (4) gửi khung lịch về trình duyệt ngay (~`0,2` giây); (5) gọi model `gpt-6-luna` một lần ở mức suy luận thấp để viết câu mô tả từng điểm và kiểm lại không sai tên hay sự thật (~`9` giây trên ví dụ 3 ngày).

**Khung chia đôi (Split-View) và đồng bộ hai chiều.** Sau khi xếp xong trên máy tính, biểu mẫu thu gọn thành thanh ngang phía trên, bên dưới chia hai cột cân đối: bên trái là danh sách thẻ lịch từng ngày (tên điểm bấm mở thẳng bài đọc trong mục Khám phá, dưới lịch là chỗ ở **`2` nút** *Tìm giá* & *Xem bản đồ*, nút chọn bảng màu **PowerPoint `.pptx`** và nút mở **Sổ tay `.docx`** — không còn `.ics` hay `In / Lưu PDF`); bên phải là **bản đồ Esri** bám theo khi cuộn, có nút lọc từng ngày và **vẽ đường nét đứt nối các điểm theo đúng thứ tự tham quan**. Khi người dùng bấm vào một điểm ở danh sách lịch, bản đồ chuyển tới ghim tương ứng; ngược lại bấm vào ghim trên bản đồ cũng làm nổi đúng điểm đó trong lịch.

**Sửa bằng lời và hoàn tác.** Muốn sửa lịch đang mở, người dùng nhắn ở khung Trợ lý Huế (như *"Bỏ Lăng Tự Đức khỏi lịch"*): lịch tự cập nhật, hoàn tác được một bước bằng nút **"Hoàn tác lần sửa này"** (giữ nguyên cảnh báo `112`).

## Lập lịch tự do trong ô chat: hỏi lại ba tầng và không tự ghi đè

Khác với thiết kế ban đầu chỉ trả về đường dẫn nhắc sang trang Lên kế hoạch, hệ thống hiện mở chính thức luồng **lập lịch tự do ngay trong ô chat** nhưng kiểm soát qua xác nhận nhiều tầng:

1. **Cổng lọc bằng JSON có cấu trúc (ưu tiên trước quy tắc cứng):** nhận diện yêu cầu tạo *"lịch trình"* hoặc *"hành trình"* đi Huế (và các câu đổi ý đòi xếp lại lịch mới hoàn toàn khi đang có lịch cũ, trong khi giữ các câu sửa cục bộ từng ngày/buổi ở đúng luồng sửa lịch của bài 31 — đồng thời ưu tiên xét lệnh làm thay đổi toàn bộ lịch trước khi rơi về sửa cục bộ, và miễn kiểm tra *"ngoài Huế"* cho Bảo tàng Hồ Chí Minh). Trước đây dùng quy tắc chữ cứng đứng trước chỉ bắt đúng `4/12` ca; từ `08/12/2026`, model trả **khuôn JSON có cấu trúc** ngay bước đầu (`12/12` ca thật, **`0/8`** bắt nhầm dương giả) và chỉ rơi về quy tắc cứng khi đầu ra rỗng.
2. **Trích tham số không tự bịa:** gọi `gpt-6-luna` ở mức suy luận thấp để bóc số ngày (`1–7`), số người (không tự điền ngầm `"2 người lớn"` khi người dùng không nói), kiểu đi, sở thích (giữ đủ `> 2` sở thích), ngày đi và hạng lưu trú (nếu không nêu số ngày thì bắt buộc để trống chứ không tự đoán).
3. **Luồng hỏi lại ba tầng qua thẻ nháp xác nhận:**
   - **Tầng 1 (thiếu số ngày):** giữ bản nháp trong bộ nhớ cuộc, hiện nút chọn ngày từ **`1` tới `7` ngày**; lượt ngay sau gõ *"3 ngày"* được ghép thẳng không tốn thêm lượt gọi model (`0 đồng`).
   - **Tầng 2 (cần bổ sung):** khi có số ngày nhưng còn thiếu chi tiết tuỳ chọn, thẻ cho người dùng chọn bổ sung và có sẵn nút **"Xếp nhanh ngay"** để đi thẳng vào xếp lịch nếu không muốn điền thêm, bên cạnh **"Xếp lịch theo lựa chọn"** và **"Sửa thông tin"**.
   - **Tầng 3 (sẵn sàng):** hiện thẻ **"Xác nhận thông tin lịch trình"** kèm tóm tắt tham số (có bước nhắc lại đúng ràng buộc cá nhân trước khi chốt lịch; nếu đang mở lịch cũ thì kèm cảnh báo **"Dùng lịch mới này (sẽ thay lịch đang mở)"**) cùng hai nút **"Xếp lịch"** và **"Sửa thông tin"**. Chỉ khi người dùng bấm **"Xếp lịch"** thì bộ xếp lịch chuẩn mới chạy và thay lịch; sau khi xếp xong còn hiện các chip tinh chỉnh nhanh `0 đồng` (đổi nhịp, đổi nhóm; đã sửa lỗi tham số khi tinh chỉnh lịch `6–7` ngày).

Nếu một câu xin lịch không đi vào luồng tự do (ví dụ đang tắt cờ hoặc câu mơ hồ), hệ thống trả lời từ kho kèm dòng dẫn sang trang Lên kế hoạch. Khi cuộc trò chuyện đã có lịch, câu hỏi tiếp theo (như *"Ngày 1 đi hết mấy tiếng?"* hay hỏi bữa ăn, giờ buổi tối) được trả lời dựa trên bản in cấu trúc đầy đủ của chính lịch đang lưu (hiển thị đủ cả bữa ăn lẫn giờ buổi tối chính xác). Toàn bộ thao tác đọc/ghi, hoàn tác và lập lịch tự do trong cùng cuộc trò chuyện đều đi qua khoá đồng thời để tránh bấm nhầm chồng lấn.

## Quyết định và lý do

### 1. Vì sao vừa có biểu mẫu ngang `7` ô vừa có lập lịch tự do, và cả hai đều chốt bằng xác nhận?

- **Đã chọn:** giữ biểu mẫu ngang **`1–7` ngày** với **`7` ô gọn** trên trang riêng, đồng thời mở lập lịch tự do trong chat nhưng buộc đi qua **thẻ xác nhận ba tầng** rồi mới gọi chung một bộ xếp lịch của máy chủ.
- **Vì sao:** người quen bấm chọn cần biểu mẫu trực quan gắn bản đồ chia đôi; người quen nhắn tự do muốn khởi tạo ngay trong chat nhưng trước đây hai lần thử cho model tự gọi thẳng công cụ xếp lịch đều trượt sàn vì dễ hiểu nhầm số ngày hoặc ghi đè mất lịch đang sửa dở. Bắt buộc xác nhận qua thẻ nháp vừa tiện cho người gõ tự do vừa bảo đảm không tự ý thay lịch cũ.
- **Cách khác:** chỉ dùng biểu mẫu (đã chạy trước cuối tháng 11) hoặc cho model tự xếp thẳng từ câu gõ (đã đo hai lần trước đây và bị loại).
- **Cái giá:** người nhắn xin lịch trong chat phải bấm thêm một nhịp xác nhận trên thẻ nháp trước khi lịch thật được tạo.

### 2. Vì sao xếp lịch là việc của chương trình, còn model chỉ bóc tham số hoặc viết câu mô tả?

- **Đã chọn:** chương trình chọn điểm, chia buổi, tính giờ, chọn quán, gắn ảnh và kiểm `25` luật; model chỉ trích tham số đầu vào (nếu nhắn trong chat) và viết mô tả cho từng điểm đã xếp.
- **Vì sao:** model ngôn ngữ dễ tính nhầm tổng giờ, tự bịa giờ mở cửa hoặc phá vỡ khuôn lịch khi danh sách điểm thay đổi.
- **Cách khác:** để model tự xếp lịch từ văn xuôi trong kho (không dùng).
- **Cái giá:** lịch bị giới hạn trong `65` mục của bảng hoạt động; điểm nằm ngoài bảng này sẽ không bao giờ được xếp tự động.

### 3. Vì sao máy chủ kiểm lại các giá trị, khi biểu mẫu đã chỉ cho bấm giá trị đúng?

- **Đã chọn:** máy chủ kiểm khuôn từng giá trị và từ chối cả yêu cầu nếu sai một trường.
- **Vì sao:** dữ liệu gửi từ trình duyệt luôn được coi là dữ liệu không đáng tin cậy tuyệt đối vì có thể bị sửa hoặc gửi trực tiếp tới API.
- **Cách khác:** tin hoàn toàn phần kiểm tra ở trình duyệt (không làm).
- **Cái giá:** tập giá trị hợp lệ giữa trình duyệt và máy chủ phải đồng bộ chặt qua cấu hình lấy lúc tải trang.

### 4. Vì sao bảng hoạt động có một chỗ sai thì máy chủ không bật lên?

- **Đã chọn:** lúc khởi động, máy chủ kiểm toàn bộ bảng hoạt động (`65` mục), bảng toạ độ (`63` điểm), bảng ảnh (`47` ảnh) và các bài nguồn tương ứng; sai là dừng hẳn và báo rõ chỗ sai.
- **Vì sao:** tránh tình trạng âm thầm tắt mất trang Lên kế hoạch hoặc phát hiện lỗi giữa chừng khi người dùng đang xếp lịch.
- **Cách khác:** bỏ qua bảng lỗi và chạy riêng phần hỏi đáp (chưa thử).
- **Cái giá:** một lỗi nhỏ ở bảng dữ liệu hoặc thiếu đồng bộ chỉ mục có thể chặn toàn bộ quá trình khởi động máy chủ.

## Nếu… thì sao

| Nếu | Hệ thống làm gì | Người dùng thấy gì | Đã có chưa |
|---|---|---|---|
| gửi giá trị sai khuôn (ngày đi quá `180` ngày, số ngày ngoài `1–7`) | từ chối yêu cầu ngay ở cổng kiểm | *"Yêu cầu không hợp lệ."* | đã có |
| nhắn xin lịch trong chat thiếu số ngày | giữ bản nháp trong bộ nhớ cuộc | thẻ nháp kèm nút chọn `1..7 ngày` và nút điều chỉnh | đã có |
| nhắn đổi ý xếp lại lịch mới khi đang có lịch cũ | không tự xoá lịch cũ; bật thẻ xác nhận cảnh báo | dòng cảnh báo *"Dùng lịch mới này (sẽ thay lịch đang mở)"* kèm nút **"Xếp lịch"** | đã có |
| lượt xếp lại từ thẻ xác nhận gặp lỗi hoặc bị bấm Dừng | khôi phục giữ nguyên lịch hợp lệ trước đó | thông báo *"Chưa xếp được lịch mới. Lịch trước vẫn đang dùng."* | đã có |
| bảng hoạt động sai hoặc đoạn mô tả mất khỏi chỉ mục | dừng quá trình khởi động máy chủ | hệ thống không lên được tới khi người vận hành sửa bảng | đã có |
| máy chủ khởi động lại giữa cuộc | mất lịch đang giữ trong bộ nhớ | thẻ lịch cũ ở giao diện không sửa/xuất được tiếp; cần xếp lại | đã có |

## Dễ nhầm

- **"Lịch được xếp trực tiếp từ văn xuôi của 269 bài kho."** Không. Lịch xếp từ bảng hoạt động **`65` mục** (`41` điểm + `22` quán cà phê + `2` mục tối); kho chỉ cung cấp đoạn văn để model viết mô tả.
- **"Nhắn xin lịch trong ô chat sẽ ghi đè ngay lịch đang xem."** Không. Luôn hiện thẻ xác nhận ba tầng; lịch cũ giữ nguyên cho tới khi người dùng bấm nút **"Xếp lịch"**.
- **"Lịch ở trang Lên kế hoạch xếp một đường, trong ô chat xếp một đường khác."** Sai. Cả hai đều chạy qua **cùng một bộ xếp xác định duy nhất** của máy chủ.

## Câu hỏi tự kiểm

Thử trả lời bằng lời của mình trước khi bấm mở đáp án.

<details>
<summary>1. Bảng dữ liệu đứng sau trang Lên kế hoạch hiện gồm bao nhiêu mục hoạt động, toạ độ và ảnh?</summary>

Bảng hoạt động có **`65` mục** (`41` điểm tham quan + `22` quán cà phê + `2` mục chỉ dùng buổi tối là AEON Mall và công viên ven sông Hương), bảng toạ độ bản đồ lịch có **`63` điểm hợp lệ**, bảng ảnh lịch có **`47` ảnh** và bảng lưu trú có **`176` cơ sở** (`136` khách sạn + `40` homestay).

</details>

<details>
<summary>2. Hỏi lại ba tầng khi lập lịch tự do trong ô chat gồm những bước nào?</summary>

Tầng 1: thiếu số ngày → hiện chip chọn `1..7 ngày`; Tầng 2: cần bổ sung → hiện tuỳ chọn kèm nút **"Xếp nhanh ngay"**; Tầng 3: sẵn sàng → thẻ **"Xác nhận thông tin lịch trình"** (nhắc đúng ràng buộc cá nhân và có cảnh báo nếu sắp thay lịch đang mở) chờ người dùng bấm **"Xếp lịch"**.

</details>

<details>
<summary>3. Trên khung chia đôi của trang Lên kế hoạch, bản đồ lịch trình tương tác với danh sách ra sao?</summary>

Bản đồ **Esri** đứng cạnh danh sách lịch, **vẽ đường nét đứt nối các điểm từng ngày**, tự theo ngày đang đọc khi cuộn và bấm qua lại đồng bộ hai chiều giữa điểm trên thẻ lịch với ghim trên bản đồ.

</details>

## Cấu hình đang chạy

| Mục | Giá trị | Dùng để làm gì, vì sao là giá trị này | Đã thử giá trị khác chưa |
|---|---|---|---|
| Bố cục trang | Biểu mẫu ngang (thu gọn khi có lịch) + **khung chia đôi** + chọn **Homestay** | Đủ chỗ cho danh sách lịch và bản đồ nét đứt song song | trước dùng cột cố định 3 phần |
| Bảng hoạt động | **`65` mục** (`41` điểm chính + `22` quán cà phê + `2` mục tối) | Nguồn duy nhất để bộ xếp chọn điểm, tính giờ và gán buổi | phát triển dần từ bảng `34` rồi `47` dòng cũ |
| Bảng toạ độ lịch | **`63` điểm** có toạ độ (trừ Lê Bá Đảng và AEON Mall) | Vẽ ghim và đường nối nét đứt trên bản đồ lịch | — |
| Bảng ảnh lịch | **`47` ảnh** (`41` điểm + `6` mục tối cũ) | Hiện ảnh thẻ lịch (`18` quán cà phê mới dùng ảnh dự phòng từ bài kho) | — |
| Bảng lưu trú | **`176` cơ sở** (`136` khách sạn + `40` homestay) | Chọn cơ sở gợi ý phù hợp hạng sao hoặc Homestay đã chọn | trước là `136` khách sạn |
| Lập lịch tự do trong chat | **Đang mở** (hỏi lại `3` tầng + chip tinh chỉnh `0` đồng) | Nhận yêu cầu tự nhiên và đổi ý xếp lại lịch mới mà không đụng sửa lịch cục bộ | hai bản cũ cho model tự gọi thẳng công cụ đều bị loại |
| Giới hạn biểu mẫu | **`1–7` ngày**, **`7` ô hiển thị gọn** (ẩn người lớn tuổi trên web chính), chọn tự do tối đa **`5` sở thích** (`4` nhóm hiển thị chính), ngày đi tối đa `180` ngày | Đủ độ dài tới `1` tuần và gọn gàng trên màn hình; máy chủ vẫn hỗ trợ người lớn tuổi trong chat | trước đây là `1–5` ngày, `8` ô, tối đa `2` sở thích |
| Mức suy luận model | Thấp (`low`) cho cả bóc tham số chat lẫn viết mô tả từng điểm | Nhanh (`~9s` mô tả, `~1,4–1,9s` bóc tham số), đủ chính xác vì khung do code dựng | — |

## Đã so

- **Biểu mẫu xác định vs model tự xếp từ đầu:** hai đợt thử nghiệm để model đọc câu và tự gọi công cụ xếp lịch đều không đạt ngưỡng chất lượng hợp người đi cùng (`3/5` lần 1; `21/27` và `15/27` lần 2), nên đồ án tách hẳn: bộ xếp xác định dựng toàn bộ khung và giờ, model chỉ bóc tham số (với thẻ xác nhận `3` tầng khi gõ tự do) và viết mô tả.
- **Lập lịch tự do trong chat (`29/11` và vá `01/12`):** đạt `80` ca kiểm tự động, `0/176` dương giả trên trọn bộ `176` câu mẫu dù đang có hay chưa có lịch cũ, và `3/3` lượt gọi thật trên `gpt-6-luna` xác nhận đúng ba kịch bản thiếu ngày, đổi ý xếp lại lịch mới và tạo lại lịch mới.
- **Bóc yêu cầu lập lịch tự do bằng JSON có cấu trúc vs quy tắc cứng (`08/12`, `$0,004342 USD`, `gpt-6-luna`):** trên `12` câu xin lịch thật và `8` câu dễ bắt nhầm, cách dùng khuôn JSON có cấu trúc trước (rơi về quy tắc cứng chỉ khi rỗng) đạt **`12/12`** ca thật so với **`4/12`** của quy tắc cứng và **`0/8`** dương giả bắt nhầm ⇒ **giữ và bật**.
- **Tránh điểm nhiều bậc thang liên cụm khi nhóm có trẻ em/người lớn tuổi (gói vá hậu Chương 4 `09/12`):** sửa thuật toán tìm điểm thay thế vượt qua nhiều cụm khu vực và khoá chặt nhóm nhiều bậc thang; kiểm tra vét cạn toàn bộ **`315` tổ hợp** đạt **`0/315` vi phạm** (và **`0` vi phạm** khi chạy trực tiếp trên `14` kịch bản nhiều lượt).
- **Lịch đã lưu đưa vào câu hỏi tiếp:** trên `3` kịch bản từng trả lời sai giờ/điểm, `100%` trả lời khớp lịch đang lưu và `0/57` lượt bị rút trích dẫn; sau bản vá `09/12` hiển thị đầy đủ cả bữa ăn lẫn giờ buổi tối chính xác.

## Giới hạn đã biết

- **Hai mục trong bảng `65` mục chưa có vị trí riêng trên bản đồ lịch (`63/65`):** Không gian lưu niệm Lê Bá Đảng và AEON Mall Huế.
- **Thao tác hoàn tác lịch giữ `1` bước trước đó và không giữ qua lần khởi động lại máy chủ.**
- **Số người lớn chưa làm thay đổi cấu trúc khung lịch** (giữ đồng nhất khung giữa đoàn 2 và 6 người lớn; chỉ nhóm có trẻ em hoặc người lớn tuổi mới đổi nhịp nhẹ).
- **Nếu mở ứng dụng ở hai tab trình duyệt cùng lúc hoặc tải lại trang ở Trang chủ/Trợ lý,** lịch đang lưu trong phiên cũ có thể bị thay thế.

## Chi tiết để tra

- **Tỷ trọng cột trong `41` điểm chính:** chia `8` cụm khu vực, `5` loại sở thích (di tích `19`, thiên nhiên `10`, chụp ảnh `9`, ẩm thực `7`, lễ hội – nghệ thuật `6`), thời lượng `21` điểm ngắn (`75` phút) và `20` điểm nửa buổi (`150` phút), `21` điểm có khung giờ mở cửa cụ thể, `29` ngoài trời / `6` trong nhà / `6` cả hai, `11` điểm nhiều bậc thang, cộng thêm **`22` quán cà phê** và **`2` mục tối** thành **`65` mục**.
- **Nhịp sửa lịch từ trang Lên kế hoạch:** hỗ trợ gõ trong khung Trợ lý Huế (bao gồm hỏi lại thiếu ngày/buổi, thêm vượt nhịp và sang khu, bỏ hết điểm ban ngày của một ngày để ngày đó chỉ còn buổi tối và bữa tối).

**Bài sau (bài 28):** chương trình xếp lịch theo những luật nào và thứ tự ưu tiên ra sao.

<details>
<summary>Nguồn (để giữ bài đúng — anh không cần đọc)</summary>

- **Biểu mẫu ngang, Homestay & Split-View:** `frontend/src/LenKeHoach.jsx` (`form-board`, `NGAN_SACH` gồm `["homestay", "Homestay"]`, `NHOM_DI`, Split-View thu gọn form), `frontend/src/LichV2.jsx` (`XuatLich`, `TheKhachSan`), `frontend/src/BanDoLich.jsx` (`L.polyline`, đồng bộ 2 chiều `onSelectItem` / `activeItemKey`).
- **Bảng dữ liệu `diem_v17`, `diem_toa_do_v12`, `bang_anh_v10`, `bang_luu_tru_lich_v8`:** `backend/config/settings.yaml` (`lich_trinh_bang_v2: diem_v17.json` `65` mục = `41` + `22` `la_quan` + `2` `chi_muc_toi`, `lich_trinh_toa_do: diem_toa_do_v12.json` `63` điểm, `bang_anh_v10.json` `47` ảnh, `bang_luu_tru_lich_v8_homestay.json` `176` cơ sở), `backend/llm/itinerary_v2/catalog.py`.
- **Kiểm khuôn biểu mẫu, dịch vụ lập lịch & điều phối:** `backend/llm/clarify_form.py`, `backend/llm/planning_service.py`, `backend/llm/planning_redirect.py`, `backend/llm/itinerary_v2/planner.py`, `backend/llm/itinerary_v2/presenter.py`, `backend/llm/assistant_parts/planning_flow.py`, `backend/api/route_deps.py`, `backend/api/routes/chat.py`, `backend/api/routes/chat_stream.py`, `backend/api/conversations.py`.
- **Lập lịch tự do 3 tầng, JSON có cấu trúc & `1–7` ngày:** `backend/llm/freeform_planning.py` (`LapLichTuDoOutput`), `backend/llm/clarify_form.py` (`SO_NGAY_TOI_DA = 7`, `SO_THICH_TOI_DA = 5`), `backend/tests/test_freeform_planning.py`, `frontend/src/LenKeHoach.jsx` (`7` ô hiển thị, ẩn `chup_anh` & `lon_tuoi` trên web chính), `frontend/src/chat.jsx` (`LapLichTuDoCard`: `1..7` ngày), `frontend/src/App.jsx` (`viTriGocTot`).
- **Tổng hợp `08/12–10/12` (JSON có cấu trúc, tránh bậc thang liên cụm, Bảo tàng HCM):** `session_prompt/HIEN_TRANG.md`, `report_agent/2026-12-08/a_thu_nghiem_p2qa01_p2qa02.md` (`B0` `4/12` → `H1` `12/12`, `0/8` FP, `$0,004342`), `report_agent/2026-12-09/TONG_HOP_GOI_VA_PA2_HAU_CHUONG4.md` (`0/315` vi phạm bậc thang, Bảo tàng HCM, sửa `6–7` ngày & `>2` sở thích).

</details>
