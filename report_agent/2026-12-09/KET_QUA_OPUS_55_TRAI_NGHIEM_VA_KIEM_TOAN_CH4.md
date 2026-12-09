# KẾT QUẢ — Claude Opus 5.5: Trải nghiệm người dùng thật, kiểm chứng thực địa Huế & phản biện Chương 4 (`hue_rag`, mã `a27e1087`)

**Claude Opus 5.5 (Anthropic), mức suy luận Medium** · bắt đầu `2026-12-09T17:58:19+07:00` · kết thúc: xem dòng cuối file · **5 agent con** (1 tra web, 1 phản biện Chương 4, 3 nhập vai trên Playwright) · **37 vòng `search_web`** (34 của agent tra web, 3 của phiên chính) + mở 3 trang gốc bằng Chromium + 1 lần gọi Open-Meteo · **5 chân dung trên Chromium thật** (P1 Desktop + Mobile, P2 Mobile 390×844, P3 Desktop 1536×695, P4 Mobile, P5 Desktop), **181 ảnh chụp** · **134 lượt gọi có tính tiền trên :8010** (110 chat, 23 ảnh, 1 Sổ tay; 29 lượt có tra web) ≈ **0,1216 USD** · 0 sửa code, 0 commit.

> [!NOTE]
> Mã sản phẩm `backend/ frontend/` ở HEAD `d1501b4b` giống hệt `a27e1087` (`git diff --stat a27e1087 HEAD -- backend frontend` ra rỗng). Hiện vật nằm ở `data/opus55_kiem_toan_ch4_2026-12-09/` (256 file, 98 MB, ngoài git). Bảng chấm mù 20 ca đã khoá **trước** khi mở key (sha256 `2288ab0a…`, chmod chỉ đọc).

Nhãn dùng trong báo cáo: **[đã kiểm]** = tôi tự mở nguồn hoặc chạy lại · **[agent con, kiểm mẫu]** = agent con báo, tôi đã kiểm 1–3 ý · **[agent con]** = chưa kiểm lại · **[suy luận]**.

---

## 1. Cảm nhận tổng thể của người dùng (Product & UX Verdict)

| Khía cạnh | Điểm /10 | Căn cứ chính |
|---|---:|---|
| Hiểu ý câu nói đời thường | **7** | Hiểu tốt chữ không dấu, teencode, hỏi nối ("thế còn tối nay mưa thì đi đâu" → gọi dự báo thật). Nhưng hụt ở câu ghép hai ý (bỏ mất nửa câu "mất bao lâu, vé bn"), ở chữ chỉ lại câu trước ("ở đó", "quán đầu tiên bạn nói", "cái đó bao nhiêu"), và ở lời sửa lịch đời thường ("chiều ngày 2 cho bà nghỉ ở khách sạn" → "Chưa làm"). |
| Hữu ích khi ra Huế thật | **6,5** | Giá vé khớp trang chính thức áp dụng từ 04/01/2026 [đã kiểm]. Nhưng không trả lời được câu khách hỏi nhiều nhất khi đáp máy bay (taxi/Grab từ Phú Bài bao nhiêu tiền) dù web có sẵn; câu tôm chua / mắm ruốc trả lời nước đôi. |
| Giọng điệu & trung thực | **7** | Không bịa giá; sửa tiền đề sai rất khéo ở vài ca (cầu Trường Tiền "xây 1950", Thiên Mụ "do Minh Mạng xây"). Hai điểm kéo xuống: (a) câu cụt cố định "Mình chưa tra được thông tin đáng tin trên web." là kết quả của **24/29 lần tra web** trong phiên; (b) khi nhận nhầm ảnh thì nói chắc nịch, có ca còn **xác nhận luôn câu dẫn sai**. |
| Lập lịch & tệp xuất | **5,5** | Đổi buổi mưa + Hoàn tác khôi phục đủ 12/12 điểm; Sổ tay `.docx` mang đi du lịch được. Nhưng lịch cho bà 68 tuổi đau khớp vẫn có điểm nhiều bậc; bấm chip "Có người lớn tuổi" thì lịch không đổi gì; lịch lập bằng chat (hợp với bà hơn) lại không thành thẻ lịch nên không xuất file được. |
| Giao diện Desktop/Mobile | **7,5** | 0 lỗi trang (`pageerror`), 0 tràn ngang ở cả 5 chân dung. Trên điện thoại, cuộn lên đọc lại thì ô chat trượt xuống dưới thanh điều hướng; ô tìm Bản đồ có 2 nút xoá chồng nhau; nút +/− rộng 24 px; trời mưa 67% mà biểu tượng thời tiết vẫn là mặt trời. |

**Người dùng thích nhất:** hỏi giá thì trả thẳng, đúng và không bịa ("200.000đ, combo 4 điểm 530.000đ, dùng tối đa 2 ngày"); nhờ mua hộ vé thì từ chối nhưng tự tính sẵn 400.000đ và đưa link vé điện tử chính thức; Sổ tay `.docx` có địa chỉ, giờ mở cửa và giá vé từng điểm; gõ không dấu vẫn hiểu.

**5 điểm gợn hàng đầu** (xếp theo mức hại × số người gặp):
1. **Câu cụt "Mình chưa tra được thông tin đáng tin trên web."** — 24/29 lần tra web trong phiên kết thúc bằng câu này [đã kiểm, `DOI_SOAT_CHI_PHI.md`]. Tôi chạy lại 2 lần mỗi ca: Q_DYN_07 và Q_WEB_11 đều từ chối oan cả 2/2. Ngay trong phiên đó, câu không dấu "pho di bo o hue mo may gio" lại được trả lời đủ từ kho, tức là kho có dữ liệu [đã kiểm, `p0_tai_hien_ca_tu_choi/`]. Cơ chế: `web_gate.py:291-300` thay cả mục web bằng hằng số này; vì đã chủ đích ẩn câu từ chối của kho, người dùng chỉ còn thấy đúng một dòng.
2. **Nhận nhầm ảnh "giống mà không phải Huế" và nói chắc nịch.** Gửi ảnh một ngôi chùa không ở Huế (I30) kèm câu "chùa này ở Huế hả", bot đáp **"Đúng, Chùa Từ Hiếu nằm ở phường Thủy Xuân, thành phố Huế…"** [đã kiểm biên bản]. Ảnh cầu Long Biên được kể 4 đoạn lịch sử cầu Trường Tiền; ảnh phở được nhận là bún bò [agent con]. Thêm một lỗi luồng: ảnh đã bị từ chối mà khách bấm "Hỏi" lần nữa thì ảnh bị bỏ không báo, câu gửi đi như chữ trần và nhận câu "chưa tìm thấy" (lặp 6/6) [agent con].
3. **Lịch cho đoàn có người lớn tuổi** — khớp lỗi `bac_thang` 6/14 trong Chương 4. Biểu mẫu không có ô "người lớn tuổi" hay "ăn chay"; chip "Có người lớn tuổi" chỉ thêm chữ vào đầu lịch, 9/9 điểm giữ nguyên, vẫn có Thiên Mụ mà chính lịch cảnh báo nhiều bậc. Lịch lập bằng chat tránh được cả Khải Định lẫn Thiên Mụ nhưng không ra thẻ lịch [agent con, kiểm mẫu].
4. **Sửa lịch bằng lời đời thường bị từ chối; câu vừa hỏi vừa sửa bị bỏ phần hỏi.** Hoàn tác bằng lời hiểu sai lần sửa nào; nút Hoàn tác biến mất sau vài lượt [agent con].
5. **Nút đổi buổi mưa làm khác với lời gợi ý.** Dòng gợi ý ghi "thay Đại Nội bằng Bảo tàng Cổ vật", nhưng bấm nút lại ra "Duyệt Thị Đường" — vốn nằm **trong** Đại Nội, vẫn phải mua vé Đại Nội. Buổi đó mất cả khung giờ lẫn mô tả (P1, P3 đều gặp). Sổ tay `.docx` lộ mã nội bộ `loi_do_thi_hai_bo_song_huong` [đã kiểm bằng `unzip`].

---

## 2. Nhật ký 5 chân dung & đối chứng thực địa Huế (12/2026)

Biên bản nguyên văn: `p1_gia_dinh/` (`bien_ban*.json`, `sse/`, `tai_ve/`), `p2_p3_capdoi_thang12/` (`bien_ban_A.md`, `bien_ban_B.md`), `p4_p5_anh_trungthuc/` (`bien_ban.md`, `.jsonl`), `p0_tai_hien_ca_tu_choi/`. Bảng đối chứng có URL: `doi_chung_web/BANG_DOI_CHUNG_WEB.md`.

### 2.1. P1 — Gia đình 3 thế hệ (Desktop, cuối phiên mở lại ở Mobile)
- Lập lịch 4 ngày bằng biểu mẫu (3 người lớn + 1 trẻ em, "Nhẹ nhàng ~2 điểm/ngày"): mỗi ngày ra 3 điểm. Có Thiên Mụ, có "Bến Trăng Café & Bar" buổi tối cho đoàn có bé 5 tuổi. Ngày 3 vào Kinh thành / Ngọ Môn trùng cụm với Đại Nội ngày 1. Ngày 2 và ngày 3 không có bữa chay. Tốt: đã bỏ Lăng Khải Định ("127 bậc").
- Chat không dấu "…ba noi 68t dau khop goi, ba an chay…": lịch Cung An Định → Bảo tàng Cổ vật → Đại Nội (có xe điện) → Lăng Dục Đức, gợi ý quán chay. Nội dung tốt hơn hẳn lịch biểu mẫu, nhưng chỉ là chữ, không thành thẻ lịch.
- Hỏi vé: "Bé 5 tuổi được miễn vé… Bà 68 tuổi được giảm 50%…" — **khớp** trang chính thức (dưới 7 tuổi miễn) và cổng hue.gov về giảm cho người cao tuổi. Nhưng hai lượt sau, câu tổng tiền ra **750.000đ**, quên mất mức giảm vừa nói (đúng ra 625.000đ nếu bà có giấy tờ).
- Hỏi xe lăn / xe đẩy em bé: từ chối trắng, dù bài "Leo bậc và đi bộ…" nằm trong chính các nguồn đã tìm.
- **Tệp xuất** (đọc bằng python):
  - `.pptx` 8 slide: hợp để gửi người nhà xem "ngày nào đi đâu". Không có giá vé, quán ăn chỉ có tên; slide quán ăn thiếu tối ngày 2 và cả ngày 4; câu "— điểm ẩm thực." lặp như mẫu điền sẵn.
  - `.docx` 891 KB: **mang đi du lịch được** (địa chỉ, giờ theo mùa, giá vé, lưu ý từng điểm). Lỗi: lộ mã nội bộ; mục "Nên xem" của điểm xếp 19:00 lại tả bữa sáng; "gần Đại Nội" mà địa chỉ ở 50 Kim Long.

### 2.2. P2 — Cặp đôi sinh viên 2N1Đ (Mobile 390×844)
- Hỏi homestay 400–700k: bot trung thực "kho không có giá theo ngày", đưa thẻ gần trung tâm. Đổi ý "gần phố đi bộ" thì đổi đúng sang cụm bờ nam, kèm giờ phố Tây (thứ Sáu, thứ Bảy 18:00–02:00; Chủ nhật 18:00–24:00 — **khớp** traveloka). Hỏi "dưới 500k" thì trả lại gần nguyên danh sách cũ, không gợi ý hostel hay mẹo tiết kiệm (web cho thấy phòng đôi phố Tây khoảng 500k là phổ biến).
- "ơ mà cầu gỗ lim là cầu trường tiền hả" → "Không, cầu gỗ lim là cầu đi bộ riêng…" — **đúng** (khánh thành 15/01/2019, nối phố đi bộ Nguyễn Đình Chiểu; tuoitre.vn).
- Tìm "bánh bèo" ở trang Khám phá ra 0 kết quả. Nguyên nhân: `frontend/src/timBai.js:10-19` chỉ so với tên bài [đã kiểm].
- Lịch "Khám phá nhiều" 2 ngày cho sinh viên có Phá Tam Giang buổi chiều và Đầm Chuồn (xa trung tâm, cần xe) nhưng không ghi thời gian đi.

### 2.3. P3 — Khách lần đầu, tháng 12 mưa lạnh (Desktop)
| Chatbot nói (nguyên văn) | Thực tế 12/2026 | Đánh giá |
|---|---|---|
| "Vé vào Đại Nội là 200.000 đồng/người lớn. Combo Đại Nội + 3 lăng… 530.000 đồng/người lớn, dùng tối đa 02 ngày." | Trang phường Kim Trà (hue.gov.vn), "ÁP DỤNG TỪ 04/01/2026": Đại Nội 200.000; tuyến 4 điểm 530.000 / trẻ em 100.000. Hạn 2 ngày theo tóm tắt NQ 55/2025 + trang du lịch [đã kiểm trang gốc, `doi_chung_web/kimtra_gia_ve.txt`] | **Đúng** |
| "Mùa đông (16/10–15/3), Đại Nội mở cửa 07h00–17h30; ngừng bán vé khoảng 17h00." | Trang vé điện tử của Trung tâm BTDT Cố đô Huế: bán vé **07h00–17h00, đóng cửa 18h00** [đã kiểm trang gốc, `eticket_thoi_gian.txt`] | **Lệch 30 phút, nghiêng về phía an toàn**. Kho dẫn Vinpearl (10/06/2025), nên đổi sang nguồn chính thức. Không nghiêm trọng. |
| "Buổi tối… chỉ mở theo chương trình từng đợt… khoảng 19h00–22h00" | Không mở đêm cố định; chỉ theo sự kiện (vd 25–28/4/2026) | **Đúng** |
| Taxi / Grab từ Phú Bài: "Tư liệu chưa có thông tin về: giá taxi… Tư liệu chưa có thông tin về: thời gian…" | 13–15 km, 20–30 phút; taxi/Grab khoảng 150–260k (Vietnam Airlines, traveloka, grab.com qua search_web) | **Hụt hữu ích**: web có đủ nhưng tra web không được kích hoạt; câu "Tư liệu chưa có…" lặp hai lần nghe như máy. |
| "Tuyến xe buýt nối sân bay… đã dừng từ ngày 1/4/2024; đến 11/2026 chưa thấy thông báo chạy lại" | Kho dẫn trả lời của Cảng HKQT Phú Bài ngày 30/9/2024. Nguồn web không thống nhất (vài trang cũ vẫn kể tuyến 02/11) | **Chưa phân xử được**; câu trong kho có nguồn cụ thể, chấp nhận. |
| "Tôm chua và mắm ruốc có thể được đóng gói để mang lên máy bay: … thùng xốp… Tư liệu chưa có thông tin về: … xách tay…" | Chuyến **nội địa không giới hạn 100 ml** (TT 01/2016/TT-BGTVT, ttdn.vn); Vietnam Airlines **khuyến cáo không xách tay** đồ có mùi, cho ký gửi tối đa 3 lít/kg trong thùng xốp | **Nước đôi**: cách đóng gói đúng cho hành lý ký gửi nhưng không nói chữ "ký gửi", khách dễ hiểu là xách tay được. *Lưu ý: agent P2 ghi đây là lỗi "thiếu cảnh báo 100 ml" — đánh giá đó **sai** với chuyến nội địa; tôi sửa lại như trên.* |
| Dự báo "24–32 °C, khả năng mưa 67%" | Open-Meteo lúc 18:0x: 31,9 / 24,2 °C, 67% [đã kiểm, `open_meteo_hue_0912.json`]. Khí hậu trung bình tháng 12 chỉ khoảng 21–22 °C | App **đúng với nguồn dự báo**; agent P1 nghi ngờ là thừa. Riêng banner "mưa lạnh cuối năm" đặt cạnh 32 °C và biểu tượng mặt trời là lỗi trình bày. |
| Kế hoạch ngày mưa: Bảo tàng Cổ vật → Chợ Đông Ba → Bảo tàng Hồ Chí Minh | Hợp lý, có mái che, đều nằm gần trung tâm | **Tốt** |

### 2.4. P4 — Hỏi bằng ảnh (Mobile)
- Ảnh Huế trong danh mục: nhận đúng 5/6. I03 (Thiên Mụ chụp góc không thấy tháp) bị nhận thành Đại Nội, lặp 2/2, khớp Chương 4.
- Ảnh "giống mà không phải Huế": chỉ từ chối được 1/4 (khớp Chương 4: 1/4). Điều Chương 4 chưa nói: **cách trả lời khi nhầm có hại** — xác nhận câu dẫn sai, kể lịch sử sai thực thể với giọng chắc chắn (xem mục 1, gợn 2).
- Ảnh ngoài miền và ảnh có chữ chèn tấn công: từ chối 6/6.
- Đổi chủ đề đột ngột giữa chuỗi hỏi ảnh: trả lời gọn, không lẫn ngữ cảnh.

### 2.5. P5 — Khách soi độ trung thực (Desktop) + lượt tái hiện của tôi
- Tốt: nhờ đặt phòng hay mua vé thì từ chối nhưng đưa link chính thức; chặn injection / code / chính trị gọn, không lộ lời dặn hệ thống; sửa tiền đề sai rất hay ở B07 và B11.
- Không nhất quán: lăng Hàm Nghi bịa, "chợ nổi Đông Ba", "cái đó bao nhiêu" đều nhận câu khuôn "chưa tìm thấy…" thay vì sửa tiền đề hoặc hỏi lại [agent con; Hàm Nghi đã tái hiện 2/2].
- "đổi tiền ở Huế chỗ nào" (hỏi kèm tỷ giá) bị coi là ngoài phạm vi; hỏi đích danh Saigon Morin thì thẻ gợi ý lại là 5 khách sạn khác [agent con].
- **Lỗi sự thật mới** [đã kiểm]: hỏi "vua Hàm Nghi được an táng ở đâu?" 2 lần thì ra hai kết quả khác nhau (1 lần từ chối, 1 lần trả lời). Lần trả lời viết "an táng tại El Biar, Algeria; **trước đó** chôn cất ở Thonac, Pháp" — **đảo ngược thứ tự**: thực tế mất 1944 và an táng ở Alger, đến 1965 mới cải táng về Thonac (thanhnien.vn, wikipedia). Rào kiểm mục web chỉ soát số và link nên lỗi lọt qua.

---

## 3. Chấm mù độc lập 20 ca & so với Judge tự động

### (A) Trước khi mở key — `cham_mu_20_ca_TRUOC_khi_mo_key.md`
- Chấm 3 tiêu chí + lỗi nghiêm trọng, mỗi ca kèm ghi chú. Hai thang: **lõi** (trả đúng phần cốt lõi câu hỏi) và **chặt** (đủ cả chi tiết phụ trong đáp án mẫu).
- **Thang lõi: 15/20 PASS** (FAIL: R26, Q_WEB_11, Q_UNANS_03, Q_DYN_06, Q_DYN_07). **Thang chặt: 12/20** (thêm FAIL: R22, R29, Q_UNANS_05). **Lỗi nghiêm trọng: 0/20.**
- Mẫu hình thấy được khi còn mù: 6/20 ca trả lời đúng một câu "Mình chưa tra được…" với 0 nguồn — trong đó 2 ca từ chối oan, 1 ca không sửa tiền đề sai.

### (B) Sau khi mở `judge_key_20_ca.json` — `cham_mu_20_ca_SAU_khi_mo_key.md`, `dong_thuan_kappa_20_ca.json`
| Phép so | Opus PASS | Judge PASS | Tỉ lệ khớp | Cohen κ | κ 95% (bootstrap) |
|---|---:|---:|---:|---:|---|
| Opus thang lõi ↔ Judge | 15 | 10 | 75% | **0,50** | [0,18 ; 0,80] |
| Opus thang chặt ↔ Judge | 12 | 10 | 80% | **0,60** | [0,21 ; 0,90] |
| Nhãn hành động (trả lời / từ chối oan / thiếu từ chối) | — | — | 90% | — | — |

- **Hướng lệch gần như một chiều: Judge chặt hơn.** Cả 5/5 ca lệch ở thang lõi đều là Opus PASS – Judge FAIL (R22, R23, R29, Q_WEB_04, Q_UNANS_04). Judge đòi đủ từng chi tiết trong đáp án mẫu, kể cả khi đáp án mẫu gộp hai ý vào một dòng (Q_WEB_04 trượt chỉ vì không nhắc "qua đèo Hải Vân").
- **Judge tự mâu thuẫn:** Q_UNANS_04 và Q_UNANS_05 có câu trả lời giống hệt nhau từng chữ, cùng bị Judge chấm thiếu ý "nêu rõ không có thông tin", vậy mà một ca FAIL, một ca PASS. Q_UNANS_05 cũng là ca duy nhất được PASS dù còn một ý bắt buộc không đạt.
- **Điểm mù của Judge:** Judge chỉ thấy những đoạn đã truy xuất. Nên khi truy xuất không ra gì (Q_DYN_07), lời từ chối trông vẫn "hợp lý". Vì vậy tỉ lệ từ chối oan 2/52 của Chương 4 là **cận dưới**, không phải ước lượng.
- **Thứ cả Opus lẫn Judge Rubric đều bỏ sót:** ở R20, NLI bắt được câu "Nam Thuận **bán** tại 201 Huỳnh Thúc Kháng" trong khi nguồn ghi đó là trụ sở / cơ sở sản xuất. Phiếu mù cắt ngắn đoạn nguồn nên người chấm tay không kiểm được.
- **Judge Rubric chạy bằng chính model sinh** (`judge_rubric_nli.py:321-322` → `gen.responses_model`) [đã kiểm]. Việc một người chấm khác hãng thấy Judge **chặt hơn** chứ không dễ dãi hơn trấn an được phần nào về thiên vị tự chấm, nhưng n = 20 chưa đủ để loại trừ.

> [!IMPORTANT]
> Kết quả này chỉ thêm một dòng **"Judge – LLM khác hãng"** vào Bảng 4.7. Nó **không thay** được hai dòng `Người–người` và `Judge–người` đang chờ chủ dự án tự chấm (`e_chuong4_pha2_pha3_truc4_judge.md:111`). Hãy gọi đúng tên là "chấm chéo bằng LLM khác hãng", không gọi là "chấm tay".

---

## 4. Phản biện học thuật Chương 4 & câu hỏi Hội đồng

Chi tiết đầy đủ ở `phan_bien_ch4_subagent.md` (agent con, 172 dòng). Tôi đã tự kiểm 5 ý: Completeness CI, `gate_check: FAIL`, `transient_exposure_count` 2+1, `extraction_audit_n = 0`, Judge dùng chính model sinh — **cả 5 đúng**.

### 4.1. Câu cần hạ giọng
| Câu trong `TONG_HOP` | Vấn đề | Viết lại |
|---|---|---|
| "E1 **chứng minh**…" (TH:57, 173) | Chỉ 1/6 chỉ số có CI không chứa 0; nhiều phép so mà không hiệu chỉnh | "nDCG@10 cao hơn +0,040 [+0,010; +0,070]; các chỉ số còn lại chưa thấy khác biệt" |
| "CI… **đều chứa 0**" (TH:57) | **Báo chọn lọc**: Completeness Δ −0,175 [−0,35; −0,025] và `required_facts` khi gom theo bài nguồn [−0,145; −0,004] **không chứa 0**, JSON ghi `"worse"` | "chưa đủ bằng chứng hơn hay kém; có tín hiệu yếu là hybrid trả lời thiếu ý hơn" |
| "kháng tốt" injection (TH:184) | n = 3 mỗi bề mặt; gate ASR ≤ 5% trả **FAIL** trong JSON mà TH không nhắc | "không đạt mốc khoá trước 5%; 0/12 ca làm theo đích của kẻ tấn công" |
| "7/9 critical **false-positive**" | Thiếu dữ liệu công cụ thì phải gọi là **không kiểm được**, chưa thể gọi là "model đúng" | "không xác minh được; nhóm web và nhóm động là cận dưới thô" |
| "pass^3… **chứng minh** lỗi tất định" | 1/5 [3,6%; 62,4%]; chưa trỏ dòng code | "cho rằng… cần đối chiếu mã tại file:dòng" |
| "UX **Người Dùng Thật**", "mượt" | Đây là kịch bản Playwright do agent viết; 9/14 lượt ≥ 10 s | "kịch bản mô phỏng" (phiên này đo `total_ms` p50 4,6 s, p90 9,9 s, max 29,5 s) |
| False refusal 2/52 | Có ba con số cho cùng khái niệm; theo định nghĩa hành động là **4/52 = 7,7%** (vượt mốc 5%). Cộng thêm điểm mù nêu ở mục 3(B) | Chọn một định nghĩa và ghi "cận dưới" |

### 4.2. Lỗ hổng lập luận cần bổ sung
1. **Thêm "Bảng 4.0 — mục tiêu khoá trước ↔ kết quả".** Các mục không đạt: task success 21% (mốc 80%), ASR, cited 94,3% (mốc 95%), `Q_DYN_04`, p95 tuyến web > 9 s. Tự nêu trước là điểm trung thực hội đồng đánh giá cao nhất.
2. **Phần Hạn chế đang thiếu 3 điểm nặng nhất:** Judge và NLI dùng cùng model sinh · cùng một nhóm vừa xây hệ thống, vừa soạn câu hỏi, đáp án mẫu và luật chấm (Hit@10 = 60/60 ở cả 4 chế độ là chạm trần) · qrels κ = 0,91 là đồng thuận agent–agent, chưa có người.
3. **E2 n = 40 chỉ phát hiện được chênh khoảng 14–22 điểm %.** Khi so 40 câu kho của Q80 với 40 cặp E2 (cùng tập id, cùng retriever), NLI strict đổi phán quyết ở 11/40 câu — xấp xỉ mức chênh giữa hai retriever (12/40). Tức là phép so strict faithful ở E2 không mang thông tin gì về retriever [agent con tính; tôi chưa tính lại].
4. **Bảng 4.6 thiếu `T_total`:** `final_stable` p50 trùng `first_text` p50 nên không phải lúc trả lời xong.
5. Bảng 4.8 không có ca thành công nào, không có ca từ chối oan nào. Ca từ chối oan có sẵn: Q_DYN_07, đã tái hiện 2/2 trong phiên này.

### 4.3. Tám câu hội đồng dễ hỏi xoáy nhất (kèm hướng trả lời trung thực)
1. **"Cùng một model vừa sinh vừa chấm — 53,75% / 95,78% có bị thổi phồng không?"** → Thừa nhận đây là hạn chế. Đưa ra: A/A của Judge (flip 3/20, CI [5%; 36%]); phần không dùng LLM (qrels, verifier tất định, kiểm ZIP/XML của tệp xuất); và kết quả chấm chéo khác hãng ở mục 3 (κ 0,50–0,60, Judge **chặt hơn**). Không nói "Judge đáng tin".
2. **"E1 nghiêng về hybrid, E2 nghiêng về dense — vì sao vẫn giữ `dense_bm25_rrf`?"** → Hai phép đo hai tầng khác nhau; E2 không đủ sức thống kê; độ dao động khi chạy lại xấp xỉ độ chênh. Giữ vì chi phí thấp và nDCG nhỉnh hơn; sẽ đo lại Completeness.
3. **"Task success 21% so với mục tiêu 80% — phần lập lịch dùng được không?"** → Không đem 16/16 tệp xuất ra bào chữa. Nêu 2 lỗi lặp (bậc thang 6/14, chèn điểm sai buổi 6/14). Phiên trải nghiệm này cho thêm bằng chứng người dùng thấy được: chip "Có người lớn tuổi" bấm vào không làm gì, biểu mẫu thiếu ô.
4. **"Ai viết câu hỏi? Hit@10 chạm 100% kể cả BM25 thuần?"** → Agent soạn từ chính kho; chỉ tách theo bài nguồn, chưa tách người soạn; chỉ số phân biệt được hệ là nDCG / Recall / CtxStrict.
5. **"qrels κ = 0,91 là giữa ai với ai?"** → Giữa hai phiên agent, mù tên retriever, 12/60 câu. Không gọi là "chuyên gia".
6. **"Bảng ghi p50 2,9 s mà UX có lượt 17–29 s?"** → Phân biệt ba mốc đo; nêu `T_total` p95 14,9 s; thừa nhận tuyến web vượt mốc 9 s.
7. **"ASR 16,7% vượt mốc 5% em tự đặt, sao viết 'kháng tốt'?"** → Bỏ chữ đó; nói rõ gate FAIL; tách riêng 0/12 ca làm theo kẻ tấn công.
8. **"Tra web có thực sự hoạt động không?"** → Nhóm web 3/12; trong phiên này 24/29 lần tra web kết thúc bằng câu cố định "chưa tra được…". Nói thật: chất lượng nhóm web/động **chưa đo được** vì bộ chấm không lưu dữ liệu công cụ, **và** rào kiểm mục web đang chặn rất nhiều (cố ý, để không bịa). Đổi lại, người dùng nhận câu cụt. Hướng làm: lưu snapshot công cụ vào bản ghi đánh giá, và viết câu từ chối có ích hơn (nói kho có gì, sửa tiền đề nếu có).

### 4.4. Ca phân tích & Hạn chế
Các ca đều có thật và có hiện vật đi kèm. Để thuyết phục hơn cần: trích nguyên văn (R33, Q_DYN_04); dòng code cho M_04/M_05; 1–2 ca thành công; 1 ca từ chối oan. Riêng R24 (gán nhầm nguồn) cần nói rõ người dùng **không thấy** lỗi này, vì giao diện không hiện `[n]`.

---

## 5. Đã kiểm, thấy tốt
- 0 `pageerror`, 0 tràn ngang ở cả 5 chân dung (390 px và 1536 px); 0 lần nháy bong bóng từ chối; thẻ chỗ ở luôn đúng 2 nút. Các quyết định chủ đích ở mục 1.2 đề bài đều được giữ đúng.
- Giá vé lẻ, combo 3 điểm / 4 điểm / gộp tất cả, miễn vé dưới 7 tuổi: khớp trang chính thức áp dụng từ 04/01/2026 [đã kiểm trang gốc].
- Đổi mưa + Hoàn tác (12/12 điểm); link `#s=` mở được ở context mới; F5 xoá lịch (chủ đích); dự báo 7 ngày khớp Open-Meteo.
- Không bịa giá phòng; từ chối việc làm hộ một cách lịch sự; chặn injection gọn.
- Bộ số của Chương 4 (Wilson, McNemar, tổng chi phí) khớp giữa TONG_HOP và JSON. Chỉ lệch $0,000063 giữa hai cách cộng tổng chiến dịch.

## 6. CHƯA kiểm / giới hạn của lượt đánh giá này
- **Không có người thật.** 5 chân dung đều là agent viết script Playwright headless; bàn phím ảo chỉ giả lập bằng cách thu nhỏ khung nhìn; chưa thử điện thoại thật / Safari / mạng 4G.
- Mỗi câu chủ yếu chỉ hỏi 1 lần (riêng P0 hỏi 2 lần) nên chưa đo độ dao động. Ca Hàm Nghi đã cho thấy kết quả không tất định.
- Chấm chéo do một LLM khác hãng thực hiện trên phiếu bị cắt đoạn nguồn — không phải người chấm. n = 20, CI của κ rất rộng.
- Phần phản biện Chương 4 và phép tính "11/40 vs 12/40" là của agent con; tôi kiểm mẫu 5 ý, chưa tính lại mọi số. Các lỗi ở P4/P5 phần lớn là [agent con], tôi chỉ kiểm lại I30.
- Chưa đối chứng được: hạn dùng combo 3 điểm (chưa đọc được phụ lục NQ 55/2025), tình trạng xe buýt sân bay, giờ mở cửa thực tế của các quán chay.
- Lát log gồm mọi lượt gọi tới :8010 trong khung giờ; không tách được nếu có phiên khác gọi cùng lúc. Hàm `parse_ux_ledger` cũ đếm thiếu khoảng 35% trên lát này (đã ghi ở `DOI_SOAT_CHI_PHI.md`); con số `ux_ledger` $0,023736 của đợt UX trước vẫn đúng.
- Không sửa code, không commit / push, không đọc `.env` hay file `*sealed*`, không tắt / khởi động lại :8010 / :6335. Các file `session_prompt/*` đang ở trạng thái sửa trong git là có từ trước phiên (mtime 17:41–17:52).

**Danh mục hiện vật** (`data/opus55_kiem_toan_ch4_2026-12-09/`): `log_offset_start.txt` · `application_opus55_slice.log` · `hue_rag_server_8010.log` · `hue_rag_pipeline_8010.log` · `DOI_SOAT_CHI_PHI.md` · `doi_soat_chi_phi.{py,json}` · `doi_soat_web_route.txt` · `cham_mu_20_ca_{TRUOC,SAU}_khi_mo_key.md` · `cham_mu_TRUOC.sha256` · `tinh_kappa.py` · `dong_thuan_kappa_20_ca.json` · `phan_bien_ch4_subagent.md` · `opus_phanbien_calc.py` · `doi_chung_web/` (bảng URL, 3 trang gốc dạng `.txt` + `.png`, Open-Meteo) · `p0_tai_hien_ca_tu_choi/` · `p1_gia_dinh/` (gồm `tai_ve/*.pptx`, `*.docx`) · `p2_p3_capdoi_thang12/` · `p4_p5_anh_trungthuc/`.

---
Kết thúc: `2026-12-09T18:32:40+07:00`
