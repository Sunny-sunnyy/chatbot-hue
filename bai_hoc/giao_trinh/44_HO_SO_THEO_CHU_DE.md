# Bài 44 — Hồ sơ theo chủ đề: chương trình chọn bài, model gom mục, nhớ bản JSON và xuất Word

*Cập nhật 12:07, ngày 04/12/2026 · khớp hệ thống hiện hành (`76` tính năng mở, `9` tắt, kho `269` bài / `9.540` đoạn, bảng điểm `65` mục; OpenAI `gpt-6-luna` với mức suy luận thấp `low`; bộ nhớ JSON + khoá chống gọi trùng theo từng chủ đề, không trừ lượt khi trúng bộ nhớ, nút `Thử lại` khi có mục lỗi, xuất Word `.docx` `0 USD` và giao diện tờ giấy đọc sáng).*

**Bài trước đã biết:** lõi viết một mục, bộ lọc hình thức, cảnh báo an toàn và xuất `.docx` của Sổ tay (bài 43); trang Khám phá (bài 5); thẻ nơi (bài 23); bộ giới hạn lượt (bài 37).
**Bài này thêm:** cách chọn `20` chủ đề và tập bài từ mục lục kho; cách model gom bài thành mục và viết tổng hợp nhiều bài; **khoá 1 lượt theo từng chủ đề** chống gọi trùng; **bộ nhớ JSON (`0 USD`, không trừ lượt)** và điều kiện hiện nút **"Thử lại"** khi có mục lỗi; cùng nút **Tải Word (`.docx`)** trên nền **tờ giấy đọc sáng**.

## Ý chính

- Trên Trang chủ và trang Khám phá có dải **"Hồ sơ theo chủ đề"** / **"Đọc theo chủ đề"** dẫn vào lưới **`20` chủ đề** (phủ `220 / 269` bài kho; chủ đề dưới `5` bài tự ẩn, tối đa `40` bài). Người dùng chọn thẻ chủ đề chứ **không gõ tự do** chủ đề lạ.
- **Chương trình chọn tập bài và kiểm dàn ý:** tập bài do luật thư mục + mẫu tên quyết định; một lời gọi model **gom** tập bài theo số thứ tự thành `2–8` mục (mỗi mục `1–6` bài); chương trình kiểm lại (gỡ số lạ, khử trùng, dồn bài sót vào mục cuối, tách mục quá `6` bài; nếu dàn ý hỏng hẳn thì tự chia đều `6` bài một mục). Sau đó mỗi mục gọi model một lần viết ý từ đoạn của các bài trong mục (tổng *n* + 1 lời gọi, chạy tối đa `4` mục song song, mức suy luận `low`).
- **Khoá 1 lượt theo từng chủ đề và bộ nhớ JSON `0 USD` (không trừ lượt):** nếu hai người dùng cùng mở một chủ đề chưa dựng cùng lúc, **khoá theo chủ đề** giữ yêu cầu thứ hai chờ xong rồi nhận bản phát lại từ bộ nhớ, không gọi model hai lần. Khi dựng hoàn chỉnh (không có mục lỗi và lời gọi gom mục không lỗi), kết quả được lưu vào bộ nhớ máy chủ; mọi lần mở lại sau đó phát lại ngay ở mức **`0 USD` và không trừ điểm giới hạn lượt**.
- **Giao diện tờ giấy đọc sáng, tải Word `.docx` (`0 USD`) và nút `Thử lại` thông minh:** hồ sơ hiển thị trên **tờ giấy đọc sáng** kèm khối cảnh báo **"Lưu ý an toàn"**, khối **"Giờ mở cửa và giá vé"**, nhãn phụ **"Theo bài …"** khi ý không nhắc tên bài, và ô thiếu **"Mục chưa ghi được:"**. Khi xong chỉ còn nút **Tải Word (`.docx`)** (`0 USD`) và **Chủ đề khác** (đã bỏ `In / Lưu PDF` và bỏ `Dựng lại` khi hoàn hảo); nút **"Thử lại"** chỉ hiện khi luồng lỗi hoặc khi xong nhưng vẫn còn ít nhất một mục lỗi.
- **Mở sẵn ở cả máy phát triển lẫn gói đóng gói triển khai**, vẫn giữ công tắc tắt về `0` khi cần.

## Từ dùng trong bài

| Tên trong bài | Tên gốc | Nghĩa |
|---|---|---|
| hồ sơ theo chủ đề | **topic dossier / profile** | trang tổng hợp nhiều bài kho thuộc một chủ đề lớn thành các mục có nguồn đối chiếu |
| tập bài | — | danh sách bài kho thuộc về một chủ đề, do luật cố định chọn từ mục lục |
| khoá theo chủ đề | **per-topic lock** | cơ chế giữ hai người bấm cùng một chủ đề cùng lúc không kích hoạt hai lượt gọi model song song |
| bộ nhớ hồ sơ | **profile cache & JSON cache** | vùng nhớ trong RAM của máy chủ lưu cả luồng SSE phát lại lẫn dữ liệu JSON để dựng file `.docx` (`0 USD`) |

## Người dùng chọn chủ đề, các mục hiện dần trên tờ giấy đọc sáng

Dải chủ đề trên Trang chủ và Khám phá hiển thị `4` thẻ nổi bật kèm nút **"Xem cả 20 chủ đề"** (nếu lỗi tải danh sách có nút **"Tải lại danh sách"**). Khi bấm mở một chủ đề, trang gửi mã chủ đề lên máy chủ:
- Nếu chủ đề đã nằm trong bộ nhớ, toàn bộ dàn ý và các mục hiện ra gần như tức thì (`0 USD`, **không trừ lượt** của người dùng).
- Nếu chưa có trong bộ nhớ, trang phát luồng từng mục trên **tờ giấy đọc sáng** với tiến độ `"Đang viết — xong x / y mục"`.
- Khi hoàn thành không có mục lỗi, thanh nút phía trên hiện **"Tải Word (`.docx`)"** (`0 USD`, dùng chung khoá `2` lượt xuất đồng thời) và **"Chủ đề khác"** — đã bỏ hoàn toàn nút `In / Lưu PDF` và nút `Dựng lại`.
- Chỉ khi kết nối/luồng lỗi (ngoại trừ mã chủ đề sai `404`) hoặc khi chạy xong mà **vẫn còn ít nhất 1 mục lỗi**, giao diện mới hiện nút **"Thử lại"** để người dùng gọi dựng lại phần còn thiếu.

## Quy trình dựng hồ sơ, khoá chống gọi trùng và bộ nhớ hai lớp

```mermaid
flowchart LR
  U["Chọn mã trong 20 chủ đề"] --> C{"Có trong bộ nhớ máy chủ?"}
  C -->|"Có (0 USD, không trừ lượt)"| R["Phát lại SSE & cho tải .docx"]
  C -->|"Chưa"| L["Khoá 1 lượt theo mã chủ đề"]
  L --> G["Model gom số bài thành 2–8 mục"]
  G --> K["Chương trình kiểm / chia dự phòng"]
  K --> S["Song song ≤ 4 mục: chọn đoạn + gọi gpt-6-luna (low)"]
  S --> P["Lưu JSON cache (.docx) + Lưu SSE cache nếu 0 lỗi"]
```

1. **Chọn chủ đề và tập bài bằng luật xác định:** mỗi chủ đề trong `20` chủ đề được định nghĩa bằng thư mục kho và mẫu khớp tên bài (ví dụ nhóm Lăng tẩm, Kinh thành, Chùa, Biển đầm phá, Núi suối, các món ăn Huế, Quán cà phê, Chọn khu để ở, Cách mua vé…). Chủ đề có dưới `5` bài tự động ẩn; vượt `40` bài cắt ở `40` bài đầu; mã chủ đề lạ hoặc không hợp lệ bị từ chối `404`.
2. **Gom bài thành mục và rào sửa dàn ý:** lời gọi đầu tiên (`reasoning: low`) chỉ nhận danh sách đánh số `số | tên bài | 110 ký tự đầu tóm tắt`. Model chỉ trả **số thứ tự**, nên không thể bịa tên bài ngoài danh sách. Chương trình tự gỡ số lạ, giữ bài trùng ở mục đầu tiên, dồn bài bị bỏ sót vào mục cuối `"Các bài khác của chủ đề"`, tách mục có hơn `6` bài thành `(tiếp)`; nếu dàn ý rỗng hoặc quá `10` mục hay lời gọi gom bị lỗi, chương trình tự chia `6` bài một mục.
3. **Viết từng mục và tách khối an toàn:** mỗi mục nhận khoảng `12` đoạn chia đều cho các bài (tối thiểu `2` đoạn/bài) xếp theo từ khoá chủ đề + tên mục, cộng thêm tối đa `1` đoạn cảnh báo an toàn cho mỗi bài có cảnh báo. Model (`gpt-6-luna`, mức suy luận `low`, lời dặn `GPT-6`) viết `6–12` ý, bảo đảm mỗi bài trong mục có ít nhất `1` ý nêu tên nó.
   - Sau khi lọc ý (giới hạn `240` ký tự, gỡ vế giờ – giá, giữ ít nhất một ý cho mỗi bài), các ý cảnh báo thật được tách riêng thành khối **"Lưu ý an toàn"** kèm nút **"Mở bài"**; bài có đoạn cảnh báo mà thiếu ý cảnh báo được gắn dòng trỏ an toàn.
   - Bài có dữ kiện chuẩn được chép thêm khối **"Giờ mở cửa và giá vé"**.
   - Ý không nhắc tên bài (ở mục có từ `2` bài nguồn trở lên) có dòng phụ **`"Theo bài …"`**; bài không còn ý nào tạo khối **`"Mục chưa ghi được:"`** kèm liên kết mở thẳng bài viết.
4. **Khoá 1 lượt theo chủ đề và hai lớp bộ nhớ:**
   - **Khoá theo chủ đề:** khi nhiều yêu cầu cùng gọi một mã chủ đề chưa nhớ, chỉ một luồng thực sự chạy model; các yêu cầu đến sau đợi khoá mở, kiểm lại bộ nhớ rồi nhận ngay bản phát lại.
   - **Bộ nhớ JSON & bộ nhớ SSE:** dữ liệu JSON dựng được luôn lưu để phục vụ **Tải Word (`.docx`) `0 USD`** (khi còn mục lỗi, chỉ không đưa vào khoá phát lại SSE hoàn chỉnh để lần bấm `"Thử lại"` sau vẫn được dựng lại đầy đủ; khi đã hoàn hảo cả dàn ý lẫn mọi mục thì lưu khoá phát lại `0 USD` và **không trừ điểm giới hạn lượt**).

## Quyết định và lý do

1. **Vì sao không cho người dùng gõ chủ đề tự do mà chọn trong 20 chủ đề cố định?** Trong kho có `143 / 269` bài không tự nhiên gom thành nhóm lớn có từ `5` bài trở lên (như đề tài bảo tàng chỉ khớp đúng 1 bài ở tên). Hơn nữa, thử nghiệm cho model tự chọn bài từ mục lục chỉ đạt `3 / 6` chủ đề đạt chuẩn vì model độn bài lạc đề. Khoá chặt 20 chủ đề và để chương trình chọn tập bài giúp mọi hồ sơ đều đủ dày và đúng phạm vi kho.
2. **Vì sao giữ mức suy luận `low` thay vì nâng lên `medium` ở Hồ sơ?** Thử nghiệm đối chứng trên `4` chủ đề cho thấy nâng lên `medium` làm tăng chi phí **`+89,9%`** và chậm gần gấp đôi (`10,5 giây → 19,7 giây` trung bình, tối đa `26,7 giây`) khi chạy nhiều mục song song, nên hệ thống chốt giữ `low` để cân bằng tốc độ và ngân sách.
3. **Vì sao thêm khoá theo chủ đề, miễn trừ lượt khi trúng bộ nhớ và bỏ nút `Dựng lại` khi đã hoàn tất?** Nếu không có khoá theo chủ đề, hai người mở cùng một chủ đề cùng lúc sẽ kích hoạt hai lượt gọi model song song (mỗi lần `3–9` lời gọi). Đồng thời, bộ nhớ hồ sơ đã trả ngay bản cũ ở mức `0 USD` nên trừ `8` điểm giới hạn lượt khi trúng bộ nhớ là vô lý; nay trúng bộ nhớ là **`0 USD` và không trừ lượt**, còn nút `Dựng lại` khi xong được bỏ để thay bằng `Tải Word (.docx)` miễn phí và chỉ hiện `"Thử lại"` khi thực sự có mục lỗi.

## Nếu… thì sao

| Nếu | Hệ thống làm gì | Người dùng thấy gì |
|---|---|---|
| Hai người dùng bấm cùng một chủ đề chưa dựng cùng lúc | Người thứ hai chờ tại khoá theo chủ đề, sau đó nhận bản từ bộ nhớ | Không gọi model hai lần; người thứ hai nhận đủ hồ sơ ngay sau khi người đầu xong |
| Mở lại chủ đề đã có trong bộ nhớ | Bỏ qua bước gọi model và bỏ qua trừ lượt giới hạn | Hồ sơ hiện ra tức thì (`0 USD`), sẵn sàng bấm **"Tải Word (`.docx`)"** |
| Một mục lỗi hoặc quá `45` giây | Giữ nguyên khối giờ – giá và dòng trỏ an toàn của mục đó; không ghi vào bộ nhớ phát lại hoàn chỉnh | Hiện thông báo mục lỗi và nút **"Thử lại"** trên thanh công cụ để người dùng tải lại |
| Lời gọi gom dàn ý bị lỗi hoặc model trả dàn ý rỗng / hơn `10` mục | Tự chuyển sang chia dự phòng `6` bài một mục theo thứ tự mục lục | Các mục mang tên các bài đầu tiên của từng nhóm vẫn chạy tiếp và trả đủ nội dung |
| Nhập mã chủ đề lạ không nằm trong danh sách `20` chủ đề | Từ chối với mã `404` | Báo `"Không có chủ đề này. Vui lòng chọn một chủ đề trong danh sách."` kèm nút quay về lưới chủ đề |

## Dễ nhầm

- **"Mỗi lần mở một chủ đề trong lưới là phải chờ gọi model lại và bị trừ 8 lượt."** Chỉ người mở đầu tiên khi bộ nhớ còn trống (sau khi máy chủ mới khởi động) mới gọi model và tính trọng số `8`; mọi lượt mở lại sau đó trúng bộ nhớ JSON/SSE đều chạy ở mức **`0 USD` và không trừ lượt**.
- **"Hai người bấm cùng lúc thì máy chủ chạy model hai lần."** Sai: nhờ **khoá 1 lượt theo từng chủ đề**, người thứ hai tự động đợi và dùng chung kết quả vừa dựng.
- **"Dòng `Theo bài …` nghĩa là hệ thống đã đối chiếu câu chữ đó với bài gốc."** Đó chỉ là tên bài viết của đoạn bằng chứng đã trích dẫn cho ý đó (giúp người đọc biết nguồn vì câu văn không nhắc thẳng tên điểm).

## Câu hỏi tự kiểm

<details>
<summary>1. Hai người cùng bấm mở chủ đề "Quán cà phê" ngay sau khi máy chủ bật lại. Máy chủ gọi model mấy lần?</summary>

Chỉ chạy model **một lần** cho người đến trước (tổng `n + 1` lời gọi gồm 1 lần gom dàn ý và `n` lần viết mục). Yêu cầu thứ hai chờ ở khoá theo chủ đề, rồi nhận nguyên bản từ bộ nhớ với `0 USD` và không trừ lượt.

</details>

<details>
<summary>2. Khi nào nút "Thử lại" xuất hiện trên trang Hồ sơ theo chủ đề?</summary>

Nút **"Thử lại"** chỉ hiện khi quá trình dựng bị gián đoạn/lỗi (ngoại trừ lỗi mã chủ đề không tồn tại `404`), hoặc khi quá trình kết thúc nhưng vẫn còn ít nhất `1` mục bị lỗi (`so_muc_loi >= 1`). Khi mọi mục đã hoàn thành trọn vẹn, trang chỉ hiện **Tải Word (`.docx`)** và **Chủ đề khác**.

</details>

<details>
<summary>3. Vì sao bộ nhớ hồ sơ lại có hai phần (SSE và JSON)?</summary>

Phần phát lại luồng SSE giúp mở lại trang Hồ sơ trên trình duyệt ngay tức thì ở mức `0 USD` (không trừ lượt), còn phần dữ liệu JSON có cấu trúc giúp hàm xuất Word dựng ra file `.docx` (`0 USD`) bất kỳ lúc nào mà không cần phân tích lại luồng chữ.

</details>

<details>
<summary>Nguồn (để giữ bài đúng — anh không cần đọc)</summary>

- Chọn `20` chủ đề, luật tập bài, kiểm dàn ý, chọn đoạn, tách khối an toàn, dữ kiện giờ – giá: `backend/llm/topic_profiles.py` (`CHU_DE`, `NGUONG_BAI = 5`, `TRAN_BAI = 40`, `bai_cua`, `kiem_dan_y`, `chia_muc_du_phong`, `dong_du_kien`, `chon_y_phu_bai`).
- Đường API `/api/ho_so/chu_de`, `/api/ho_so`, `/api/ho_so/docx`, khoá theo chủ đề & hai lớp bộ nhớ: `backend/api/routes/profiles.py` (`_get_topic_lock`, `profile_cache` / `ho_so_dem`, `profile_json_cache` / `ho_so_dem_json`, `export_profile_docx`), `backend/api/route_deps.py` (`SECTION_CONCURRENCY = 4`, `DOCX_SEMAPHORE`), `backend/api/rate_limit.py` (`ROUTE_WEIGHTS["/api/ho_so"] = 8`, `_is_zero_cost_cache_hit` miễn trừ lượt khi trúng bộ nhớ).
- Lời dặn `GPT-6` & cấu hình suy luận thấp `low`: `backend/llm/full_corpus_prompt.py` (`HO_SO_DAN_Y_LOI_DAN_GPT6`, `HO_SO_MUC_LOI_DAN_GPT6`), `backend/config/settings.yaml` (`ho_so_chu_de: true`, `chu_de_trang_chu: true`, `ho_so_muc_reasoning: low`).
- Giao diện lưới `20` chủ đề, dải Trang chủ/Khám phá, tờ giấy đọc sáng, nút `Tải Word (.docx)`, `Thử lại` khi có mục lỗi, nhãn `"Mục chưa ghi được:"`: `frontend/src/HoSo.jsx` (`DaiChuDe`, `LuoiChuDe`, `HoSoChuDe`, `reading-paper`, `taiWord`, `duoiY`, `oThieu`), `frontend/src/SoTay.jsx` (`NoiDungMuc`).
- Cấu hình đóng gói Docker mặc định mở: `deploy/02_dong_goi_va_day_len/docker/dong_goi.sh` & `thu_o_may.sh` (`HUE_MO_SO_TAY_HO_SO=1`).
- Kiểm thử: `backend/tests/test_topic_profiles.py`.

</details>
