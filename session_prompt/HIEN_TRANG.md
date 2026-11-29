# HIỆN TRẠNG hue_rag — trang agent đọc khi mở phiên

Cập nhật: `20:41 29/11/2026` (giờ `date`) — **ĐÃ VÁ XONG P0/P1/P2 HẬU 6.2 SOL (`73a69e14` code, `260 passed`, Playwright `5/5`) · ĐỒNG BỘ GIÁO TRÌNH (`9ac6302d`, `0` từ `"cờ"`) · LẬP SPEC DEPLOY AWS `01 → 05` (`3187c173`, `$100` tới `12/01/2027`) · ĐÃ CHẠY VÒNG TỰ CẢI TIẾN & GỌT `MEMORY.md` (`11.576 B`) SẴN SÀNG MỞ PHIÊN MỚI.**
Bản trước Đợt 8: `git show bffc76e0:session_prompt/HIEN_TRANG.md`. Bản trước gọt 28/11: `git show 646d247:session_prompt/HIEN_TRANG.md`.

**Trang này là gì.** Ảnh chụp "bây giờ" của dự án cho BẤT KỲ coding agent nào vừa mở phiên; **viết lại tại chỗ**, không nối thêm. Thứ tự mở phiên: `session_prompt/START_SESSION.md`; mục lục bộ nhớ riêng tư nhóm: `data/bo_nho_agent/MEMORY.md` (ngoài git). Việc đang mở, ai làm, bước kế, quyết định đang chờ: CHỈ ở `session_prompt/VIEC_DANG_MO.md`. `AGENTS.md`, code và file cấu hình thắng trang này — thấy lệch thì báo để sửa trang.

Từ dùng: **phiên điều phối (A)** = nói chuyện User & giao việc; **B, C, E** = làm việc (E = đo); **D** = giảng & viết giáo trình (`bai_hoc/giao_trinh/`) · **User** = chủ dự án (**Hiếu** khi nói chuyện trực tiếp; file repo ghi "chủ dự án") · **kho** = 269 bài Markdown · **cờ / công tắc** = dòng bật/tắt ở `backend/config/settings.yaml` (nói với User: "tính năng đang mở / tắt") · **Golden** = 176 câu mẫu · **câu kín (`*sealed*`)** = bộ câu agent không được mở · **model đang chạy / model deploy** = **`gpt-6-luna` (OpenAI)** (đã chuyển từ Claude Sonnet 5.5 Bedrock về 25/11) · **đoàn nhẹ** = đoàn có trẻ nhỏ / người lớn tuổi · **bảng điểm / bảng quán** = `data/phase_9/lich_trinh/diem_v16.json`, `bang_quan_lich_v5.json` · **Playwright MCP** = lượt bấm gõ thật trên trình duyệt.

## 1. Hệ thống đang chạy

- **Là gì:** trợ lý hỏi đáp + lập lịch (biểu mẫu & câu tự do nối `CanonicalItinerary`) + xuất tài liệu du lịch – văn hoá Huế (đồ án tốt nghiệp của Hiếu), trả lời CHỈ từ kho có nguồn; kho không có thì từ chối, rồi tra web một lần ở mục **"Tham khảo thêm từ web"** (đã bỏ chữ `"chưa kiểm"` khỏi giao diện ở Đợt 9). Web: FastAPI (`backend/`) + React dựng sẵn (`frontend/dist`). Chạy local; **chưa deploy**.
- **Kho & chỉ mục:** **269 bài ⇒ 9.540 đoạn** (`hue_full_corpus_7a2_e5_small_384.json`), Qdrant `hue_full_corpus_7a2_e5_small_384` (cổng **6335**). Công cụ sửa kho: `ops.de_xuat_sua_kho` → `ops.duyet_sua_kho` → `ingestion.cap_nhat_rieng`.
- **Tìm:** vector `e5-small` + BM25 trộn RRF, **10 đoạn** vào ngữ cảnh (+2 đoạn/vế tin nhiều ý; model tìm thêm ≤ 3 lần, 5 vòng công cụ, `MAX_VONG_CONG_CU_TOI_DA = 6`), không rerank.
- **Model viết & tiền (`gpt-6-luna` trên OpenAI):** `full_corpus_generation.provider: openai` trong `settings.yaml`. Bật bằng `scripts/bat_he_thong.sh` (nạp `.env`). Chữ chạy dần, thử lại 1 lần nếu 5xx trước sự kiện stream đầu, `giu_chu_toi_kiem` không chạy ở đường OpenAI. Chi phí OpenAI test nhóm lũy kế tới `29/11`: **~$4,29 USD** + vài lượt live Playwright hậu 6.2 Sol trong trần `<= $0,05 USD` (bộ test vá hậu 6.2 Sol & đồng bộ giáo trình chạy `0 USD`).
- **Tính năng (`backend/config/settings.yaml`): 76 MỞ / 9 TẮT** (`75` công tắc `assistant:` + `anh.bat: true`, cộng `cong_cong_cu: linh_hoat` + `ho_so_muc_reasoning: low` + `anh.che_do_tu_choi: mac_dinh` `A0` + `slide_designer_cfg` `use_llm: true`/`low`/`30s` local, `dong_goi.sh` ép `use_llm: false`; tăng `+1` so với Đợt 8 do mở `lap_lich_tu_do: true`). Chi tiết: `guides/RUNBOOK_BAN_GIAO.md` §10.
  - **ĐANG TẮT (9):** `lich_trinh` · `today_line` · `so_vet` (`HUE_SO_VET=true`) · `vong_cuoi_chi_viet` · `khoang_cach_trang_thai` · `bo_toi_de_trong` · `siet_tro_chuyen` · `kiem_du_bang_chung` · `tinh_ve_tham_quan`.
  - **Nhánh giữ:** các nhánh `p26-*` Đợt 9 (kể cả 3 nhánh `-fix62`) đã `--squash` vào `main` + 9 nhánh `p9-*`/`thu-*` + `stash@{0}` xem ở `VIEC_DANG_MO.md` mục `A.4` (7 nhánh Đợt 6–8 cũ đã xoá sạch cả local lẫn `origin`).
- **Các mốc chính đã vào `main`:**
  - **29/11 Đợt 8 (`a766a188` code + `c82f5b1c` giáo trình 31 file, `$1,456176` hợp lệ OpenAI / `~$1,492` gồm vá harness):**
    - `8.0` (`$0,069989`): khoá `required_facts_158`, `calib_8 = 8/8`, A/A `dev=120`: `fact_cov ±3,70 pp`, `±4 PASS` (`h21b`: `0,8511`, `92/120`, `OOS 11/12` lọt `case 160`).
    - **GIỮ & BẬT `8.1a` (`dinh_tuyen_gpt6: true`, `$0,170255`):** `dev OOS 12/12` (cứu `case 160`), `safety_32 = 0` 4 chỉ số, `bo_e B1/B2 = 0/10`, mở rộng `so_y_gpt6` (`ko/k/hok` + `>=2` `?`) & cứu lỗi citation `lam_thay`.
    - **GIỮ & BẬT `8.1b` (`tro_ly_cau_noi_gpt6: true`, `$0,141798`):** `dev strict_adj 84,5% → 91,3%` (`94/103`), `halluc 18 → 13`, `fact_cov 0,8202`; trên held-out `test=56` (`$0,059519`): `OOS 6/6`, **`false_refusal 2/50 → 0/50`** (cứu `case 87` Festival Huế `2000`), **`strict_adj 83,0% → 85,4%`** (`41/48`), **`misattr 2 → 0`**, **`halluc 12 → 9`**, `cit_cau_flag = 0`.
    - **GIỮ & BẬT `8.2` (`noi_dung_dai_gpt6: true` + `ho_so_muc_reasoning: low`, `$0,077644`):** `bieu_mau` `so_cau_du_phong 3 → 1`, `p50 4,30s → 3,28s`; `so_tay` cache `0% → 47,2%`, `-23,4%` USD; `ho_so` `low` (`10,5s`, `-12,9%` USD vs `med 19,7s`, `+89,9%` USD); `tra_web` `WebSectionOutput` `0/15` rò `SUC_KHOE`, `-8,2%` USD; tổng `-16,6%` USD.
    - **BỎ & ĐÃ GỠ DEAD CODE:** `8.1c` (`dung_developer_prefix`, `$0,119836`: `0,0 pp` cache `82,7%/91,8%`, `+46,8%` reasoning `tim_kho`, `case 141` tụt) và `8.3` (`doi_chieu_canh_tranh_v2/v2b`, `$0,077761`: `40/55` rồi `49/55 < 50/55`, giữ `mac_dinh` `A0` & bản dự phòng `v1`).
    - **Cổng `8.4` (`41` câu khó / `115` lượt, `win_dot8_3` `$0,218116`):** **`35/41` máy / `36/41` đọc tay** (`K22` dương giả regex *"từng người"*), **`0/41` chạm trần**, **`0/41` `retracted`**, `K17,20,23,25,26` `5/5` ĐẠT (`K12/K32` dao động 1 lượt, `K19` hết `retracted` nhưng dấu `.`).
  - **28/11 Đợt 7 (`1e79ea0a` + `314d3533` + giáo trình `bffc76e0`, `0,996905 USD`):** vá `P0–P18` trừ `P5`; bật `kiem_trich_dan_cau: true` (`H2.1a+b`); Sửa lịch `low`; Slide AI `low`/`30s`; Ảnh `A0` (`50/55`) + cài sẵn `v1`.
  - **28/11 Đợt 6 (`76f65ff3` + `b7d65994`, `0,346181 USD`):** bật `goi_y_luu_tru: true`; vá `vl_01`; Golden `176` (`156/158=98,73%`); SSE `status` + 2 nút PPTX; bỏ `doi_chieu_mau` & `tinh_ve_tham_quan`.
  - **28/11 Đợt 5A (`c493cdc1` + `6b01170b`, `0,120794 USD`), 27/11 Đợt 1–4A (`442055ba` + `b1b69754`), 23–27/11 (`deploy/` ảnh 3,49 GB, `9.540` đoạn, Khám phá 269/269):** đã ổn định trên `main`.
- **Mức kiểm & bẫy máy:**
  - **Kiểm toàn bộ Đợt 8 trên `54d479e4` (ngay trước `--squash` `a766a188`, `0 USD`):** **`111/116` file `test_*.py` gồm Qdrant `:6335`: `2,498` ca duy nhất PASS, `0` failed** (`2` deselected cần `OPENAI_API_KEY`) + **`test_static_ui.py` `5 passed` ngay trên `main @ a766a188`** (`4` file còn lại cần `OPENAI_API_KEY`/ingestion).
  - Bộ kín `gpt-6-luna` (`ea96e47c`, 25/11): K 7/7, N 27/28, T 8/8, C 4/4, L `NOT RUN`. **Nợ trước deploy:** chạy bù `1` lượt sửa lịch mức 1 + bộ kín trên bản đóng băng cuối cùng sau Đợt 9.
  - **Demo & máy:** `1536×695` · tab 2 xoá lịch tab 1 · restart mất lịch RAM & `#/so-tay` F5 trả 409 · khoá sai `/health` vẫn xanh · **User chưa thấy bản sửa trên `main` tới khi tự chạy lại `scripts/bat_he_thong.sh`** · **Bẫy RAM:** `< 4 GB` không chạy nặng, tối đa `2` tiến trình lõi, test ở cây tạm nối `data` & `frontend/dist` · Qdrant `:6335` đang BẬT (`9.540` điểm; loopback bị chặn trong sandbox chuẩn), mọi cổng `80xx`/`888x` trống.

## 2. Mốc và hướng (bước kế ở `VIEC_DANG_MO.md`)

| Bước | Việc | Trạng thái |
|---|---|---|
| 1–7 | Phase 9–12, Đợt 1–7 (Harness, Đợt 5A, Đợt 6, Đợt 7) | **ĐÃ XONG & `--squash` VÀO `main`** (`bffc76e0`); 5B OAuth, Cloud Vision, GPU VLM, MCP ngoài **ĐÃ ĐÓNG HẲN** |
| 6c | **Đợt 8 (Mũi 8.0–8.4: `case 160`, cầu nối `case 87`, nội dung dài, 41 câu khó)** | **ĐÃ XONG & `--squash` VÀO `main` (`a766a188` code + `c82f5b1c` giáo trình, `75 MỞ / 9 TẮT`, `$1,456176`)** |
| 7 | **Đợt 9 + Vá hậu GPT 6.2 Sol (`e192cb78` → `73a69e14`)** | **ĐÃ XONG & GỘP `main`** (`29/11`): trọn Nhịp 1 + Nhịp 2b (`lap_lich_tu_do`) + `hermes-agent` (`0 USD`), qua soát **6.2 Sol** (`GO sau vá P0`) và đã vá đủ P0 (`LapLichTuDoCard` chip → `san_sang` rồi mới `"Xếp lịch"`) + 5 P1 (`preflight` `"anh"`/`aws`, rào khẩn cấp/đặt phòng, `lay_lock`/`commit_truoc_done`/`lay_lich_va_rev`, `PerLoopSemaphore(2)` ảnh/`.pptx`, khoảng tiền/`"miễn phí"` web) + 2 P2 (`260 passed`, Playwright `5/5`). |
| 8 | Deploy AWS (EC2 24/7 `01 → 05`, điểm cộng) | **Đã có tài khoản AWS `$100` credit**; đã viết spec `docs/superpowers/specs/2026-11-29-deploy-aws-chuan-hoa-01-05.md` chờ Hiếu duyệt xây + test xong bản local (cộng lựa chọn chạy bộ câu kín cuối nếu Hiếu muốn) |
| song song | Giáo trình `bai_hoc/giao_trinh/` (đường đọc DUY NHẤT của User) | **`main @ 9ac6302d`** (`43` bài + `10` phụ lục; `PL_A 209 · PL_B 156 · PL_C 296 · PL_E 246/222 · PL_F 226 · PL_G 368 · PL_H 224 · PL_I 231+8 · PL_J 51`; `0` từ `"cờ"`) |

Số nhiễu đo: Golden `176` câu (`dev=120`: `fact_cov ±3,70 pp` / `±4 PASS`; toàn bộ `1/2/7`); 41 câu khó lệch `≤ 3` mục / `≤ 3s` (`run-experiment` §4). Theo dõi quy trình: `session_prompt/SO_CAI_TIEN_CACH_LAM.md`.

## 3. Đang chờ User & ranh giới

- **Lộ trình phiên mới chờ Hiếu chốt & triển khai (mỗi lần MỘT câu có ô tick):**
  1. Hiếu tự test toàn bộ bản local (`/home/minhhieu/hue_rag/scripts/bat_he_thong.sh`) → báo nhóm vá lần cuối (nếu có).
  2. Chốt chạy `1` lượt cuối trên bộ câu kín (`*sealed*`) và gửi đề bài cho **GPT 6.2 Sol** sinh vài bộ câu kín mù mới (Hiếu / phiên độc lập duyệt chỉnh rồi chấm đúng `1` lần).
  3. Chốt chi tiết & dựng trọn bộ `deploy/` mới `01 → 05` theo `docs/superpowers/specs/2026-11-29-deploy-aws-chuan-hoa-01-05.md` + chạy kiểm đóng gói Docker/Terraform ở máy local (chưa chạy lên AWS khi Hiếu chưa thực thi theo guide).
  4. Duyệt xoá `10` nhánh `p26-*` Đợt 9 + `stash@{0}` & cập nhật giáo trình cuối.
- **Gác tới khi User TỰ mở lại (không nhắc):** tín dụng AWS, ngày 5/12, quyền stream Bedrock, **tiền Bedrock**, buổi tự test, **bảo vệ đồ án / trình bày**, Codex thay Claude, giọng nói, 11 quán thiếu giờ / quán ngoài kho, ngắt dòng PPTX, dòng "có thể đã thay đổi". **ĐÃ ĐÓNG HẲN:** thuê GPU fine-tune ảnh (`27/11`), Đợt 5B Google OAuth (`28/11`), Google Cloud Vision (`28/11`), **MCP Server ngoài** (`29/11`).
- **Chưa hỏi, không tự mở:** giá phòng cụ thể · bổ sung kho loại khác (SĐT…) · vị trí người dùng.

## 4. Quyết định còn hiệu lực — không hỏi lại, không trình lại như lỗi

- **Đích & cách nhìn việc:**
  - **Đồ án tốt nghiệp (`16:41 21/11`):** User TỰ demo trên máy mình & TỰ giải thích cả bức tranh; điểm nằm ở phần trả lời giảng viên; deploy là điểm cộng; không dùng chữ "sếp" / "công ty" trong tài liệu.
  - **Đọc lời User & Nhắc lại cách hiểu (`AGENTS.md` + `23/11` CHỦ DỰ ÁN XÁC NHẬN):** danh sách dấu phẩy/`...` là "nhớ gì nêu đó", tự nghĩ thêm cùng loại và tách rõ ý User ↔ ý thêm. Việc có nhiều cách hiểu làm đổi thứ người dùng thấy ⇒ nhắc lại 2–5 dòng (KHÔNG làm · SUY THÊM · User NÓI) chờ xác nhận trước khi XÂY. User hay chọn "Khuyến nghị" ⇒ đề xuất chịu trách nhiệm & ghi rõ cách lùi. User không vắng trừ khi tự nói đi vắng.
  - **Tự giữ luật, liều test & kỷ luật `main` (`21–28/11`):** nhóm tự giữ luật cách làm (vòng cải tiến chỉ gỡ/gọt, thêm luật mới đợi **lần lặp thứ 3**, trừ rào hậu quả không đảo được); tính năng trong phạm vi đạt tiêu chí ghi trước thì bật rồi báo, không hỏi xin bật cờ. Chỉ test ca hành vi mới + file test CHẠM đường đổi (`Session_Prompt.md` §7–8), nhưng khi đổi công tắc mặc định ở `settings.yaml` cuối đợt thì quét Qdrant `:6335` mọi file đọc `load_settings`/`create_app`. Khi đưa vào `main` bắt buộc dùng `git merge --squash` theo mốc / cuối đợt hoàn chỉnh (tối đa **1–2 squash commit** gọn, tiêu đề thống nhất).
  - **Thước sản phẩm:** "tỉ lệ đạt trong mô phỏng" (12 vai hỏi nhiều lượt) + 1 kịch bản demo lặp; ưu tiên lỗi nặng: sai cảnh báo an toàn > nói chắc mà sai > ngoài kho > thiếu ý > từ chối nhầm.
- **Model, Tiền & Harness:**
  - **Model & tiền (`25–28/11`):** local & deploy dùng `gpt-6-luna` (OpenAI); giữ đường chuyển qua 1 dòng `provider`; không nêu tiền Bedrock với User; trần `2–2,5 USD` không áp khi Hiếu đã duyệt mở đợt (`27–29/11`); **CHỦ DỰ ÁN XÁC NHẬN (`18:15 28/11`):** ưu tiên chất lượng & ổn định trước chi phí/tốc độ; `reasoning_effort` giữ `medium` hoặc `low` (KHÔNG `none`); không đặt trần đầu ra bóp model; tra web luôn gắn mốc hiện tại (`11/2026`) và đúng dòng `gpt-6-luna`/`GPT-6`.
  - **Harness (`21–29/11`):** KHÔNG viết lại khung SDK; đo cặp theo `run-experiment` trên `gpt-6-luna`. **MCP Server ngoài**, thuê GPU fine-tune, DevSecOps/FinOps/Red-Teaming, Đợt 5B OAuth, Google Cloud Vision **ĐÃ ĐÓNG HẲN**.
- **Deploy AWS (CHỈ CHUẨN BỊ — không tạo tài nguyên thật hay chạy `terraform plan`/`apply`):** `CHỦ DỰ ÁN XÁC NHẬN` (`19:24–20:19 29/11/2026`): Hiếu có tài khoản AWS mới với **`$100` tín dụng** (dự kiến bảo vệ đồ án ngày **`12/01/2027`**, deploy tối đa ~1,5 tháng tháng 12–1, nâng được `140–160 USD` nếu cần nhưng ngân sách `$100` đã dư); chọn theo khuyến nghị của nhóm trong bản thiết kế `docs/superpowers/specs/2026-11-29-deploy-aws-chuan-hoa-01-05.md` (giữ `Qdrant` trên EC2 `t3a.medium`/`t3a.large` chạy 24/7 + `ECR Private` + `SSM Parameter Store` miễn phí + `S3` snapshot + `CloudWatch Logs/Agent/Dashboard/Alarms` + `SNS/Budgets` + chia `5` thư mục tuần tự `01 → 05`, giữ lại so sánh `Amazon S3 Vectors` trong tài liệu); **KHÔNG bật dòng ghi nguồn OpenStreetMap trên 2 bản đồ (`BanDoLich.jsx`, `TrangBanDo.jsx`, giữ `attributionControl: false`)** vì Hiếu chỉ deploy để trình bày giảng viên, không thương mại hay phát triển đại chúng.
- **Kho, Ảnh & Sản phẩm/Giao diện:**
  - **Kho:** giá tương đối; chỉ sửa chỗ tự mâu thuẫn/thiếu khi có nguồn đáng tin + ngày ở "Nguồn dữ liệu" + phiên khác đọc diff + `cap_nhat_rieng` + báo bảng; giữ bài Chợ Đông Ba; bài MỚI chờ Hiếu đọc nháp trước.
  - **Ảnh (`14–28/11`):** **KHÔNG bao giờ in chữ ghi công / tác giả / giấy phép ảnh** ở bất cứ đâu người dùng thấy, kể cả `.pptx`; Hỏi bằng ảnh 55 tên 1 lần bấm (`6ab1380f`); ảnh *Lễ Kỳ yên* dùng tạm `k1fycqz6.jpg`.
  - **Hỏi đáp & Hiển thị:** chỉ trả lời từ kho (ngoài kho từ chối cố định; câu nhiều ý trả phần kho có và nói rõ phần kho thiếu, không mở web khi đã trả được một phần; ô hỏi đáp không hỏi lại; không viết lại câu hỏi trước tìm; chỉ tiếng Việt có dấu); **KHÔNG `[n]` chen trong chữ**; căn đều `>= 641 px`; Giới thiệu PA1 (`bad77d14`, 0 `vi_sao`); Hồ sơ chủ đề **chọn từ danh sách**; **không nói giá phòng ở gợi ý chỗ ở**, khối Nơi ở chỉ hiện khi chọn hạng chỗ ở, nút in chỉ ở Lên kế hoạch; **KHÔNG lưu/mở lại lịch qua reload**; Sửa lịch mức 1 nút + bỏ luôn để trống + tên ngắn mọi điểm + tối bỏ Chợ Đông Ba + hoàn tác 1 bước.
  - **CHỦ DỰ ÁN XÁC NHẬN ĐỢT 8–9 (`28–29/11/2026`):** Hiếu **chỉ đọc `bai_hoc/giao_trinh/`**, mọi thử nghiệm giữ/bỏ và nghiên cứu phải cập nhật cuối giáo trình (`0` từ `"cờ"`). Đóng hẳn MCP ngoài (`10:36 29/11`). Chốt khung **Đợt 9** cuối local trước deploy: giữ ảnh mặc định `A0` (`mac_dinh`), hoàn tất đủ 2 nhịp có cổng kiểm (`16:07–16:08 29/11`), nghiên cứu `NousResearch/hermes-agent` làm phần cuối local (`16:58–17:02 29/11`), bỏ hẳn `"chưa kiểm"` khỏi giao diện → dùng **"Tham khảo thêm từ web"** (giữ đường dẫn web, không thêm câu chú thích nguồn ngoài), lập lịch câu tự do nối `CanonicalItinerary`, gia cố chống tiêm lệnh gián tiếp + test bẫy, `Pre-flight Check` 6 dịch vụ ngoài; **khi tạo đề bài cho GPT 6.2 Sol (`gửi chatgpt/`) phải viết chi tiết, rõ ràng, đầy đủ, yêu cầu phân tích/đánh giá chuyên sâu toàn bộ** (kèm mục *"Đã biết — đừng báo lại"* & *"Nên đọc"*).
- **Nhóm, Giáo trình & Công cụ:**
  - **Nền tảng:** `agy` CLI + `/swarm`, bộ nhớ `data/bo_nho_agent/` (ngoài git), Playwright MCP (`8011–8099`), **KHÔNG tạo `.agents/hooks.json`**, **KHÔNG ghi `/mnt/c`**, không gọi nhị phân `agy`.
  - **Đưa đường dẫn cho Hiếu:** luôn in đường dẫn tuyệt đối Linux **text thuần** `/home/minhhieu/hue_rag/...` — **KHÔNG** `[...](file://...)`, **KHÔNG** backtick.
  - **Luật nền bất biến:** `e5-small` + 10 đoạn, câu khẩn cấp ngoài phạm vi, việc deterministic do code làm, `date` cho giờ trong file, repo public không lộ `data/`/`*sealed*`/`.env`/dự án khác.

## 5. Bật hệ thống và kiểm

`scripts/bat_he_thong.sh` (Qdrant `:6335` `9.540` điểm, nạp `.env`, uvicorn `:8010`, `SẴN SÀNG`). Kiểm: `guides/RUNBOOK_BAN_GIAO.md` §0–3. Python luôn `uv run …` trong `backend/`; hook git: `git config core.hooksPath .githooks`.

## 6–7. Nhật ký & Cách giữ trang này

Nhật ký trong ngày: `session_prompt/CURRENT_HANDOFF.md` & `report_agent/2026-11-29/TONG_HOP.md` (cũ hơn: `session_prompt/archive/`). Giữ trang này `< 24.000 B`, cập nhật mục 4 ngay khi có quyết định mới (có giờ `date`).
