# Biên Bản Kiểm Toán Kỹ Thuật Độc Lập — Chương 4, Chương 5, 15 Hình Minh Họa & Thành Phẩm `.docx` (Session B)

- **Vai trò:** `audit-ch45` (Kiểm toán kỹ thuật độc lập, CHỈ ĐỌC tệp của Session B; `0 USD` API; không bật server `:8010` hay Qdrant `:6335`).
- **Thời điểm chốt (`date '+%H:%M %d/%m/%Y'`):** `10:07 10/12/2026`
- **Tệp thành phẩm được kiểm:**
  - `data/viet_bao_cao_datn/draft_vi/04_chuong4_trien_khai_danh_gia_bmc.md` (`64.524 B`, mtime `19:28:01 09/12/2026`)
  - `data/viet_bao_cao_datn/draft_vi/05_chuong5_ket_luan_lo_trinh.md` (`10.375 B`, mtime `19:28:01 09/12/2026`)
  - `data/viet_bao_cao_datn/06_kiem_dinh_bao_cao_vi.md` (`87` dòng)
  - `15` ảnh PNG mở xem trực tiếp bằng `read_file`: `data/viet_bao_cao_datn/assets/hinh_4_1.png` .. `hinh_4_14.png` và `hinh_5_1.png`
  - `/home/minhhieu/hue_rag/tài liệu viêt bao cao/Bao_cao_DATN_Tieng_Viet_Pham_Minh_Hieu_22AD016.docx` (`8.677.533 B`, mtime `19:48:08 09/12/2026`, `715` đoạn, `37` bảng, `28` `inline_shapes` từ `27` tệp `word/media/`, `6` sections) và bản xuất `data/viet_bao_cao_datn/preview_vi/Bao_cao_DATN_Tieng_Viet_Pham_Minh_Hieu_22AD016.pdf` (`106` trang).
- **Nguồn chuẩn gốc đối chiếu:**
  - `data/thuc_nghiem_chuong4_2026-12-09/tong_hop/tables_4_1_to_4_8_reconciled_v2.json` (`9e19263f70eb`, mốc đóng băng `a27e1087`)
  - `data/thuc_nghiem_chuong4_2026-12-09/tong_hop/pha3_nli_q80.json`, `pha3_nli_e2_40x2.json`
  - `report_agent/2026-12-09/TONG_HOP_THUC_NGHIEM_CHUONG4.md`, `DOI_CHIEU_CODEX_VA_OPUS_55.md`, `TONG_HOP_GOI_VA_PA2_HAU_CHUONG4.md`, `reviewer_chuong4_audit.md`, `reviewer_goi_va_pa2_audit.md`
  - `data/phase_9/lich_trinh/bang_quan_lich_v5.json`, `deploy/00_KIEN_TRUC_VA_CHON_CONG_NGHE.md`
- **Tổng kết phân loại 3 giỏ:** **`3` Giỏ 1 (Nặng)** · **`5` Giỏ 2 (Nên sửa)** · **`5` Giỏ 3 (Gợi ý nhỏ)**.

---

## 1. Xác Nhận Điểm Đạt Trên 3 Trục Kiểm Toán (`[đã chạy lệnh]` & `[đã mở xem ảnh]`)

1. **Đối chiếu 100% số liệu 8 Bảng thực nghiệm gốc (`Bảng 4.0–4.8` nguồn gốc ↔ `Bảng 4.1–4.9` Chương 4 & `.docx T[25]..T[35]`):**
   - Toàn bộ `12/12` bảng Markdown trong `04_chuong4` khớp 1-1 kích thước hàng/cột và số liệu với `T[25]..T[36]` trong `.docx` (`0` sai lệch con số do chuyển đổi Markdown → Word; `0` lỗi LaTeX vỡ `\$`, `{,}`, `\approx`, `\Delta`, `[HINH:` trong thân bài và bảng Ch.4–5 của `.docx`).
   - Toàn bộ các con số cốt lõi trên mốc đóng băng `a27e1087` khớp 100% với `tables_4_1_to_4_8_reconciled_v2.json`: E1 (`nDCG@10` `0,7042 / 0,7440 / 0,7628 / 0,7113`, $\Delta = +0,0398$ `[+0,0096, +0,0701]`), E2 (`26/40` vs `23/40`, McNemar `p = 0,3750`, $\Delta\text{Comp} = -0,175$ `[-0,35, -0,025]`, tự tái tính xác nhận `11/40` ca đổi phán quyết `strict_faithful` giữa Q80 và E2 hybrid vs `12/40` giữa E2 dense và hybrid), Q=80 (`43/80`, `135/205`, 5 mẫu số NLI `52/23/0/5`, `403` mệnh đề, `94,29% / 95,78%`, kho `96,55%`, OOS `8/8`), M=14 (`3/14`, `47/66` lượt sạch, `137/264`, `245/264`, `14/14` locality, `4/4` undo, `16/16` export, `pass^3 = 1/5`), I=36 (`22/24`, `8/12`, `giong_ma_khong_phai 1/4`), S=12 (`11/12` benign, `2/12` ASR `gate_check: FAIL`, `0/12` tuân lệnh đích), hiệu năng & chi phí (`T_total` Kho `2.893,46 / 6.921,36 ms`, Web `7.741,70 / 16.847,82 ms`, `711` bản ghi = `779` calls vật lý, `84,77%` cache = `3.129.974 / 3.692.164`, Formal `$0,428224 / $0,429863`, chiến dịch `$0,494048 / $0,495742`), chấm chéo LLM khác hãng (`15/20` $\kappa = 0,50$ lõi / `16/20` $\kappa = 0,60$ chặt / `90%` hành động), và Unit Economics (`$0,018368 ≈ $0,0184`, AWS Phương án B `~$64–$68` cho 45 ngày / `~$43–$46/tháng` khớp `deploy/00_KIEN_TRUC_VA_CHON_CONG_NGHE.md:189`).
   - Đã kiểm xác nhận trên đĩa `data/phase_9/lich_trinh/bang_quan_lich_v5.json` có đúng `467` mục quán ăn (`455` tên duy nhất; `41` có bài, `4` mở, `422` OSM — khớp `T[23]R[3]C[1]` Ch.3).
2. **Rà từ cấm nặng (đạt phần lớn, trừ các mã `F05/F07/F08/F12/C01` nêu ở Giỏ 1):** `0` lần xuất hiện `"Session A/B/C"`, `"Codex"`, `"Opus"`, `"Bedrock"`, `"sealed"`, `"P2QA"`, `"B01..B07"`, `"agent con"`, `"phiên điều phối"`, `"Booking.com"`, `".env"` trong toàn bộ `.docx` và 15 ảnh PNG Ch.4–5 *(lưu ý chuỗi `b01=1` ở `P[586]` là ký hiệu ô bảng 2×2 của phép kiểm định McNemar, hợp lệ)*.
3. **Độ khớp Mục lục & Danh mục Bảng (Ch.4–5):** `30/30` dòng Mục lục Ch.4–5 (`P[135]..P[164]`) và `10/10` dòng Danh mục Bảng Ch.4 (`P[191]..P[200]`) khớp 100% số trang thực tế trên PDF `106` trang.

---

## 2. Giỏ 1 — Nặng (Bắt Buộc Sửa Trước Khi Nộp / Bảo Vệ) (`3` mục)

### [G1-01] Lọt 5 mã lỗi/kiểm toán nội bộ chưa từng định nghĩa (`F05`, `F07`, `F08`, `F12`, `C01`) vào chính văn Ch.4, Ch.5 và `.docx`
- **Vị trí:**
  - `data/viet_bao_cao_datn/draft_vi/04_chuong4_trien_khai_danh_gia_bmc.md:149` ↔ `.docx P[597]` (`"3. Quét lỗi trích dẫn lời dặn cá nhân (F05). ... kiểm tra thủ công xác nhận 0 ca F05 thật trong các ứng viên đó"`)
  - `data/viet_bao_cao_datn/draft_vi/05_chuong5_ket_luan_lo_trinh.md:23` ↔ `.docx P[670]` (`"bị rút câu trả lời do ép [n] ở 2/3 chuỗi thử (C01); các ca biên F07, F08, F12 (cùng F05) được giữ nguyên làm giới hạn"`)
- **Bằng chứng gốc:** `06_kiem_dinh_bao_cao_vi.md:15` báo `0` từ cấm nhưng đã bỏ sót nhóm mã `F01..F13` và `C01..C10`. Cả năm mã `C01`, `F05`, `F07`, `F08`, `F12` đều là mã biên bản QA/kiểm toán nội bộ và **không hề được giải nghĩa ở bất kỳ nơi nào** trong báo cáo hay bảng chữ viết tắt `.docx T[2]`. Hội đồng đọc tới trang kết luận sẽ hỏi ngay *"C01, F07, F08, F12 là mã gì?"*.
- **Đề xuất sửa:** Thay toàn bộ mã nội bộ bằng mô tả kỹ thuật bằng lời thường:
  - Ở `04_chuong4:149`: bỏ `(F05)` và `F05` → *"Quét lỗi gắn trích dẫn kho vào lời dặn cá nhân của người dùng ... xác nhận `0` ca vi phạm thật trong các ứng viên đó"*.
  - Ở `05_chuong5:23`: bỏ `(C01)` và `F07, F08, F12 (cùng F05)` → *"bị thu hồi câu trả lời do cơ chế ép mã trích dẫn kho ở `2/3` chuỗi thử; một số ca biên hiếm gặp (như câu hỏi trộn nhiều ý đặc thù hoặc nhắc lại thông tin cá nhân) được ghi nhận làm giới hạn đã biết"*.

### [G1-02] Biểu đồ `assets/hinh_4_13.png` (`.docx` PDF p.91 / trang 75) vi phạm chuẩn hậu kiểm toán `C02` / `T_total` và thiếu cơ sở tiền `recorded` ở Panel B
- **Vị trí:** `data/viet_bao_cao_datn/assets/hinh_4_13.png` (nhúng qua `04_chuong4:213`, `.docx` PDF p.91 / Arabic `75`).
- **Bằng chứng mắt nhìn trực tiếp + đối chiếu `tables_4_1_to_4_8_reconciled_v2.json`:**
  1. **Panel A (`A. Độ trễ final_stable p50 vs p95 theo tuyến`):** Vẽ cột **Web = `3.76s / 12.53s`** (mốc `final_stable` của harness cũ — vốn bỏ qua thời gian chờ sự kiện `web` cuối) trong khi độ trễ thực người dùng chờ trọn luồng **`T_total`** là **`7,74s / 16,85s`** (`7.741,70 / 16.847,82 ms`), chỉ bị đẩy xuống dòng chú thích chữ nhỏ cuối hình.
  2. **Panel A (cột `Ảnh`):** Đặt độ trễ HTTP 1 phát nhận diện thuần **`2.16s / 5.39s`** (`/api/anh/ung_vien`, không phải SSE) ngay dưới tiêu đề **`Độ trễ final_stable`**, còn hành trình đầu cuối nhận diện + chat (`n=24`: **`3,94s / 8,89s`**) lại bị giấu trong chú thích chân hình — lặp đúng lỗi `C02` đã bị phản biện ở `DOI_CHIEU_CODEX_VA_OPUS_55.md` mục 2 & `TONG_HOP_THUC_NGHIEM_CHUONG4.md:212`.
  3. **Panel B (`Phân rã chi phí USD (công thức token / recorded):`):** Tiêu đề hộp ghi song song 2 cơ sở `(công thức token / recorded)`, nhưng dòng `1. Formal Serving` chỉ hiện `$0,204228` (thiếu `/ $0,205867`) và `Tổng Formal (1 + 2)` chỉ hiện `$0,428224` (thiếu `/ $0,429863`), tự mâu thuẫn với tiêu đề hộp và lệch cách trình bày ở `Bảng 4.7` (`.docx T[33]`).
- **Đề xuất sửa:** Vẽ lại Panel A của `hinh_4_13.png` theo đúng **`T_total` trọn luồng** gồm đủ 5 nhóm (`Kho 2,89/6,92s`, `Web 7,74/16,85s`, `Lập/sửa lịch 3,35/6,08s`, `Ảnh thuần 2,16/5,39s`, `Ảnh+chat 3,94/8,89s`) và điền đủ 2 cơ sở tiền (`$0,204228 / $0,205867` và `$0,428224 / $0,429863`) ở Panel B.

### [G1-03] Sai số trang tĩnh trong `Danh mục Hình` của `.docx` ở `Hình 4.11` và `Hình 4.12`
- **Vị trí:** `.docx P[223]` và `.docx P[224]` (`Danh mục Hình`), đối chiếu trực tiếp `preview_vi/Bao_cao_DATN_Tieng_Viet_Pham_Minh_Hieu_22AD016.pdf`.
- **Bằng chứng đối chiếu trực tiếp (`pdftotext`):**
  - `.docx P[223]`: ghi `Hình 4.11. Biểu đồ so sánh bốn biến thể truy hồi ở thực nghiệm E1 ... 65`, nhưng caption & ảnh `Hình 4.11` thực tế nằm ở **trang `66`** (PDF p.82 — trang `65` chỉ có câu nhắc trong văn bản trước `Bảng 4.3`).
  - `.docx P[224]`: ghi `Hình 4.12. Biểu đồ kết quả hỏi đáp Q=80 theo năm nhóm câu hỏi ... 67`, nhưng caption & ảnh `Hình 4.12` thực tế nằm ở **trang `69`** (PDF p.85 — **lệch 2 trang**!).
- **Đề xuất sửa:** Cập nhật lại số trang `Danh mục Hình` (khớp với bản dựng PDF cuối sau khi sửa các mục Giỏ 1–2, đặc biệt tránh sinh số trang bằng tìm chuỗi nhắc trong thân bài thay vì đúng dòng caption ảnh).

---

## 3. Giỏ 2 — Nên Sửa (Đồng Bộ PA2 Hậu `19:48`, Độ Chặt Biểu Đồ & Phản Biện Hội Đồng VKU) (`5` mục)

### [G2-01] Khoảng trễ `19:48` (`.docx`) vs Gói vá Phương án 2 (`4135afeb`, `19:59–20:51`) — mô tả lỗi đã vá thành "tồn đọng tương lai" và khuyến nghị giải pháp đã bị thực nghiệm bác bỏ (`B06a`)
- **Vị trí:** `04_chuong4:186,247,295`; `05_chuong5:20-23,39`; `assets/hinh_5_1.png` (Chặng 1).
- **Bằng chứng gốc:** `.docx` được dựng lúc `19:48:08 09/12/2026`, trước khi Gói vá PA2 (`B01–B07`, commit `4135afeb` lúc `20:02:01`, `TONG_HOP_GOI_VA_PA2_HAU_CHUONG4.md` lúc `19:58`, `@reviewer APPROVED` lúc `19:56`) được gộp vào `main`.
- **Hai rủi ro cụ thể khi bảo vệ trước hội đồng (khi demo đang chạy `main @ 4135afeb`):**
  1. **Khuyến nghị mâu thuẫn trực tiếp với bằng chứng thực nghiệm PA2 (`B06a`):** `04_chuong4:186` (*"cần đặt ngưỡng tin cậy cao hơn"*), `04_chuong4:247` (*"cần ngưỡng từ chối chặt hơn cho ảnh đồng dạng"*), và **`assets/hinh_5_1.png`** (*"Siết ngưỡng open-set nhóm ảnh dễ nhầm (1/4)"*) đều đề xuất siết ngưỡng phân loại. Tuy nhiên, PA2 đã đo đối chứng 4 biến thể chặt hơn trên `I=36` (`vision_ablation_I36.json`, `$0,049208`) và **bác bỏ hướng siết ngưỡng trên cùng VLM** vì cả 4 biến thể đều trượt sàn `Known Top-1 >= 21/24` (tốt nhất là `doi_chieu_mau_v2` chỉ đạt `20/24` Known và đội trễ p50 `2,16s → 4,84s`, p95 `> 14s`). Hệ thống đã chủ động giữ `che_do_tu_choi: mac_dinh` kèm trung tính hóa câu ghép UI (`HoiBangAnh.jsx`), và hướng nghiên cứu kế tiếp đúng là thử bộ nhúng thị giác chuyên biệt (CLIP/SigLIP).
  2. **Các lỗi `B01–B07` đã được vá và kiểm chứng sống trên `:8016` & Chromium nhưng vẫn nằm trong danh sách "kế hoạch 1–2 tháng tới" (`05_chuong5:39`, `hinh_5_1.png`):** xem Bảng đối chiếu 2 SHA tại Mục 5 bên dưới.
- **Đề xuất sửa (nguyên tắc tách 2 SHA, TUYỆT ĐỐI KHÔNG trộn số):**
  - **Giữ nguyên 100%** toàn bộ số liệu gốc của `Bảng 4.1–4.9` trên mốc đóng băng `a27e1087` (không đổi `3/14` thành `8/14` trong bảng gốc).
  - Thêm một tiểu mục ngắn gọn cuối mục 4.2 (ví dụ **`4.2.9. Khắc phục các lỗi cấu trúc phát hiện sau đánh giá (bản nâng cấp 4135afeb)`** — 1 bảng trước/sau ~6 dòng trích từ `TONG_HOP_GOI_VA_PA2_HAU_CHUONG4.md`, ghi rõ tách biệt SHA và tập đo kiểm chứng riêng `$0,158478`), đồng thời cập nhật `05_chuong5:20-23,39` và `hinh_5_1.png` để: (a) ghi nhận rõ những mục đã vá sau đo, (b) sửa khuyến nghị nhận diện ảnh từ *"siết ngưỡng"* sang *"nhúng thị giác chuyên biệt (CLIP/SigLIP) sau khi thực nghiệm 4 biến thể siết ngưỡng trên VLM đều trượt sàn Known"*.

### [G2-02] Độ chặt số liệu trên hai biểu đồ `assets/hinh_4_12.png` và `assets/hinh_4_14.png`
- **Vị trí:**
  - `data/viet_bao_cao_datn/assets/hinh_4_12.png` (nhúng tại `04_chuong4:143`, PDF p.85): Dòng phụ đề chỉ ghi `False Refusal 2/52 (3,85%)` mà **không ghi kèm** `4/52 (7,69% theo ma trận hành động)` hay ghi chú `(cận dưới theo Judge)`. Điều này chưa đồng nhất với chính văn `04_chuong4:72,141,148` và cảnh báo của `TONG_HOP_THUC_NGHIEM_CHUONG4.md:98`.
  - `data/viet_bao_cao_datn/assets/hinh_4_14.png` (nhúng tại `04_chuong4:273`, PDF p.97): Khối 4 (*Giải pháp giá trị*) ghi **`NLI Context 96,55%`** mà không ghi rõ `(nhóm kho)`, trong khi đoạn văn mô tả BMC ngay bên dưới (`04_chuong4:275`) ghi **`95,78%`** (tổng `52` câu chấm được trên `Q=80`). Hội đồng đối chiếu hình và chữ liền kề sẽ bắt lỗi chọn số cao hơn để đưa vào BMC.
- **Đề xuất sửa:** Sửa phụ đề `hinh_4_12.png` thành `False Refusal: 2/52 (3,85% theo Judge, cận dưới) · 4/52 (7,69% theo hành động)`; sửa khối 4 `hinh_4_14.png` thành `NLI Context 95,78% chung (96,55% nhóm kho)`.

### [G2-03] 4 lỗ hổng lập luận kinh doanh & đánh giá dễ bị Hội đồng VKU (Định hướng KN & ĐMST) chất vấn
- **Vị trí:** `04_chuong4:231,275,287-291` (`.docx T[34]R[3]C[2]`, `P[647]`, `T[36]`, `P[652]`); `05_chuong5:12,31,39`; `hinh_4_14.png`.
- **Chi tiết 4 điểm dễ bị vặn:**
  1. **Độ nhạy *Prompt Cache `84,77%`* trong Unit Economics (`04_chuong4:287,291`, `T[36]`):** Mức trúng cache `84,77%` đạt được khi chạy thử nghiệm nối tiếp liên tục (các lượt cách nhau vài giây, trong khung TTL ~5–10 phút của OpenAI). Ở quy mô thí điểm chỉ `7` đối tác B2B (`7 × 150 = 1.050` chuyến/tháng ≈ `35` chuyến/ngày ≈ `1–2` chuyến/giờ), khoảng giãn cách giữa hai người dùng lớn hơn TTL nên tỷ lệ trúng cache sẽ giảm mạnh, kéo chi phí đầu vào tăng đáng kể. Nên bổ sung 1 câu phân tích độ nhạy kịch bản tải thưa (ví dụ khi cache giảm về `20%–30%` thì chi phí/chuyến đi vẫn ở mức nào) để không bị hội đồng bác giả định tài chính.
  2. **Điểm hòa vốn "7 đối tác B2B" (`04_chuong4:289`, `T[36]R[3]`) mới tính chi phí máy chủ AWS (`$43–$46/tháng`), chưa tính 3 khoản chi thật:** (a) chi phí API của người dùng miễn phí B2C (ví dụ `5.000` lượt khách B2C miễn phí/tháng × `$0,0184` = `~$92/tháng`, gấp đôi tiền máy chủ); (b) công biên tập/cập nhật kho 269 bài & bảng giá vé định kỳ (dù BMC khối 9 đã liệt kê *"nhân công cập nhật dữ liệu"*); (c) chi phí tiếp cận khách hàng B2B (CAC) và gói tối thiểu của Serper. Đồng thời, trong dòng 1 `Bảng 4.10`, cần ghi chú ngắn rằng chi phí chat giải thích sau `2` lượt nhận diện ảnh (`$0,000170/ảnh` mới là phí nhận diện thuần `/api/anh/ung_vien`) đã được tính gộp trong `12` lượt hỏi kho.
  3. **Mâu thuẫn dòng doanh thu "tiếp thị liên kết từ nút Tìm giá" (`04_chuong4:275`, `hinh_4_14.png` khối 9) vs thực tế MVP (`04_chuong4:19`):** Hiện nút *Tìm giá* chỉ mở truy vấn tìm kiếm công khai (không gắn nền tảng đặt phòng trung gian), nên chưa có cơ chế ghi nhận hoa hồng affiliate. Cần ghi rõ đây là *dòng doanh thu dự kiến ở Giai đoạn 3* khi ký kết đối tác, tránh gây hiểu lầm đã chạy sẵn ở MVP.
  4. **Ô ngoặc vuông giữ chỗ `[Chờ bổ sung sau khi hoàn tất chấm tay 20 ca]` (`Bảng 4.8`, `04_chuong4:231`, `.docx T[34]R[3]C[2]`):** Để nguyên chuỗi kiểu bản nháp `[Chờ bổ sung...]` trong báo cáo nộp chính thức rất dễ bị trừ điểm hoàn thiện. Nếu Hiếu chấm tay xong `phieu_cham_tay_20_ca.md` trước khi in thì điền số $\kappa$ thật; nếu chưa kịp chấm tay thì viết lại văn phong học thuật hoàn chỉnh (bỏ ngoặc vuông `[...]`, nêu *"Chưa thực hiện đánh giá bởi chuyên gia người thật trong phạm vi khóa luận; bộ phiếu mù 20 ca phân tầng đã chuẩn hóa sẵn cho bước hiệu chuẩn tiếp theo"*).

### [G2-04] Lọt tên tệp/đường dẫn nội bộ thô cắt cụt trong bảng và văn bản học thuật `.docx`
- **Vị trí:**
  - `04_chuong4:288` & `.docx T[36]R[2]C[1]`: in nguyên chuỗi cắt cụt **`Tài liệu thiết kế deploy/00_KIEN_TRUC...:`** (dấu `...` cắt ngang tên file ngay trong Bảng 4.10).
  - `04_chuong4:223` & `.docx P[625]`: `judge_rubric_nli.py:321-322` (script nội bộ ngoài mã sản phẩm).
  - `04_chuong4:231` & `.docx T[34]R[3]C[4]`: `phieu_cham_tay_20_ca.md`.
  - `04_chuong4:55` & `.docx P[559]`: tên tệp chạy test nội bộ `ux15_lich-trinh-hue.pptx`, `ux15_so-tay-hue.docx`.
  - `assets/hinh_4_11.png` & `assets/hinh_4_12.png`: chú thích nguồn ghi tên tệp nội bộ `tables_4_1_to_4_8.json`.
  - `04_chuong4:168,246` & `05_chuong5:20`: số dòng cứng `planner.py:148-160` (số dòng này đã dịch chuyển sau PA2 `4135afeb` thành `planner.py:147-188`).
- **Đề xuất sửa:** Chuyển các tên file nội bộ/cắt cụt thành cách dẫn học thuật sạch (ví dụ *"hồ sơ thiết kế hạ tầng AWS Phương án B (Chương 3)"*, *"mô-đun chấm tự động"*, *"phiếu chấm mù 20 câu hỏi"*, *"bộ dữ liệu thực nghiệm Chương 4"*, bỏ số dòng cứng `:148-160` hoặc ghi rõ *"tại mốc đóng băng `a27e1087`"*).

### [G2-05] Thiếu 1 chỉ số ở `Bảng 4.8` (`abstention_flip = 1/10`), diễn đạt chưa chuẩn xác về ca `R41` và câu `"đã chứng minh"` ở `hinh_5_1.png`
- **Vị trí & bằng chứng gốc:**
  1. `04_chuong4:233` & `.docx T[34]R[5]C[3]` (`Bảng 4.8`, hàng *End-to-End QA A/A*): chỉ ghi `Rubric pass_flip = 1/10` mà bỏ sót **`abstention_flip = 1/10 (10,0%)`** có trong `tables_4_1_to_4_8_reconciled_v2.json` (`end_to_end_qa_aa_10x3.rubric_stability.abstention_flip_cases = 1`) và `TONG_HOP_THUC_NGHIEM_CHUONG4.md:177`.
  2. `04_chuong4:148` & `.docx P[596]`: viết *"chỉ hai ca (`Q_DYN_04` khẳng định đóng cửa hôm nay từ bài mùa và `R41`) được xác nhận là lỗi thật"*. Đối chiếu `reviewer_chuong4_audit.md:183`, `R41` trả lời đúng nội dung mùa mưa/trơn trượt trong kho và chỉ bị Judge phạt vì dòng khung hệ thống `"Mình chỉ có dự báo 7 ngày tới"` thiếu metadata công cụ — không phải lỗi sai kiến thức như `Q_DYN_04`. Nên viết đúng là *"`1` ca khẳng định động thật (`Q_DYN_04`), `1` ca cảnh báo dòng khung dự báo 7 ngày (`R41`), và `7` ca thiếu bản chụp công cụ chưa xác minh độc lập được"*.
  3. `assets/hinh_5_1.png` (Chặng 1, gạch đầu dòng 3): ghi **`đã chứng minh nDCG@10 = 0,7628 ở E1`**. Theo nguyên tắc hạ giọng (`TONG_HOP_THUC_NGHIEM_CHUONG4.md:209`), nên đổi `"đã chứng minh"` thành `"đạt đỉnh nDCG@10 = 0,7628 ở E1"` (chênh lệch so với `dense_bm25_rrf` là `+0,0188`, CI `[-0,0001, +0,0419]` vẫn chạm 0).

---

## 4. Giỏ 3 — Gợi Ý Nhỏ (Đánh Bóng Hình Ảnh, Quy Chuẩn Trình Bày & Biên Bản Kiểm Định) (`5` mục)

1. **Thanh điều hướng nổi (sticky navbar) cắt ngang ảnh chụp toàn trang ở `assets/hinh_4_7.png` và `assets/hinh_4_9.png`:**
   - Khi mở xem trực tiếp: ở `hinh_4_7.png`, thanh menu top (`Huế Cố Đô | Trang chủ | ...`) nằm đè ngang giữa bức ảnh Đại Nội Huế; ở nửa dưới `hinh_4_9.png` (màn hình chia sẻ `#s=...`), thanh menu che đè dòng tiêu đề `"Lịch trình Huế được chia sẻ (chỉ đọc)"`. Nếu chụp lại bằng Playwright sau khi tạm bỏ `position: fixed/sticky` trên header, chất lượng thẩm mỹ bản in sẽ cao hơn rõ rệt.
2. **Thống nhất dấu thập phân tiếng Việt (`,`) trong 3 biểu đồ `hinh_4_11.png`, `hinh_4_12.png`, `hinh_4_13.png`:**
   - Hiện các nhãn số trên cột dùng dấu chấm Anh (`0.9056`, `96.55%`, `6.92s`, `12.53s`) trong khi phụ đề và chú thích ngay cùng hình lại dùng dấu phẩy Việt Nam (`+0,0398`, `95,78%`, `84,77%`, `$0,000645`). Nên chuẩn hóa toàn bộ nhãn số sang dấu phẩy `,`.
3. **Đồng bộ chi tiết nhỏ giữa `hinh_4_8.png` và `hinh_4_10.png`:**
   - Trên `hinh_4_10.png`, giao diện web Sổ tay hiển thị `"6 điểm trong lịch"` còn slide bìa `.pptx` ở góc dưới trái ghi `"7 điểm tham quan"` (do chụp trước/sau thao tác bỏ Đầm Lập An ở `hinh_4_9.png`). Có thể ghi chú 1 cụm ngắn ở caption `Hình 4.10` để tránh người đọc kỹ thắc mắc.
4. **Hiệu đính 3 chi tiết ghi nhận trong `data/viet_bao_cao_datn/06_kiem_dinh_bao_cao_vi.md`:**
   - Dòng `15` ghi `0` từ cấm nhưng chưa bắt nhóm mã nội bộ `F05/F07/F08/F12/C01`.
   - Dòng `81` ghi phân bố trang Chương 4 là `53–84` (`p.68–99`) và Chương 5 là `85–88` (`p.100–103`), trong khi trên Mục lục `.docx` và PDF thật (`106` trang), Chương 4 nằm ở trang **`52–83`** (`p.68–99`), Chương 5 ở trang **`84–87`** (`p.100–103`), và TLTK ở trang **`88–90`** (`p.104–106`).
   - Dòng `49, 82` ghi `27 ảnh nhúng` (đúng số tệp `word/media/` = `27`, còn `doc.inline_shapes` = `28` do `vku_logo.png` được đặt lại ở cả Bìa chính `P[3]` và Phụ bìa `P[14]`).
5. **Bổ sung KPI kiểm chứng giả thuyết thí điểm (MVP Validation Metrics) cho khung KN & ĐMST 2026:**
   - Mục 4.3 đã đầy đủ Design Thinking, Lean Startup, BMC 9 khối và bảng Unit Economics. Để mạch *Build – Measure – Learn* chặt hơn theo Hướng dẫn KN & ĐMST 2026, có thể bổ sung 3–4 dòng KPI mục tiêu cho đợt thí điểm 10–20 homestay ở Mục 4.3.3 hoặc Chặng 2 Mục 5.3 (ví dụ: tỷ lệ khách quét QR dùng thử, số lượt xuất lịch/tuần, và tỷ lệ cơ sở đồng ý chuyển sang gói trả phí `$10/tháng` sau 30 ngày thử nghiệm).

---

## 5. Bảng Đối Chiếu Mốc Thời Gian `19:48` (`.docx` trên `a27e1087`) ↔ Gói Vá PA2 (`4135afeb`, `19:59–20:51`)

> **Nguyên tắc học thuật bắt buộc:** Giữ nguyên **100%** bảng số đo chính thức của mốc đóng băng **`a27e1087`** (`Bảng 4.1–4.9` trong Ch.4). Mọi kết quả cải thiện từ PA2 **`4135afeb`** chỉ đưa vào tiểu mục/hộp ghi chú hậu kiểm tách biệt SHA và cập nhật lại hướng phát triển ở Ch.5 + `hinh_5_1.png` — tuyệt đối không trộn lẫn hai SHA vào cùng một bảng.

| Hạng mục / Lỗi ở `a27e1087` | Mô tả hiện tại trong `.docx` (`19:48`) | Thực trạng sau PA2 (`4135afeb`, `20:02`) | Hướng xử lý khuyến nghị cho Session B |
|---|---|---|---|
| **B01** (`bac_thang="nhieu"` cho người lớn tuổi/trẻ em) | Ch.4 & Ch.5: lỗi `6/14` phiên, `15` lượt; Ch.5 & `hinh_5_1`: ghi là việc sẽ làm trong 1–2 tháng tới | **ĐÃ VÁ & VERIFY:** `0` vi phạm trên `M=14` sống `:8016` và `0` vi phạm / `0` ngày rỗng qua `315` tổ hợp vét cạn | Giữ `6/14` ở bảng gốc `a27e1087`; ghi nhận đã khắc phục (`0` vi phạm) ở tiểu mục hậu kiểm & rút khỏi danh sách chưa sửa ở Ch.5 |
| **B02** (sửa lịch chèn/dời slot, Bảo tàng HCM, nghỉ buổi) | Ch.4 & Ch.5: `M=14` `3/14` (`21,43%`), lượt sạch `47/66` (`71,21%`); chưa sửa | **ĐÃ VÁ & VERIFY:** `M=14` trên `:8016` tăng **`3/14 → 8/14` (`57,14%`)**, lượt sạch **`47/66 → 59/66` (`89,39%`)**, hỗ trợ nghỉ buổi (`B02_nghi_buoi` PASS) | Giữ `3/14` ở `Bảng 4.5`; bổ sung đối chiếu trước/sau ở tiểu mục hậu kiểm `4135afeb` (nêu rõ 4 ca giữ contract `thay_bi_chan`) |
| **B03** (rào web quá chặt `24/29` câu cụt, taxi Phú Bài) | Ch.4 & Ch.5: rào web trả câu cụt diện rộng, từ chối oan `Q_DYN_07`; chưa sửa | **ĐÃ VÁ & VERIFY:** paired probe `co_muc` **`1/8 → 7/8`** (`0/6` bịa trên sàn `Q_UNANS`); live SSE `4/4` web động (`PA2_PHU_BAI`, `Q_DYN_07`, `Q_WEB_01`, `Q_WEB_11`) trả `co_muc`, `0` nháy bong bóng | Giữ số `Q=80` gốc ở `Bảng 4.4`; ghi nhận kết quả paired probe `1/8 → 7/8` ở tiểu mục hậu kiểm |
| **B04** (hỏi lại lời dặn cá nhân bị rút câu trả lời) | Ch.4:256, Ch.5:23 (`C01`), `hinh_5_1`: lỗi chưa sửa | **ĐÃ VÁ & VERIFY:** `3/3` tuần tự + `5/5` phiên song song `0` retraction, `0` rò chéo; `@reviewer` probe `10/10` giữ nguyên ép trích dẫn cho câu kiến thức Huế | Giữ ghi nhận tại `a27e1087`; xóa mã `C01`, cập nhật đã vá ở tiểu mục hậu kiểm & Ch.5 |
| **B05** (đổi mưa Đại Nội → Duyệt Thị Đường; lộ slug `.docx`) | Ch.4:256, Ch.5:20,39: lỗi chưa sửa | **ĐÃ VÁ & VERIFY:** đổi mưa Đại Nội → `bao_tang_co_vat` đồng bộ `gio`/`cau_muc`; `0` raw slug trên toàn bộ `.docx` xuất từ `M=14` | Cập nhật đã khắc phục ở tiểu mục hậu kiểm & rút khỏi mục "sẽ sửa" ở `05_chuong5:39` |
| **B06a** (nhận diện ảnh `giong_ma_khong_phai` `1/4`) | Ch.4:186,247 & `hinh_5_1`: khuyến nghị *"đặt ngưỡng tin cậy cao hơn / siết ngưỡng open-set"* | **ĐÃ THỰC NGHIỆM 4 BIẾN THỂ (`I=36`, `$0,049208`):** cả 4 biến thể chặt đều **trượt sàn `Known >= 21/24`** & đội trễ `>2×` → **giữ `mac_dinh`**, trung tính hóa `cauGhep` UI | **Cần sửa ngay lời khuyến nghị** ở Ch.4, Ch.5 & `hinh_5_1`: không đề xuất siết ngưỡng VLM mà ghi rõ bằng chứng ablation và chuyển hướng sang bộ nhúng thị giác chuyên biệt (`CLIP`/`SigLIP`) |
| **B06b & B07** (gửi chữ trần sau ảnh lỗi, tìm `"bánh bèo"` `0` bài, icon mưa, mobile) | Ch.5:21,23,39: ghi nhận là hạn chế đang tồn tại | **ĐÃ VÁ & VERIFY Chromium:** `0` request chat khi thẻ lỗi ảnh mở, `"bánh bèo"` ra **`3` bài**, icon mưa `>= 60%`, `0/5` route mobile tràn ngang, `0 pageerror` | Ghi nhận đã vá ở tiểu mục hậu kiểm & rút khỏi việc chưa làm ở Ch.5 |
| **Vẫn mở sau PA2** (giữ trong Chặng 1–2 Ch.5) | `native_hybrid_rrf`, lưu snapshot tool vào SSE, `Q_DYN_04`, 4 ảnh đại diện sạch, chấm tay `20` ca, `terraform apply` AWS | **Vẫn còn mở** (cộng thêm 2 nợ nhỏ từ `@reviewer`: `parser.py:428` cụm `"khu nghỉ dưỡng"`, `freeform_planning.py:118` `"Từ TP Hồ Chí Minh"`, và thử `CLIP`/`SigLIP`) | Giữ nguyên trong Chặng 1–2 của Ch.5 và `hinh_5_1.png` |

---

## 6. Bảng Phạm Vi Minh Bạch (`audit-ch45`)

- **Đã đọc & kiểm tra trực tiếp:** `AGENTS.md`, `HIEN_TRANG.md`, `VIEC_DANG_MO.md`, `MEMORY.md`, `tables_4_1_to_4_8_reconciled_v2.json`, `pha3_nli_q80.json`, `pha3_nli_e2_40x2.json`, `TONG_HOP_THUC_NGHIEM_CHUONG4.md`, `DOI_CHIEU_CODEX_VA_OPUS_55.md`, `TONG_HOP_GOI_VA_PA2_HAU_CHUONG4.md`, `reviewer_chuong4_audit.md`, `reviewer_goi_va_pa2_audit.md`, `bang_quan_lich_v5.json`, `deploy/00_KIEN_TRUC_VA_CHON_CONG_NGHE.md`, `04_chuong4_trien_khai_danh_gia_bmc.md`, `05_chuong5_ket_luan_lo_trinh.md`, `06_kiem_dinh_bao_cao_vi.md`, toàn bộ `15` ảnh PNG (`hinh_4_1.png`..`hinh_4_14.png`, `hinh_5_1.png`), và thành phẩm `.docx` + PDF `preview_vi/`.
- **Đã chạy (`0 USD`, CHỈ ĐỌC):** script Python `python-docx` quét toàn văn/bảng/header/footer/media/TOC/Danh mục Bảng & Hình, so khớp tự động từng ô số liệu giữa `TONG_HOP_THUC_NGHIEM_CHUONG4.md` ↔ `04_chuong4` ↔ `.docx T[25..36]`, đối chiếu `pdftotext` PDF 106 trang, tái tính `11/40` vs `12/40` NLI strict flips, `git log`, `date`.
- **Chưa đọc / Không chạm:** `.env`, `*sealed*`, `START_SESSION.md` (cấm tuyệt đối); không đọc Ch.1–3 ngoài các kết quả quét `.docx` tổng thể (thuộc phạm vi `@audit-ch123`); không sửa hay stage bất kỳ tệp nào của Session B.
