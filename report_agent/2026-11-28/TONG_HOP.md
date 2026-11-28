# Tổng hợp đợt 28/11/2026 — Đợt 5 Phần A (100% Local, 0 OAuth), Đồng bộ Giáo trình & Phân tích `google-research/harness2`

**Thời gian:** 09:50 – 11:56 28/11/2026 (giờ `date`)  
**Điều phối:** Session A (`agy` CLI + `/swarm` gồm `builder`, `eval`, `verifier`, `docs`, `monitor`)  
**Phạm vi:** Triển khai và đo so cặp trước–sau toàn bộ **Đợt 5 — Phần A (100% local, 0 OAuth)** theo `data/dot5_multi_agent_2026-11-27/THIET_KE_DOT5.md` (trần OpenAI `<= 0,55 USD`, `0 USD` AWS), kết hợp đọc phân tích `google-research/harness2` (`0 USD`) và đồng bộ `bai_hoc/giao_trinh/`.

---

## 1. Kết quả gộp lên `main`
- **Gộp Đợt 5 — Phần A (`origin/p22-b-dot5a-local` @ `c493cdc1`):**
  - **Chuẩn hoá `CanonicalItinerary` (`backend/api/hanh_trinh_chuan.py`):** trích xuất cấu trúc lịch bất biến từ `lich_tu_luu`, khoá manifest ảnh tự host (`/anh/lich/`, `/anh/khach_san/`), loại bỏ toàn bộ chữ ghi công ảnh (`0%`), tách quyền sạch giữa RAG Agent, Slide Designer Agent và lớp xuất xác định.
  - **Lịch `.ics` v2 (`backend/api/lich_ics.py`, `GET /api/lich/ics`, `frontend/src/lich_ics.js` `dungIcsV2`):** thêm `VTIMEZONE Asia/Ho_Chi_Minh`, xử lý mục 1 mốc giờ (`90'`/`60'`) & không giờ (`VALUE=DATE`), thêm sự kiện nhắc nhận/trả phòng `o_dau` kèm disclaimer `"chưa kiểm giá, phòng trống"`, đưa `an_toan` lên đầu `DESCRIPTION`, thêm `URL;VALUE=URI:`, ổn định `UID` theo `{ngay_dau}-{id_muc}@tro-ly-hue`, và chặn `ngay_di = null` (`HTTP 400`).
  - **Deep Link OTA 3 sàn & Mẫu hỏi phòng (`backend/llm/luu_tru_lich.py`, `frontend/src/LichV2.jsx`, `ChoO.jsx`, `chat.jsx`, `co.css`, `tl.css`):** sinh link Booking/Agoda/Traveloka có `checkin`/`checkout`/`adults`/`children`/`rooms` qua `urlencode`/`quote_plus`, kiểm allowlist 3 host và chặn `..`/`%2e%2e` đồng bộ cả backend lẫn frontend (`linkPhongHopLe`), thêm nút **"Chép mẫu hỏi phòng"** 6 trường (`0 USD`), và vá CSS `flex-wrap: wrap` ở `.co-link` (`co.css:20`) và `.the-ks-link` (`tl.css:94`).
  - **`.pptx` v2 & `Slide Designer Agent` (`backend/api/pptx_catalog.py`, `pptx_fit.py`, `lich_pptx.py`, `backend/llm/slide_designer.py`, `routes/xuat.py`, `routes/cong.py`, `gioi_han.py`, `assistant.py`):** 3 bảng màu + 9 layout + đo tràn chữ 3 tầng + cắt ảnh trung tâm `Pillow` + trang `o_dau` + `notes_map` 2 cột + tách `Slide Designer Agent` (`slide_designer_cfg:` trước `assistant:` trong `settings.yaml`, cache theo `(itinerary_hash, theme_id)`). Đóng lỗ hổng rate-limit trên `GET /api/lich/pptx` (`use_llm=False`, `0 USD`; chỉ `POST /api/lich/pptx` chịu trọng số `3` trong `gioi_han.py`).
  - **Cấu hình & Runbook (`settings.yaml`, `deploy/docker/dong_goi.sh`, `guides/RUNBOOK_BAN_GIAO.md`):** **70 MỞ / 8 TẮT** (`xuat_nang_cao: true`, `slide_designer: true`); theo lựa chọn của chủ dự án lúc `11:25 28/11`, đặt `slide_designer_cfg.use_llm: true` để thử nghiệm xem slide AI trên máy demo, còn `dong_goi.sh` ép `use_llm: false` để bản deploy chạy chế độ code `0 USD / 0,36s`.
- **Gộp cập nhật giáo trình (`origin/p22-d-giao-trinh-dot5a` @ `6b01170b`):** `docs` cập nhật `25` file trong `bai_hoc/giao_trinh/`, `verifier` review chéo `READY` (`0` blocker/major, `A 195 · B 146 · C 266 · E 240 · F 204 · G 355 · H 214 · I 226`; không đưa Phần B chưa xây).

---

## 2. Số đo Trước–Sau & Kiểm chứng (`data/thu_dot5a_2026-11-28/KET_LUAN_DOT5A.md`)
- **Kiểm tra code & test (`c493cdc1`, sau khi build `frontend/dist`):**
  - 6 file chạm (`test_dot5a_slide_designer.py`, `test_dot5a_ics_deeplink.py`, `test_lich_pptx.py`, `test_chot_deploy.py`, `test_settings_env.py`, `test_static_ui.py`): **`45 passed`**.
  - `test_assistant_boundary.py`: **`4 passed`**.
  - `test_len_ke_hoach_v2.py` (chạy riêng với Qdrant `:6335`): **`95 passed, 1 failed`** (`test_v2_flag_needs_table_and_fails_loudly` có sẵn từ khi mở `goi_y_mua_nang: true` ở Đợt 2).
  - `git diff --check`: exit `0`; đếm cờ `settings.yaml`: **`70` `true` / `8` `false`**.
- **Cụm 1 — `.ics` v2 (`n = 20`):** bao phủ mục lịch `95,81% → 100,0%` (`191/191`, bỏ sót `8 → 0`), `VTIMEZONE` `0/18 → 18/18`, `URL;VALUE=URI:` `0/18 → 18/18`, check-in/out `o_dau` `0/18 → 17/17`, chặn `ngay_di=null` `2/2`, giữ ổn định `UID` `5/5` cặp (`13/13, 12/12, 10/10, 10/10, 19/19`).
- **Cụm 3 — Deep Link OTA & Mẫu hỏi phòng (`n = 15 + 12`):** `1/3 → 3/3` sàn (`15/15` lịch đủ ngày/khách/mẫu 6 trường), rào hai chiều `9/12 → 12/12`; Playwright cổng `8039` (`1536×695` & `390×844`) sạch `0` lỗi console, `0` thẻ xén chữ sau vá CSS, `0 px` tràn ngang mobile.
- **Cụm 2 — `.pptx` v2 & `Slide Designer Agent` (`n = 24`, A/A `n = 10`):**
  - **Baseline cũ (`28f8ea16`):** `0,0%` sạch bố cục (`277` ô tràn, `102` câu cắt `170`), `3,0` layout TB, `0,0%` trang `o_dau`, `p50/p95 = 0,108s / 0,203s`.
  - **Bản `.pptx` v2 code (`0 USD`):** **`100,0%`** sạch bố cục, **`5,95`** layout TB, **`100,0%`** `o_dau` (`22/22`), `0%` méo ảnh `>5%`, `0%` ghi công ảnh, **`p50/p95 = 0,211s / 0,358s`**.
  - **Bản `Slide Designer` `gpt-6-luna` (`POST /api/lich/pptx`):** **`100,0%`** sạch bố cục, **`6,23`** layout TB, **`100,0%`** `o_dau` (`22/22`), `23/24` LLM + `1` fallback `TimeoutError` sạch ở `20,5s`, **`p50/p95 = 17,239s / 28,676s`**, chi phí vòng 2 **`0,039778 USD`** (`0,001657 USD/deck`; tổng 2 vòng + A/A: **`0,120794 USD`** / trần `0,55 USD`). Đã soi trực tiếp 12 PDF/84 PNG và chép 3 cặp mẫu CODE vs AI tại `data/thu_dot5a_2026-11-28/mau_cho_hieu/`.
- **Nghiên cứu `google-research/harness2` (`0 USD`):** `@eval` hoàn tất `data/nghien_cuu_2026-11-28/HARNESS2_PHAN_TICH.md` từ mã nguồn thật (đã xoá `/tmp/hr_eval_harness2`).

---

## 3. Giới hạn & Việc gác lại
- Phần AI thiết kế slide (`use_llm: true`) có độ trễ `17,2s` trung vị / `28,7s` `p95` ở lần tải đầu mỗi lịch (đang mở thử nghiệm ở máy demo; lùi bằng 1 dòng `use_llm: false`, gói deploy đã ép sẵn `false`).
- Kiểm chuẩn RFC 5545 `.ics` dùng validator tự viết chặt trong test/script vì môi trường offline chưa cài được gói `icalendar` từ PyPI.
- Script `data/thu_dot5a_2026-11-28/chay_do_dot5a.py --che-do live` (nếu chạy lại sau này) cần chuyển sang `POST /api/lich/pptx` sau khi đóng `GET /api/lich/pptx` ở `use_llm=False`.
- Phần B (Google Workspace OAuth Testing mode) và Deploy AWS thật tiếp tục gác sang phiên sau.

---

## 4. Bổ sung chiều – tối 28/11/2026 (cập nhật lúc `22:47 28/11/2026` trước khi kết phiên)

### 4.1. Đợt 6 — Toàn diện Local 100% (`76f65ff3` + giáo trình `b7d65994`, `0,346181 USD` OpenAI)
- **GIỮ & BẬT:** `goi_y_luu_tru: true` (`9/10` dương kèm `NHAN` + 3 link OTA, `6/6` âm/đối chứng sạch, `F1 = 0,875 >= 0,85`, `0` vi phạm bão/lũ và bịa giá phòng), vá gốc `vl_01` (`0` gọi nhầm `thoi_tiet`), SSE `status` theo từng công cụ + 2 nút tải PowerPoint (*Tải nhanh* / *Tải bản AI*, Playwright `1536×695` & `390×844` đạt `0` lỗi).
- **Soi trọn Golden `176` câu:** `156/158 = 98,73%` trong phạm vi, `18/18` từ chối ngoài phạm vi, `89,99%` trung bình bám nguồn (`125/156 = 80,13%` chặt), gom `9` ca lỗi thật vào `data/thu_dot6_2026-11-28/BAO_CAO_LOI_GOLDEN_176.md`; mở đợt phản biện gửi GPT 6.2 Sol (`gửi chatgpt/2026-11-28/DE_BAI_6_2_SOL_LOCAL_100.md` → nhận `KET_QUA_6_2_SOL.md`).
- **Đóng / Giữ bản cũ sau đo A/B:** `doi_chieu_mau` (`6.1`: giảm FP `11/18 → 5/18` nhưng tụt top-1 `49/55 → 45/55`, `p50 2,61s → 5,58s`, giữ `mac_dinh`); `tinh_ve_va_gio_tham_quan: false` (`6.3a`: `tim_kho` đã `14/14`, `F1 = 0,500`, `+7,8%` USD); giữ RRF (`92,04%` > `dense_only 90,45%`). Đóng hẳn Phần B OAuth & Google Cloud Vision API.

### 4.2. Đợt 7 — Vá tích hợp `P0–P18` & Tối ưu `gpt-6-luna` + Ảnh 0 GPU (`1e79ea0a` + `314d3533`, tổng đo `0,996905 USD` OpenAI, `72 MỞ / 9 TẮT`)
- **Nhịp 1 (`1e79ea0a`, `0 USD`, `b_dot7_cum1.md` / `e_review_dot7_cum1.md`):** vá trọn `P0–P18` trừ `P5` — 5 lỗi an toàn (`P0` `"sạt"` giữ chặn `vl_01`; `P1` khoá ngược lưu trú & mưa/nắng khi bão/lũ kể cả đảo thứ tự/chạy lại + `cho_kiem`; `P2` mưa `>= 100mm` khi `ngay=None`; `P8` hoàn tác giữ `an_toan` `112` giao diện/PPTX/Sổ tay; `P18` Hồ sơ giữ đủ cảnh báo khi 1 ý trích nhiều bài) và 9 lỗi dữ liệu/UI (`P3+P4+P11` thẻ lưu trú JSON + OTA + `da_noi_hang` + chống bịa giá; `P9` Slide AI hậu kiểm `overview_summaries` & `day_number`; `P10` `.ics` UID theo `lich_id`; `P12` `xin_cong_cu_da_an`; `P13+P14` tách cache PPTX nhanh vs AI & `409`; `P15` xoá bước tìm cũ; `P17` sync fallback Hồ sơ; `P6` `429` hỏi ảnh; `P7` bảng Markdown SSE; `P16` ngưỡng runbook). Kiểm `15/15` test mới + `65+97` offline + `295` Qdrant (8 file) + Playwright `1536×695`.
- **Nhịp 2 (`314d3533`, `0,996905 USD` = Đợt 2A `0,258459` + Đợt 2B `0,738446`; `KET_QUA_NHIP2A.md` + `KET_QUA_NHIP2B.md`; kiểm `200` offline + `308` Qdrant / 12 file):**
  - **Mũi 2.1 (chat `gpt-6-luna`):** GIỮ `H2.1a` (`P_GPT6`) + `H2.1b` (`CIT_CAU`, bật `kiem_trich_dan_cau: true`). Trên held-out `test=56`: `strict_raw 72,0% (36/50) → 83,3% (40/48)`, `strict_adj {33,136} 75,0% → 83,0%`, `mean_cited/context 0,8578/0,8705 → 0,9141/0,9219`, `halluc 23 → 12 (-47,8%)`, `misattr 4 → 2`, `OOS 5/6 → 6/6`, `cit_cau_flag 10 → 0`, `p50 3,63s → 3,47s`, `total_usd 0,0536 → 0,0521 USD`. BỎ `H2.1c` (`reasoning_effort: high` trên `hard_dev=57`: hoà `46/54` vs `46/53`, đội `+46,5%` chi phí).
  - **Mũi 2.2 (Sửa lịch mức 1):** GIỮ `H2.2a` (`SUA_LICH_LOI_DAN_GPT6`, `low`: `dev_sl 20/20`, `test_sl 14/14` vs nền `13/14`, `0` FP `khong_sua`, `p95=2,38s`). BỎ `H2.2b` (`medium`: `20/20`, chậm hơn `p95=5,13s`).
  - **Mũi 2.3 (Slide Designer AI):** GIỮ `low` + `timeout_seconds: 30` + `H2.3b` lượt sửa riêng (`10/10` used_llm, `0` fallback, `attempt1_pass 2/10 → 4/10`, `overflow_final 6–7/10 → 5/10`, cache retry `96–98%`, `p50=16,0s`, `$0,0158`). BỎ `medium` (`p50=28,9s`) & `H2.3a` (`214t` tụt dưới `1.024t` làm mất sạch cache `0` token). Không còn `"none"` ở đâu trong code.
  - **Cụm 3 (Nhận ảnh 0 GPU, `n=76` + `25` OOS sạch `e9_oos`):** GIỮ `A0` (`NHAN_ANH_INSTRUCTIONS_GPT6` `124t` + `developer` static-first `Danh sách 55`, `detail="auto"`: `50/55` top-1, `16/16` biển hiệu, `am_18` FP `10–11/18 → 7/18` (`6/18` trừ `am_13`), `e9_oos 18/25`, `p50=2,17s`); cài sẵn `B` (`doi_chieu_canh_tranh`: `50/55`, `0` ảnh đúng bị loại, `am_18` FP còn `3/18` / `2/18` trừ `am_13`, `p50=3,33s`, đang giữ `mac_dinh` chờ chủ dự án chọn). BỎ `A1` Tesseract (`50/55`, `7/18`, `bay_02` vẫn `1/3` chứng minh lỗi do che khuất vật lý) & `detail="high"` Bước 1.
- **Giáo trình Đợt 7 & Nghiên cứu `0 USD`:**
  - `docs` đã viết và đẩy xong **30 file** giáo trình lên nhánh `origin/p24-d-giao-trinh-dot7` (`f063e7d0`, gồm cập nhật `PL_C`, `PL_D_LOI_DAN.md` từ mốc 25/11 và mở mới phụ lục tổng hợp cuối `PL_J_NHAT_KY_THU_NGHIEM_VA_SO_SANH.md`) — gác bước review chéo bởi `verifier` và `--squash` lên `main` sang phiên sáng mai theo yêu cầu kết phiên của chủ dự án.
  - Hai nghiên cứu `0 USD` đã lưu xong cho phiên sau: `data/nghien_cuu_2026-11-28/NGHIEN_CUU_DOT8_PROMPT_VISION_2026.md` (5 mũi nâng chất lượng dự trù `~1,17–1,51 USD`) và `data/nghien_cuu_2026-11-28/NGHIEN_CUU_MCP_CHO_TRO_LY_2026.md` (khuyến nghị **không gắn công cụ MCP ngoài** cho trợ lý `hue_rag`).
