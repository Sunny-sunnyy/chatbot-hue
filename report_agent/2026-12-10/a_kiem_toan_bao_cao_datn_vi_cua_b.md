# Tổng Hợp Kiểm Toán Kỹ Thuật Độc Lập — Báo Cáo ĐATN Tiếng Việt 106 Trang (Session B)

- **Thời điểm lập:** `10:17 10/12/2026` (`date`)
- **Người tổng hợp:** Session A (điều phối kỹ thuật, đã xác minh trực tiếp trên tệp gốc) từ 3 biên bản kiểm toán độc lập `0 USD` API:
  1. `report_agent/2026-12-10/audit_b_ch123.md` (Phần đầu, Ch.1–3, APA & `11` hình sơ đồ)
  2. `report_agent/2026-12-10/audit_b_ch45.md` (Ch.4–5, `15` hình & kiểm tra `.docx` đối chiếu bảng chuẩn hóa `a27e1087` + PA2 `4135afeb`)
  3. `report_agent/2026-12-10/audit_b_quy_chuan_vku.md` (Đối chiếu trực tiếp tài liệu gốc trong `tài liệu viêt bao cao/`: `675/QĐ-ĐHVH`, `Hướng dẫn KN ĐMST 2026`, bài mẫu Trà My & ảnh PDF `preview_vi/`)
- **Đối tượng kiểm toán:** `/home/minhhieu/hue_rag/tài liệu viêt bao cao/Bao_cao_DATN_Tieng_Viet_Pham_Minh_Hieu_22AD016.docx` (`106` trang PDF, `715` đoạn, `37` bảng, `28` hình nhúng, dựng lúc `19:48 09/12/2026`) cùng `data/viet_bao_cao_datn/draft_vi/` và `assets/`.

---

## 1. Tóm Tắt Điều Hành

- **Bức tranh chung:** Bản thảo Tiếng Việt của Session B đạt nền tảng **rất vững về khối lượng & dữ liệu gốc**: đủ **100%** hạng mục nội dung theo `Bảng I — Hướng dẫn KN & ĐMST 2026` (`Title = 1 tr.`, `Tóm tắt = 1 tr.`, `Ch.1 = 5 tr.`, đủ PESTEL/Porter/SWOT, Lean Startup/Design Thinking/BMC 9 khối/Unit Economics); **100% số liệu trong 8 bảng thực nghiệm gốc `a27e1087`** (`Bảng 4.1–4.9`) khớp với `tables_4_1_to_4_8_reconciled_v2.json`; `29/29` tài liệu TLTK đều được trích dẫn đúng trong bài; `100%` bảng trong `.docx` bật `tblHeader` + `cantSplit` và `0` lỗi vỡ LaTeX `\$` hay `[HINH:`.
- **Chưa nên chốt bản Tiếng Việt hoặc dịch ngay sang Tiếng Anh** vì vẫn còn **16 phát hiện Giỏ 1 (bắt buộc sửa)**, **20 phát hiện Giỏ 2 (nên sửa/đồng bộ trước khi dịch 106 trang)** và **14 gợi ý Giỏ 3**, chủ yếu ở 4 nhóm vấn đề:
  1. **Sai chi tiết code/dữ liệu & vẽ hình Ch.2–4:** nhầm `aeon_mall` vs `kg_le_ba_dang`; sai cơ chế `lich_rev` (`r+1`) & HTTP `409`; sai tên sự kiện SSE `lich`; lỗi vẽ/cắt chữ `hinh_3_9.png`; sai cấu trúc payload Qdrant; mâu thuẫn toán học `6,3 → 7,5 tr.` (`+19,05%` vs `+27,5%`) & thiếu nguồn `VnEconomy` ở `hinh_2_1.png`; biểu đồ `hinh_4_13.png` còn dùng `final_stable` cũ cho tuyến Web (`3,76/12,53s` thay vì `T_total 7,74/16,85s`) và thiếu số tiền `recorded`.
  2. **Lọt mã nội bộ chưa định nghĩa:** `F05`, `F07`, `F08`, `F12`, `C01` lọt vào chính văn Ch.4–5 (`.docx P[597], P[670]`) và tên tệp cắt cụt `deploy/00_KIEN_TRUC...` lọt vào `Bảng 4.10`.
  3. **Khoảng trễ `19:48` vs Gói vá PA2 (`4135afeb`, `19:59–20:51`):** nhiều mục trong Tóm tắt, SWOT (`02_chuong2:106`), Ch.3, Ch.4, Ch.5 và `hinh_5_1.png` vẫn mô tả lỗi đã được vá ở PA2 như việc chưa làm — **nguy hiểm nhất** là SWOT/Ch.4/Ch.5/`hinh_5_1.png` vẫn khuyên *"siết ngưỡng từ chối ảnh"* dù thực nghiệm đối chứng 4 biến thể trên `I=36` đã chứng minh hướng này trượt sàn `Known Top-1 >= 21/24` và đội trễ `>2×`.
  4. **Tuân thủ quy chuẩn VKU (`675/QĐ`) & lỗi xuất `.docx`:** sai số trang tĩnh 6 mục ở Danh mục Bảng/Hình (lệch 1–2 trang); `18/58` trường `TC` dính backtick Markdown thô (nhấn `F9` trong Word sẽ hỏng danh mục); Footer & đánh số Ả Rập lọt sang `Sec 5` TLTK; thiếu đánh số công thức phải `(2.1)`, `(2.2)` và còn `_{...}`, `q_i`, `pass^3` thô; gãy từ giữa chữ ở 5 bảng rộng Ch.4; thiếu dòng `Nguồn:` dưới bảng/hình nguồn ngoài; Header rớt chữ `Generation` trên mọi trang 1–87; và **2 quyết định cần Hiếu hỏi/chốt với GVHD (`TS. Lê Thị Thu Nga`)**: (a) trần độ dài `40–70` trang (`675/QĐ`) vs `87` trang hiện tại (khung mở 2026/mẫu Trà My) và (b) chuẩn `APA 7th` (KN ĐMST 2026) vs `[1]` (`675/QĐ`).

---

## 2. Tổng Hợp Giỏ 1 — Bắt Buộc Sửa Trước Khi Chốt Bản Việt & Dịch Tiếng Anh (`16` mục đã xác minh)

### Nhóm 1A — Sai lệch kỹ thuật, số liệu & hình vẽ (Ch.1–5)
1. **[C1-01] Nhầm bản ghi `null` trong `diem_toa_do_v12.json` (`03_chuong3:349`, Bảng 3.12):** ghi `aeon_mall null`. Thực tế đã xác minh trên JSON gốc: `diem_toa_do_v12.json` có 64 mục và bản ghi `null` là **`kg_le_ba_dang`** (*Không gian lưu niệm Lê Bá Đảng*); còn `aeon_mall` là mục trong `diem_v17` (65 mục) nhưng **không nằm trong `diem_toa_do_v12.json`**.
2. **[C1-02] Sai cơ chế `lich_rev` (`rev=r+1`) & HTTP `409` ở luồng sửa lịch (`03_chuong3:233`, `hinh_3_9.png` bước 5):** code thật (`backend/api/conversations.py:471-473`) sinh `lich_rev` bằng `secrets.token_hex(6)` (chuỗi hex 12 ký tự, không phải `r+1`). Luồng sửa lịch `POST /api/chat/stream` chống đè bằng khóa `conv_lock` (`chat_stream.py:364-365`), không trả `409`; mã `409` chỉ kiểm khi xuất `.pptx`/Sổ tay (`check_itinerary_rev`) và hoàn tác (`undo_with_rev` kiểm chữ ký `ma`).
3. **[C1-03] Sai tên sự kiện SSE `lich` (`03_chuong3:308` Bảng 3.11, `hinh_3_9.png` bước 6):** không có sự kiện SSE tên `lich` trong backend (`chat_stream.py:132-218`) lẫn frontend (`chat.jsx:192-228`). Tên thật là `lich_khung`, `lich_cau`, `lich_xong` (luồng v2) và `lich_trinh` (v1).
4. **[C1-04] Lỗi đồ họa trực tiếp trên `hinh_3_9.png` (bước `3a`):** chữ `3a. hieu_va_ap (<=3 hành động` bị cắt mất dấu `)` và có mũi tên xám thừa đâm xuyên từ `Nhánh Sửa lịch` sang `Nhánh Hỏi đáp` (hai nhánh chạy song song từ `API Gateway`).
5. **[C1-05] Sai lược đồ payload Qdrant (`03_chuong3:338`, `hinh_3_10.png`):** mô tả *"các trường điều kiện"* như trường cấp 1 của payload Qdrant. Thực tế `REQUIRED_PAYLOAD_FIELDS` (`backend/retrieval/full_corpus.py:166-198`) khóa cứng đúng **7 trường** (`chunk_id, source, domain, title, heading_path, search_text, evidence_parts`); điều kiện từ `full_corpus_conditions.json` được gắn vào `evidence_parts` với `role="condition"` và ghép vào `search_text`.
6. **[C1-06] Mâu thuẫn số học `6,3 tr. → 7,5 tr.` (+27,5% vs +19,05%) (`02_chuong2:20-21,24` Bảng 2.1, `hinh_2_1.png`):** nếu tính trên `6,3` triệu thì `7,5` triệu chỉ tăng `+19,05%`; con số `+27,5%` đến từ gốc 2025 đã hiệu chỉnh (`~5,88` tr.) của bản tin cuối năm 2026. Phải thêm chú thích rõ ngay dưới Bảng 2.1 và `hinh_2_1.png`.
7. **[C1-07] Thiếu tài liệu tham khảo `VnEconomy (12/2026)` (`hinh_2_1.png` vs `06_tai_lieu_tham_khao_apa.md`):** chân `hinh_2_1.png` trích `& VnEconomy (12/2026)` nhưng danh mục 29 tài liệu APA không có `VnEconomy`. Cần đồng bộ: thêm nguồn chính xác vào TLTK + Bảng 2.1 hoặc bỏ khỏi chân hình.
8. **[C1-08] Lọt 5 mã kiểm toán nội bộ chưa định nghĩa (`F05`, `F07`, `F08`, `F12`, `C01`) (`04_chuong4:149` `.docx P[597]`, `05_chuong5:23` `.docx P[670]`):** đã xác minh trực tiếp trong `draft_vi/` — cả 5 mã không hề có trong bảng viết tắt hay văn bản, phải thay bằng mô tả kỹ thuật bằng lời thường.
9. **[C1-09] Biểu đồ `hinh_4_13.png` (PDF p.91) vẽ sai chuẩn `T_total` & thiếu `recorded`:** Panel A vẫn vẽ cột Web `3.76s / 12.53s` (`final_stable` cũ) và đặt Ảnh thuần `2.16s / 5.39s` dưới tiêu đề `final_stable` trong khi `T_total` thật là Web `7,74s / 16,85s` và Ảnh+chat `3,94s / 8,89s`; Panel B đề tiêu đề `(công thức token / recorded)` nhưng bỏ trống số `recorded` ở dòng Formal Serving (`$0,205867`) và Tổng Formal (`$0,429863`).

### Nhóm 1B — Quy chuẩn VKU `675/QĐ-ĐHVH` & lỗi dựng `.docx`
10. **[Q1-01] Sai số trang tĩnh 6 mục trong Danh mục Bảng/Hình + `18/58` trường `TC` dính backtick `` ` `` thô:**
    - Lệch số trang PDF thật: `Bảng 2.4` (`10`→`11`), `Bảng 2.5` (`11`→`12`), `Bảng 2.8` (`16`→`17`), `Bảng 3.10` (`40`→`41`), `Hình 4.11` (`65`→`66`), `Hình 4.12` (`67`→`69`).
    - `18/58` trường `TC` chứa dấu `` ` `` thô (`P317`, `P372`, `P469`, `P486`, `P591..P615`), khiến nhấn `Ctrl+A` → `F9` trong Word sẽ in dấu `` ` `` ra Danh mục Bảng/Hình.
11. **[Q1-02] `Sec 5` TLTK còn Footer `Phạm Minh Hiếu - 22AD` & đánh số Ả Rập (`88–90`) (`675/QĐ tr.19–20, 25`):** quy định chỉ ghi Footer ở Mở đầu → hết Kết luận, còn TLTK & Phụ lục đánh số La Mã (`xiii–xv`) và không có Footer tên tác giả (trừ khi GVHD duyệt theo mẫu Trà My).
12. **[Q1-03] Độ dài phần chính `87` trang vượt trần `40–70` trang của `675/QĐ tr.18`:** cần hỏi xác nhận GVHD (giữ ~87 trang theo khung mở KN & ĐMST 2026 / mẫu Trà My `114` trang, hay cắt/đẩy bảng dài sang Phụ lục để xuống `≤ 70` trang).
13. **[Q1-04] Chuẩn `APA 7th` (Hướng dẫn 2026) vs `[1]` tách Việt–Anh (`675/QĐ tr.21–25`) & tên mục `TÀI LIỆU THAM KHẢO`:** đổi tiêu đề mục thành `DANH MỤC TÀI LIỆU THAM KHẢO` (`675/QĐ tr.19, 22`) và xác nhận với GVHD giữ chuẩn `APA 7th` theo Hướng dẫn 2026.
14. **[Q1-05] Công thức toán không đánh số bên phải & còn LaTeX/ASCII thô (`P350`, `P351`, `P354`, `P398`, `pass^3`):** 3 công thức độc lập (`BM25`, `RRF`) thiếu số `(2.1)`, `(2.2)` căn phải (`675/QĐ tr.23–24`) và còn `∑_{i=1..n}`, `∑_{r ∈ R}` thô; văn xuôi/bảng còn `q_i`, `pass^3` thay vì `qᵢ`, `pass³`.
15. **[Q1-06] Gãy từ giữa chữ nặng ở 5 bảng rộng Ch.4 (`Bảng 4.2, 4.3, 4.4, 4.5, 4.7`):** dùng `tblLayout="auto"` làm cắt đôi `corpus_answ/erable`, `Accuracy / Completen/ess`, `ΔComp = -/0,175`, `INCOMPL/ETE)`. Cần cố định `tblLayout="fixed"` hoặc xoay ngang (`Landscape`) theo `675/QĐ tr.19` + đổi nhãn cột hẹp sang tiếng Việt gọn.
16. **[Q1-07] Thiếu dòng `Nguồn:` dưới bảng/hình dẫn nguồn ngoài, kiểu chữ caption & tách đôi `Bảng 4.3`/`4.7`:** thêm dòng `Nguồn:` dưới `Bảng 2.1–2.4`, `Hình 2.1`, `Hình 4.14` (`675/QĐ tr.23`); chuẩn hóa kiểu chữ caption Bảng/Hình (`675/QĐ tr.24`); tách rõ `Bảng 4.3a/4.3b` và `Bảng 4.7a/4.7b` (vì khác cấu trúc cột). Ngoài ra **`Lời cảm ơn`** chưa có số `i` và chưa vào `Mục lục` (`675/QĐ tr.19–20`, khác mẫu Trà My — chốt cùng câu hỏi GVHD).

---

## 3. Tổng Hợp Giỏ 2 — Nên Sửa / Đồng Bộ Trước Khi Dịch Tiếng Anh (`20` điểm chính từ 3 biên bản)

1. **Đồng bộ Gói vá hậu kiểm PA2 (`4135afeb`) mà KHÔNG trộn lẫn bảng số gốc `a27e1087` (`G2-01` Ch.1–3 & Ch.4–5):**
   - **Giữ nguyên 100%** số liệu `Bảng 4.1–4.9` trên mốc đóng băng `a27e1087`.
   - **Bổ sung tiểu mục ngắn cuối mục 4.2** (ví dụ *`4.2.9. Khắc phục các lỗi cấu trúc sau đánh giá (mốc 4135afeb)`* với bảng trước/sau ~6 dòng, `$0,158478`): `M=14` `3/14→8/14` (`0` vi phạm bậc thang nhiều qua `315` tổ hợp), web paired `1/8→7/8` (`0/6` bịa), trí nhớ lời dặn `3/3` tuần tự + `5/5` đồng thời (`0` retraction), đổi mưa & `.docx` (`0` raw slug), ablation ảnh `I=36` giữ `mac_dinh` + trung tính câu ghép UI, sửa tìm kiếm `"bánh bèo"` (`3` bài), icon mưa `>= 60%`, `0/5` tràn mobile.
   - **Bắt buộc sửa lời khuyên mâu thuẫn thực nghiệm (`B06a`):** ở `02_chuong2:103,106` (SWOT), `04_chuong4:186,247`, `05_chuong5:20-23,39` và `hinh_5_1.png`, **bỏ ngay khuyến nghị *"siết ngưỡng từ chối ảnh trên VLM"*** (vì ablation 4 biến thể trên `I=36` đều trượt sàn `Known >= 21/24` và chậm `>2×`), chuyển sang hướng dùng bộ nhúng thị giác chuyên biệt (`CLIP`/`SigLIP`); đồng thời rút các lỗi đã vá khỏi danh sách "sắp làm" ở Tóm tắt, SWOT, Ch.3 (`03_chuong3:158` bỏ *"khắc phục ở Chương 5"*), Ch.5 và `hinh_5_1.png`.
2. **Độ chính xác chi tiết code & số liệu trong Ch.1–5:**
   - Số vòng công cụ cơ sở `so_vong_cong_cu = 5` (hằng dự phòng `ASSISTANT_MAX_TURNS = 4`), tối đa `6` vòng (`02_chuong2:144`, `03_chuong3:136`, `hinh_3_2`, `hinh_3_4`).
   - `26 route decorator + 1 app.mount("/static")` thay vì `27 route decorator` (`03_chuong3:301`).
   - `9 trang cho du khách + 1 trang Theo dõi quản trị = 10 trang SPA` (`03_chuong3:319`, `hinh_3_1`, `hinh_3_2`).
   - Diễn đạt `SO_THICH_TOI_DA = 5` (UI ẩn `chup_anh` nên hiện `4`) & tách `TRAN_PHUT_KHU = 60 phút` sang `validator.py` / `schedule_edit` (`03_chuong3:214,217`, `hinh_3_5`).
   - Chú thích cơ cấu `136 = 133 KS + 2 biệt thự + 1 loại khác` tại Bảng 3.12 (`03_chuong3:351`).
   - Làm rõ `17/18` (`16 PASS / 2 PARTIAL / 0 FAIL`) và `41/42` ngoài Formal trong Tóm tắt/Ch.1 (`00_phan_dau:98`, `01_chuong1:35`).
   - Liệt kê đủ 9 cờ tắt (bổ sung 5 cờ còn thiếu) ở Bảng 3.1 (`03_chuong3:24`), thêm `c7i-flex`/`m7i-flex` vào `hinh_3_6.png`, chú thích `HUE_TRA_WEB:-false` trong `compose.yml` ở §3.2.6.
   - Sửa `hinh_4_12.png` (bổ sung `4/52 = 7,69%` theo ma trận hành động bên cạnh `2/52 = 3,85%` Judge), `hinh_4_14.png` (ghi `95,78% chung (96,55% nhóm kho)` cho khớp `04_chuong4:275`), bổ sung `abstention_flip = 1/10 (10,0%)` vào `Bảng 4.8`, sửa mô tả ca `R41` ở `04_chuong4:148` (lỗi cảnh báo dòng khung 7 ngày, không phải bịa kiến thức), và đổi *"đã chứng minh nDCG@10 = 0,7628"* ở `hinh_5_1.png` thành *"đạt đỉnh nDCG@10 = 0,7628"* (vì CI chạm `0`).
3. **Sạch vết nội bộ & học thuật hóa ngôn từ:**
   - Gỡ mã commit `c0f07a29` (`03_chuong3:321`), bớt lặp `a27e1087` trên tiêu đề hình; đổi `404/lọc` & bỏ chữ `Booking.com` trên `hinh_3_1.png`; đổi `khung vàng` → `khối thông tin bổ sung` trên `hinh_3_4.png`.
   - Thay chuỗi cắt cụt `Tài liệu thiết kế deploy/00_KIEN_TRUC...:` ở `Bảng 4.10` (`P[652]`), tên script nội bộ `judge_rubric_nli.py:321-322`, `phieu_cham_tay_20_ca.md`, `ux15_*`, `tables_4_1_to_4_8.json` (trên `hinh_4_11`, `4_12`) và số dòng cứng `planner.py:148-160` bằng mô tả học thuật sạch; thay ô `[Chờ bổ sung sau khi hoàn tất chấm tay 20 ca]` ở `Bảng 4.8` bằng số liệu thật (nếu Hiếu chấm) hoặc câu văn hoàn chỉnh bỏ dấu ngoặc vuông `[...]`.
4. **Chuẩn APA & phản biện kinh doanh (KN & ĐMST):**
   - Sửa 5 trích dẫn 3 tác giả ở `02_chuong2:9,211` sang dạng `et al.` ngay từ lần đầu theo APA 7th §8.17; bổ sung nguồn chính thức cho số liệu `Hue-S` (`>1,3 tr.`) và `Huế TRIPO` (`31/10/2026`).
   - Gia cố 3 điểm dễ bị vặn ở §4.3: (a) độ nhạy *Prompt Cache* khi tải thưa (chỉ `35` chuyến/ngày → cache giảm mạnh từ `84,77%`); (b) điểm hòa vốn `7` đối tác B2B chưa tính phí API khách B2C miễn phí, công cập nhật kho/dữ liệu và CAC; (c) ghi rõ doanh thu *affiliate* từ nút *Tìm giá* là kế hoạch Giai đoạn 3 (chưa gắn đối tác đặt phòng ở MVP).
5. **Định dạng `.docx` theo `675/QĐ` & ảnh chụp trang bìa:**
   - **Header/Footer:** Header chuyển sang **căn trái**, rút vừa **1 dòng** (không để chữ `Generation` rớt lẻ suốt 87 trang) và in nghiêng cả Footer (`675/QĐ tr.25`).
   - **Trang Bìa & Nhận xét GVHD:** chỉnh cân độ rộng cột bảng bìa (`T01`/`T02`) để thông tin không lệch hẳn sang nửa phải (nhìn rõ qua ảnh chụp màn hình trang bìa `report_agent/2026-12-10/ảnh của hiêu/1.png`); gỡ `ĐẠI HỌC ĐÀ NẴNG` hoặc đối chiếu quy chuẩn bìa, cỡ chữ `TÊN ĐỀ TÀI:` `16 pt`, gạch chân dưới `KHOA`, đổi `Viền nét đơn`; kiểm lại `Ngành` vs `Chuyên ngành` (hiện ghi trùng `Khoa học dữ liệu và Trí tuệ nhân tạo`); căn giữa khối chữ ký GVHD ở nửa phải + ghi sẵn `TS. Lê Thị Thu Nga`.
   - **Mục lục, Danh mục Bảng/Hình, Viết tắt & Typography:** đảo `S3` lên trước `SaaS` (`T03`); thêm chữ `Trang` ở đầu `Mục lục`, bỏ in đậm toàn bộ LOT/LOF, co nhẹ giãn dòng mục lục để tránh tràn 3–4 dòng sang trang `iv`/`xi`, sửa chấm dẫn `. .1`/`. .43`; phân biệt cỡ chữ `Heading 2` (`14 pt`) > `Heading 3` (`13 pt`); xử lý "sông trắng" `PDF p.100` (`bang_luu_tru_lich_v8_homestay`) và sửa `#s=....` thành `#s=...`.
   - *(Lưu ý nội bộ cho B: bổ sung 3 chi tiết sót trong `01_quy_dinh_vku_675qd.md` và sửa số trang tổng kết trong `06_kiem_dinh_bao_cao_vi.md`.)*

---

## 4. Giỏ 3 — Gợi Ý Đánh Bóng Nhẹ (`14` điểm tùy chọn)

1. `hinh_3_10.png`: thêm dấu cách `set HUE_STATE_DB_PATH` (hoặc `đặt HUE_STATE_DB_PATH`).
2. `hinh_3_6.png`: ghi đúng tên 9 Metric Filters (`ChatRequests`, `ChatSystemErrors`...).
3. Thống nhất chữ `HueRAG` (sản phẩm) vs `hue_rag` (tên repo) trên `hinh_3_1`, `3_2`, `3_7`, `4_14`.
4. Chỉnh nhỏ APA trong `06`: `03 tháng 01` → `3 tháng 1`, `08 tháng 12` → `8 tháng 12`, đồng bộ `arXiv` không kèm `v5` nếu URL không có `v5`.
5. Thống nhất `10 MiB`/`10 MB`, chú thích `467` dòng (`455` tên quán duy nhất), bổ sung `full_corpus_conditions` trong hộp 9 bảng ở `hinh_3_10.png`.
6. Chụp lại `hinh_4_7.png` và `hinh_4_9.png` ẩn sticky navbar khi chụp full-page để không cắt ngang ảnh Đại Nội / tiêu đề chia sẻ.
7. Thống nhất dấu phẩy `,` cho số thập phân trên cột các biểu đồ `hinh_4_11`, `4_12`, `4_13` (`2.89s` → `2,89s`).
8. Chú thích nhỏ `6` điểm vs `7` điểm trên `hinh_4_10.png`.
9. Bổ sung 3–4 dòng KPI thí điểm MVP (tỷ lệ quét QR, lượt xuất lịch, tỷ lệ chuyển đổi trả phí) ở §4.3.3.
10. Gỡ câu tự sự dưới tiêu đề TLTK (`P686`), tô nền nhạt hàng đầu bảng cho dễ đọc, tăng nhẹ cỡ chữ `Hình 4.14`, đổi `Lời cảm ơn` sang chữ đứng nếu muốn dễ đọc hơn khi in.

---

## 5. Danh Sách 8 Câu Hội Đồng VKU Dễ Hỏi Xoáy Nhất (Hiếu Chuẩn Bị Trả Lời)

1. **Sao `native_hybrid_rrf` đạt `nDCG@10 = 0,7628` (cao hơn `0,7440` của `dense_bm25_rrf`) mà không bật làm mặc định?** → Chỉ mới thắng ở bước lấy đoạn E1 và có `Ctx Evidence Recall Strict` thấp hơn nhẹ (`0,8917` vs `0,9083`); chưa chạy kiểm định E2 đầu cuối nên giữ kỷ luật thực nghiệm không đổi cấu hình vội.
2. **E1 `dense_bm25_rrf` thắng `+0,0398`, sao E2 đầu cuối (`n=40`) lại hòa (`p = 0,375`) và `Completeness` giảm `-0,175`?** → Do cơ chế agent tìm kho tối đa 3 lượt tự bù ở các câu thiếu ý; tập `n=40` cần cỡ mẫu lớn hơn và thiết kế đảo thứ tự AB/BA.
3. **Bảng 2.1: `6,3 triệu → 7,5 triệu` sao lại ghi `+27,5%`?** → Phải sửa & giải thích nguồn ngay trong bài (G1-06).
4. **Sao nói kiến trúc lập lịch tất định `CanonicalItinerary` là cốt lõi mà `M=14` chỉ đạt `3/14` (`21,4%`)?** → Bắt buộc cập nhật tiểu mục hậu kiểm `4135afeb` lên **`8/14` (`57,1%`)**, `59/66` lượt sạch, `0` lỗi bậc thang nhiều qua `315` tổ hợp, và giải thích `4/6` ca còn lại là chủ đích bảo vệ hợp đồng từ chối an toàn.
5. **Khác gì so với `Hue-S` (>1,3 triệu user) và `Huế TRIPO` (chính quyền ra mắt 10/2026) để thu phí B2B?** → Định vị *white-label / embedded concierge* tại quầy check-in của từng khách sạn/homestay (QR dẫn thẳng kho kiểm chứng NLI, đổi mưa tức thì, xuất `.pptx`/`.docx` mang thương hiệu cơ sở), không cạnh tranh cổng hành chính công.
6. **Chi phí `$0,000645/lượt` và Prompt Cache `84,77%` có giữ được khi tải thật thưa (`35` chuyến/ngày)?** → Bổ sung phân tích độ nhạy khi cache xuống `20–30%` và cộng chi phí người dùng miễn phí B2C vào bài toán hòa vốn.
7. **Vì sao không lưu lịch trình vào `localStorage` của trình duyệt (vẫn 0-PII)?** → Tránh lệch phiên `ConversationStore`/chữ ký `lich_rev` khi nhiều người dùng chung thiết bị hoặc tải lại trang, đồng thời đã cung cấp link chia sẻ không trạng thái `#s=...`.
8. **Rủi ro phụ thuộc 1 model `gpt-6-luna` và bảo trì dữ liệu 269 bài + 4 bảng JSON khi quán đóng cửa theo mùa?** → Nêu rõ lớp cấu hình tách rời `provider` + kiểm định lại Structured Output khi đổi model, cùng công cụ đề xuất–duyệt–cập nhật từng phần (`cap_nhat_rieng`) cho kho tri thức.

---

## 6. Khối "Tin cho B" (Sẵn Sàng Để Hiếu Chuyển Sang Session B)

```text
Tin cho Session B:
Session A vừa hoàn tất kiểm toán độc lập toàn bộ Báo cáo ĐATN Tiếng Việt 106 trang (đối chiếu trực tiếp với code main @ eb0122b1, bảng số liệu Chương 4 chuẩn hóa, gói vá PA2 4135afeb và bộ tài liệu gốc trong `tài liệu viêt bao cao/`).
Đề nghị B đọc kỹ 4 tệp biên bản ngày 10/12/2026 trước khi chốt bản Tiếng Việt, chuyển ngữ Tiếng Anh và làm Slide:
1. Tổng hợp điều hành & danh sách chốt sửa: report_agent/2026-12-10/a_kiem_toan_bao_cao_datn_vi_cua_b.md
2. Chi tiết Ch.1–3, APA & hình sơ đồ: report_agent/2026-12-10/audit_b_ch123.md
3. Chi tiết Ch.4–5, biểu đồ & đối chiếu `.docx` / PA2: report_agent/2026-12-10/audit_b_ch45.md
4. Chi tiết quy chuẩn VKU 675/QĐ, Hướng dẫn KN ĐMST 2026 & bài mẫu: report_agent/2026-12-10/audit_b_quy_chuan_vku.md

Ưu tiên xử lý toàn bộ 16 mục Giỏ 1 (lỗi code `kg_le_ba_dang`, `lich_rev`, SSE `lich_khung`/`lich_cau`/`lich_xong`, payload Qdrant 7 trường, vẽ lại `hinh_3_9.png`, `hinh_4_13.png`, chú thích `6,3→7,5 tr.` & nguồn VnEconomy ở `hinh_2_1.png`, xóa sạch mã nội bộ `F05/F07/F08/F12/C01`, sửa 6 số trang Danh mục + 18 backtick ở trường `TC`, đánh số công thức & sửa LaTeX thô, sửa gãy từ bảng Ch.4, thêm dòng `Nguồn:` & tách `4.3a/b`, `4.7a/b`) và các mục Giỏ 2 (đặc biệt: giữ nguyên bảng gốc `a27e1087` nhưng thêm tiểu mục hậu kiểm `4135afeb`, BỎ đề xuất "siết ngưỡng từ chối ảnh" ở SWOT/Ch.4/Ch.5/`hinh_5_1.png` thay bằng CLIP/SigLIP, căn trái Header 1 dòng & cân bảng bìa). Các câu hỏi chốt quy chuẩn (`40–70` vs `87` trang, `APA` vs `[1]`, `Ngành/Chuyên ngành`) sẽ do Hiếu hỏi GVHD và báo lại B.
```
