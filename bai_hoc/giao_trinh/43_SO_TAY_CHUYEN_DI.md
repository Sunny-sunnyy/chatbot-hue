# Bài 43 — Sổ tay cho chuyến đi: chương trình dựng khung và chép dữ kiện, model chỉ viết các ý ngắn

*Cập nhật 10:34, ngày 10/12/2026 · khớp hệ thống hiện hành (**`75` tính năng mở, `10` tắt**, kho `269` bài / **`9.540` đoạn**, **bảng điểm `65` mục (bản 17)**; OpenAI `gpt-6-luna`; bộ nhớ JSON `0 USD` trên máy chủ khi phát lại cùng phiên bản lịch, xuất Word `.docx` miễn phí hiển thị **tên khu vực lưu trú tiếng Việt sạch mã thô (`0` mã thô trên `16/16` tệp xuất sau bản vá `09/12`)**, giao diện tờ giấy đọc sáng; Sổ tay giữ mở khi Hồ sơ theo chủ đề đã tắt từ `08/12/2026`).*

**Bài trước đã biết:** xếp lịch, quán, ảnh (bài 27–30); sửa lịch (bài 31); thẻ nơi (bài 23); việc phải đúng do chương trình làm (bài 24); kiểm nguồn (bài 16).
**Bài này thêm:** trang "Sổ tay cho chuyến đi" trên **tờ giấy đọc sáng**: người dùng thấy gì, việc của chương trình, việc của model, **bộ nhớ JSON trên máy chủ (`0 USD`, không trừ lượt khi phát lại)**, xuất **Word `.docx` (`0 USD`)**, và cách xử lý khi thiếu dữ kiện hoặc mục lỗi.

## Ý chính

- Dưới thẻ lịch có nút **"Sổ tay cho chuyến đi"**. Bấm là mở trang dựng từ **lịch đang lưu** của cuộc trò chuyện trên nền **tờ giấy đọc sáng**: mỗi điểm một mục có ảnh, mỗi ngày một mục ăn uống, cuối cùng là "Trước khi đi". Sổ tay xong thì có nút **Tải Word (`.docx`)** miễn phí (`0 USD`) và nút **Về lịch** (đã bỏ `In / Lưu PDF` và bỏ nút `Dựng lại` khi xong).
- **Chương trình làm gần hết:** dàn ý lấy từ lịch đang lưu; dòng địa chỉ, giờ mở cửa, giá vé chép nguyên từ bài kho có nhãn và bảng vé lẻ; quán ăn lấy y nguyên từ thẻ lịch; phần **Nơi ở gợi ý trong lịch** khi xuất Word (`.docx`) ánh xạ **tên khu vực lưu trú sang tiếng Việt sạch mã thô** (`0` mã thô trên `16/16` tệp xuất sau bản vá `09/12`); chọn đoạn kho đưa cho model; và tự đặt ô thiếu với nhãn **"Mục chưa ghi được:"**. **Model chỉ viết danh sách ngắn** (`< 26` từ mỗi ý): "Nên xem" (tối đa 4 ý) và "Lưu ý" (tối đa 3 ý, trừ ý dẫn đoạn cảnh báo) cho mỗi điểm, cùng phần "Đi lại" (tối đa 4 ý). Lịch *n* điểm gọi model *n* + 1 lần, chạy tối đa 4 mục cùng lúc.
- **Model nhận bằng chứng hẹp của đúng bài:** mỗi điểm lấy tối đa 8 đoạn của bài về điểm đó (tối đa 4 theo lần tìm, 2 đoạn lời dặn, còn lại theo từ khoá), cộng thêm tối đa 1 đoạn cảnh báo an toàn nếu bài có. Bộ lọc sau khi model viết chỉ kiểm hình thức (số nguồn hợp lệ, độ dài `< 200` ký tự, gỡ vế giờ – giá); bài có đoạn cảnh báo mà mục không có ý cảnh báo thì chương trình tự chèn một dòng trỏ.
- **Bộ nhớ JSON trên máy chủ (`0 USD`, không trừ lượt):** khi sổ tay dựng trọn vẹn không có mục lỗi, máy chủ lưu kết quả JSON theo cuộc trò chuyện và mã phiên bản lịch (`rev`). Tải lại trang (F5) trong cùng phiên còn giữ lịch hoặc mở lại đúng phiên bản lịch đó sẽ **phát lại ngay ở mức `0 USD` và không trừ lượt dùng**. Khi lịch thay đổi sang phiên bản mới, trang báo nút **"Cập nhật theo lịch mới"**.
- **Mở sẵn ở cả máy phát triển lẫn gói đóng gói triển khai:** nhờ đã có bộ nhớ máy chủ phát lại `0 USD`, trọng số giới hạn lượt (`10`), khoá `2` lượt xuất file song song và giới hạn lượt tải file trong ngày.

## Từ dùng trong bài

| Tên trong bài | Tên gốc | Nghĩa |
|---|---|---|
| sổ tay | **trip handbook** | trang tổng hợp từ một lịch trình trên nền tờ giấy đọc sáng, đọc hoặc tải Word trước chuyến đi |
| dàn ý | **outline** | danh sách các mục theo thứ tự ngày/buổi lấy thẳng từ lịch đang lưu |
| ô thiếu | — | khối nhãn **"Mục chưa ghi được:"** hiện khi không có dòng nhãn giờ/vé hoặc model không còn ý hợp lệ |
| bộ nhớ sổ tay | **handbook JSON cache** | bản JSON lưu trong máy chủ theo cuộc trò chuyện và phiên bản lịch để phát lại `0 USD` và xuất `.docx` |
| khuôn đầu ra | **structured output** | định dạng JSON ép model trả đúng danh sách ý kèm số hiệu nguồn |

## Người dùng bấm nút, các mục hiện dần trên tờ giấy đọc sáng

Nút **"Sổ tay cho chuyến đi"** nằm dưới mọi thẻ lịch đã xếp xong (ở trang Lên kế hoạch, trang Trợ lý Huế và khung Trợ lý nổi; thẻ lịch mẫu in sẵn không có nút này). Khi bấm, trang gửi yêu cầu kèm cookie cuộc trò chuyện và mã phiên bản lịch hiện hành (`rev`): máy chủ lấy lịch đang lưu trong RAM, kiểm tra xem phiên bản lịch có khớp không (nếu bấm từ thẻ lịch cũ hơn phiên bản mới nhất thì báo lỗi phiên bản cũ), rồi trả kết quả qua luồng gửi dần (bài 35).

Mục chưa xong hiện khung chờ; thanh tiến độ ghi `"Đang viết — xong x / y mục"`. Khi hoàn tất:
- Thanh nút phía trên chỉ còn **"Tải Word (`.docx`)"** (dựng file Word trực tiếp từ bộ nhớ JSON của máy chủ ở mức `0 USD`, dùng chung khoá tối đa `2` lượt xuất song song) và **"Về lịch"**. Nút `In / Lưu PDF` và nút `Dựng lại` khi đã viết xong đều đã được bỏ để giao diện gọn, tránh gọi model lại gây tốn tiền ngoài ý muốn.
- Nếu kết nối đứt hoặc có mục lỗi, giao diện hiện nút **"Thử lại"** để gọi lại; nếu lịch được chỉnh sửa sau khi đã dựng sổ tay, biểu ngữ ở đầu trang hiện nút **"Cập nhật theo lịch mới"**.
- Nội dung nằm trên **tờ giấy đọc sáng** có mục lục theo ngày ở cột trái (điện thoại có thanh nút nhảy nhanh theo ngày), không có số nguồn chen giữa câu chữ.

## Chương trình chép, model viết ý ngắn từ các đoạn của đúng bài

```mermaid
flowchart LR
  L["Lịch đang lưu + rev"] --> C1{"Đã có bộ nhớ JSON?"}
  C1 -->|"Có (0 USD, không trừ lượt)"| R["Phát lại SSE ngay & cho tải .docx"]
  C1 -->|"Chưa"| D["Dàn ý + Chép địa chỉ, giờ, giá, quán"]
  D --> T["≤ 8 đoạn của đúng bài + 1 đoạn cảnh báo"]
  T --> M["Model gpt-6-luna viết ý ngắn (< 26 từ)"]
  M --> K["Lọc hình thức, dòng trỏ, lưu JSON"]
```

1. **Dàn ý và dữ kiện chép nguyên:** mỗi điểm trong lịch thành một mục theo thứ tự ngày và buổi; ngày có quán thì thêm `"Ăn uống ngày n"` (chép thẳng các quán đã gợi ý, không gọi model); cuối cùng là mục `"Trước khi đi"`. Địa chỉ, giờ mở cửa (lấy dòng bắt đầu bằng nhãn) và giá vé (lấy từ bảng vé lẻ cho nhóm di tích) đều do chương trình chép nguyên.
2. **Đoạn bằng chứng gửi model:** với từng điểm, chương trình tìm và đọc các đoạn **của chính bài về điểm đó**: tối đa `4` đoạn theo thứ hạng tìm kiếm, `2` đoạn thuộc nhóm lời dặn, phần còn lại theo từ khoá giới thiệu/trải nghiệm — tổng tối đa `8` đoạn, cộng thêm ngoài trần tối đa `1` đoạn cảnh báo an toàn (nhận diện qua 6 nhóm dấu hiệu mưa lũ, sạt lở, sóng lớn, cấm tắm, trơn trượt…). Model **không** thấy lịch trình, số người đi hay mục khác.
3. **Lời gọi model và tối ưu `gpt-6-luna`:** mỗi mục là một lời gọi cấu trúc cứng với mức suy luận thấp (`low`), hạn giờ `45 giây`, tối đa `4` mục song song. Lời dặn chuẩn `GPT-6` yêu cầu mỗi ý ngắn gọn dưới `26` từ, không viết lại giờ mở cửa/giá vé/địa chỉ, không viết các câu phủ định rỗng kiểu *"miễn phí vé"* hay *"không niêm yết giờ"*, và bắt buộc giữ cảnh báo an toàn vào mục `"Lưu ý"`. Riêng phần `"Đi lại"` trong mục cuối tìm bằng câu hỏi cố định trên toàn kho.

## Sau khi model viết, bộ lọc hình thức và dòng trỏ an toàn

Mỗi ý model trả đi qua bộ lọc thứ tự:
- Bỏ ý không dẫn nguồn hợp lệ (số nguồn lạ bị gỡ); bỏ ý dài quá `200` ký tự.
- Riêng ở mục điểm, gỡ vế câu nói về giờ mở cửa hoặc giá vé theo bộ mẫu chữ; phần chữ còn lại quá ngắn (`< 25` ký tự) thì bỏ cả ý.
- Giữ tối đa `4` ý `"Nên xem"`, `3` ý `"Lưu ý"` (trừ ý cảnh báo an toàn không bị trần này cắt) và `4` ý `"Đi lại"`.
- Nếu danh sách trống hoặc thiếu dòng nhãn giờ/giá ở di tích, chương trình tạo khối **`"Mục chưa ghi được:"`** (kèm liên kết tới bài viết về nơi đó hoặc gợi ý hỏi Trợ lý).
- Nếu bài có đoạn cảnh báo an toàn nhưng kết quả lọc không còn ý cảnh báo nào, chương trình tự gắn dòng trỏ nhắc người dùng mở mục tương ứng của bài gốc để đọc trước khi đi.

## Quyết định và lý do

1. **Vì sao chương trình dựng dàn ý và chép dữ kiện, chỉ để model viết ý ngắn từng mục?** Cho trợ lý tự viết một lượt toàn bộ tài liệu dài hay bị hết lượt tìm giữa chừng hoặc viết dài quá yêu cầu và lẫn giờ/giá giữa các điểm. Tách phần cứng (dàn ý, địa chỉ, giờ, giá, quán) cho code làm bảo đảm chính xác; model chỉ tóm tắt ý xem và lưu ý trên bằng chứng hẹp của đúng bài.
2. **Vì sao bỏ nút `In / Lưu PDF` và nút `Dựng lại` khi đã viết xong, thay bằng `Tải Word (.docx)` và bộ nhớ JSON?** Người dùng thường bấm F5 kiểm tra trang hoặc cần tải file về chỉnh thêm trước chuyến đi; giữ nút `Dựng lại` khi đã xong dễ gây gọi model lại tốn tiền không cần thiết, còn in PDF trình duyệt hay cắt trang lởm chởm. Lưu bản JSON trọn vẹn trên máy chủ giúp tải lại trang cùng phiên phát lại tức thì ở mức `0 USD`, không trừ lượt dùng, và dựng file Word `.docx` sạch đẹp cũng ở mức `0 USD`.
3. **Vì sao đổi nhãn từ `"Sổ tay chưa ghi được"` thành `"Mục chưa ghi được"` và giữ nút `"Thử lại"` cho ca lỗi?** Chữ `"Mục chưa ghi được"` diễn đạt đúng bản chất là *mục này* không có dòng nhãn giờ/vé hoặc không có ý phù hợp để trích, tránh hiểu nhầm rằng toàn bộ sổ tay hỏng hoặc kho thiếu dữ liệu; đồng thời giữ nút `"Thử lại"` chỉ xuất hiện khi có lỗi kết nối/mục lỗi để người dùng xử lý dứt điểm.

## Nếu… thì sao

| Nếu | Hệ thống làm gì | Người dùng thấy gì |
|---|---|---|
| Cuộc trò chuyện không còn lịch (hết hạn phiên `30` phút, máy chủ khởi động lại, hoặc mở tab mới làm mất phiên cũ) | Từ chối dựng với mã thiếu lịch | Thông báo cần có lịch để tạo sổ tay kèm nút **"Tạo lịch mới"** |
| Bấm mở Sổ tay từ thẻ lịch cũ sau khi vừa sửa lịch mới | Kiểm tra mã phiên bản lịch (`rev`) thấy lệch | Thông báo **"Lịch này đã cũ"** nhắc mở từ lịch mới nhất; nếu đang mở sẵn trang Sổ tay cũ, hiện thanh báo kèm nút **"Cập nhật theo lịch mới"** |
| Đã dựng Sổ tay trọn vẹn (không có mục lỗi) rồi F5 tải lại trang trong cùng phiên, hoặc bấm lại đúng phiên bản lịch | Trúng bộ nhớ JSON trên máy chủ, phát lại luồng SSE từ bộ nhớ | Trang hiện đủ toàn bộ nội dung ngay lập tức (`0 USD`, không trừ lượt) và sẵn sàng bấm **"Tải Word (`.docx`)"** |
| Một mục lỗi khi gọi model hoặc quá `45` giây | Giữ nguyên các dòng dữ kiện đã chép và dòng trỏ an toàn, chỉ đánh dấu mục đó lỗi | Hiện `"Phần mô tả của mục này chưa viết được — bấm “Thử lại” để tải lại."` và nút **"Thử lại"** trên đầu trang (không lưu vào bộ nhớ hoàn chỉnh để lần thử lại được dựng bù) |
| Bấm **"Tải Word (`.docx`)"** khi hai người khác đang xuất file cùng lúc | Xếp hàng qua khoá chung tối đa `2` lượt xuất đồng thời (`DOCX`/`PPTX`) | Tải xong file `so-tay-hue.docx` (`0 USD`); nếu bận quá hạn chờ thì báo thử lại sau |

## Dễ nhầm

- **"F5 tải lại trang Sổ tay luôn mất hết và gọi model tính tiền lại từ đầu."** Sai nếu còn trong cùng phiên giữ lịch và Sổ tay lần trước đã dựng đủ không có mục lỗi: máy chủ phát lại từ bộ nhớ JSON với `0 USD` và không trừ điểm giới hạn lượt. Chỉ khi hết hạn phiên, đổi lịch mới, hoặc máy chủ vừa khởi động lại làm mất bộ nhớ RAM mới cần dựng lại.
- **"Nhãn `Mục chưa ghi được` nghĩa là kho tài liệu không có thông tin."** Không hẳn: chương trình chỉ chép các dòng mở đầu bằng nhãn quy chuẩn hoặc bảng vé lẻ; thông tin vẫn có thể nằm trong đoạn văn của bài gốc (người dùng bấm thẳng liên kết bài viết ngay trên nhãn để xem).

## Câu hỏi tự kiểm

<details>
<summary>1. Một Sổ tay 2 ngày có 8 điểm gọi model mấy lần, và khi nào phát lại với giá 0 đồng?</summary>

Gọi `9` lần (`8` điểm + `1` lần phần "Đi lại"), chạy tối đa `4` mục song song. Khi cả `9` phần xong không có mục lỗi, máy chủ lưu bản JSON theo cuộc trò chuyện và phiên bản lịch (`rev`); bất kỳ lần tải lại hoặc mở lại nào trên đúng phiên bản lịch đó trong cùng phiên đều phát lại ngay ở mức `0 USD` và không trừ lượt dùng.

</details>

<details>
<summary>2. Bộ lọc sau khi model viết làm gì, và còn giới hạn gì chưa tự kiểm?</summary>

Bộ lọc bỏ ý không có số nguồn hợp lệ, bỏ ý quá `200` ký tự, gỡ vế nói giờ mở cửa / giá vé, giới hạn số lượng ý mỗi nhóm và chèn dòng trỏ an toàn nếu thiếu ý cảnh báo. Tuy nhiên, hệ thống chưa có bước tự động so từng chữ của ý với đoạn dẫn để kiểm độ khớp ngữ nghĩa tuyệt đối.

</details>

<details>
<summary>3. Vì sao Sổ tay bỏ nút `In / Lưu PDF` và `Dựng lại` khi xong?</summary>

Để tránh người dùng bấm dựng lại tốn chi phí gọi model khi nội dung đã đầy đủ, đồng thời thay in PDF trình duyệt bằng tính năng **Tải Word (`.docx`)** miễn phí từ bộ nhớ JSON để người dùng lưu trữ, chỉnh sửa hoặc in gọn gàng hơn.

</details>

<details>
<summary>Nguồn (để giữ bài đúng — anh không cần đọc)</summary>

- Lõi dựng dàn ý, lọc ý, chọn đoạn, gỡ mã, cảnh báo an toàn: `backend/llm/trip_handbook.py` (`dan_y`, `du_kien`, `loc_y`, `go_ve_gio_gia`, `chon_bang_chung`, `doan_canh_bao`, `muc_tro_an_toan`, `la_y_canh_bao`, `tach_ma`, `nguon_da_dung`).
- Đường API `/api/so_tay`, `/api/so_tay/docx`, bộ nhớ JSON theo cuộc + `itinerary_rev`, phát lại `0 USD`: `backend/api/routes/handbook.py` (`_is_complete_handbook_cache`, `_replay_handbook_events`, `export_handbook_docx`), `backend/api/route_deps.py` (`SECTION_CONCURRENCY`, `DOCX_SEMAPHORE`), `backend/api/rate_limit.py` (`ROUTE_WEIGHTS["/api/so_tay"] = 10`, `_is_zero_cost_cache_hit`, `MAX_FILE_DOWNLOADS_PER_DAY = 30`).
- Lời dặn `GPT-6` & Schema: `backend/llm/full_corpus_prompt.py` (`SO_TAY_DIEM_LOI_DAN_GPT6`, `SO_TAY_DI_LAI_LOI_DAN_GPT6`), `backend/llm/generation/schemas.py` (`YSoTay`, `MucDiemSoTayOutput`, `DiLaiSoTayOutput`), `backend/config/settings.yaml` (`so_tay: true`, `noi_dung_dai_gpt6: true`).
- Giao diện tờ giấy đọc sáng, nhãn `"Mục chưa ghi được:"`, nút `Tải Word (.docx)`, `Thử lại`, `Cập nhật theo lịch mới`: `frontend/src/SoTay.jsx` (`reading-paper`, `taiWord`, `NoiDungMuc`, `Muc`), `frontend/src/LichV2.jsx`.
- Cấu hình đóng gói Docker mặc định mở: `deploy/02_dong_goi_va_day_len/docker/dong_goi.sh` & `thu_o_may.sh` (`HUE_MO_SO_TAY_HO_SO=1`).
- Kiểm thử: `backend/tests/test_trip_handbook.py`.
- Đồng bộ `10/12/2026` (`main @ eb0122b1`, `0 USD`): cập nhật `75` mở / `10` tắt (`backend/core/settings_loader.py` + `backend/config/settings.yaml`, `ho_so_chu_de: false`), `diem_v17.json` (`65` mục), và bản vá ánh xạ tên khu vực lưu trú tiếng Việt sạch mã thô trong `.docx` (`0` mã thô trên `16/16` tệp xuất theo `report_agent/2026-12-09/TONG_HOP_GOI_VA_PA2_HAU_CHUONG4.md`).

</details>
