# Góp Ý Trực Tiếp Của Hiếu & Đối Chiếu Chuyên Sâu Bài Mẫu Trà My Bàn Giao Cho Session B

- **Thời điểm lập (`date`):** `10:56 10/12/2026`
- **Người tổng hợp:** Session A (kết phiên bàn giao sạch để Hiếu mở trực tiếp Session B cùng trao đổi, thảo luận và chỉnh sửa bản thảo).
- **Mục đích:** Lưu đầy đủ (1) toàn bộ nhận xét trực tiếp của Hiếu từ 3 ảnh chụp màn hình bản thảo Tiếng Việt, (2) kết quả đối chiếu chuyên sâu với bài mẫu Nguyễn Thị Diệu Linh – Nguyễn Ngô Trà My & quy định VKU, và (3) 4 câu hỏi mở để Session B thảo luận trực tiếp với Hiếu trước khi dựng lại `.docx` Tiếng Việt, chuyển ngữ Tiếng Anh và làm Slide.

---

## 1. Nhận Xét & Chỉ Thị Trực Tiếp Của Hiếu (Từ 3 Ảnh Chụp Ngày `10/12/2026`)

Hiếu đã xem trực tiếp 3 ảnh chụp từ bản PDF/Word của Session B (`report_agent/2026-12-10/ảnh của hiêu/1.png`, `2.png`, `3.png`) và chốt các yêu cầu sau:

1. **Trang bìa chính (trang 1 — ảnh `1.png`):**
   - **Giữ khung bìa** ở trang 1.
   - **BỎ** dòng `"ĐẠI HỌC ĐÀ NẴNG"`.
   - **BỎ** dòng `"ĐỊNH HƯỚNG KHỞI NGHIỆP VÀ ĐỔI MỚI SÁNG TẠO"` *(Session A đã đối chiếu trực tiếp quy định `675/QĐ-ĐHVH` tr.17–18, `Hướng dẫn KN & ĐMST 2026` Bảng I hàng 1 và bài mẫu Trà My: cả 3 tài liệu gốc đều KHÔNG yêu cầu ghi dòng này trên bìa)*.
   - **BỎ** chữ `"TÊN ĐỀ TÀI:"` (giống bài mẫu Trà My).
   - **Ngành:** đổi từ `"Khoa học dữ liệu và Trí tuệ nhân tạo"` sang **`"Công nghệ thông tin"`**.
   - **Chuyên ngành:** giữ nguyên **`"Khoa học dữ liệu và Trí tuệ nhân tạo"`**.
   - **Thời gian & địa điểm:** đẩy `"Đà Nẵng - 12/2026"` xuống sát cuối trang (gần khung bìa dưới) giống bài mẫu Trà My; cân chỉnh lại cột bảng thông tin sinh viên để không bị đẩy lệch sang nửa phải trang.

2. **Trang phụ bìa (trang 2 — sau trang bìa):**
   - Bố cục tương tự trang 1 đã sửa, nhưng **BỎ khung bìa**.
   - **BỎ** phần tên tiếng Anh phụ trong ngoặc đơn: `(Developing a Retrieval-Augmented Generation-Based Application for Cultural and Tourism Experiences in Hue)`.
   - Đổi **Ngành** thành `"Công nghệ thông tin"`, giữ **Chuyên ngành** `"Khoa học dữ liệu và Trí tuệ nhân tạo"`.
   - Đẩy `"Đà Nẵng - 12/2026"` xuống sát cuối trang.

3. **Lời cảm ơn:**
   - Viết theo bố cục và giọng văn tự nhiên, chân thành giống **bài mẫu Trà My** (5 đoạn: Ban Giám hiệu & Khoa → GVHD → Gia đình, bạn bè, lớp → Khiêm tốn nhận hạn chế & mong hội đồng góp ý → Ký tên).
   - **Đổi cách xưng hô:** thay toàn bộ chữ **`"tác giả"`** (`6` lần trong `00_phan_dau.md`) thành **`"em"`**.

4. **Header ở đầu trang (ảnh `2.png`):**
   - **BỎ hẳn Header tên đề tài** ở đầu các trang nội dung — vừa khắc phục triệt để lỗi rớt lẻ 1 chữ `Generation` suốt 87 trang, vừa **khớp 100% bài mẫu Trà My** (`header = ''` ở mọi section). *(Chỉ lưu ý Hiếu hỏi qua cô Nga cho chắc vì `675/QĐ` tr.25 có vẽ Header cũ).*

5. **Bố cục cấp 4, giãn dòng & nguyên tắc "Viết cho giảng viên đọc dễ hiểu" (ảnh `3.png`):**
   - **Cấp 4 (`3.2.3.2.`):** đổi sang đánh số **`a., b., c.`** (hoặc tiêu đề in nghiêng không đánh 4 tầng số liên tiếp) giống bài mẫu Trà My để tránh cảm giác lặp số (`3.2` + `3.2`) và đỡ rối mắt.
   - **Giãn chữ xấu:** trong `3.png`, dòng chứa `ASSISTANT_MAX_TURNS = 4` bị Word kéo giãn khoảng trắng rất thưa vì ngay sau đó có chuỗi `MAX_VONG_CONG_CU_TOI_DA` quá dài không ngắt dòng được ở chế độ căn đều (`Justify`). Khi bỏ tên hằng số code khỏi chính văn, lỗi giãn "sông trắng" này sẽ tự hết.
   - **Nguyên tắc vàng của Hiếu:**
     > Báo cáo này được gửi cho **các giảng viên chấm điểm** (những người **không trực tiếp xây dựng hay đọc mã nguồn hệ thống**) đọc và đánh giá. Nếu đưa những thứ chỉ nội bộ nhóm làm mới biết, khó hiểu hoặc không có tác dụng minh họa giải pháp (**ví dụ:** `mốc a27e1087`, tên repo cá nhân `HueRAG` / `hue_rag`, phiên bản thư viện lẻ như `React 19.3` trong văn xuôi…) thì sẽ bị phản cảm hoặc trừ điểm. Báo cáo phải viết để người không xây dựng hệ thống đọc vào cũng hiểu trọn vẹn kiến trúc, giá trị và kết quả.

---

## 2. Kết Quả Quét Chuyên Sâu: Bản Thảo Của B vs Bài Mẫu Trà My (`StudyMate`)

Session A đã kiểm trực tiếp toàn văn bài mẫu Trà My (`Báo cáo đồ án tốt nghiệp - Nguyễn Thị Diệu Linh - Nguyễn Ngô Trà My (Tiếng Anh).docx`) và chạy quét 6 chương bản thảo của B (`data/viet_bao_cao_datn/draft_vi/00..05`):

| Nhóm dấu vết nội bộ ("chỉ bạn và tôi biết") | Bài mẫu Trà My | Bản thảo B (`00..05`) | Ví dụ thật đang nằm trong bản thảo của B cần "dịch sạch" |
|---|---:|---:|---|
| **1. Mã commit Git** *(Hiếu chỉ ra)* | **`0`** | **`24` lần** | *"mốc `a27e1087`"*, *"(`c0f07a29`)"*, in cả lên tiêu đề Bảng 3.5 & 4 sơ đồ kiến trúc/use case. |
| **2. Tên repo `HueRAG` / `hue_rag`** *(Hiếu chỉ ra)* | Dùng tên sản phẩm thân thiện (`StudyMate`) | **`10` lần** (+ hình vẽ) | Dùng tên repo nội bộ thay vì tên ứng dụng hiển thị trên giao diện người dùng. |
| **3. Phiên bản thư viện lẻ trong văn xuôi** *(Hiếu chỉ ra)* | Chỉ để ở bảng công nghệ | **`6` lần** | Nhắc `"React 19.3"`, `"Vite 8.3"` ngay ở Tóm tắt, Ch.1, Ch.4, Ch.5. |
| **4. Tên biến / cờ / tệp `snake_case` rải giữa câu văn** | Chỉ đặt trong bảng thiết kế CSDL | **`450` lần** | `cong_cong_cu: linh_hoat`, `diem_v17`, `bang_luu_tru_lich_v8_homestay`, `ho_so_chu_de`, `today_line`, `so_vet`, `bo_toi_de_trong`, `giong_ma_khong_phai`, `thay_bi_chan`, `web_answerable`… |
| **5. Hằng số code `ALL_CAPS` trong văn xuôi** | **`1` lần** | **`22` lần** | `ASSISTANT_MAX_TURNS`, `MAX_VONG_CONG_CU_TOI_DA`, `TRAN_PHUT_KHU`, `NHAN_LOI_TRUOC`, `IMAGE_SEMAPHORE`… |
| **6. Tên file code & script nội bộ** | **`0` file code** | **`20` lần** | `settings.yaml`, `full_corpus_chunker.py`, `judge_rubric_nli.py:321-322`, `planner.py:148-160`, `phieu_cham_tay_20_ca.md`, `ux15_lich-trinh-hue.pptx`, `tables_4_1_to_4_8.json`. |
| **7. Mã ca test & mã lỗi nội bộ** | **`0` lần** | **`76` lần** | `Q_DYN_04`, `Q_DYN_07`, `M_01`, `M_06`, `R41`, `UX-18`, `F05`, `F07`, `F08`, `F12`, `C01`. |
| **8. Văn phong "phòng lab / sổ chạy thử nội bộ"** | Văn phong sản phẩm mạch lạc | Rải khắp Ch.3–Ch.5 | *"mốc đóng băng"*, *"sổ Formal"*, *"chiến dịch nội bộ"*, *"Pilot + E2 att1"*, *"127.0.0.1:8015"*, liệt kê tính năng cũ đã tắt, chia 2 cơ sở tính tiền từng `$0,000001`. |

### Đánh giá chiến lược để bản của Hiếu vượt trội bài mẫu Trà My
- **Điểm mạnh của Trà My:** văn phong **rất sạch và dễ đọc đối với giảng viên**, ngay cả mục `AI Agent` và `RAG` cũng mô tả bằng khái niệm và luồng xử lý rõ ràng, không nhét biến code/commit SHA vào văn xuôi; phân tích hiệu quả gắn với trải nghiệm người dùng; trình bày trang bìa, lời cảm ơn và phân cấp `a., b., c.` thoáng mắt.
- **Điểm yếu của Trà My:** phần đánh giá Chương 4 **chủ yếu là định tính**, chính họ thừa nhận chưa chạy trọn vẹn bộ đánh giá định lượng (`100` ca) và chưa có khảo sát người dùng quy mô lớn.
- **Hướng đi tối ưu cho Session B & Hiếu:** **Giữ trọn lợi thế thực nghiệm định lượng thật của hệ thống**, nhưng **viết lại toàn bộ lớp diễn đạt theo ngôn ngữ sản phẩm – học thuật dễ hiểu như Trà My**:
  - Dịch tên bảng/tên cờ/hằng số sang tên khái niệm tiếng Việt rõ ràng (*Tập dữ liệu điểm tham quan 65 mục*, *Chế độ gọi công cụ linh hoạt tối đa 5–6 vòng*, *Nhóm ảnh ngoại cảnh dễ nhầm*…).
  - Mô tả kết quả đo bằng câu chuyện chất lượng mà giảng viên quan tâm (*tỷ lệ trả lời đúng từ kho, tỷ lệ bám sát nguồn không bịa đặt, độ ổn định khi sửa lịch nhiều lượt, thời gian chờ p50/p95 theo giây, chi phí mỗi chuyến đi quy đổi sang VNĐ*), tránh chia 2 cơ sở tính tiền quá vụn vặt hay giữ tên file script kiểm thử.
  - Gộp kết quả sau đợt khắc phục PA2 thành một tiểu mục tự nhiên (kiểu *"Cải tiến sau đánh giá vòng 1 → vòng 2"* bằng lời thường, không dùng mã `B01–B07` hay SHA git).

---

## 3. Các Câu Hỏi Mở Để Session B Thảo Luận & Brainstorming Trực Tiếp Với Hiếu

Session A gợi ý 4 câu hỏi trọng tâm để B trao đổi với Hiếu trước khi bắt tay sửa bản Tiếng Việt:

1. **Tên sản phẩm chính thức trong báo cáo & slide (thay cho `HueRAG`):**
   - *Phương án A (khuyến nghị):* **Huế Cố Đô** (khớp 100% tên đang hiển thị trên thanh tiêu đề giao diện web trong ảnh chụp Chương 4).
   - *Phương án B:* Tên mang màu sắc khởi nghiệp khác (ví dụ *HueMate*, *Cố Đô AI*, *HueTrip*) — cần lưu ý có lệch chữ trên ảnh giao diện không.
   - *Phương án C:* Chỉ gọi chung là **"hệ thống"** / **"ứng dụng hỗ trợ trải nghiệm văn hóa và du lịch Huế"** như tên đề tài.
2. **Mức độ giữ chi tiết kỹ thuật ở Chương 3 & Chương 4:**
   - Hiếu muốn giữ sâu những khối kỹ thuật lõi nào để ghi điểm chuyên môn AI/CNTT (ví dụ công thức BM25/RRF, bảng ablation truy hồi, kiểm chứng NLI từng mệnh đề, kiến trúc đóng gói/AWS), và lược giản đến mức nào ở phần luồng xử lý/hằng số/biến thể nội bộ?
3. **Trải nghiệm người dùng thật & định hướng Khởi nghiệp – ĐMST:**
   - Hiếu có từng cho bạn bè/người quen dùng thử hoặc dự định khảo sát nhanh (~10–15 người dùng thử) trước ngày bảo vệ để bổ sung vào Chương 4 không? (Nếu chưa có thì viết trung thực theo đúng kiểm thử kịch bản hành trình người dùng.)
4. **Quyết định cần hỏi GVHD (`TS. Lê Thị Thu Nga`) & góp ý thêm cho Chương 2–5:**
   - Chốt với cô Nga: (a) độ dài thân bài `87` trang (khung mở KN & ĐMST 2026 / Trà My `114` tr.) vs `40–70` trang (`675/QĐ`), (b) chuẩn trích dẫn `APA 7th` + đánh số trang liên tục theo Hướng dẫn 2026 & Trà My vs `[1]` + La Mã TLTK của `675/QĐ`, (c) bỏ Header đầu trang giống bài mẫu Trà My.
   - Hiếu có nhận xét thêm nào khi đọc lướt qua Chương 2, 3, 4, 5 nữa không?

---

## 4. Bộ Tài Liệu Kiểm Toán Đầy Đủ Đã Hoàn Tất Cho Session B Tham Khảo

Ngoài tệp góp ý & đối chiếu này, Session B cần mở cùng 4 biên bản kiểm toán kỹ thuật & quy chuẩn ngày `10/12/2026`:
1. `report_agent/2026-12-10/a_kiem_toan_bao_cao_datn_vi_cua_b.md` — Tổng hợp `16` mục Giỏ 1 (sai code/số liệu/quy chuẩn/`TC` backtick/lỗi hình `hinh_3_9.png`, `hinh_4_13.png`, `hinh_2_1.png`), `20` mục Giỏ 2 (đặc biệt bỏ khuyên *"siết ngưỡng từ chối ảnh"* ở SWOT/Ch.4/Ch.5/`hinh_5_1.png` do ablation `I=36` đã bác bỏ) và `8` câu hội đồng dễ hỏi xoáy.
2. `report_agent/2026-12-10/audit_b_ch123.md` — Chi tiết Ch.1–3, APA & `11` sơ đồ.
3. `report_agent/2026-12-10/audit_b_ch45.md` — Chi tiết Ch.4–5, `15` hình & đối chiếu PA2 `4135afeb`.
4. `report_agent/2026-12-10/audit_b_quy_chuan_vku.md` — Chi tiết đối chiếu trực tiếp `675/QĐ-ĐHVH`, `Hướng dẫn KN ĐMST 2026`, bài mẫu Trà My & `32` trang ảnh PDF `preview_vi/`.
