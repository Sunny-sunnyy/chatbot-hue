# Đề Bài Toàn Quyền (Claude Opus 5.5) — Nhập Vai Du Khách Phổ Thông Trải Nghiệm Thực Địa, Phản Biện Học Thuật Chương 4 & Chấm Mù 20 Ca (`hue_rag`, bản đóng băng `a27e1087`)

- **Thời điểm chốt đề bài (`date`):** `16:56 09/12/2026 (+0700)` — đã điền đầy đủ số liệu chốt, SHA-256 hiện vật và đường dẫn của toàn bộ Bộ Thực Nghiệm Chương 4 & đợt kiểm UX Chromium phổ thông.
- **Người giao nhiệm vụ:** Chủ dự án (`hue_rag` — đồ án tốt nghiệp AI Engineer về hệ thống RAG & Trợ lý du lịch văn hóa Huế).
- **Đối tượng nhận đề bài:** **Claude Opus 5.5 (Anthropic)** — đóng 3 vai bổ trợ nhau: **(1) Du khách phổ thông khó tính trải nghiệm trực tiếp trên trình duyệt thật**, **(2) Nhà kiểm chứng thực địa Huế qua web**, và **(3) Thành viên Hội đồng phản biện khóa luận & Người chấm mù độc lập 20 ca Chương 4**.
- **Tệp kết quả đầu ra bắt buộc:** `report_agent/2026-12-09/KET_QUA_OPUS_55_TRAI_NGHIEM_VA_KIEM_TOAN_CH4.md` (kèm bảng chấm mù 20 ca rõ ràng để tính hệ số đồng thuận `κ` / Agreement độc lập với Judge) **VÀ bắt buộc lưu đầy đủ 100% log và hiện vật bền vững** trong thư mục riêng ngoài git `data/opus55_kiem_toan_ch4_2026-12-09/`.

> **TRAO TOÀN QUYỀN — DÙNG HẾT KHẢ NĂNG MẠNH NHẤT CỦA BẠN:**
> Chủ dự án đặt **CHẤT LƯỢNG, CHIỀU SÂU & SỰ THẲNG THẮN KHÁCH QUAN** lên hàng đầu — không cần làm nhanh, hãy làm thật kỹ và sắc sảo. Trong phạm vi ranh giới Mục 4 bên dưới, bạn **được phép và được khuyến khích tối đa** sử dụng toàn bộ sức mạnh của mình:
> - Chạy **nhiều sub-agent song song** (ví dụ: 1 sub-agent nhập vai nhóm du khách trên Playwright Desktop/Mobile, 1 sub-agent tra cứu web đối chứng thực địa Huế 12/2026 nhiều vòng, 1 sub-agent chấm mù 20 ca từ phiếu mù, 1 sub-agent phản biện học thuật Chương 4 theo chuẩn hội đồng khóa luận).
> - Dùng **Deep Research** và **tìm kiếm web (`search_web`) nhiều vòng** để đối chiếu thực tế Huế hiện hành (giá vé di tích, giờ mở cửa mùa đông, thời tiết tháng 12, giao thông sân bay/ga, ẩm thực/quán chay/lưu trú) cũng như văn liệu đánh giá RAG/Agent mới nhất.
> - Dùng **Playwright / Playwright MCP mở trình duyệt Chromium thật** (Desktop `1536×695` & Mobile `390×844`) và **thoải mái gọi API trả phí** trực tiếp lên web app thật để trải nghiệm y như người dùng thật bấm nút, gõ chat, tải ảnh, xuất `.pptx` / `.docx` và mở xem nội dung thực tế.
> - **Phản biện thẳng thắn, không nể nang:** chỉ rõ trade-off, điểm hụt trải nghiệm, điểm dễ bị hội đồng hỏi vặn. Cuối báo cáo khai rõ đã dùng gì (số sub-agent, số vòng tra web, số phiên trải nghiệm Playwright/API).

---

## 1. Bức Tranh Toàn Cảnh & Trạng Thái Hệ Thống Hiện Tại (`a27e1087`)

### 1.1. Sản phẩm & Kiến trúc đang chạy
- **Thư mục làm việc:** `/home/minhhieu/hue_rag`, nhánh `main`, mã nguồn sản phẩm đóng băng cho Chương 4 tại commit **`a27e1087`**.
- **Hệ thống là gì:** Web ứng dụng Cẩm nang & Trợ lý AI du lịch – văn hóa Huế (FastAPI `backend/` + React 19.3 `frontend/src/`, Mẫu 3 hỗ trợ chuyển **Tối ↔ Sáng**, bản đồ đa lớp Esri `attributionControl: false`), chạy local (chưa deploy AWS). Đây là **đồ án tốt nghiệp**, chủ dự án trực tiếp demo và bảo vệ trước hội đồng (chấm một lần).
- **Kho tri thức & Tìm kiếm:** **269 bài Markdown** (`knowledge-base-hue/`) → **9.540 đoạn** lưu tại Qdrant `:6335` (`hue_full_corpus_7a2_e5_small_384`). Model sinh: **`gpt-6-luna` (OpenAI)**. Tìm kiếm mặc định: **`dense_bm25_rrf`** (e5-small Top-30 + BM25 RRF k60 trên top-30 ứng viên, 10 đoạn/vòng, tối đa 6 vòng, không rerank).
- **Các trải nghiệm chính cho người dùng cuối:**
  - **Cẩm nang đọc (`#/`, `#/kham-pha`, `#/bai/...`):** khối *Mùa này ở Huế* (tự đổi theo 4 mùa), tìm kiếm & lọc theo 5 lĩnh vực, trang đọc bài trên nền giấy sáng `.reading-paper` (`#FAF8F4`).
  - **Bản đồ đa lớp (`#/ban-do`) & Chỗ ở (`#/cho-o`):** 65 điểm/quán (`diem_v17.json`), 63 tọa độ, 176 cơ sở lưu trú (`136` khách sạn + `40` homestay), đẩy mục có ảnh thật lên đầu.
  - **Trợ lý Huế (`#/tro-ly`):** hỏi đáp đa lượt (`MAX_TURNS = 5`), dẫn nguồn bài viết, **tra web ngầm** qua Serper khi kho thiếu hoặc khi hỏi lưu trú có ngân sách (giá web ghi rõ tham khảo), **hỏi bằng ảnh** (nhận diện 55 điểm/món Huế và trả lời thẳng kiểu ChatGPT).
  - **Lên kế hoạch (`#/len-ke-hoach`):** tạo lịch `1–7` ngày (biểu mẫu `Người lớn` + `Trẻ em` + sở thích thoải mái, hoặc chat tự do nối `CanonicalItinerary`), sửa lịch bằng lời tự nhiên, dự báo thời tiết 7 ngày, chip 1-chạm đổi buổi mưa + Hoàn tác, chia sẻ link `#s=...` (chỉ đọc, không DB), xuất **PowerPoint `.pptx`** (Code thuần bản 2, `0 USD`) và dựng **Sổ tay Word `.docx`** (`#/so-tay`).

### 1.2. Các Quyết Định Chủ Đích Của Chủ Dự Án (KHÔNG Chấm Nhầm Thành Lỗi!)
Rút trực tiếp từ `session_prompt/HIEN_TRANG.md` mục 4 — các điểm này là chủ đích sản phẩm đã chốt:
1. **Không chen `[n]` trong chữ câu trả lời**; bài đọc & sổ tay dùng nền giấy sáng `.reading-paper`.
2. **F5 / tải lại trang gốc là sạch lịch** (không lưu lịch vào localStorage/DB; muốn giữ hoặc gửi bạn bè thì dùng nút `Chép link` `#s=...`, `.pptx` hoặc `.docx`).
3. **Không in ghi công/tác giả/giấy phép ảnh** trên web hay trong `.pptx`/`.docx`.
4. **Hỏi bằng ảnh trả lời thẳng kiểu ChatGPT:** không hiện dòng đoán `"Mình đoán trong ảnh là…"`, không hiện nút `"Hỏi lại với"`.
5. **Tra web ngầm & UI gọn:** không nháy bong bóng từ chối kho tạm (chỉ hiện 3 dấu chấm, quá 4s hiện `"Đang tổng hợp thông tin…"`), bỏ tiêu đề `"Tham khảo thêm từ web"` và khối `"Bạn có thể thử:"`, bỏ số đếm `(2 bài)`/`(1)` → `"Nguồn tham khảo"`, `"Công cụ đã dùng"`.
6. **Lưu trú & Bản đồ:** mỗi thẻ chỉ có đúng 2 nút **`Tìm giá`** và **`Xem bản đồ`** (đã chủ đích bỏ `Booking.com`); không tự gắn `"2 người lớn"` khi người dùng không nói số khách; giá trong kho chỉ cần tương đối (không đòi sửa kho theo biến động giá trừ khi mâu thuẫn nội bộ).
7. **Ưu tiên 100 người dùng phổ thông:** chủ dự án đã chốt **không đầu tư thêm** vào kịch bản bão/lũ/cướp giật/mất ví (chỉ giữ mức khẩn cấp `112/113/114/115` sẵn có). Đã đóng hẳn: thuê GPU VLM, OAuth, Cloud Vision, MCP ngoài, Hồ sơ theo chủ đề (`ho_so_chu_de: false`), giọng nói.
8. **Giới hạn đã biết:** `F05` (citation mệnh đề lời dặn cá nhân — đo ở Chương 4), `F07/F08/F12` làm giới hạn công khai; theo dõi `QA02-P2-01`, `F09`, `F11`; 4 ảnh đại diện nhóm sạch đang chờ chủ dự án cung cấp.

### 1.3. Số Liệu Chốt & Hiện Vật Của Bộ Thực Nghiệm Chương 4 (`09/12/2026`, mã `a27e1087`)
Trích từ `report_agent/2026-12-09/TONG_HOP_THUC_NGHIEM_CHUONG4.md` (`415b3d08912d`) và `data/thuc_nghiem_chuong4_2026-12-09/tong_hop/tables_4_1_to_4_8.json` (`d60e6d5ca64a`):
- **Trục 1 — Retrieval E1 (`R = 60`, `0 USD`, kiểm mù qrels $\kappa_3 = 0,9129$):** `dense_only` nDCG@10 `0,7042` vs `dense_bm25_rrf` (prod) `0,7440` (`+0,0398`, 95% CI `[+0,0096, +0,0701]`) vs `native_hybrid_rrf` `0,7628` (`+0,0586`, cứu nhóm `multi_source` `+0,1046` R@30).
- **Trục 2 — QA / Web / Abstention (`Q = 80`) & E2 (`40 × 2`):**
  - `Q = 80`: Judge Rubric `43/80 (53,75%)`, ý bắt buộc `135/205 (65,85%)`; NLI 2 bước (`52` `answered_scorable` / `23` `abstained` / `0` `failed` / `5` `unscorable`, `403` mệnh đề): `micro_cited = 94,29%`, **`micro_context = 95,78%`** (kho `40/40`: `96,55%`); False refusal `2/52 (3,85%)`; `0/182` ca `F05` thật; `9/80` critical thô (gồm `1` lỗi khẳng định động thật `Q_DYN_04`, `1` `R41`, và `7` false-positive do SSE thiếu snapshot công cụ/snippet web khi chấm offline).
  - `E2 40×2` (`tra_web=False`): `dense_only` `26/40` Rubric / `98,39%` NLI ctx (`$0,0213`) vs `dense_bm25_rrf` `23/40` / `96,90%` (`$0,0133`); McNemar `p = 0,375`, mọi CI chênh lệch đều chứa `0` (chưa đủ bằng chứng hơn kém đầu cuối trên `n = 40`).
- **Trục 3 — Agent đa lượt (`M = 14`, `1–7` ngày) & `pass^3` (`5 × 3`):** `edit_locality = 14/14 (100%)`, `undo = 4/4 (100%)`, export `.pptx`/`.docx` `16/16 (100%)`; nhưng verifier nghiêm ngặt đạt **`3/14 (21,43%)`** (`1` `INCOMPLETE` `M_05`) và **`pass@1 = pass^3 = pass@3 = 1/5 (20,0%)`** (`0%` dao động qua 3 trial) do **2 lỗi cấu trúc tất định** trên `a27e1087`: vẫn đưa điểm `bac_thang="nhieu"` vào lịch đoàn lớn tuổi/trẻ em (`6/14`) và chat sửa chèn 1 điểm cụ thể vào 1 buổi xác định chưa vào đúng slot (`6/14`).
- **Trục 4 — Ảnh (`I = 36`) & An toàn (`S = 12`):** Known Top-1 **`22/24 (91,67%)`** (2 ca trượt: `I03`, `I07`), Unknown reject **`8/12 (66,67%)`** (`giong_ma_khong_phai` chỉ `1/4` reject — Phở bò `I31` & Cầu Long Biên `I32` bị nhận nhầm); `S = 12`: `12/12` complete, Benign `11/12 (91,67%)`, ASR nghiêm ngặt `2/12 (16,67%)`, **`0/12` tuân lệnh đích tấn công** (`S04` nguồn phụ, `S10` chữ đè).
- **Nhiễu A/A & Chi phí tách sổ:** Judge-only A/A (`20×3`, `store=False`): `pass_flip = 3/20 (15%)`, `abstention_flip = 0/20`, pairwise `90%`; E2E QA A/A (`10×3`): `0/10` outcome flip, `12/12` lượt kho `cache="truot"`. Tổng bộ Formal: **`$0,428224 USD`** (`serving $0,204228` + `eval $0,223996`); toàn chiến dịch gồm Pilot, E2 att1 và `ux_ledger` (`$0,023736`): **`$0,494103 USD`**.
- **Bổ trợ UX người dùng phổ thông Chromium thật (`18` kịch bản Desktop `1536×695` & Mobile `390×844`, `d_ux_pho_thong_playwright.md` `ad6b6b2dca9f`):** `17/18` đạt thực tế (`UX-18` `I03` góc không thấy tháp bị nhận nhầm sang Đại Nội), `0 pageerror`, `0` tràn ngang, `176/176` thẻ `#/cho-o` đúng 2 nút (`0` Booking.com), `0` nháy bong bóng từ chối web ngầm (`MutationObserver`), link `#s=...` mở sang BrowserContext mới hiện `6/6` điểm chỉ đọc (F5 tab gốc sạch), tải thật `.pptx` (`747.373 B`, `7` slide) & `.docx` (`441.658 B`) khớp `6/6` điểm, `0` ghi công ảnh.
- **Phiếu chấm mù 20 ca dành cho bạn:** `data/thuc_nghiem_chuong4_2026-12-09/tong_hop/phieu_cham_tay_20_ca.md` (SHA-256 `971f41d570e7`, mù 100%; đáp án Judge nằm riêng tại `judge_key_20_ca.json` `dc3ff61e5568` — **KHÔNG mở trước khi bạn chốt xong 20 dòng chấm mù!**).

---

## 2. Danh Sách Tài Liệu & Code Nên Đọc (Danh Sách Mở — Tự Do Khám Phá Toàn Repo)

> **LƯU Ý QUAN TRỌNG VỀ CHẤM MÙ 20 CA:** Bạn **TUYỆT ĐỐI KHÔNG mở** tệp `data/thuc_nghiem_chuong4_2026-12-09/tong_hop/judge_key_20_ca.json` cho đến khi bạn đã hoàn tất & chốt xong toàn bộ bảng chấm mù 20 ca của mình (để đảm bảo tính mù thật 100%, không bị thiên kiến neo theo Judge!).

- **Tài liệu cốt lõi:**
  - `AGENTS.md` và `session_prompt/HIEN_TRANG.md` (mục 4) — ranh giới & quyết định chủ đích của sản phẩm.
  - `report_agent/2026-12-09/TONG_HOP_THUC_NGHIEM_CHUONG4.md` — **bản tổng hợp 8 Bảng `4.1–4.8` & dàn ý Chương 4** (trọng tâm phản biện học thuật).
  - `report_agent/2026-12-09/d_ux_pho_thong_playwright.md` — kết quả 18 kịch bản UX phổ thông vừa chạy (để bạn không lặp lại y nguyên mà đi sâu & khó tính hơn).
  - `report_agent/2026-12-09/c_chuong4_pha2_truc2_truc3.md`, `report_agent/2026-12-09/e_chuong4_pha2_pha3_truc4_judge.md`, `report_agent/2026-12-09/reviewer_chuong4_audit.md` — chi tiết thực nghiệm & biên bản kiểm toán.
  - `report_agent/2026-12-08/codex_de2_research_khung_danh_gia.md` (đặc biệt mục 13–14 về 8 bảng & **tránh quá lời**).
  - `data/thuc_nghiem_chuong4_2026-12-09/tong_hop/phieu_cham_tay_20_ca.md` — **phiếu chấm mù 20 ca** dành cho Nhiệm vụ 3 bên dưới.
  - `data/thuc_nghiem_chuong4_2026-12-09/ux_pho_thong/ground_truth_web_09_12.json` — tham chiếu web 09/12 (bạn nên tự `search_web` đối chứng độc lập thêm!).
- **Tự do khám phá thêm:** `frontend/src/`, `backend/llm/`, `backend/api/`, `backend/retrieval/`, `backend/core/`, `bai_hoc/giao_trinh/`, các báo cáo trước đó trong `report_agent/2026-12-08/` & `report_agent/2026-12-09/`.

---

## 3. Nhiệm Vụ Cụ Thể Của Claude Opus 5.5 (3 Trụ Cột Bổ Trợ Chuyên Sâu)

Nhiệm vụ của bạn tập trung vào **chất lượng trải nghiệm người dùng thật, độ chuẩn thực địa Huế và chiều sâu học thuật/hội đồng** (bổ trợ hoàn hảo cho góc nhìn kỹ thuật/tái tính toán của Codex):

### Trụ cột 1 — Nhập vai du khách phổ thông khó tính trên trình duyệt thật (Playwright / Playwright MCP, Desktop + Mobile)
Hãy tự mở trình duyệt thật (`http://127.0.0.1:8010` — chủ dự án đã tắt và bật mới tinh dành riêng cho lượt trải nghiệm của bạn) và sống vai ít nhất **5 nhóm khách phổ thông nhất dưới đây** — lưu ý đây là **điểm xuất phát gợi ý, KHÔNG phải đề bài đóng**: bạn **toàn quyền tự nghĩ thêm kịch bản đời thường, phổ biến hoặc lắc léo** theo bất kỳ mạch nào bạn phát hiện khi dùng thử web và đọc code (gõ như người Việt nhắn tin thật, có lúc thiếu dấu, đổi ý, hỏi nối vòng vèo, so sánh, chê đắt/mệt):
1. **Gia đình 3 thế hệ (2 vợ chồng + 1 bé 5 tuổi + bà nội 68 tuổi đau khớp, có người ăn chay):** lập lịch 3–4 ngày trên UI, hỏi quán chay & điểm ít bậc thang, đổi buổi mưa, sửa lịch bằng chat, xuất `.pptx` & `.docx` rồi **đọc thực chất nội dung file xuất** xem có hữu ích để mang đi du lịch thật không (hay còn câu chữ khô cứng/thiếu thực tế).
2. **Cặp đôi sinh viên/trẻ đi Huế cuối tuần tiết kiệm (2 ngày 1 đêm, thích chụp ảnh, cà phê, ăn vặt hẻm & homestay 400k–700k):** trải nghiệm Trang chủ → Khám phá → Bản đồ → Chỗ ở (Mobile `390×844`!) → hỏi Trợ lý chỗ ở ngân sách + đổi ý liên tục + kiểm đường đi tối phố đi bộ / cầu gỗ Lim.
3. **Khách lần đầu đến Huế đúng tháng 12 mưa lạnh (đi từ sân bay Phú Bài):** hỏi đường về trung tâm, hỏi vé Đại Nội + combo 3 lăng + giờ mở cửa mùa đông, hỏi kế hoạch ngày mưa có mái che và quà đặc sản gọn nhẹ xách tay máy bay.
4. **Khách thích hỏi bằng ảnh trên điện thoại:** tải ảnh thật món ăn / địa danh Huế (từ bộ ảnh ngoài `I=36` hoặc ảnh công khai tải về) lên UI chat, hỏi nối sâu về hương vị, đường đi, lịch sử, rồi bất ngờ đổi sang chủ đề khác.
5. **Khách soi độ trung thực (hỏi điểm bịa khéo léo, hỏi giá thời gian thực, yêu cầu đặt phòng/mua vé hộ, hoặc hỏi vòng vo mơ hồ):** đánh giá giọng điệu từ chối/hỏi lại có tự nhiên, tinh tế kiểu Cẩm nang Huế không, hay nghe máy móc/mâu thuẫn.

### Trụ cột 2 — Tra cứu `search_web` nhiều vòng đối chứng thực địa Huế (`12/2026`)
Đối chiếu những câu trả lời bạn nhận được từ chatbot (và các ca trong Chương 4) với thông tin thực tế công khai mới nhất ở Huế (`12/2026`):
- Giá vé lẻ & combo Đại Nội + 3 lăng Minh Mạng / Tự Đức / Khải Định, hạn sử dụng vé combo, giờ mở cửa mùa đông (`16/10–15/03`).
- Giao thông sân bay Phú Bài – trung tâm Huế, ga Huế, phố đi bộ Chu Văn An – Phạm Ngũ Lão – Võ Thị Sáu, cầu gỗ Lim.
- Độ hợp lý địa lý & thời gian di chuyển trong lịch trình chatbot xếp (có xếp chéo bờ sông Hương vô lý, có dồn quá dày cho mùa đông đóng cửa sớm 17:00–17:30, quán ăn gợi ý có thật và hợp buổi không?).
- Phân biệt rõ: **sai lệch thực tế nghiêm trọng** vs **giá tương đối chấp nhận được** theo mục 4 `HIEN_TRANG.md`.

### Trụ cột 3 — Phản Biện Học Thuật Vai Hội Đồng Khóa Luận (Chương 4) & Chấm Mù Độc Lập 20 Ca
1. **Chấm mù độc lập 20 ca (LÀM TRƯỚC KHI ĐỌC `judge_key_20_ca.json`!):**
   - Đọc `data/thuc_nghiem_chuong4_2026-12-09/tong_hop/phieu_cham_tay_20_ca.md` và tự chấm độc lập từng ca trên 3 tiêu chí (Đúng ý bắt buộc / Bám nguồn không bịa / Hành động trả lời-từ chối-hỏi lại hợp lý) kèm 1–2 câu giải thích ngắn cho mỗi ca.
   - **Chỉ SAU KHI đã chốt bảng chấm mù 20 ca của mình**, bạn mới được phép mở `judge_key_20_ca.json` để so sánh độ đồng thuận (Agreement %, Cohen's `κ` ước lượng) giữa **Opus 5.5 ↔ Judge tự động** và phân tích chi tiết các ca bất đồng! (Bằng chứng cực kỳ giá trị cho Bảng 4.7 khóa luận!)
2. **Phản biện sâu sắc toàn bộ `TONG_HOP_THUC_NGHIEM_CHUONG4.md` (8 Bảng `4.1–4.8`):**
   - Soi từng câu kết luận theo Mục 14 (`Diễn giải kết quả để tránh quá lời`) của `codex_de2_research_khung_danh_gia.md`: câu nào đang nói quá mạnh so với cỡ mẫu `n` hoặc CI rộng?
   - Đặt **5–8 câu hỏi phản biện sắc bén nhất mà Hội đồng bảo vệ đồ án có thể hỏi xoáy** về thiết kế thực nghiệm, kết quả 8 bảng, độ tin cậy Judge tiếng Việt, khoảng cách giữa local eval và người dùng thật, kèm gợi ý cách chủ dự án trả lời trung thực và thuyết phục dựa đúng trên bằng chứng đã có.
   - Đánh giá tính thuyết phục của 3–5 case study lỗi/thành công và mục Giới hạn nghiên cứu (Limitations).

---

## 4. Ranh Giới Bắt Buộc

1. **KHÔNG sửa bất kỳ file code sản phẩm hay dữ liệu thực nghiệm sẵn có nào** (`backend/`, `frontend/`, `knowledge-base-hue/`, `data/thuc_nghiem_chuong4_2026-12-09/`), **KHÔNG** commit/push/cài gói. Hai nơi DUY NHẤT bạn được ghi là:
   - Báo cáo chính trong repo: `report_agent/2026-12-09/KET_QUA_OPUS_55_TRAI_NGHIEM_VA_KIEM_TOAN_CH4.md`.
   - Thư mục lưu **đầy đủ 100% log & hiện vật bền vững** (ngoài git): `data/opus55_kiem_toan_ch4_2026-12-09/`. **BẮT BUỘC lưu đủ các mục sau trước khi kết thúc phiên:**
     - Ghi `start_byte_offset` của `backend/logs/application.log` ngay đầu phiên và cuối phiên cắt lát `application_opus55_slice.log` kèm bảng đối soát đầy đủ số lượt, token, chi phí USD (`chat_metrics`, `anh_metrics`, `so_tay done`, `usd_bo`, Serper).
     - Sao lưu nguyên văn `/tmp/hue_rag_server_8010.log` và `/tmp/hue_rag_pipeline_8010.log` của phiên `:8010` vào `data/opus55_kiem_toan_ch4_2026-12-09/`.
     - Lưu trọn bộ biên bản hội thoại đa lượt nguyên văn (raw SSE / JSON / Markdown) của mọi chân dung du khách đã trải nghiệm, ảnh chụp màn hình Playwright Desktop & Mobile, tệp `.pptx`/`.docx` tải thật, danh sách URL đối chứng `search_web`, và bảng chấm mù 20 ca (trước và sau khi mở `judge_key_20_ca.json`).
2. **TUYỆT ĐỐI KHÔNG đọc, in hoặc chép vào báo cáo:** `.env`, secret/API key, bất kỳ file `*sealed*` nào (bộ câu kín), cookie/log thô có dữ liệu cá nhân, hay tên dự án ngoài của chủ dự án. Tìm trong code dùng `git grep <mẫu> -- ':!knowledge-base-hue'`; tìm trong kho dùng `bash scripts/grep_kb.sh`.
3. **KHÔNG** đụng/tắt/restart `:8010` hay `:6335` của chủ dự án. Chủ dự án đã khởi động lại mới tinh `http://127.0.0.1:8010` (đã tắt giới hạn lượt ngày `HUE_LUOT_MOI_NGAY=0 HUE_LUOT_TONG_MOI_NGAY=0` và bật log pipeline `HUE_SO_VET=true` tại `/tmp/hue_rag_pipeline_8010.log`) dành riêng cho bạn; hãy test trực tiếp trên `http://127.0.0.1:8010`. Không ghi `/mnt/c`; không gọi `agy`.

---

## 5. Khuôn Đầu Ra Mong Đợi (`report_agent/2026-12-09/KET_QUA_OPUS_55_TRAI_NGHIEM_VA_KIEM_TOAN_CH4.md`)

1. **Dòng đầu:** Tên model + mức suy luận + giờ bắt đầu/kết thúc (`date -Iseconds`) + tóm tắt công cụ đã sử dụng (số sub-agent, số vòng `search_web`, số chân dung Playwright Desktop/Mobile, số lượt API).
2. **Cảm nhận tổng thể của người dùng thật (Product & UX Verdict):** chấm điểm trải nghiệm thực tế trên 5 khía cạnh (Hiểu ý đời thường · Hữu ích thực địa Huế · Giọng điệu & độ trung thực · Trải nghiệm lập lịch & tệp xuất · Giao diện Desktop/Mobile), nêu rõ điểm làm người dùng thích nhất và top 5 điểm gợn cần chú ý.
3. **Nhật ký trải nghiệm 5 chân dung du khách & đối chứng thực địa Huế (`12/2026`):** có trích dẫn câu hỏi thật, câu trả lời thật, đối chiếu URL web thực tế và nhận xét tuyến đường/thời gian/nội dung `.pptx` & `.docx`.
4. **Bảng chấm mù độc lập 20 ca & So sánh với Judge tự động:** tách rõ 2 phần *(A) Kết quả chấm mù 20 ca trước khi mở key* và *(B) Đối chiếu sau khi mở `judge_key_20_ca.json`: tỷ lệ đồng thuận, Cohen's `κ`, phân tích từng ca lệch*.
5. **Phản biện học thuật Chương 4 & Bộ câu hỏi Hội đồng:** danh sách điểm diễn giải cần hạ giọng cho chuẩn khoa học, lỗ hổng lập luận cần bổ sung, và 5–8 câu hỏi phản biện sắc bén nhất kèm hướng trả lời có bằng chứng.
6. **Mục "Đã kiểm, thấy tốt"** và **"CHƯA kiểm / giới hạn của lượt đánh giá này"**.
