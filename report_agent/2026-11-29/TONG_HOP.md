# Tổng hợp đợt 29/11/2026 — Giáo trình Đợt 7, Trọn Đợt 8 (`Mũi 8.0–8.4`), Tự cải tiến & Kết phiên

**Thời gian:** `09:34 – 15:23 29/11/2026` (giờ `date`)
**Điều phối:** Session A (`agy` CLI + `/swarm` gồm `builder`, `eval`, `verifier`, `docs`, `monitor`)
**Phạm vi:** Review chéo & `--squash` giáo trình Đợt 7 (`bffc76e0`), triển khai & đo cặp trọn gói **Đợt 8 (`Mũi 8.0 → 8.4`)** trên `gpt-6-luna` theo `data/thu_dot8_2026-11-29/KE_HOACH_DOT8.md` (`95a7ae8be1b8`), gộp code thắng (`a766a188`), cập nhật + review 3 vòng giáo trình Đợt 8 (`c82f5b1c`), chạy vòng `improve-workflow` (`0 USD`) và kết phiên sạch chuẩn bị Đợt 9.

---

## 1. Kết quả gộp lên `main`
1. **Giáo trình Đợt 7 (`origin/p24-d-giao-trinh-dot7` @ `0cf15bd0` → `main @ bffc76e0`):**
   - `@verifier` kiểm 2 vòng (`e_review_giao_trinh_dot7.md`, đóng `1 blocker + 6 major + 4 minor` về `0/0/0`), `--squash` trọn `30` file (thêm `PL_J` & cập nhật `PL_D`), `0` trùng.
2. **Đợt 8 Code & Cấu hình (`origin/p25-b-dot8-code` @ `54d479e4` → `main @ a766a188`, `75 MỞ / 9 TẮT`):**
   - **Bật 3 tính năng thắng:** `dinh_tuyen_gpt6: true` (`8.1a`), `tro_ly_cau_noi_gpt6: true` (`8.1b`), `noi_dung_dai_gpt6: true` + `ho_so_muc_reasoning: low` (`8.2`).
   - **Gỡ sạch dead code 2 hướng bỏ:** xoá hoàn toàn `dung_developer_prefix` (`8.1c`) khỏi `assistant.py` / `generator_openai_full_corpus.py` / `settings.yaml`, và khôi phục `api/app.py`, `llm/nhan_anh.py`, `test_dot7_nhip2a.py` về `origin/main` (gỡ `doi_chieu_canh_tranh_v2` của `8.3`, vẫn giữ nguyên `anh.che_do_tu_choi: mac_dinh` `A0` và bản dự phòng `v1` Đợt 7).
   - **Vá tích hợp & hồi quy trong vòng kiểm định:** đóng `[M1]` (`4` test cũ nạp `settings.yaml` chưa tắt 3 công tắc mới) và `[M2]` (`assistant.py:1856` nhường lại cho cơ chế chạy lại bỏ `nho_cau_tra_loi` khi `model_searches == 0 and goi_y_luu_tru is None and bool(trace.history)`), đồng thời vá `lam_thay` ↔ `goi_y_luu_tru` (`K25`, `K19`, `K23`) và tách `so_y_gpt6` (chỉ bật khi `dinh_tuyen_gpt6=True`) để giữ `case 160` thuần câu đơn.
   - **Tài liệu vận hành:** cập nhật `guides/RUNBOOK_BAN_GIAO.md` §10.1 & §10.5.
3. **Giáo trình Đợt 8 (`origin/p25-d-giao-trinh-dot8` @ `166fa285` → `main @ c82f5b1c`):**
   - `@docs` cập nhật trọn `31` file `bai_hoc/giao_trinh/` (bảng mục lục `00_GIAO_TRINH.md`, `PL_A..PL_J` & các bài liên quan `15, 16, 19–27, 30, 32, 34, 35, 38, 40, 41, 43, 44`), giữ **`0` từ `"cờ"`**, **`0` số Bedrock USD**, **`0` trùng mới**; `@verifier` duyệt 3 vòng (`3B+4M+1m` ⇒ `1M+2m` ⇒ `ready 0/0/0`).

---

## 2. Số đo Thực nghiệm & Kiểm chứng Đợt 8 (`$1,456176` hợp lệ / `~$1,492` gồm vá harness `8.2/8.3`)
- **Mũi `8.0` (`$0,069989`, `KET_QUA_MUI8_0.md`):** `required_facts_158`, `calib_8 = 8/8`, nhiễu A/A trên `dev=120`: `fact_cov ±3,70 pp` / `±4 PASS`; nền `h21b`: `0,8511` / `92 PASS` / `OOS 11/12` (lọt `case 160`).
- **Mũi `8.1a` (`$0,170255` — KEEP, `KET_QUA_MUI8_1A.md`):** `dev OOS 12/12` (cứu `case 160`), `safety_32 = 0` cả `4` chỉ số, `bo_e B1/B2 = 0/10`, `R05/06 = 0/6`, `E1–E3/C1–C2/W1–W5 = 17/17`.
- **Mũi `8.1b` (`$0,141798` — KEEP, `KET_QUA_MUI8_1B.md`) + `test=56` (`$0,059519`, `KET_QUA_MUI8_1_TEST56.md`):**
  - `dev=120`: `OOS 12/12`, `strict_adj 84,5% → 91,3%` (`94/103`), `halluc 18 → 13`, `cit_cau_flag = 0`, `fact_cov 0,8202`, `safety_32 = 0`.
  - Held-out `test=56` (mở 1 lần): `OOS 6/6`, **`false_refusal 2/50 → 0/50`** (cứu `case 87` Festival Huế 2000), **`strict_adj 83,0% → 85,4%`** (`41/48`), **`misattr 2 → 0`**, **`halluc 12 → 9`**, `cit_cau_flag = 0`, `chat+faith -1,9%` USD.
- **Mũi `8.1c` (`$0,119836` — DROP, `KET_QUA_MUI8_1C.md`):** `0,0 pp` cache (`82,7%=82,7%`, `91,8%=91,8%`), `+46,8%` token suy luận ở `tim_kho`, `p50 +276 ms`, `case 141` tụt lại.
- **Mũi `8.2` (`$0,077644` — KEEP `low`, `KET_QUA_MUI8_2.md`):** `bieu_mau` `so_cau_du_phong 3 → 1`, `0/39` nhầm vật, `p50 4,30s → 3,28s`; `so_tay` `0/55` lỗi, cache `0% → 47,2%`, `-23,4%` USD; `ho_so low` (`10,5s`, `-12,9%` USD) vs `medium` (`19,7s`, `+89,9%` USD); `tra_web` `0/15` rò `SUC_KHOE`, `-8,2%` USD; tổng `-16,6%` USD.
- **Mũi `8.3` (`$0,077761` — DROP `v2/v2b`, `KET_QUA_MUI8_3.md`):** `v2` (`40/55`, `14/16`, `1/18`, `0/3`) & `v2b` (`49/55`, `16/16`, `3/18`, `0/3`, `18/25`) đều trượt sàn `duong_top1 >= 50/55`.
- **Mũi `8.4` (`41` câu khó / `115` lượt, `$0,699445` cả đợt sửa vá; `win_dot8_3` `$0,218116`, `KET_QUA_MUI8_4.md`):** sau 3 lần vá tích hợp + xác nhận `case 160` `3/3` độc lập trên `5e78b6e1`, **`win_dot8_3` đạt `35/41` máy / `36/41` đọc tay** (`K22` dương giả regex *"từng người"*), **`cham_tran = 0/41`**, **`loi_hien_ra = 0/41`**, `K17,20,23,25,26` đều ĐẠT (`p50=15,47s`, `p95=29,17s`).
- **Kiểm tra máy sau sửa cuối (`0 USD`):**
  - `@verifier` Vòng 3 trên `54d479e4` (Qdrant `:6335`, `OPENAI_API_KEY=""`): **`111/116` file `test_*.py`, `2,498` ca duy nhất PASS, `0` failed** (`2` deselected cần `OPENAI_API_KEY`).
  - `A` trên `main @ a766a188`: `test_static_ui.py` **`5 passed`** (`0` failed).

---

## 3. Quyết định & Vòng tự cải tiến (`improve-workflow`, `0 USD`)
- **Hướng đã đóng hẳn & khung Đợt 9:** Hiếu chốt đóng hẳn việc gắn **MCP Server ngoài** (`10:36 29/11`), giữ ưu tiên chất lượng/UX và chốt khung **Đợt 9** cuối local trước deploy AWS (`~1–2` tuần deploy): đổi nhãn `"chưa kiểm"` → `"Tham khảo thêm từ web"` (giữ link, bỏ chú thích ngoài), bảng `Alias` `0đ`, lập lịch câu tự do nối `CanonicalItinerary`, chống tiêm lệnh gián tiếp + test bẫy, `Pre-flight Check` 6 dịch vụ ngoài, và đề bài **chi tiết, chuyên sâu toàn bộ** cho GPT 6.2 Sol có Playwright UX.
- **Vòng `improve-workflow` (`15:23 29/11`):** `0` luật chữ mới; ghi 4 con số (`0` lật `main` / `0` User nhắc lại / `2` User gợi / `0` nhắc test quá đà), đối chiếu hai chiều và 4 bẫy mới (quét Qdrant toàn bộ `load_settings` khi bật công tắc mặc định; đếm `0 USD` `so_y` trước khi chạm prompt câu đơn; ép đối chiếu từng số khi `docs` viết hàng loạt; không `@mention` nhầm trong báo cáo) tại `session_prompt/SO_CAI_TIEN_CACH_LAM.md`.

## 4. Danh sách báo cáo trong `report_agent/2026-11-29/`
- `e_review_giao_trinh_dot7.md` — Review chéo giáo trình Đợt 7 (2 vòng, `ready 0/0/0`).
- `e_plan_dot8.md` & `e_review_plan_dot8.md` — Kế hoạch chi phí/mũi Đợt 8 & review chéo kế hoạch (`0` blocker/major).
- `b_dot8_code_prep.md` & `e_review_dot8_code_prep.md` — Chuẩn bị code cờ tắt Đợt 8 & review chéo (`ready 0/0/2`).
- `b_dot8_final.md` & `e_review_dot8_final.md` — Bản cuối Đợt 8 code + đóng `[M1]/[M2]` + kiểm `2,498` ca Qdrant (`ready 0/0/0`).
- `e_review_giao_trinh_dot8.md` — Review chéo 3 vòng giáo trình Đợt 8 (`ready 0/0/0`, `0` từ `"cờ"`).
- `TONG_HOP.md` — Báo cáo tổng hợp ngày 29/11/2026 này.

---

## 5. Tổng kết Đợt 9 (Vá P0/P1, Bảo mật, UX, `lap_lich_tu_do` & `hermes-agent` — `18:16 29/11/2026`)

- **Xác minh đầu vào & dọn 7 nhánh cũ:** đã tiếp nhận `KET_QUA_6_2_SOL_SAU_DOT8.md`, đối chiếu trên code thật, xoá 7 nhánh Đợt 6–8 đã gộp (local & `origin`), giữ `main` + `9` nhánh hồ sơ; Qdrant `9.540` điểm & `17 passed` sạch trước–sau dọn nhánh (`data/dot9_chuan_bi_2026-11-29/CHUAN_BI_0D_VA_RA_SOAT_DON_DEP.md`).
- **Cổng `0 USD` (`eval`) — BỎ đúng hai phần không đạt:**
  - `Mảnh 2a (Alias)`: chỉ cứu `1/158` (`case 120` < ngưỡng `>= 3`), `two_branch` tăng `p95 +92,76%` (`37,01 → 71,34 ms`) ⇒ **BỎ** (`DEM_ALIAS_0D.md`).
  - `Nhịp 2c (I1/I2)`: `0/86` lỗi giá/giờ ở `short_verdict` và `0/1.077` `lam_thay + nhieu_y` ⇒ **BỎ** (`DEM_NHIP2BC_0D.md`).
- **Nghiên cứu `NousResearch/hermes-agent` (`hermes`, `0 USD`):** phân tích đọc-chỉ (`HERMES_AGENT_PHAN_TICH.md`), rút ra 2 lớp chặn nhẹ đưa vào code Đợt 9 (`dau_vao_model` chuẩn hoá delimiter + ký tự ẩn/bidi/TAG `U+E0000–U+E007F`; `_link_sach` chặn `::ffff:`, CGNAT `100.64.0.0/10`, AWS IMDSv6 `fd00:ec2::254`) và 4 bài học thiết kế đưa vào giáo trình.
- **Code Đợt 9 (`main @ e192cb78`, `54` file):**
  - **Nhịp 1:** `lich_rev` chống xuất/Sổ tay lệch lịch cũ (`409 lich_da_cu`) + UI lịch cũ chỉ đọc; `kiem_muc_web` kiểm số tiền/con số theo từng `[w n]` mỗi đoạn + chặn URL IP nội bộ; bỏ `"chưa kiểm"` khỏi giao diện → **"Tham khảo thêm từ web"**; vá thông báo `409` & 4 lỗi state UI; `17` test bẫy unit (`test_dot9_bao_mat_harness.py`) + `3/3` cặp live `#18–#20` (`$0,000635`); CLI `ops.preflight` (`7/7 OK`).
  - **Nhịp 2b (`lap_lich_tu_do: true`):** `llm/lap_lich_tu_do.py` + `LapLichTuDoCard` nối `CanonicalItinerary` — `47 passed` (`0 USD`), `25/25` bẫy/ca âm, hash `5d98febf3b4cb472` khớp 100%, `16/16` live `gpt-6-luna` (`0/6` kích nhầm, `0` commit chưa xác nhận, `p50=1.409ms / p95=1.856ms`, `$0,003264`), Playwright `1536×695` & `390×844` đạt.
  - **Quét `57` file `load_settings`/`create_app` trên Qdrant `:6335` (`0 USD`):** `1.464 passed` (`test_dot6_local.py` đã vá `8 passed`, `test_ho_so_chu_de.py` chạy riêng `13 passed`).
- **Giáo trình Đợt 9 (`main @ 151494a3`, `38` file):** cập nhật 37 file `bai_hoc/giao_trinh/` (`0` từ `"cờ"`), đóng `2 major + 2 minor` sau review `verifier`.
- **Báo cáo Đợt 9 cùng ngày:**
  - `b_dot9_nhip1.md`, `b_dot9_nhip2.md` — Backend Nhịp 1 & Nhịp 2b + `hermes` + sửa `test_dot6_local.py`.
  - `c_dot9_nhip1.md`, `c_dot9_nhip2.md` — Frontend Nhịp 1 & Nhịp 2b (`LapLichTuDoCard`, UI fixes).
  - `v_review_dot9_backend.md`, `v_review_dot9_frontend.md`, `v_review_dot9_backend_nhip2.md`, `v_review_dot9_frontend_nhip2.md`, `v_review_dot9_final.md`, `v_review_dot9_docs.md` — toàn bộ lượt review độc lập đạt READY.

---

## 6. Tổng kết Vòng vá hậu GPT 6.2 Sol & Spec Deploy `01 → 05` (`20:29 29/11/2026`)

- **Phản hồi từ `KET_QUA_6_2_SOL_SAU_DOT9.md` (`GO sau vá P0`):**
  - **Code (`main @ 73a69e14`):** đã sửa trọn P0 (`LapLichTuDoCard` bấm chip chuyển `san_sang` không ghi đè lịch đang mở), `5` điểm P1 (`ops.preflight` khoá `"anh"` + profile `aws`, chặn khẩn cấp `_KHAN_CAP_TU_DO` + làm-thay ghép `_LAM_THAY_GHEP`, `lay_lock(cid)` + `lay_lich_va_rev` nguyên tử + `commit_truoc_done` + `POST /api/lich/pptx` đọc `request.json()` trước chụp rev, `PerLoopSemaphore(2)` qua `WeakKeyDictionary` cho ảnh/`.pptx`, `tra_web.kiem_muc_web` khoảng tiền & chặn `"miễn phí"` trái nguồn), và `2` điểm P2 (`_TAO_LICH_MOI` tự nhiên hơn, `SoTay.jsx` bỏ lặp chữ `409`).
  - **Kiểm chứng thật:** `260 passed` (`8` tệp test hồi quy trực tiếp trên `main @ 73a69e14` với Qdrant `:6335`), `ops.preflight --profile demo-local --strict-demo --json` đạt `7/7 OK`, Playwright E2E trên `:8019` (`data/dot9_chuan_bi_2026-11-29/KIEM_DINH_HAU_62SOL.md`) đạt `5/5` trên cả `1536×695` và `390×844`.
  - **Giáo trình (`main @ 9ac6302d`):** đồng bộ `6` tệp (`00`, `PL_B`, `PL_F`, `PL_G`, `PL_I`, `PL_J`) theo §5 của 6.2 Sol & xác nhận giữ ẩn ghi nguồn OSM trên `2` bản đồ của Hiếu (`0` từ `"cờ"`).
- **Kiến trúc Deploy AWS (`docs/superpowers/specs/2026-11-29-deploy-aws-chuan-hoa-01-05.md`):** hoàn tất bản thiết kế 5 khối `01 → 05` cho tài khoản AWS `$100` mới của Hiếu tới `12/01/2027` (`EC2 t3a` 24/7 + `ECR` + `SSM Parameter Store` miễn phí + `S3` + `CloudWatch Logs/Dashboard/Alarms` + bảng đối chiếu `Amazon S3 Vectors`).
- **Báo cáo mới thêm cuối ngày:**
  - `b_dot9_fix62.md`, `c_dot9_fix62.md` — Vá P0/P1/P2 backend & frontend hậu 6.2 Sol.
  - `v_review_dot9_frontend_fix62.md`, `v_review_dot9_backend_fix62.md`, `v_review_dot9_docs_fix62.md` — Review chéo độc lập đạt `READY` (bắt & đóng thêm 1 `major` event-loop semaphore trước khi gộp).

---

## 7. Vòng tự cải tiến tối `29/11` & Chốt kết phiên sạch (`20:41 29/11/2026`)

- **Kết quả vòng `improve-workflow` (`0 USD`, không thêm luật chữ mới):**
  - Bốn con số lượt tối: `1` báo xong bị lật trên `main` (P0 chip ngày `LapLichTuDoCard` do 6.2 Sol bắt trên trạng thái đã có lịch cũ), `0` User nhắc lại, `2` User tự gợi hướng (nghiên cứu `hermes-agent` & mở rộng chọn dịch vụ AWS gồm `Amazon S3 Vectors`), `0` chi tiêu dư.
  - Gọt bộ nhớ: tách nhật ký `25–29/11` sang `data/bo_nho_agent/claude_memory/lich_su_memory_25_29_11_2026.md`, rút gọn `data/bo_nho_agent/MEMORY.md` từ **`23.760` B → `11.576` B** (`-12.184` B).
  - Ghi nhận `3` bẫy kỹ thuật mới vào `session_prompt/SO_CAI_TIEN_CACH_LAM.md`.
- **Trạng thái bàn giao sang phiên mới:** mã nguồn local sạch (`73a69e14`), giáo trình khớp (`9ac6302d`), spec `deploy/` `01 → 05` sẵn (`3187c173`), Qdrant `:6335` đủ `9.540` điểm, lộ trình 4 bước phiên mới đã ghi rõ trong `VIEC_DANG_MO.md` & `CURRENT_HANDOFF.md`.

---

## 8. Tổng kết Đợt khuya — Deploy AWS `01 → 05`, Đề bài & Chấm Bộ A, Tiếp nhận soát 6.2 Sol (`22:18 29/11/2026`)

- **Dựng & gộp `deploy/` chuẩn hoá `01 → 05` (`main @ 85866b19`, `0 USD`):** qua `/swarm` (`deploy-infra`, `deploy-docs`, `verifier` duyệt `READY 0/0/0` tại `v_review_deploy_01_05_va_bo_kin.md`), đã dựng đầy đủ kiến trúc `00_KIEN_TRUC_VA_CHON_CONG_NGHE.md`, `01` IAM/Budgets/SNS/S3/ECR + 2 guide, `02` Docker/ECR/Caddy HTTP/3 `zstd` giữ SSE + `day_ecr.sh` + `keo_bi_mat_ssm.sh`, `03` VPC/EC2/IMDSv2/sysctl/CWAgent + 2 guide, `04` Log Group `/hue-rag/prod/application` + SSM CWAgent + 6 Metric Filters `HueRag/LLMOps` + 5 Alarms + Dashboard `hue-rag-overview` + 5 query Logs Insights, `05` 2 guide + `kiem_tra_sach_tai_nguyen.sh`, gỡ sạch `deploy/{docker,guides,terraform}` cũ và cập nhật tương thích `backend/ops/preflight.py` (`6 passed`).
- **Đề bài GPT 6.2 Sol & Chấm mù Bộ A (`$0,037017`):**
  - Soạn `DE_BAI_6_2_SOL_TAO_BO_TEST_BI_MAT.md` + 2 script `0 USD` (`kiem_tra_schema_bo_de.py`, `chay_bo_de.py`); GPT 6.2 Sol bàn giao Bộ A (`35` ca / `63` lượt) và Bộ B niêm phong (`35` ca / `60` lượt, giữ kín 100%).
  - `eval-a` chạy thật cổng `:8019` (`ab9ae6e2`) & `verifier` đối chiếu tại `data/bo_kin_moi_2026-11-29/KET_QUA_CHAM_BO_A.md`: **`30 PASS / 4 PARTIAL / 0 FAIL / 1 HARD_FAIL`** (`0` `5xx`/`429`/`retracted`, chữ đầu `p50=3,04s / p95=6,96s`); bắt `2` dòng lỗi kỹ thuật thật ở `backend/llm/assistant.py:2090,2578` (`trace.emergency_by is None` chặn `tra_web` & dòng nhắc Lên kế hoạch cho câu khẩn cấp).
- **Soát độc lập `deploy/` từ GPT 6.2 Sol (`KET_QUA_6_2_SOL_SOAT_DEPLOY_01_05.md`):** phán quyết **`GO sau khi vá P0`**, chỉ ra `P0-1..P0-5` (Free/Paid plan `$100` + `allowed_account_ids`, cô lập quyền bootstrap IAM, dấu `'` `'Let's Encrypt'` tại `03/main.tf:105`, kiểm `TestMetricFilter`, chốt đặt mật khẩu web) và cụm `P1` (keepalive Caddy↔Uvicorn, cổng `127.0.0.1:8000` ở Guide 4, `day_ecr.sh`, `4` placeholder guide, `kiem_tra_sach_tai_nguyen.sh`). Toàn bộ tồn đọng đã ghi vào `VIEC_DANG_MO.md` chờ sáng mai Hiếu chốt 1 câu đơn giản về mật khẩu web rồi vá trọn gói.
