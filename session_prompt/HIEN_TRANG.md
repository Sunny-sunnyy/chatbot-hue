# HIỆN TRẠNG hue_rag — trang agent đọc khi mở phiên

Cập nhật: `17:46 03/12/2026` (giờ `date`) — **KẾT PHIÊN `17:46 03/12` SAU NGHIÊN CỨU UI/UX, DUYỆT MẪU 3 SÁNG↔TỐI & CHỐT MASTER SPEC (`main @ bd5b51b1`, sha Spec `7da2b950b60d`):** chủ dự án đã chốt trọn **5 quyết định sản phẩm & giao diện** (Hướng 1 đồng bộ theo Mẫu 3 Điện ảnh Cố Đô Đêm + nút chuyển Sáng↔Tối, xuất `.docx` cho Sổ tay/Hồ sơ & bỏ `Dựng lại`/`In PDF`/`.ics`, thẻ lưu trú 3 nút, mở lại hỏi lại khi thiếu thông tin, 4 nâng cấp UX `0 USD`), dựa trên kiểm toán toàn hệ thống + rà Phần 6–7 + `3` bản mẫu HTML tương tác tại `data/thiet_ke_ui_2026-12-03/mau_html/`. Chi phí phiên `03/12`: **`$0 USD`**. Đang giữ nguyên server `:8010` và Qdrant `:6335` (đã tắt cổng xem mẫu `:8015`); đầu phiên sau bật `/swarm` thi công thẳng theo Spec `7da2b950b60d`.
Bản trước Đợt 8: `git show bffc76e0:session_prompt/HIEN_TRANG.md`. Bản trước gọt 28/11: `git show 646d247:session_prompt/HIEN_TRANG.md`.

**Trang này là gì.** Ảnh chụp "bây giờ" của dự án cho BẤT KỲ coding agent nào vừa mở phiên; **viết lại tại chỗ**, không nối thêm. Thứ tự mở phiên: `session_prompt/START_SESSION.md`; mục lục bộ nhớ riêng tư nhóm: `data/bo_nho_agent/MEMORY.md` (ngoài git). Việc đang mở, ai làm, bước kế, quyết định đang chờ: CHỈ ở `session_prompt/VIEC_DANG_MO.md`. `AGENTS.md`, code và file cấu hình thắng trang này — thấy lệch thì báo để sửa trang.

Từ dùng: **phiên điều phối (A)** = nói chuyện User & giao việc; **B, C, E** = làm việc (E = đo); **D** = giảng & viết giáo trình (`bai_hoc/giao_trinh/`) · **User** = chủ dự án (**Hiếu** khi nói chuyện trực tiếp; file repo ghi "chủ dự án") · **kho** = 269 bài Markdown · **cờ / công tắc** = dòng bật/tắt ở `backend/config/settings.yaml` (nói với User: "tính năng đang mở / tắt") · **Golden** = 176 câu mẫu · **câu kín (`*sealed*`)** = bộ câu agent không được mở · **model đang chạy / model deploy** = **`gpt-6-luna` (OpenAI)** (đã chuyển từ Claude Sonnet 5.5 Bedrock về 25/11) · **đoàn nhẹ** = đoàn có trẻ nhỏ / người lớn tuổi · **bảng điểm / bảng quán / bảng lưu trú** = `data/phase_9/lich_trinh/diem_v16.json`, `bang_quan_lich_v5.json`, `data/cao_huetripo_homestay_2026-11-30/bang_luu_tru_lich_v8_homestay.json` (`176` cơ sở = `136` khách sạn cũ + `40` homestay) · **Playwright MCP** = lượt bấm gõ thật trên trình duyệt.

## 1. Hệ thống đang chạy

- **Là gì:** trợ lý hỏi đáp + lập lịch (biểu mẫu & câu tự do nối `CanonicalItinerary`) + xuất tài liệu du lịch – văn hoá Huế (đồ án tốt nghiệp của chủ dự án), trả lời CHỈ từ kho có nguồn; kho không có thì từ chối, rồi tra web một lần ở mục **"Tham khảo thêm từ web"** (đã bỏ chữ `"chưa kiểm"` khỏi giao diện ở Đợt 9). Web: FastAPI (`backend/`) + React dựng sẵn (`frontend/dist`). Chạy local; **chưa deploy**.
- **Kho & chỉ mục:** **269 bài ⇒ 9.540 đoạn** (`hue_full_corpus_7a2_e5_small_384.json`), Qdrant `hue_full_corpus_7a2_e5_small_384` (cổng **6335**). Công cụ sửa kho: `ops.de_xuat_sua_kho` (`propose_corpus_edit`) → `ops.duyet_sua_kho` (`approve_corpus_edit`) → `ingestion.cap_nhat_rieng` (`incremental_update`) — vẫn giữ đủ 4 thin CLI shim cũ.
- **Tìm:** vector `e5-small` + BM25 trộn RRF, **10 đoạn** vào ngữ cảnh (+2 đoạn/vế tin nhiều ý; model tìm thêm ≤ 3 lần, 5 vòng công cụ, `MAX_VONG_CONG_CU_TOI_DA = 6`), không rerank.
- **Model viết & tiền (`gpt-6-luna` OpenAI):** `provider: openai` trong `settings.yaml`. Bật bằng `scripts/bat_he_thong.sh`. Tới `29/11`: **~$4,29 USD** + test vá `<= $0,05`; `01/12`: `$0,02074`; `02/12`: Chặng 4 `< $0,05` + Playwright E2E `$0,039408` + test tay `$0,041263` (`39` chat, `3` sổ tay, `3` slide, `0` `Traceback`); `03/12`: **`$0 USD`** (chỉ nghiên cứu & dựng 3 mẫu HTML). Trần OpenAI hiện tại: **`$1,00 USD`**.
- **Tính năng (`backend/config/settings.yaml`): 76 MỞ / 9 TẮT** (`75` công tắc `assistant:` + `anh.bat: true`, cộng `cong_cong_cu: linh_hoat` + `ho_so_muc_reasoning: low` + `anh.che_do_tu_choi: mac_dinh` `A0` + `slide_designer_cfg` `use_llm: true`/`low`/`30s` local, `dong_goi.sh` ép `use_llm: false`; `lap_lich_tu_do: true`). Chi tiết: `guides/RUNBOOK_BAN_GIAO.md` §10.
  - **ĐANG TẮT (9):** `lich_trinh` · `today_line` · `so_vet` (`HUE_SO_VET=true`) · `vong_cuoi_chi_viet` · `khoang_cach_trang_thai` · `bo_toi_de_trong` · `siet_tro_chuyen` · `kiem_du_bang_chung` · `tinh_ve_tham_quan`.
  - **Nhánh giữ:** các nhánh `p26-*`..`p30-*` đã `--squash` vào `main` + 9 nhánh hồ sơ + `stash@{0}` xem ở `VIEC_DANG_MO.md` mục `A.2`.
- **Các mốc chính đã vào `main`:**
  - **29/11 Đợt 8 (`a766a188` + giáo trình `c82f5b1c`, `~$1,492`):** `8.0`, GIỮ `8.1a`, `8.1b`, `8.2`, BỎ `8.1c`/`8.3`, Cổng `8.4` (`35/41` máy / `36/41` tay).
  - **28/11 Đợt 7 (`1e79ea0a`), Đợt 6 (`76f65ff3`), Đợt 5A (`c493cdc1`), 23–27/11 (`deploy/`, `9.540` đoạn, Khám phá 269/269):** đã ổn định trên `main`.
  - **29/11–02/12:** Đợt 9 (`73a69e14`), qua soát AWS 6.2 Sol (`24552ed8`), UI/Bản đồ (`3221956f`), 40 Homestay (`03de6b1e`), `p29`/`p30`, Refactor 2A+PA2 (`9a666c0b`) + Vá Đợt 1–2 (`6119266d`, tag lùi `e24250dd`).
- **Mức kiểm & bẫy máy:**
  - **Kiểm toàn bộ Đợt 8 trên `54d479e4` (`0 USD`):** `111/116` file `test_*.py` gồm Qdrant `:6335`: `2,498` ca duy nhất PASS, `0` failed (`2` deselected cần `OPENAI_API_KEY`) + `test_static_ui.py` `5 passed` trên `a766a188`.
  - Bộ kín `gpt-6-luna` (`ea96e47c`, 25/11): K 7/7, N 27/28, T 8/8, C 4/4, L `NOT RUN`. **Nợ trước deploy:** chạy bù `1` lượt sửa lịch mức 1 + bộ kín trên bản đóng băng cuối cùng sau khi thi công Spec `03/12`.
  - **Demo & máy:** `1536×695` · tab 2 xoá lịch tab 1 · restart mất lịch RAM & `#/so-tay` F5 trả 409 · khoá sai `/health` vẫn xanh · **User chỉ thấy bản mới khi chạy `scripts/bat_he_thong.sh`** · **RAM:** `< 4 GB` không chạy nặng, tối đa `2` tiến trình lõi · **Hiện tại (`17:46 03/12`):** Qdrant `:6335` + server `:8010` vẫn giữ nguyên từ buổi test `02/12` (log sao lưu ở `data/test_tay_2026-12-02/`); cổng preview mẫu `:8015` đã tắt.

## 2. Mốc và hướng (bước kế ở `VIEC_DANG_MO.md`)

| Bước | Việc | Trạng thái |
|---|---|---|
| 1–7 | Phase 9–12, Đợt 1–9 (đến `73a69e14` qua soát 6.2 Sol) | **ĐÃ XONG & `--squash` VÀO `main`**; 5B OAuth, Cloud Vision, GPU VLM, MCP ngoài **ĐÃ ĐÓNG HẲN** |
| 8 | Deploy AWS (EC2 24/7 `01 → 05`, điểm cộng) | **ĐÃ QUA 2 VÒNG SOÁT 6.2 SOL & VÁ SẠCH `P0/P1` (`24552ed8`)** (chưa apply AWS; đợi thi công Spec `03/12` → Carbon → Bộ B → Docker `02` → AWS `01 → 05`) |
| 9–12 | UI/Bản đồ, 40 Homestay, `p29`/`p30`, Refactor 2A+PA2 + Vá Đợt 1–2 (`6119266d`, tag lùi `e24250dd`) | **ĐÃ XONG & ĐẨY GITHUB** |
| 13 | **Test tay `02/12` & Nghiên cứu UI + Chốt Spec `03/12`** | **ĐÃ CHỐT MASTER SPEC (`docs/superpowers/specs/2026-12-03-nang-cap-ui-mau-3-va-4-cum-hau-test-tay.md`, sha `7da2b950b60d`)** — chờ đầu phiên sau bật `/swarm` thi công |
| song song | Giáo trình `bai_hoc/giao_trinh/` (đường đọc DUY NHẤT của User) | **`main @ 9a666c0b`** (`41` file + `00_GIAO_TRINH.md`, cập nhật tiếp sau khi thi công Spec `03/12`) |

Số nhiễu đo: Golden `176` câu (`dev=120`: `fact_cov ±3,70 pp` / `±4 PASS`; toàn bộ `1/2/7`); 41 câu khó lệch `≤ 3` mục / `≤ 3s` (`run-experiment` §4). Theo dõi quy trình: `session_prompt/SO_CAI_TIEN_CACH_LAM.md`.

## 3. Đang chờ User & ranh giới

- **Đã chốt xong hết phần thiết kế (`17:46 03/12/2026`):** `5/5` quyết định sản phẩm & giao diện Mẫu 3 Sáng↔Tối trong Master Spec `docs/superpowers/specs/2026-12-03-nang-cap-ui-mau-3-va-4-cum-hau-test-tay.md` (`sha: 7da2b950b60d`), kèm 3 báo cáo nghiên cứu và 3 bản mẫu HTML tại `data/thiet_ke_ui_2026-12-03/`.
- **Lộ trình chờ mở phiên sau (`VIEC_DANG_MO.md` mục `A.1`):**
  1. Nhắc chủ dự án gõ `/swarm` để thi công song song trọn gói Spec `7da2b950b60d` (`be-rag`, `be-docx-plan`, `fe-design-system`, `fe-pages`, `reviewer`, `d`).
  2. Gộp vào `main` → soạn gói đầy đủ mở phiên **Carbon** đánh giá độc lập toàn hệ thống → đối chiếu & vá nếu cần → khoá bản đóng băng → ước tính phí & chấm **Bộ B niêm phong** (`35` ca / `60` lượt, trần `$1,00 USD`) → Docker `02` → AWS `01 → 05` → duyệt dọn `18` worktree và nhánh cũ.
- **Gác tới khi User TỰ mở lại (không nhắc):** tín dụng AWS, ngày 5/12, quyền stream Bedrock, **tiền Bedrock**, buổi tự test, **bảo vệ đồ án / trình bày**, Codex thay Claude, giọng nói, 11 quán thiếu giờ / quán ngoài kho, ngắt dòng PPTX, dòng "có thể đã thay đổi". **ĐÃ ĐÓNG HẲN:** thuê GPU fine-tune ảnh (`27/11`), Đợt 5B Google OAuth (`28/11`), Google Cloud Vision (`28/11`), **MCP Server ngoài** (`29/11`).
- **Chưa hỏi, không tự mở:** giá phòng cụ thể · bổ sung kho loại khác (SĐT…) · vị trí người dùng.

## 4. Quyết định còn hiệu lực — không hỏi lại, không trình lại như lỗi

- **Đích & cách nhìn việc:**
  - **Đồ án tốt nghiệp (`16:41 21/11`):** User TỰ demo trên máy mình & TỰ giải thích cả bức tranh; điểm nằm ở phần trả lời giảng viên; deploy là điểm cộng; không dùng chữ "sếp" / "công ty" trong tài liệu.
  - **Đọc lời User & Nhắc lại cách hiểu (`AGENTS.md` + `23/11` CHỦ DỰ ÁN XÁC NHẬN):** danh sách dấu phẩy/`...` là "nhớ gì nêu đó", tự nghĩ thêm cùng loại và tách rõ ý User ↔ ý thêm. Việc có nhiều cách hiểu làm đổi thứ người dùng thấy ⇒ nhắc lại 2–5 dòng chờ xác nhận trước khi XÂY. User hay chọn "Khuyến nghị" ⇒ đề xuất chịu trách nhiệm & ghi rõ cách lùi.
  - **Tự giữ luật, liều test & kỷ luật `main` (`21–28/11`):** nhóm tự giữ luật (thêm luật mới đợi **lần lặp thứ 3**, trừ rào không đảo được); tính năng đạt tiêu chí thì bật rồi báo. Chỉ test ca hành vi mới + file test CHẠM đường đổi (`Session_Prompt.md` §7–8), cuối đợt đổi cấu hình thật thì quét Qdrant `:6335`. Gộp `main` bắt buộc `git merge --squash` theo mốc (1–2 squash commit).
  - **Thước sản phẩm:** "tỉ lệ đạt trong mô phỏng" + 1 kịch bản demo lặp; ưu tiên lỗi: sai cảnh báo an toàn > nói chắc mà sai > ngoài kho > thiếu ý > từ chối nhầm.
- **Model, Tiền & Harness:**
  - **Model & tiền (`25–28/11`):** local & deploy dùng `gpt-6-luna` (OpenAI); giữ đường chuyển qua 1 dòng `provider`; không nêu tiền Bedrock với User; **CHỦ DỰ ÁN XÁC NHẬN (`18:15 28/11`):** chất lượng & ổn định trước; `reasoning_effort` giữ `medium`/`low` (KHÔNG `none`); không đặt trần đầu ra bóp model; tra web gắn mốc hiện tại & đúng dòng `gpt-6-luna`/`GPT-6`.
  - **Harness (`21–29/11`):** KHÔNG viết lại khung SDK; đo cặp theo `run-experiment` trên `gpt-6-luna`.
- **Deploy AWS (CHỈ CHUẨN BỊ — không tạo tài nguyên thật hay chạy `terraform plan`/`apply`):** `CHỦ DỰ ÁN XÁC NHẬN` (`29–30/11/2026`): tài khoản AWS mới gói trả phí **`$100` tín dụng** (dự kiến bảo vệ **`12/01/2027`**), thiết kế `docs/superpowers/specs/2026-11-29-deploy-aws-chuan-hoa-01-05.md` (`t3a.medium`/`t3a.large` + Qdrant 24/7 + ECR + SSM + S3 + CloudWatch + SNS/Budgets, chia `01 → 05`); **KHÔNG bật ghi nguồn OpenStreetMap trên 2 bản đồ (`attributionControl: false`)**; `P0-5` mặc định bật 1 mật khẩu chung ở cửa vào (lưu ngoài thư mục nâng cấp) + hướng dẫn gỡ nhanh sát ngày demo.
- **Kho, Ảnh & Sản phẩm/Giao diện:**
  - **Kho:** giá tương đối; chỉ sửa chỗ tự mâu thuẫn/thiếu khi có nguồn đáng tin + ngày + phiên khác đọc diff + `cap_nhat_rieng`; giữ Chợ Đông Ba; bài MỚI chờ đọc nháp trước.
  - **Ảnh (`14–28/11` & `01/12`):** **KHÔNG bao giờ in chữ ghi công / tác giả / giấy phép ảnh** ở bất cứ đâu kể cả `.pptx`/`.docx`; Hỏi bằng ảnh đi thẳng kiểu ChatGPT/Gemini web (55 tên, bỏ dòng đoán, bỏ `Hỏi lại với`, bỏ thẻ chọn tên lúc bận); *Lễ Kỳ yên* dùng tạm `k1fycqz6.jpg`.
  - **Hỏi đáp & Hiển thị:** chỉ trả lời từ kho (ngoài kho từ chối cố định + tra web một lần `"Tham khảo thêm từ web"`, bỏ `"chưa kiểm"`; câu nhiều ý trả phần kho có và nói phần thiếu); **KHÔNG `[n]` chen trong chữ**; căn đều `>= 641 px`; không nói giá phòng; **KHÔNG lưu/mở lại lịch qua reload**; sửa lịch mức 1 + hoàn tác 1 bước; giữ giao diện không chữ nội bộ (`"có thể sai"`, `"đồ án"`, `"kho"`, `"code"`...); tin cậy đề bài GPT 6.2 Sol viết đầy đủ; giữ **Refactor Mức 2A + PA2** (`150–400` dòng/file).
  - **CHỦ DỰ ÁN XÁC NHẬN (`03/12/2026`, Master Spec `7da2b950b60d`):**
    1. **Xuất tệp & Sổ tay / Hồ sơ:** bỏ nút `Dựng lại` khi thành công ở cả Sổ tay & Hồ sơ (chỉ giữ *Cập nhật theo lịch mới* / *Thử lại*); thay `In / Lưu PDF` bằng tải **Word (`.docx`)** dựng từ server (`python-docx`, `0 USD` nhờ cache JSON song song, sạch `[n]`, không ghi công ảnh); Lên kế hoạch giữ `.pptx`, bỏ `.ics`.
    2. **Thẻ lưu trú (`176` cơ sở):** bỏ Agoda, Traveloka và `Chép mẫu hỏi phòng`; giữ đúng **3 nút**: *Tìm giá & đặt phòng* (Google) · *Booking.com* (làm sạch tiền tố `"Khách sạn"`) · *Xem bản đồ* (Google Maps).
    3. **Giao diện Mẫu 3 Sáng↔Tối (Hướng 1):** đại tu đồng bộ toàn hệ thống theo Mẫu 3 (Cố Đô Đêm `#0E1113`/Vàng `#F2B84B` mặc định + nút chuyển **Sáng↔Tối** `localStorage` sang Cố Đô Ban Ngày `#FAF8F4`/Vàng Đồng `#8A5A0B`, đọc bài/Sổ tay giấy sáng; `Cormorant Garamond` + `Be Vietnam Pro`; `lucide-react`; CSS Scroll-Driven + `<ViewTransition>` React 19.3 sạch CSP; bỏ `data:image/svg+xml` CSS; đổi tile sang Esri không dùng Carto).
    4. **Mở lại hỏi lại khi thiếu thông tin (Phương án A):** lập lịch tự do hiện thẻ chọn nhanh bổ sung (có nút *Xếp nhanh ngay*); câu nhờ đặt phòng nói thật không đặt thay + gợi ý ngay `3–5` cơ sở thật kèm 3 nút và hỏi lọc nhẹ.
    5. **4 nâng cấp UX `0 USD` (Phương án A):** Bản đồ đa lớp (`45` điểm + `41` quán kho + ghi rõ `115` chỗ ở có vị trí) + `tachGhim` + đồng bộ 2 chiều Lịch↔Bản đồ · Hỏi ảnh 1-chạm (Drag&Drop + chip hỏi + `3` ảnh mẫu + *Thử lại* khi lỗi) · Liên hoàn Bài viết/Thời kỳ → Điểm gần `< 15 phút` → Bản đồ · Chip gợi ý hỏi tiếp theo nguồn trích (`0 USD`).
- **Nhóm, Giáo trình & Công cụ:**
  - `agy` CLI + `/swarm`, `data/bo_nho_agent/`, Playwright MCP (`8011–8099`), **KHÔNG `.agents/hooks.json`**, **KHÔNG ghi `/mnt/c`**, không gọi `agy`.
  - Đưa đường dẫn cho Hiếu: đường dẫn tuyệt đối Linux **text thuần** `/home/minhhieu/hue_rag/...` (không `[...](file://...)`, không backtick).
  - Luật nền bất biến: `e5-small` + 10 đoạn, câu khẩn cấp ngoài phạm vi, việc deterministic do code làm, `date` cho giờ trong file, repo public không lộ `data/`/`*sealed*`/`.env`/dự án khác.

## 5. Bật hệ thống và kiểm

`scripts/bat_he_thong.sh` (Qdrant `:6335` `9.540` điểm, nạp `.env`, uvicorn `:8010`, `SẴN SÀNG`). Kiểm: `guides/RUNBOOK_BAN_GIAO.md` §0–3. Python luôn `uv run …` trong `backend/`; hook git: `git config core.hooksPath .githooks`.

## 6–7. Nhật ký & Cách giữ trang này

Nhật ký trong ngày: `session_prompt/CURRENT_HANDOFF.md` & `report_agent/2026-12-03/TONG_HOP.md` (cũ hơn: `report_agent/2026-12-02/` & `session_prompt/archive/`). Giữ trang này `< 24.000 B`, cập nhật mục 4 ngay khi có quyết định mới (có giờ `date`).
