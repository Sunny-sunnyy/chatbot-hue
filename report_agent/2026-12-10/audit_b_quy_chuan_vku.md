# KIỂM TOÁN ĐỘC LẬP QUY CHUẨN VKU (`675/QĐ`), HƯỚNG DẪN KN & ĐMST 2026 VÀ BÀI MẪU TRÀ MY

- **Thời điểm lập:** `10:12 10/12/2026` (`date`)
- **Người kiểm toán:** `@audit-quy-chuan` (ngữ cảnh độc lập, CHỈ ĐỌC, đối chiếu trực tiếp từ tài liệu gốc trong `tài liệu viêt bao cao/` và ảnh render thật tại `data/viet_bao_cao_datn/preview_vi/`, `data/viet_bao_cao_datn/qd675_pages/`).
- **Đối tượng kiểm toán:** `/home/minhhieu/hue_rag/tài liệu viêt bao cao/Bao_cao_DATN_Tieng_Viet_Pham_Minh_Hieu_22AD016.docx` (`106` trang PDF render thực tế, `6` sections, `715` đoạn văn, `37` bảng, `28` hình nhúng).
- **Chi phí API:** `0 USD`.

---

## TÓM TẮT KẾT QUẢ KIỂM TOÁN

| Giỏ | Mức độ | Số mục | Điểm mấu chốt cần xử lý |
|---|---|---:|---|
| **Giỏ 1** | **Vi phạm quy định VKU `675/QĐ` / lỗi định dạng–hiển thị nặng trên `.docx`** | **8** | 6 mục sai số trang ở Danh mục Bảng/Hình + **18/58 trường `TC` dính dấu backtick `` ` `` thô** (lỗi hỏng khi nhấn `F9` trong Word); `Sec 5` TLTK giữ footer tên tác giả + đánh số Ả Rập trái `675/QĐ tr.19, 25`; nội dung chính `87` trang vượt trần `40–70` trang của `675/QĐ` (cần chốt GVHD theo khung mở 2026); 3 công thức toán thiếu đánh số phải và còn cú pháp LaTeX `_{...}` thô; gãy từ giữa chữ nặng ở 5 bảng nhiều cột Ch.4; thiếu dòng `Nguồn:` + kiểu chữ caption chưa đúng `675/QĐ tr.24`; `Lời cảm ơn` thiếu số `i` và vắng trong Mục lục; xung đột APA 7th (2026) vs `[1]` (`675/QĐ`) cần chốt GVHD. |
| **Giỏ 2** | **Lệch mẫu Trà My hoặc trình bày chưa chuẩn nên sửa** | **8** | Header căn phải và rớt 2 dòng (`Generation` đứng lẻ mọi trang 1–87); `SaaS` đứng trước `S3` trong bảng viết tắt; bìa lệch nhãn/cỡ chữ `TÊN ĐỀ TÀI:` (`14 pt` vs `16 pt`) và cột thông tin lệch phải; Mục lục/DM Hình rơi lẻ 3–4 dòng sang trang `iv`/`xi`, thiếu chữ `"Trang"`, in đậm toàn bộ LOT/LOF, lỗi chấm dẫn `. .1`/`. .43`; `Heading 2` cỡ `13 pt` bằng `Heading 3`; lỗi dàn đều "sông trắng" (`PDF p.100`) và 4 dấu chấm `#s=....`; trang Nhận xét GVHD căn chữ ký lệch phải; 3 chi tiết nhỏ bị sót trong bản tóm tắt `01_quy_dinh_vku_675qd.md` của B. |
| **Giỏ 3** | **Gợi ý thẩm mỹ nhẹ** | **4** | Gỡ dòng ghi chú tự sự dưới tiêu đề TLTK (`P686`); tô nền nhẹ hàng tiêu đề bảng để dễ đọc; cân nhắc phóng to chữ trong `Hình 4.14` (BMC); thống nhất nhãn `HueRAG` ↔ `hue_rag` giữa văn xuôi và tiêu đề ảnh. |

> **Đánh giá chung về bản tóm tắt `01_quy_dinh_vku_675qd.md` của B:** B đọc đúng ~95% nội dung cốt lõi của Quyết định `675/QĐ-ĐHVH` (không đọc nhầm điều khoản lớn nào). Vấn đề chính nằm ở việc **sản phẩm `.docx` thực tế chưa tuân thủ đủ các quy chuẩn mà chính `01_quy_dinh_vku_675qd.md` và `DE_CUONG_VA_QUY_CHUAN_VKU.md` đã ghi**, đồng thời kế thừa một số thói quen không chuẩn từ bài mẫu Trà My.

---

## 1. BẢNG ĐỐI CHIẾU TỔNG QUAN THÔNG SỐ KỸ THUẬT (3 NGUỒN GỐC)

| Hạng mục | Quy định cứng VKU `675/QĐ` (đọc trực tiếp `qd675_pages/`) | Bài mẫu Trà My (`Báo cáo... (Tiếng Anh).docx` & `.pdf`) | Sản phẩm của B (`Bao_cao_DATN_Tieng_Viet_...docx` & `preview_vi/`) | Kết luận |
|---|---|---|---|---|
| **Khổ giấy** | A4 (`210 × 297 mm`), in 1 mặt `[675-qd tr.18]` | A4 (`21,01 × 29,72 cm`) | A4 (`21,00 × 29,70 cm`) | **ĐẠT** |
| **Lề trang (Margins)** | Trên `2`, Dưới `2`, Trái `3`, Phải `2 cm` `[675-qd tr.19]` | Sec 0 (bìa): `2-3-2-2 cm`; Sec 1 (nội dung): `2-2-3-2 cm` | Sec 0–1 (bìa): `2-2-2-2 cm`; Sec 2–5 (nội dung): `2-2-3-2 cm` | **ĐẠT** |
| **Font & Màu chữ thân bài** | `Times New Roman`, cỡ `13 pt`, đen `[675-qd tr.19]` | `docDefaults`: `sz=26` (`13 pt`), kế thừa font; thân bài có 12 run `Cardo`, 3 run `Roboto Mono`, 80 run xanh `#188038` | `100%` `Times New Roman` (`2950/2950` run), `100%` màu đen `#000000`; thân bài `Normal` cỡ `13 pt` (`2469` run, chỉ 12 run `12,5 pt` ở mục phụ) | **ĐẠT** (sạch hơn bài mẫu) |
| **Giãn dòng & phân đoạn** | Multiple **`1.3`**, phân đoạn **`6 pt`** `[675-qd tr.19]` | `docDefaults`: `line=312` (**Multiple `1.3`**), `after=120` (**`6 pt`**), `firstLine=288` (`0,51 cm`), `jc=both` | Style `Normal`: Multiple **`1.3`**, `after=6 pt`. Thực tế Ch.1–5: `216` đoạn `1.3`, `63` đoạn `1.2` (caption + công thức), `1` đoạn `1.25` (`P408` callout); `space_after`: `143` đoạn `6 pt`, `109` đoạn bullet `4 pt`, `26` caption hình `8 pt` | **ĐẠT CƠ BẢN** (xem G2-05) |
| **Phân cấp Heading 1–4** | H1 (`15–16 pt`, HOA, Đậm, Đứng, Giữa, đầu trang); H2 (`X.Y.` HOA, Đậm, Đứng); H3 (`X.Y.Z.` thường, Đậm, Đứng); H4 (`X.Y.Z.W.` thường, Đậm, Nghiêng); tối đa 4 chữ số; mỗi nhóm `≥ 2` mục `[675-qd tr.19, 23]` | H1 `16 pt` Bold Center; H2 Bold HOA; H3 Bold Title Case; H4 Bold (`a., b., ...`) | H1 `16 pt` HOA Đậm Đứng Giữa đầu trang; H2 `13 pt` HOA Đậm Đứng; H3 `13 pt` thường Đậm Đứng; H4 `13 pt` thường Đậm Nghiêng. **0** vi phạm `> 4` chữ số, **0** vi phạm quy tắc `≥ 2` mục con | **ĐẠT** (H2 cỡ `13 pt` xem G2-05) |
| **Header & Footer** | **Chỉ có từ Mở đầu → hết Kết luận**; `TNR 11 pt`, **in nghiêng**; Header trái *Tên đề tài* (1 dòng) có gạch dưới; Footer trái *Tên tác giả - Lớp ...*, phải *số trang* có gạch trên `[675-qd tr.25]` | Không dùng Header; Footer trái tên tác giả từ p.3 (`Acknowledgments`) đến hết p.130 (`References`) | Sec 4 (Ch.1–Ch.5): Header `TNR 11 pt` nghiêng **căn phải, tràn 2 dòng**; Footer `TNR 11 pt` đứng trái `Phạm Minh Hiếu - 22AD` + phải số trang. **Sec 5 (TLTK):** tắt Header nhưng **vẫn giữ Footer tên tác giả + gạch ngang** | **VI PHẠM** (G1-02, G2-01) |
| **Đánh số trang** | Bìa: không số. Phần đầu (`Lời cảm ơn` → `DM Hình`): **La Mã (`i, ii...`)** dưới phải. Phần chính (`Mở đầu` → `Kết luận`): **Ả Rập (`1, 2...`)**. **TLTK & Phụ lục: La Mã** `[675-qd tr.19–20]` | p.1–4 (Bìa, Cảm ơn, Nhận xét): không số; p.5–13 (`TOC`→`Exec Summary`): `i..ix`; p.14–130 (`Ch.1`→`References`): `1..117` | p.1–4 (Bìa, Cảm ơn, Nhận xét): không số; p.5–16 (`Mục lục`→`Tóm tắt`): `i..xii`; p.17–103 (`Ch.1`→`Ch.5`): `1..87`; **p.104–106 (`TLTK`): `88..90` (Ả Rập)** | **VI PHẠM `675/QĐ`** (G1-02, G1-08) |
| **Số trang** | **`40–70` trang** (từ Mở đầu đến hết Kết luận) `[675-qd tr.18]`. KN ĐMST 2026: `Title=1`, `Tóm tắt=1`, `Ch.1=5–7` (tổng bỏ trống) | Tổng `130` trang PDF (`13` phần đầu + `114` Ch.1–Ch.5 + `3` TLTK; Ch.1 = `8` tr.; Exec Summary = `2` tr.) | Tổng **`106` trang PDF** (`16` phần đầu + **`87` trang Ch.1–Ch.5** + `3` TLTK). Riêng `Title = 1`, `Tóm tắt = 1`, `Ch.1 = 5` (đạt KN ĐMST 2026) | **VƯỢT TRẦN `675/QĐ`** (G1-03) |
| **Bảng `tblHeader` / `cantSplit`** | Bảng dài qua nhiều trang thì mỗi dòng nằm gọn trên 1 trang `[675-qd tr.24]` | — | `35/35` bảng nội dung (`T03–T37`) đều bật **`tblHeader=True`** và **`cantSplit` `100%` số dòng** (`T01–T02` bảng bìa `cantSplit=6/6`) | **ĐẠT** (nhưng gãy từ cột hẹp, xem G1-06) |
| **Chuẩn trích dẫn & TLTK** | `675/QĐ tr.21–25`: đánh số `[1], [2]`, tách Tiếng Việt → Tiếng Anh, lùi `1 cm`, tên mục `DANH MỤC TÀI LIỆU THAM KHẢO`. **KN ĐMST 2026 Bảng I:** **`APA referencing`** | Trộn lẫn Harvard `[1]–[30]` và IEEE `[31]–[36]` | **100% APA 7th** (`29` nguồn, xếp ABC, hanging indent `1,27 cm`, trích `(Tác giả, Năm)`), tên mục `TÀI LIỆU THAM KHẢO` | **ĐẠT KN ĐMST 2026 / LỆCH `675/QĐ`** (G1-04) |

---

## 2. ĐỐI CHIẾU BẢNG I — HƯỚNG DẪN ĐỊNH HƯỚNG KN & ĐMST NĂM 2026 (KHOA KHMT)

Nguồn gốc đọc trực tiếp: `/home/minhhieu/hue_rag/tài liệu viêt bao cao/Hướng dẫn Báo cáo ĐATN Định hướng KN ĐMST năm 2026.docx` (Bảng I — *Cấu trúc đề xuất với Khóa luận tốt nghiệp thực hiện theo định hướng KN & ĐMST Khoa KHMT và Khoa KTMT & ĐT*).

| STT | Mục bắt buộc trong Bảng I (KN & ĐMST 2026) | Yêu cầu cốt lõi trong tài liệu gốc | Khung trang gốc | Hiện trạng trong `.docx` của B (`PDF p.`) | Đánh giá |
|---|---|---|---|---|---|
| 1 | **Trang tiêu đề** (*Title page*) | Tên đề tài, họ tên & mã SV, tên GVHD | `= 1 page` | `PDF p.1` (bìa chính) + `PDF p.2` (bìa phụ), đủ tên đề tài, SV, MSSV `22AD016`, GVHD `TS. Lê Thị Thu Nga` | **ĐẠT** (xem chỉnh nhẹ G2-03) |
| 2 | **Trang nội dung** (*Content page*) | Mục lục chương/mục/tiểu mục đánh số `1.1.1, 1.1.2...`, Danh mục bảng, Danh mục hình | *Trống* | `PDF p.5–8` (`Mục lục`, `i–iv`), `p.9–11` (`Viết tắt`, `v–vii`), `p.12–13` (`DM Bảng`, `viii–ix`), `p.14–15` (`DM Hình`, `x–xi`) | **LỖI SỐ TRANG & `TC` FIELD** (G1-01, G2-04) |
| 3 | **Tóm tắt** (*Executive summary*) | Summary, methodology, findings, recommendations | `= 1 page` | `PDF p.16` (tr. `xii`), trọn vẹn **1 trang**, đủ 4 đoạn (bối cảnh → giải pháp → kết quả đo → mô hình kinh doanh & hạn chế) | **ĐẠT** (có lỗi nhỏ `#s=....`, G2-06) |
| 4 | **Chương 1. Giới thiệu** (*Introduction*) | Lý do chọn đề tài; Mục tiêu tổng quát & cụ thể + đóng góp; Đối tượng, phạm vi, giới hạn, môi trường; Ý nghĩa thực tiễn & khả năng mở rộng startup | **`5–7 pages`** | `PDF p.17–21` (tr. `1–5`), đúng **`5` trang**, đủ 4 khối (`1.1`–`1.4`) + `1.3.4` Phương pháp thực hiện (phủ thêm `675/QĐ tr.23`) + `1.5` Tổng kết | **ĐẠT** |
| 5 | **Chương 2. Tổng quan tài liệu và Cơ sở lý thuyết** | Tổng quan lĩnh vực & thị trường; Khảo sát & so sánh sản phẩm liên quan; Phân tích **SWOT / PESTEL / Porter 5 Forces**; Xác định yêu cầu hệ thống; Cơ sở lý thuyết | *Trống* | `PDF p.22–37` (tr. `6–21`, `16` trang), đủ cả 5 khối (`2.1`–`2.5`, có đủ cả PESTEL `Bảng 2.3`, Porter `Bảng 2.4`, SWOT `Bảng 2.5`, Yêu cầu `Bảng 2.6–2.9`, Lý thuyết RAG/BM25/RRF/NLI/Lean Startup/BMC) + `2.6` Tổng kết | **ĐẠT** (công thức mục `2.5.3` xem G1-05) |
| 6 | **Chương 3. Thiết kế và phát triển sản phẩm** | Kiến trúc hệ thống (System / API / Cloud architecture); Thiết kế CSDL / chức năng / giao diện UI/UX; Mô tả công nghệ sử dụng; Xây dựng MVP (chức năng cốt lõi / bản thử / giá trị nổi bật) | *Trống* | `PDF p.38–67` (tr. `22–51`, `30` trang), đủ cả 4 khối (`3.1` MVP, `3.2` Kiến trúc 4 lớp + RAG/Agent + AWS 3 tầng, `3.3` Use Case/Sequence/24 API/UI-UX, `3.4` Qdrant/4 bảng JSON/SQLite WAL, `3.5` Công nghệ sử dụng) + `3.6` Tổng kết | **ĐẠT** |
| 7 | **Chương 4. Triển khai và mô hình kinh doanh** | Kết quả triển khai (ảnh hệ thống, demo, case study); Thử nghiệm & đánh giá; Phân tích hiệu quả (tiết kiệm thời gian, tăng hiệu suất, giảm chi phí, tăng độ chính xác); Định hướng KN & ĐMST (**Lean Startup / BMC / Design Thinking**) | *Trống* | `PDF p.68–99` (tr. `52–83`, `32` trang), đủ cả 4 khối (`4.1` Demo 10 hình thật + Chromium; `4.2` Thực nghiệm 4 trục `Bảng 4.1–4.9` + `Hình 4.11–4.13`; `4.3` Design Thinking, Lean Startup, BMC 9 khối `Hình 4.14`, Unit Economics `Bảng 4.10`) + `4.4` Tổng kết | **ĐẠT NỘI DUNG / LỖI BẢNG RỘNG** (G1-06) |
| 8 | **Chương 5. Kết luận và Kiến nghị** | Kết quả chính / Giá trị đổi mới / Tính ứng dụng; Hạn chế; Kiến nghị & Lộ trình sản phẩm (*Product Roadmap*) | *Trống* | `PDF p.100–103` (tr. `84–87`, `4` trang), đủ 3 khối (`5.1`, `5.2`, `5.3` kèm `Hình 5.1` lộ trình 3 giai đoạn) | **ĐẠT** |
| 9 | **Reference list** | **APA referencing** | *Trống* | `PDF p.104–106` (tr. `88–90`, `3` trang), `29` tài liệu chuẩn APA 7th | **ĐẠT KN ĐMST / XEM G1-02, G1-04** |
| 10 | **Appendices** | Tài liệu bổ sung *(nếu có)* | *Trống* | Không có mục Phụ lục | **CHẤP NHẬN** (xem G2-07 nếu cần nén thân bài `≤ 70` trang) |

---

## 3. PHÂN TÍCH CHI TIẾT THEO 3 GIỎ

### GIỎ 1 — VI PHẠM QUY ĐỊNH VKU `675/QĐ` / LỖI ĐỊNH DẠNG–HIỂN THỊ NẶNG TRÊN `.docx` (8 mục)

#### G1-01. Sai số trang ở 6 mục trong `DANH MỤC BẢNG BIỂU` & `DANH MỤC HÌNH VẼ` + 18/58 trường `TC` dính dấu backtick Markdown thô
- **Nguồn quy chuẩn:** `675/QĐ` Mẫu 3 mục `3.2`–`3.3` (`qd675_pages/page-21.png`) và `Hướng dẫn KN & ĐMST 2026` Bảng I (`Content page`).
- **Bằng chứng cụ thể trong `.docx` & `preview_vi/`:**
  1. Đối chiếu toàn bộ `172` mục trong `MỤC LỤC` (`P053–P166`), `DANH MỤC BẢNG BIỂU` (`P170–P201`) và `DANH MỤC HÌNH VẼ` (`P203–P228`) với bản PDF render thật (`preview_vi/Bao_cao_DATN_Tieng_Viet_Pham_Minh_Hieu_22AD016.pdf`): phần `MỤC LỤC` khớp `100%` (`0` sai), nhưng **Danh mục Bảng và Danh mục Hình sai số trang 6 mục**:
     - `Bảng 2.4` (`P173`, `preview_vi/page-012.png` tr. `viii`): ghi trang **`10`**, thực tế caption & bảng nằm trọn ở trang **`11`** (`preview_vi/page-027.png`).
     - `Bảng 2.5` (`P174`, `preview_vi/page-012.png` tr. `viii`): ghi trang **`11`**, thực tế nằm ở trang **`12`** (`PDF p.28`).
     - `Bảng 2.8` (`P177`, `preview_vi/page-012.png` tr. `viii`): ghi trang **`16`**, thực tế nằm ở trang **`17`** (`PDF p.33`).
     - `Bảng 3.10` (`P188`, `preview_vi/page-012.png` tr. `viii`): ghi trang **`40`**, thực tế nằm ở trang **`41`** (`preview_vi/page-057.png`).
     - `Hình 4.11` (`P224`, `preview_vi/page-014.png` tr. `x`): ghi trang **`65`**, thực tế nằm ở trang **`66`** (`preview_vi/page-082.png`).
     - `Hình 4.12` (`P225`, `preview_vi/page-015.png` tr. `xi`): ghi trang **`67`**, thực tế nằm ở trang **`69`** (`preview_vi/page-085.png` — **lệch 2 trang**).
  2. Kiểm tra XML cho thấy B không dùng `Insert Caption` (`0` trường `SEQ`), mà dùng 58 trường `TC` (`TOC \h \z \f T` và `\f F`). Trong đó **18/58 trường `TC`** chứa dấu backtick Markdown thô (ví dụ: `P317`: ``TC "...hệ thống `HueRAG`"``; `P372`: ``TC "...mốc mã nguồn `a27e1087`"``; `P469`: ``TC "...dựng `.pptx`..."``; `P486`: ``TC "...(`UC-01` đến `UC-07`)"``; `P591/P601/P608/P615`: `` `Q = 80` ``, `` `M = 14` ``, `` `I = 36` ``, `` `S = 12` ``, `` `T_total` ``). Khi GVHD hoặc sinh viên mở Word và nhấn `F9` (`Update Field`) để cập nhật lại danh mục, Word sẽ in toàn bộ dấu `` ` `` thô lên Danh mục Bảng biểu!
- **Khuyến nghị sửa:** Loại bỏ toàn bộ ký tự `` ` `` khỏi chuỗi `TC` khi build `.docx` (hoặc chuyển sang `Insert Caption` + `SEQ`), sau đó cập nhật lại số trang danh mục theo đúng kết quả phân trang cuối cùng của Word/LibreOffice.

#### G1-02. Vi phạm quy định Footer & Đánh số trang La Mã ở phần `TÀI LIỆU THAM KHẢO` (`Sec 5`)
- **Nguồn quy chuẩn:** `675/QĐ` Mẫu 3 mục `II.1` (`qd675_pages/page-19.png`): *"Số trang đánh ở phải, bên dưới, bắt đầu từ mở đầu đến hết kết luận. Tài liệu tham khảo và phụ lục không ghi số trang mà đánh số La Mã"*; Mẫu Mục lục (`qd675_pages/page-20.png`) đánh số `DANH MỤC TÀI LIỆU THAM KHẢO` là `vi`; mục `9` (`qd675_pages/page-25.png`): *"Chỉ ghi tên đề tài, tên tác giả và lớp trong phần nội dung của ĐA, KLTN (từ phần Mở đầu đến hết phần Kết luận)"*.
- **Bằng chứng cụ thể:** Trên `Sec 5` (`P685–P715`, `preview_vi/page-104.png`..`page-106.png`):
  - Header đã được tắt, nhưng **Footer vẫn giữ nguyên `Phạm Minh Hiếu - 22AD` kèm đường kẻ ngang** (`pBdr=True`) — vi phạm trực tiếp `675/QĐ tr.25`.
  - Số trang đặt `w:pgNumType fmt="decimal"`, in **`88`, `89`, `90`** (số Ả Rập) thay vì số La Mã nối tiếp (`xiii`, `xiv`, `xv`) theo `675/QĐ tr.19–20`.
- **Khuyến nghị sửa:** Gỡ dòng `Phạm Minh Hiếu - 22AD` và đường kẻ ngang ở Footer `Sec 5`; đổi `pgNumType` của `Sec 5` sang `lowerRoman` bắt đầu từ `xiii` (trừ khi GVHD xác nhận cho phép đánh Ả Rập liên tục như bài mẫu Trà My `PDF p.128–130`).

#### G1-03. Độ dài phần nội dung chính (`87` trang) vượt trần `40–70` trang của `675/QĐ`
- **Nguồn quy chuẩn:** `675/QĐ` Mẫu 3 mục `II.1` (`qd675_pages/page-18.png`): *"ĐA, KLTN được trình bày từ 40 đến 70 trang giấy A4 (từ mở đầu đến hết phần kết luận)"*. Trong khi đó, `Hướng dẫn KN & ĐMST 2026` Bảng I bỏ trống trần tổng số trang cho Khoa KHMT (chỉ giới hạn `Title = 1`, `Executive summary = 1`, `Chương 1 = 5–7 pages`), và bài mẫu Trà My dài `114` trang từ Ch.1 đến hết Ch.5 (`130` trang tổng).
- **Bằng chứng cụ thể:** Phân bổ trang đo từ `preview_vi/Bao_cao_DATN_Tieng_Viet_Pham_Minh_Hieu_22AD016.pdf`:
  - Phần đầu (`PDF p.1–16`): `16` trang (Bìa chính `1`, Bìa phụ `1`, Lời cảm ơn `1`, Nhận xét GVHD `1`, Mục lục `4`, Viết tắt `3`, DM Bảng `2`, DM Hình `2`, Tóm tắt `1`).
  - Nội dung chính (`PDF p.17–103`, tr. `1–87`): **`87` trang** (Ch.1 = `5` tr. [đạt `5–7`], Ch.2 = `16` tr., Ch.3 = `30` tr., Ch.4 = `32` tr., Ch.5 = `4` tr.) — **vượt `17` trang (+24,3%) so với mức tối đa `70` trang của `675/QĐ`**.
  - Tài liệu tham khảo (`PDF p.104–106`): `3` trang.
- **Khuyến nghị sửa:** Bắt buộc hỏi xác nhận GVHD xem Khoa KHMT áp khung mở theo `Hướng dẫn KN & ĐMST 2026` + bài mẫu Trà My (giữ nguyên ~87 trang) hay áp cứng `≤ 70` trang theo `675/QĐ` (khi đó cần dời các bảng dài như `Bảng 2.7`, `Bảng 3.11`, `Bảng 4.9` sang Phụ lục và ghép gọn 10 ảnh giao diện Ch.4).

#### G1-04. Xung đột chuẩn trích dẫn `APA 7th` (2026) vs đánh số `[1]` phân ngôn ngữ (`675/QĐ`) và sai tiêu đề mục TLTK
- **Nguồn quy chuẩn:**
  - `Hướng dẫn KN & ĐMST 2026` Bảng I hàng 9 ghi **`APA referencing`**.
  - `675/QĐ` Mẫu 3 mục `3.4` & `7` (`qd675_pages/page-21.png`, `22.png`, `24.png`, `25.png`) quy định trích ngoặc vuông `[15, tr. 314-315]`, tách **Tiếng Việt trước — Tiếng Anh sau**, lùi dòng 2 vào `1 cm`, và tiêu đề mục là **`DANH MỤC TÀI LIỆU THAM KHẢO`** (`tr.19, 20, 22`).
- **Bằng chứng cụ thể:** Bản `.docx` của B (`P685–P715`, `preview_vi/page-104.png`–`106.png`) dùng **100% APA 7th** (`29` tài liệu, xếp chung Việt–Anh theo ABC, hanging indent `1,27 cm`) và đặt tiêu đề `TÀI LIỆU THAM KHẢO` (thiếu chữ `DANH MỤC`).
- **Khuyến nghị sửa:** Đổi tiêu đề `P685` thành `DANH MỤC TÀI LIỆU THAM KHẢO` đúng `675/QĐ tr.19, 20, 22`; đồng thời xác nhận với GVHD về việc áp dụng `APA 7th` theo `Hướng dẫn KN & ĐMST 2026` (khuyến nghị giữ APA 7th vì là hướng dẫn chuyên biệt mới hơn năm 2026, nhưng cần GVHD gật đầu).

#### G1-05. Công thức toán học không đánh số bên phải theo `675/QĐ` và còn ký tự LaTeX/ASCII thô (`_{...}`, `q_i`, `pass^3`)
- **Nguồn quy chuẩn:** `675/QĐ` Mẫu 3 mục `6` (`qd675_pages/page-23.png`, `24.png`): *"Việc đánh số thứ tự của bảng biểu, hình vẽ, công thức phải gắn với số thứ tự của chương... Số thứ tự của công thức được ghi ở bên phải của công thức, in thường và khoảng cách đến mép phải của văn bản phải như nhau trong toàn bộ ĐA, KLTN."*
- **Bằng chứng cụ thể:**
  - 3 dòng công thức độc lập (`P351` BM25, `P354` RRF ở `preview_vi/page-036.png` tr. `20`; `P398` RRF lặp lại ở Ch.3 tr. `26`) đều **không có số thứ tự `(2.1)`, `(2.2)`, `(3.1)` căn phải**.
  - Cả 3 dòng để nguyên chuỗi LaTeX thô **`∑_{i=1..n}`** và **`∑_{r ∈ R}`** hiển thị rõ trên `preview_vi/page-036.png`.
  - Văn xuôi `P350` (`preview_vi/page-036.png`) để thô `f(q_i, D)` và `IDF(q_i)` (không chỉ số dưới `qᵢ`); `7` đoạn thân bài (`P252`, `P599` Heading 3 `4.2.4`, `P600`, `P601` caption `Bảng 4.5`, `P605`,...) và `6` ô bảng (`T27`, `T31`, `T35` — nhìn rõ trên `preview_vi/page-086.png`) viết thô **`pass^3`** thay vì chỉ số trên `pass³`.
- **Khuyến nghị sửa:** Dùng Word Equation (OMML) hoặc bảng 2 cột không viền để căn giữa công thức và căn phải số hiệu `(2.1)`, `(2.2)` (không cần lặp lại nguyên công thức RRF ở `P398`, chỉ dẫn chiếu *"Công thức (2.2)"*); sửa toàn bộ `q_i` → `qᵢ` và `pass^3` → `pass³` (superscript thật).

#### G1-06. Lỗi gãy từ giữa chữ nặng ở 5 bảng nhiều cột (`8–10` cột) tại Chương 4
- **Nguồn quy chuẩn:** `675/QĐ` Mẫu 3 tr.18 (*"trình bày ngắn gọn, rõ ràng, mạch lạc, sạch sẽ"*) và tr.19, 24 (cho phép bảng rộng/xoay ngang đầu bảng về phía lề trái).
- **Bằng chứng cụ thể (đã soi mắt thật trên `preview_vi/`):** Tất cả bảng trong `.docx` dùng `tblW=('0', 'auto')` khiến LibreOffice/Word tự bóp cột hẹp gây gãy vụn hàng loạt từ tiếng Anh và định danh kỹ thuật:
  - `Bảng 4.2` (`T27`, `preview_vi/page-081.png` tr. `65`): `lap_lich_tu_do=Tr` / `ue,`, `bang_quan_lich_v` / `5,`.
  - `Bảng 4.3` (`T28`, `T29`, `preview_vi/page-081.png`, `082.png` tr. `65–66`): `dense_bm25` / `_rrf`, `native_hybri` / `d_rrf`, tiêu đề cột `Accuracy / Completen` / `ess`, dấu trừ treo cuối dòng `ΔComp = -` / `0,175 [-` / `0,35, -` / `0,025]`.
  - `Bảng 4.4` (`T30`, `preview_vi/page-084.png` tr. `68`): **cả 5/5 nhóm ở cột 1 bị gãy từ thô** — `(corpus_answ` / `erable)`, `(web_answera` / `ble)`, `(unanswerabl` / `e)`, `(dynamic_dat` / `a)`, `(out_of_scope` / `)`.
  - `Bảng 4.5` (`T31`, `preview_vi/page-086.png` tr. `70`): `INCOMPL` / `ETE)`, `(M_01=[T,T` / `,T];`, `(M_11,M_1` / `3=[F,F,F])`, `(M_02,04,0` / `7,09,12)`.
  - `Bảng 4.7` phần 2 (`T34`, `preview_vi/page-090.png` tr. `74`): `(evaluation_ledg` / `er)`.
- **Khuyến nghị sửa:** Thiết lập `w:tblLayout w:type="fixed"` kèm độ rộng cột chuẩn theo `16 cm` vùng in (hoặc chuyển `Bảng 4.3`, `Bảng 4.5`, `Bảng 4.7` sang trang ngang `Landscape` đúng `675/QĐ tr.19`); bỏ các mã `snake_case` dài trong cột hẹp (ví dụ cột 1 `Bảng 4.4` chỉ cần ghi tên tiếng Việt gọn *"Kho đủ"*, *"Web trả lời được"*, *"Thiếu dữ kiện / sai tiền đề"*, *"Dữ liệu động 09/12"*, *"Ngoài phạm vi (OOS)"*).

#### G1-07. Thiếu dòng trích nguồn `Nguồn:` dưới bảng/hình dẫn liệu ngoài, sai kiểu chữ caption `675/QĐ tr.24` và tách đôi `Bảng 4.3` / `Bảng 4.7` không đánh số riêng
- **Nguồn quy chuẩn:** `675/QĐ` Mẫu 3 mục `6` (`qd675_pages/page-23.png`, `24.png`): *"Mọi đồ thị, bảng biểu lấy từ các nguồn khác phải được trích dẫn đầy đủ, ví dụ: 'Nguồn: Bộ Tài chính 1996'. ... Số thứ tự và tên của bảng biểu được ghi ngay phía trên bảng, in thường và canh chính giữa bảng. Số thứ tự và tên của hình vẽ ghi ngay phía dưới hình, in thường và ở giữa hình. ... Phải sử dụng cùng kiểu chữ và loại chữ cho số thứ tự và tên của tất cả các bảng biểu trong toàn bộ ĐA, KLTN. Quy định này cũng được áp dụng cho hình vẽ và công thức."*
- **Bằng chứng cụ thể:**
  1. Toàn bộ `.docx` có **`0` dòng `Nguồn:`** bên dưới bảng/hình. Các bảng/hình tổng hợp từ nguồn ngoài hoặc khung lý thuyết của tác giả khác (`Bảng 2.1` số liệu TP. Huế, `Bảng 2.2` đối thủ, `Bảng 2.3` PESTEL, `Bảng 2.4` Porter 2008, `Hình 2.1`, `Hình 4.14` khung BMC Osterwalder & Pigneur 2010) cần có dòng `Nguồn: ...` chuẩn ngay dưới bảng/hình.
  2. Kiểu chữ caption: `Bảng X.Y.` in **Đậm đứng** + tên bảng **Thường đứng** (`P287`..`P652`), còn `Hình X.Y.` in **Đậm nghiêng** + tên hình **Thường nghiêng** (`P291`..`P680`) — lệch quy định *"in thường"* và chưa đồng nhất kiểu chữ giữa Bảng và Hình của `675/QĐ tr.24`.
  3. `Bảng 4.3` (`T28` + `T29`, `preview_vi/page-081.png`–`082.png`) và `Bảng 4.7` (`T33` + `T34`, `preview_vi/page-089.png`–`090.png`) mỗi bảng thực chất là **2 bảng độc lập khác hẳn cấu trúc cột** nhưng lại gắn chung 1 số hiệu rồi chèn dòng chữ nghiêng *"Phần tiếp theo của Bảng 4.3..."* / *"Phần tiếp theo của Bảng 4.7..."* (chưa kể `T28` còn bị rớt đúng 1 dòng cuối `sparse_only` sang trang `66` rồi mới tới `T29`). Nên tách rõ thành `Bảng 4.3a` / `Bảng 4.3b` và `Bảng 4.7a` / `Bảng 4.7b` (hoặc đánh số liên tục `Bảng 4.3..4.12`).

#### G1-08. `Lời cảm ơn` thiếu số trang La Mã (`i`) và vắng mặt trong `MỤC LỤC` (trái `675/QĐ tr.19–20`)
- **Nguồn quy chuẩn:** `675/QĐ` Mẫu 3 mục `2.1`–`2.2` (`qd675_pages/page-19.png`, `20.png`): `Lời cảm ơn` đặt ngay sau Trang phụ bìa, đánh số trang La Mã **`i`**, và xuất hiện ở dòng đầu `MỤC LỤC` (`Lời cảm ơn ... i`, `Mục lục ... ii`, `Danh mục ký hiệu/viết tắt ... iii`, `Danh mục bảng ... iv`, `Danh mục hình vẽ, đồ thị ... v`).
- **Bằng chứng cụ thể:** `LỜI CẢM ƠN` (`P023–P030`, `preview_vi/page-003.png`) và `NHẬN XÉT CỦA GIẢNG VIÊN HƯỚNG DẪN` (`P031–P051`, `preview_vi/page-004.png`) nằm ở `Sec 2` **không đánh số trang**, và cả hai đều **vắng mặt trong `MỤC LỤC`** (`preview_vi/page-005.png` bắt đầu từ `DANH MỤC CÁC CHỮ VIẾT TẮT ... v`, còn chính `MỤC LỤC` nằm ở trang `i` nhưng không tự liệt kê). *(Lưu ý: B làm theo bài mẫu Trà My `PDF p.3–5`; cần thống nhất với GVHD xem bám `675/QĐ tr.20` hay giữ theo mẫu Trà My).*

---

### GIỎ 2 — LỆCH MẪU TRÀ MY HOẶC TRÌNH BÀY CHƯA CHUẨN NÊN SỬA (8 mục)

#### G2-01. Header căn PHẢI, tràn 2 dòng với 1 chữ `"Generation"` đứng trơ trên mọi trang `1–87` + Footer không in nghiêng
- **Nguồn:** `675/QĐ` Mẫu 3 mục `9` (`qd675_pages/page-25.png`): Header *"Tên đề tài"* và Footer *"Tên tác giả - Lớp ..."* đều **căn trái**, **in nghiêng**, `Times New Roman 11 pt`, gọn trên **1 dòng**.
- **Bằng chứng cụ thể (`Sec 4`, `preview_vi/page-017.png`, `038.png`, `068.png`, `100.png`):**
  - Header đặt `align=RIGHT (2)` với chuỗi 101 ký tự nên bị rớt 2 dòng liên tục suốt 87 trang: dòng 2 chỉ có độc 1 chữ `Generation`, làm sát khít tiêu đề chương (`CHƯƠNG 1. GIỚI THIỆU`...) ngay bên dưới đường kẻ ngang.
  - Footer `Phạm Minh Hiếu - 22AD` in đứng (`italic=False`), không đồng bộ với Header in nghiêng (`italic=True`) và mẫu tr.25.
- **Khuyến nghị sửa:** Chuyển Header sang **căn trái**, rút gọn vừa 1 dòng (cỡ `10–10,5 pt` hoặc rút gọn *"...dựa trên RAG"* nếu GVHD đồng ý), đồng nhất in nghiêng cho cả Header và Footer, tăng nhẹ `header_distance` hoặc khoảng cách dưới gạch chân Header.

#### G2-02. Lỗi sắp xếp ABC (`SaaS` trước `S3`) trong `DANH MỤC CÁC CHỮ VIẾT TẮT` (`T03`, `PDF p.9–11`)
- **Nguồn:** `675/QĐ` Mẫu 3 mục `3.1` (`qd675_pages/page-20.png`, `21.png`): xếp thứ tự ABC của chữ viết tắt, chỉ viết tắt từ/thuật ngữ dùng nhiều lần. Mẫu Trà My (`PDF p.11`) gọn 1 trang `20` mục, 3 cột `No. | Abbreviation | Full Term`.
- **Bằng chứng cụ thể (`T03`, 54 mục, trải 3 trang `v–vii`):**
  - Dòng 40 `SaaS` đặt trước dòng 41 `S3` (sai thứ tự ABC/alphanumeric: `S3` phải đứng trước `SaaS`). *(Cặp dòng 11 `ĐATN` trước dòng 12 `E2E` là ĐÚNG theo bảng chữ cái tiếng Việt).*
  - Có một số từ viết tắt thông dụng không cần thiết (`AI`, `QR`, `TLTK`, `URL`, `USD`); rút gọn bớt và thêm cột `STT` sẽ giúp bảng gọn xuống ~1,5–2 trang sắc sảo hơn.

#### G2-03. Chi tiết Trang bìa chính (`PDF p.1`) và Trang phụ bìa (`PDF p.2`) lệch nhẹ `675/QĐ tr.17–18` & cân đối cột bảng bìa
- **Nguồn:** `675/QĐ` Mẫu 3 mục `I.1`–`I.2` (`qd675_pages/page-17.png`, `18.png`) và mẫu Trà My (`PDF p.1–2`).
- **Bằng chứng cụ thể (`P001–P021`, `T01–T02`, `preview_vi/page-001.png`, `002.png`):**
  - `TÊN ĐỀ TÀI:` (`P007`, `P018`) đang cỡ **`14 pt`** thay vì **`16 pt`** theo `675/QĐ tr.17–18`.
  - Nhãn khối thông tin dùng `Sinh viên thực hiện:` / `Giảng viên hướng dẫn:` thay vì `Họ và tên sinh viên:` / `Người hướng dẫn:` của `675/QĐ tr.17–18` (riêng việc bổ sung `Mã sinh viên: 22AD016` là **đúng** yêu cầu `Hướng dẫn KN & ĐMST 2026`).
  - Khung bìa dùng viền nét đôi (`675/QĐ` là viền nét đơn; mẫu Trà My không viền), thêm dòng `ĐẠI HỌC ĐÀ NẴNG` (cả `675/QĐ` và mẫu Trà My đều bắt đầu từ tên Trường), và bỏ gạch chân dưới `KHOA KHOA HỌC MÁY TÍNH`.
  - Trên `preview_vi/page-001.png`–`002.png`, cột trái của bảng `T01`/`T02` quá rộng làm phần giá trị (`Phạm Minh Hiếu`, `22AD016`...) bị đẩy lệch hẳn sang nửa phải trang. Ngoài ra cần Hiếu tự đối chiếu sổ đào tạo cho dòng `Ngành:` và `Chuyên ngành:` hiện đang ghi trùng y hệt nhau (`Khoa học dữ liệu và Trí tuệ nhân tạo`).

#### G2-04. Bố cục `MỤC LỤC`, `DANH MỤC BẢNG BIỂU`, `DANH MỤC HÌNH VẼ` chưa gọn (rơi lẻ trang `iv` & `xi`, thiếu chữ `"Trang"`, in đậm toàn bộ LOT/LOF, lỗi chấm dẫn)
- **Nguồn:** `675/QĐ` Mẫu 3 tr.20–21 (`qd675_pages/page-20.png`, `21.png`) và mẫu Trà My (`PDF p.5–10`).
- **Bằng chứng cụ thể (`preview_vi/page-005.png`, `008.png`, `012.png`, `014.png`, `015.png`):**
  - Thiếu chữ **`Trang`** căn phải ở đầu `MỤC LỤC` (`675/QĐ tr.20`).
  - `MỤC LỤC` tràn đúng **3 dòng cuối** sang trang `iv` (`preview_vi/page-008.png`, trống ~85% trang); `DANH MỤC HÌNH VẼ, ĐỒ THỊ` tràn đúng **4 dòng cuối** sang trang `xi` (`preview_vi/page-015.png`, trống ~80% trang). Chỉ cần giảm nhẹ `space_before/after` của các mục lục từ `30/50 twips` xuống `15/30 twips` (hoặc gỡ in đậm) là `MỤC LỤC` gọn trọn 3 trang `i–iii` và `DM Hình` gọn trọn 1–1,5 trang!
  - Toàn bộ dòng trong `DANH MỤC BẢNG BIỂU` và `DANH MỤC HÌNH VẼ` đang in **Đậm (`Bold 12.5 pt`)**, trái với `675/QĐ tr.21` và mẫu Trà My (in thường).
  - Lỗi chấm dẫn sát số trang ở dòng dài: `1.1.2. ... tổng quát. .1` (`page-005.png`), `Hình 3.3. ... Qdrant...27` và `Hình 3.8. ... trích dẫn. .43` (`page-014.png`).

#### G2-05. `Heading 2` cỡ `13 pt` bằng `Heading 3` (lệch `DE_CUONG_VA_QUY_CHUAN_VKU.md`) và thụt đầu dòng `0,51 cm` nông
- **Nguồn:** `675/QĐ` tr.19, 23 (yêu cầu khác cấp phải phân biệt rõ kiểu trình bày, phân đoạn `6 pt`); `DE_CUONG_VA_QUY_CHUAN_VKU.md` dòng 21–22 (cam kết `Heading 2 = 14 pt`, thụt đầu dòng `1,0–1,27 cm`).
- **Bằng chứng cụ thể:** Style `Heading 2` trong `.docx` đang đặt `13 pt` (bằng `Heading 3` và thân bài `Normal`, chỉ khác viết HOA); thụt đầu dòng thân bài đặt `0,51 cm` (chép từ `288 twips` của mẫu Trà My thay vì `1,0–1,27 cm` chuẩn tiếng Việt). Ngoài ra `109` đoạn bullet dùng `space_after = 4 pt` thay vì `6 pt`.

#### G2-06. Lỗi dàn đều `Justify` tạo "sông trắng" khi gặp tên bảng `snake_case` dài (`PDF p.100`) và lỗi 4 dấu chấm `#s=....` (`P231`, `P251`)
- **Bằng chứng cụ thể:**
  - `preview_vi/page-100.png` (tr. `84`, mục `5.1`, ý `1.`, dòng 6): dòng `có    tọa    độ    thực,    bang_quan_lich_v5    467    quán    ăn,` bị kéo giãn khoảng trắng rất xấu vì định danh 29 ký tự `bang_luu_tru_lich_v8_homestay` không ngắt dòng được. (Có thể xử lý bằng cách chèn zero-width space `\u200b` sau dấu `_` trong tên định danh dài hoặc diễn đạt lại câu).
  - `P231` (`Tóm tắt đề tài`, `preview_vi/page-016.png`) và `P251` (`1.2.2`, tr. `2`): chuỗi `#s=....` thừa 1 dấu chấm (4 dấu chấm liên tiếp).

#### G2-07. Trang `NHẬN XÉT CỦA GIẢNG VIÊN HƯỚNG DẪN` (`PDF p.4`) căn chữ ký lệch phải, thiếu họ tên GVHD + chưa tách Phụ lục
- **Nguồn:** `675/QĐ` Mẫu 3 tr.19 (không đóng trang Nhận xét GVHD vào báo cáo; là Mẫu 4.1 riêng) vs bài mẫu Trà My (`PDF p.4`, có `SUPERVISOR'S COMMENTS` với cụm chữ ký căn giữa phía phải và in sẵn tên GVHD `Dr. Dang Van Cuong`).
- **Bằng chứng cụ thể (`preview_vi/page-004.png`):** Cụm `Đà Nẵng, ngày ..... tháng ..... năm 2026 / GIẢNG VIÊN HƯỚNG DẪN / (Ký và ghi rõ họ tên)` đang căn phải sát mép (`align=RIGHT`) và bỏ trống tên GVHD phía dưới. Nên dùng bảng 2 cột không viền để căn giữa khối chữ ký ở nửa phải trang và ghi sẵn `TS. Lê Thị Thu Nga` phía dưới đúng mẫu Trà My.

#### G2-08. 3 chi tiết trình bày nhỏ bị bỏ sót trong bản tóm tắt `01_quy_dinh_vku_675qd.md` của B
- Đối chiếu trực tiếp từng trang scan gốc `data/viet_bao_cao_datn/qd675_pages/page-05.png`, `07`, `08`, `17`–`25` với `01_quy_dinh_vku_675qd.md`:
  1. `page-25.png` (mục `9`): `01_quy_dinh_vku_675qd.md` dòng 52 không ghi rõ Header **căn trái** và cả Header lẫn Footer đều **in nghiêng** (*dẫn trực tiếp tới lỗi G2-01*).
  2. `page-20.png` (Mẫu Mục lục): không ghi rõ cột tiêu đề **`Trang`** ở góc trên phải Mục lục và cấp 3–4 không in đậm (*dẫn tới G2-04*).
  3. `page-17.png`–`18.png` (Mẫu bìa): không ghi rõ khung bìa **nét đơn**, dòng `KHOA ...........` có **gạch chân**, và **không có dòng `ĐẠI HỌC ĐÀ NẴNG`** phía trên tên trường (*dẫn tới G2-03*).

---

### GIỎ 3 — GỢI Ý THẨM MỸ NHẸ (4 mục)

1. **G3-01. Gỡ dòng ghi chú tự sự dưới tiêu đề TLTK (`P686`, `preview_vi/page-104.png`):** Câu *"(Danh mục được trình bày theo chuẩn APA 7th, sắp xếp theo thứ tự bảng chữ cái họ tác giả hoặc tên cơ quan ban hành.)"* mang tính ghi chú nội bộ; bỏ đi giúp trang TLTK chuẩn học thuật hơn.
2. **G3-02. Tô nền nhẹ cho hàng tiêu đề bảng (`Header shading`) và căn giữa/trái hài hòa cho cột số hẹp:** Hiện 100% bảng đều nền trắng tinh; tô màu xám/xanh nhạt (`#EEF2F6`) cho hàng tiêu đề sẽ giúp tách rõ đầu bảng (nhất là các bảng dày chữ ở Ch.4 như `Bảng 4.3`–`4.7`, nơi chữ `n` căn phải trên `preview_vi/page-089.png` dính sát tiêu đề `First event` bên cạnh).
3. **G3-03. Tăng độ dễ đọc cho chữ nhỏ trong `Hình 4.14` (Business Model Canvas, `preview_vi/page-097.png`):** Trên bản in giấy A4, chữ bên trong 9 ô BMC hơi nhỏ; nếu có thể, tăng nhẹ cỡ chữ khi xuất PNG hoặc đặt ngang trang riêng.
4. **G3-04. Thống nhất thương hiệu `HueRAG` ↔ `hue_rag` và kiểu chữ trang `Lời cảm ơn`:** Văn bản chính dùng `HueRAG`, nhưng tiêu đề nhúng bên trong ảnh `Hình 3.7` (`preview_vi/page-057.png`) và `Hình 4.14` (`preview_vi/page-097.png`) lại ghi `hue_rag`; nên thống nhất một tên `HueRAG`. Ngoài ra, `Lời cảm ơn` (`preview_vi/page-003.png`) đang in nghiêng toàn bộ 5 đoạn — đổi về chữ đứng giống mẫu Trà My sẽ dễ đọc hơn khi in giấy.

---

## 4. HỒ SƠ KIỂM CHỨNG (ĐÃ MỞ / ĐÃ CHẠY)

- **Tài liệu gốc đã đọc trực tiếp (`tài liệu viêt bao cao/`):**
  - `Hướng dẫn Báo cáo ĐATN Định hướng KN ĐMST năm 2026.docx` (bóc toàn văn 17 đoạn & 5 bảng, chuẩn hóa NFC bằng Python).
  - `675-qd-ban-hanh-quy-dinh-trien-khai-do-an-khoa-luan-tot-nghiep-trong-cac-ctdt-dh-cua-vku-0001.pdf` qua ảnh gốc `data/viet_bao_cao_datn/qd675_pages/`: đã mở xem bằng mắt `page-05.png`, `07.png`, `08.png`, `17.png`, `18.png`, `19.png`, `20.png`, `21.png`, `22.png`, `23.png`, `24.png`, `25.png` và đối chiếu với `01_quy_dinh_vku_675qd.md`.
  - `Báo cáo đồ án tốt nghiệp - Nguyễn Thị Diệu Linh - Nguyễn Ngô Trà My (Tiếng Anh).docx` & `.pdf` (đọc XML `styles.xml`, `sections`, `headers/footers`, `headings`, `fonts/sizes/colors`, `references` và cấu trúc 130 trang PDF).
- **Sản phẩm của B đã kiểm toán toàn diện:**
  - `Bao_cao_DATN_Tieng_Viet_Pham_Minh_Hieu_22AD016.docx` (phân tích XML 6 sections, 715 đoạn, 37 bảng, 28 ảnh, 58 trường `TC`, 172 mục TOC/LOT/LOF, quy tắc đề mục `≥ 2` mục con & `≤ 4` chữ số, thứ tự ABC bảng viết tắt, 29 tài liệu TLTK).
  - `data/viet_bao_cao_datn/preview_vi/Bao_cao_DATN_Tieng_Viet_Pham_Minh_Hieu_22AD016.pdf` (trích xuất và đối chiếu toàn bộ 106 trang).
  - **32 trang ảnh PNG đã mở xem trực tiếp bằng mắt tại `data/viet_bao_cao_datn/preview_vi/`:** `page-001.png`, `002`, `003`, `004`, `005`, `008`, `009`, `012`, `014`, `015`, `016`, `017`, `023`, `025`, `027`, `035`, `036`, `038`, `057`, `068`, `070`, `081`, `082`, `084`, `085`, `086`, `089`, `090`, `097`, `100`, `104`, `106`.
- **Ranh giới tuyệt đối:** Không sửa, không stage bất kỳ tệp nào ngoài báo cáo kiểm toán này; `0 USD` API; không mở `.env` hay `*sealed*`.
