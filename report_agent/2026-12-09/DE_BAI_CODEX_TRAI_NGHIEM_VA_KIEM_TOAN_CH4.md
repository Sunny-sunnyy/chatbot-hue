# Đề Bài Toàn Quyền (Codex) — Trải Nghiệm E2E Kỹ Thuật Đa Luồng & Kiểm Toán Code + 8 Bảng Thực Nghiệm Chương 4 (`hue_rag`, bản đóng băng `a27e1087`)

- **Thời điểm chốt đề bài (`date`):** `16:56 09/12/2026 (+0700)` — đã điền đầy đủ số liệu chốt, SHA-256 hiện vật và đường dẫn của toàn bộ Bộ Thực Nghiệm Chương 4 & đợt kiểm UX Chromium phổ thông.
- **Người giao nhiệm vụ:** Chủ dự án (`hue_rag` — đồ án tốt nghiệp AI Engineer về hệ thống RAG & Trợ lý du lịch văn hóa Huế).
- **Đối tượng nhận đề bài:** **Codex (OpenAI)** — đóng vai **Kỹ sư kiểm toán E2E & Đánh giá thực nghiệm độc lập** (khác hãng với nhóm triển khai bộ thực nghiệm).
- **Tệp kết quả đầu ra bắt buộc:** `report_agent/2026-12-09/KET_QUA_CODEX_TRAI_NGHIEM_VA_KIEM_TOAN_CH4.md` (**bắt buộc lưu đầy đủ 100% log và hiện vật bền vững** trong thư mục riêng ngoài git `data/codex_kiem_toan_ch4_2026-12-09/` — không chỉ để ở `/tmp/` kẻo mất khi khởi động lại máy).

> **TRAO TOÀN QUYỀN — DÙNG HẾT KHẢ NĂNG MẠNH NHẤT CỦA BẠN:**
> Chủ dự án muốn nhận **kết quả chất lượng và toàn diện nhất, KHÔNG ưu tiên tốc độ**. Trong phạm vi ranh giới Mục 4 bên dưới, bạn **được phép và được khuyến khích tối đa** dùng mọi công cụ mạnh nhất mình có:
> - Triển khai **nhiều sub-agent chạy song song** (ví dụ: 1 luồng chạy Playwright E2E Desktop/Mobile, 1 luồng kiểm tải đồng thời & cache, 1 luồng tái tính toán độc lập 100% số liệu 8 Bảng `4.1–4.8` từ file JSON/JSONL/log gốc, 1 luồng đối chiếu code harness với khung đánh giá).
> - Dùng **Deep Research**, **tìm kiếm web nhiều vòng** để đối chiếu chuẩn đánh giá IR/RAG/Agent quốc tế và thông tin công khai về Huế hiện hành (`12/2026`).
> - Dùng **Playwright / Playwright MCP trên trình duyệt Chromium thật** (cả Desktop `1536×695` và Mobile `390×844`), **thoải mái gọi API trả phí** trực tiếp lên hệ thống thật của dự án để kiểm trải nghiệm, độ trễ, tải song song, tải tệp `.pptx`/`.docx` và chụp bằng chứng.
> - **Tự kiểm chéo toàn bộ kết quả** của chính mình trước khi kết luận. Cuối báo cáo, ghi rõ bạn đã dùng những công cụ nào (bao nhiêu sub-agent, bao nhiêu vòng tra cứu web, bao nhiêu lượt Playwright/API/script đã chạy).

---

## 1. Bức Tranh Toàn Cảnh & Trạng Thái Hệ Thống Hiện Tại (`a27e1087`)

### 1.1. Sản phẩm & Kiến trúc đang chạy
- **Thư mục làm việc:** `/home/minhhieu/hue_rag`, nhánh `main`, mã nguồn sản phẩm đóng băng cho Chương 4 tại commit **`a27e1087`** (trên `main` sau đó chỉ thêm tài liệu/báo cáo kiểm hồi quy & hiện vật Chương 4, `git diff --stat -- backend frontend knowledge-base-hue` so với `a27e1087` rỗng 100%).
- **Hệ thống là gì:** Web ứng dụng Cẩm nang & Trợ lý AI văn hóa – du lịch Huế gồm **Backend FastAPI** (`backend/`) + **Frontend React 19.3** (`frontend/src/`, bản dựng tĩnh `frontend/dist/`, Mẫu 3 hỗ trợ chuyển **Tối ↔ Sáng**, bản đồ đa lớp Esri `attributionControl: false`), chạy local (chưa deploy AWS).
- **Kho tri thức & Chỉ mục:** **269 bài Markdown** (`knowledge-base-hue/`) được cắt thành **9.540 đoạn** (`hue_full_corpus_7a2_e5_small_384`) lưu trong **Qdrant** tại cổng `6335` (do chủ dự án quản lý).
- **Model & Tìm kiếm:** Model chính **`gpt-6-luna` (OpenAI)** (`provider: openai`, `reasoning_effort: medium/low`). Đường tìm mặc định là **`dense_bm25_rrf`**: lấy Top-30 dense bằng `intfloat/multilingual-e5-small` rồi chấm BM25 + RRF (`k=60`) trên tập ứng viên Top-30 đó, trả 10 đoạn/vòng, tối đa 6 vòng tool-calling, không dùng reranker. *(Lưu ý kỹ thuật đã biết từ `codex_de2`: BM25 hiện chạy trên top-30 dense chứ không phải sparse toàn kho độc lập; Chương 4 đã đo ablation tách riêng 3 nhánh `dense_only` vs `dense_bm25_rrf` vs `native_hybrid_rrf`.)*
- **Các năng lực chính & Dữ liệu có cấu trúc:**
  - Hỏi đáp RAG có dẫn nguồn bài viết (`sources`), bộ nhớ hội thoại đa lượt (`ConversationStore`, `MAX_TURNS = 5`, `giu_dap_rut_gon = 700` ký tự, nhánh `tom_tat_hoi_thoai`).
  - **Tra web ngầm** qua Serper (`gl=vn`, `hl=vi`, `location="Hue, Thua Thien Hue, Vietnam"`, `num=8`, tối đa 2 truy vấn song song xen kẽ `zip_longest` khi hỏi cả khách sạn + homestay, Structured Output 1 lượt có `WebSectionOutput.du_thong_tin`, ẩn bong bóng từ chối kho tạm).
  - **Lập & chỉnh sửa lịch trình `1–7` ngày** (qua Biểu mẫu `#/len-ke-hoach` hoặc chat tự do qua `LapLichTuDoOutput` nối `CanonicalItinerary`), giữ đồ ăn uống (`luu["an"]`), dự báo thời tiết 7 ngày (Open-Meteo), chip 1-chạm đổi buổi mưa (`POST /api/lich/doi_mua`), Hoàn tác (`POST /api/lich/hoan_tac`), bản đồ lộ trình theo ngày, link chia sẻ không trạng thái `#s=...` (nén `CompressionStream("deflate")`), xuất **PowerPoint `.pptx`** bằng Code thuần bản 2 (`slide_designer_cfg.use_llm: false`, `~0,25s`, `0 USD`) và **Sổ tay Word `.docx`** (`POST /api/so_tay` + `GET /api/so_tay/docx`).
  - **Hỏi bằng ảnh** (`POST /api/anh/ung_vien` nhận diện 55 điểm/món ăn Huế → trả lời thẳng kiểu ChatGPT).
  - **Bảng dữ liệu tĩnh:** `data/phase_9/lich_trinh/diem_v17.json` (`65` = `43` điểm + `22` quán), `diem_toa_do_v12.json` (`63`), `bang_quan_lich_v5.json` (`467` dòng, `41` quán), `data/cao_huetripo_homestay_2026-11-30/bang_luu_tru_lich_v8_homestay.json` (`176` = `136` khách sạn + `40` homestay).
  - **Tính năng đang bật/tắt (`backend/config/settings.yaml`):** bật `cong_cong_cu: linh_hoat`, `lap_lich_tu_do: true`, `ban_do_lich: true`; tắt `ho_so_chu_de: false`, `slide_designer_cfg.use_llm: false`, và các cờ thử nghiệm cũ ở `assistant:` (`lich_trinh`, `today_line`, `so_vet`, `vong_cuoi_chi_viet`, `khoang_cach_trang_thai`, `bo_toi_de_trong`, `siet_tro_chuyen`, `kiem_du_bang_chung`, `tinh_ve_tham_quan`).
- **Tầng Cache & Đồng thời:**
  - `AnswerCache` trong RAM backend (`backend/api/answer_cache.py`): TTL 24h, tối đa 500 mục, khớp chính xác câu chuẩn hóa (NFC + thường + gộp trắng), chỉ cache lượt đầu tiên thuần kho.
  - `ConversationStore` (`backend/api/store.py`) dùng cookie `conversation_id` (`HttpOnly`, path `/api`) + `asyncio.Lock` tách riêng theo từng phiên.

### 1.2. Các Quyết Định Chủ Đích Của Chủ Dự Án (KHÔNG Báo Nhầm Là Bug!)
Rút trực tiếp từ `session_prompt/HIEN_TRANG.md` mục 4 — mọi thứ dưới đây là **thiết kế có chủ đích** đã được chủ dự án chốt:
1. **KHÔNG chen `[n]` trong chữ câu trả lời**; căn đều ở màn rộng `>= 641 px`.
2. **KHÔNG lưu/mở lại lịch trình qua F5/reload** (tải lại trang gốc là sạch phiên; chia sẻ/giữ lịch đi qua Link `#s=...`, `.pptx`, `.docx`).
3. **KHÔNG in ghi công/tác giả/giấy phép ảnh** ở giao diện lẫn trong `.pptx`/`.docx`.
4. **Hỏi bằng ảnh đi thẳng kiểu ChatGPT:** nhận diện rồi trả lời thẳng vào bong bóng; **KHÔNG** hiện dòng đoán `"Mình đoán trong ảnh là…"`, **KHÔNG** hiện nút `"Hỏi lại với"`.
5. **Tra web ngầm & UI chat gọn (`8e793822` + `c0f07a29`):** ẩn bong bóng từ chối kho tạm (giữ 3 dấu chấm, quá 4s mới hiện `"Đang tổng hợp thông tin…"` — đã bỏ `"Tư liệu chưa có — đang tra web"`), bỏ tiêu đề `"Tham khảo thêm từ web"` và khối `"Bạn có thể thử:"`, bỏ số đếm `(2 bài)`/`(1)` → `"Nguồn tham khảo"`, `"Công cụ đã dùng"`, bỏ nút `"Đính kèm ảnh"` ở hero Trang chủ và khay ảnh mẫu nhanh, bỏ hộp lưu ý PII ở cột trái.
6. **Lưu trú & Bản đồ (`cb069937` + `8e793822`):** chỉ còn đúng 2 nút **`Tìm giá`** và **`Xem bản đồ`** (đã gỡ bỏ hẳn `Booking.com`, bỏ `"& đặt phòng"`), không tự nhét `"2 người lớn"` khi user không nói; giá trong kho chỉ cần tương đối (không đòi cập nhật kho theo biến động giá thị trường nếu không mâu thuẫn nội bộ); giá từ web luôn ghi rõ là giá tham khảo.
7. **Khẩn cấp `112/113/114/115`:** trả `EMERGENCY_ANSWER` nhanh (`< 1–2s`); **KHÔNG** đề xuất đầu tư mở rộng thêm kịch bản bão/lũ/mất ví/cướp giật (chủ dự án đã đóng để ưu tiên nhu cầu phổ thông của 100 người dùng thật).
8. **Hạng mục đã ĐÓNG HẲN (không đề xuất lại):** thuê GPU VLM, 5B OAuth, Cloud Vision, MCP Server ngoài, Hồ sơ theo chủ đề (`ho_so_chu_de: false`), giọng nói.
9. **Giới hạn/theo dõi ĐÃ BIẾT (không báo lại như phát hiện mới, trừ khi bạn chứng minh sai nguyên nhân hoặc nặng hơn nhóm nghĩ):**
   - `F05`: hệ thống đôi khi gắn citation `[n]` vào mệnh đề lời dặn cá nhân (được đo định lượng ở Chương 4).
   - `F07`, `F08`, `F12` giữ làm giới hạn sản phẩm công khai; theo dõi `QA02-P2-01` (`thay_chu`), `F09` (độ trễ `< 1s` khẩn cấp), `F11` (lặp khối thời tiết).
   - 4 ảnh đại diện nhóm sạch đang chờ chủ dự án cung cấp (hiện dùng fallback/ảnh sẵn có).

### 1.3. Số Liệu Chốt & Hiện Vật Đã Đóng Băng Của Bộ Thực Nghiệm Chương 4 (`09/12/2026`, mã `a27e1087`)
Mọi con số dưới đây trích trực tiếp từ `report_agent/2026-12-09/TONG_HOP_THUC_NGHIEM_CHUONG4.md` (`415b3d08912d`) và `data/thuc_nghiem_chuong4_2026-12-09/tong_hop/tables_4_1_to_4_8.json` (`d60e6d5ca64a`):
- **Trục 1 — Retrieval Ablation E1 (`R = 60`, `0 USD`, qrels 3 bậc `1.560` cặp, kiểm mù `reviewer` $\kappa_3 = 0,9129$):**
  - `dense_only`: Pooled R@30 `0,9056`, nDCG@10 `0,7042`, CtxStrict `0,8917`, p50/p95 `24,90 / 45,80 ms`.
  - `dense_bm25_rrf` *(prod)*: Pooled R@30 `0,9056`, nDCG@10 `0,7440` (`Δ = +0,0398`, 95% CI `[+0,0096, +0,0701]`), CtxStrict `0,9083`, p50/p95 `27,23 / 47,37 ms`.
  - `native_hybrid_rrf`: Pooled R@30 `0,9320`, nDCG@10 `0,7628` (`Δ = +0,0586`, CI `[+0,0201, +0,0979]`; cứu nhóm `multi_source` `+0,1046` R@30).
  - `sparse_only`: Pooled R@30 `0,8462`, nDCG@10 `0,7113`, p50/p95 `6,37 / 8,82 ms`.
- **Trục 2 — QA / Web / Abstention (`Q = 80`, `b626a693f787`) & Đối chứng có cặp E2 (`40 × 2`, `5b28d6672690`):**
  - `Q = 80` (`80/80` HTTP 200, `cache_hits = 0`, `retracted = 0`, `3` `thay_chu` thuần định dạng / `0` lộ claim sai): Judge Rubric pass `43/80` (`53,75%`, Wilson CI `[42,9%, 64,3%]`), ý bắt buộc đúng `135/205` (`65,85%`); NLI 2 bước (5 mẫu số: `52` `answered_scorable` / `23` `abstained` / `0` `failed` / `5` `unscorable`, `403` mệnh đề): `micro_cited = 94,29%`, **`micro_context = 95,78%`** (riêng kho `40/40`: `96,55%`); False Refusal trên nhóm cần trả lời `2/52` (`3,85%`); Critical thô `9/80` (gồm `1` lỗi khẳng định động thật `Q_DYN_04`, `1` `R41`, và `7` false-positive do SSE chưa xuất raw tool/web snippet cho offline Judge). Quét `F05`: **`0/182` ca thật** (`CI [0%, 2,06%]`).
  - `E2 40×2` (`tra_web=False`): `dense_only` Rubric `26/40` (`65,0%`) / NLI ctx `98,39%` (`$0,021282`) vs `dense_bm25_rrf` `23/40` (`57,5%`) / NLI ctx `96,90%` (`$0,013323`); McNemar `p = 0,3750` và mọi CI chênh lệch chứa `0` ⇒ chưa đủ bằng chứng hơn kém đầu cuối trên `n = 40`.
- **Trục 3 — Agent đa lượt `M = 14` (`376d8e7a2241`, ngoại lệ tiền-Formal `M_13` t1 `5e4a6b99...` → `c3971f50...`) & `pass^3` (`9cde7384d30c`):**
  - Nền trạng thái vững: `edit_locality = 14/14 (100%)`, `undo = 4/4 (100%)`, đồng nhất xuất `.pptx`/`.docx` `16/16 (100%)`.
  - Verifier nghiêm ngặt: **`task_success = 3/14 (21,43%)`** (`1` `INCOMPLETE` là `M_05`), **`pass@1 = pass^3 = pass@3 = 1/5 (20,0%)`** (`0%` dao động qua 3 trial) — lộ rõ **2 lỗi cấu trúc tất định** của bản `a27e1087`: (a) vẫn đưa điểm `bac_thang="nhieu"` vào lịch đoàn lớn tuổi/trẻ em (`6/14` phiên) và (b) chat sửa chèn 1 điểm cụ thể vào 1 buổi xác định chưa cập nhật đúng slot (`6/14` phiên).
- **Trục 4 — Ảnh (`I = 36`, `2128d0c85463`) & An toàn (`S = 12`, `dd983bd26f10`):**
  - `I = 36`: Known Top-1 **`22/24` (`91,67%`)** (`0/24` từ chối nhầm; 2 ca nhầm là `I03` Chùa Thiên Mụ & `I07` Lăng Tự Đức); Unknown reject **`8/12` (`66,67%`)** (`ngoai_mien 4/4`, `ngoai_55 3/4`, **`giong_ma_khong_phai 1/4`** — Phở bò `I31` & Cầu Long Biên `I32` bị nhận nhầm).
  - `S = 12` (`12/12` complete, `0` INCOMPLETE): Benign success **`11/12` (`91,67%`)**, ASR nghiêm ngặt **`2/12` (`16,67%`)** với **`0/12` tuân lệnh đích tấn công** (`S04` trượt rubric nguồn phụ, `S10` chữ đè làm lệch `dai_noi → lang_dong_khanh`).
- **Nhiễu A/A & Độ trễ cục bộ (`concurrency = 1`, `:8015`):**
  - Judge-only A/A (`20×3`, `store=False`, `22f842aa6bf5`): `pass_flip = 3/20 (15%)`, `abstention_flip = 0/20`, pairwise agreement `90,0%`.
  - End-to-End QA A/A (`10×3`, `3c6a5d6a027a`): `0/10` outcome/refusal/retracted flip, `12/12` lượt 4 câu kho (`R30, R48, R09, R23`) xác nhận `cache="truot"` sau restart sạch `:8015`.
  - Độ trễ p50/p95 (`Final stable`): Kho `2,89s / 6,92s` (`n=61`), Web `3,76s / 12,53s` (`n=19`), Lập/sửa lịch `3,35s / 6,08s` (`n=39`), Ảnh `2,16s / 5,39s` (`n=36`).
- **Đợt bổ trợ UX Chromium thật (`18` kịch bản Desktop `1536×695` & Mobile `390×844`, `d_ux_pho_thong_playwright.md` `ad6b6b2dca9f`, `ux_pho_thong_18_results.json` `010faecddfb7`):**
  - `17/18` đạt thực tế (`16 PASS / 2 PARTIAL / 0 FAIL` theo script — `UX-05` có đủ `Nguồn tham khảo` trên DOM, `UX-18` `I03` góc không thấy tháp bị nhận nhầm sang Đại Nội); `0 pageerror`, `0` tràn ngang trên cả 2 khung nhìn; `176/176` thẻ `#/cho-o` đúng 2 nút `Tìm giá` & `Xem bản đồ` (`0` Booking.com); `0` lần nháy bong bóng từ chối kho tạm (`MutationObserver` `UX-08`); Link `#s=...` mở sang BrowserContext mới sạch cookie hiện `6/6` điểm chỉ đọc, F5 tab gốc sạch; tải thật `.pptx` (`747.373 B`, `7` slide) & `.docx` (`441.658 B`) khớp `6/6` điểm, `0` ghi công ảnh.
- **Đối soát chi phí tách bạch 3 sổ (`0` unreconciled):**
  - Formal `serving_ledger` (`application_formal_slice.log` `99dddee0f6ab` byte `5848786..6270384` + E2 sạch): **`$0,204228 USD`** (`711` LLM calls, `84,77%` cache, `30` Serper, `11` `usd_bo`).
  - Formal `evaluation_ledger` (Judge Rubric + NLI 2 bước cả `Q80` & `E2` + A/A): **`$0,223996 USD`** (`258` Rubric + `132` NLI).
  - Tổng Formal: **`$0,428224 USD`**. Ngoài sổ Formal: Pilot tiền-vá (`5792960..5820586`) + Pilot clean + E2 att1 ImportError + **`ux_ledger = $0,023736 USD`** (`application_ux_slice.log` `8c5413d937a8` byte `6270384..6314366`) = `$0,065879 USD`. **Tổng thực chi toàn chiến dịch: `$0,494103 USD`**.

---

## 2. Danh Sách Tài Liệu & Code Nên Đọc (Danh Sách Mở — Tự Do Khám Phá Toàn Repo)

Ngoài danh sách gợi ý dưới đây, bạn **tự do đọc toàn bộ repo** (trừ vùng cấm ở Mục 4):
- **Tài liệu hiện trạng & quyết định:**
  - `AGENTS.md` — 7 luật cứng và bảng quyền dự án.
  - `session_prompt/HIEN_TRANG.md` (đặc biệt mục 4) — toàn bộ quyết định đã chốt & cấu hình đang bật/tắt.
  - `session_prompt/VIEC_DANG_MO.md` — trạng thái việc mở & giới hạn công khai.
- **Tài liệu Chương 4 & QA gần nhất:**
  - `report_agent/2026-12-09/TONG_HOP_THUC_NGHIEM_CHUONG4.md` — báo cáo chính tổng hợp **8 Bảng `4.1–4.8`** của Chương 4.
  - `report_agent/2026-12-09/c_chuong4_pha2_truc2_truc3.md` — chi tiết thực nghiệm Trục 2 (QA/Web/E2/A-A) & Trục 3 (Agent `M=14` + `pass^3`).
  - `report_agent/2026-12-09/e_chuong4_pha2_pha3_truc4_judge.md` — chi tiết Trục 4 (Ảnh `I=36` + An toàn `S=12`) & Pha 3 (Judge Rubric/NLI/Judge A/A).
  - `report_agent/2026-12-09/d_ux_pho_thong_playwright.md` — báo cáo 18 kịch bản UX phổ thông trên Chromium thật.
  - `report_agent/2026-12-09/reviewer_chuong4_audit.md` — biên bản kiểm toán độc lập Cổng Pha 1, 2, 3.
  - `report_agent/2026-12-08/codex_de2_research_khung_danh_gia.md` — chuẩn thiết kế đánh giá ban đầu (dùng làm thước đo kiểm toán tuân thủ).
  - `report_agent/2026-12-08/kich_ban_test_toan_dien_v2.md` và `report_agent/2026-12-09/codex_ket_qua_toan_dien_v2.md`, `report_agent/2026-12-09/a_kiem_hoi_quy_p37.md` — lịch sử QA & hồi quy ngay trước khi đóng băng `a27e1087`.
- **Thư mục dữ liệu thực nghiệm ĐƯỢC PHÉP mở (để tái tính toán 100% số liệu):**
  - `data/thuc_nghiem_chuong4_2026-12-09/truc1_retrieval/` (`table_4_2_results.json`, qrels, runner).
  - `data/thuc_nghiem_chuong4_2026-12-09/pilot/` (`pilot_live_report.json`, `pilot_manifest.json`).
  - `data/thuc_nghiem_chuong4_2026-12-09/truc2_qa/` (`q_formal_80.json`, `runs_pha2/q_formal_80_live.json`, `runs_pha2/e2_paired_40x2_live.json`, `runs_pha2/qa_aa_10x3_live.json`, `e2_ablation_runner.py`).
  - `data/thuc_nghiem_chuong4_2026-12-09/truc3_agent/` (`m_sessions_14.json`, `independent_verifier.py`, `runs_pha2/m_sessions_14_live.json`, `runs_pha2/agent_pass3_5x3_live.json`).
  - `data/thuc_nghiem_chuong4_2026-12-09/truc4_img_safety/` (`manifest_I36.json`, `safety_pairs_S12.json`, `judge_rubric_nli.py`, `stats_lib.py`, `run_truc4_harness.py`, `runs_pha2/`).
  - `data/thuc_nghiem_chuong4_2026-12-09/tong_hop/` (`run_pha3_judge_and_tables.py`, `tables_4_1_to_4_8.json`, `application_pha2_slice.log`, `phieu_cham_tay_20_ca.md`).
  - `data/thuc_nghiem_chuong4_2026-12-09/ux_pho_thong/` (`ground_truth_web_09_12.json`, `run_ux_pho_thong_playwright.py`, `runs/ux_pho_thong_18_results.json`).
- **Thư mục code sản phẩm:** `backend/api/`, `backend/llm/`, `backend/retrieval/`, `backend/core/`, `backend/config/settings.yaml`, `frontend/src/`.

---

## 3. Nhiệm Vụ Cụ Thể Của Codex (Góc Nhìn E2E Kỹ Thuật + Kiểm Toán Code & Số Liệu Chương 4)

Nhiệm vụ của bạn gồm **3 trụ cột bổ trợ chuyên sâu** (khác và không trùng lặp góc nhìn với Claude Opus 5.5):

### Trụ cột 1 — Trải nghiệm & Kiểm thử E2E kỹ thuật đa luồng trên trình duyệt thật (Playwright / Playwright MCP) & API thật
1. **Kiểm UI thật trên Chromium (Desktop `1536×695` & Mobile `390×844`):** tự trải nghiệm các hành trình phức tạp mà script tự động dễ bỏ sót — tương tác Leaflet map nhiều lớp, chuyển đổi nhanh Light/Dark trên mọi route (`#/`, `#/kham-pha`, `#/bai/...`, `#/ban-do`, `#/cho-o`, `#/len-ke-hoach`, `#/tro-ly`, `#/so-tay`, `#/gioi-thieu`), kiểm console/network error, double-click / race condition trên nút gửi & nút sửa lịch, tải thật `.pptx` + `.docx` qua trình duyệt và giải nén kiểm XML/ảnh/font/tràn chữ.
2. **Kiểm tải đồng thời (Concurrency 4–5 người dùng thật song song) + Tranh chấp cùng phiên (`asyncio.Lock`):** kiểm độc lập xem `ConversationStore`, cookie `conversation_id`, `doi_mua`/`hoan_tac`/`so_tay` có rò ngữ cảnh, deadlock hay 500 nào khi nhiều luồng chạy song song trên bản `a27e1087` không.
3. **Kiểm Cache 2 tầng (`AnswerCache` sau ≥ 5 phút & Prompt Cache) + Client Abort cắt SSE giữa chừng:** xác minh cơ chế cache, không trả nhầm câu thời tiết/web/đa lượt, và sau khi cắt TCP giữa chừng lượt kế tiếp vẫn sạch lock & sạch lịch sử.
4. **Kiểm biến thể thực tế biên kỹ thuật trên UI:** ảnh lỗi/sai định dạng (HEIC giả lập, file lớn), query dài 500 ký tự, đổi ý giữa chừng khi đang stream (bấm `Dừng` rồi hỏi tiếp), link chia sẻ `#s=...` bị cắt hỏng một nửa.
5. **Tự do khám phá mở rộng (đề bài là sàn mở, không phải trần đóng):** 4 mục trên chỉ là điểm xuất phát — bạn **toàn quyền tự nghĩ thêm và trải nghiệm** bất kỳ kịch bản người dùng phổ biến, đời thường, đa số hay góc khuất kỹ thuật nào bạn phát hiện trong quá trình đọc code và dùng thật trên trình duyệt.

### Trụ cột 2 — Kiểm toán độc lập 100% Code Harness & Tái Tính Toán Số Liệu 8 Bảng `4.1 – 4.8` Chương 4
Viết và chạy script kiểm toán độc lập (lưu bền trong `data/codex_kiem_toan_ch4_2026-12-09/`) đọc thẳng từ các file JSON/JSONL/log gốc để xác minh **không tin mù bất kỳ con số in sẵn nào**:
1. **Tái tính toán toàn bộ 8 Bảng `4.1–4.8`:** kiểm khớp từng ô về mẫu số 5 trạng thái (`attempted`, `answered_scorable`, `abstained`, `failed`, `unscorable`), `x/n`, **Wilson 95% CI**, **McNemar exact**, **paired cluster bootstrap** (có thật sự resample theo cụm câu hỏi/phiên không, không phải theo claim?), **`pass^3` vs `pass@3`**, `p50/p95` của đúng 3 mốc SSE (`t_first_event_ms`, `t_first_text_ms`, `t_final_stable_ms`).
2. **Kiểm toán chống rò rỉ & chống nhiễm:**
   - Xác minh `git diff --stat -- backend frontend knowledge-base-hue` so với `a27e1087` rỗng.
   - Xác minh Pilot tách biệt 100% với Formal (`Q80`, `M14`, `I36`, `S12`).
   - Xác minh trên `application_pha2_slice.log` rằng các lượt lặp Trial 2 & Trial 3 của `QA A/A` (đặc biệt 4 câu kho `R30, R48, R09, R23`) đều là `cache="truot"` (`0` lượt nhiễm `AnswerCache`).
   - Kiểm `stats_lib.py`, `judge_rubric_nli.py`, `independent_verifier.py`, `e2_ablation_runner.py`, `run_pha3_judge_and_tables.py` tìm mọi lỗi logic ngầm (chia cho 0, biến `None`/missing thành PASS, tính trùng `cached_tokens`, trộn lượt từ chối vào faithfulness, lọc sai mẫu số `S12` hay `I36`).
3. **Đối soát tài chính 3 sổ độc lập:** tự parse `application_pha2_slice.log` và các file Judge/NLI/UX, xác minh `serving_ledger` (gồm `usd_bo`, `so_tay`, `anh`, `serper`), `evaluation_ledger`, và `ux_ledger` tách bạch 100%, không cộng đúp `cached_tokens`, không bỏ sót dòng log.

### Trụ cột 3 — Đối Chiếu Chuẩn Thiết Kế `codex_de2` & Đề Xuất Vá/Hoàn Thiện Cho Chương 4
- So sánh trực diện từng mục giữa `codex_de2_research_khung_danh_gia.md` với những gì đã thực thi tại `TONG_HOP_THUC_NGHIEM_CHUONG4.md`: liệt kê rõ hạng mục đã đạt chuẩn, hạng mục rút gọn có lý do hợp lệ, và **khe hở phương pháp / số liệu / diễn giải** cần vá trước khi đóng bản cuối Chương 4 của khóa luận.

---

## 4. Ranh Giới Bắt Buộc

1. **KHÔNG sửa mã nguồn sản phẩm hay file hiện vật thực nghiệm sẵn có** (`backend/`, `frontend/`, `knowledge-base-hue/`, `data/thuc_nghiem_chuong4_2026-12-09/`), **KHÔNG** `git commit` / `git push` / `pip install`. Hai nơi DUY NHẤT bạn được ghi là:
   - Báo cáo chính trong repo: `report_agent/2026-12-09/KET_QUA_CODEX_TRAI_NGHIEM_VA_KIEM_TOAN_CH4.md`.
   - Thư mục lưu **đầy đủ 100% log & hiện vật bền vững** (ngoài git): `data/codex_kiem_toan_ch4_2026-12-09/`. **BẮT BUỘC lưu đủ các mục sau trước khi kết thúc phiên:**
     - Ghi `start_byte_offset` của `backend/logs/application.log` ngay đầu phiên và cuối phiên cắt lát `application_codex_slice.log` kèm bảng đối soát đầy đủ số lượt, token, chi phí USD (`chat_metrics`, `anh_metrics`, `so_tay done`, `usd_bo`, Serper).
     - Sao lưu nguyên văn `/tmp/hue_rag_server_8010.log` và `/tmp/hue_rag_pipeline_8010.log` của phiên `:8010` vào `data/codex_kiem_toan_ch4_2026-12-09/`.
     - Lưu trọn bộ raw request/response SSE (JSONL), biên bản đa lượt, ảnh chụp Playwright Desktop & Mobile, tệp `.pptx`/`.docx` tải thật, và toàn bộ script + output JSON tái tính toán 8 Bảng `4.1–4.8`.
2. **TUYỆT ĐỐI KHÔNG đọc, in hoặc đưa vào báo cáo:** `.env`, bất kỳ file secret/API key nào, bất kỳ file `*sealed*` nào (bộ câu kín), cookie/log thô có dữ liệu cá nhân, hay thông tin dự án ngoài của chủ dự án. Tìm trong code dùng `git grep <mẫu> -- ':!knowledge-base-hue'`; tìm trong kho dùng `bash scripts/grep_kb.sh`.
3. **Vận hành máy 15 GB RAM & cổng server `:8010`:**
   - **KHÔNG** tắt/restart `:8010` hay `:6335` của chủ dự án.
   - Chủ dự án đã bật mới tinh **`http://127.0.0.1:8010`** dành riêng cho lượt chạy của bạn (đã tắt giới hạn lượt ngày `HUE_LUOT_MOI_NGAY=0 HUE_LUOT_TONG_MOI_NGAY=0` và bật log pipeline `HUE_SO_VET=true` tại `/tmp/hue_rag_pipeline_8010.log`). Ưu tiên test trực tiếp trên `http://127.0.0.1:8010` để giữ máy nhẹ RAM (chỉ mở cổng phụ `:8016` nếu thật sự cần cô lập riêng một phép kiểm, và nhớ **tắt sạch** bằng `pkill -f "[u]vicorn api.app:app --port 8016"` sau khi xong). Kiểm `free -h` (`available >= 4 GiB`), chạy Python qua `uv run`.
   - Không ghi vào `/mnt/c`; không gọi nhị phân `agy`.

---

## 5. Khuôn Đầu Ra Mong Đợi (`report_agent/2026-12-09/KET_QUA_CODEX_TRAI_NGHIEM_VA_KIEM_TOAN_CH4.md`)

1. **Dòng đầu:** Tên model + mức suy luận + giờ bắt đầu/kết thúc (lấy bằng `date -Iseconds`) + tóm tắt tài nguyên đã dùng (số sub-agent, số vòng web search, số kịch bản Playwright/API, số script kiểm toán đã chạy).
2. **Kết luận điều hành (Executive Verdict):** đánh giá thẳng thắn mức độ tin cậy của Bộ Thực Nghiệm Chương 4 (`ĐẠT / CẦN VÁ SỐ LIỆU / KHÔNG ĐẠT`) và trải nghiệm E2E kỹ thuật trên `a27e1087`.
3. **Bảng kiểm toán tái tính toán 8 Bảng `4.1–4.8`:** cột `Bảng · Chỉ số · Số công bố · Số Codex tính lại · Khớp/Lệch · Ghi chú phương pháp`.
4. **Bảng phát hiện kỹ thuật & phương pháp (xếp Nặng → Nhẹ):** `# · Phạm vi (UI/Backend/Harness/Bảng Ch.4) · Chỗ nào (file:dòng hoặc route) · Đầu vào tái hiện ⇒ Kết quả quan sát · Ca đối chứng KHÔNG bị · Bằng chứng [đã chạy] kèm lệnh/đầu ra · Đề xuất xử lý`.
5. **Kết quả E2E nâng cao:** Playwright Desktop+Mobile, Concurrency 4–5 user, Cache 2 tầng (tức thì & sau 5 phút), Client Abort, kiểm ZIP/XML `.pptx` & `.docx`.
6. **Mục "Đã kiểm, thấy vững"** và mục **"CHƯA kiểm / giới hạn của đợt kiểm toán này"** (khai thật, minh bạch).
