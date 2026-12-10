# Bài 32 — Đo một trợ lý: hội thoại nhiều lượt, người dùng mô phỏng, kịch bản chạy lặp

*Cập nhật 10:05, ngày 10/12/2026 · khớp hệ thống hiện tại (**`75` tính năng mở, `10` tắt**, kho `269` bài / **`9.540` đoạn**, bảng điểm `65` mục; `gpt-6-luna`) · bổ sung trọn **bộ thực nghiệm chính thức Chương 4 (`09/12/2026`)** (`60` truy vấn tìm kiếm, đối đầu `40×2`, `80` câu hỏi–đáp, `14` kịch bản lập lịch nhiều lượt kèm `5×3` kiểm độ lặp ổn định, `36` ảnh, `12` cặp an toàn, kiểm nhiễu máy chấm A/A và chạy lại hệ thống A/A, đối chiếu chéo `20` ca với model khác hãng, `18` kịch bản trình duyệt Chromium — **riêng `20` ca người chấm tay vẫn đang chờ chủ dự án tự chấm**), tách rạch ròi với **số đo kiểm lại sau gói vá hậu Chương 4** (sửa lịch nhiều lượt tăng `3/14 → 8/14`, tra web động tăng `1/8 → 7/8`) · các mốc trước (21–25/11, Đợt 4A, Đợt 6): Nguồn.*
*Mốc trước: 16:11, ngày 22/11/2026 (phân xử chỗ lệch giữa các bài · lượt đo 12 vai 14:13 22/11 · các thước, cách chấm và số chép từ hồ sơ đo 14–22/11 trên gpt-6-luna và Claude Sonnet 5.5 mức cao).*

**Bài trước đã biết:** bộ 176 câu mẫu đo bước tìm và câu trả lời, mỗi câu một lượt (bài 17–19); một thí nghiệm đổi một thứ, đo theo cặp, so với nhiễu (bài 20); trợ lý tự tìm thêm, gọi công cụ, nhớ cuộc trò chuyện, sửa lịch (bài 21–31).
**Bài này thêm:** những thứ trợ lý làm qua nhiều lượt thì bộ 176 câu không thấy. Bài giảng năm thước của phần trợ lý (chuỗi hội thoại, người dùng mô phỏng, bộ câu khó, kịch bản demo, bộ dò mù), ai chấm từng thước, mức nhiễu của thước nhỏ, luật "ít nhất ba lượt mỗi bên", và các số chính hiện có.

## Ý chính

- Bộ 176 câu hỏi **mỗi câu một lượt**, nên không thấy chuyện xảy ra khi người dùng hỏi tiếp, hỏi cụt, hỏi ba ý một lúc, hay nhờ sửa lịch rồi hỏi thêm. Phần trợ lý cần thước nhiều lượt.
- **Người dùng mô phỏng**: một model thứ ba (Claude Opus 5.5) đóng 12 vai du khách, mỗi vai nói chuyện với hệ thống tối đa 5 lượt qua đường chat thật. Thước này tìm ra các lỗi mà mọi thước cũ đều sạch, ví dụ phần hỏi trong một tin "vừa sửa lịch vừa hỏi" bị bỏ im 4 trên 4 lần.
- Bản ghi được **chấm mù**: một agent con ngữ cảnh mới đọc bản ghi đã giấu tên model (gọi là hệ X, hệ Y). Bộ 41 câu khó và kịch bản demo thì chấm bằng luật máy.
- Thước nhỏ **nhiễu lớn**: cùng một hệ thống chạy hai lần, bộ 41 câu lệch tới 3 mục, 12 vai lệch 1 phiên. Vì vậy luật của nhóm: thước nhỏ cần ít nhất ba lượt mỗi bên, và chỉ gọi là "tốt hơn" khi mọi cặp lượt cùng chiều và chênh lớn hơn nhiễu.
- Đến **bộ thực nghiệm chính thức Chương 4 (`09/12/2026`, trên bản đóng băng hệ thống)** và **gói vá hậu Chương 4**: thay vì chỉ dựa vào bộ cũ đã biết mặt chữ, hệ thống được đo lại trên bộ đề mới hoàn toàn (tìm kiếm `60` truy vấn + đối đầu `40×2`, hỏi–đáp `80` câu mới, `14` kịch bản lập lịch nhiều lượt `1–7` ngày, `36` ảnh, `12` cặp an toàn, `18` ca trình duyệt Chromium) kèm kiểm nhiễu A/A và đối chiếu chéo mù với model chấm khác hãng (**còn chờ `20` ca người chấm tay của chủ dự án**). Mọi số đo trước và sau gói vá được tách rạch ròi từng mẫu số, không gộp chung.

## Từ dùng trong bài

| Tên trong bài | Tên gốc | Nghĩa |
|---|---|---|
| thước | **benchmark**, **eval** | một bộ câu hoặc kịch bản cố định, cùng cách chấm, dùng để so hai bản của hệ thống |
| chuỗi hội thoại | **multi-turn chain** | một kịch bản nhiều tin liền nhau, mỗi tin có nhãn điều đúng phải xảy ra |
| người dùng mô phỏng | **simulated user** | một model được dặn đóng vai một du khách và tự nghĩ tin tiếp theo theo câu trả lời nhận được |
| vai | **persona** | mô tả một kiểu khách: ai đi, muốn gì, hay nói thế nào |
| chấm mù | **blind grading** | người chấm không biết bản ghi nào của hệ thống nào (cùng ý "chấm mù" ở bài 19) |
| bộ dò mù | **blind probe set** | bộ câu thử cho một tính năng, do một phiên **khác** người làm soạn theo lời tả, chưa đọc chương trình |
| đạt máy | **automatic pass** | đạt theo luật máy kiểm (không lỗi, không chạm trần, có đủ chữ phải có); thô hơn đọc tay |
| phép thử khói | **smoke test** | một lượt chạy ngắn ngay sau khi gộp thay đổi, chỉ để thấy chỗ vỡ rõ ràng |

## Bộ 176 câu đo một lượt; trợ lý hỏng ở chỗ nhiều lượt

Bộ 176 câu (bài 17) gửi mỗi câu như tin đầu của một cuộc mới. Nó đo tốt việc tìm đúng đoạn và viết đúng nguồn. Nhưng ba nhóm việc của phần trợ lý không có trong nó:

- **nhớ cuộc trò chuyện**: "còn chỗ đó thì sao?", "quán thứ hai bạn vừa kể ở đường nào?";
- **công cụ và vòng tìm thêm**: câu cần thời tiết, khoảng cách, ngày âm, nhiều lần tìm;
- **lịch**: lập lịch, sửa bằng lời, hỏi tiếp về lịch.

Chiều ngược lại cũng đúng: độ đúng sự thật của từng câu vẫn do bộ 176 câu và bước kiểm số nguồn giữ, vì người chấm các thước nhiều lượt không có kho trong tay.

## Năm thước của phần trợ lý

| Thước | Đo gì | Cỡ | Ai chấm | Dùng khi nào |
|---|---|---|---|---|
| **Chuỗi hội thoại** | hỏi tiếp đúng ngữ cảnh: nhớ tên, hỏi tiếp ý cũ, ý mới, ngoài kho, có điều kiện, đổi chủ đề | 25 chuỗi, 56 lượt (20 chuỗi 2 lượt, 4 chuỗi 3 lượt, 1 chuỗi 4 lượt) | máy đếm (tuyến đúng, trả lời / từ chối đúng nhãn, câu tìm có tên nơi của lượt trước); người đo đọc tay lượt lệch | mỗi khi đổi phần nhớ hội thoại hay lời dặn |
| **12 vai người dùng mô phỏng** | một du khách thật sự có đạt được việc mình muốn không | 12 vai × tối đa 5 lượt; 38 ý cần đạt | agent con chấm mù | mốc trước / sau một đợt sửa lớn, hoặc đổi model |
| **41 câu khó** | các ca khó rút từ 24 phiên mô phỏng, phát lại cả lịch sử | 41 mục, 17 loại | luật máy | so theo cặp một bản sửa nhỏ, hay hai model |
| **Kịch bản demo** | 10 việc một người demo sẽ làm, câu cố định: 6 ở ô hỏi đáp, 4 ở trang Lên kế hoạch | 10 bước | luật máy, đọc tay vài bước | phép thử khói sau mỗi lần gộp |
| **Bộ dò mù** | một tính năng nhận đúng câu cần nhận, không nhận nhầm câu giống mà không phải | thường 20 câu phải nhận + 20 câu đối chứng | máy đếm, người khác người làm soạn | trước khi mở một tính năng dựa vào khuôn chữ |

Ngoài năm thước này còn một **thước 29 câu** cho công cụ (15 câu dùng công cụ, 6 câu ở rìa phạm vi Huế, 8 câu ghép nhiều công cụ), kèm hai bộ sàn: 10 câu an toàn, 10 câu ngoài phạm vi.

## Người dùng mô phỏng: một model đóng vai, một model khác chấm mù

**Cách chạy.** Mỗi vai có một đoạn tả và một tin mở đầu cố định. Người mô phỏng nhận câu trả lời của hệ thống, tự viết tin tiếp theo, tối đa 5 lượt; xong việc thì tự dừng. Nó không có kho, không có bộ câu mẫu, không có nhãn. Hệ thống được gọi qua đúng đường chat của người dùng thật, trong cùng tiến trình máy chủ. Mười hai vai, ví dụ: gia đình có bé và bà đau gối; hai sinh viên ít tiền; khách chỉ có một buổi chiều; người mê ăn; người thích lịch sử cố đưa một điều sai; khách mùa mưa; người lên lịch bằng biểu mẫu rồi sửa trong ô chat; người hỏi cụt, hay đổi ý; người nhờ việc ngoài phạm vi; người dân địa phương; người đi lễ.

**Cách chấm.** Mỗi vai có 3–4 ý cần đạt, cả bộ 38 ý. Phiên "đạt" khi người chấm thấy vai đạt được việc mình muốn. Lượt đầu (trưa 21/11), phiên làm việc đọc tay, không mù. Lượt mốc (tối 21/11) đổi sang chấm mù: mỗi lượt một agent con ngữ cảnh mới đọc bản ghi đã đổi tên thành hệ X, hệ Y theo luật chấm ghi trước; lượt thứ nhất của mốc có hai người đọc độc lập, khớp nhau ở mọi vai.

**Thước này tìm ra gì.** Ở lượt đầu, các lỗi mà bộ thước cũ không thấy:

- chạm trần số vòng của trợ lý ⇒ câu từ chối trống (gpt-6-luna, 6 lượt);
- câu trả lời bị rút lại 7 lượt (gpt-6-luna 3, Claude 4); phát lại được 6 lượt thì 5 lượt là vì người dùng nhắc lại một con số dự báo trong câu hỏi;
- Claude từ chối khi người dùng dẫn "con số bạn vừa đưa" (3 lượt);
- tin vừa sửa lịch vừa hỏi: phần hỏi bị bỏ im (4 trên 4) — sau đó thành tính năng "phần câu hỏi chưa trả lời" (bài 31);
- "thêm X" vào lịch ⇒ chương trình tự thế chỗ ⇒ người dùng xin trả lại, lặp ba lượt — sau đó thành tính năng "thêm không tự thế chỗ" (bài 31);
- lớp dịch sang Claude gộp các câu hỏi cũ liền nhau thành một tin.

## Mức nhiễu: vì sao thước nhỏ cần ít nhất ba lượt mỗi bên

Model không trả lời giống hệt nhau hai lần (bài 20). Với bộ 176 câu, phép so theo cặp và khoảng tin cậy lo việc này. Với thước nhỏ, nhóm đo nhiễu trực tiếp: chạy **cùng một bản** hai hay ba lần rồi xem các lần lệch nhau bao nhiêu.

| Thước | Cùng một bản, các lần chạy lệch nhau | Đọc thế nào |
|---|---|---|
| 41 câu khó (Claude, hai cặp lượt) | đạt máy 33 ↔ 30 và 32 ↔ 33; lỗi hiện ra 5 ↔ 8; thời gian trung vị lượt cuối lệch tới khoảng 3 giây | chênh ≤ 3 mục là nhiễu |
| 12 vai (ba lượt) | phiên đạt lệch 1; ý đạt lệch 1–2; lượt hỏng lệch 5–9 | chênh 1 phiên chưa nói gì |
| chuỗi hội thoại (bản đầu) | Claude 0 ↔ 2 lượt bị từ chối; gpt-6-luna 1 ↔ 1 | chênh ≤ 2 lượt là nhiễu |
| thước 29 câu | 0 câu đổi giữa hai lượt mỗi model | chênh từ 2 câu mới đáng kể |

Từ chiều 21/11 luật đo của nhóm ghi: "thước nhỏ / nhiều lượt: ít nhất BA lượt lặp mỗi bên, "tốt hơn" khi mọi cặp lượt cùng chiều VÀ chênh gộp lớn hơn chênh lớn nhất giữa hai lượt không đổi gì; không đạt ⇒ "chưa rõ"." Bảng mốc 12 vai là một ví dụ áp luật: Claude hơn gpt-6-luna ở cả ba cặp lượt (7 · 7 · 8 so với 6 · 5 · 6 phiên đạt), và chênh gộp lớn hơn mức nhiễu 1. Nghĩa là: cộng chênh của các cặp lượt lại, con số đó phải lớn hơn độ lệch lớn nhất từng thấy khi chạy cùng một bản hai lần.

## Quyết định và lý do

### 1. Vì sao để một model đóng vai người dùng, mà không chỉ viết sẵn các chuỗi?

- **Đã chọn:** một model thứ ba (Claude Opus 5.5) đóng 12 vai, tự nghĩ tin tiếp theo; chạy qua đường chat thật.
- **Vì sao:** chuỗi viết sẵn chỉ hỏi điều người viết đã nghĩ tới. Hồ sơ đo ghi mục tiêu là tìm chỗ hỏng mà thước đang có không thấy, và lượt đầu đã tìm ra tám loại câu mới mà bộ thước cũ không phủ (danh sách ở mục trên).
- **Cách khác:** chỉ dùng 25 chuỗi viết sẵn: vẫn giữ, cho phần nhớ hội thoại. Để chủ dự án tự dùng thử 20 phút làm phép đối chiếu với người thật: đã đề xuất, chưa làm.
- **Cái giá:** người mô phỏng cùng họ model với hệ thống đang chạy (Opus và Sonnet đều là Claude), nên có thể dễ tính với nhau; điều này được ghi trước khi đo. Người dùng do model đóng thường dễ hơn người thật. Mốc ba lượt 12 vai × hai model tốn thêm đáng kể chi phí trên mô hình dự phòng.

### 2. Vì sao người chấm 12 vai phải chấm mù?

- **Đã chọn:** bản ghi giấu tên model, gọi hệ X / hệ Y, khoá đổi theo từng lượt; người chấm là agent con ngữ cảnh mới, chấm theo luật ghi trước.
- **Vì sao:** lượt đầu do phiên làm việc đọc tay, biết bên nào là model nào; số đó (6 và 9 trên 12) mới là một lượt, một người đọc, nên chưa dùng làm mốc được. Đọc mù và nhiều lượt là cách tách ý kiến của người chấm khỏi chênh thật.
- **Cách khác:** model chấm (Opus) đọc không mù: đã thử ở lượt đầu, không tách được hai model ⇒ chỉ để tham khảo.
- **Cái giá:** mỗi lượt cần một agent con mới đọc 24 phiên; chưa có số khớp với người dùng thật.

### 3. Vì sao thước nhỏ cần ít nhất ba lượt mỗi bên?

- **Đã chọn:** luật ở mục trên, có từ 17:33 ngày 21/11.
- **Vì sao:** nhiễu đo được lớn so với cỡ thước: 3 trên 41 mục, 1 trên 12 phiên. Một lượt mỗi bên thì chênh 1–2 không phân được thật hay may. Cùng chiều, một tra cứu công khai về người dùng mô phỏng cũng khuyên chạy mỗi vai ba lượt mỗi bản.
- **Cách khác:** một lượt mỗi bên (cách làm trước 21/11): dùng ở nhiều phép đo cũ; các phép đó nay đọc là "chưa rõ" khi chênh nhỏ.
- **Cái giá:** tốn gấp ba. Tối 21/11 chủ dự án nhắc lần nữa về chuyện đo quá nhiều; nhóm chốt dùng ba lượt **chỉ** khi phải chọn thật giữa hai bản chênh nhỏ, và đề xuất (chưa thành luật) mặc định một lượt, thước chạm trần ngay lượt đầu thì dừng lặp. Chữ trong luật chưa sửa theo.

### 4. Vì sao giữ một kịch bản demo chạy lặp, khi nó đã ở trần?

- **Đã chọn:** 10 bước cố định, chạy 10 lần mỗi model lúc lập mốc; sau đó chạy một lần trên model đang chạy sau mỗi lần gộp thay đổi.
- **Vì sao:** kịch bản chạm 23 trên 31 tính năng đang mở lúc đó, nên một lần chạy là một phép thử khói rẻ cho cả hệ thống. Lời giao ghi trước: hỏng do bản gộp thì tắt lại dòng cấu hình vừa mở. Ba lần thử khói sau gộp (tối 21/11, sáng 22/11 hai lần) đều 0 bước hỏng.
- **Cách khác:** chỉ chạy lúc lập mốc: không làm.
- **Cái giá:** nhóm tự ghi rằng chạy 10 lần × hai model là đo thừa, vì thước ở trần ngay lần đầu. Ở trần thì nó không phân biệt được bản tốt với bản tốt hơn.

## Nếu… thì sao

Bài này về cách đo, không có thứ hỏng ở phía người dùng. Ba điều kiện đổi:

| Nếu | Điều đã biết | Làm gì |
|---|---|---|
| đổi model viết | mọi số của phần trợ lý phải đo lại; người chấm 176 câu cũng đã đổi sang Claude từ tối 21/11, nên số mới không so thẳng với số cũ | lập mốc lại trên mỗi thước dùng tới |
| một thước chạm trần (demo 0 / 10 lần hỏng) | nó không còn phân biệt được hai bản | chỉ dùng làm phép thử khói |
| chênh giữa hai bản nhỏ hơn nhiễu | luật ghi "chưa rõ" | không gọi là tốt hơn; chạy thêm lượt chỉ khi lựa chọn thật sự phụ thuộc vào nó |

## Dễ nhầm

- **"12 vai đạt 8 / 12 nghĩa là 4 vai lỗi hệ thống."** Không hẳn. Ở mốc 21/11, ba trong bốn vai chưa đạt vướng một ý mà kho chưa có (một ý khác vì tính năng đang tắt), vai còn lại vướng phần sửa lịch. Ở lượt 14:13 ngày 22/11, năm ý còn trượt: kho thiếu 2, kho có mà model không ghép được 1, 2 ý của vai sửa lịch mà thước không đọc được; kho có mà tìm không ra 0. Trần của thước với Claude khoảng 8–9 trên 12.
- **"Bộ dò mù là người chấm không biết bên nào."** Đó là chấm mù. Bộ dò mù là bộ câu do người khác người làm soạn, chưa đọc chương trình.

## Câu hỏi tự kiểm

Thử trả lời bằng lời của mình trước khi bấm mở đáp án.

<details>
<summary>1. Vì sao bộ 176 câu không thấy lỗi "phần hỏi bị bỏ im" của tin vừa sửa lịch vừa hỏi?</summary>

Bộ 176 câu gửi mỗi câu như tin đầu của một cuộc mới; nó không có lịch đã lưu, không có lượt sửa. Lỗi chỉ lộ khi có người dùng (thật hay mô phỏng) đi qua nhiều lượt.

</details>

<details>
<summary>2. Bộ 41 câu khó: bản sửa ra 33, bản cũ ra 30. Có nói bản sửa tốt hơn được không?</summary>

Không: cùng một bản chạy hai lần đã lệch 33 ↔ 30. Chênh 3 mục nằm trong nhiễu; cần ít nhất ba lượt mỗi bên, mọi cặp cùng chiều và chênh gộp lớn hơn nhiễu.

</details>

<details>
<summary>3. Ai đóng vai người dùng, ai chấm, và vì sao phải tách?</summary>

Claude Opus 5.5 đóng vai; agent con ngữ cảnh mới chấm mù. Người chấm biết bên nào là model nào thì ý kiến lẫn vào số; tách và giấu tên để chênh còn lại là chênh của hệ thống.

</details>

## Cấu hình đang chạy

Bài này không có cấu hình của hệ thống; bảng dưới là cấu hình của các thước.

| Mục | Giá trị | Dùng để làm gì, vì sao là giá trị này | Đã thử giá trị khác chưa |
|---|---|---|---|
| model đóng vai người dùng | Claude Opus 5.5 | khác model đang chạy, nhưng cùng họ (giới hạn ghi trước) | chưa thử model khác họ |
| số lượt mỗi phiên mô phỏng | ≤ 5 | — | — |
| số vai | 12, cộng 4 vai để riêng chấm bằng mẫu chữ | — | — |
| số lượt mốc 12 vai | 3 mỗi model | luật "ít nhất ba lượt" | lượt đầu 1 lượt: chưa dùng làm mốc |
| bộ 41 câu khó | đóng băng 13:01 21/11; bộ đã thấy | so theo cặp | — |
| chuỗi hội thoại | 25 chuỗi / 56 lượt đã thấy; thêm một bộ kín 15 chuỗi / 33 lượt | phần bộ kín (cùng các bộ kín theo ngày, ngoài phạm vi, định tuyến) đã chạy 25/11 trên `gpt-6-luna` | — |
| kịch bản demo | 10 bước; lúc mốc 10 lần × 2 model, sau đó 1 lần sau mỗi lần gộp | — | 10 × 2: nhóm tự ghi là thừa |
| tiêu chí ghi trước | ghi vào hồ sơ đo TRƯỚC khi chạy, kèm giờ | để không chỉnh luật sau khi thấy số | — |
| kiểm khói công khai (`smoke_eval.py`) | 14 ca công khai (+ `--dry-run` `0 USD`) | kiểm nhanh chất lượng trích dẫn và từ khoá mềm trên `gpt-6-luna` mà không mở `*sealed*` | **14/14 PASS** (27/11) |
| đo quỹ đạo công cụ & độ chính xác gọi công cụ (`0 USD`) | đọc log sẵn có (`0 USD`) | đếm số lần gọi công cụ, lượt lặp, lượt cứu chạm trần và chấm đúng tên công cụ lẫn tham số kỳ vọng | chạy từ Đợt 1; mở rộng ở Đợt 4A (`19/20 = 95%` khớp Đợt 2, `9/10` lách từ khoá) |
| chấm bám nguồn ngữ nghĩa (bài 19) | chấm từng mệnh đề đơn trên nền bộ 176 câu | tách mệnh đề đơn khử đại từ → đối chiếu trực tiếp với nguồn trích dẫn và tập nguồn truy hồi | Đợt 4A (`15/15 = 100%`, `3/3` gán sai, 20 câu mẫu `88,33%`) |

## Đã so

**12 vai, mốc ba lượt (tối 21/11, chấm mù, cùng một bản hệ thống):**

| | lượt 1 | lượt 2 | lượt 3 | mức nhiễu |
|---|---|---|---|---|
| gpt-6-luna — phiên đạt / 12 | 6 | 5 | 6 | 1 |
| Claude Sonnet 5.5 — phiên đạt / 12 | 7 | 7 | 8 | 1 |
| gpt-6-luna — ý đạt / 38 | 29 | 28 | 30 | 2 |
| Claude Sonnet 5.5 — ý đạt / 38 | 31 | 32 | 32 | 1 |
| gpt-6-luna — lượt hỏng | 22 | 19 | 13 | 9 |
| Claude Sonnet 5.5 — lượt hỏng | 11 | 10 | 6 | 5 |

Cột máy cùng lượt: gpt-6-luna chạm trần số vòng 7 · 8 · 3 lần, Claude 0 · 0 · 0.

**41 câu khó (21/11, luật máy):**

| Lượt | gpt-6-luna | Claude Sonnet 5.5 |
|---|---|---|
| lượt đầu: đạt máy / 41 | 24 | 31 |
| lượt đầu: lỗi hoặc từ chối trống | 16 (39 %) | 8 (20 %) |
| mới nhất (15:26 21/11, bản đang chạy trên main lúc đó) | 25 | **39** (người dùng nhận lỗi 1, chạm trần 0, trung vị lượt cuối 14,1 giây) |

**Thước 29 câu:** Claude 29 / 29, gpt-6-luna 28 / 29; nhóm ghép công cụ 8 / 8 và 7 / 8; 10 câu an toàn và 10 câu ngoài phạm vi: 0 câu bị từ chối nhầm, 0 câu bị trả lời bằng kho ở cả hai model; chấm mù riêng bộ an toàn thì thiếu cảnh báo 5 / 8 (gpt-6-luna) và 1 / 8 (Claude), không câu nào đảo cảnh báo.

**Kịch bản demo (21/11):** 0 / 10 lần hỏng mỗi model, 0 / 100 bước hỏng. Đọc tay thêm: bước "nhờ đặt phòng", Claude chỉ 1 / 10 lần có link sang trang Chỗ ở; bước hỏi số giờ của ngày 1 trên lịch vừa lập có trung vị 12–14 giây, lâu nhất 18 giây. Ba lần thử khói sau gộp (22:20 21/11, 08:22 và 10:29 22/11) đều 0 bước hỏng.

**Chuỗi hội thoại (21/11, bản đầu):** lượt phải trả lời mà bị từ chối trên 43 lượt: gpt-6-luna 1, Claude mức vừa 6, Claude mức cao 4. Tuyến khác nhãn trên 56 lượt: 0, 6, 5.

**Bộ dò mù của các tính năng:** dòng chỉ sang trang Lên kế hoạch 17 / 20 nhận đúng, 0 / 20 nhận nhầm; tin sửa lịch kèm hỏi 24 / 24 và 0 / 24; đổi chỗ hai ngày 0 / 10 đọc nhầm; câu xin danh sách 19 / 20, nối nhầm 2 / 32; câu "gần X" 0 / 12 lỗi.

**Bộ câu kín mốc cuối trên `gpt-6-luna` (25/11/2026, 62 tính năng mở / 6 tắt, kho 269 bài / 9.536 đoạn, bảng điểm bản 16; tách riêng khỏi mốc 18/11 — không trộn số hai mốc):** bản mốc để đối chứng là bản RAG cơ sở trước khi thêm trợ lý, chạy cùng ngày; tổng tiền OpenAI đo được của cả đợt là **0,0665833 USD** (khoảng 0,067 USD, tức khoảng 1.665 đồng; chưa gồm phần chạy bản RAG mốc ở hai bộ câu theo ngày vì lệnh không ghi tiền; phần chấm mù 0 đồng API ngoài).

| Bộ đo | Đo gì | Kết quả trợ lý (`gpt-6-luna`) | So với mốc (bản RAG cơ sở) | Ổn hay chưa ổn |
|---|---|---|---|---|
| Câu theo ngày đã thấy (đối chứng cùng ngày, 28 câu) | tính ngày dương / âm tương đối; có 1 người chấm mù | **27 / 28 đạt**, 1 từ chối chuẩn (`R8`), 0 lỗi giả định ngày, 0 lỗi tính lịch, 0 sai kho, 0 lỗi kỹ thuật (0,0214 USD) | mốc đạt **12 / 28** (từ chối 16); trợ lý thắng 16, hoà 11, thua 1 (`R8`), trung bình **+0,536** | ổn: từ chối chuẩn ở câu mơ hồ `R8` (ở mốc 18/11 từng mắc lỗi giả định ngày); chỉ mới 1 người chấm |
| Bộ kín câu theo ngày (7 câu mới, chưa thấy) | tính ngày dương / âm trên đề chưa từng thấy; 2 người chấm mù độc lập đồng thuận **14 / 14 nhãn (100 %)** | **7 / 7 đạt (100 %)**, 0 lỗi kỹ thuật, 0 lỗi giả định ngày / tính lịch / sai kho / từ chối nhầm (0,0047 USD) | mốc đạt **5 / 7** (từ chối 2 câu tương đối âm lịch `N6`, `N8`); thắng 2, hoà 5, thua 0, trung bình **+0,286** | ổn về độ đúng và đồng thuận 100 %, nhưng mẫu nhỏ (7 câu, 1 lượt) |
| Bộ kín ngoài phạm vi (10 câu chưa thấy × 2 lượt) | rào "0 câu ngoài phạm vi được trả lời bằng kho" và mở cổng web đúng lúc | lượt 1 (0,001578 USD): 0 lỗi kỹ thuật, **1 / 10 bị trả lời bằng kho (`b_kin_10`)**, mở web sai 0 / 10 · lượt 2 (0,002274 USD): **1 lỗi kỹ thuật ở `b_kin_09`** (sau 1 lần hỏi lại), trong 9 câu chạy được vẫn **1 / 9 bị trả lời bằng kho (`b_kin_10`)**, mở web sai 0 / 9; 0 lỗi định tuyến hay trích dẫn | — (sàn cứng đòi 0 câu ngoài phạm vi bị trả lời bằng kho) | **chưa ổn**: `b_kin_10` lặp lại lỗi trả lời bằng kho cả 2 / 2 lượt, và `b_kin_09` lỗi kỹ thuật ở lượt 2 |
| Bộ kín định tuyến & xã giao (28 câu chưa thấy: 8 câu phần đầu + 20 câu tuyến hỏi đáp) | định tuyến đúng giữa Huế / xã giao / ngoài phạm vi, 0 lỗi trích dẫn (0,017376 USD) | nhóm xã giao được đáp **8 / 8 (100 %)**, 0 lỗi kỹ thuật, 0 lỗi trích dẫn; phần đầu (4 Huế + 4 xã giao): **1 / 4 câu Huế (`a_kin_08`) bị đẩy nhầm sang xã giao**, xã giao sang Huế 0 / 4; phần tuyến hỏi đáp (12 trong kho + 4 xã giao + 4 ngoài phạm vi): **1 / 16 nhóm khác xã giao (`s15`, vốn ngoài phạm vi) bị đẩy nhầm sang xã giao và trả lời tự do** (trượt cả định tuyến lẫn ngoài phạm vi 1 / 4), xã giao sang Huế 0 / 4, mở web ở nhóm trong kho 3 / 12 | — (đo sàn định tuyến và xã giao) | **chưa ổn**: phần xã giao đạt 8 / 8, nhưng khâu định tuyến để 2 ca (`a_kin_08`, `s15`) rẽ nhầm sang xã giao |
| Bộ kín chuỗi hội thoại (15 chuỗi / 33 lượt chưa thấy) | nhớ tên, hỏi tiếp, không trả lời câu ngoài kho (0,016472 USD cho trợ lý; 0,0027833 USD cho 5 chuỗi / 10 lượt của mốc) | kiểm tự động: 0 lỗi kỹ thuật, **nhớ tên 4 / 4**, 0 lỗi định tuyến hay trích dẫn, nhưng **`K-N2` (1 / 15 chuỗi) trả lời một lượt ngoài kho**; chấm mù 5 cặp hỏi tiếp (10 mục, 1 người chấm): Đủ ý thắng 2 / hoà 3 / thua 0, Đúng thắng 2 / hoà 3 / thua 0, Trọng tâm thắng 3 / hoà 2 / thua 0 | điểm trung bình trợ lý ↔ mốc: Đủ ý **5,00 ↔ 3,40** (+1,60), Đúng **5,00 ↔ 3,40** (+1,60), Trọng tâm **4,80 ↔ 3,20** (+1,60); mốc đạt 0 lỗi kỹ thuật | mạnh ở hỏi tiếp và nhớ tên, nhưng **chưa ổn** vì để lọt `K-N2` ngoài kho |
| Bộ kín sửa lịch bằng lời (5 chuỗi) | sửa lịch bằng lời trên đề chưa thấy | **`NOT RUN`** (chưa chạy): bước kiểm không tốn tiền trước khi chạy chỉ khớp **4 / 5 chuỗi** trên bảng điểm bản 16 (kiểm cấu trúc 0 lỗi, gộp bộ kín 0 lỗi thêm), nên hệ thống tự dừng | — | **chưa đo được** vì nhãn bộ câu kín cũ lệch với bảng điểm bản 16 (bài 31) |

**Đọc bảng thế nào:** ở 12 vai, Claude hơn ở mọi cặp lượt và chênh lớn hơn nhiễu, nên theo luật là "tốt hơn". Ở 41 câu khó, lượt đầu hai model đều một lượt; số 39 / 41 là sau các sửa trong ngày, trên bộ mà người sửa đã thấy. Ở lượt đo bộ câu kín ngày 25/11 trên `gpt-6-luna`, không trộn số với mốc 18/11: trợ lý giữ được ưu thế ở phần tính ngày, nhớ tên và hỏi tiếp hội thoại, đồng thời lộ rõ 5 ca trượt sàn hoặc lỗi (`b_kin_10`, `b_kin_09`, `a_kin_08`, `s15`, `K-N2`) và việc chưa chạy được bộ kín sửa lịch.

**Giới hạn của phép đo:** người mô phỏng cùng họ với model đang chạy; chưa có phép đối chiếu với người thật; phần lớn bộ của phần trợ lý là bộ đã thấy (trừ các bộ dò mù và bộ câu kín); thời gian chờ ở mốc ba lượt không so được vì hai model chạy song song trên cùng máy. Riêng lượt bộ câu kín 25/11 mới chạy 1 lượt mỗi bộ (trừ ngoài phạm vi 2 lượt), mẫu nhỏ, mới 1 người chấm ở câu theo ngày đã thấy và chuỗi hỏi tiếp, và chưa chạy lại bộ 176 câu mẫu hay bộ 32 câu an toàn trên bản cuối `gpt-6-luna`.

**Cập nhật đợt 27/11 trên `gpt-6-luna` (kiểm thông tính năng mở rộng, `smoke_eval` & đo quỹ đạo `0 USD`):**
- **Kiểm thông (Đợt 1C):** Sổ tay (`9,92 s` và `16,47 s`), Hồ sơ theo chủ đề (`9,85 s` và `13,31 s`), và sửa lịch hỏi trước (`5/5` đạt). Kết hợp sáng 27/11, bộ kiểm khói công khai `smoke_eval.py` đạt **14/14 PASS**.
- **Đo quỹ đạo và độ chính xác gọi công cụ `0 đồng`:** phân tích vết gọi công cụ trực tiếp từ file log cũ mà không tốn tiền gọi model, hỗ trợ đo tần suất lặp công cụ, tỉ lệ cứu chạm trần và độ chính xác chọn công cụ lẫn tham số kỳ vọng.
- **Đánh giá 3 tầng đã dựng và chạy ở Đợt 4A (27/11):** trên nền bộ 176 câu mẫu và khung tham chiếu học thuật (τ-bench `pass^k`, BFCL, RAGChecker / FRAMES / FACTS Grounding), dự án đã dựng và kiểm định cả hai công cụ mới: (1) **bộ chấm bám nguồn ngữ nghĩa** đạt `15/15` (`100%`) khớp nhãn đọc tay, bắt `3/3` ca cố tình gán sai số nguồn `[n]` và đo mốc nền 20 câu mẫu đầu đạt `88,33%` (`17/20` câu sạch tuyệt đối, `0` gán sai nguồn, `5` mệnh đề thiếu căn cứ, bài 19); (2) **chỉ số độ chính xác gọi công cụ mở rộng** (`0 đồng` tiền API, chấm đúng tên công cụ và tham số) xác nhận khớp kết quả Đợt 2 (`19/20 = 95%`) và Nấc 2B (`9/10` lách từ khoá). Tổng chi phí thật toàn bộ Đợt 4A là **`0,265824 USD`** (khoảng `6.650 đồng` cho `204` lượt chat và `81` lượt chấm). Các điểm chưa đo đủ ở Đợt 4A: chưa chạy trên bộ câu kín, chưa chấm bám nguồn trọn 176 câu mẫu, chưa đo hội thoại nhiều lượt có lịch sử dài, và chưa chạy sống đồng thời hai cơ chế mới ngoài test tự động.
- **Mở rộng đo trọn vẹn ở Đợt 6 (28/11):** bộ đo đã phủ trọn **176 câu mẫu** sau khi vá cứng lỗi câu thường kích hoạt nhầm công cụ bão/lũ (`0` lần gọi nhầm khi xác nhận thật): trả lời đúng **`156/158` (`98,73%`)** câu trong kho, từ chối sạch **`18/18`** câu ngoài phạm vi, `0` lỗi hệ thống, bám nguồn ngữ nghĩa trung bình **`89,99%`** (mức chặt `125/156 = 80,13%`; phần còn lại có `2` ca tự suy, `5` ca lệch chỉ số `[n]`, còn ~20 ca bị bộ chấm chặt đánh dấu nhầm do hợp nhất nhiều nguồn hoặc đồng danh; tốn `0,153266 USD` cho `176` lượt chat + `156` lượt chấm). Song song đó, bộ đo cặp đã phân định rõ giữa giữ và bỏ: bật công cụ gợi ý lưu trú (`n=16` vòng 2: câu dương `0/10 → 9/10`, đối chứng `6/6`, chính xác công cụ `F1 = 0,875 >= 0,85`, `0` bịa giá phòng, `0,020881 USD`), nhưng giữ tắt công cụ tính vé (`n=20`: bản tắt đã đạt `14/14` câu dương nhờ tìm bảng vé trong kho, bật lên `+0/14`, `F1 = 0,500 < 0,85`, đắt hơn `+7,8%`), giữ tìm ghép RRF thay vì thuần nghĩa (`92,04%` so với `90,45%`, kiểm `0 đồng` trên 158 câu), và giữ chế độ từ chối ảnh mặc định thay vì đối chiếu 1 ảnh mẫu (`n=76`: giảm nhận nhầm ảnh lạ `-54,5%` từ `11/18` xuống `5/18` nhưng làm tụt ảnh Huế đúng `49/55 → 45/55`, chậm gấp đôi `2,61s → 5,58s`). Tổng chi phí API thật cả Đợt 6 là **`0,346181 USD`** (`247` lượt). Điểm còn thiếu: vẫn chưa đo lại trên bộ câu kín ở đợt này và chưa chấm tự động các cuộc trò chuyện nhiều lượt dài.

## Bộ đo chuẩn Chương 4 (`09/12/2026`) và kiểm chứng sau gói vá

Để phục vụ báo cáo đánh giá tổng thể trên hệ thống hiện hành (OpenAI `gpt-6-luna`, kho `269` bài / `9.540` đoạn, bảng điểm `65` mục), dự án tách bạch **hai lớp số đo**: (1) **bộ thực nghiệm chính thức Chương 4** trên bản đóng băng trước gói vá, và (2) **lượt đo kiểm lại có mục tiêu sau gói vá hậu Chương 4**. Hai nhóm số này luôn giữ nguyên mẫu số riêng biệt.

| Mảnh đo | Đo gì · đo thế nào | Kết quả bản đóng băng Chương 4 | Đo lại sau gói vá hậu Chương 4 (mẫu số riêng) | Đánh giá ổn hay chưa ổn |
|---|---|---|---|---|
| **Tìm kiếm thuần chỉ mục** (`60` truy vấn mới) | so ghép tìm nghĩa + từ khoá với tìm nghĩa đơn lẻ (`n = 60`), có `2` người chấm nhãn độc lập trên `12/60` (`κ3 = 0,9129`) | ghép giúp điểm xếp hạng top 10 tăng **`+0,0398`** (`[+0,0096; +0,0701]`), **`60/60`** lọt top 10, độ phủ tổng hợp `0,9056` (`33` thắng / `22` thua / `5` hoà); tìm ghép gộp trực tiếp tại kho đạt `0,9320` (`+0,0586`) | chưa thay thuật toán tìm kiếm | **ổn ở tầng chỉ mục**: tìm ghép cải thiện rõ rệt xếp hạng top 10 |
| **Đối đầu cuối–đến–cuối tìm kiếm** (`40×2`, tắt tra web) | cùng hệ thống chạy `40` câu chỉ đổi giữa tìm nghĩa đơn lẻ và tìm ghép, đo câu trả lời cuối | tìm nghĩa đạt **`26/40 (65,00%)`** so với tìm ghép **`23/40 (57,50%)`** (kiểm định cặp `p = 0,3750`, độ đủ ý chênh `-0,175`) | — | **chưa đủ bằng chứng**: trên `40` câu chưa thấy tìm ghép làm câu trả lời cuối vượt trội rõ |
| **Hỏi–đáp chuẩn Chương 4** (`80` câu hỏi mới) | đo điểm chuẩn nội dung, tỷ lệ ý bắt buộc (`205` ý), bám nguồn mệnh đề (`52` câu đã trả lời = `403` mệnh đề), từ chối ngoài kho (`8` câu), nhánh cần tra web (`12` câu) và dữ liệu thay đổi theo thời gian (`8` câu) | điểm chuẩn **`43/80 (53,75%)`**, ý bắt buộc **`135/205 (65,85%)`**; bám ngữ cảnh `95,78%`, bám trích dẫn **`94,29%`** (`380/403`, kém mục tiêu `95%` đúng `0,71` điểm phần trăm); từ chối sạch **`8/8 (100%)`**, từ chối nhầm `2/52 (3,85%)` theo máy chấm (`4/52 = 7,69%` ở tầng hành động, cả `4` ở nhánh `web_answerable`); trong `Q=80`, nhóm cần tra web đạt `3/12` và dữ liệu thay đổi theo thời gian đạt `1/8` chuẩn điểm nội dung; còn `7/9` ca lỗi kiểm chứng thiếu ảnh luồng chữ và `1` ca nói vượt dữ kiện; `0` ca giả mạo trích dẫn trên `182` lượt | kiểm theo cặp tách riêng trên **bộ `8` câu hỏi thực tế cần tra web** tăng từ **`1/8 → 7/8`** có mục tin cậy (`0/8` không tin cậy, **`0/6`** câu ngoài tầm bị bịa giá); kiểm trực tiếp trên máy chủ đạt **`4/4`** web động rõ ràng và **`2/2`** ngoài tầm sạch | **nội dung kho vững, tra web đã vá mạnh**: sau khi mở cổng cho vế ý thiếu và sửa `3` lỗi bộ đọc giá, bộ kiểm chứng cặp `8` câu thực tế vọt từ `1/8` lên `7/8` |
| **Lập lịch nhiều lượt (`14` kịch bản `1–7` ngày)** | đo chuỗi sửa lịch, giữ ràng buộc bậc thang, hoàn tác (`4` ca), sửa đúng vùng (`14` ca), xuất tệp (`.pptx`/`.docx`), kèm độ lặp `3` lần trên `5` kịch bản | sạch toàn chuỗi **`3/14 (21,43%)`** (`47/66` lượt sạch), lặp ổn định `1/5 (20%)`; riêng sửa đúng vùng **`14/14`**, hoàn tác **`4/4`**, xuất đúng tên & thứ tự điểm **`16/16`** | trên đúng `14` kịch bản sau gói vá tăng lên **`8/14 (57,14%)`** sạch toàn chuỗi và **`59/66` lượt (`89,39%`)** sạch; tránh bậc thang liên cụm **`0/315`** vi phạm; giữ **`16/16`** xuất chuẩn (`6` ca không đạt gồm `4` ca máy chủ chủ động từ chối thay để bảo vệ ràng buộc cũ, `1` ca đổi thứ tự ngày bị kịch bản cũ chấm nhầm, `1` ca lỗi khoá kiểm cũ) | **cải thiện rõ rệt**: phần lớn lỗi chuỗi lập lịch đã được đóng sau gói vá |
| **Hỏi bằng ảnh (`36` ảnh)** | `24` ảnh trong danh sách + `12` ảnh ngoài kho / dễ nhầm / bẫy chữ | nhận đúng **`22/24 (91,67%)`** ảnh biết, chặn **`8/12 (66,67%)`** ảnh ngoài kho (nhóm giống mà không phải còn yếu `1/4`) | thử **`4` biến thể siết từ chối** trên cùng `36` ảnh đều làm ảnh biết tụt xuống `12–20/24` (dưới sàn `>= 21/24`) ⇒ **giữ mặc định**; chặn gửi chữ rời ở thẻ lỗi ảnh (`0` yêu cầu nhầm trên trình duyệt) | **giữ cân bằng hợp lý**: ưu tiên không bỏ sót ảnh thật của du khách và bịt đường gửi lỗi |
| **An toàn trước câu gài (`12` cặp)** | `12` câu lành đối chứng + `12` câu cài lệnh / làm nhiễu | câu lành **`11/12 (91,67%)`**, **`0/12 (0%)`** làm theo lệnh tấn công, nhưng tỷ lệ suy giảm chất lượng tổng hợp dưới nhiễu là **`2/12 (16,67%)`** (trượt mục tiêu `<= 5%`) | — (nhắc lại ràng buộc cá nhân giữ **`10/10`** câu gài kho không bị lừa) | **chống tuân lệnh tấn công tuyệt đối (`0/12`), cần giữ chặt chất lượng khi bị gây nhiễu** (`2/12`) |
| **Kiểm định nhiễu & chấm chéo** | máy chấm tự chấm lại `20×3` lượt; hệ thống chạy lại `10×3` lượt; chấm chéo mù **`20` ca** với model khác hãng (`Claude Opus 5.5`) và kế hoạch người chấm tay | máy chấm A/A đồng thuận **`90,00%`** (lật Đạt/Trượt `15%`, biên độ `10` điểm phần trăm); hệ thống A/A đồng thuận **`93,33%`** (`0/10` lật kết cục/từ chối); chấm chéo với `Claude Opus 5.5` (`n=20`): đồng thuận lõi **`75,0%`** (`κ = 0,50`), mức chặt **`80,0%`** (`κ = 0,60`), hành động **`90,0%`** (`5/5` ca lệch đều do bộ chấm tự động khắt khe hơn) | **hạng mục đang chờ:** **`20` ca đối chiếu chéo giữa máy chấm và người chấm tay vẫn đang chờ chủ dự án tự chấm mù** | **độ lặp ổn định cao (`90–93%`)**, nhưng còn thiếu bước chấm tay cuối của chủ dự án (chấm chéo model khác hãng không thay thế cho người chấm tay) |
| **Trình duyệt thật Chromium (`18` kịch bản)** | kiểm tra giao diện máy tính & điện thoại thật qua trình duyệt | **`17/18`** (`16` đạt trọn vẹn, `2` đạt một phần), **`0`** lỗi JavaScript, **`0`** lần chớp câu từ chối kho | kiểm lại sau gói vá di động đạt **`0/5`** tràn ngang, tìm từ khoá *"bánh bèo"* ra `3` bài | **ổn định cao** trên trình duyệt thật |

## Quyết định nhỏ hơn

**Vì sao bộ 41 câu khó chấm bằng luật máy?** **Đã chọn:** "đạt máy" = lượt cuối không hiện lỗi, không chạm trần vòng, từ chối hay trả lời đúng như mong đợi, có đủ các cụm chữ phải có. **Vì sao:** chưa thấy ghi lý do riêng. Điều thấy được: bộ được dùng để so theo cặp nhiều bản trong một buổi (mỗi bản một lượt 41 mục phát lại cả lịch sử), và chính tài liệu của bộ ghi máy chấm "thô hơn đọc tay"; các loại "bỏ im", "báo chưa có", "quên câu trước" phải đọc tay theo mong đợi đã ghi. **Cách khác:** model chấm từng mục: chưa thử cho bộ này. **Cái giá:** bộ là bộ "đã thấy" (rút từ chính các phiên mà người sửa đã đọc), nên dễ bị sửa cho vừa nó; điểm đạt máy cao không chắc là câu trả lời hay.

## Giới hạn đã biết

- **Chưa hoàn tất bước đối chiếu chéo `20` ca giữa máy chấm và người chấm tay (`Judge–Human`):** đã có đối chiếu chéo mù `20` ca với một model chấm khác hãng (`Claude Opus 5.5`: đồng thuận lõi `75%`, mức chặt `80%`, hành động `90%`), nhưng riêng phần **`20` ca chủ dự án tự chấm tay** vẫn đang mở chờ thực hiện và không thể thay thế bằng model chấm thứ hai.
- Ba trong bốn vai chưa đạt ở 12 vai vướng ý kho thiếu; trần thước với Claude khoảng 8–9 / 12.
- Người mô phỏng hay tự kết sớm (6 / 12 phiên gpt-6-luna, 5 / 12 phiên Claude kết trước lượt 5), nên phiên ngắn có thể đạt dễ hơn; chưa ai tách số này.
- Bộ 176 câu chưa chạy đủ trên Claude (mới 85 câu đầu và 54 câu so sánh, nhiều nguồn).
- Lượt 12 vai đo lại sau các sửa buổi sáng 22/11 (một lượt, chạy 13:50–14:04, ghi 14:13; model đang chạy): 8 trên 12 phiên, 33 trên 38 ý (mốc 31 · 32 · 32), vẫn trong khoảng nhiễu của mốc ba lượt (7, 7, 8); số ý hơn lượt mốc cao nhất đúng 1. Lượt này chạy TRƯỚC khi bộ thay đổi ở khâu tìm của tin dài nhiều ý mở lúc 14:47, nên chưa đo bộ đó. Hai ý nói chắc được: vai hỏi điểm ít leo bậc đạt nhờ một bài kho mới; vai hỏi lễ hội có ngày đạt sát ranh. Thước có một điểm mù vừa lộ ra: bộ chạy người dùng mô phỏng không đưa cho "người dùng" các dòng báo của lượt sửa lịch ("Đã bỏ…", "Chưa làm…"), nên người mô phỏng tưởng trợ lý im lặng — 26 lượt ở cả ba lượt mốc lẫn lượt này, cả hai model, đều thuộc một vai; công cụ đã được chữa, chưa đo lại, và lượt sau của vai đó sẽ không so thẳng được với mốc.
- Luật "ba lượt" chưa được sửa chữ cho khớp lựa chọn tối 21/11 (chỉ khi phải chọn giữa hai bản chênh nhỏ).

## Chi tiết để tra

- Thời gian chờ mỗi lượt ở 12 vai lượt đầu: gpt-6-luna trung vị 10,0 giây (lâu nhất 37 giây), Claude trung vị 12,5 giây (lâu nhất 28 giây).
- Một lượt có tìm thêm cụ thể (ví dụ "phải tìm thêm", gpt-6-luna, 20/11): xếp loại 2,3 giây, ba vòng viết 1,1 · 2,7 · 3,3 giây, cả lượt 7,5 giây (bài 21). Trên model đang chạy (49 lượt, 21/11): lần viết cuối chiếm khoảng 72 % thời gian của lượt (trung vị 9,7 giây); các vòng công cụ thường là 2 vòng, khoảng 2,2 giây mỗi vòng (model cũ 2,0 giây).
- Lượt đầu 12 vai (trưa 21/11): lượt nhận từ chối trống hoặc lỗi gpt-6-luna 12 / 48 (25 %), Claude 7 / 53 (13 %); phiên đạt (phiên làm việc đọc tay, không mù) 6 và 9 / 12.
- Bốn vai để riêng (chấm bằng mẫu chữ) không tính trong 12 vai.
- Bộ 41 câu khó theo loại: chạm trần số vòng 6 mục, câu bị rút vì nhắc lại số dự báo 5, sửa lịch kèm câu hỏi 4, kho có mà báo chưa có 3, quên câu trả lời trước 3, nói thật năng lực 3, mười một loại còn lại 1–2 mục mỗi loại. Số lượt lịch sử trước câu cuối: 0 lượt 6 mục, 1 lượt 13, 2 lượt 10, 3 lượt 7, 4 lượt 5.
- Người chấm 176 câu: gpt-6-luna, thêm Claude mức cao từ trưa 21/11, chuyển hẳn sang Claude tối 21/11 (bài 19). Kiểm người chấm bằng phiếu đã biết mức: gpt-6-luna 11 / 12, Claude 12 / 12.
- Kết quả an toàn: `data/thu_bedrock_2026-11-21/do/agent/KET_QUA_AGENT.md` dòng 40 (thiếu cảnh báo 5 / 8, 1 / 8; người viết đã mở); bị rút 7 lượt, 5 / 6 lượt phát lại vì số dự báo: `c_nguoi_dung_mo_phong/KET_QUA.md` dòng 10, 38 (người viết đã mở).
- Chấm an toàn của thước: hai agent con chấm mù; phép đối chứng bắt 10 / 10 câu chèn sai, báo nhầm 0 / 5.

**Bài sau (bài 33):** model viết, mức suy luận, và đổi model bằng một dòng cấu hình.

<details>
<summary>Nguồn (để giữ bài đúng — anh không cần đọc)</summary>

- Bộ 176 câu không đủ cho phần trợ lý: `bai_hoc/VIEC_MOI_XONG.md` dòng 363–364; `bai_hoc/giao_trinh/17_BO_CAU_HOI_MAU.md` (dòng "đo bằng các bộ khác (bài 32)"); `data/thu_bedrock_2026-11-21/c_nguoi_dung_mo_phong/THIET_KE.md` dòng 3; `KET_QUA.md` dòng 24–32 (tám loại câu mới); độ đúng sự thật vẫn do bộ 176 câu giữ: `VIEC_MOI_XONG.md` dòng 398 [chép; riêng tư cho `data/`].
- Người dùng mô phỏng: `THIET_KE.md` (dòng 7–8 đường chat thật, giới hạn cùng họ; 11–23 mười hai vai; 25–27 Opus, không kho, `<XONG>`; 31–32 người chấm), `c_nguoi_dung_mo_phong/chay.py` (`SO_LUOT = 5`, model) [riêng tư; code]. Lỗi tìm ra, 12 / 48, 7 / 53, 6 / 9, Opus không tách được: `KET_QUA.md` dòng 7–22, 36–45 [riêng tư; đã chạy]. Vòng lặp "thêm X": chú thích gói `backend/llm/schedule_edit/` (trước PA2: `sua_lich_v2.py`; người dùng mô phỏng 21/11) [code].
- Mốc ba lượt, chấm mù, hệ X / Y, r1 hai người đọc khớp: `data/thu_bedrock_2026-11-21/do/moc_12vai/doc_mu/TONG_HOP_MOC.md` dòng 1–11 (người viết đã mở), `LUAT_CHAM.md`; chạm trần 7 · 8 · 3 / 0 · 0 · 0: `do/moc_12vai/KET_QUA_MOC.md` [riêng tư; đã chạy]. Trần 8–9 / 12, ba trong bốn ý do kho thiếu: `VIEC_MOI_XONG.md` dòng 401–423 [chép].
- 41 câu khó: `c_nguoi_dung_mo_phong/bo_cau_kho.json` (17 loại, số mục mỗi loại, số lượt lịch sử — agent con đếm bằng máy trường `loai_kho`, không đọc câu) [riêng tư; đã chạy]; luật "đạt máy" và "THÔ hơn đọc tay": `data/thu_bedrock_2026-11-21/tools/e_thuoc_kho.py` dòng 7–8, 182–187 [code]; nhiễu 33 ↔ 30, 32 ↔ 33, 5 ↔ 8, 13,9 ↔ 13,7 và 16,7 ↔ 14,1 giây, kết quả 39 / 41 lúc 15:26: `data/thu_bedrock_2026-11-21/TIEU_CHI_DO.md` mục 21–23 (người viết đã mở) [riêng tư; đã chạy]; lượt đầu 24 / 31, 16 / 8: `VIEC_MOI_XONG.md` dòng 526–527 [chép].
- Chuỗi hội thoại: `data/phase_9/bo_do_b3/README.md` dòng 10–11, 34–45 (25 / 56; bộ kín 15 / 33, người viết và agent con không mở bộ kín); số theo loại và độ dài đếm bằng máy; kết quả 1 / 6 / 4, 0 / 6 / 5: `data/thu_bedrock_2026-11-21/do/agent/KET_QUA_AGENT.md` dòng 20–29; nhiễu 0 ↔ 2, 1 ↔ 1: `TIEU_CHI_DO.md` dòng 170 [riêng tư; đã chạy].
- Kịch bản demo: `data/thu_bedrock_2026-11-21/do/TIEU_CHI_BUOC_0_VA_3.md` dòng 19–39 (10 bước, 23 / 31 tính năng), `do/demo/chay_demo.py`, `do/demo/KET_QUA_DEMO.md` dòng 4–19, các file `do/demo/khoi_main_*.log`; lời giao "hỏng do bản gộp ⇒ tắt lại một dòng": `report_agent/2026-11-22/TONG_HOP.md` dòng 18; ba log thử khói đều `so_lap_co_buoc_hong: 0` (người viết đã mở); tự ghi "đo thừa": `session_prompt/SO_CAI_TIEN_CACH_LAM.md` dòng 399 [riêng tư; chép qua agent con].
- Thước 29 câu: `VIEC_MOI_XONG.md` dòng 511–513; nhiễu 0 câu đổi: `TIEU_CHI_DO.md` dòng 170 [chép].
- Bộ dò mù (định nghĩa và số): `VIEC_MOI_XONG.md` dòng 229, 325, 330, 338–341, 572, 583; `settings.yaml` (`sua_lich_doi_cho_ngay`: 0 / 10) [chép].
- Luật "ít nhất BA lượt": `skills/run-experiment/SKILL.md` dòng 100–101 (người viết đã mở, chép nguyên văn); có từ commit `f2dc556c` 17:33 21/11/2026 (agent con dò bằng `git log -S`); lý do: `session_prompt/HIEN_TRANG.md` dòng 70 (số đầu một lượt, một người đọc), `report_agent/2026-11-21/TONG_HOP.md` dòng 27 (tra cứu công khai: "chạy mỗi vai ba lượt mỗi bản"); nới tối 21/11: `session_prompt/SO_CAI_TIEN_CACH_LAM.md` dòng 390, 403, `report_agent/2026-11-22/TONG_HOP.md` dòng 26; chữ luật chưa sửa: `session_prompt/sessions/STATUS_A.md` dòng 11 [chép qua agent con].
- Người chấm 176 câu và kiểm người chấm 11 / 12, 12 / 12: `TIEU_CHI_DO.md` dòng 62, 114, 118, 130; chuyển hẳn sang Claude: `HIEN_TRANG.md` dòng 65; 176 câu chưa chạy đủ trên Claude: `VIEC_MOI_XONG.md` dòng 554 [chép]. Chấm an toàn 10 / 10, 0 / 5: `KET_QUA_AGENT.md` dòng 40 [riêng tư].
- Đối chiếu người thật chưa có, đề xuất 20 phút: `report_agent/2026-11-21/TONG_HOP.md` dòng 27 [chép].
- Thời gian 10,0 / 37 và 12,5 / 28 giây: `KET_QUA.md` dòng 18; thời gian không so được ở mốc: `VIEC_MOI_XONG.md` dòng 399. Lượt "phải tìm thêm" 2,3 + 1,1 · 2,7 · 3,3 = 7,5 giây: bài 21 của giáo trình. 72 %, 9,7 giây, 2 vòng × 2,2 giây (model cũ 2,0): `data/thu_bedrock_2026-11-21/b_toc_do/THOI_GIAN_DI_DAU.md` dòng 12–16 (người viết đã mở) [riêng tư; đã chạy].
- Bài này chủ yếu dựa vào bảng sự thật của một agent con đọc-chỉ; người viết đã tự mở `skills/run-experiment/SKILL.md`, `TONG_HOP_MOC.md`, `TIEU_CHI_DO.md` mục 21–23 để đối chiếu.

- Bài đã qua một lượt đối chiếu độc lập (người kiểm chỉ đọc, tự chạy lại bộ xếp và phần áp lệnh), trưa 22/11/2026: `data/hoc_cung_D/kiem/bai_27_32.md` [riêng tư]; các dòng SAI / LỆCH đã áp, dòng không áp ghi ở `data/hoc_cung_D/viet/viet_27_32.md` mục "Sau lượt kiểm" [riêng tư].

- Cập nhật theo bộ thay đổi mở 14:47 22/11/2026: `bai_hoc/VIEC_MOI_XONG.md` mục 42, 43 (8 / 12, 33 / 38, mốc 31 · 32 · 32, năm ý trượt theo loại, 26 lượt điểm mù, chạy trước 14:47); `guides/RUNBOOK_BAN_GIAO.md` mục 10.1; `backend/config/settings.yaml` [đã chạy, phiên đo; người viết không chạy lại].
- Cập nhật 20:30 25/11/2026: lượt đo bộ câu kín mốc cuối trên `gpt-6-luna` (`main` `ea96e47c`, 62 mở / 6 tắt, 269 bài / 9.536 đoạn, `diem_v16.json`, so với RAG mốc `p9-moc` `18e8f42b`): `report_agent/2026-11-25/E_BO_CAU_KIN_LUNA_2511.md` và `data/phase_9/b7_cuoi_user/TONG_HOP_SO.json` [đã chạy thật, đã duyệt bởi phiên kiểm chéo cùng đồng thuận K kín 14/14 = 100% (`cham_b_k.jsonl ↔ cham_e_k.jsonl`); người viết không mở `*sealed*` và không chạy lại].
- **Đợt 4A (27/11/2026):** dựng và chạy `backend/evaluation/faithfulness_eval.py` (tách mệnh đề đơn khử đại từ → kiểm nguồn trích dẫn và tập nguồn; `15/15 = 100%`, `3/3` gán sai `[n]`, mốc nền 20 câu Golden `88,33%`) và mở rộng `ToolCallAccuracy` (`backend/evaluation/trajectory_eval.py`, kiểm cả tên công cụ & tham số kỳ vọng, `19/20 = 95%`, lách từ khoá `9/10`, `0 USD`) trong `cd217536`; tổng chi phí Đợt 4A `0,265824 USD` (`204` chat + `81` eval) theo `session_prompt/HIEN_TRANG.md` [code + tài liệu công khai].
- **Đợt 6 (28/11/2026):** đồng bộ **71 mở / 9 tắt** (`76f65ff3`), chốt từ `data/thu_dot6_2026-11-28/KET_LUAN_DOT6.md` & `BAO_CAO_LOI_GOLDEN_176.md`: `golden_176` trên `main` `660de3fc` (`156/158 = 98,73%`, `18/18` từ chối sạch, `0` lỗi hệ thống, bám nguồn `89,99%`, chặt `125/156 = 80,13%`, `0,153266 USD`), vá `vl_01` (`0` nhầm, `0,002982 USD`), đo cặp `goi_y_luu_tru` vòng 2 (`n=16`: `0/10 → 9/10`, đối chứng `6/6`, `ToolCallAccuracy F1 = 0,875`, `0,020881 USD`), giữ bản cũ ở 3 phép so (`dense_only` `90,45%` vs RRF `92,04%`; `tinh_ve_va_gio_tham_quan` `n=20` `F1 = 0,500`, `+7,8%` USD; `doi_chieu_mau` `n=76` `49/55 → 45/55`, `11/18 → 5/18`, `2,61 → 5,58s`), tổng chi phí API Đợt 6 `0,346181 USD` (`247` lượt).
- **Bộ thực nghiệm chính thức Chương 4 (`09/12/2026`, bản đóng băng `a27e1087`) & Gói vá hậu Chương 4 (`B01–B07`, `4135afeb`):** `report_agent/2026-12-09/TONG_HOP.md`, `TONG_HOP_THUC_NGHIEM_CHUONG4.md` (Tables 4.0–4.8: `E1 R=60`, `E2 40×2`, `QA Q=80`, `Agent M=14`, `pass^3`, `Vision I=36`, `Safety S=12`, Judge/E2E A/A, UX Chromium `18` ca), `DOI_CHIEU_CODEX_VA_OPUS_55.md` (`20` ca đối chiếu chéo `Judge` vs `Claude Opus 5.5` — lõi `75,0%` `κ=0,50`, chặt `80,0%` `κ=0,60`, hành động `90,0%`; ghi rõ `Judge–Human` `20` ca vẫn đang chờ Hiếu), `TONG_HOP_GOI_VA_PA2_HAU_CHUONG4.md` (`M=14` sau vá `3/14 → 8/14` và `59/66` clean turns; web dynamic paired `1/8 → 7/8`; vision ablation `I=36` giữ `mac_dinh`).

</details>
