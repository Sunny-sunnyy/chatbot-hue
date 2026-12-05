# HIỆN TRẠNG hue_rag — trang agent đọc khi mở phiên

Cập nhật: `21:42 05/12/2026` (giờ `date`) — **CHẠY TIẾP SỨC PHIÊN ĐƠN GÓI PRO (`16` BƯỚC CON `1A..4D` — XONG NHỊP 1 `cd6612b6` + NHỊP 2 `2A..2E`, KẾ = `3A`):**
- **Code trên `origin/main` (Nhịp 1 `cd6612b6` + Nhịp 2 `2E` `APPROVED`):** Đã gộp `--squash` trọn bộ Nhịp 2 (`2A @ 52fdc822` + `2B @ c252b6d5` + `2C @ c81a9a69`, `v_review_nhip2.md` `APPROVED` Vòng 2): vá tam giác lưu trú `500k–1tr`, nén 9 tool `8.279t → 5.349t` + Prompt Cache, `SentenceStreamBuffer + CiteFix`, `UUID5 O(1)` + `context_manifest.yaml` + Haversine, `ly_do_ngan` + neo quán ăn + `parallel_tool_calls=True`, `settings.yaml` `47` dòng (`preset: v1`), sửa Eval `[11+]`, `ci_tier1.yml`, `handover_criteria.py`, kéo 1 ngón `TrangBanDo` + xoắn ốc vàng + `React.lazy`. Đo live `:8023` (`$0,0048 USD`): `500k–1tr` `5` thẻ `0` từ chối `0` web, `TTFT p50=2,63s`, `total p50=3,79s`.
- **Lộ trình 4 Nhịp (`report_agent/2026-12-05/LO_TRINH_4_NHIP_CHIA_NHO.md`):** Phiên mới mở bằng `START_SESSION.md` (vai A) tự làm nối từ **`[KẾ TIẾP]` = `3A`** (nhánh p35-nhip3-f2-sotay sẽ tạo trong `/tmp/hr_3a`).
Bản trước Đợt 8: `git show bffc76e0:session_prompt/HIEN_TRANG.md`. Bản trước gọt 05/12: `git show 336bca04:session_prompt/HIEN_TRANG.md`.

**Trang này là gì.** Ảnh chụp "bây giờ" của dự án cho mọi coding agent vừa mở phiên; **viết lại tại chỗ**, không nối thêm. Mở phiên: `session_prompt/START_SESSION.md`; bộ nhớ nhóm: `data/bo_nho_agent/MEMORY.md` (ngoài git). Việc đang mở & bước kế: `session_prompt/VIEC_DANG_MO.md`. `AGENTS.md`, code và cấu hình thắng trang này.

Từ dùng: **A** = điều phối & nói chuyện User · **B, C, E** = thực thi (E = đo) · **D** = giảng & viết giáo trình (`bai_hoc/giao_trinh/`) · **User** = chủ dự án (**Hiếu** khi nói trực tiếp) · **kho** = 269 bài Markdown · **cờ / công tắc** = dòng ở `backend/config/settings.yaml` · **Golden** = 176 câu mẫu · **câu kín (`*sealed*`)** = bộ câu cấm mở · **model** = **`gpt-6-luna` (OpenAI)** · **đoàn nhẹ** = có trẻ nhỏ / người lớn tuổi · **bảng dữ liệu** = `data/phase_9/lich_trinh/diem_v17.json` (`65` = `43` điểm + `22` quán `la_quan: true`), `diem_toa_do_v12.json` (`63`), `bang_quan_lich_v5.json` (`467` dòng, `41` quán), `data/cao_huetripo_homestay_2026-11-30/bang_luu_tru_lich_v8_homestay.json` (`176` = `136` khách sạn + `40` homestay, `166/176` có toạ độ) · **`.reading-paper`** = giữ nền giấy sáng `#FAF8F4` cho Bài viết/Hồ sơ/Sổ tay.

## 1. Hệ thống đang chạy

- **Là gì:** trợ lý hỏi đáp + lập lịch (biểu mẫu Homestay & câu tự do nối `CanonicalItinerary` kèm Hỏi lại 3 tầng) + bản đồ đa lớp Esri + xuất `.pptx`, `.docx` (`0 USD`), trả lời CHỈ từ kho có nguồn; ngoài kho từ chối cố định rồi tra web 1 lần *"Tham khảo thêm từ web"* (ẩn khi web phủ định). Web: FastAPI (`backend/`) + React 19.3 dựng sẵn (`frontend/dist`, Mẫu 3 Tối ↔ Sáng). Chạy local; **chưa deploy**.
- **Kho & chỉ mục:** **269 bài ⇒ 9.540 đoạn** (`hue_full_corpus_7a2_e5_small_384`), Qdrant cổng **6335**. Công cụ sửa kho: `ops.de_xuat_sua_kho` → `ops.duyet_sua_kho` → `ingestion.cap_nhat_rieng`.
- **Tìm & Model (`gpt-6-luna` OpenAI):** `dense_bm25_rrf` (`e5-small` Top-30 + BM25 RRF `k=60`), **10 đoạn** vào ngữ cảnh (`MAX_VONG_CONG_CU_TOI_DA = 6`), không rerank; `provider: openai`. Bật bằng `scripts/bat_he_thong.sh` (`:8010` hiện tắt; Qdrant `:6335` `9.540` điểm giữ nguyên). Chi phí `04/12`: `$0,3292 USD` chính thức (E2E Đề bài 01 `$0,1855 USD`, `TTFT` `p50=2,86s`, prompt cache `76,09%`); Nhịp 1 `05/12`: `$0,00 USD`.
- **Tính năng (`backend/config/settings.yaml`):** `slide_designer_cfg.use_llm: false` (Code thuần bản 2 `~0,25s`, `0 USD` cho cả local & AWS), `cong_cong_cu: linh_hoat`, `ho_so_muc_reasoning: low`, `lap_lich_tu_do: true`, `ban_do_lich: true`. Đang tắt ở `assistant:`: `lich_trinh`, `today_line`, `so_vet` (`HUE_SO_VET=true`), `vong_cuoi_chi_viet`, `khoang_cach_trang_thai`, `bo_toi_de_trong`, `siet_tro_chuyen`, `kiem_du_bang_chung`, `tinh_ve_tham_quan`. Nhánh giữ: `VIEC_DANG_MO.md` mục `A.2`.
- **Mốc đã vào `main`:**
  - **05/12 trưa (`1D`, Nhịp 1):** Gộp `--squash` `3` nhánh (`fe-ui @ ba289205`, `sec-api @ fabfba0e`, `llm-data @ b171ba91`) + vá `chat.py` & `5` test; `npm run build` `781 ms`, `ruff` 0 lỗi, `scripts/check_fast.sh` `13.29s`, `129` file `pytest` offline + `.env`, smoke `:8022` `5/5 PASS`.
  - **04/12 tối (`059438e6`, nền `b4d24ead`):** Gói Vá B (`2.798 passed`) + trọn bộ 3 Đề bài Carbon High (`data/danh_gia_carbon_2026-12-04/KET_QUA_01_DANH_GIA_E2E.md`, `KET_QUA_02_DINH_HUONG_NANG_CAP.md`, `KET_QUA_03_DEVOPS_DEPLOY.md`, `KE_HOACH_DEPLOY_AWS_100USD_PHUONG_AN_B.md`).
  - **Trước đó:** `freeze-2026-12-04` (`8765110c`, Gói Vá A3 giáo trình), Master Spec `7da2b950b60d` (`820960a7`), Carbon High (`9121154e`), Đợt 5A→9 (`73a69e14`), AWS `01–05` (`24552ed8`), 40 Homestay (`03de6b1e`), Refactor 2A+PA2 (`6119266d`).
- **Mức kiểm & bẫy máy:** Demo `1536×695`; tab 2 không đè cookie tab 1; khoá sai `/health` vẫn xanh; **RAM:** `< 4 GB` không chạy nặng, tối đa `2` tiến trình lõi.

## 2. Mốc và hướng (bước kế ở `VIEC_DANG_MO.md`)

| Bước | Việc | Trạng thái |
|---|---|---|
| 1–17 | Phase 9–12, Đợt 1–9, AWS `01–05`, Master Spec, Carbon High, Gói Vá A+B, Bộ 3 Đề bài (`01..03`) | **ĐÃ XONG & VÀO `main`**; OAuth, Cloud Vision, GPU VLM, MCP ngoài **ĐÃ ĐÓNG HẲN** |
| **18** | **Nhịp 1 (`1A..1D` — `$0 USD`): 2 P0, `SEC-01..06`, `diem_v17` `lang_tu_duc`, 4 Bẫy, `check_fast.sh`** | **ĐÃ XONG & VÀO `main @ cd6612b6` (`v_review_nhip1.md` `APPROVED`)** |
| **19** | **Nhịp 2 (`2A..2E` — `$0,0048 USD`): Lưu trú `500k–1tr`, Cache, `CiteFix`, `UUID5`, `settings < 60`, 4G** | **ĐÃ XONG & VÀO `main` (`v_review_nhip2.md` `APPROVED` Vòng 2)** |
| **20** | **Nhịp 3 (`3A..3C` — `F2` + `F5`) & Nhịp 4 (`4A..4D` — AWS `$100` Phương án B + Giáo trình)** | **`[KẾ TIẾP] = 3A` tại `LO_TRINH_4_NHIP_CHIA_NHO.md`** |
| song song | Giáo trình `bai_hoc/giao_trinh/` (đường đọc DUY NHẤT của User) | Hoãn tới `4D` để cập nhật 1 lượt (hiện đồng bộ tới `8765110c`) |

Số nhiễu đo: Golden `176` câu (`dev=120`: `fact_cov ±3,70 pp` / `±4 PASS`); 41 câu khó lệch `≤ 3` mục / `≤ 3s` (`run-experiment` §4). Theo dõi quy trình: `session_prompt/SO_CAI_TIEN_CACH_LAM.md`.

## 3. Đang chờ User & ranh giới

- **Đã chốt (`0` câu hỏi sản phẩm tồn đọng):** chủ dự án đã chốt `M-P1-24`, `M-P2-01`, `B-P0-01`, **`Phương án A` Đề bài 02**, **`Phương án B` Deploy AWS `$100` (Đề bài 03)**, **3 quyết định `Phương án 1` Đề bài 01**, và lệnh `"làm đi"` cho lộ trình `1A..4D` — **chỉ dừng hỏi lại trước khi `terraform apply` tạo tài nguyên AWS thật**, xóa nhánh cũ `VIEC_DANG_MO.md` mục `A.2`, hoặc việc đo `> $1,00 USD`.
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
