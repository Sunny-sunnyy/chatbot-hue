# HIỆN TRẠNG hue_rag — trang agent đọc khi mở phiên

Cập nhật: `19:55 07/12/2026` (giờ `date`) — **ĐÃ VÁ & GỘP 4 LỖI HẬU ĐÁNH GIÁ CODEX (`QA02-P1-01..03` + `UX05`) VÀO `origin/main @ c84c201d` (`$0,00 USD`, review Vòng 2 `APPROVED`, `check_fast` `28 passed`, `npm run build` `978ms`); CHƯA DEPLOY AWS.**
- Lộ trình 4 nhịp `1A..4D`, UI Khám phá (`8dcaf1c8`), kịch bản tự test E2E (`fbaeeba8`) và gói vá 4 lỗi hậu đánh giá Codex (`c84c201d`) đã vào `origin/main`. Báo cáo đánh giá độc lập Codex: `data/danh_gia_codex_2026-12-07/KET_QUA_01_NGUOI_DUNG_THUC_TE.md` (`$0,0296`) & `KET_QUA_02_HOI_DONG_KN_DMST_VA_QA.md` (`$0,0347`).
- QA `7,7/10`, AWS `7,0/10`, Hội đồng KN ĐMST `7,2/10`; khuyến nghị **GO WITH MINOR FIXES cho thử AWS có mật khẩu/giám sát** (3 P1 + `UX05` đã vá sạch ở `c84c201d`, còn 3 P2 nhẹ ở sổ việc). Đây không phải User duyệt deploy.

**Trang này là gì.** Ảnh chụp "bây giờ" của dự án cho mọi coding agent vừa mở phiên; **viết lại tại chỗ**, không nối thêm. Mở phiên: `session_prompt/START_SESSION.md`; bộ nhớ nhóm: `data/bo_nho_agent/MEMORY.md` (ngoài git). Việc đang mở & bước kế: `session_prompt/VIEC_DANG_MO.md`. `AGENTS.md`, code và cấu hình thắng trang này.

Từ dùng: **A** = điều phối & nói chuyện User · **B, C, E** = thực thi (E = đo) · **D** = giảng & viết giáo trình (`bai_hoc/giao_trinh/`) · **User** = chủ dự án (**Hiếu** khi nói trực tiếp) · **kho** = 269 bài Markdown · **cờ / công tắc** = dòng ở `backend/config/settings.yaml` · **Golden** = 176 câu mẫu · **câu kín (`*sealed*`)** = bộ câu cấm mở · **model** = **`gpt-6-luna` (OpenAI)** · **đoàn nhẹ** = có trẻ nhỏ / người lớn tuổi · **bảng dữ liệu** = `data/phase_9/lich_trinh/diem_v17.json` (`65` = `43` điểm + `22` quán `la_quan: true`), `diem_toa_do_v12.json` (`63`), `bang_quan_lich_v5.json` (`467` dòng, `41` quán), `data/cao_huetripo_homestay_2026-11-30/bang_luu_tru_lich_v8_homestay.json` (`176` = `136` khách sạn + `40` homestay, `166/176` có toạ độ) · **`.reading-paper`** = giữ nền giấy sáng `#FAF8F4` cho Bài viết/Hồ sơ/Sổ tay.

## 1. Hệ thống đang chạy

- **Là gì:** trợ lý hỏi đáp + lập lịch (biểu mẫu Homestay & câu tự do nối `CanonicalItinerary`, luồng Hỏi lại 3 tầng còn ca nối lỗi) + bản đồ đa lớp Esri + xuất `.pptx`, `.docx` (`0 USD` cho dựng file), trả lời từ kho có nguồn; ngoài kho từ chối rồi tra web 1 lần *"Tham khảo thêm từ web"* (QA02 còn ca phủ định chưa ẩn). Web: FastAPI (`backend/`) + React 19.3 dựng sẵn (`frontend/dist`, Mẫu 3 Tối ↔ Sáng). Chạy local; **chưa deploy**.
- **Kho & chỉ mục:** **269 bài ⇒ 9.540 đoạn** (`hue_full_corpus_7a2_e5_small_384`), Qdrant cổng **6335**. Công cụ sửa kho: `ops.de_xuat_sua_kho` → `ops.duyet_sua_kho` → `ingestion.cap_nhat_rieng`.
- **Tìm & Model:** `gpt-6-luna` (OpenAI), `dense_bm25_rrf` (e5-small Top30 + BM25 RRF k60), 10 đoạn/vòng, tối đa6vòng, không rerank. :8010 do Hiếu bật cho QA07/12; health OK lúc đo, không bật/tắt server/Qdrant. Chi phí lịch sử xem CURRENT_HANDOFF; chi phí riêng QA02 ở đầu trang.
- **Tính năng (`backend/config/settings.yaml`):** `slide_designer_cfg.use_llm: false` (Code thuần bản 2 `~0,25s`, `0 USD` cho cả local & AWS), `cong_cong_cu: linh_hoat`, `ho_so_muc_reasoning: low`, `lap_lich_tu_do: true`, `ban_do_lich: true`. Đang tắt ở `assistant:`: `lich_trinh`, `today_line`, `so_vet` (`HUE_SO_VET=true`), `vong_cuoi_chi_viet`, `khoang_cach_trang_thai`, `bo_toi_de_trong`, `siet_tro_chuyen`, `kiem_du_bang_chung`, `tinh_ve_tham_quan`. Nhánh giữ: `VIEC_DANG_MO.md` mục `A.2`.
- **Mốc đã vào main:** Nhịp 1 `cd6612b6`, Nhịp 2 `5b4fb25c`, Nhịp 3 `d06f157a`, Nhịp 4 `435ded6`, CI `3f1ca1a`, giáo trình `8fe2f6c9`, pipeline20p `17be4ac5`, UI `8dcaf1c8`; lịch sử kiểm/review ở `CURRENT_HANDOFF.md` và `report_agent/2026-12-05/`.
- **QA Codex 02 (07/12, chỉ đọc code + chạy thật):** bộ chính 28 SSE/15 câu đa dạng; server riêng 38 chat; TTFT p50/p95 2,66/6,50s (n=15), 4/28 thay_chu. Đã kiểm Chromium desktop/mobile, chạm một ngón, undo giữ dự báo/neo ăn, XML/PIL và giải QR hai file. Sổ tay lần đầu có phí nội dung; dựng/tải PPTX/DOCX từ dữ liệu có sẵn ~0,22s, 0 USD API.
- **Không khẳng định sạch lỗi:** 3 P1 và 3 P2 ở A.1 sổ việc; mất lịch sau reload vẫn là quyết định sản phẩm. Chưa kiểm AWS thực/tải đồng thời, điện thoại vật lý, DOM đủ15câu, quota runtime, khảo sát/CAC/LTV. Số bám nguồn 11/12 là chấm chuyên gia trên excerpts của mẫu, không phải accuracy toàn hệ thống.
- **Mức kiểm & bẫy máy:** Demo `1536×695`; tab 2 không đè cookie tab 1; khoá sai `/health` vẫn xanh; **RAM:** `< 4 GB` không chạy nặng, tối đa `2` tiến trình lõi.

## 2. Mốc và hướng (bước kế ở `VIEC_DANG_MO.md`)

| Bước | Việc | Trạng thái |
|---|---|---|
| 1–17 | Phase 9–12, Đợt 1–9, AWS `01–05`, Master Spec, Carbon High, Gói Vá A+B, Bộ 3 Đề bài (`01..03`) | **ĐÃ XONG & VÀO `main`**; OAuth, Cloud Vision, GPU VLM, MCP ngoài **ĐÃ ĐÓNG HẲN** |
| **18–20** | Nhịp1–4, 16/16 bước | ĐÃ GỘP, review APPROVED theo hồ sơ CURRENT_HANDOFF |
| **21** | **Đánh giá Codex 01+02 (07/12) & Gói vá 4 lỗi (`QA02-P1-01..03` + `UX05`)** | **ĐÃ VÁ & GỘP `c84c201d` (review Vòng 2 `APPROVED`, `103 passed` + `check_fast` `28 passed`); còn 3 P2 nhẹ; báo cáo/giáo trình để phiên sau** |
| song song | Giáo trình `bai_hoc/giao_trinh/` (đường đọc DUY NHẤT của User) | Đã đồng bộ trọn Nhịp 1..4 (`4D`, `11:41 07/12/2026`) |

Số nhiễu đo: Golden `176` câu (`dev=120`: `fact_cov ±3,70 pp` / `±4 PASS`); 41 câu khó lệch `≤ 3` mục / `≤ 3s` (`run-experiment` §4). Theo dõi quy trình: `session_prompt/SO_CAI_TIEN_CACH_LAM.md`.

## 3. Đang chờ User & ranh giới

- **Đã chốt (`0` câu hỏi sản phẩm tồn đọng):** chủ dự án đã chốt `M-P1-24`, `M-P2-01`, `B-P0-01`, **`Phương án A` Đề bài 02**, **`Phương án B` Deploy AWS `$100` (Đề bài 03)**, **3 quyết định `Phương án 1` Đề bài 01**, và lệnh `"làm đi"` cho lộ trình `1A..4D` — **chỉ dừng hỏi lại trước khi `terraform apply` tạo tài nguyên AWS thật**, xóa nhánh cũ `VIEC_DANG_MO.md` mục `A.2`, hoặc việc đo `> $1,00 USD`.
- **Ngữ cảnh mới 07/12:** Hiếu đã giao đánh giá Codex về QA/Hội đồng KN ĐMST, rồi yêu cầu cập nhật đầy đủ trạng thái. Nội dung BMC/Unit Economics/slide trong báo cáo là phân tích và giả định, **chưa phải quyết định đổi sản phẩm B2C hay lệnh sửa giáo trình**; sửa code không thuộc phiên đánh giá.
- **Gác (không nhắc):** ngày 5/12, quyền/tiền Bedrock, buổi tự test, bảo vệ/trình bày, Codex, giọng nói, 10 quán `v5`/ngoài kho, ngắt dòng PPTX, "có thể đã thay đổi", mất ví/cướp giật. **ĐÓNG HẲN:** thuê GPU ảnh, 5B OAuth, Cloud Vision, MCP Server ngoài. **Chưa mở:** giá phòng cụ thể, SĐT…, vị trí người dùng.

## 4. Quyết định còn hiệu lực — không hỏi lại, không trình lại như lỗi

- **Đích & cách làm (`21–28/11` CHỦ DỰ ÁN XÁC NHẬN):** Đồ án tốt nghiệp — User TỰ demo & giải thích; không dùng "sếp"/"công ty" trong tài liệu. Danh sách dấu phẩy/`...` ⇒ tự nghĩ thêm ý cùng loại & tách rõ ý User ↔ ý thêm; việc đổi thứ người dùng thấy có nhiều cách hiểu ⇒ nhắc lại 2–5 dòng xác nhận trước khi XÂY; đề xuất "Khuyến nghị" phải nêu cách lùi. Nhóm tự giữ luật (luật mới đợi **lần lặp 3**, trừ rào không đảo được); test chạm đường đổi (`check_fast.sh` `< 25s`, cấm `-n auto`); gộp `main` bằng `git merge --squash`. Thước: tỉ lệ đạt mô phỏng + demo lặp (ưu tiên: an toàn > nói chắc sai > ngoài kho > thiếu ý > từ chối nhầm).
- **Model, Tiền & Harness:** dùng `gpt-6-luna` (OpenAI), giữ đường 1 dòng `provider`; không nêu tiền Bedrock với User; `reasoning_effort` giữ `medium`/`low` (không `none`); không đặt trần bóp output; tra web gắn mốc hiện tại; giữ SDK, đo cặp `run-experiment`.
- **Deploy AWS (`18:04 04/12` CHỦ DỰ ÁN XÁC NHẬN — Phương án B, `$100` credit, mục tiêu `12/01/2027`):** (1) Giữ Terraform 3 tầng + vá 5 điểm ở `deploy/` (`Dockerfile` bỏ layer `chown` `497 MB` & tách `uv`, CloudWatch tầng `04` đo đủ `5` nguồn OpenAI + `/health` trước `auth.caddy`, `HUE_LUOT_MOI_NGAY=200`/`1000` + LRU `rate_limit.py`, `auto_stop 23:30` / `auto_start 07:00` + IAM ở tầng `01`, mở `c7i-flex.large`/`m7i-flex.large` ở `variables.tf` & chờ Qdrant `green`); (2) Bền hoá `ConversationStore` + Hồ sơ xuống `SQLite WAL` (`/srv/hue/state/`, cờ `HUE_STATE_DB_PATH`, quy đổi `monotonic` ↔ Unix epoch, JSON thuần, `0700`) và sao lưu `chat_bao_sai`/`chat_feedback` lên S3; giữ `auth.caddy` và `attributionControl: false`.
- **Kho & Ảnh:** giá tương đối; chỉ sửa kho khi mâu thuẫn/thiếu có nguồn + ngày + phiên khác đọc + `cap_nhat_rieng`; giữ Chợ Đông Ba. **KHÔNG bao giờ in ghi công / tác giả / giấy phép ảnh** kể cả `.pptx`/`.docx`; Hỏi ảnh kiểu ChatGPT (`55` tên, bỏ dòng đoán, bỏ thẻ chọn lúc bận); *Lễ Kỳ yên* dùng tạm `k1fycqz6.jpg`.
- **Hỏi đáp & Lịch:** chỉ trả lời từ kho + `"Tham khảo thêm từ web"` (bỏ `"chưa kiểm"`, ẩn khi phủ định); **KHÔNG `[n]` chen trong chữ**; căn đều `>= 641 px`; không nói giá phòng; **KHÔNG lưu/mở lại lịch qua reload**; sửa lịch mức 1 + hoàn tác 1 bước; không chữ nội bộ; giữ **Refactor Mức 2A + PA2**; `B-P0-01` (`16:32 04/12`): khẩn cấp `112/113/114/115` trả ngay `EMERGENCY_ANSWER` `< 1s` (`fixed_outcome="emergency"`), không tìm kho.
- **Giao diện, Xuất tệp & 3 Quyết định Đề bài `01 + 02` (`03–04/12` CHỦ DỰ ÁN XÁC NHẬN):**
  1. **Mẫu 3 & Bản đồ:** mặc định Tối (`#0E1113`/`#F2B84B`) + Sáng (`#FAF8F4`/`#8A5A0B`), `.reading-paper` giữ nền sáng, `Cormorant Garamond` + `Be Vietnam Pro` + `lucide-react`, tile Esri (`World_Topo_Map` / `World_Dark_Gray_*`), `attributionControl: false` (`M-P2-01` không ghi nguồn ảnh hay bản đồ).
  2. **Xuất `.pptx`/`.docx` & Sổ tay:** bỏ `Dựng lại` khi xong; tải `.docx` (`python-docx`, cache JSON `0 USD`, `anh_bai_map.json`, sạch `[n]`/`kc`/ghi công ảnh); giữ `.pptx` **Code thuần bản 2** (`slide_designer_cfg.use_llm: false`, `~0,25s`, `0 USD` cả local & AWS — `Phương án 1`), bỏ `.ics`; bật `HUE_MO_SO_TAY_HO_SO=1` ở `dong_goi.sh` sau khi đã vá `M-P1-19`/`M-P1-20` (`M-P1-24`).
  3. **Dữ liệu & Lịch:** `lang_tu_duc` bậc `"vua"` (chỉ giữ `"nhieu"` cho *Lăng Khải Định, Đồi Vọng Cảnh, Núi Ngự Bình* — `Phương án 1`), 3 nhãn rõ ở `place_comparison.py`; Hỏi lại 3 tầng (`thieu_ngay` `1–5` · `can_bo_sung` · `san_sang` · `dat_cho`); **Thẻ lưu trú** đúng 3 nút (*Tìm giá & đặt phòng*, *Booking.com*, *Xem bản đồ*), bỏ Agoda/Traveloka/`Chép mẫu`.
  4. **Nâng cấp Đề bài `02` (`Phương án A`):** tối ưu kỹ thuật `Hạng #1→#10` dưới nắp máy (tam giác lưu trú `500k–1tr`, `Lazy Session` + `SQLite WAL`, nén `$defs/$ref` + Prompt Cache + `usd_bo`, `SentenceStreamBuffer + CiteFix`, `UUID5 O(1)` + `context_manifest`, `SuaLich`, gọt `settings.yaml < 60` dòng Pha 1, sửa Eval `[11+]`, map mobile `4G`) **VÀ trên UI CHỈ thêm 2 tính năng:** **`F2`** (link nén `#s=...` stateless + QR `.pptx`/`.docx` + nguồn cuối `.docx` + mục *"Nơi ở gợi ý trong lịch"* `0 USD` cuối `#/so-tay` & `.docx`) và **`F5`** (chip 1-chạm đổi buổi mưa có mái che + `Hoàn tác`). Giữ Danh sách Đỏ 10 điều không làm; hoãn giáo trình sang `4D`.
- **Nhóm & Công cụ:** `data/bo_nho_agent/`, Playwright MCP (`8011–8099`), không tạo tệp hooks `.agents`, **KHÔNG ghi `/mnt/c`**, không gọi `agy`; đường dẫn cho Hiếu dạng text thuần `/home/minhhieu/hue_rag/...` (không link markdown, không backtick); luật `e5-small` + 10 đoạn, câu khẩn cấp ngoài phạm vi, repo public giữ sạch `data/`/`*sealed*`/`.env`.

## 5. Bật hệ thống và kiểm

`scripts/bat_he_thong.sh` (Qdrant `:6335` `9.540` điểm, nạp `.env`, uvicorn `:8010`, `SẴN SÀNG`). Kiểm: `guides/RUNBOOK_BAN_GIAO.md` §0–3, `bash scripts/check_fast.sh` (`< 25s`), `bash scripts/mo_ngay.sh kiem`. Python luôn `uv run …`; hook git: `git config core.hooksPath .githooks`.

## 6–7. Nhật ký & Cách giữ trang này

Nhật ký: `session_prompt/CURRENT_HANDOFF.md` & `report_agent/2026-12-05/` (cũ hơn: `report_agent/2026-12-04/TONG_HOP.md` & `session_prompt/archive/`). **Giữ trang này `<= 13.800 B`**, cập nhật mục 4 ngay khi có quyết định mới (giờ `date`).
