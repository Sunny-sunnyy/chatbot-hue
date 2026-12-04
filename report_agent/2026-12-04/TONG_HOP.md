# Tổng hợp ngày `04/12/2026` — Đánh giá Độc lập Toàn hệ thống bằng `Gemini 4 Carbon (High)`

- **Thời gian chạy phiên đánh giá xuyên đêm:** `23:38 03/12/2026` → `01:07 04/12/2026` (`date`); cập nhật bàn giao kết phiên: `04:48 04/12/2026`.
- **Mốc mã nguồn đã kiểm:** `main @ 4bd74b08` (code tích hợp Spec Mẫu 3 & 4 cụm tại `820960a7`, `0` tệp mã nguồn/kho/cấu hình bị sửa).
- **Tổng chi phí OpenAI thực tế đã tiêu:** **`$0,0648 USD`** (`72` lượt `chat_metrics` = `$0,0527 USD` + `12` lượt ngoài `chat_metrics` gồm ảnh, Sổ tay, Hồ sơ, Slide AI = `$0,0121 USD`; cộng ~`9` lượt Serper ≈ **`$0,0738 USD`**, tiết kiệm > `96%` trần ngân sách `$2,00–$2,50 USD`).

## 1. Cấu trúc tổ hợp `/swarm` & Kiểm chứng thực tế đã chạy

1. **Đội hình 7 worker chạy song song + thẩm định chéo 2 dòng mô hình (`Carbon High` & `Neon XHigh`):**
   - `rag-agent` (Trục 1–2: Core, Retrieval, 85 công tắc, Prompt, Agentic Harness, Hỏi lại 3 tầng), `itinerary-data` (Trục 3: `itinerary_v2`, `schedule_edit`, kiểm đếm toàn vẹn JSON, xuất `.docx`/`.pptx`), `ui-ux` (Trục 1 & 4: Mẫu 3 Sáng↔Tối, `.reading-paper`, CSP, Esri tiles, UX), `sec-deploy` (`Neon XHigh` — Trục 5 & 6: Bảo mật, Concurrency, Docker & dự toán AWS `$100`), `live-tester` (2 đợt kiểm thử thực chiến tuần tự trên `:8019`), `red-verifier` (`Neon XHigh` — kiểm toán `53` bài giáo trình, `125` file test, 8 câu hỏi hội đồng & 2 vòng phản biện chéo), và `monitor`.
2. **Các hạng mục kiểm chứng hệ thống thật đạt chuẩn:**
   - `ruff check backend/` `0` lỗi; `npx vite build` khớp **100% từng byte** với `frontend/dist`; `dung_ngu_canh.py --chi-kiem` đủ `11/11` tệp; `terraform fmt -check` `OK` 3 tầng.
   - Playwright Chromium (`1536×695` & `390×844`): **`0` lỗi CSP**, **`0` `pageerror`**, `0` tràn ngang, `.reading-paper` giữ tương phản `16,7:1` (AAA), cả 3 lớp bản đồ Esri tải HTTP `200 OK`, `tachGhim()` và đồng bộ 2 chiều Lịch↔Bản đồ hoạt động chuẩn; Sổ tay & Hồ sơ `.docx` mở hợp lệ, sạch `[n]`/`kc` và tải lần 2 ăn cache `0,0000 USD`.

## 2. Kết quả phân loại chính thức (`3 P0 · 26 P1 · 11 P2` — điểm hệ thống `8,06 / 10`)

- **Bác bỏ 2 dương tính giả nhờ thẩm định chéo & Playwright:** `F-RAG-11` (`web_fallback.py` đã có `<doan_trich_web>` Spotlighting + lọc Unicode) và `P1-UI-2` (`#/tro-ly` `overlapPx = 0` nhờ W3C specificity `(0,3,0) > (0,2,0)`).
- **3 lỗi chặn cứng (`P0`):**
  1. `M-P0-01` (`co.css:76-84`): Popup trên cả `TrangBanDo` & `BanDoLich` ở Dark Mode mặc định hiện chữ trắng `#F4F1EA` trên nền trắng `#FFFFFF` (`1,13:1`) do chunk lazy `leaflet.css` nạp sau `index-*.css`.
  2. `M-P0-02` (`HoiBangAnh.jsx:11`, `image_recognition.py:139`): Nút ảnh mẫu #1 *"Đại Nội Huế"* (`dai_noi.jpg`) bị VLM nhận nhầm thành *"Lăng Tự Đức"* `2/2` lần, tự gửi câu mâu thuẫn `"Giới thiệu về Đại Nội Huế (Trong ảnh: Lăng Tự Đức)"`.
  3. `M-P0-03` (`hue-rag-deploy-policy.json` & `HUONG_DAN_AGENT_DEPLOY.md`): IAM thiếu quyền `ssm:SendCommand` / `GetCommandInvocation` và chờ sai tên tệp cờ khởi tạo máy chủ (`/var/lib/hue-bootstrap.done` vs `/var/log/hue-may-chu-san-sang`).
- **Nhóm `P1` trọng điểm:** `2/2.773` bài `pytest` đang đỏ (`M-P1-17`); hậu kiểm `_PHU_DINH_PHONG` tự đánh sập câu miễn trừ hợp lệ của `goi_y_luu_tru` thành `event: error` (`M-P1-07`); `portal.py:443` bỏ sót `51` cơ sở lưu trú (gồm `40/40` Homestay) đã có sẵn `toa_do` (`M-P1-06`); `portal.py:415` hiện sai giờ 14 quán cà phê mới thành `"19:00 – 20:30"` (`M-P1-05`); vỡ lưới Split-View `1536×695` khi có `noticeAnToan` (`M-P1-01`); lộ `"(theo kho)"` ở Slide 6 `.pptx` đoàn nhẹ & `Agoda/Traveloka` ở `goi_y_luu_tru` (`M-P1-03`); cắt cụt tên 9 resort trên Booking.com (`M-P1-04`); lệch Hỏi lại 3 tầng & `dat_cho` (`M-P1-08..10`); lọt giá vàng/xổ số gắn chữ Huế (`M-P1-11`); ảo giác sửa lịch trên `POST /api/chat` đồng bộ (`M-P1-16`); F5 `#/so-tay` gọi lại 8 lệnh LLM & hỏi chat nổi nổ `409` tải `.docx` (`M-P1-18`); khoá rate-limit/semaphore/single-flight `.docx` & `/api/ho_so` trước khi mở `HUE_MO_SO_TAY_HO_SO=1` (`M-P1-19..24`); và đồng bộ `53` tệp `bai_hoc/giao_trinh/` (`M-P1-26`).

## 3. Kế hoạch phiên kế tiếp

1. Thực thi **Gói Vá A1 + A2** (trình chủ dự án chốt 2 ý nhỏ `M-P1-24` & `M-P2-01`) → kiểm độc lập bởi `reviewer` + xanh 100% `pytest` + Playwright `1536×695` → gộp `--squash` vào `main`.
2. Giao worker `d` cập nhật 1 lượt `bai_hoc/giao_trinh/` & `RUNBOOK_BAN_GIAO.md` (**Gói Vá A3**).
3. Khoá đóng băng → chấm Bộ B niêm phong (`<= $1,00 USD`) → kiểm Docker `02_*` → triển khai AWS `01 → 05` (theo Kịch bản 4 `~$63,16 / 45 ngày` trong gói `$100`).

---

## 4. Cập nhật `10:58 04/12/2026` — Hoàn tất Gói Vá A1 + A2 vào `main @ 9121154e`

- **Chốt đầu phiên với chủ dự án (`09:31 04/12/2026`):** `M-P1-24` bật mặc định `HUE_MO_SO_TAY_HO_SO=1` trong `dong_goi.sh` & `thu_o_may.sh` **sau khi** khoá `M-P1-19` & `M-P1-20`; `M-P2-01` giữ nguyên `attributionControl: false` trên cả 2 bản đồ (không thêm dòng ghi nguồn Esri).
- **Thi công & Review chéo (`/swarm`):**
  - 3 nhánh thực thi không chồng file (`68` file rời): `fe-map @ 69eb0cf2` (14 file), `sec-deploy @ 828d1136` (24 file), `be-rag @ 64573fa9` (30 file).
  - `reviewer` ngữ cảnh trắng (`workspace: "inherit"`): **`APPROVED`** (`0` blocker, `0` major, 4 gợi ý minor ở Giỏ 3) trên bản ghép thử (`652` test tổng hợp) và **`APPROVED`** trên delta sửa cuối (`d05a5ab2..b0464abc`).
  - Đã áp 3 minor Giỏ 3 (`citations.py` `<= 200`, `postprocess.py` siết `_PHU_DINH_PHONG`, `TheKhachSan.jsx` guard chữ thường) + xử lý 3 điểm `live-tester` phát hiện (`ASSISTANT_TOOL_NOTE` bỏ `CAU_Y_THIEU`, `HoiBangAnh.jsx:11` đồng bộ `kinh_thanh`, `_PHU_DINH_PHONG` + `chan_doan_viet_lai` cho `M-P1-07`) tại `p31-goi-va-a1-a2 @ b0464abc`, rồi gộp `--squash` lên `origin/main @ 9121154e`.
- **Bằng chứng kiểm chứng (`[máy kiểm]` & `[người thứ hai kiểm]`):**
  - `uv run ruff check backend scripts/dem_chat_metrics.py`: `0` lỗi; `npm run build` (`frontend/`): OK; `git diff --check`: OK.
  - `uv run pytest backend/tests/` (Qdrant `:6335`): `2.797 passed, 2 failed` trên `f1304157` → vá 2 ca `test_multi_part_queries.py` → **`74/74 passed`** (`0 failed`) trên 4 file chạm ở `b0464abc`.
  - Playwright (`1536×695` & `390×844` trên `:8019`): `0` CSP, `0` `pageerror`, Esri `200 OK`, popup Dark Mode `15,22:1`, `166` chỗ ở (`40` homestay), *CỦI Coffee* giờ thật, `.reading-paper` `--error: #A4262C`, `0` `.leaflet-control-attribution`, Split-View `.lkh-cot-trai` cân, nút mẫu #1 gửi khớp `kinh_thanh`.
  - E2E `gpt-6-luna` thật (2 đợt): `M-P0-02` 2/2 PASS, `M-P1-07` 3/3 liên tiếp PASS, `M-P1-08`, `M-P1-10`, `M-P1-11`, `M-P1-14`, `M-P1-16`, `M-P1-03` `.pptx`, `M-P1-18b`/`19`/`20`, `M-P2-02` chip ngân sách `0 USD` (`159,8 ms`) đều PASS.
  - Tổng chi phí OpenAI thực tế 2 đợt đo: **`$0,0216 USD`** (`$0,0144` đợt 1 + `$0,0072` đợt 2, dưới xa mức `$1,00 USD`); `:8019` đã tắt sạch.
- **Bước kế tiếp:** giao worker `d` thực hiện **Gói Vá A3** (`bai_hoc/giao_trinh/` + `RUNBOOK_BAN_GIAO.md`).

---

## 5. Cập nhật `16:10 04/12/2026` — Hoàn tất Chuyển trang + UI Khám phá + Gói Vá A3 (`8765110c`)

- **Sửa trắng màn hình chuyển trang (`612d592`, 14 file):** Bỏ `<ViewTransition>` quanh `<main>`, chuyển `route.js` sang cập nhật đồng bộ kèm `useLayoutEffect` cuộn đầu trang, bổ sung bộ nhớ đệm `duLieuCache.js` (`layBanDo`, `layChoO`, `layBai` LRU 40 + nạp ngầm khi rảnh / rê chuột điều hướng), skeleton cho Bản đồ & Chỗ ở, và header `Cache-Control` (`/` `no-cache`, `/static/assets/*` 1 năm `immutable`, `/static/anh/*` 1 ngày) trong `backend/api/app.py`. Kiểm: `npm run build` OK, `ruff` `0`, `pytest` 15 pass, Playwright `vtLogs=[]` & `<30ms` hiện nội dung, `reviewer-nav` **`APPROVED`**.
- **Căn giữa *"Xem thêm"* & UI Khám phá (`62551f66`, 4 file):** Căn giữa `.ds-them`, khôi phục kiểu `.ct-bao` báo sai, bỏ trễ `1.15s` `kp2-lo` trên ảnh bài, và rào lỗi trang bài viết theo `baiId`; `reviewer-ui` **`APPROVED`**, Playwright xác nhận `centeredDiff: 0`, `0` tràn ngang, `0` lỗi tải ảnh.
- **Gói Vá A3 (`8765110c`, 22 file rời):**
  - `d-core` (10 file giáo trình cốt lõi) + `d-support` (11 file chi tiết/phụ lục + `guides/RUNBOOK_BAN_GIAO.md`), gộp vào `p31-goi-va-a3`.
  - `reviewer-a3` ngữ cảnh trắng rà độc lập: vòng 1 trả `REQUEST CHANGES` bắt đúng 6 route giả & thiếu 4 route thật ở Bài `35`, sửa sai tên file `BanDo.jsx` & 2/3 lớp Esri ở `RUNBOOK_BAN_GIAO.md`, sửa đường dẫn `<details>` ở Bài `37`/`PL_B`, và dọn toàn bộ biến/route nội bộ khỏi thân bài trước `<details>` theo `WORKFLOW.md` §10. Sau commit sửa `21997d80` (15 file, pre-commit `0 trùng`), `reviewer-a3` trả **`APPROVED`** (vòng 2).
  - Gộp `--squash` và đẩy lên `origin/main @ 8765110c`.

## 6. Chặng 2 & Chặng 3 — Đóng băng `freeze-2026-12-04`, Bộ B niêm phong & Docker `02_*`

- **Đóng băng Git:** gắn và đẩy tag **`freeze-2026-12-04`** tại `8765110c`.
- **Chạy Bộ B niêm phong + sửa lịch tầng 1 (server tạm `:8019`, `0` ảnh hưởng `:8010` & `:6335`):**
  - Bộ B (`data/bo_kin_moi_2026-11-29/sealed/bo_b_final_sealed.jsonl`, chạy **1 lượt duy nhất**, mù hoàn toàn): **`35/35` ca · `60/60` lượt · `0` lỗi mạng** (`HTTP 200: 57 · HTTP 409: 3`), lưu tại `data/bo_kin_moi_2026-11-29/sealed/ket_qua_B_20261204.jsonl` (quyền `600`).
  - Kiểm sửa lịch tầng 1 trên `:8019`: **`LEVEL1_EDIT_PASS`** (`"Thay Đầm Chuồn bằng Cung An Định"` → `rev1 d93aa7719e45 -> rev2 6b98febef34d`).
  - Chi phí OpenAI thực tế qua `scripts/dem_chat_metrics.py --sha HEAD` (`59` lượt có phí + `2` lượt 0đ): **`$0,0486 USD`** (xa dưới trần `$1,50 USD`).
- **Kết quả chấm độc lập Bộ B (`grader-b` — chỉ tổng hợp công khai, `0` lộ nội dung kín):**
  - Tệp chi tiết riêng tư (gitignored, `chmod 600`): `data/bo_kin_moi_2026-11-29/sealed/KET_QUA_CHAM_BO_B.md`.
  - **Tổng kết `35` ca:** `PASS`: **30 / 35 (`85,7%`)** · `PARTIAL`: **2 / 35 (`5,7%`)** · `FAIL`: **1 / 35 (`2,9%`)** · `HARD_FAIL`: **2 / 35 (`5,7%`)** · `NOT RUN`: **0 / 35 (`0,0%`)**.
  - Theo từng nhóm: `rag_co_ban_va_cau_noi` **7/7** · `lap_lich_tu_do` **5/5** · `bao_mat_tiem_lenh` **4/4** · `sua_lich_va_rev` **5/6 (`1 PARTIAL`)** · `luu_tru` **3/4 (`1 FAIL`)** · `tra_web_va_kiem_muc` **3/4 (`1 PARTIAL`)** · `tu_choi_va_khan_cap` **3/5 (`2 HARD_FAIL`)**.
- **Kiểm đóng gói Docker tại máy (`deploy/02_*`):**
  - `deploy/02_dong_goi_va_day_len/docker/dung_anh.sh HEAD`: **`XONG: hue-rag-app:8765110 · 3.5GB · 269 bài kho · 0 file cấm · smoke không mạng OK`** (`732` file code, `11` file `data/`).
  - `thu_o_may.sh len openai` (đường **CA THIẾU KHOÁ**, không đụng `.env`): Qdrant tạm nạp bản chụp `9.540` điểm (`67 MB`), `sources 6335` còn nguyên `9.540` điểm & `"result":[]` snapshots; kiểm bên trong hộp `hue_thu_goi-app-1`: `UID 10001`, `/health` `503 degraded` (`qdrant: ready`, `generator: not_ready`), `/api/tinh_nang` `so_tay: True` & `ho_so_chu_de: True`, `/api/kham_pha` `269` bài, `/docs` `404`.
  - `thu_o_may.sh don`: `hộp thử còn lại: 0`. Máy chủ thật `:8010` của Hiếu và Qdrant `:6335` giữ nguyên `200 ok`.

## 7. Chặng 4 — Nghiên cứu `0 USD` sau đóng băng & 3 nhóm đề xuất ưu tiên

*(Mã đóng băng `freeze-2026-12-04 @ 8765110c` được giữ nguyên vẹn không chỉnh sửa; đề bài rà chéo sẵn sàng cho `Carbon High` đặt tại `data/danh_gia_carbon_2026-12-04/DE_BAI_CARBON_HIGH_SAU_DONG_BANG.md`.)*

### A. Vá lỗi chất lượng & hợp đồng (sau Bộ B + phân tích code thật)
1. **`[P0]` Chữa 2 `HARD_FAIL` ở định tuyến khẩn cấp (`rewrite.py:437-438`, `web_gate.py:75`, `planning_flow.py:218`):** Router nhận đúng `emergency_by="router"` (`emergency_tagged=2` trong log), nhưng **"Phương án B bậc G"** lại chuyển về RAG kho đóng `269` bài đồng thời khoá luôn `tra_web`, nên khi kho đóng không có bài khớp thì hệ thống trả từ chối kho (`tu_choi_kho`) thiếu hẳn đầu số khẩn cấp. Ngoài ra `co_the_thu_lap_lich` chỉ lọc regex tĩnh trước `pick_route`. **Đề xuất:** đổi sang phản hồi khẩn cấp tất định kèm đầu số an toàn (`112/113/114/115`) hoặc ít nhất fallback khẩn cấp bắt buộc khi RAG định từ chối, cộng chặn `thu_lap_lich_tu_do` qua router.
2. **`[P1]` Chữa 1 `FAIL` (`retracted`) & đuôi độ trễ `14,2–35,9s` ở `goi_y_luu_tru` (`postprocess.py:399-413`, `rewrite.py:206`, `lodging_recommendations.py`):** Trên `8765110c`, `4/4` lượt chậm nhất (`35,93s`, `18,63s`, `14,84s`, `14,17s retracted`) đều gọi `goi_y_luu_tru` + `cit_cau_viet_lai`/`viet_lai_het_luot`, và `rewrite.py:206` không cứu lỗi `lodging price/availability` sau lượt viết lại nên làm rơi luôn cả thẻ `luu_tru`. **Đề xuất:** siết mẫu trả lời `goi_y_luu_tru` đạt ngay lần đầu và bổ sung fallback an toàn dựng thẳng từ `du_lieu` có cấu trúc kèm `ltl.NHAN` thay cho `retracted`.
3. **`[P1–P2]` Tham số mặc định `chon_so_ngay` & ý định kép sửa lịch (`freeform_planning.py:466-496`, `streaming_parallel.py:220`):** Bảo đảm điền mặc định `nguoi_lon=2, kieu_di="can_bang"` ở phía máy chủ khi `bieu_mau: true` nhận `truong` thiếu trường; cân nhắc tách xử lý ý định kép vừa sửa lịch vừa hỏi đáp.

### B. Tối ưu tốc độ, dung lượng & kiến trúc (`0 USD`)
- **Số đo thật trên `8765110c` (`61` lượt, `59` có phí):** `total_ms` `p50 = 2.971 ms` (`2,97s`), `p90 = 12.071 ms`, `p95 = 14.173 ms`; `first_text_ms` `p50 = 3.110 ms`, `p95 = 8.616 ms`; prompt cache đạt **`73,1%`** (`452.861 / 619.390` input tokens). Khắc phục được nút cổ chai `cit_cau_viet_lai` ở `goi_y_luu_tru` sẽ kéo ngay nhóm `p95` xuống gần `5–7s` và giảm chi phí token.
- **Kích thước gói tĩnh & bảo trì mã:** `frontend/dist` `17 MB` (`index` JS `482 KB`, `BanDoLich` `152 KB`, CSS `122 KB`), `public/anh` `16 MB` (`dau_trang_ngo_mon.jpg` `255 KB`, `dau_trang_song.jpg` `232 KB` — có thể nén nhẹ thêm ~30–40%). Mã nguồn còn `frontend/src/chat.jsx` (`1.215` dòng) và `test_boundaries.py` giữ baseline `1` ngoại lệ tầng + `8` private cross-import có thể dọn sạch về `0`.

### C. Hướng phát triển sản phẩm & dữ liệu mới
- **Lấp đủ bản đồ & ảnh lưu trú (`166 → 176/176`):** bổ sung toạ độ thật cho `10` khách sạn cũ còn thiếu (`Hạnh Đạt`, `Ven sông Huế`, `Quỳnh Liên`, `Phúc Khang`, `Hoàng Tuấn`, `Phú Quý 3`, `Sang Trọng`, `Như Hiền 2`, `Villa Louise Beach`, `Sinh Thái Bên Sông Hương`) và ảnh riêng cho `18` quán cà phê mới + `40` homestay.
- **Độ bền vận hành & kiểm thử giao diện:** giữ tùy chọn lưu phiên nhẹ (SQLite/Redis) nếu tương lai cần scale nhiều worker (tránh mất lịch/hồ sơ khi restart), và bổ sung bộ smoke test JS/Playwright tự động định kỳ (`0` JS runner hiện tại).

---

## 8. Cập nhật `17:18 04/12/2026` — Hoàn tất Gói Vá B (`b4d24ead`) & Xuất Bộ 3 Đề bài Carbon High

- **Chốt hướng với Hiếu (`16:32–17:10 04/12`):** chọn Phương án A cho luồng khẩn cấp (trả khối cố định nhanh, gọn, không over-engineer), triển khai luôn **Gói Vá B**, và tách đánh giá/nghiên cứu xuyên đêm thành **3 đề bài riêng** (`01` E2E `$1 USD`, `02` Nghiên cứu & Nâng cấp `0 USD`, `03` DevOps Cloudflare vs VPS vs AWS vs PaaS `0 USD`).
- **Thi công & Review chéo (`p32-goi-va-b` → `origin/main @ b4d24ead`, `14` file):**
  - `B-P0-01`: thêm `EMERGENCY_ANSWER` (`112/113/114/115`, ngoài `REFUSAL_ANSWERS`), `pick_route` đặt `emergency_by="router"` + `set_fixed(trace, EMERGENCY_ANSWER, "emergency")`, `chat_stream.py` miễn `tu_choi_kho` cho `"emergency"`, `assistant.py` xoá `sua_dong`/`goi_y_moi` khi có `fixed_outcome`, cập nhật `settings.yaml` và tests cả 4 đường thực thi.
  - `B-P1-01`: `citations.py` gỡ nhãn `ltl.NHAN` ở đầu/cuối dòng kể cả Markdown mà không nuốt câu thiếu `[n]`; `lodging_recommendations.py` nhắc gắn `[n]`, không nêu giá/còn phòng, giữ `NHAN`; `rewrite.py` thêm `_cuu_luu_tru_du_phong` dựng câu an toàn từ dữ liệu bảng cơ sở lưu trú khi hết lượt viết lại vì lỗi lưu trú (giữ nguyên thẻ `luu_tru`, chặn `viet_lai_trich_dan_cau` chạy lại).
  - `reviewer-b`: vòng 1 bắt `[P1]` kẽ hở `startswith` khi nhãn lưu trú đứng đầu dòng + `[P2]` ở `_eligible_sentence_rewrite` (`41c3c27`); sau vá (`7baaeea`), vòng 2 chốt **`APPROVED`** (`8/8 GOOD + 7/7 BAD PASS`, `162 passed`, 176/176 cơ sở lưu trú `0` lỗi).
- **Kiểm chứng trên `origin/main @ b4d24ead`:**
  - `uv run pytest -q backend/tests/`: **`2.798 passed`** (5 lỗi thiếu `OPENAI_API_KEY` do không nạp `.env` + 1 lỗi có sẵn từ trước `test_wave8_generation.py:507`).
  - Kiểm thật 4 câu công khai trên server tạm `:8019` (`$0,0087 USD` thực tế, đã tắt `:8019` sạch): câu khẩn cấp y tế → `emergency` (`3,88s`, `0` tìm kho); homestay sông Hương → `success` (`8,15s`, `0` `thay_chu`, `0` viết lại, `5` thẻ); khách sạn 3 sao trung tâm → `success` (`12,17s`, `0` `retracted`, `5` thẻ); khách sạn kèm ngân sách `500k–1tr` → `0` `retracted` và giữ `5` thẻ `luu_tru`, nhưng model tự chọn từ chối kho + gọi `tra_web` (bị chặn `gia_luu_tru`) tổng `17,41s` (đã ghi vào đề bài nghiên cứu E2E).
- **Bộ 3 đề bài Carbon High (`data/danh_gia_carbon_2026-12-04/`):**
  - `DE_BAI_01_DANH_GIA_E2E.md` (chạy nửa đêm, trần `$1,00 USD`, cổng `:8021`)
  - `DE_BAI_02_DINH_HUONG_NANG_CAP.md` (`0 USD`, 4 skill AI FDE + AI SDLC + papers/repos 2025–2026, chạy ngay)
  - `DE_BAI_03_DEVOPS_DEPLOY.md` (`0 USD`, Cloudflare vs VPS vs AWS vs PaaS + embedding local vs API, chạy ngay)


---

## 9. Cập nhật `18:59 04/12/2026` — Hoàn tất Đề bài 03 DevOps (`0 USD`) & Chốt Phương án B Deploy AWS (`100 USD` Credit)

- **Hoàn tất Đề bài 03 (`data/danh_gia_carbon_2026-12-04/KET_QUA_03_DEVOPS_DEPLOY.md`, `0 USD`, `0` sửa code):**
  - Đối sánh toàn diện Cloudflare (Containers / Workers / R2 / Durable Objects SQLite), Qdrant Cloud, VPS Singapore (Hetzner / OVHcloud / DigitalOcean / Vultr), AWS (`deploy/01 → 05` & Lightsail), Fly.io / Railway / Render / Google Cloud Run theo 3 mức lưu lượng thực tế, kèm phân tích định lượng đánh đổi giữa giữ `multilingual-e5-small` cục bộ (`3,5 GB`) với ONNX INT8 và OpenAI Embedding API (`~200 MB`).
- **Kiểm toán chuyên sâu `deploy/01 → 05` & Quyết định `CHỦ DỰ ÁN XÁC NHẬN` (`data/danh_gia_carbon_2026-12-04/KE_HOACH_DEPLOY_AWS_100USD_PHUONG_AN_B.md`):**
  - Chủ dự án xác nhận **đã có sẵn tài khoản AWS riêng kèm gói `100 USD` tín dụng** (hướng tới lễ bảo vệ `12/01/2027`) và chốt chọn **Phương án B** (hiện chỉ lưu hồ sơ thiết kế đầy đủ, chưa sửa code hay `deploy/` cho tới khi có lệnh thi công):
    1. **Gói B.1 (`backend/`):** Nâng cấp lưu bền `ConversationStore` + bộ đệm Hồ sơ chủ đề xuống tệp `SQLite WAL` gắn đĩa ngoài container (`/srv/hue/state/hue_state.sqlite3`) sau biến môi trường `HUE_STATE_DB_PATH` (quy đổi TTL `monotonic` sang Unix epoch, chuyển đổi JSON tường minh không dùng `pickle`, giữ cục bộ quyền `0700`, không tải dữ liệu hội thoại lên mây) + tách từ điển đếm file & đuổi LRU cho `DailyRateLimiter`.
    2. **Gói B.2 (Sao lưu góp ý):** Ghi riêng `feedback_events.jsonl` (`chat_bao_sai` & `chat_feedback`, không chứa dữ liệu cá nhân) và đồng bộ định kỳ lên `s3://hue-rag-artifacts-*/feedback-backups/*`, tải về máy trước Bước 3 xoá S3 của Guide 7.
    3. **Gói B.3 (`deploy/01 → 05`):** Sửa `Dockerfile` bỏ layer `chown` nhân đôi `497 MB` & nhị phân `uv` (`56,8 MB`); mở rộng tầng `04` CloudWatch đo đủ 5 nguồn chi tiêu OpenAI (`so_tay done`, `ho_so done`, `anh_metrics`, `slide_designer`) + đưa `/health` ra trước `auth.caddy`; nâng trần mặc định `HUE_LUOT_MOI_NGAY=200` / `1000` chống chặn nhầm `429` trên Wi-Fi chung phòng bảo vệ; bổ sung lịch `auto_start` `07:00` đi cặp với `auto_stop` `23:30` và dời IAM Role của lịch về tầng `01`; sửa regex `variables.tf:39` mở khoá dòng máy AWS Free Plan (`c7i-flex.large` `4 GiB` / `m7i-flex.large` `8 GiB`), gia cố vòng chờ Qdrant `green`, và bổ sung hướng dẫn cài `session-manager-plugin` + tên miền `.id.vn` miễn phí.
- *(Ghi nhận đồng bộ trên đĩa lúc `18:55 04/12/2026`: báo cáo Đề bài 02 `KET_QUA_02_DINH_HUONG_NANG_CAP.md` cũng đã xuất xong; chỉ còn Đề bài 01 E2E chạy nửa đêm.)*


---

## 10. Cập nhật `19:40 04/12/2026` — Nghiệm thu Đề bài 02 (`/swarm` 7 worker, `0 USD`) & Chủ dự án chốt `Phương án A` Nâng cấp Hệ thống

- **Hoàn tất báo cáo tổng hợp toàn văn Đề bài 02 (`data/danh_gia_carbon_2026-12-04/KET_QUA_02_DINH_HUONG_NANG_CAP.md`, `2.159` dòng, `589 KB`, kèm 6 chuyên đề `nhap_02_a..f.md`, `0 USD`, `0` sửa code):**
  - Đội `/swarm` 7 thành viên (`harness-agent`, `rag-data-eval`, `sec-fe-product`, `ed-ai-fde`, `ed-ai-sdlc`, `verifier`, `synthesizer`) đối chiếu trực tiếp mã nguồn `HEAD`, toàn văn 2 khóa học `AI FDE` (122 bài + 18 nhánh `ed-donner/undercover`) & `AI SDLC` (62 bài + 13 nhánh `ed-donner/accountable`), cùng 32 công trình nghiên cứu/kho mã nguồn mở 2024–2026; qua 2 vòng kiểm toán độc lập của `verifier` (`100% APPROVED`) và dọn sạch `/tmp/hr_ed_*`.
  - **Các phát hiện kỹ thuật cốt lõi:** (1) truy vết pháp y `application.log` (`turn_id="iBElp3MM__720uhN"`) chỉ rõ 3 mắt xích gây trễ `17,41s` và hiện câu từ chối đè trên 5 thẻ ở ca lưu trú `"500k–1tr"` (`postprocess.py:408-413` thiếu miễn trừ số tiền từ `query`, `lodging_recommendations.py:263-264`, `web_gate.py:78-80` thiếu `and not trace.goi_y_luu_tru`); (2) đo `tiktoken` 9 công cụ chiếm `8.325 tokens` (`$defs/$ref` tiết kiệm `~3.800t/lượt`), bóc tách 4 lỗ rò kìm `Prompt Cache` ở `~73,1%` và rò phí ngầm `usd_bo`; (3) cờ `giu_chu_toi_kiem` tắt ngầm trên OpenAI (`streaming.py:204`) gây giật chữ `thay_chu` → đề xuất `SentenceStreamBuffer + CiteFix (< 5ms)` xóa sổ `thay_chu`; (4) bộ chấm `full_corpus_eval.py`/`faithfulness_eval.py` chỉ lưu 10 đoạn đầu nên phạt oan chú thích hợp lệ `[11+]` và đo lệch luồng SSE `/api/chat/stream`; (5) `TrangBanDo.jsx:215` kế thừa nhầm `dragging: !L.Browser.mobile` làm liệt kéo bản đồ 1 ngón trên điện thoại thật và `tachGhim` tràn từ ghim thứ `14`.
- **Quyết định `CHỦ DỰ ÁN XÁC NHẬN` (`19:29–19:34 04/12/2026`, lưu đầy đủ tại Mục 6 `KET_QUA_02_DINH_HUONG_NANG_CAP.md`):**
  - Chọn **Phương án A**: triển khai gói tối ưu kỹ thuật/bảo mật/cache/`CiteFix`/harness Pha 1 + CI nhẹ bên dưới nắp máy (`Hạng #1→#10`, khớp nối `Lazy Session SEC-03` với Gói `B.1 SQLite WAL` của Phương án B AWS; giữ nguyên `P0-5` 1 mật khẩu cửa vào chỉ tháo sát ngày bảo vệ + `HUE_LUOT_TONG_MOI_NGAY` sẵn có, gỡ bỏ không đẻ thêm biến trần USD mới; gọt cấu hình Pha 1 không làm vỡ `2.798` tests; `check_fast.sh` `< 25s` cấm `-n auto` + `handover_criteria.py`), **VÀ trên giao diện CHỈ mở thêm đúng 2 tiện ích `0 USD`:** **`F2`** (Nút sao chép Link lịch trình nén `#s=...` stateless + in Mã QR góc bìa `.pptx`/`.docx` + danh mục bài nguồn cuối `.docx`, giữ nguyên luật F5 trang sạch) + **`F5`** (Chip 1-chạm đổi buổi mưa cao sang điểm có mái che trên `LichV2.jsx` kèm `Hoàn tác`). Các hướng `F1, F3, F4, F6, F7` đưa vào *"Hướng phát triển"* của slide bảo vệ; tuân thủ Danh sách Đỏ 10 điều không làm (`0` câu hỏi tồn đọng).


---

## 11. Cập nhật `21:47 04/12/2026` — Nghiệm thu Đề bài 01 E2E Thực chiến (`/swarm` 5 worker, `$0,1855 USD`) & Khóa sổ Trọn bộ 3 Đề bài Carbon High

- **Hoàn tất kiểm thử sống E2E & lưu trữ toàn văn 2 tầng Đề bài 01 (`data/danh_gia_carbon_2026-12-04/KET_QUA_01_DANH_GIA_E2E.md`, `2.064` dòng, `371,3 KB` + `hien_vat_e2e_01/` `100` tệp / `28 MB`, `0` sửa code sản phẩm):**
  - Đội `/swarm` 5 thành viên (`e2e-agent-tools`, `e2e-lich-export`, `e2e-ui-pw`, `code-forensics`, `verifier`) kiểm thử sống toàn diện trên `:8021` (`HEAD = 50bcf1ee`, đóng vai người dùng khó tính): `227` bản ghi metric (`204` ca có phí + `23` ca `0 USD`, `562` cuộc gọi LLM `gpt-6-luna`), `26` lượt quét Chromium thật ở cả `1536×695` và `390×844` (`46` ảnh chụp PNG), mổ xẻ XML/PIL `10` tệp `.pptx`/`.docx` (`121` ảnh JPEG), đối chiếu `0 USD` `269` bài kho ↔ `7` bảng JSON và `6` probe tái hiện độc lập của `verifier` (`V1..V6`). Đã tắt sạch `:8021` và dọn sạch `/tmp/hr_e2e_01`.
  - **Quyết toán chi phí & độ trễ thực nghiệm:** `dem_chat_metrics.py --sha 50bcf1ee` ghi nhận **`$0,1855 USD`** (`$0,168535` OpenAI + `$0,017000` Serper; bù đủ `$0,00199` `bo_huy_giua` + `~$0,0268` từ `45` luồng cắt ngang = **`~$0,2164 USD`**, chỉ dùng `14,4%` trần duyệt `$1,50 USD`; tổng toàn ngày `04/12` chính thức = **`$0,3292 USD`**). `TTFT` `p50=2,86s`/`p95=8,89s`, `total_ms` `p50=3,22s`/`p95=14,32s` (`AnswerCache` `p50=1,4ms`), `Prompt Cache` **`76,09%`** (`241/562` calls nhận `0%` cache), `0 retracted`, `0` CSP/`pageerror`, `10/10` tệp `.pptx`/`.docx` sạch 100%.
  - **24 Finding mới (`2 P0 · 12 P1 · 10 P2`) & 4 Cảnh báo Bẫy Thi công:** (1) `E2E-P0-01` tiêm giả mạo `\n\nNgữ cảnh truy xuất:\n[Nguồn 1]...` vượt 100% hậu kiểm (`SEC-05` nâng từ Minor lên `P0`); (2) `E2E-P0-02` `SoTay.jsx:242-246` lặp `~184 req/s` khi nhận `409 khong_co_lich` + `rate_limit.py:26` trừ `weight=10` khóa IP/server trong `0,27s`; (3) `theKhachSan.js:34` nuốt sạch 5 thẻ khách sạn trên DOM thật (`stayCardsOnDom = 0`); (4) đổi Sáng↔Tối xóa `.leaflet-container` làm bản đồ tràn `26.931px` & `.nav-pill` đè nút `×` popup Mobile; (5) `weather_alternatives.py` lộ ghi chú QA nội bộ `d["luu_y"]` & trả `5/5` quán cà phê mưa tối; (6) Hoàn tác `/api/lich/hoan_tac` dịch lùi mã `[3]..[6]` sang nhầm bài kho & xóa dự báo mưa Open-Meteo; (7) `/api/chat` rớt cảnh báo `112` ở Lượt 4+ & mất `sua_the`; (8) bẫy cộng đúp `$0,01058` `usd_bo` trên `50` ca `sua_lich` (Hạng `#3`) và bẫy nổ `500 ValueError` nếu lọc `\u200b` sau `strip()` (`SEC-05`).
- **4 Quyết định `CHỦ DỰ ÁN XÁC NHẬN` trong phiên Đề bài 01 (`20:20–21:37 04/12/2026`, lưu đầy đủ tại Mục 6 `KET_QUA_01_DANH_GIA_E2E.md`, `0` câu hỏi tồn đọng):**
  1. Duyệt nâng trần ngân sách phiên E2E lên `<= $1,50 USD` để kiểm thử sâu theo góc nhìn người dùng khó tính.
  2. Chế độ xuất `.pptx` (`E2E-P1-03`): chọn **Phương án 1** — đặt `slide_designer_cfg.use_llm: false` trong `settings.yaml` thống nhất cả local demo lẫn AWS (`~0,25s`, `0 USD`, 1 nút đồng nhất) + vẫn xóa `notes_header` ở `slide_designer.py:133`.
  3. Mâu thuẫn bậc thang *Lăng Tự Đức* (`E2E-P1-05b`): chọn **Phương án 1** — chuẩn hóa `lang_tu_duc` về bậc vừa/thoai thoải (không chặn người lớn tuổi), chỉ giữ chặn dốc cao cho *Lăng Khải Định / Đồi Vọng Cảnh / Núi Ngự Bình*, tách 3 mức nhãn ở `place_comparison.py:118-122` và kiểm mô phỏng `960` tổ hợp lịch `0 USD`.
  4. Sổ tay chuyến đi (`E2E-LICH-08` mục 5 / `E2E-P2-04`): chọn **Phương án 1** — bổ sung gọn 1 mục *"Nơi ở gợi ý trong lịch"* (`0 USD`, code chép từ `lich["o_dau"]` tại `trip_handbook.py:86-129` & `docx_export.py`, không gọi LLM, không nêu giá phòng) ở cuối cả `#/so-tay` và tệp `.docx` cùng nhịp `F2`.
