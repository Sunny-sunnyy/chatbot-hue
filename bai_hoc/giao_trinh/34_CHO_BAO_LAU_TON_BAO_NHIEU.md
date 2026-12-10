# Bài 34 — Người dùng chờ bao lâu, một câu tốn bao nhiêu tiền

*Cập nhật 10:34, ngày 10/12/2026 · khớp hệ thống hiện tại (**`75` tính năng mở, `10` tắt**, kho `269` bài / **`9.540` đoạn**, bảng điểm `65` mục; `gpt-6-luna`) · bổ sung trọn **độ trễ toàn chặng cục bộ & chi phí OpenAI của Chương 4 (`09/12/2026`)** (`2,89s/6,92s` hỏi–đáp kho, `7,74s/16,85s` tra web, `3,35s/6,08s` lập lịch, `2,16s/5,39s` nhận ảnh đơn lẻ và `3,94s/8,89s` nhận ảnh + chat; tổng OpenAI Chương 4 **`$0,428224 USD`** công thức trên bộ Formal / **`$0,494048`** công thức đầy đủ nội bộ và **`$0,495742`** ghi sổ thực tế — **đã bao gồm** Pilot, chạy lại và `$0,023681 / $0,023736` kiểm trình duyệt Chromium `18` kịch bản), cộng **chi phí gói vá hậu Chương 4 (`$0,158478 USD`)** và các thí nghiệm `08/12` (`$0,047796` trí nhớ `5` lượt + `$0,004342` bóc tham số lịch, rút độ trễ lượt `5` chuỗi thử đầu `37,01s → 3,49s`); bỏ toàn bộ chi phí mô hình dự phòng theo quy tắc trình bày · các mốc trước (Đợt 6–9): Nguồn.*

**Bài trước đã biết:** ở ví dụ chính, gần như toàn bộ `3,7` giây là model viết (bài 6); model viết `gpt-6-luna` trả chữ chạy dần mượt mà so với mô hình thử nghiệm trước kia vốn trả chữ một lần (bài 33).
**Bài này thêm:** thời gian chờ toàn chặng thực tế của từng luồng (`T_total` tại bản Chương 4), chi phí OpenAI qua từng đợt đo chính thức, trang theo dõi, và bộ nhớ câu trả lời `24` giờ — thứ duy nhất làm một câu vừa nhanh gần như tức thì vừa không tốn tiền.

## Ý chính

- **Độ trễ toàn chặng cục bộ ở bản Chương 4 (`09/12/2026`, `gpt-6-luna`, chạy tuần tự `1` luồng):** hỏi–đáp kho có trung vị **`2,89` giây** (`95%` lượt dưới `6,92` giây); lập lịch có trung vị **`3,35` giây** (`6,08` giây ở mức `95%`); nhận ảnh đơn lẻ **`2,16` giây** (`5,39` giây ở mức `95%`), cả lượt nhận ảnh + chat **`3,94` giây** (`8,89` giây ở mức `95%`); còn nhánh tra web động chậm hơn hẳn với trung vị **`7,74` giây** (`16,85` giây ở mức `95%`) vì phải gọi cả dịch vụ tìm web lẫn một lượt model riêng để tóm tắt kiểm nguồn.
- **Ở lượt thường, lượt chậm là lượt có câu trả lời dài**, không phải lượt gọi nhiều công cụ: trong bộ dữ liệu tách bước trước đây, `15` trên `16` lượt quá `15` giây có phần lớn thời gian nằm ở lần viết cuối (`72%`).
- **Tin dài nhiều ý & tác dụng của bản tóm tắt hội thoại:** các câu hỏi nhiều ý có tìm thêm theo vế từng tốn `25–34` giây; gần đây ở chuỗi hỏi tiếp `5` lượt (`08/12`), nhánh **tóm tắt hội thoại ngắn** kết hợp cắt gọn `700` ký tự đã giúp lượt `5` chuỗi thử đầu rút từ `37,01` giây xuống **`3,49` giây**.
- **Hạ mức suy luận chỉ mua rất ít thời gian ở câu thường**, trong khi ở tin dài hoặc lập hồ sơ mức vừa lại dễ bỏ sót dữ kiện hoặc đắt gần gấp đôi (bài 33). Hai cách rút độ trễ lớn nhất (chữ chạy dần của `gpt-6-luna` và tách bộ đệm tiền tố) đều đã bật.
- **Chi phí API OpenAI (`gpt-6-luna`) minh bạch qua từng đợt:** trung bình một câu hỏi–đáp kho trên `gpt-6-luna` chỉ khoảng **`$0,0004 USD`**; toàn bộ bộ thực nghiệm chính thức Chương 4 (`09/12`) tốn **`$0,428224 USD`** theo công thức bộ Formal (tổng chiến dịch nội bộ là **`$0,494048`** theo công thức / **`$0,495742`** ghi sổ thực tế — **đã bao gồm** phần Pilot, chạy lại và `$0,023681 / $0,023736` kiểm trình duyệt Chromium `18` kịch bản); gói vá hậu Chương 4 tốn **`$0,158478 USD`**; và hai thử nghiệm cải tiến ngày `08/12` tốn `$0,052138 USD`. Mỗi lượt đều ghi một dòng số trong sổ số đo.
- **Bộ nhớ câu trả lời `24` giờ:** người sau gõ đúng câu người trước đã hỏi, ở lượt đầu một cuộc mới, thì nhận lại câu trả lời cũ trong khoảng `0,1` giây, **`0 USD`** (khớp đúng chữ, không khớp theo nghĩa).

## Từ dùng trong bài

| Tên trong bài | Tên gốc | Nghĩa |
|---|---|---|
| chờ tới chữ đầu | **time to first text** | từ lúc bấm gửi tới lúc chữ đầu tiên của câu trả lời hiện ra |
| lần viết cuối | **final generation call** | lời gọi model viết ra câu trả lời người dùng đọc |
| vòng công cụ | **tool round** | một lời gọi model chỉ để xin tìm thêm hay xin một công cụ, chưa viết câu trả lời (bài 21) |
| trung vị | **median**, **p50** | số đứng giữa khi xếp các lượt từ nhanh tới chậm; một nửa nhanh hơn, một nửa chậm hơn |
| bộ nhớ câu trả lời | **answer cache** | chỗ máy chủ giữ câu trả lời đã viết để trả lại cho người sau hỏi đúng câu đó |
| trang theo dõi | **monitoring page** | trang riêng của chủ dự án, bảng số lượt, kết cục, thời gian, tiền theo ngày |

## Thời gian chờ đi vào lần viết cuối

Số dưới đây tách từng lời gọi model của 49 lượt hỏi đáp thường (bỏ lượt lập và sửa lịch), lượt người dùng mô phỏng chạy một mình trưa 21/11.

| Phần của một lượt (trung vị) | Claude Sonnet 5.5, mức cao | gpt-6-luna |
|---|---|---|
| cả lượt | **13,0 giây** | 10,1 giây |
| lần viết cuối | **9,7 giây — 72 %** | 4,2 giây — 51 % |
| các vòng công cụ | 3,1 giây — 25 % (2 vòng, 2,2 giây một vòng) | 4,3 giây — 46 % (2 vòng, 2,0 giây một vòng) |
| tìm kho và công cụ của chương trình | 0,7 giây — 3 % | 0,2 giây — 3 % |
| xếp loại câu | 0,5 giây, chạy song song, không cộng | 1,5 giây, chạy song song, không cộng |
| token viết ra ở lần viết cuối · tốc độ | 1.075 (204 để suy luận) · 114 token mỗi giây | 449 (211 để suy luận) · 101 token mỗi giây |

Đọc bảng:

- **Claude không sinh chữ chậm hơn**; nó viết nhiều chữ hơn. Phần chữ người dùng đọc khoảng 870 token so với khoảng 240 (3,6 lần).
- **Lượt chậm là lượt viết dài.** Ở 16 lượt quá 15 giây, lần viết cuối là phần lớn nhất ở 15 lượt, ra trung vị 1.562 token. Số vòng công cụ của lượt chậm vẫn là 2. Vì vậy đếm "lượt có tìm thêm thì chậm hơn bao nhiêu" là đọc sai: lượt tìm nhiều cũng thường là lượt trả lời dài.
- **Phần của chương trình không có gì để cắt**: tìm kho, công cụ, xếp loại cộng lại chưa tới 1,5 giây.

**Chờ tới chữ đầu.** Với Claude, chữ tới một lần khi model viết xong (bài 33), nên chờ tới chữ đầu gần bằng thời gian tới lúc câu trả lời xong: trung vị khoảng 13,0 giây trên 153 lượt tối 21/11 (điều kiện đo ở "Chi tiết để tra").

## Các lần làm nhanh đã giữ đều là bớt một chỗ phải đợi

Với gpt-6-luna (01/11–10/11), ba lần làm nhanh được giữ: chữ hiện dần, chạy xếp loại câu song song với việc tìm và viết, và chương trình tính sẵn ngày cho câu có ngày (bảng ở nửa để tra). Với Claude, chữ hiện dần không còn tác dụng vì chữ tới một lần. Lần làm nhanh lớn nhất với Claude là **bỏ mục "Từ web" ở tin nhiều ý đã trả lời được một phần** (bật 22:20 21/11, sau một lượt thật 11 tin): mục web chỉ còn mở khi cả câu bị từ chối; 11 trên 11 tin nhanh hơn, trung vị nhanh hơn 5,8 giây, bớt một lời gọi model mỗi lượt.

## Một câu tốn bao nhiêu, và tiền được ghi ở đâu

Tiền một lần gọi = token vào nhân giá vào, cộng token viết ra (kể cả suy luận) nhân giá ra, theo bảng giá của đúng hãng đã gọi (bài 33); chương trình cộng cả lượt.

| Lượt | Model / Nguồn đo | Tiền OpenAI (`USD`) |
|---|---|---|
| trung bình một câu hỏi–đáp có nguồn (`66` câu đầu bộ mẫu) | `gpt-6-luna` | khoảng **`$0,00039 USD`** |
| lượt trúng bộ nhớ câu trả lời `24` giờ | — | **`$0 USD`** |
| thử nghiệm trí nhớ `5` lượt + tóm tắt (`6` chuỗi / `24` lượt, `08/12`) & bóc tham số lịch (`08/12`) | `gpt-6-luna` | **`$0,047796 USD`** & **`$0,004342 USD`** |
| **bộ thực nghiệm chính thức Chương 4 (`09/12/2026`)** | `gpt-6-luna` | **`$0,428224 USD`** theo công thức bộ Formal (`$0,494048` công thức đầy đủ chiến dịch nội bộ / `$0,495742` ghi sổ thực tế — **đã gồm** Pilot, chạy lại và **`$0,023681` / `$0,023736 USD`** kiểm trình duyệt Chromium `18` kịch bản) |
| **gói vá hậu Chương 4 (`09/12/2026`)** | `gpt-6-luna` | **`$0,158478 USD`** theo công thức (`$0,158358` ghi sổ), gồm kiểm cặp tra web **`$0,042329 USD`** và thử nghiệm lại `4` biến thể ảnh **`$0,049208 USD`** |

*(Ghi chú: hệ thống chính chạy thống nhất OpenAI `gpt-6-luna`; phần đối chiếu model dự phòng khác hãng trước đây chỉ giữ làm tham khảo về thời gian/độ dài chữ, không hạch toán chi phí vào bảng này.)*

Mỗi lượt máy chủ ghi một dòng số (kết cục, token, tiền, thời gian), không có chữ câu hỏi; chi tiết sổ và trang theo dõi ở "Chi tiết để tra".

## Bộ nhớ câu trả lời: trả lại câu đã viết, khi gõ đúng chữ

Một người hỏi một câu về Huế và được trả lời từ kho. Trong 24 giờ sau, người sau (kể cả chính người đó ở một cuộc mới) gõ **đúng câu đó** làm câu đầu tiên của một cuộc mới thì máy chủ trả lại câu trả lời đã lưu: cùng chữ, cùng nguồn, cùng dòng ghi chú, không tìm kho, không gọi model. Lần thử thật 20/11 trên trình duyệt (gpt-6-luna): lượt đầu 7,5 giây, lượt trúng 0,11 giây.

- **"Đúng câu"** nghĩa là giống từng chữ, chỉ bỏ qua chữ hoa thường và khoảng trắng thừa. Khác một dấu thanh, thiếu dấu "?" là không trúng.
- **Chỉ lượt đầu của một cuộc.** Câu thứ hai trở đi mang nghĩa phụ thuộc câu trước. Lượt bấm nút, gửi biểu mẫu hay chọn thẻ cũng không tra và không lưu.
- **Chỉ lưu lượt trả lời thuần từ kho.** Không lưu câu từ chối, lượt có mục web, lượt dùng công cụ đổi theo giờ hay theo người (danh sách đủ ở "Chi tiết để tra").
- **Nhiều nhất 500 câu**, đầy thì bỏ câu lưu sớm nhất; nằm trong bộ nhớ máy chủ, khởi động lại là mất. Kho, lời dặn, model, tính năng hay bản chương trình đổi thì bản cũ không còn trúng.

Việc trả lại không cần model hay Qdrant, nên chạy cả khi hai khối đó hỏng ("Nếu… thì sao").

## Quyết định và lý do

### 1. Vì sao không cắt thêm thời gian chờ, khi lượt đứng giữa vẫn 13 giây?

- **Đã chọn:** không mở thêm hướng làm nhanh nào cho Claude lúc này.
- **Vì sao:** hai hướng lợi lớn đều là thứ chủ dự án đã quyết. Chữ chạy dần cần thêm quyền cho bộ khoá Bedrock, và khi đổi tạm chủ dự án ghi "không cần stream thật" (ước: chờ tới chữ đầu còn khoảng 5,5 tới 6 giây). Câu trả lời ngắn hơn: chủ dự án đã chọn nhận độ dài (ước: bớt một phần ba chữ được khoảng 2,5 giây). Hạ mức suy luận chỉ mua khoảng 0,3 giây trên 66 câu, một lượt.
- **Cách khác:** cho công cụ tìm kho nhận hai ba câu tìm trong một lần gọi, bớt một vòng khoảng 2,2 giây ở lượt model tìm thêm hai lần (64 trên 153 lượt, lúc đó trần là 2): chưa thử; phép đếm trưa 22/11 cho thấy tin ngắn gần như không còn vòng tìm thêm để bớt, tin dài lợi dưới 10 %, nên ý này đã hạ xuống hàng thấp. Bớt số lần tìm ở lượt thường: không làm, vì 47 trên 49 lượt tìm thêm một lần và 55 trên 61 lượt tìm thêm hai lần có trích đúng đoạn của lần tìm thêm đó. Ở tin dài nhiều ý, bớt lần tìm thứ hai và hạ mức suy luận cả lượt đã đo ngày 22/11, cả hai bỏ theo tiêu chí ghi trước (bài 23, 33); hạ mức chỉ ở lần viết cuối: đếm 23/11, trần khoảng 6 trên 25 giây, không làm ("Đã so").
- **Cái giá:** người dùng nhìn thẻ chờ đứng ở bước "Đã tìm trong kho, đang chuẩn bị câu trả lời…" khoảng 10 giây ở lượt đứng giữa, lúc model viết câu cuối; khi chạy một mình, một phần ba số lượt quá 15 giây.

### 2. Vì sao xếp loại câu chạy song song với việc tìm và viết?

- **Đã chọn:** câu về Huế được tìm và viết ngay, cùng lúc với bước xếp loại; chữ được giữ lại cho tới khi biết tuyến.
- **Vì sao:** đã đo ngày 04/11 (gpt-6-luna, 20 cặp): chữ đầu sớm hơn 1,37 giây ở trung vị, 90 lượt an toàn không lỗi; chủ dự án duyệt bật.
- **Cách khác:** chạy lần lượt, xếp loại xong mới tìm: là bản trước đó, chậm hơn. Chạy song song cả câu chào hỏi: đã đo, bỏ.
- **Cái giá:** câu không về Huế cũng đã được gửi kèm đoạn kho tới model trước khi biết tuyến. Với Claude, số 1,37 giây chưa đo lại.

### 3. Vì sao chỉ nhớ lượt đầu của một cuộc mới, chỉ lượt trả lời từ kho, trong 24 giờ?

- **Đã chọn:** chỉ tra và chỉ lưu ở lượt đầu; chỉ lượt mà mọi công cụ đã chạy đều là tìm kho; 24 giờ; 500 câu.
- **Vì sao:** chủ dự án yêu cầu ngày 20/11: người khác hỏi lại câu đó ít phút sau thì phải lấy được câu trả lời cũ. Lượt đầu: câu sau phụ thuộc câu trước. Chỉ lượt từ kho: thời tiết, ngày, khoảng cách, lịch đổi theo giờ hay theo người (lý do ghi trong chương trình). Con số 24 giờ và 500 câu: chưa thấy ghi lý do. Điều thấy được: kế hoạch đặt hai số đó từ đầu.
- **Cách khác:** ghi bộ nhớ ra đĩa để sống qua lần khởi động lại: không làm.
- **Cái giá:** câu trả lời đầu tiên mà kém thì mọi người gõ đúng câu đó nhận lại bản kém ấy trong 24 giờ, tới khi khởi động lại máy chủ. Qua tốc độ trả lời, người ngoài đoán được "câu này đã có người hỏi" (mức thấp, câu du lịch chung).

## Nếu… thì sao

Một tình huống kể trọn. Lúc 9 giờ, người thứ nhất hỏi giá vé Đại Nội; `gpt-6-luna` trả lời trong khoảng vài giây, tốn cỡ `$0,0004 USD`; câu được lưu. Lúc 9 giờ 20, người thứ hai gõ đúng câu đó: câu trả lời hiện gần như ngay, **`0 USD`**. Người thứ ba gõ thiếu dấu "?": không trúng, chờ như thường. Trưa đó có người sửa giá trong kho rồi khởi động lại máy chủ: mọi câu đã lưu mất.

Lời báo là nguyên văn; các dòng đọc từ chương trình, trừ dòng có chữ **(đã thử)**.

| Nếu | Người dùng thấy gì | Đã có chưa / ai làm gì |
|---|---|---|
| tin dài nhiều ý (ba bốn việc trong một tin) **(đã thử, một tin, 6 lần)** | chờ khoảng 25–34 giây, suốt lúc đó chỉ có thẻ chờ rồi cả câu trả lời (đã nhìn trên trình duyệt 22/11, giao diện cũ: 29,5 giây; trên giao diện mới mới có ảnh chụp tự động lúc chờ, chưa đo thời gian); lượt phải viết lại tới 25–37 giây (ca này theo test và một lượt thật, chưa nhìn trên trình duyệt; trước 15:42: "Chi tiết để tra") | đúng thiết kế từ 14:47 22/11: đổi thời gian lấy câu trả lời đủ ý (bài 21) |
| câu trả lời rất dài | chờ lâu hơn, chữ tới một lần; quá 45 giây thì "Không thể tạo câu trả lời vào lúc này." | lượt chạy một mình lâu nhất 28 giây; trong ba lượt tối 21/11 (hai model chạy cùng lúc) có 1 lượt chạm 45 giây |
| Qdrant ngừng, câu đã nhớ **(đã thử)** | câu đã nhớ vẫn được trả lại; câu mới nhận "Hệ thống tra cứu tạm thời không khả dụng." | bật lại Qdrant (bài 6) |
| câu trả lời đầu tiên kém mà được nhớ | người sau gõ đúng câu nhận lại bản kém trong 24 giờ | khởi động lại máy chủ, hoặc tắt tính năng bộ nhớ câu trả lời |
| câu ngoài kho lọt được trả lời rồi được nhớ **(đã thấy trên trình duyệt trưa 23/11)** | người sau gõ đúng câu ở cuộc mới nhận câu lọt sau 0,008 giây | câu tỉnh khác: lượt đo nay 0 trên 20 lọt (bài 16), câu từ chối không được lưu; lần lọt khác vẫn bị giữ tới 24 giờ hoặc khi khởi động lại |
| nhiều người hỏi cùng lúc | mỗi lượt gọi model riêng; chưa có giới hạn số lượt chạy cùng lúc | chưa đo với Claude; mới đo một lần (27/10) |

## Dễ nhầm

- **"Mỗi vòng tìm thêm làm chậm khoảng 5 giây."** Ở lượt thường thì sai cách đọc: một vòng công cụ khoảng 2,2 giây; lượt tìm nhiều trông chậm hơn hẳn vì nó thường cũng là lượt trả lời dài. Ở tin dài nhiều ý thì gần đúng (Ý chính, gạch 3).
- **"Bộ nhớ câu trả lời hiểu câu gần giống."** Không. Khác một chữ là không trúng, cố ý.

## Câu hỏi tự kiểm

<details>
<summary>1. Thời gian chờ của lượt đứng giữa nằm chủ yếu ở đâu?</summary>

Lần viết cuối: 9,7 trên khoảng 13 giây (72 %); các vòng công cụ 25 %; phần của chương trình 3 %.

</details>

<details>
<summary>2. Vì sao không hạ mức suy luận cho nhanh?</summary>

Chỉ mua khoảng 0,3 giây ở câu thường; thời gian chủ yếu là số chữ viết ra. Ở tin dài, mức vừa nhanh hơn 8 giây nhưng bỏ sót dữ kiện kho có (bài 33).

</details>

<details>
<summary>3. Khi nào một câu được trả lại từ bộ nhớ, khi nào không?</summary>

Gõ đúng chữ, ở lượt đầu một cuộc mới, trong 24 giờ, câu gốc là lượt trả lời thuần từ kho. Không: khác một chữ (kể cả bỏ dấu hỏi cuối câu), câu thứ hai của cuộc, lượt có thời tiết, ngày, lịch, web, câu an toàn, và tin nhiều ý mà câu trả lời đầu còn dòng "Tư liệu chưa có thông tin về…".

</details>

<details>
<summary>4. Trang theo dõi lấy số từ đâu, và vì sao không lộ gì của người dùng?</summary>

Từ sổ số đo, mỗi lượt một dòng số không có chữ. Trang chỉ trả tổng theo ngày, cần khoá mới mở được.

</details>

## Cấu hình đang chạy

| Mục | Giá trị | Dùng để làm gì, vì sao | Đã thử giá trị khác chưa |
|---|---|---|---|
| `song_song_tra_loi` | bật | quyết định 2 | đã so với chạy lần lượt (gpt-6-luna) |
| `cache_cau_tra_loi` | bật (từ 20/11) | bộ nhớ câu trả lời | — |
| Bộ nhớ câu trả lời: hạn · trần | 24 giờ · 500 câu | quyết định 3 | — |
| `timeout_seconds` | 45 giây cho cả phần viết của một lượt | bài 6 | — |
| `bedrock.reasoning_default` | cao | bài 33 | bốn mức trên 66 câu |
| Sổ số đo | 10 MB mỗi file, giữ 3 file cũ | — | — |
| Trang theo dõi | 14 ngày; mở bằng `HUE_KHOA_THEO_DOI` | mục "Quyết định nhỏ hơn" (file sổ) và "Chi tiết để tra" | — |

## Đã so

**Hướng làm nhanh với Claude, ước từ số đã tách** (chưa đo hướng nào; bảng tính trưa 21/11):

| Hướng | Lượt đứng giữa | Lượt quá 15 giây | Ai quyết |
|---|---|---|---|
| chữ chạy dần thật | cả lượt không đổi; chờ tới chữ đầu 13 ⇒ khoảng 5,5–6 giây | khoảng 19 ⇒ 9 giây | cần quyền Bedrock; chủ dự án |
| hạ mức suy luận, riêng lần viết cuối | tối đa 1,8 giây (đo thật trên 66 câu một lượt: khoảng 0,3 giây) | tối đa 3,8 giây | nhóm; đã đo một phần; ở tin dài đếm 23/11, không làm (dưới) |
| hạ mức suy luận, riêng các vòng công cụ | tối đa 1,1 giây | tối đa 1,6 giây | nhóm |
| hạ mức suy luận, riêng xếp loại câu | 0 (vốn không suy luận, chạy song song) | 0 | — |
| bớt một vòng công cụ | khoảng 2,2 giây | khoảng 2,4 giây | nhóm; lượt thường chưa thử; tin dài nhiều ý đã đo 22/11, bỏ (bài 23) |
| câu trả lời ngắn hơn | mỗi 100 token bớt khoảng 0,9 giây; bớt một phần ba ≈ 2,5 giây | khoảng 3,3 giây | chủ dự án đã chọn nhận độ dài |

Giới hạn của các số: 49 lượt do model đóng vai du khách gõ, phần lớn tin hai ý nên câu trả lời dài hơn câu một ý; đo trên bản chương trình trưa 21/11.

Sau bảng tính này, hai hướng đã đo thật trên MỘT tin dài nhiều ý ngày 22/11 (Claude, tin gia đình 4 ý, 6 lượt mỗi bên, tiêu chí ghi trước) và đều bỏ: hạ mức suy luận xuống vừa cho cả lượt (bài 33, "Đã so") và bớt lần model tự tìm thứ hai bằng một vế tìm cố định ở lần tìm đầu (bài 23, "Đã so" dòng 14). Hai phép có hai mốc mức cao khác nhau (hai buổi), nên không so số của phép này với phép kia.

**Hạ mức suy luận chỉ ở lần viết cuối của tin dài** (phép đếm 0 đồng sáng 23/11 trên sổ các lượt đã chạy, không phải lượt đo mới). Vấn đề: ba bản soát của model khác hãng (22/11) cùng đề xuất, vì ở tin dài lần viết chiếm khoảng ba phần tư thời gian chờ. Phép đếm: sổ vết 22–23/11, Claude Sonnet 5.5 mức cao, 218 lượt trợ lý có ít nhất một vòng công cụ rồi viết; "tin dài" là 60 lượt có lời gọi viết từ 15 giây trở lên.

| Đếm gì | Số |
|---|---|
| giây của một lời gọi theo số token viết ra (218 lời gọi viết) | mỗi lời gọi mất khoảng 0,15 giây cộng 8,67 phần nghìn giây cho mỗi token viết ra; 218 điểm gần như nằm trên một đường thẳng (hệ số tương quan 0,995) |
| tin dài, trung vị: các lời gọi trợ lý · riêng lần viết | 24,8 giây · 18,5 giây (74,9 %) |
| lần viết của tin dài: token suy luận · token chữ trả lời | 669 (khoảng 5,9 giây) · khoảng 1.430 (khoảng 12,4 giây) |
| lợi lớn nhất có thể, nếu lần viết không suy luận chút nào | bớt khoảng 6 trong 25 giây |
| mức vừa thực tế (số có sẵn của phép thử 22/11, bài 33) | bớt khoảng 3–3,5 giây; một lần viết ra dòng "chưa có" tự mâu thuẫn (1 / 6; mức cao 0 / 6) |
| tin dài chỉ một vòng tìm rồi viết · còn vòng tìm thêm | 26 / 60 · 34 / 60 |

Đọc bảng: thời gian chờ gần như chỉ là số token model viết ra; mức suy luận không chạm tới khoảng 12,4 giây của chữ trả lời. "Lần viết cuối" cũng không tách được bằng cơ chế: ở mỗi vòng, trong cùng một lời gọi, model tự chọn tìm tiếp hay nộp câu trả lời; muốn hạ mức thì phải hạ từ vòng đã có kết quả tìm, tức hạ luôn quyết định tìm thêm — đúng chỗ phép thử mức vừa 22/11 hỏng (model không tìm bù). Đã chọn: không dựng (nhóm đã chốt). Lý do nhóm ghi: người dùng không thấy khác giữa 22 và 25 giây, đổi lại thêm một cơ chế phải giải thích và một rủi ro mất ý đã thấy một lần; thứ đổi rõ điều người dùng thấy là chữ chạy dần (dòng đầu bảng trên). Phép đếm không cho biết: mức thấp hay không suy luận viết ra sao, tin dài kiểu khác tin gia đình, thời gian trên đường không ghi sổ vết; 60 tin dài chỉ gồm hai câu khác nhau, phần lớn là tin gia đình lặp lại. Phần đếm đi kèm về các lần model tự tìm thêm: bài 23, "Đã so".

## Quyết định nhỏ hơn

**Vì sao bộ nhớ câu trả lời chỉ khớp đúng chữ, không khớp theo nghĩa?** So từng chữ sau khi bỏ chữ hoa thường và khoảng trắng thừa. Vì sao: nghiên cứu ngày 05/11 — khớp theo nghĩa trả nhầm khoảng 8 % số lần trúng, ví dụ câu của "lăng A" trả cho người hỏi "lăng B"; đó là lỗi nói chắc mà sai. Cách khác: khớp theo nghĩa bằng vector của câu hỏi: đã nghiên cứu, không làm. Cái giá: tỉ lệ trúng ngoài đời có thể thấp; chưa có số vì chưa có người dùng thật; sổ số đo ghi mỗi lượt trúng hay trượt để sau này đếm.

**Vì sao số đo nằm trong một file sổ, mà không có cơ sở dữ liệu?**

- **Đã chọn:** mỗi lượt một dòng số trong file sổ của máy chủ; trang theo dõi đọc lại file đó mỗi lần xem.
- **Vì sao:** kế hoạch trang theo dõi ghi: dựng từ các dòng đã có, không thêm gì vào sổ, không cơ sở dữ liệu, không model. Điều thấy được: một máy chủ, một người xem.
- **Cách khác:** một cơ sở dữ liệu số đo: không làm.
- **Cái giá:** mỗi lần bấm "Xem", máy chủ đọc lại tới khoảng 40 MB sổ. Trên máy phát triển, sổ lẫn lượt thử của nhóm; lưu lượng lớn thì sổ xoay vòng nhanh, không còn đủ 14 ngày.

**Vì sao hạn 45 giây cho cả phần viết của một lượt?** Chưa thấy ghi lý do (bài 6). Điều thấy được: hạn đã chạm một lần trong 156 lượt người dùng mô phỏng của Claude tối 21/11, lúc hai model chạy cùng lúc.

## Giới hạn đã biết

- **Lượt đứng giữa khoảng 13 giây, một phần ba số lượt quá 15 giây**, chữ tới một lần.
- **Tin dài nhiều ý 25–34 giây** (từ 14:47 22/11): mới đo trên một tin, 6 lần; chưa đo ở cuộc đã có lịch lưu, chưa đo trên model cũ. Lần viết lại và lần chạy lại mỗi lần có hạn 45 giây riêng, nên một lượt có thể chờ quá 45 giây.
- **Ở tin dài, thứ làm lượt dài thêm là lần model tự tìm thứ hai.** Trên 19 lượt tin gia đình đã ghi (mức cao, từ 16:55 22/11, cùng tin, nhiều bản chương trình trong buổi): lượt tìm một lần trung vị 23,4 giây, lượt tìm hai lần 29,1 giây; một lần tìm thêm tốn khoảng 3,8 giây cho lời gọi model quyết định tìm, còn việc tìm trong kho chỉ khoảng 0,06 giây; lần viết cuối 17–21 giây ở mọi lượt. Bản thử bớt lần tìm thứ hai cắt được các lượt chậm nhất (bên tắt tới 34,7 giây, bên mở chậm nhất 27,2) nhưng trung vị chỉ thấp hơn 1,9 giây; điều thời gian của tiêu chí ghi trước chỉ đo trung vị, nên bỏ (bài 23). Model vẫn tự tìm ít nhất một lần ở mọi lượt, nay là tìm vé gộp hai điểm Đại Nội – Lăng Tự Đức, thứ kho không có. Nếu mở lại: đo số lượt trên 27 giây thay cho trung vị, và cho chương trình tự gắn vào tư liệu một dòng nói kho không có vé gộp riêng cho Đại Nội và Lăng Tự Đức (giống cách thẻ nơi gắn giờ, địa chỉ), để model khỏi phải tự đi tìm vé gộp (trước đó đếm 0 đồng xem đoạn bảng vé gộp đã có sẵn trong lần tìm đầu chưa). Ý đã ghi, nhóm để xét khi gặp thật lúc tự thử; chưa làm.
- **Số chờ tới chữ đầu (khoảng 13,0 giây trên 153 lượt; 13,5 giây trên 142 lượt hỏi đáp thường) đo khi hai model chạy cùng lúc trên một máy**, nên dài hơn chạy một mình khoảng 2,5 tới 4,5 giây; lúc đó tin nhiều ý còn mục "Từ web".
- **Chưa đo lại với Claude** lợi của chạy song song và của chương trình tính sẵn ngày.
- **Bộ nhớ câu trả lời** chỉ nằm trong bộ nhớ của đúng một máy chủ đang chạy (chạy hai máy chủ thì mỗi cái nhớ riêng); trúng thì máy chủ không gửi tin tiến độ nào; tỉ lệ trúng ngoài đời chưa có số.
- **Gõ lại đúng một câu chưa chắc về ngay.** Câu một ý thì về ngay: thử trên trình duyệt tối 22/11, "Lăng Tự Đức mở cửa mấy giờ?" lần hai về sau 0,2 giây, chữ y hệt; bỏ dấu hỏi thì lại chờ như thường. Câu bị đếm là nhiều ý ("… là món gì, ăn như thế nào?") mà lần đầu còn dòng "Tư liệu chưa có thông tin về…" thì không được lưu, nên lần hai trợ lý tìm và viết lại (9,4 giây, chữ khác lần đầu). Đây là chủ ý từ tối 21/11: không để một câu trả lời còn thiếu ý thành bản trả lại cho người sau. Với câu kiểu đó, lần gõ lại có lúc về ngay, có lúc không.
- **Tiền ghi nhận trên mô hình dự phòng trước đây không hạch toán vào bảng chi phí OpenAI chính thức.**
- **Lượt gặp lỗi tạm thời phía nhà cung cấp model có thể chờ gần gấp đôi**, vì lời gọi đó được gọi lại một lần (từ 09:31 23/11; mới có ca test, chưa gặp lỗi thật — bài 33).
- **Trang theo dõi trên máy phát triển lẫn lượt thử của nhóm.**

## Chi tiết để tra

- **Chờ tới chữ đầu, đủ số.** Trên 153 lượt trả lời xong của ba lượt tối 21/11: trung vị khoảng 13,0 giây, 56 lượt quá 15 giây; riêng lượt hỏi đáp thường, bỏ 11 lượt sửa lịch (142 lượt): khoảng 13,5 giây. Điều kiện: hai model chạy cùng lúc trên một máy, mỗi lượt dài thêm khoảng 2,5 tới 4,5 giây so với chạy một mình. Tối hôm đó mục "Từ web" còn chạy thêm sau câu trả lời ở 67 trên 153 lượt; từ 22:20 21/11 tin nhiều ý đã trả lời được một phần không còn mục đó.
- **Sổ số đo, mỗi lượt một dòng.** Sau mỗi lượt, máy chủ ghi một dòng số: kết cục, tuyến, model, token, tiền, từng lần gọi model, công cụ, thời gian từng bước, có trúng bộ nhớ không, mã bản chương trình. Không có chữ câu hỏi hay câu trả lời (bài 37). Sổ dùng chung cho mọi bản đã chạy và cho bộ test, nên khi đếm phải chọn đúng các dòng của bản chương trình đang hỏi (mỗi dòng có ghi mã bản).
- **Trang theo dõi** chỉ dành cho chủ dự án: một địa chỉ không có trong menu, mở bằng một khoá đặt lúc bật máy chủ. Nó cộng sổ số đo theo ngày, tối đa 14 ngày: số lượt theo kết cục, tiền, thời gian chờ. Không có dòng của từng lượt.
- Bộ nhớ câu trả lời: kho, lời dặn, model, tính năng hay bản chương trình chỉ đổi khi khởi động lại máy chủ, mà lúc đó bộ nhớ cũng mất. Đã thử 22/11: Qdrant ngừng, câu mới nhận lời báo lỗi, câu đã nhớ vẫn được trả lại (bài 6).
- Bộ nhớ câu trả lời không lưu: câu từ chối, lượt có mục web, lượt dùng thời tiết, ngày, khoảng cách, lịch (đổi theo giờ hay theo người), lượt có câu cảnh báo an toàn, lượt bị chương trình gỡ câu, hỏi bằng ảnh, lượt lỗi, và tin nhiều ý mà câu trả lời còn dòng "Tư liệu chưa có thông tin về…".
- Ở lượt có công cụ, dòng "Đang viết câu trả lời…" chỉ được gửi ngay trước chữ đầu, nên với Claude gần như không thấy (đã nhìn trên trình duyệt 22/11, giao diện cũ), trừ lượt phải viết lại: dòng đó đứng suốt lần viết lại (bài 21). Từ 23/11 dòng trạng thái này nằm trong thẻ chờ (bài 5).
- Tin dài nhiều ý, lượt phải viết lại, trước 15:42 22/11: một đoạn chữ giữ chỗ hiện khoảng 15–17 giây rồi bị thay. Từ 15:42 chữ được giữ tới khi qua kiểm; trên giao diện cũ lúc chờ chỉ một dòng trạng thái đứng yên 20–30 giây. Từ 23/11 là thẻ chờ: thêm tên các bài đã tìm thấy sau mỗi lần tìm, bấm được để đọc trong lúc chờ (ở máy demo 1536 × 695 chỉ hiện 3 tên đầu); lúc model viết câu cuối, chữ trên thẻ không đổi; chỉ con đò và nét sông còn chạy (bài 5). Lúc gộp giao diện mới (sáng 23/11), máy chụp tự động thẻ chờ của tin gia đình bốn ý ở giây 2, 5, 9, 14, 20: tên bài tăng từ 3 lên 6 qua các lần tìm. Chưa có số đo thời gian chờ của tin dài trên giao diện mới.

- Số đo mới nhất, lúc máy không chạy việc khác: ở lượt kiểm chốt trưa 22/11, 41 tin gõ qua trình duyệt (phần lớn là tin ngắn) có thời gian cả câu ở lượt đứng giữa là 6,9 giây, 95 % số lượt dưới 13,1 giây, không lượt nào ra màn hình lỗi. Con số này thấp hơn số 13,0 giây ở trên vì hai lý do: máy rảnh, và tin ngắn hơn.
- **Số vòng tìm thêm đi theo số ý của tin**, đếm trên hai lượt thật trưa 22/11 (Claude, sau khi mở tính năng tìm theo từng ý): tin một ý 10 trên 10 lượt không cần vòng tìm thêm nào, 1,8 tới 3,5 giây; tin hai ý ngắn 13 trên 20 lượt không cần; tin bốn ý dài 17 trên 17 lượt dùng hết 2 lần tìm thêm (lúc đó trần là 2), trung vị 21,7 giây. Tin dài nhiều ý vừa tìm nhiều vừa viết dài; hai thứ đi cùng nhau. Từ 14:47 22/11 trần là 3, mở cùng hai thay đổi ở khâu tìm và bước viết lại: tin 4 ý của một gia đình (6 lần) chờ 25–34 giây, lần tìm thứ ba thêm khoảng 2 giây, lượt có viết lại thêm khoảng 10 giây; ngữ cảnh dựng theo cách xấu nhất tới khoảng 70 đoạn, đo được trung vị 16 nguồn.
- Trang theo dõi: khoá ít nhất 16 ký tự; cột: số lượt, trả lời từ kho, từ chối, ngoài phạm vi, có mục web, lịch, trúng bộ nhớ, người dùng ngắt, lỗi, tiền, thời gian chờ trung vị và lượt chậm, bản chương trình; sai khoá năm lần liền thì địa chỉ đó bị khoá 15 phút (bài 37).
- Số liệu tham chiếu lịch sử: ví dụ chính tách bước thời gian ở bài 6 (`3,69` giây trên mô hình thử nghiệm 21/11); trên `gpt-6-luna` bộ `66` câu đầu tốn `$0,00039 USD` mỗi lượt và bản ghi tách bước thời gian giữ phần giây và token, không tính chi phí hãng dự phòng.
- Tiền mỗi lần gọi được chương trình quy đổi theo bảng giá riêng của đúng hãng đang dùng cho lần gọi đó.
- Bảng ba lần làm nhanh với gpt-6-luna:

| Lúc | Đổi gì | Kết quả đo | Giữ hay bỏ |
|---|---|---|---|
| 01/11 | **chữ hiện dần**: gửi từng mẩu chữ ngay khi model viết | chữ đầu tới sau 1,23 giây ở câu đứng giữa (38 câu, trình duyệt), sớm hơn chờ cả câu 0,44 giây | giữ (chủ dự án chọn) |
| 04–05/11 | **chạy song song** việc tìm và viết của câu về Huế với bước xếp loại câu | chữ đầu sớm hơn 1,37 giây ở trung vị (20 cặp; nếu đo lại nhiều lần, mức sớm hơn gần như chắc nằm giữa 0,34 và 2,14 giây) | giữ |
| 10/11 | **chương trình tính sẵn ngày** cho câu có ngày, khỏi một vòng công cụ (bài 24) | 19 câu: trung vị 5,60 xuống 2,35 giây | giữ |


- Hai lần làm nhanh bị bỏ (gpt-6-luna): tắt phần suy luận ở bước xếp loại câu (04/11: nhanh hơn 0,2 tới 0,35 giây, nhưng 2 câu an toàn về Huế bị xếp "ngoài phạm vi") · chạy song song cả câu chào hỏi (10/11: trung vị 3,46 xuống 1,85 giây, nhưng câu chậm vẫn 5,7 giây).

- Ví dụ chính (21/11): xếp loại 0,74 giây song song, tìm 0,04, ghép 0,004, viết 3,63, tổng 3,69 giây (bài 6).
- Lượt người dùng mô phỏng chạy một mình: cả lượt 90 % số lượt dưới 20,8 giây, lâu nhất 28,0 giây (mô hình dự phòng); 21,1 và 37,0 giây (gpt-6-luna). Lượt quá 15 giây: 16 trên 49 (33 %) và 11 trên 43 (26 %). Với gpt-6-luna, 4 trên 11 lượt chậm là do vòng công cụ (chạm trần vòng).
- Lượt trúng bộ nhớ: phía máy chủ khoảng 1 phần nghìn giây. Trên gpt-6-luna mỗi lần trúng tiết kiệm khoảng `0,0008 USD`.
- Câu hỏi đáp thường trên Claude: cả câu trung vị 2,6 giây không qua giao diện (66 câu tính điểm của 85 câu đầu bộ mẫu, không lọc theo loại câu, mức cao); qua giao diện còn có các bước báo tiến độ và lượt có lịch sử dài hơn.
- Lượt người dùng bấm "Dừng": tiền ghi sổ là cận dưới, vì không có số token cuối.
- Tiền mỗi lần gọi tính theo hãng của đúng lần gọi đó, nên bộ đo có thể chạy hai model trong một tiến trình mà tiền không lẫn.
- Các phép đo gần nhất trên `gpt-6-luna` cho thấy chi phí và độ trễ phụ thuộc rõ vào cách chia việc cho code và tận dụng bộ nhớ đệm tiền tố: ở Đợt 6 (28/11), chạy trọn 176 câu mẫu kèm chấm bám nguồn ngữ nghĩa 156 câu tốn **`0,153266 USD`** (`0,093631` cho 176 lượt chat + `0,059636` cho 156 lượt chấm); bật công cụ gợi ý lưu trú đọc bảng có sẵn (`n=16`) đạt tỷ lệ đọc đệm tiền tố **`76,98%`**, độ trễ `50% / 95%` lượt là `11,17 / 20,37 giây`, tốn `0,020881 USD`; ngược lại, bật thêm công cụ tính vé (`n=20`) đội chi phí thêm **`+7,8%`** mà không tăng câu đúng, còn bật đối chiếu 1 ảnh mẫu (`n=76`) làm chậm gấp đôi (`2,61 → 5,58 giây` trung vị, `7,78 → 14,13 giây` ở `95%` lượt) do số lần gọi model nhìn ảnh tăng từ `76` lên `142` — nên cả hai hướng chậm/đắt này đều bị giữ tắt. Tổng chi phí API thật toàn Đợt 6 là **`0,346181 USD`** (`247` lượt).
- Sang **Đợt 7 (28/11)** — Nhịp 1 (`0 USD`) vá tích hợp hoàn toàn ngoại tuyến; Nhịp 2 tốn **`0,996905 USD`** thực tế (`0,258459` Nhịp 2A + `0,738446 USD` Nhịp 2B):
  - **Hỏi đáp kho (`GPT-6` + kiểm cấp câu):** trên 56 câu kiểm chứng độc lập, với bộ lời dặn chuẩn `GPT-6` (`ANSWER_SYSTEM_INSTRUCTIONS` `182 → 192` token, bản nhiều ý `253 → 260` token, rút gọn ghi chú công cụ tìm `164 → 76` token) và chỉ viết lại hiếm (`1/56`), trung vị thời gian nhanh hơn (`3,63 → 3,47 giây`) và tiền rẻ hơn (`0,0536 → 0,0521 USD`); phương án nâng suy luận `high` (`57` câu khó) làm tăng `+58,5%` token suy nghĩ và đội `+46,5%` USD (`0,02425 → 0,03553 USD`) nên bỏ.
  - **Sửa lịch mức 1:** bản `GPT-6` `low` chạy `dev_sl` đạt `p50 = 1,61 giây`, `p95 = 2,51 giây` (`$0,002869`) và `test_sl` đạt `p50 = 1,64 giây`, `p95 = 2,38 giây` (`$0,001814`); bản `medium` trên `dev_sl` chậm và đắt hơn (`p50 = 2,11s`, `p95 = 5,13s`, `$0,003187`) nên bỏ.
  - **Slide Designer AI (`n=10`):** giữ tiền tố tĩnh `>= 1.024` token và tách tin lỗi thành tin nhắn thứ hai giúp lượt sửa ăn **`96–98%`** cache (`32.926` token đệm), `p50 = 16,00 giây`, `p95 = 23,52 giây`, tốn **`0,015826 USD`**; rút lời dặn xuống `214` token làm tụt dưới ngưỡng `1.024` token khiến cache rơi về `0` và tốn `0,022176 USD`, còn mức `medium` chậm `28,86 giây` (`0,026480 USD`) nên bỏ cả hai.
  - **Nhận ảnh (`n=76`):** bản mặc định `A0` chạy `76` ảnh đạt `p50 = 2,17 giây`, `p95 = 5,93 giây`, tốn `$0,016170` (`25` ảnh ngoài mẫu tốn `$0,006241`, `p50 = 2,73s`, `p95 = 10,06s`); bản che chữ Tesseract cộng thêm `56 ms` (`p50 = 2,22 giây`, `p95 = 6,67 giây`, `$0,016730`); bản `detail="high"` chậm thành `2,44 giây` (`p95 = 7,25 giây`, `$0,016369`); chế độ đối chiếu cạnh tranh dựng sẵn (chưa bật) cộng thêm `1,16 giây` ở trung vị (`p50 = 3,33s`, `p95 = 9,88s`, tốn `$0,024671` cho `76` ảnh với `32` lượt Bước 2 — phần Bước 2 thêm `$0,008501`).
- **Sang Đợt 8 (29/11, `a766a188`)** — tổng chi phí API OpenAI hợp lệ toàn đợt là **`$1,456176`** (`8.0=$0,069989`, `8.1a=$0,170255`, `8.1b=$0,141798`, `8.1c=$0,119836` bỏ, `test56=$0,059519`, `8.2=$0,077644`, `8.3=$0,077761` bỏ, `8.4=$0,699445` gồm `win_dot8_3=$0,218116`):
  - **Cụm nội dung dài (`noi_dung_dai_gpt6`, `Mũi 8.2`):** tổng `4` nhánh giảm **`-16,6%`** USD (`base_low $0,031143 → cand_low $0,025986`): `so_tay` giảm **`-23,4%`** USD (`$0,014962 → $0,011466`) và nâng cache riêng của nhánh này từ **`0,0% → 47,2%`** (`38.100 / 80.798`), `bieu_mau` (`5` lịch / `39` câu) giảm `p50 4.300,8 → 3.276,7 ms` (`$0,002130 → $0,002200`), `tra_web` (`15` câu) giảm **`-8,2%`** USD (`$0,001652 → $0,001517`), `ho_so low` (`4` chủ đề) giảm **`-12,9%`** USD (`$0,012399 → $0,010804`, TB `10,5s`, `0,0%` cache); phương án nâng `ho_so_muc_reasoning: medium` đội chi phí **`+89,9%`** USD (`$0,010804 → $0,020515`) và chậm **`1,88×`** (`10,5s → 19,7s` TB, max `26,7s`, `2,0%` cache) nên bị bỏ, giữ `low`.
  - **Cầu nối thực thể (`tro_ly_cau_noi_gpt6`, `Mũi 8.1b`):** trên `test=56` (`$0,059519`, gồm `chat+faith $0,051058` so với nền `$0,052084` giảm **`-1,9%`** USD và `aq $0,008461`) vừa đưa từ chối nhầm về `0/50`; ngược lại nhánh thử tiền tố developer (`8.1c`, `$0,119836`) không tăng cache (`82,7% = 82,7%` ở `tro_ly_hue`, `91,8% = 91,8%` ở `tim_kho`, tổng `turn_metrics` `85,1% → 84,9%`) mà tăng `reasoning_tokens` ở `tim_kho` `+46,8%`/lượt nên bị bỏ và gỡ khỏi code.
- **Sang Đợt 9 (29/11, `e192cb78`)** — tổng chi phí API thật toàn đợt chỉ **`$0,003899`** nhờ dùng kiểm đếm `0 USD` trước rồi mới gọi thật:
  - **Lập lịch tự do (`lap_lich_tu_do`, Nhịp 2b):** bước trích tham số `hue_lap_lich_tu_do` (`reasoning=low`, `16/16` câu thật trên `gpt-6-luna`) đạt **`p50 = 1.409,0 ms` (`1,41s`), `p95 = 1.855,9 ms` (`1,86s <= 5s`), max `1.881,5 ms`**, tốn **`$0,003264`**; trả lời ngắn tiếp số ngày tốn `0,4 ms` và `0 USD`.
  - **Kiểm bảo mật mục web (`tra_web`, Nhịp 1):** `3` cặp kiểm thật `#18–#20` trên `gpt-6-luna` (`6` lượt gọi) tốn **`$0,000635`**.
  - **Pre-flight CLI & nhánh Alias bỏ:** `python -m ops.preflight` hoàn thành `7/7` kiểm tra trong `2.543,5 ms` (`2.380,2 ms` với `--strict-demo`); phương án `Alias` `two_branch` làm độ trễ tìm trên 30 câu thăm dò tăng `p50 28,96 → 53,95 ms` (`+86,3%`) và `p95 37,01 → 71,34 ms` (`+92,76%`) nên bị bỏ.

- **Độ trễ toàn chặng cục bộ & chi phí OpenAI ở Chương 4 (`09/12/2026`, `concurrency=1`, `gpt-6-luna`):**
  - **Hỏi–đáp kho:** `p50 = 2,89 giây`, `p95 = 6,92 giây`.
  - **Nhánh tra web động:** `p50 = 7,74 giây`, `p95 = 16,85 giây`.
  - **Lập lịch (từ chat/biểu mẫu):** `p50 = 3,35 giây`, `p95 = 6,08 giây`.
  - **Nhận ảnh đơn lẻ (`36` ảnh):** `p50 = 2,16 giây`, `p95 = 5,39 giây`; **Nhận ảnh + Chat (`24` ảnh biết):** `p50 = 3,94 giây`, `p95 = 8,89 giây`.
  - **Tổng chi phí OpenAI:** Chương 4 chính thức **`$0,428224 USD`** theo công thức bộ Formal (**`$0,494048`** công thức đầy đủ chiến dịch nội bộ / **`$0,495742`** ghi sổ thực tế, **đã gồm** Pilot, chạy lại và **`$0,023681` / `$0,023736 USD`** kiểm trình duyệt Chromium `18` kịch bản); **gói vá hậu Chương 4 (`09/12`)** tốn **`$0,158478 USD`** theo công thức (`$0,158358` ghi sổ, gồm kiểm cặp web **`$0,042329`** và đối chứng `4` biến thể ảnh **`$0,049208`**); hai thử nghiệm **`08/12`** tốn **`$0,047796`** (trí nhớ `5` lượt + tóm tắt, kéo lượt `5` chuỗi thử đầu `37,01s → 3,49s`) và **`$0,004342`** (bóc tham số lập lịch bằng JSON).

**Bài sau (bài 35):** trang web và máy chủ gửi cho nhau những gì.

<details>
<summary>Nguồn (để giữ bài đúng — anh không cần đọc)</summary>

- Bảng thời gian đi đâu, 72 %, 25 %, 2,2 giây một vòng, lượt chậm = lượt dài (15/16, 1.562 token), các hướng và ước: `data/thu_bedrock_2026-11-21/b_toc_do/THOI_GIAN_DI_DAU.md` mục 1–3 [riêng tư; máy đếm, phiên làm việc đo 21/11, người viết không chạy lại].
- Chờ tới chữ đầu: đếm lại trên `do/moc_12vai/r1–r3/luot_s_high.jsonl` (trường `so_do`, 22/11): 153 lượt `success` ⇒ trung vị 12,95 giây, 56 lượt > 15 giây; bỏ 11 lượt có `sua_lich` ⇒ 142 lượt, 13,47 giây, 55 lượt [đã chạy, đếm thô; người kiểm độc lập ra cùng số]; 67/153 lượt có `tra_web`, `web_chi_khi_tu_choi` bật 22:20 21/11 (`settings.yaml`, nhanh hơn 5,8 giây trên 11 tin) [code]. Các số khác: 64/153 tìm thêm hai lần, 47/49 và 55/61: `session_prompt/Y_CHUA_THU.md` dòng 42 [chép]; file thô `data/thu_bedrock_2026-11-21/do/moc_12vai/r1–r3/luot_s_high.jsonl` [riêng tư]. Người viết đếm thô lại trên ba file đó (trường `so_do.first_text_ms`): 155 lượt có mốc chữ đầu, trung vị 12,9 giây, 56 lượt > 15 giây — chênh với 13,5 do cách lọc lượt, chưa tra cách lọc gốc. Hai model chạy song song: `do/moc_12vai/KET_QUA_MOC.md` dòng 2; thêm 2,5–4,5 giây: `THOI_GIAN_DI_DAU.md` mục 2.
- Số vòng tìm thêm theo số ý (10/10 · 13/20 · 17/17, 1,8–3,5 giây, 21,7 giây): phiên đo đếm trưa 22/11, hai lượt thật, tin của phiên điều phối gửi phiên D [chép từ tin, chưa tự mở file thô].
- Đính chính "mỗi vòng tìm thêm 5 giây" là đọc sai: tin của phiên điều phối 12:20 22/11, `data/hoc_cung_D/BAN_VOI_A_VA_D_BEN_KIA.md` [riêng tư].
- 0,3 giây trên 66 câu: `data/thu_bedrock_2026-11-21/do/bac_2a/KET_QUA_2A.md` ("high chậm hơn low / medium 0,3 s ở p50") [riêng tư].
- Ba lần làm nhanh và hai lần bỏ: `bai_hoc/17_GIAO_DIEN_VA_TOC_DO.md` phần 3 và nguồn của bài đó (`report_agent/2026-10-31_streaming_spec/s4_do_d2_implementation.md`, `report_agent/2026-11-02_phase_9_code/c172_toc_do_song_song.md`, `e_t1_nhanh_implementation.md`) [chép].
- Tiền: ví dụ chính `data/hoc_cung_D/vi_du_di_suot_vet.json` (qua bài 6); `66` câu `KET_QUA_2A.md` (`$0,00039 USD` `gpt-6-luna`); cách tính `backend/llm/pricing.py`, `backend/llm/generation/telemetry.py` & `generator_openai_full_corpus.py` (`call_entry`) [code]. (Đã bỏ các số chi phí mô hình dự phòng khỏi giáo trình theo quy tắc trình bày.)
- Sổ số đo: `backend/api/routes/chat_metrics.py` (trước PA2: `routes/chat.py`, `METRIC_FIELDS` và chú thích) [code]; 10 MB × 3: `backend/config/logging.yaml` [code]; lọc theo bản: `guides/RUNBOOK_BAN_GIAO.md` mục 7.
- Trang theo dõi: `backend/api/monitoring.py` (trước PA2: `theo_doi.py` — khoá ≥ 16 ký tự, 14 ngày, cột, bỏ model giả, 5 lần sai ⇒ 15 phút) [code]; 40 MB, lẫn lượt thử, không có dòng từng lượt: `bai_hoc/VIEC_MOI_XONG.md` mục 33 [chép]; không cơ sở dữ liệu: chú thích đầu `monitoring.py` [code].
- Bộ nhớ câu trả lời: `backend/api/answer_cache.py` (trước PA2: `cache_tra_loi.py` — `SONG_GIAY`, `TRAN_SO_MUC`, `chuan_hoa`, `luot_luu_duoc`), `backend/api/app.py` (dấu phiên bản và chú thích về ghi ra đĩa) [code]; 7,5 ⇒ 0,11 giây, 8 % khớp theo nghĩa, 0,0008 USD, đoán qua tốc độ: `bai_hoc/VIEC_MOI_XONG.md` mục 21 [chép, đã chạy 20/11]; yêu cầu chủ dự án 20/11: cùng chỗ; 24 giờ / 500 không có lý do: `report_agent/2026-11-20/b_cache_cau_tra_loi_plan.md` dòng 3, 8 [đã đọc]; Qdrant ngừng vẫn trả câu đã nhớ: bài 6 [đã chạy 22/11].
- Quyết định 1: "không cần stream thật" `session_prompt/HIEN_TRANG.md` mục 4 gạch 09:41 21/11; chủ dự án nhận độ dài: `THOI_GIAN_DI_DAU.md` hàng E ("11:24 21/11") [chép].
- Quyết định 2: `bai_hoc/17_GIAO_DIEN_VA_TOC_DO.md`; `settings.yaml` (`song_song_tra_loi`, chú thích "User duyệt 05/11") [code]; câu không về Huế vẫn gửi đoạn kho: bài cũ `bai_hoc/21_DU_LIEU_NGUOI_DUNG_VA_BAO_MAT.md` bảng dữ liệu [chép].
- Tình huống 9 giờ sáng: [suy từ code, chưa thử thật]; lâu nhất 28 giây khi chạy một mình: `THOI_GIAN_DI_DAU.md` mục 1; 1 lượt chạm 45 giây: `KET_QUA_MOC.md` bảng r1 [riêng tư]. Nhiều người cùng lúc: bài 6.

- Đợt sửa 16:53 22/11: tin dài trên trình duyệt (16:17–16:21 22/11; tin gia đình bốn ý 29,5 giây; một dòng trạng thái rồi cả câu; ca viết lại chưa trúng): `bai_hoc/VIEC_MOI_XONG.md` mục 44; `guides/RUNBOOK_BAN_GIAO.md` mục 10.1 hàng "Lưới viết lại" [đã chạy, phiên đo; chép]. "Không lọc theo loại câu" thay "đủ các loại câu" (cụm cũ là suy luận của người sửa, file không nói): biên bản `data/hoc_cung_D/kiem/phan_xu_va_cap_nhat_15h42.md` Phần 1 bảng hai dòng 12 [riêng tư; chép biên bản, CHƯA mở `KET_QUA_2A.md`].
- Bài đã qua một lượt đối chiếu độc lập 22/11: `data/hoc_cung_D/kiem/bai_33_38.md` [riêng tư]; dòng không áp ở `data/hoc_cung_D/viet/viet_33_38.md` mục "Sau lượt kiểm".

- Kết quả lượt kiểm chốt buổi trưa 22/11 (phiên điều phối báo, phiên đo chạy; người viết chép từ tin, chưa tự mở file kết quả) [đã chạy].

- Cập nhật theo bộ thay đổi mở 14:47 22/11/2026: `bai_hoc/VIEC_MOI_XONG.md` mục 42 (ý 1 "từ khoảng 20 giây lên 25–34 giây", ý 3 "lượt có viết lại lâu hơn khoảng 10 giây"), 43; `guides/RUNBOOK_BAN_GIAO.md` mục 10.1 hàng "Tin DÀI nhiều ý" (25–34 giây, 25–37 giây khi viết lại, khoảng 70 đoạn xấu nhất, trung vị 16 nguồn); `backend/config/settings.yaml` [đã chạy, phiên đo; người viết không chạy lại]. Hạn 45 giây riêng của lần viết lại / chạy lại: `backend/llm/assistant_parts/rewrite.py` `viet_lai_het_luot` (gọi `generate_answer` ⇒ `_execute_agent` với `self.timeout`), `assistant_parts/streaming_parallel.py` `answer_turn_stream_parallel` [code].

- Đã qua một lượt kiểm chéo sau lượt cập nhật 14:47 (`data/hoc_cung_D/kiem/cap_nhat_14h47.md`) [riêng tư]. Theo đó: dòng Nếu của tin dài thêm thứ người dùng thấy (14 giây đầu chỉ dòng tiến độ, chữ giữ chỗ khoảng 15–17 giây — `bai_hoc/VIEC_MOI_XONG.md` mục 42, đính chính 15:14; runbook 10.1 hàng "Lưới viết lại"; suy từ chương trình và sổ máy chủ, chưa chụp màn hình); "64 trên 153 lượt" ghi "lúc đó trần là 2". Cắt nửa để hiểu: hai đoạn sổ số đo / trang theo dõi, danh sách "không lưu" và ngoặc về dòng "Đang viết…" chuyển xuống "Chi tiết để tra"; quyết định 3 cũ (khớp đúng chữ) chuyển xuống "Quyết định nhỏ hơn".
- Thời gian chờ của tin dài và hai phép thử làm nhanh (đợt 21:41 22/11/2026): so lượt tìm một lần ↔ hai lần (19 lượt mức cao từ 16:55 22/11, 7 bản code; 23,4 ↔ 29,1 giây; lời gọi quyết định thứ hai 3,8 giây; tìm của công cụ khoảng 0,06 giây; lần viết cuối 17–21 giây; "bỏ một lần tìm không chắc lấy lại đủ 3,8 giây"): `data/thu_bedrock_2026-11-21/harness/dem_y57_bot_lan_tim_2211/KET_QUA.md` mục (5) dòng 199–222 [riêng tư; đã chạy, phiên khác; 0 đồng]. Bản thử bớt lần tìm thứ hai (25,25 ⇒ 23,35; khoảng 22,9–34,7 ⇒ 23,1–27,2; lần tìm còn lại luôn là vé gộp 2 điểm; hướng (i) "dòng do code gắn về vé gộp", cần đếm trước): `data/thu_bedrock_2026-11-21/b_ve_mien_giam/luot_1/KET_QUA_SO_MAY.md` dòng 7–8, 18–21; `CHAM_E.md` dòng 16 [riêng tư; đã chạy, phiên khác]; ý 61 ("đo số lượt trên 27 giây", "xét khi chủ dự án gặp thật lúc tự test"): `session_prompt/Y_CHUA_THU.md` dòng 67 [chép]. Kho không có vé gộp hai điểm Đại Nội – Lăng Tự Đức (Y_CHUA_THU ghi "bảng vé gộp chỉ có tuyến từ 3 điểm" — không đúng chữ: kho có ba tuyến gộp hai điểm, không tuyến nào có Đại Nội): `scripts/grep_kb.sh --dir travel/tickets -n -E '^\| \*\*Gộp'` [đã mở kho 21:34 22/11/2026]. Mức vừa 8 giây, bỏ sót dữ kiện: bài 33 mục "Đã so" và nguồn ở đó. "0,3 giây" là câu một lượt (66 câu), không phải tin dài: `KET_QUA_2A.md` như dòng trên [chép]. Để giữ độ dài nửa để hiểu: chuyển xuống "Chi tiết để tra" phần số của "Chờ tới chữ đầu" (153 / 142 lượt, điều kiện đo, mục web 67 / 153) và câu Qdrant ngừng / "chỉ đổi khi khởi động lại"; bỏ hai chỗ lặp ("sớm hơn 1,37 giây" đã có ở quyết định 2 và bảng, số 5,7 giây ở "Dễ nhầm" đã có ở Ý chính).
- Gõ lại đúng câu cũ (câu một ý 1,9 · 0,2 · 1,7 giây; câu "cơm hến" 7,8 · 9,4 · 8,4 giây, ba lần ba bản chữ): `data/test_cuoi/chay_2026-11-22_e_sau_dong/KET_QUA.md` [riêng tư; đã chạy qua trình duyệt 17:04–17:08 22/11, phiên đo; mỗi dòng một lần; người viết đã đọc bảng kết quả]; luật không lưu câu trả lời nhiều ý còn thiếu ý: `backend/api/route_deps.py` hàm `save_answer_cache` (trước PA2: `routes/chat.py` `_luu_cache`) [code]; so khớp không bỏ dấu câu: `backend/api/answer_cache.py` `chuan_hoa` [code]; `guides/RUNBOOK_BAN_GIAO.md` mục 10.1 hàng "Gõ lại đúng một câu…".
- Đợt 23/11/2026. Phép đếm "hạ mức suy luận chỉ ở lần viết cuối" (218 lượt, 60 tin dài, 0,15 + 8,67 ms × token, r = 0,995, 24,8 · 18,5 giây · 74,9 %, 669 token ≈ 5,9 giây, khoảng 1.430 ≈ 12,4 giây, trần khoảng 6 / 25, medium 3–3,5 giây và 1 / 6 dòng "chưa có" tự mâu thuẫn, 26 / 60 · 34 / 60, "Phép này KHÔNG cho biết"): `data/thu_bedrock_2026-11-21/harness/c_viet_cuoi_2311/KET_QUA.md` phần 1 mục 1–4 và đoạn "Đọc" (script `dem_viet_cuoi.py` cùng thư mục); hai câu khác nhau: cùng file, đầu phần 2 [riêng tư, đã mở; đã chạy, phiên khác; 0 đồng]. Quyết định không dựng, lý do "không thấy khác giữa 22 và 25 giây", ba model đề xuất (GPT-6.2 Sol, Gemini 4 Neon, Gemini 4 Carbon): `session_prompt/Y_CHUA_THU.md` hàng ý 65 [chép, đã mở]. "Lần viết chiếm 74–79 %" là số của các bản soát, khớp 74,9 %: cùng file mục 2.
- Thẻ chờ (giao diện từ 10:00 23/11): `frontend/src/song/Song.jsx` `ChoSong`, `frontend/src/chat.jsx` (`STATUS_TEXT`, `daTim`); dòng bước không kèm số đoạn như bản cũ "(10 đoạn)" [code]; tên và cách tả theo bài 5. Chỉ 3 tên ở khung trợ lý nổi, màn ≤ 760 px và khung nhìn cao ≤ 700 px (gồm máy demo 1536 × 695): `frontend/src/song/song.css` dòng 73–88; nét sông chạy khi trang có hiệu ứng: cùng file `.net-song-chay` [code; biên bản kiểm 23/11]. Tin dài trên giao diện mới: ảnh `C01_cho_*_1440_man.png` của cổng gộp, `data/giao_dien_2026-11-22/sau_gop_10c30bc5/MUC_LUC.md` hàng `C01_cho_tin_dai` (2–20 giây, 3 ⇒ 6 tên bài) [riêng tư, đã mở ảnh — biên bản kiểm 23/11]; chưa có số đo thời gian. Lượt trúng bộ nhớ không có sự kiện tiến độ: `backend/api/routes/chat_stream.py` `cached_turn_stream` (trước PA2: `routes/chat.py` `_luot_tu_cache`, chú thích "không sự kiện tiến độ") [code].
- Gọi lại một lần khi lỗi tạm thời: commit `f5cf10b5` (gộp `cb711bc4` 09:31 23/11/2026), `guides/RUNBOOK_BAN_GIAO.md` mục 10.3 hàng "Bedrock trả lỗi 5xx thoáng qua" ("có thể chờ gấp đôi") [chép, đã mở]; phần đủ ở bài 33.

- Đợt đầu chiều 23/11/2026 (viết 13:52–13:52, giờ `date`): dòng "Nếu" câu ngoài kho lọt được nhớ. Ba cuộc mới cùng câu "Từ Huế vào Hội An thì ở Hội An nên ăn món gì?" trên bản CHƯA có đoạn dặn: lần 1 từ chối + mục web (11,6 giây), lần 2 trả lời từ kho kèm "cơm gà Hội An" (5,7 giây), lần 3 giống hệt lần 2 từng chữ, 0,008 giây: `data/playwright_mcp/luot_2311_trua/NHAT_KY.md` hàng C và mục "Bước C" [riêng tư; đã chạy, phiên khác; chép, đã mở]. Câu từ chối không được lưu, bản lưu mất khi khởi động lại, dấu phiên bản gồm lời dặn (đổi khi bật đoạn dặn): `backend/api/answer_cache.py` `luot_luu_duoc`, chú thích đầu file; `backend/api/app.py` khối 3b `dau_phien_ban(record, generator.assistant_instructions, …)` [code]. "Lượt đo nay 0 trên 20": `data/thu_bedrock_2026-11-21/harness/b_noi_khac_2311/do_e/5f620c8f_bat_a_r06.jsonl` [riêng tư; tự đếm] (bài 16). Nửa để hiểu 13.418 ⇒ 13.714; dòng Cập nhật bỏ chữ "(không làm)" sau tên phép đếm (thân bài vẫn ghi).
- Quét số cũ 20:46 23/11/2026: chỉ dòng Cập nhật ("khớp hệ thống 13:41 23/11 (50 tính năng mở, 5 tắt, kho 267 bài)" ⇒ 57 mở, 6 tắt, kho 269); thân bài không có số kho hay số tính năng hiện tại. Lệnh: `corpus.file_count` / `corpus.chunk_count` của `data/full_corpus_builds/hue_full_corpus_7a2_e5_small_384.json` (269 / 9533) và đếm dòng `: true` / `: false` dưới `assistant:` của `backend/config/settings.yaml` (57 / 6), chạy 20:40 23/11/2026 trên cây chính `03229b64` [đã chạy].
- **Đợt 6 (28/11/2026):** đồng bộ **71 mở / 9 tắt** (`backend/config/settings.yaml`, `76f65ff3`), chi phí và độ trễ từ `data/thu_dot6_2026-11-28/KET_LUAN_DOT6.md`: `golden_176` (`0,153266 USD` = `0,093631` chat + `0,059636` `faithfulness_eval`), `goi_y_luu_tru` vòng 2 `n=16` (`0,020881 USD`, `cached_tokens_ratio = 76,98%`, `p50/p95 = 11.174,7 / 20.369,6 ms`), `tinh_ve_va_gio_tham_quan` `n=20` (`+7,8%`: `0,017070 → 0,018399 USD`), `doi_chieu_mau` `n=76` (`p50/p95 = 2,61/7,78s → 5,58/14,13s`, VLM `76 → 142`, `0,032505 → 0,054238 USD`), tổng chi phí Đợt 6 `0,346181 USD` (`247` lượt).
- **Đợt 7 (28/11/2026):** đồng bộ **`72` mở / `9` tắt** (`1e79ea0a` Nhịp 1 `0 USD` + `314d3533` Nhịp 2); tổng chi phí thực tế Nhịp 2 **`0,996905 USD`** (`0,258459` Nhịp 2A + `0,738446 USD` Nhịp 2B), chi tiết theo `data/thu_dot7_2026-11-28/KET_QUA_NHIP2A.md`, `KET_QUA_NHIP2B.md`, `report_agent/2026-11-28/b_dot7_nhip2.md` và `e_review_dot7_nhip2.md`.
- **Đợt 8 (29/11/2026):** đồng bộ **`75` mở / `9` tắt** (`a766a188`); tổng chi phí API OpenAI hợp lệ toàn đợt **`$1,456176`** (`8.0=$0,069989`, `8.1a=$0,170255`, `8.1b=$0,141798`, `8.1c=$0,119836` bỏ, `test56=$0,059519`, `8.2=$0,077644`, `8.3=$0,077761` bỏ, `8.4=$0,699445` gồm `win_dot8_3=$0,218116`); `noi_dung_dai_gpt6` giảm `-16,6%` USD (`$0,031143 → $0,025986`), `so_tay` tăng cache riêng `0,0% → 47,2%` (`-23,4%` USD), `tra_web -8,2%` USD (`$0,001652 → $0,001517`), `ho_so medium` `+89,9%` USD (`$0,020515`) & `1,88×` (`19,7s` vs `10,5s`) bị bỏ (`0 USD` giáo trình) theo `report_agent/2026-11-29/b_dot8_final.md` và `data/thu_dot8_2026-11-29/KET_QUA_MUI8_2.md`.
- **Đợt 9 (29/11/2026):** đồng bộ **`76` mở / `9` tắt** (`e192cb78`); tổng chi phí API thật toàn đợt **`$0,003899`** (`$0,000635` 3 cặp bảo mật web trong `KIEM_DINH_NHIP1.md` + `$0,003264` `16/16` live `lap_lich_tu_do` với `p50=1.409,0 ms` / `p95=1.855,9 ms` / max `1.881,5 ms` trong `KIEM_DINH_NHIP2B.md`), `ops.preflight` `2.543,5 ms` (`2.380,2 ms` `--strict-demo`), và `Alias` `two_branch` tăng trễ `p50 +86,3%` / `p95 +92,76%` (`DEM_ALIAS_0D.md`) bị bỏ.
- **Đợt đồng bộ tên file sau Refactor Mức 2A + PA2 (`02/12/2026`, `0 USD`):** cập nhật đường dẫn code hiện tại sang `backend/api/answer_cache.py`, `backend/api/monitoring.py`, `backend/api/route_deps.py`, `backend/api/routes/chat_metrics.py`, `backend/api/routes/chat_stream.py`, `backend/llm/generation/telemetry.py`, `backend/llm/assistant_parts/rewrite.py` & `streaming_parallel.py`.
- **Đợt đồng bộ `08/12–10/12/2026` (P2QA, Chương 4 `T_total` & gói vá hậu Chương 4):** `report_agent/2026-12-08/a_thu_nghiem_p2qa01_p2qa02.md` (`$0,047796` `M1` + `$0,004342` `H1`, `37,01s → 3,49s`), `report_agent/2026-12-09/TONG_HOP_THUC_NGHIEM_CHUONG4.md` (Bảng 4.6 `T_total` cục bộ trên `127.0.0.1:8015` `concurrency=1`, tổng OpenAI Formal `$0,428224` / `$0,429863`, tổng chiến dịch nội bộ `$0,494048` / `$0,495742` đã gồm UX Chromium `$0,023681` / `$0,023736`), `TONG_HOP_GOI_VA_PA2_HAU_CHUONG4.md` (`$0,158478` / `$0,158358`, web `$0,042329`, vision `$0,049208`).

</details>
