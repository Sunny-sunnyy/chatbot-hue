# Bài 13 — Tìm: lấy 30 ứng viên, trộn hai bảng xếp hạng, giữ 10 đoạn

*Cập nhật 10:34, ngày 10/12/2026 · khớp hệ thống hiện tại (**`75` tính năng mở, `10` tắt**, kho `269` bài / **`9.540` đoạn**, **bảng điểm `65` mục (bản 17)**) · giữ nguyên tìm lai RRF hiện tại (sau phép thử bỏ bảng từ đồng nghĩa `Alias` vì chỉ cứu `1/158` ca mà làm chậm `p95 +92,8%`), và ở đánh giá Chương 4 (`09/12`, `60` truy vấn mới) tìm ghép giúp điểm xếp hạng top 10 tăng `+0,0398` (`60/60` lọt top 10) · các mốc trước: Nguồn.*

**Bài trước đã biết:** chặng 2: kho được cắt thành 9.540 đoạn (từ 20:47 26/11), mỗi đoạn có vector và phần từ khoá, tất cả nằm trong Qdrant.
**Bài này thêm:** chặng 3 bắt đầu. Người dùng gõ một câu; trong vài chục mili giây chương trình chọn ra 10 đoạn. Bài này đi qua bốn bước của việc chọn đó, và chỉ ra bước tìm hỏng ở đâu.

## Ý chính

- Bước tìm có bốn việc nối nhau: chuẩn hoá câu hỏi, lấy **30 ứng viên** theo nghĩa, chấm lại 30 ứng viên theo từ khoá, **trộn hai bảng xếp hạng** rồi giữ **10 đoạn**.
- Hai bảng được trộn theo **thứ hạng**, không theo điểm, bằng một công thức tên là RRF: mỗi đoạn nhận `1 / (60 + hạng)` từ mỗi bảng. Đoạn đứng cao ở cả hai bảng thì lên đầu.
- Bước tìm không gọi model viết, và nó nhanh: vài chục mili giây một câu (26 tới 42 mili giây ở ba câu ví dụ).
- Khi hệ thống từ chối một câu mà kho có, chỗ chính phải xem là bước này: đoạn đúng không lọt vào 10 đoạn. Trên 40 câu khó, 16 câu thiếu đoạn đúng; 9 câu vì đoạn đúng đứng dưới hạng 10, 7 câu vì nó không lọt cả 30 ứng viên.
- Lấy nhiều ứng viên hơn (100 thay vì 30) không giúp. Đưa cho model viết nhiều đoạn hơn (10 thay vì 5) thì giúp rõ; đưa hơn 10 thì không khá hơn. Con số 10 được chương trình kiểm lúc bật: ghi số khác thì máy chủ không bật.
- Câu chuẩn của cả bộ: 10 đoạn ở lần tìm đầu; trợ lý được tìm thêm tối đa 3 lần (bài 21); tin nhiều ý được nối thêm 2 đoạn mỗi ý (bài 23).

## Từ dùng trong bài

| Tên trong bài | Tên gốc | Nghĩa |
|---|---|---|
| tìm | **retrieval** | bước chọn các đoạn sẽ đưa cho model viết |
| tìm lai | **hybrid search** | dùng cả tìm theo nghĩa lẫn tìm theo từ khoá |
| RRF | **Reciprocal Rank Fusion** | cách trộn nhiều bảng xếp hạng: cộng `1 / (k + hạng)` của đoạn ở từng bảng |
| số đoạn đưa cho model | **top-k**; ở đây k = 10 | số đoạn đứng đầu được giữ lại sau khi trộn |
| từ chối nhầm | **false refusal** | kho có câu trả lời mà hệ thống vẫn nói "không đủ thông tin" |

## Bốn việc của bước tìm

```mermaid
flowchart LR
  Q["Câu hỏi<br/>(chuẩn hoá chữ có dấu)"] --> D["Theo nghĩa:<br/>30 ứng viên"]
  D --> B["Theo từ khoá:<br/>chấm lại 30 đoạn đó"]
  B --> F["Trộn hai bảng<br/>theo thứ hạng (RRF)"]
  F --> T["Giữ 10 đoạn đầu"]
```

1. **Chuẩn hoá câu hỏi.** Chữ có dấu được đưa về một dạng chuẩn, rồi câu hỏi được đổi thành vector (bài 10).
2. **Lấy 30 ứng viên theo nghĩa.** Qdrant trả về 30 đoạn có vector gần vector câu hỏi nhất, xếp từ gần tới xa. Đây là bảng xếp hạng thứ nhất.
3. **Chấm lại theo từ khoá.** BM25 chấm điểm đúng 30 đoạn đó theo chữ trùng với câu hỏi (bài 11). Đây là bảng xếp hạng thứ hai. Đoạn không trùng chữ nào thì không có mặt ở bảng này.
4. **Trộn và giữ 10.** Hai bảng được trộn thành một; 10 đoạn đứng đầu được đưa cho model viết.

Với tin hỏi nhiều ý, từ 22/11 chương trình làm thêm một việc: tách tin thành từng ý, tìm riêng mỗi ý theo đúng bốn bước trên, và nối thêm 2 đoạn đầu của mỗi ý (nếu chưa có) vào sau 10 đoạn. Tin một ý không đổi gì. Bài 23 giảng phần này.

## Hai bảng được trộn theo thứ hạng, không theo điểm

Điểm theo nghĩa là một số gần 0,9; điểm từ khoá có thể lên vài chục. Hai loại điểm không cùng thước, cộng thẳng thì bên có số to sẽ lấn át. Cách trộn ở đây bỏ qua điểm, chỉ nhìn **thứ hạng**: mỗi đoạn nhận từ mỗi bảng một lượng `1 / (60 + hạng)`, rồi cộng hai lượng lại. Hạng 1 được 1/61, hạng 2 được 1/62, hạng 30 được 1/90.

Số thật của ví dụ chính, câu *"Giá vé tham quan Đại Nội Huế là bao nhiêu?"*:

| Đoạn | Hạng theo nghĩa | Hạng theo từ khoá | Tổng sau khi trộn | Hạng cuối |
|---|---|---|---|---|
| các dịch vụ thu phí riêng trong Đại Nội, có nhắc giá vé vào cổng | 1 | 1 | 1/61 + 1/61 = 0,0328 | 1 |
| lưu ý phân biệt vé vào cửa với vé dịch vụ | 6 | 6 | 1/66 + 1/66 = 0,0303 | 2 |
| dòng bảng giá vé gộp 3 điểm | 19 | 3 | 1/79 + 1/63 = 0,0285 | 5 |
| một đoạn tư vấn chọn vé | 2 | 22 | 1/62 + 1/82 = 0,0283 | 7 |

Đọc bảng: đoạn đứng đầu ở cả hai bảng thì đứng đầu sau khi trộn. Đoạn đứng giữa ở cả hai bảng (6 và 6) thắng đoạn rất cao ở một bảng nhưng thấp ở bảng kia (2 và 22). Tức là cách trộn này thưởng cho đoạn được **cả hai cách tìm cùng đồng ý**.

Hai đoạn bằng điểm thì xếp theo mã của chúng trong cơ sở dữ liệu (sinh từ mã đoạn), để cùng một câu hỏi chạy lại lần nào cũng ra cùng thứ tự.

## Bước tìm nhanh và không dùng model viết

Ở ví dụ chính: tính vector câu hỏi và hỏi Qdrant mất 38 mili giây, chấm từ khoá 3,5 mili giây, trộn chưa tới 0,1 mili giây. Cả bước tìm 42 mili giây. Cả lượt hỏi đó mất 3,7 giây; gần như toàn bộ là lần gọi model viết (3,63 giây). Lần gọi model để xếp loại câu chạy cùng lúc nên không cộng thêm.

Bước tìm cũng **tất định**: cùng câu hỏi, cùng kho thì luôn ra cùng 10 đoạn. Nhờ vậy khi một câu trả lời sai, có thể chạy lại riêng bước tìm (không tốn tiền) để xem 10 đoạn đó là gì.

## Từ chối nhầm là lỗi của bước tìm

Model viết chỉ đọc các đoạn được đưa. Đoạn chứa đáp án không nằm trong đó thì model làm đúng lời dặn và trả câu từ chối, dù kho có.

Rà 22 câu từ chối nhầm của bản đầu tiên (thời còn đưa 5 đoạn): cả 22 câu đều thiếu đoạn đúng trong phần đưa cho model; không câu nào có đủ đoạn mà model vẫn từ chối. Sửa lời dặn cũng đổi được con số này, nhưng kéo theo lỗi nặng hơn (bài 15).

Đoạn đúng bị rơi ở đâu? Trên 40 câu khó có đánh dấu sẵn đoạn chứa đáp án, 16 câu thiếu đoạn đúng trong 10 đoạn:

- **9 câu:** đoạn đúng có trong 30 ứng viên nhưng đứng dưới hạng 10. Hỏng ở thứ tự.
- **7 câu:** đoạn đúng không lọt cả 30 ứng viên. Hỏng ở bước tìm theo nghĩa; từ khoá không cứu được vì nó chỉ chấm lại 30 đoạn này.

Ví dụ "kho có mà tìm không ra" của cả bộ thuộc loại thứ hai. Câu *"Vào chùa ở Huế có phải cởi giày không?"*: bài chùa Thiên Mụ có một câu nói phải bỏ giày dép khi vào điện thờ, nhưng đoạn đó không được lấy ra ở lần tìm nào của lượt hỏi.

Số câu từ chối nhầm trên 158 câu hỏi mẫu có đáp án trong kho đã giảm qua ba mốc: 22 câu khi đưa 5 đoạn; 12 câu khi đưa 10 đoạn (cùng đợt đó còn hai thay đổi nhỏ khác, không tách riêng được: chuẩn hoá chữ có dấu và bộ kiểm số nguồn mới); và 3 câu ở lượt đo cả hệ thống ngày 12/11, sau khi trợ lý được tự tìm thêm (bài 21, 23). Các số này đo với model viết gpt-6-luna.

Còn một đường từ chối không do bước tìm: hết số vòng thì chương trình trả câu từ chối, kể cả khi đoạn đã đủ (bài 21).

## Quyết định và lý do

### 1. Vì sao bước tìm do chương trình làm, bằng chính câu người dùng gõ?

- **Đã chọn:** chương trình tìm lần đầu bằng câu người dùng gõ, trước khi gọi model; không cho model viết lại câu tìm trước.
- **Vì sao:** đã đo ba cách để model viết câu tìm đầu: chỉ thêm được 0 tới 1 trên 12 câu tìm đủ từ khoá, trong khi điều kiện ghi trước là ít nhất 3 (bài 23).
- **Cách khác:** ba giá trị của dòng cấu hình câu tìm đầu: bước xếp loại câu viết lại câu tìm; bước đó tách thành tới ba câu tìm; trợ lý tự gọi công cụ tìm ngay từ đầu. Cả ba đã đo, bỏ. Model chỉ được xin tìm **thêm** sau lần tìm đầu (bài 21).
- **Cái giá:** câu hỏi diễn đạt xa chữ của kho thì lần tìm đầu dễ hụt; chỉ còn trông vào lần tìm thêm của trợ lý.

### 2. Vì sao trộn theo thứ hạng (RRF, hằng số 60), không cộng điểm?

- **Đã chọn:** mỗi đoạn nhận `1 / (60 + hạng)` từ mỗi bảng, rồi cộng.
- **Vì sao:** điểm theo nghĩa gần 0,9, điểm từ khoá lên vài chục; cộng thẳng thì bên có số to lấn át. Hằng số 60: chưa thấy ghi lý do lúc đặt. Điều thấy được: đã thử 2, 10 và 30, không bản nào qua điều kiện.
- **Cách khác:** 10 cách trộn khác (đổi hằng số, đổi trọng số): đã đo, không cách nào thắng rõ.
- **Cái giá:** đoạn rất cao ở một bảng mà thấp ở bảng kia bị kéo xuống (ở ví dụ chính: hạng 2 và 22 thành hạng 7).

### 3. Vì sao từ khoá chỉ chấm lại 30 ứng viên, không tự tìm trên cả kho?

- **Đã chọn:** tìm theo nghĩa lấy 30 ứng viên trước; từ khoá chỉ chấm lại 30 đoạn đó, lúc hỏi, từ file thống kê.
- **Vì sao:** đã đo cách để từ khoá tự tìm trên cả kho rồi trộn: điểm thứ hạng gần như không đổi (0,726 so với 0,721) và mất đoạn đúng ở 1 tới 2 câu.
- **Cách khác:** từ khoá tìm trên cả kho: đã đo, bỏ. Lấy 100 ứng viên thay vì 30: đã đo, bỏ (lý do chọn 30: bài 10).
- **Cái giá:** đoạn không lọt 30 ứng viên theo nghĩa thì từ khoá không cứu được: 7 trên 40 câu khó.

### 4. Vì sao đưa cho model 10 đoạn, và vì sao chương trình khoá cứng con số đó?

- **Đã chọn:** 10 đoạn ở lần tìm đầu. Lúc bật, chương trình kiểm dòng cấu hình này cùng một nhóm dòng khác (cách tìm, bộ chỉ mục, không xếp lại, tên model gpt-6-luna của đường về, hạn 45 giây); ghi khác là máy chủ không bật.
- **Vì sao:** đã đo (mục "Đã so"): 5 lên 10 là lần thắng duy nhất của đợt rà cuối tháng 10; 15 đoạn, cả mục, cả bài đều không khá hơn (19/11). Vì sao khoá cứng: kế hoạch khâu viết (01/10, chủ dự án duyệt) yêu cầu khối cấu hình viết có đúng các giá trị đã duyệt, để mọi lần đo chạy cùng điều kiện; chương trình từ chối giá trị khác. Phép kiểm có từ bản đầu đó (lúc đó khoá 5); ngày 25/10 chỉ đổi số khoá thành 10. Bộ đo có tham số riêng để thử số khác mà không sửa cấu hình.
- **Cách khác:** 5, 15 đoạn, cả mục, cả bài: đã đo. 20 hay 30 đoạn ở lần tìm đầu: chưa thử.
- **Cái giá:** tiền mỗi câu khoảng 1,5 lần so với 5 đoạn; chạy hệ thống với số đoạn khác phải sửa cả chương trình kiểm.

### 5. Vì sao tin nhiều ý được nối thêm 2 đoạn mỗi ý, mà không chia lại 10 đoạn?

- **Đã chọn:** giữ nguyên 10 đoạn tìm bằng cả tin, nối thêm 2 đoạn đầu của lần tìm riêng từng ý (nhiều nhất 6 ý); không gọi model.
- **Vì sao:** đếm tối 21/11: ở tin nhiều ý, 10 đoạn tìm bằng cả tin dồn về ý chính, ý phụ không có đoạn nào. Đo sáng 22/11 (Claude Sonnet 5.5): 8 tin, mỗi tin hỏi 3 lần, tức 24 lần hỏi; trợ lý nêu được dữ kiện kho có ở 15 trong 24 lần (khi tắt: 3); chậm thêm khoảng 0,75 giây. Một phần nhờ công cụ khác: bỏ hai tin bên tắt đã khá hơn nhờ công cụ "gần một điểm" thì còn 3 ⇒ 9 trên 18; số dòng "Tư liệu chưa có…" gần như không đổi (24 ⇒ 21). Con số 2: đếm 0 đồng 21/11 cho 2, 3, 4 đoạn mỗi ý cùng kết quả (bài 23); chưa thấy ghi vì sao chọn số nhỏ nhất. Điều thấy được: 2 đoạn giữ ngữ cảnh gọn nhất trong ba lựa chọn ngang nhau.
- **Cách khác:** "4 đoạn cả tin cộng 2 đoạn mỗi ý, tối đa 12": không làm, vì đếm thấy nó làm mất đoạn đang có ở 3 trên 13 tin. 3 hay 4 đoạn mỗi ý: đã đếm 0 đồng (21/11), cùng kết quả với 2 đoạn (bài 23).
- **Cái giá:** ngữ cảnh khoảng 15 đoạn thay cho 10. Ý tách ra mà mất tên nơi (*"có bậc nhiều không?"*) thì 2 đoạn của nó có thể không liên quan; từ 14:47 ngày 22/11 vế cụt như vậy không được tìm riêng (bài 23).

## Nếu… thì sao

Đọc từ chương trình, chưa thử thật; riêng dòng Qdrant đã thử thật trưa 22/11 (bài 6). Lời báo trong ngoặc kép là nguyên văn.

| Nếu | Hệ thống làm gì | Người dùng thấy gì | Đã có chưa / ai làm gì |
|---|---|---|---|
| đoạn đúng không lọt 10 đoạn | model không thấy đáp án; trợ lý có thể tự tìm thêm tối đa 3 lần | câu trả lời thiếu ý, hoặc "Tôi không tìm thấy đủ thông tin trong nguồn dữ liệu để trả lời câu hỏi này." | lỗi đã biết của bước tìm (mục trên); chưa có cách chữa chung |
| Qdrant ngừng giữa chừng **(đã thử)** | lần tìm lỗi sau khoảng 2 giây | "Hệ thống tra cứu tạm thời không khả dụng." và nút "Thử lại" | bật lại Qdrant (bài 12) |
| ai đó ghi số đoạn khác 10 vào cấu hình | máy chủ không bật | không vào được trang nào | sửa lại thành 10; muốn thử số khác thì dùng bộ đo |
| kho lớn gấp mười | tìm theo nghĩa vẫn lấy 30 ứng viên; chấm từ khoá vẫn chỉ trên 30 đoạn | — | lập luận, chưa đo: thời gian tìm tăng ít; 30 ứng viên có thể thành quá ít |

## Dễ nhầm

- **"Từ chối nhầm là do model viết kém."** Ở lần rà kỹ nhất (22 câu, thời đưa 5 đoạn) thì không: cả 22 câu đều thiếu đoạn đúng trong phần model được đọc.
- **"Trộn hai cách tìm là cộng điểm."** Không. Trộn theo thứ hạng, vì hai loại điểm không cùng thước.
- **"Model chỉ thấy 10 đoạn."** Không hẳn. 10 đoạn ở lần tìm đầu; trợ lý được tìm thêm tối đa 3 lần, tin nhiều ý được nối thêm 2 đoạn mỗi ý. Ở ví dụ "phải tìm thêm", model đọc 27 đoạn.

## Câu hỏi tự kiểm

<details>
<summary>1. Đoạn hạng 6 ở cả hai bảng đứng trên đoạn hạng 2 theo nghĩa, hạng 22 theo từ khoá. Vì sao?</summary>

RRF cộng `1 / (60 + hạng)` từ mỗi bảng: 1/66 + 1/66 lớn hơn 1/62 + 1/82. Cách trộn này thưởng cho đoạn được cả hai cách tìm cùng đồng ý.

</details>

<details>
<summary>2. Hệ thống từ chối một câu mà kho có. Chỗ đầu tiên phải xem là đâu, và xem bằng cách nào?</summary>

Bước tìm: đoạn đúng có lọt 10 đoạn không. Bước tìm tất định và không tốn tiền, nên chạy lại riêng nó là thấy 10 đoạn model đã đọc.

</details>

<details>
<summary>3. Vì sao lấy 100 ứng viên thay vì 30 lại không giúp?</summary>

Số câu có đoạn đúng trong vòng ứng viên tăng (31 lên 37 trên 40), nhưng ứng viên thêm vào vẫn đứng dưới hạng 10, nên trong 10 đoạn đưa cho model chỉ từ 22 lên 23, và 1 câu mất đoạn đúng.

</details>

<details>
<summary>4. Với tin hỏi hai ý, model đọc bao nhiêu đoạn ở lần tìm đầu?</summary>

10 đoạn tìm bằng cả tin, cộng tới 2 đoạn đầu của lần tìm riêng mỗi vế chương trình tách ra, nếu chưa có. Tin tách thành hai vế thì tối đa 14; trần là 6 vế, tức tối đa 22. Tin một ý thì đúng 10. Từ 14:47 ngày 22/11, vế cụt không có chủ thể ("giờ mở cửa ko?") không được tìm riêng, và câu tìm gộp nhiều nơi của model được tìm thêm theo từng phần (bài 23).

</details>

## Cấu hình đang chạy

*Chép từ hệ thống đang chạy sáng 22/11/2026. Cấu hình đổi thì mục này phải chép lại.*

| Mục | Giá trị | Dùng để làm gì, vì sao là giá trị này | Đã thử giá trị khác chưa |
|---|---|---|---|
| Cách tìm (`retrieval_treatment`) | `dense_bm25_rrf`: nghĩa lấy ứng viên, BM25 chấm lại, trộn theo hạng | — | đã thử 10 cách trộn khác, và cách để từ khoá tự tìm trên cả kho (mục "Đã so") |
| Số ứng viên | 30, ghi trong chương trình (không ở file cấu hình) | đầu vào của bước chấm lại và trộn | đã thử 100: kém hơn, mất đoạn đúng ở 1 câu (200 chỉ được đếm ở một phép chẩn đoán) |
| Hằng số của RRF | 60, ghi trong chương trình | làm chênh lệch giữa các hạng đầu không quá lớn | đã thử 2, 10 và 30: không bản nào qua điều kiện (bản 10 làm mất 1 câu) |
| Số đoạn đưa cho model viết ở lần tìm đầu (`max_context_documents`) | 10; chương trình kiểm lúc bật, ghi khác thì máy chủ không bật | model thấy nhiều chỗ của kho hơn | đã so 5 với 10 (10 thắng); đã thử 15 đoạn, cả mục, cả bài (không khá hơn) |
| Tìm riêng từng vế cho câu hỏi nhiều ý (`tim_theo_ve`) | bật từ sáng 22/11: giữ nguyên 10 đoạn tìm bằng cả câu, nối thêm 2 đoạn đầu của lần tìm riêng từng vế hỏi (nhiều nhất 6 vế) | với câu nhiều ý, 10 đoạn tìm bằng cả câu dồn về vế chính, vế phụ không có đoạn nào | đã so bật / tắt (bài 23); câu hỏi một ý không đổi gì |
| Xếp lại bằng model (`reranker`) | không | bài 14 | bài 14 |
| Chuẩn hoá chữ có dấu của câu hỏi | có | bài 10 | đã đo có và không |
| Lọc theo chủ đề | không | bài 9 | chưa đo |
| Bộ chỉ mục dùng (`candidate_id`) | `e5-small-384` | bài 10 | bài 10 |
| Viết lại câu hỏi trước khi tìm | không; tìm bằng chính câu người dùng gõ | — | đã thử cho model viết lại câu tìm, 3 cách: không đạt (bài 23) |

Công thức trộn: điểm của một đoạn = tổng trên các bảng có mặt nó của `1 / (60 + hạng của nó ở bảng đó)`.

## Đã so

### Đưa cho model viết 5 đoạn hay 10 đoạn

**Vấn đề.** Thời đầu hệ thống đưa 5 đoạn. 22 trên 158 câu có đáp án trong kho bị từ chối, và rà lại thì cả 22 đều thiếu đoạn đúng.

**So gì, trên bộ nào.** Không đổi cách tìm, chỉ giữ 10 đoạn thay vì 5. Đo trên 120 câu của nhóm để thử (88 câu tính điểm), kiểm lại trên 56 câu của nhóm để kiểm lại; model viết gpt-6-luna; người chấm cho điểm "đủ ý" từ 1 tới 5 (bài 19).

| Đo gì | 5 đoạn | 10 đoạn |
|---|---|---|
| Điểm "đủ ý", nhóm câu để thử | mốc | tăng 0,26 (không phải do may: khoảng tin cậy từ +0,08 tới +0,48) |
| Điểm "đủ ý", nhóm câu để kiểm lại | mốc | tăng 0,27 |
| Số câu từ chối nhầm, trên 88 câu của phép so | 13 | 7 |
| Số câu từ chối nhầm trên 158 câu, sau khi đưa vào hệ thống (gộp cả hai thay đổi nhỏ khác) | 22 | 12 |
| Tiền mỗi câu | mốc | khoảng 1,5 lần |

**Đọc bảng này thế nào.** Cùng cách tìm, chỉ cần cho model thấy thêm 5 đoạn thì câu trả lời đủ ý hơn rõ và số câu bị từ chối nhầm giảm gần một nửa (13 xuống 7 trong chính phép so). Cái giá là tiền mỗi câu tăng khoảng một nửa.

**Đã chọn: 10 đoạn.** Đây là lần thắng duy nhất của đợt rà lại mọi lựa chọn cuối tháng 10 (người chấm là model). Lần chủ dự án tự chấm mù 20 cặp ngày 01/11 gần như ngang: 3 cặp bản 5 đoạn từ chối nhầm, còn lại như nhau.

### Đưa nhiều hơn 10 thì sao

Thử ngày 19/11, trên cả 176 câu mẫu và 32 câu an toàn, model viết gpt-6-luna, bản 10 đoạn được chạy lại cùng buổi để so:

| Cách thử | Điểm "đủ ý" so với 10 đoạn | Kết luận |
|---|---|---|
| 15 đoạn | chênh −0,008 (khoảng tin cậy từ −0,140 tới +0,116: không khác) | bỏ; có 1 câu trả lời thiếu số nguồn |
| thay mỗi đoạn bằng cả mục chứa nó | chênh −0,008 (từ −0,047 tới +0,031: không khác) | bỏ; có 1 câu ngoài kho được trả lời, và mất một cảnh báo an toàn ở một lượt |
| thay mỗi đoạn bằng cả bài | dừng sớm, chỉ chạy trên 30 câu chọn sẵn | bỏ; đắt gấp 5,5 lần, và dòng cảnh báo bị lấy nhầm từ một hoạt động khác trong cùng bài (phần này mới một người đọc) |

**Đọc bảng này thế nào.** Từ 5 lên 10 thì được; từ 10 lên nữa thì phần được và phần mất gần ngang nhau, lại thêm rủi ro. 10 đoạn được giữ.

### Lấy nhiều ứng viên hơn, hay trộn kiểu khác

| Cách thử | Kết quả | Kết luận |
|---|---|---|
| lấy 100 ứng viên thay vì 30 | số câu có đủ đoạn đúng trong vòng ứng viên: từ 31 lên 37 trên 40; nhưng trong 10 đoạn đưa cho model: chỉ từ 22 lên 23, và 1 câu bị mất đoạn đúng | bỏ |
| để từ khoá tự tìm trên cả kho rồi trộn với kết quả theo nghĩa | điểm thứ hạng gần như không đổi (0,726 so với 0,721); mất đoạn đúng ở 1 tới 2 câu | bỏ |
| 10 cách trộn khác (đổi hằng số, đổi trọng số) | không cách nào thắng rõ | bỏ |
| bỏ phần từ khoá, chỉ **tìm thuần nghĩa** trên Qdrant (`0 đồng`, Đợt 6, 28/11) | đo lại 158 câu có từ khoá đáp án so với tìm lai trộn thứ hạng: độ phủ 10 đoạn đầu trung bình tụt từ **`92,04%`** xuống **`90,45%`** (`+3/-8` ca); riêng trên 33 ca trượt chỉ cải thiện `2` ca, tụt `3` ca và cứu **`0/2`** ca từ chối nhầm của bộ 176 câu | **bỏ**, giữ tìm lai trộn thứ hạng |
| thử **bảng từ đồng nghĩa / tên gọi khác (`Alias`, `0 đồng`, Đợt 9 Nhịp 2a, 29/11)** với 2 kiểu ghép (`query_append` nối chữ vào câu hỏi và `two_branch` chạy song song hai nhánh RRF) | trên trọn `158` câu Golden, `155/158` vốn đã nằm trong `30` ứng viên theo nghĩa, nên `Alias` chỉ cứu đúng **`1` ca** (`case 120` Hòn Đụn, dưới ngưỡng cổng `>= 3` ca); trên tập dò `20` cặp alias thật: `query_append` cứu `A14` Hòn Đụn (`#- → #1`) nhưng làm rớt `A20` vé Hoàng Thành (`#10 → #-`, ròng **`0`**); `two_branch` cứu `A14` (`#2`) & giữ `A20` (`#6`, ròng `+1`) nhưng đội độ trễ trên 30 câu thăm dò **`p50` `28,96 → 53,95 ms` (`+86,3%`)**, **`p95` `37,01 → 71,34 ms` (`+92,76%`)**, và còn đẩy điểm các câu ngoài phạm vi lên (`O01/O02` `0,8779 → 0,9036`, `O05` *bus → xe buýt* `0,8763 → 0,8868`) | **bỏ** cả hai kiểu (dưới ngưỡng lợi ích, đội trễ gần gấp đôi) |

**Đọc bảng này thế nào.** Thêm ứng viên mà thứ tự không tốt hơn thì ứng viên mới cũng nằm dưới hạng 10; bỏ phần chấm từ khoá để tìm thuần nghĩa cũng làm tụt độ phủ từ khoá; còn mở rộng câu bằng từ đồng nghĩa (`Alias`, Đợt 9) trên `158` câu chỉ có dư địa `1` ca mà làm câu ngoài phạm vi bám sát điểm hơn hoặc đội gần gấp đôi thời gian tìm (`p95 +92,8%`). Chỗ cần sửa là thứ tự, hoặc số đoạn model được thấy.

**Giới hạn của các phép đo.** Thước "đoạn đúng" chỉ có cho 55 câu khó (40 để thử, 15 để kiểm lại). Dòng "100 ứng viên" đo 26/10 bằng bản nhãn đầu tiên (22 trên 40 đủ trong 10 đoạn, 31 trong 30 ứng viên); số 24 và 16 ở phần trên theo bản nhãn thứ năm (30/10), cùng 40 câu. Một ý có thể chỉ được đánh dấu ở một chỗ; chỗ khác trong kho nói lại cùng ý mà chưa ai đánh dấu thì không được tính (bài 18). Chênh lệch nhỏ thì chưa đo ra. Phần lớn số trên đo trên kho cuối tháng 10; hai dòng 40 câu của bảng cuối và con số 16 câu thiếu ở thân bài đo ở hai lần gắn nhãn khác nhau nên số câu "đủ" lệch nhau (22 và 24).

## Quyết định nhỏ hơn

**Vì sao không dùng một model để xếp lại 30 ứng viên cho đúng hơn?** Đã đo ba cách; không cách nào được giữ (bài 14).

**Vì sao không tăng hẳn lên 20 hay 30 đoạn, khi model bây giờ đọc được rất dài?** Đã đo tới 15 đoạn ở lần tìm đầu và các cách đưa nhiều chữ hơn: không khá hơn, lại phát sinh lỗi. Chưa thử 20 hay 30 đoạn ở lần tìm đầu.

**Vì sao hai đoạn bằng điểm thì xếp theo mã?** Để cùng câu hỏi chạy lại lần nào cũng ra cùng thứ tự, nhờ đó chạy lại riêng bước tìm là thấy đúng 10 đoạn model đã đọc.

**Vì sao không lọc theo chủ đề trước khi tìm?** Chưa đo (bài 9).

## Giới hạn đã biết

- **Câu cần ghép nhiều nguồn và câu so sánh.** Điểm thứ hạng của hai loại này khoảng 0,53–0,54, so với 0,80 của câu hỏi một dữ kiện: các mảnh cần ghép khó cùng lọt 10 đoạn. Phần trợ lý chữa một phần bằng việc tự tìm thêm (bài 21).
- **Dòng bảng giá.** Đoạn rất ngắn, ít chữ, dễ bị xếp thấp. Từng có một dòng giá đúng đứng tận hạng 191.
- **Tìm theo nghĩa bỏ sót từ đầu** thì không gì phía sau cứu được trong cùng lần tìm (7 trên 40 câu khó). Ở lần đo trọn 176 câu mẫu ngày 28/11 (Đợt 6, bài 17 & 32), đường hỏi đáp đạt `156/158` câu trong kho nhưng vẫn còn đúng **2 ca từ chối nhầm**: 1 ca nối nhiều bước hỏi về năm 2000 của Festival Huế và 1 ca đồng danh giữa hai tên suối (*Suối Mệ* / *Suối Voi*).
- **Câu gõ không dấu** (bài 10).
- **Bước tìm luôn trả về 10 đoạn**, không có khái niệm "không tìm thấy". Việc nhận ra không đoạn nào trả lời được là của model viết.

## Chi tiết để tra

- Hai loại số thời gian tìm: 26–42 mili giây là MỘT lần tìm, chạy riêng bước tìm (ba câu ví dụ, 22/11). Sổ ghi của lượt thật qua máy chủ cộng MỌI lần tìm trong lượt: 0,04 giây ở ví dụ chính (một lần), 0,08 và 0,20 giây ở hai lượt kho không có, 0,34 giây ở lượt "áo dài" (tìm đầu cộng các lần tìm thêm).
- Điểm thứ hạng dùng ở bài này là MRR theo từ khoá của đáp án: với mỗi câu, đoạn đầu tiên chứa từ khoá của đáp án đứng hạng mấy; bằng 1 nghĩa là luôn đứng đầu. Trên 158 câu có đáp án trong kho: khoảng 0,72 (đo đầu tháng 11). Thước này gần đúng: đoạn chứa từ khoá chưa chắc đủ ý. Các quyết định quan trọng dùng thước "đoạn đúng" (bài 18).
- 22 câu từ chối nhầm ban đầu chia gần đều: khoảng một nửa có đoạn đúng trong 30 ứng viên nhưng dưới hạng 5 lúc đó, khoảng một nửa không lọt 30 ứng viên.
- Ngày 01/11 chủ dự án tự đọc 20 cặp câu trả lời (không biết cặp nào là 5 hay 10 đoạn) và chọn giữ 10.
- Thử 15 đoạn: người thứ hai đọc tay 37 cặp câu lệch điểm; "15 đoạn" có 4 câu thêm được ý thật và 5 câu mất ý thật.
- Câu gõ không dấu: điểm thứ hạng từ 0,73 xuống khoảng 0,16–0,19 (kho cuối tháng 10).
- Việc tìm riêng từng vế cho câu hỏi nhiều ý được mở lúc 09:47 ngày 22/11, sau một lượt so bật / tắt trên model đang chạy; số của nó ở bài 23. Ý để tìm được tách rộng hơn luật đếm "tin nhiều ý" (cắt cả ở dấu chấm, nhận từ hỏi gõ tắt): tách như luật đếm thì đoạn đúng vào ngữ cảnh ở 3 trên 8 tin, tách rộng 5 trên 8 (tắt: 1 trên 8).

**Bài sau (bài 14):** 9 trên 16 câu thiếu là do thứ tự. Ý tự nhiên là dùng một model xếp lại 30 ứng viên. Bài 14 kể ba lần thử ý đó và vì sao không lần nào được giữ.

<details>
<summary>Nguồn (để giữ bài đúng — anh không cần đọc)</summary>

- Bốn việc, 30 ứng viên, hằng số 60, phá hoà theo mã, đoạn 0 điểm không vào bảng từ khoá: `backend/retrieval/full_corpus.py` (`normalize_query`, `reciprocal_rank_fusion`, `search`) [code, đọc 22/11/2026]. 10 đoạn, cách tìm, không xếp lại: `backend/config/settings.yaml` (`max_context_documents`, `retrieval_treatment`, `reranker`).
- Bảng thứ hạng và thời gian từng bước của ví dụ chính (38,0 · 3,45 · 0,06 · 42,0 mili giây): `data/hoc_cung_D/vet_tim_ba_vi_du.json` [người viết chạy riêng bước tìm 22/11/2026, 0 đồng]. Cả lượt 3,7 giây: `data/hoc_cung_D/vi_du_di_suot_vet.json`.
- 16 câu thiếu = 9 + 7 trên 40 câu: `report_agent/2026-10-27_phan_ton_phase_cu/qwen3_8b_implementation.md` (dòng mốc "dev 40: context đủ 24, pool dense 33, thiếu ở context 16, thiếu ngay ở pool dense 7") [đã chạy 30/10].
- 22 câu từ chối nhầm đều thiếu đoạn đúng; chia gần đều; 22 ⇒ 12 ⇒ (4–6) trên 158; MRR 0,72 và 0,80 / 0,54 / 0,53; dòng giá hạng 191; không dấu 0,73 ⇒ 0,16–0,19: `bai_hoc/06_RETRIEVAL.md` và nguồn gốc `bao_cao_he_thong/06_BAO_CAO_TIM_KIEM.md` [đã chạy; chép qua bài 6 cũ]. 3 trên 158 ở lượt giữa kỳ 12/11: `bai_hoc/BAN_DO_DU_AN.md` mục "Chỗ còn yếu đã biết".
- 5 so với 10 đoạn (+0,26 [+0,08; +0,48] trên 88 câu; +0,27; 22 ⇒ 12; tiền × 1,5; lần thắng duy nhất): `bai_hoc/19_BANG_TONG_CAC_LAN_SO_SANH.md` hàng số 10 [đã chạy]. Chủ dự án đọc 20 cặp ngày 01/11: `bai_hoc/06_RETRIEVAL.md`.
- 15 đoạn / cả mục / cả bài (19/11): `bai_hoc/VIEC_MOI_XONG.md` mục 14 [đã chạy; máy kiểm + người thứ hai đọc 37 cặp].
- 100 ứng viên (31 ⇒ 37; 22 ⇒ 23; mất 1), từ khoá tự tìm trên cả kho (0,726 so 0,721; mất 1–2), 10 cách trộn, hằng số RRF 10 / 30: `bai_hoc/19_BANG_TONG_CAC_LAN_SO_SANH.md` hàng số 5, 6 và `bai_hoc/06_RETRIEVAL.md`; 100 và 200: `bao_cao_he_thong/91_BAO_CAO_SO_SANH_PHUONG_AN.md` thẻ T3-03 [đã chạy, kho cũ].
- Model viết lại câu tìm (0–1 / 12): `bai_hoc/19_BANG_TONG_CAC_LAN_SO_SANH.md` hàng số 34. Tìm riêng từng vế: `backend/config/settings.yaml` (`tim_theo_ve`, mở 09:47 22/11/2026), `report_agent/2026-11-22/b_tim_theo_ve.md`.
- 13 ⇒ 7 trên 88 câu; đợt đưa vào hệ thống gộp ba thay đổi; hằng số RRF 2 / 10 / 30; 200 ứng viên chỉ đếm ở phép chẩn đoán: `bao_cao_he_thong/91_BAO_CAO_SO_SANH_PHUONG_AN.md` thẻ S2, T3-01, T3-02, T3-03 [theo biên bản kiểm độc lập `data/hoc_cung_D/kiem/bai_13_16.md`].
- Ba câu ví dụ 42,0 · 25,8 · 30,1 mili giây; 27 đoạn ở lượt "áo dài" (10 + 9 + 8): `data/hoc_cung_D/vet_tim_ba_vi_du.json`, `vi_du_tim_them_vet.json`. Thời gian tìm của lượt thật (`so_do.search_ms`: 39,8 · 76,6 · 201,5 · 339,0 mili giây): `vi_du_di_suot_vet.json`, `vi_du_kho_khong_co_2_vet.json`, `vi_du_kho_khong_co_vet.json`, `vi_du_tim_them_vet.json` [riêng tư; đọc 22/11, phân xử với bài 3].
- Ví dụ cởi giày: `data/hoc_cung_D/kiem/bai_02_10.md` dòng 26.
- Mục "Quyết định và lý do", "Nếu… thì sao", "Câu hỏi tự kiểm", "Quyết định nhỏ hơn" (thêm 13:59 22/11/2026 theo khuôn mới): gom từ "Đã so", bảng cấu hình và các nguồn trên. Phép kiểm 10 đoạn và nhóm dòng kiểm cùng (cách tìm, bộ chỉ mục, không xếp lại, tên model đường về, hạn 45 giây): `backend/core/settings_loader.py` hàm `validate_phase6_settings`, gọi từ `load_settings` lúc bật trong `backend/api/app.py` (ngoài khối bắt lỗi) [code]; phép kiểm có từ commit `151bc538` (01/10/2026, khoá 5), `2fa6f16a` (25/10/2026) đổi 5 ⇒ 10; lý do "đúng giá trị đã duyệt để đo cùng điều kiện": `docs/superpowers/plans/2026-10-01-phase-6-openai-baseline-implementation-plan.md` dòng 185–199 và `docs/superpowers/specs/2026-10-01-phase-6-openai-baseline-amendment.md` dòng 43–48 [chép]; ba giá trị câu tìm đầu (`lan_tim_dau` v1 / v2 / v3): `report_agent/2026-11-02_phase_9_code/b134_b2_implementation.md` dòng 63–67; bộ đo có tham số `max_context_documents`: `backend/evaluation/full_corpus_eval.py` `run_generation` [code]. 30 ứng viên, hằng số 60 là giá trị mặc định trong `backend/retrieval/full_corpus.py` (`candidate_pool`, `rrf_k`) [code]. Tin nhiều ý (đếm 21/11, 3 / 24 ⇒ 15 / 24, +0,75 giây, bản "4 + 2, trần 12" không làm vì mất đoạn ở 3 / 13 tin, tách vế 3 / 8 ⇒ 5 / 8, vế mất tên nơi): `report_agent/2026-11-22/b_tim_theo_ve.md` mục 1, 2 và dòng 46; chú thích dòng `tim_theo_ve` trong `backend/config/settings.yaml` [đã chạy, phiên khác]. Câu từ chối nguyên văn: `backend/llm/full_corpus_prompt.py` `INSUFFICIENT_ANSWER`. "Chưa thấy ghi lý do" ở hằng số 60, con số 2 mỗi ý: đã dò chú thích code, `settings.yaml`, `b_tim_theo_ve.md`, bảng tổng, kế hoạch khâu tìm 13/09. Phần "NÓI THẬT" của số tin nhiều ý (3 ⇒ 9 trên 18; 24 ⇒ 21): chú thích dòng `tim_theo_ve`. Các mục mới đã qua một lượt đối chiếu độc lập 14:28 22/11/2026 và được sửa theo: `data/hoc_cung_D/kiem/muc_moi_12_16.md` [riêng tư]; một dòng của biên bản không áp (hằng số RRF: `91_BAO_CAO_SO_SANH_PHUONG_AN.md` dòng 661 ghi cách đang chạy đã thử k = 2, 10, 30).

- Cập nhật theo bộ thay đổi mở 14:47 22/11/2026: `bai_hoc/VIEC_MOI_XONG.md` mục 42, 43; `guides/RUNBOOK_BAN_GIAO.md` mục 10.1; `backend/config/settings.yaml` (`so_lan_tim_kho: 3`) [code; người viết không chạy lại].

- "3 đoạn mỗi ý" sửa từ "chưa thử" theo bài 23 và chú thích `SO_DOAN_MOI_VE` (sau PA2 định nghĩa tại `backend/llm/assistant_parts/rewrite.py`, re-export qua `assistant.py`: "đếm 0 đồng 21/11: 2, 3, 4 đoạn mỗi vế cho cùng kết quả") [code, đọc 15:18 22/11/2026].

- Lần chấm mù của chủ dự án 01/11 (3 cặp bản 5 đoạn từ chối nhầm, còn lại như nhau; luật dừng "chưa rõ", chủ dự án chọn giữ 10): `session_prompt/Project_Status.md` dòng 104, 187 [chép; phân xử 22/11 với bài 2].
- Quét số cũ 20:46 23/11/2026: "Bài trước đã biết" 9.479 ⇒ 9.533 đoạn; số của lượt ví dụ và các phép so giữ nguyên. Lệnh: `corpus.chunk_count` của `data/full_corpus_builds/hue_full_corpus_7a2_e5_small_384.json` (9533), đọc 20:40 23/11/2026 [đã chạy].
- **Đợt 6 (28/11/2026):** đồng bộ kho `269` bài / `9.540` đoạn; bổ sung kiểm 0đ `dense_only` (`90,45%`) vs `dense_bm25_rrf` (`92,04%`, `+3/-8` ca, cứu `0/2` ca từ chối nhầm `case 87` multi-hop Festival Huế 2000 và `case 126` đồng danh Suối Mệ/Suối Voi) theo `data/thu_dot6_2026-11-28/BAO_CAO_LOI_GOLDEN_176.md` & `KET_LUAN_DOT6.md` ⇒ giữ nguyên `dense_bm25_rrf` (`KEEP_BASE`).
- **Đợt 9 (29/11/2026):** đồng bộ `76` mở / `9` tắt (`e192cb78`), bổ sung phép đo 0 đồng Nhịp 2a thử nghiệm `Alias` (`query_append` & `two_branch` trên `158` Golden + `20` cặp alias + `30` câu đo độ trễ + `O01–O05`) từ `data/dot9_chuan_bi_2026-11-29/DEM_ALIAS_0D.md`: cứu tối đa `1/158` (`case 120` Hòn Đụn `< 3`), `two_branch` ròng `+1` trên 20 cặp nhưng `p50 +86,3%` (`28,96 → 53,95 ms`) & `p95 +92,76%` (`37,01 → 71,34 ms`) ⇒ **BỎ** theo luật cổng.
- **Đồng bộ `10/12/2026` (`main @ eb0122b1`, `0 USD`):** cập nhật `75` mở / `10` tắt (`backend/core/settings_loader.py` + `backend/config/settings.yaml`), `diem_v17.json` (`65` mục), và số đo tìm kiếm Chương 4 (`R=60`, `Δ nDCG@10 = +0,0398`, `Hit@10 = 60/60` theo `report_agent/2026-12-09/TONG_HOP_THUC_NGHIEM_CHUONG4.md`).
</details>
