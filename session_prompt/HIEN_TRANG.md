# HIỆN TRẠNG hue_rag — trang agent đọc khi mở phiên

Cập nhật: `23:24 03/12/2026` (giờ `date`) — **KẾT PHIÊN `23:24 03/12` SAU THI CÔNG TRỌN GÓI SPEC `7da2b950b60d`, REVIEW 2 VÒNG ĐẠT & GỘP `--squash` VÀO `main` (`820960a7`, CHƯA push `origin/main`):** đã thi công song song 4 luồng (`be-rag`, `be-docx-plan`, `fe-design-system`, `fe-pages`), tích hợp (`integrator`) và kiểm độc lập 2 vòng bởi `reviewer` (`Đạt`, đóng sạch `2 blocker` + `5 major` + `minor`), gộp `--squash` vào `main @ 820960a7` (84 file), đồng bộ `uv sync --offline` (`python-docx 1.2.0`) và dựng `frontend/dist` (`831ms`). Chi phí OpenAI cả ngày `03/12`: **`$0 USD`**. Đã soạn xong đề bài đánh giá toàn diện xuyên đêm cho phiên **`Gemini 4 Carbon (High)`** tại `data/danh_gia_carbon_2026-12-03/DE_BAI_CARBON_HIGH.md` (chủ dự án cho phép Carbon High test thật hệ thống dưới **trần `$2,00–$2,50 USD`**). Sáng mai đẩy `git push origin main`, đọc báo cáo Carbon → vá nếu có `P0/P1` → cập nhật giáo trình 1 lượt.
Bản trước Đợt 8: `git show bffc76e0:session_prompt/HIEN_TRANG.md`. Bản trước gọt 28/11: `git show 646d247:session_prompt/HIEN_TRANG.md`.

**Trang này là gì.** Ảnh chụp "bây giờ" của dự án cho BẤT KỲ coding agent nào vừa mở phiên; **viết lại tại chỗ**, không nối thêm. Thứ tự mở phiên: `session_prompt/START_SESSION.md`; mục lục bộ nhớ riêng tư nhóm: `data/bo_nho_agent/MEMORY.md` (ngoài git). Việc đang mở, ai làm, bước kế, quyết định đang chờ: CHỈ ở `session_prompt/VIEC_DANG_MO.md`. `AGENTS.md`, code và file cấu hình thắng trang này — thấy lệch thì báo để sửa trang.

Từ dùng: **phiên điều phối (A)** = nói chuyện User & giao việc; **B, C, E** = làm việc (E = đo); **D** = giảng & viết giáo trình (`bai_hoc/giao_trinh/`) · **User** = chủ dự án (**Hiếu** khi nói chuyện trực tiếp; file repo ghi "chủ dự án") · **kho** = 269 bài Markdown · **cờ / công tắc** = dòng bật/tắt ở `backend/config/settings.yaml` (nói với User: "tính năng đang mở / tắt") · **Golden** = 176 câu mẫu · **câu kín (`*sealed*`)** = bộ câu agent không được mở · **model đang chạy / model deploy** = **`gpt-6-luna` (OpenAI)** (đã chuyển từ Claude Sonnet 5.5 Bedrock về 25/11) · **đoàn nhẹ** = đoàn có trẻ nhỏ / người lớn tuổi · **bảng điểm / bảng quán / bảng lưu trú** = `data/phase_9/lich_trinh/diem_v17.json` (47 điểm `v16` + 18 quán cà phê kho, loại `Nhà Cũ Bistro` & `Ki-ốt Trà Huế`), `diem_toa_do_v12.json`, `bang_quan_lich_v5.json`, `data/cao_huetripo_homestay_2026-11-30/bang_luu_tru_lich_v8_homestay.json` (`176` cơ sở = `136` khách sạn + `40` homestay) · **`.reading-paper`** = class giữ nền giấy sáng `#FAF8F4` cho Bài viết/Hồ sơ/Sổ tay · **Playwright MCP** = lượt bấm gõ thật trên trình duyệt.

## 1. Hệ thống đang chạy

- **Là gì:** trợ lý hỏi đáp + lập lịch (biểu mẫu có Homestay & câu tự do nối `CanonicalItinerary` kèm Hỏi lại 3 tầng) + bản đồ đa lớp Esri + xuất tài liệu du lịch – văn hoá Huế (`.pptx`, `.docx` `0 USD`), trả lời CHỈ từ kho có nguồn; kho không có thì từ chối, rồi tra web một lần ở mục **"Tham khảo thêm từ web"** (ẩn tự động khi tóm tắt web phủ định). Web: FastAPI (`backend/`) + React 19.3 dựng sẵn (`frontend/dist`, Mẫu 3 Tối ↔ Sáng). Chạy local; **chưa deploy**.
- **Kho & chỉ mục:** **269 bài ⇒ 9.540 đoạn** (`hue_full_corpus_7a2_e5_small_384`), Qdrant `hue_full_corpus_7a2_e5_small_384` (cổng **6335**). Công cụ sửa kho: `ops.de_xuat_sua_kho` → `ops.duyet_sua_kho` → `ingestion.cap_nhat_rieng` (giữ đủ 4 thin CLI shim cũ).
- **Tìm:** vector `e5-small` + BM25 trộn RRF, **10 đoạn** vào ngữ cảnh (+2 đoạn/vế tin nhiều ý; model tìm thêm ≤ 3 lần, 5 vòng công cụ, `MAX_VONG_CONG_CU_TOI_DA = 6`), không rerank.
- **Model viết & tiền (`gpt-6-luna` OpenAI):** `provider: openai` trong `settings.yaml`. Bật bằng `scripts/bat_he_thong.sh` (lưu ý server `:8010` cũ từ `02/12` cần khởi động lại để nạp code mới trên `main`). Tới `29/11`: **~$4,29 USD** + test vá `<= $0,05`; `01/12`: `$0,02074`; `02/12`: Chặng 4 `< $0,05` + Playwright E2E `$0,039408` + test tay `$0,041263`; `03/12`: **`$0 USD`**. Trần OpenAI cho phiên **Carbon High** kiểm tra toàn hệ thống: **`$2,00 – $2,50 USD`**; trần riêng cho **Bộ B niêm phong**: **`$1,00 USD`**.
- **Tính năng (`backend/config/settings.yaml`): 76 MỞ / 9 TẮT** (`lich_trinh_bang_v2` → `diem_v17.json`, `lich_trinh_toa_do` → `diem_toa_do_v12.json`, `75` công tắc `assistant:` + `anh.bat: true`, `cong_cong_cu: linh_hoat`, `ho_so_muc_reasoning: low`, `anh.che_do_tu_choi: mac_dinh`, `slide_designer_cfg` `use_llm: true`/`low`/`30s`, `lap_lich_tu_do: true`). Chi tiết: `guides/RUNBOOK_BAN_GIAO.md` §10.
  - **ĐANG TẮT (9):** `lich_trinh` · `today_line` · `so_vet` (`HUE_SO_VET=true`) · `vong_cuoi_chi_viet` · `khoang_cach_trang_thai` · `bo_toi_de_trong` · `siet_tro_chuyen` · `kiem_du_bang_chung` · `tinh_ve_tham_quan`.
  - **Nhánh giữ:** các nhánh `p26-*`..`p30-*` đã `--squash` vào `main` + 9 nhánh hồ sơ + `stash@{0}` xem ở `VIEC_DANG_MO.md` mục `A.2` (`18` worktree cũ chờ duyệt dọn).
- **Các mốc chính đã vào `main`:**
  - **03/12 tối (`820960a7`, `$0 USD`):** Thi công trọn gói Master Spec `7da2b950b60d` + 2 quyết định bổ sung (Hỏi lại 3 tầng + Esri nền tối gốc & `.reading-paper`) — Mẫu 3 Sáng↔Tối toàn bộ FE, `.docx` `0 USD` (`python-docx` + `anh_bai_map.json` 217 mục sạch `kc`), thẻ lưu trú 3 nút, bỏ `.ics`/`Dựng lại`/`In PDF`/Agoda/Traveloka, bản đồ Esri 3 lớp (`41` điểm + `55` quán + `115` chỗ ở), Hỏi ảnh Drag&Drop + 3 ảnh mẫu, 4 cụm sửa BE (`diem_v17`, `TOOL_LIMIT_TEXT`, phủ định web, `giá vàng`, nối mạch `sua_lich`, `thay_bi_chan` 3 hướng, `ngoai_hue`).
  - **29/11–02/12:** Đợt 9 (`73a69e14`), qua soát AWS 6.2 Sol (`24552ed8`), UI/Bản đồ (`3221956f`), 40 Homestay (`03de6b1e`), `p29`/`p30`, Refactor 2A+PA2 (`9a666c0b`) + Vá Đợt 1–2 (`6119266d`, tag lùi `e24250dd`).
  - **23–29/11:** Đợt 8 (`a766a188`), Đợt 7 (`1e79ea0a`), Đợt 6 (`76f65ff3`), Đợt 5A (`c493cdc1`), `deploy/`, `9.540` đoạn, Khám phá 269/269.
- **Mức kiểm & bẫy máy:**
  - **Kiểm sau vá trên nhánh tích hợp (`349c5cc8`, `0 USD`):** `ruff check` sạch (`0` lỗi); `npm run build` (`812ms` / trên `main @ 820960a7` `831ms`, `DIST_CLEAN`); `pytest` 17 file chạm/contract/UI/deploy guards: **`459 passed, 0 failed`** (`22` lỗi thiết lập do Qdrant `:6335` chặn mạng sandbox); kiểm nhanh trên `main @ 820960a7`: **`116 passed` (`5` file cốt lõi)**; Playwright thật trên `:8019`: `0` lỗi JS, `0` CSP, `0` tràn ngang (`1536×695` & `390×844`).
  - **Chưa chạy trong sandbox (`NOT RUN`):** `22` ca phụ thuộc Qdrant `:6335`, tải tile ảnh Esri online qua internet thật, và test thật `gpt-6-luna` cho Cụm 2–4 (sẽ do phiên **Carbon High** chạy thật trên máy dưới trần `$2,00–$2,50 USD`).
  - Bộ kín `gpt-6-luna` (`ea96e47c`, 25/11): K 7/7, N 27/28, T 8/8, C 4/4, L `NOT RUN`. **Nợ trước deploy:** chạy bù `1` lượt sửa lịch mức 1 + Bộ B niêm phong trên bản đóng băng cuối cùng.
  - **Demo & máy:** `1536×695` · tab 2 xoá lịch tab 1 · restart mất lịch RAM & `#/so-tay` F5 trả 409 · khoá sai `/health` vẫn xanh · **User chỉ thấy bản mới khi khởi động lại `scripts/bat_he_thong.sh`** · **RAM:** `< 4 GB` không chạy nặng, tối đa `2` tiến trình lõi.

## 2. Mốc và hướng (bước kế ở `VIEC_DANG_MO.md`)

| Bước | Việc | Trạng thái |
|---|---|---|
| 1–12 | Phase 9–12, Đợt 1–9, AWS Spec `01–05`, 40 Homestay, Refactor 2A+PA2, Vá Đợt 1–2 | **ĐÃ XONG & `--squash` VÀO `main`**; 5B OAuth, Cloud Vision, GPU VLM, MCP ngoài **ĐÃ ĐÓNG HẲN** |
| 13 | Nghiên cứu & Thi công trọn gói Spec `7da2b950b60d` (Mẫu 3 Sáng↔Tối + 4 cụm + Hỏi lại 3 tầng) | **ĐÃ XONG, REVIEW 2 VÒNG `Đạt` & `--squash` VÀO `main @ 820960a7`** *(chờ `git push origin main` sáng mai)* |
| 14 | **Đánh giá độc lập toàn hệ thống bằng `Gemini 4 Carbon (High)`** (`trần $2,00–$2,50 USD`) | **ĐÃ SOẠN ĐỀ BÀI (`DE_BAI_CARBON_HIGH.md`), CHỜ MỞ PHIÊN CHẠY XUYÊN ĐÊM** |
| 15 | Đối chiếu & vá `P0/P1` từ Carbon → khoá đóng băng → Bộ B niêm phong → Docker `02` → AWS `01 → 05` | Chờ kết quả bước 14 |
| song song | Giáo trình `bai_hoc/giao_trinh/` (đường đọc DUY NHẤT của User) | **`main @ 9a666c0b`** (`41` file + `00_GIAO_TRINH.md` — **chủ dự án chốt 03/12:** đợi sau vòng Carbon High & vá xong rồi cập nhật 1 lượt) |

Số nhiễu đo: Golden `176` câu (`dev=120`: `fact_cov ±3,70 pp` / `±4 PASS`; toàn bộ `1/2/7`); 41 câu khó lệch `≤ 3` mục / `≤ 3s` (`run-experiment` §4). Theo dõi quy trình: `session_prompt/SO_CAI_TIEN_CACH_LAM.md`.

## 3. Đang chờ User & ranh giới

- **Đang chờ User ngay bây giờ:** mở phiên mới bằng `agy --dangerously-skip-permissions` chọn **`Gemini 4 Carbon (High)`**, bật `/swarm` và dán prompt đọc `data/danh_gia_carbon_2026-12-03/DE_BAI_CARBON_HIGH.md` để chạy xuyên đêm; sáng mai đẩy `git push origin main`.
- **Gác tới khi User TỰ mở lại (không nhắc):** tín dụng AWS, ngày 5/12, quyền stream Bedrock, **tiền Bedrock**, buổi tự test, **bảo vệ đồ án / trình bày**, Codex thay Claude, giọng nói, 11 quán thiếu giờ / quán ngoài kho, ngắt dòng PPTX, dòng "có thể đã thay đổi". **ĐÃ ĐÓNG HẲN:** thuê GPU fine-tune ảnh (`27/11`), Đợt 5B Google OAuth (`28/11`), Google Cloud Vision (`28/11`), **MCP Server ngoài** (`29/11`).
- **Chưa hỏi, không tự mở:** giá phòng cụ thể · bổ sung kho loại khác (SĐT…) · vị trí người dùng.

## 4. Quyết định còn hiệu lực — không hỏi lại, không trình lại như lỗi

- **Đích & cách nhìn việc:**
  - **Đồ án tốt nghiệp (`16:41 21/11`):** User TỰ demo trên máy mình & TỰ giải thích cả bức tranh; điểm nằm ở phần trả lời giảng viên; deploy là điểm cộng; không dùng chữ "sếp" / "công ty" trong tài liệu.
  - **Đọc lời User & Nhắc lại cách hiểu (`AGENTS.md` + `23/11` CHỦ DỰ ÁN XÁC NHẬN):** danh sách dấu phẩy/`...` là "nhớ gì nêu đó", tự nghĩ thêm cùng loại và tách rõ ý User ↔ ý thêm. Việc có nhiều cách hiểu làm đổi thứ người dùng thấy ⇒ nhắc lại 2–5 dòng chờ xác nhận trước khi XÂY. User hay chọn "Khuyến nghị" ⇒ đề xuất chịu trách nhiệm & ghi rõ cách lùi.
  - **Tự giữ luật, liều test & kỷ luật `main` (`21–28/11`):** nhóm tự giữ luật (thêm luật mới đợi **lần lặp thứ 3**, trừ rào không đảo được); tính năng đạt tiêu chí thì bật rồi báo. Chỉ test ca hành vi mới + file test CHẠM đường đổi (`Session_Prompt.md` §7–8), cuối đợt đổi cấu hình thật thì quét Qdrant `:6335`. Gộp `main` bắt buộc `git merge --squash` theo mốc (1–2 squash commit).
  - **Thước sản phẩm:** "tỉ lệ đạt trong mô phỏng" + 1 kịch bản demo lặp; ưu tiên lỗi: sai cảnh báo an toàn > nói chắc mà sai > ngoài kho > thiếu ý > từ chối nhầm.
- **Model, Tiền & Harness:**
  - **Model & tiền (`25–28/11` + `03/12`):** local & deploy dùng `gpt-6-luna` (OpenAI); giữ đường chuyển qua 1 dòng `provider`; không nêu tiền Bedrock với User; `reasoning_effort` giữ `medium`/`low` (KHÔNG `none`); không đặt trần đầu ra bóp model; tra web gắn mốc hiện tại (`03/12/2026`). **CHỦ DỰ ÁN XÁC NHẬN (`23:14 03/12`):** phiên **Carbon High** được quyền chạy test thật toàn bộ trợ lý, agent, harness, UI/Playwright với **trần OpenAI `$2,00–$2,50 USD`** (mục tiêu `<= $2,00`).
  - **Harness (`21–29/11`):** KHÔNG viết lại khung SDK; đo cặp theo `run-experiment` trên `gpt-6-luna`.
- **Deploy AWS (CHỈ CHUẨN BỊ — không tạo tài nguyên thật hay chạy `terraform plan`/`apply`):** `CHỦ DỰ ÁN XÁC NHẬN` (`29–30/11/2026`): tài khoản AWS mới gói **`$100` tín dụng** (dự kiến bảo vệ **`12/01/2027`**), thiết kế `docs/superpowers/specs/2026-11-29-deploy-aws-chuan-hoa-01-05.md`; **KHÔNG bật ghi nguồn OpenStreetMap trên 2 bản đồ (`attributionControl: false`)**; `P0-5` mặc định bật 1 mật khẩu chung ở cửa vào.
- **Kho, Ảnh & Sản phẩm/Giao diện:**
  - **Kho:** giá tương đối; chỉ sửa chỗ tự mâu thuẫn/thiếu khi có nguồn đáng tin + ngày + phiên khác đọc diff + `cap_nhat_rieng`; giữ Chợ Đông Ba; bài MỚI chờ đọc nháp trước.
  - **Ảnh (`14–28/11` & `01/12`):** **KHÔNG bao giờ in chữ ghi công / tác giả / giấy phép ảnh** ở bất cứ đâu kể cả `.pptx`/`.docx`; Hỏi bằng ảnh đi thẳng kiểu ChatGPT/Gemini web (`55` tên, bỏ dòng đoán, bỏ `Hỏi lại với`, bỏ thẻ chọn tên lúc bận); *Lễ Kỳ yên* dùng tạm `k1fycqz6.jpg`.
  - **Hỏi đáp & Hiển thị:** chỉ trả lời từ kho (ngoài kho từ chối cố định + tra web một lần `"Tham khảo thêm từ web"`, bỏ `"chưa kiểm"`, ẩn khi tóm tắt web phủ định; câu nhiều ý trả phần kho có và nói phần thiếu); **KHÔNG `[n]` chen trong chữ**; căn đều `>= 641 px`; không nói giá phòng; **KHÔNG lưu/mở lại lịch qua reload**; sửa lịch mức 1 + hoàn tác 1 bước; giữ giao diện không chữ nội bộ; giữ **Refactor Mức 2A + PA2** (`150–400` dòng/file).
  - **CHỦ DỰ ÁN XÁC NHẬN (`03/12/2026`, Master Spec `7da2b950b60d` + bổ sung tối `03/12`):**
    1. **Xuất tệp & Sổ tay / Hồ sơ:** bỏ `Dựng lại` khi thành công; thay `In / Lưu PDF` bằng tải **Word (`.docx`)** (`python-docx`, cache JSON `0 USD`, bảng `anh_bai_map.json` 217 mục sạch `kc`, sạch `[n]`, 0 ghi công ảnh); Lên kế hoạch giữ `.pptx`, bỏ `.ics`.
    2. **Thẻ lưu trú (`176` cơ sở):** bỏ Agoda, Traveloka và `Chép mẫu hỏi phòng`; giữ đúng **3 nút**: *Tìm giá & đặt phòng* (Google) · *Booking.com* (sạch tiền tố `"Khách sạn "`) · *Xem bản đồ* (Google Maps).
    3. **Giao diện Mẫu 3 Sáng↔Tối & Bản đồ Esri nền tối:** mặc định Tối (`#0E1113`/Vàng `#F2B84B`) + nút chuyển Sáng (`#FAF8F4`/Vàng Đồng `#8A5A0B`) lưu `localStorage`; class `.reading-paper` giữ nền giấy sáng `#FAF8F4` cho Bài viết chi tiết, Hồ sơ theo chủ đề và Sổ tay trên cả 2 chế độ; `Cormorant Garamond` + `Be Vietnam Pro` + `lucide-react`; `<ViewTransition>` + CSS Scroll-Driven sạch CSP; tile Esri (`World_Topo_Map` cho Sáng, `World_Dark_Gray_Base` + `World_Dark_Gray_Reference` cho Tối).
    4. **Mô hình Hỏi lại 3 tầng:** Tầng 1a `thieu_ngay` (`1–5` ngày) · Tầng 1b `can_bo_sung` (đoàn đặc thù thiếu thành phần/thể lực → thẻ chọn nhanh + nút *Xếp nhanh ngay*) · Tầng 2 `san_sang` + chip tinh chỉnh `0 USD` ngay dưới lịch · Tầng 3 `dat_cho` nói thật 1 câu + gợi ý ngay `3–5` cơ sở thật kèm chip lọc tại chỗ `0 USD`.
    5. **4 nâng cấp UX `0 USD`:** Bản đồ đa lớp (`41` điểm + `55` quán + `115` chỗ ở, `0` trùng) + `tachGhim` + đồng bộ 2 chiều Lịch↔Bản đồ · Hỏi ảnh 1-chạm (Drag&Drop + chip + `3` ảnh mẫu + *Thử lại*) · Bài viết/Thời kỳ → Điểm gần `< 15 phút` → Bản đồ · Chip gợi ý hỏi tiếp `0 USD`.
    6. **Giáo trình (`22:56 03/12` CHỦ DỰ ÁN XÁC NHẬN):** hoãn cập nhật `bai_hoc/giao_trinh/` sang sau phiên Carbon High (và vá nếu có) để cập nhật 1 lượt.
- **Nhóm, Giáo trình & Công cụ:**
  - `agy` CLI + `/swarm`, `data/bo_nho_agent/`, Playwright MCP (`8011–8099`), **KHÔNG `.agents/hooks.json`**, **KHÔNG ghi `/mnt/c`**, không gọi `agy`.
  - Đưa đường dẫn cho Hiếu: đường dẫn tuyệt đối Linux **text thuần** `/home/minhhieu/hue_rag/...` (không `[...](file://...)`, không backtick).
  - Luật nền bất biến: `e5-small` + 10 đoạn, câu khẩn cấp ngoài phạm vi, việc deterministic do code làm, `date` cho giờ trong file, repo public không lộ `data/`/`*sealed*`/`.env`/dự án khác.

## 5. Bật hệ thống và kiểm

`scripts/bat_he_thong.sh` (Qdrant `:6335` `9.540` điểm, nạp `.env`, uvicorn `:8010`, `SẴN SÀNG`). Kiểm: `guides/RUNBOOK_BAN_GIAO.md` §0–3. Python luôn `uv run …`; hook git: `git config core.hooksPath .githooks`.

## 6–7. Nhật ký & Cách giữ trang này

Nhật ký trong ngày: `session_prompt/CURRENT_HANDOFF.md` & `report_agent/2026-12-03/TONG_HOP.md` (cũ hơn: `report_agent/2026-12-02/` & `session_prompt/archive/`). Giữ trang này `< 24.000 B`, cập nhật mục 4 ngay khi có quyết định mới (có giờ `date`).
