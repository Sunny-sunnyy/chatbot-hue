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
