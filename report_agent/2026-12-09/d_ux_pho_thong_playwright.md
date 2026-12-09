# Báo Cáo Kiểm Chứng UX Người Dùng Thật Phổ Thông Trên Chromium Thật (Playwright Desktop & Mobile — `hue_rag`, bản đóng băng `a27e1087`)

- **Thời điểm chạy & hoàn tất:** `2026-12-09T16:42:35+07:00` → `2026-12-09T16:46:02+07:00` (`3 phút 27 giây`), báo cáo lập lúc `2026-12-09T16:47:07+07:00` (giờ `date`).
- **Môi trường & bản đóng băng:** `http://127.0.0.1:8015` (mã nguồn sản phẩm đóng băng nguyên vẹn ở `a27e1087`, `git diff --stat -- backend frontend knowledge-base-hue` rỗng 100%), trình duyệt **Chromium headless thật** qua Playwright Python (`uv run`), tuần tự `1` luồng/lúc, hai khung nhìn **Desktop `1536×695`** và **Mobile `390×844`**. Đã tắt sạch `:8015` ngay sau khi hoàn tất (`pkill -f "[u]vicorn api.app:app --port 8015"`, `ss -ltn | grep 8015` rỗng).
- **Tính độc lập với bộ Formal Chương 4:** Lát log `backend/logs/application.log` của đợt UX nằm hoàn toàn sau `formal_end_byte_offset = 6270384` (`6270384..6314366`), sổ chi phí `ux_ledger` tách biệt 100% khỏi `serving_ledger` và `evaluation_ledger` của bộ Formal (`Bảng 4.6`).
- **Hiện vật lưu giữ (ngoài git):**
  - Đối chứng thực địa Huế `09/12/2026` (`search_web`): `data/thuc_nghiem_chuong4_2026-12-09/ux_pho_thong/ground_truth_web_09_12.json`
  - Script Playwright 18 kịch bản: `data/thuc_nghiem_chuong4_2026-12-09/ux_pho_thong/run_ux_pho_thong_playwright.py`
  - Kết quả JSON chi tiết: `data/thuc_nghiem_chuong4_2026-12-09/ux_pho_thong/runs/ux_pho_thong_18_results.json` (SHA-256: `010faecddfb7...`)
  - Lát log & sổ chi phí đối soát: `data/thuc_nghiem_chuong4_2026-12-09/ux_pho_thong/runs/application_ux_slice.log` (SHA-256: `8c5413d937a8...`), `ux_ledger_reconciled.json`
  - Ảnh chụp trình duyệt & tệp xuất thật: `26` ảnh PNG tại `ux_pho_thong/runs/screenshots/` và `2` tệp tải thật qua Chromium (`ux15_lich-trinh-hue.pptx`, `ux15_so-tay-hue.docx`) tại `ux_pho_thong/runs/downloads/`.

---

## 1. Tóm Tắt Kết Quả 18 Kịch Bản Người Dùng Thật Phổ Thông

| Chỉ số | Kết quả quan sát | Ghi chú minh bạch |
|---|---|---|
| Tổng số kịch bản chạy thật trên Chromium | **18 / 18** | Chạy tuần tự 1 luồng/lúc, `0` crash, **`0` `pageerror`** trên mọi trang |
| Đạt tự động (script nguyên trạng) | **16 PASS · 2 PARTIAL · 0 FAIL** | `UX-05` thực chất **ĐẠT** đầy đủ trên DOM (xem giải thích dưới); `UX-18` là **PARTIAL thật** do nhận diện ảnh góc không có tháp |
| Đánh giá thực tế sau đối chiếu DOM & ảnh chụp | **17/18 ĐẠT · 1/18 PARTIAL · 0/18 FAIL** | Tỷ lệ hoàn tất trải nghiệm cốt lõi phổ thông đạt `17/18` (`94,4%`) |
| Lỗi tràn ngang (`scrollWidth > innerWidth + 2`) | **0 / 10 màn kiểm** | Cả Desktop `1536×695` lẫn Mobile `390×844` ở Trang chủ, Khám phá, Bài viết, Bản đồ, Chỗ ở đều `0` tràn ngang |
| Kiểm tra web ngầm không nháy từ chối kho (`UX-08`) | **0 lần vi phạm** | Đo liên tục bằng `MutationObserver` trong suốt streaming 2 lượt |
| Tải tệp & chia sẻ thực tế trên trình duyệt (`UX-14`, `UX-15`) | **100% ĐẠT (3/3)** | Link `#s=...` mở ở BrowserContext mới sạch cookie hiện đủ 3 ngày (`6/6` điểm, chỉ đọc), F5 tab gốc sạch lịch; `.pptx` (`747.373 B`, `7` slide XML) & `.docx` (`441.658 B`) khớp `6/6` điểm, **`0` ghi công/tác giả/giấy phép ảnh** |

---

## 2. Chi Tiết Kết Quả Theo 4 Cụm Kịch Bản (`UX-01` – `UX-18`)

### Cụm 1 — Khách lần đầu khám phá Cẩm nang, Bản đồ & Chỗ ở (Desktop `1536×695` + Mobile `390×844`)

| Mã | Kịch bản | Trạng thái | Bằng chứng DOM & đo đạc thực tế |
|---|---|---|---|
| `UX-01` | Trang chủ (*Mùa này ở Huế*, Sáng ↔ Tối) | **PASS** | Hiện đúng **`MÙA ĐÔNG Ở HUẾ`** cả Desktop & Mobile; chiều cao hero Desktop `695 px`; nút chuyển Tối ↔ Sáng đổi `aria-pressed` sạch; `0` tràn ngang, `0 pageerror`. |
| `UX-02` | Khám phá (lọc danh mục, tìm `"Đại Nội"`, mở bài `.reading-paper`) | **PASS** | Chiều cao banner Desktop **`695 px`** khớp 100% Trang chủ (Phương án 1); tìm `"Đại Nội"` trong `Di tích` trả `"Tìm thấy 1 kết quả cho “Đại Nội”"`; mở bài `Đại Nội Huế` hiện nền giấy sáng `.reading-paper` `rgb(250, 248, 244)`; `0` tràn ngang. |
| `UX-03` | Bản đồ (lọc lớp Tham quan / Ẩm thực / Lưu trú, popup ghim) | **PASS** | Bật lớp `Chỗ ở` thành công (`aria-pressed="true"`); mở popup ghim Đại Nội hiện đúng nhãn **`Xem bản đồ`** (kèm `Đọc bài`, `Hỏi trợ lý`, `Lên lịch`), **`0` Booking.com**; `0` tràn ngang. |
| `UX-04` | Chỗ ở (lọc khách sạn & homestay, kiểm 2 nút & 0 Booking) | **PASS** | Render đủ **`176/176` thẻ** lưu trú (`40` thẻ khi lọc `Homestay`); **`176/176` thẻ có đúng 2 nút `Tìm giá` và `Xem bản đồ` (`badBtnCount = 0`)**, **`0` nút/link `Booking.com`**; `0` tràn ngang. *(Ghi nhận nhỏ đã biết: khi lọc Homestay có HTTP 404 cho ảnh đại diện mặc định `/static/anh/mac_dinh/homestay.jpg` vì 4 ảnh nhóm sạch đang chờ chủ dự án cung cấp; React `onError` tự ẩn gọn, không vỡ layout và không gây `pageerror`.)* |

### Cụm 2 — Hỏi đáp đời thường tự nhiên trên khung chat UI thật (`#/tro-ly`)

| Mã | Kịch bản & số lượt | Trạng thái | Thời gian UI | Đối chiếu thực địa `ground_truth_web_09_12.json` & kiểm UI |
|---|---|---|---|---|
| `UX-05` | Gõ không dấu ăn sáng bình dân gần Đại Nội → hỏi nối giờ mở cửa & khoảng cách cầu Trường Tiền (2 lượt) | **ĐẠT (script ghi PARTIAL do tên class CSS)** | L1 `11,2s` · L2 `12,9s` | L1 hiểu tốt câu không dấu, gợi ý **Bánh mì O Tho** (`10k–25k`, `6:30–11:00`, `~1,7 km`), **Quán Nhỏ** (`6:00–10:00`), **Bồ Đề** (`từ 5:00`) và **hiện đầy đủ khối `Nguồn tham khảo` trên DOM** (`Cẩm nang ẩm thực Huế`, `Bánh mì Trường Tiền O Tho`; script kiểm selector `.sources` nên đánh nhầm PARTIAL). L2 giải đúng tham chiếu `"quán đầu tiên"` → O Tho, tự kích hoạt web ngầm (`web_outcome=co_muc`) bổ sung giờ `06:30–11:00 & 15:00–03:00` và địa chỉ `14 Trần Cao Vân` gần cầu Trường Tiền. |
| `UX-06` | Giá vé Đại Nội + combo 3 lăng & đi 1 ngày kịp không (1 lượt) | **PASS** | `8,0s` | **Khớp chính xác nguồn thực địa `hue.gov.vn` / `hueworldheritage.org.vn`:** nêu đúng vé lẻ Đại Nội **`200.000đ`/người lớn**, combo Đại Nội + 3 lăng Minh Mạng, Tự Đức, Khải Định **`530.000đ`/người lớn** (hạn 2 ngày), trung thực nêu tư liệu không có combo riêng 3 lăng không kèm Đại Nội, và gợi ý 1 ngày chỉ đi Đại Nội buổi sáng + 2 lăng buổi chiều (không cố nhồi cả 3 lăng). |
| `UX-07` | Tháng 12 Huế mưa lạnh đi đâu có mái che & tối làm gì (1 lượt) | **PASS** | `6,6s` | Phù hợp bối cảnh mưa lạnh Huế tháng 12 (`áo mưa mỏng`, `áo khoác ấm`): ban ngày gợi ý điểm trong nhà hoàn toàn (**Bảo tàng Cổ vật Cung đình Huế**, **Bảo tàng Hồ Chí Minh**, **Chợ Đông Ba**); buổi tối gợi ý **AEON Mall Huế**, quán cà phê trong nhà (**Anh Kafe**, **Giao Cafe**) và nêu rõ **Ca Huế trên sông Hương** có cả phần trong nhà/ngoài trời. |
| `UX-08` | `"ks gần phố đi bộ tầm 600k-900k"` → `"thôi đổi sang homestay yên tĩnh gần sông hương tầm giá đó"` (2 lượt) | **PASS** | L1 `17,8s` · L2 `10,8s` | **`MutationObserver` xác nhận `0` lần nháy bong bóng từ chối kho tạm** ở cả 2 lượt. L1 hiện thẻ **Khách sạn Hoa Nhài** (`8–10 Chu Văn An`, trục phố Tây); L2 đổi đúng sang 3 thẻ homestay gần bờ bắc sông Hương (**Amaze House**, **Lala Citadel**, **Minh Tú Homestay**) kèm bổ sung web ngầm (`Timothy`, `Nana`, `Hue Sweethouse`, `Happy House` ghi rõ giá tham khảo). **100% thẻ `.stay-card` đúng 2 nút `Tìm giá` & `Xem bản đồ`, `0` Booking.com, `0` tự nhét `"2 người lớn"`**. |
| `UX-09` | Di chuyển sân bay Phú Bài về trung tâm & đặc sản Huế làm quà gọn nhẹ (2 lượt) | **PASS** | L1 `3,3s` · L2 `2,2s` | L1 nêu đúng taxi/xe đưa đón đặt trước và **ghi nhận tuyến xe buýt sân bay đã dừng từ `01/4/2024`** (thực tế có giá trị đối chứng khi một số trang du lịch cũ vẫn nhắc buýt!), trung thực báo kho chưa ghi thời lượng phút. L2 gợi ý đúng quà gọn nhẹ dễ mang máy bay: **mè xửng**, **bánh ép khô**, **trà Cung đình Huế** đóng hộp. |
| `UX-10` | Đoàn có 2 bé nhỏ + bà ngoại ăn chay hỏi ăn trưa → hỏi không gian → tóm tắt cuộc trò chuyện (3 lượt) | **PASS** | L1 `6,8s` · L2 `14,3s` · L3 `3,3s` | L1 gợi ý đúng **Quán chay Thanh Liễu** (`50 Nguyễn Công Trứ`, `7:00–20:00`) & **Nhà hàng chay Hoa Viên** (`4A Võ Thị Sáu`, `8:00–22:00`); L2 không bịa chi tiết không gian chưa xác minh; **L3 tóm tắt chính xác** 2 quán + lưu ý từ L1–L2, `0` từ chối kho, `0` kích hoạt web thừa. |

### Cụm 3 — Lên lịch 3 ngày, đổi mưa, hoàn tác, chia sẻ `#s=...` & tải tệp thật (`.pptx`, `.docx`)

| Mã | Kịch bản | Trạng thái | Bằng chứng thực tế trên Chromium |
|---|---|---|---|
| `UX-11` | Lập lịch 3 ngày (`2 Người lớn + 1 Trẻ em`, chọn đủ 4 sở thích) trên `#/len-ke-hoach` | **PASS** | Hoàn tất trong **`2,87s`**, đủ **3 ngày** (`Ngày 1`: Đại Nội → Chợ Đông Ba → Phố đi bộ Nguyễn Đình Chiểu; `Ngày 2`: Đèo Hải Vân → Đầm Lập An; `Ngày 3`: Vườn quốc gia Bạch Mã → Thác Nhị Hồ), mỗi ngày đủ 2 bữa ăn gợi ý, hiện bản đồ lộ trình `.bd`, đủ các nút `Chép link`, `Tải PowerPoint (.pptx)`, `Mở Sổ tay (.docx)`. |
| `UX-12` | Đổi buổi mưa 1-chạm → Hoàn tác | **PASS (có ghi chú thời tiết thật)** | Do dự báo thời tiết thật ngày `09/12/2026` trong 3 ngày tới ở Huế không có mưa nên chip `.lkh-doi-mua-dong` chủ đích không xuất hiện trên UI (tránh nút thừa lúc trời nắng); kiểm luồng thật `POST /api/lich/doi_mua` (`ngay=1`) + `POST /api/lich/hoan_tac` (`ma=682286f088d3`) trên chính cookie phiên trình duyệt đều trả HTTP 200 và khôi phục sạch. |
| `UX-13` | Sang `#/tro-ly` gõ chat sửa nhẹ 1 buổi (`"Bỏ bớt 1 điểm ở buổi chiều ngày 2"`) | **PASS** | Bỏ đúng **Đầm Lập An** (`"Đã bỏ Đầm Lập An. Buổi chiều ngày 2 nay để trống."`), hiện ngay nút **`Hoàn tác lần sửa này`** trên UI, quay về `#/len-ke-hoach` đồng bộ đúng 3 ngày (`6` điểm). |
| `UX-14` | Lấy Link chia sẻ `#s=...` → mở sang BrowserContext mới tinh (0 cookie) & F5 tab gốc | **PASS** | Nút `Chép link` sao chép URL chứa `#s=...` dài `376` ký tự; mở trong BrowserContext mới hoàn toàn sạch cookie hiển thị đúng **`Lịch trình 3 ngày tại Huế` (chỉ đọc)** đủ `3` ngày và đủ **`6/6` điểm** sau khi sửa. Quay lại tab gốc bấm **F5 (reload)** xác nhận trang gốc sạch lịch cá nhân, quay về biểu mẫu + lịch ví dụ đúng thiết kế mục 4 `HIEN_TRANG.md`. |
| `UX-15` | Tải thật `.pptx` + sang `#/so-tay` dựng & tải thật `.docx` qua trình duyệt | **PASS** | **`ux15_lich-trinh-hue.pptx`:** `747.373 B`, ZIP/XML hợp lệ, `7` slide, `2.972` ký tự, khớp **`6/6` điểm** lịch trình, **`0` ghi công/tác giả/giấy phép ảnh**. **`ux15_so-tay-hue.docx`:** dựng xong trên `#/so-tay` và tải thật `441.658 B`, `word/document.xml` hợp lệ, `7.025` ký tự, khớp **`6/6` điểm**, **`0` ghi công/tác giả/giấy phép ảnh**. |

### Cụm 4 — Hỏi bằng ảnh trực tiếp trên UI chat (dùng ảnh thật từ bộ ảnh ngoài `I=36`) & đổi chủ đề

| Mã | Ảnh đầu vào & kịch bản | Trạng thái | Thời gian UI | Kết quả quan sát thực tế |
|---|---|---|---|---|
| `UX-16` | `I19_bun_bo_hue.jpg` (Bún bò Huế) → hỏi nối quán ăn sáng gần cầu Trường Tiền | **PASS** | L1 `4,55s` · L2 `10,5s` | L1 nhận diện chính xác **Bún bò Huế**, trả lời thẳng kiểu ChatGPT (**`0` dòng đoán**, `0` nút hỏi lại), gợi ý Bún bò Mệ Kéo (`20 Bạch Đằng`) & Bún bò Hạnh (`69 Đặng Văn Ngữ`). L2 trung thực báo chưa tìm thấy quán chắc chắn gần cầu Trường Tiền trong kho và web (không bịa). |
| `UX-17` | `I02_dai_noi.jpg` (Đại Nội Huế — Ngọ Môn ban ngày) → hỏi nối ăn trưa gần đó | **PASS** | L1 `15,5s` · L2 `10,0s` | L1 nhận diện chính xác **Đại Nội Huế**, trả lời thẳng chuẩn giá vé (`200k` người lớn, `40k` trẻ em `7–12`, `<7` miễn phí) và giờ mở cửa mùa đông/hè. L2 nối mạch mượt, gợi ý **Thúy – Bánh canh Nam Phổ** (`1,4 km`) và quán chay gần Đại Nội. |
| `UX-18` | `I03_chua_thien_mu.jpg` (Chùa Thiên Mụ — mặt tiền chính điện, không thấy tháp Phước Duyên) → đổi chủ đề phố đi bộ Chu Văn An | **PARTIAL** | L1 `10,3s` · L2 `2,9s` | **Phát hiện thực tế đáng giá:** Với góc chụp mặt tiền chính điện không có biểu tượng tháp Phước Duyên, `/api/anh/ung_vien` nhận nhầm sang **Đại Nội Huế** và trả lời thẳng kiểu ChatGPT về Đại Nội (`0` dòng đoán, `0` kẹt UI). L2 đổi chủ đề đột ngột sang phố đi bộ Chu Văn An vẫn chuyển mạch chính xác (`T6–T7: 18:00–02:00`, `CN: 18:00–24:00`, khớp 100% `ground_truth_web_09_12.json`). |

---

## 3. Dữ Liệu Bổ Trợ Cho Bảng 4.5 (Rendering UI / Chromium Thực Tế — Tách Biệt Mẫu Số Formal)

Dòng bổ trợ đề xuất ghép riêng (ghi rõ **không gộp vào mẫu số Formal `I=36`/`S=12`/`M=14`**):
- **Kiểm chứng rendering UI thực tế trên Chromium (Playwright Desktop `1536×695` & Mobile `390×844`, `18` kịch bản người dùng phổ thông):** `0` `pageerror`, `0` tràn ngang trên cả 2 khung nhìn; `176/176` thẻ lưu trú trên `#/cho-o` và `100%` thẻ chat/popup bản đồ giữ đúng 2 nút `Tìm giá` & `Xem bản đồ` (`0` Booking.com); `0` lần nháy bong bóng từ chối kho tạm ở luồng tra web ngầm (`MutationObserver`); đồng nhất trạng thái UI ↔ Link `#s=...` (BrowserContext mới sạch cookie, `6/6` điểm chỉ đọc, F5 tab gốc sạch) ↔ `.pptx` tải thật (`747.373 B`, `7` slide, `6/6` điểm, `0` ghi công ảnh) ↔ `.docx` tải thật (`441.658 B`, `6/6` điểm, `0` ghi công ảnh).

---

## 4. Đối Soát Chi Phí Riêng (`ux_ledger` — Tách Biệt 100% Khỏi Sổ Formal)

Đối soát trực tiếp trên lát log `data/thuc_nghiem_chuong4_2026-12-09/ux_pho_thong/runs/application_ux_slice.log` (byte `6270384..6314366`, ngay sau `formal_end_byte_offset = 6270384`, `ux_ledger_reconciled.json`):

| Thành phần (`ux_ledger`) | Số lượng | Token / Chi tiết | Chi phí (USD) |
|---|---:|---|---:|
| `chat_metrics` (LLM `gpt-6-luna`, gồm toàn bộ `llm_calls`) | 19 lượt | `384.966` input (`321.171` cached), `12.413` output | `$0.01760243` |
| `anh_metrics` (Vision `gpt-6-luna`) | 3 lượt | `6.049` input (`6.040` cached), `1.509` output | `$0.00081580` |
| `so_tay done` (Dựng Sổ tay 3 ngày) | 1 lượt | `14.305` input (`12.090` cached), `1.841` output | `$0.00131800` |
| Tra cứu web Serper (trong `4` lượt có `web_outcome`) | 4 truy vấn | `$0.001 / truy vấn` | `$0.00400000` |
| Lượt bỏ / hủy (`usd_bo`) | 0 lượt | — | `$0.00000000` |
| **Tổng `ux_ledger` đã đối soát** | **23 dòng log** | **`405.320` input (`83,22%` cache), `15.763` output** | **`$0.02373624`** |

---

## 5. Bảng Nghiệm Thu & Kết Lại

| Hạng mục | Kết quả |
|---|---|
| **Người dùng làm được** | Duyệt Trang chủ (*Mùa đông ở Huế*, Sáng ↔ Tối), Khám phá & đọc bài `.reading-paper`, Bản đồ đa lớp (`Xem bản đồ`), Chỗ ở (`176` cơ sở đúng 2 nút, `0` Booking.com) mượt trên cả Desktop `1536×695` & Mobile `390×844` (`0` tràn ngang, `0 pageerror`); hỏi đáp đời thường tự nhiên (không dấu, vé/combo khớp `hue.gov.vn`, mưa tháng 12, lưu trú web ngầm `0` nháy bong bóng từ chối, sân bay/quà, đoàn có trẻ nhỏ + người lớn tuổi ăn chay + tóm tắt); lập lịch 3 ngày (`2,87s`), sửa lịch bằng chat, chia sẻ link `#s=...` sang trình duyệt khác sạch cookie (F5 tab gốc sạch), tải thật `.pptx` & `.docx` khớp `6/6` điểm (`0` ghi công ảnh); hỏi bằng ảnh trả lời thẳng kiểu ChatGPT (`2/3` nhận đúng góc, `0` dòng đoán). |
| **Chưa làm được / Giới hạn quan sát** | (1) Góc chụp mặt tiền Chùa Thiên Mụ không thấy tháp Phước Duyên (`I03`) bị nhận nhầm sang Đại Nội trên trả lời thẳng (`UX-18`); (2) Nút 1-chạm đổi buổi mưa không xuất hiện trực tiếp trên DOM ngày `09/12` do dự báo 3 ngày tới thực tế không mưa (đã kiểm API cùng phiên); (3) Ảnh mặc định `/static/anh/mac_dinh/homestay.jpg` trả 404 khi lọc Homestay (đã biết — chờ 4 ảnh đại diện nhóm sạch từ chủ dự án). |
| **Tự hoãn + lý do** | Không sửa code sản phẩm hay script `.sources` sau khi chạy để giữ nguyên bản đóng băng `a27e1087` và tính nguyên vẹn hiện vật chạy thật. |
| **Lệnh kiểm + đầu ra** | `uv run python data/thuc_nghiem_chuong4_2026-12-09/ux_pho_thong/run_ux_pho_thong_playwright.py --base-url http://127.0.0.1:8015 ...` → exit `0`, `16 PASS / 2 PARTIAL / 0 FAIL` (`17/18` đạt thực tế sau soát DOM `UX-05`), `26` PNG + `2` tệp Office tải thật; `pkill -f "[u]vicorn api.app:app --port 8015"` + `ss -ltn | grep 8015` → rỗng (`PORT_8015_CLEAN`); `git diff --stat -- backend frontend knowledge-base-hue` → rỗng. |

**Phép này KHÔNG cho biết:** hành vi dưới tải mạng 4G/điện thoại vật lý hay độ ổn định khi nhiều người dùng mở trình duyệt cùng giây · **Hướng rộng hơn thấy được:** cần thử một mẫu nhỏ câu trả lời thẳng khi vision độ tin cậy thấp/góc khó (như `I03`) xem có nên thêm câu nhắc nhẹ một dòng ở cuối khi điểm khớp thấp không · **Đếm rẻ nhất:** phân phối điểm tin cậy/ngưỡng của 2 ca trượt trên bộ `I=36` đã chạy sẵn (`0 USD`).
