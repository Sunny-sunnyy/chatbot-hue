# Review Chéo Độc Lập Nhịp 1 (`1C`) — 3 Nhánh `fe-ui`, `sec-api`, `llm-data` + `diem_v17.json`

- **Kết luận đầu trang (Vòng 2):** **`APPROVED`** *(đủ điều kiện sang bước `1D` gộp `--squash` vào `main`; cập nhật từ `REQUEST_CHANGES` Vòng 1 sau khi `fabfba0e` và `b171ba91` đóng trọn `2/2` finding `major`)*
- **Tóm tắt lý do:** Sau Vòng 2 (`12:31 05/12/2026`), ba nhánh `p33-nhip1-fe-ui @ ba289205` (`14` tệp), `p33-nhip1-sec-api @ fabfba0e` (`20` tệp), `p33-nhip1-llm-data @ b171ba91` (`31` tệp) vẫn giữ `0` chồng lấn file và `0 blocker / 0 major` còn mở. Cụ thể: `fabfba0e` đã dùng chung `is_complete_profile_json` giữa `profiles.py` và `rate_limit.py` kèm test thật (`200` hit `lang_tam` + `429` miss `kinh_thanh`) và truyền `sua_the` ở `ChatResponse` cuối `_execute_chat_turn`; `b171ba91` đã gán `trace.sua_the` cho nhánh hỗn hợp `da_ap + the` trong `answer_sua`, xuất tên công khai `KHAN_CAP_TU_DO`/`HOI_DU_KIEN_CHUNG`, và bổ sung test `MAX_QUAN_TOI = 2` + không lộ `luu_y` cho `weather_alternatives.py`.
- **Người kiểm:** Sub-agent ngữ cảnh trắng (chỉ đọc & chạy lệnh quan sát `$0,00 USD`)
- **Thời điểm (`date`):** Vòng 1 `12:07 05/12/2026` · Vòng 2 `12:31 05/12/2026`
- **Nền gốc đối chiếu:** `f4b0bc84` (`main`)
- **Phạm vi kiểm:**
  - `p33-nhip1-fe-ui`: `f4b0bc84..ba289205` (`14` tệp, `+207 / -81`) + `e_nhip1_fe_ui.md`
  - `p33-nhip1-sec-api`: `f4b0bc84..fb10f436..fabfba0e` (`20` tệp) + `b_nhip1_sec_api.md`
  - `p33-nhip1-llm-data`: `f4b0bc84..6bd985af..b171ba91` (`31` tệp) + `c_nhip1_llm_data.md`
  - Tệp ngoài Git: `/home/minhhieu/hue_rag/data/phase_9/lich_trinh/diem_v17.json`

---

## 1. Bảng kiểm tổng hợp (Chồng lấn · 4 Bẫy Thi công · Khớp nối 3 nhánh · Tệp cấm xóa · `diem_v17.json`)

| Hạng mục | Trạng thái | Bằng chứng xác minh (`file:dòng` & lệnh quan sát) |
|---|---|---|
| **Chồng lấn file giữa 3 nhánh** | **ĐẠT (`0` chồng lấn)** | `[đã chạy lệnh]` `git diff --name-only` trên `f4b0bc84..ba289205` (`14`), `..fb10f436` (`20`), `..6bd985af` (`31`): giao `fe&sec = ∅`, `fe&llm = ∅`, `sec&llm = ∅`; `git diff --check` trên cả 3 nhánh trả mã `0`. |
| **Bẫy (1): `usd_bo` không cộng đúp trên `sua_lich`** | **ĐẠT** | `[chỉ đọc code]` `assistant.py:284-285` và `streaming_parallel.py:263` đã bỏ gán `trace.usd_bo` khi `phu.llm_calls` đã nhập vào `trace.llm_calls`. `[đã chạy lệnh]` `scripts/dem_chat_metrics.py:52-69` (`_usd_of`): `sua_lich` có giá trị ⇒ không cộng `usd_bo` (`0.02 + 0.005 -> 0.02`); `sua_lich is None` ⇒ cộng `usd_bo` (`0.025`). |
| **Bẫy (2): `\u200b` lọc trước `min_length=1` tại `ChatRequest` trả `422`** | **ĐẠT** | `[chỉ đọc code]` `route_deps.py:68-71` thêm `@field_validator("query", mode="before")` gọi `sanitize_user_query` (`prompt_messages.py:16-18`). `[đã chạy lệnh]` chạy `sanitize_user_query('\u200b\u200c\ufeff\U000e0001') == ''` trên `fb10f436`, đẩy qua `min_length=1` trả `422` thay vì `500`. |
| **Bẫy (3): `theKhachSan.js:34` đọc `turn.luuTru?.co_so` trước `tuChoiKho \|\| web`** | **ĐẠT** | `[chỉ đọc code]` `theKhachSan.js:34-38` kiểm `turn.luuTru?.co_so` (tối đa `5`) trước `turn.outcome !== "success" \|\| turn.tuChoiKho \|\| turn.web`; `chat.jsx:648` đồng bộ điều kiện `coTheKsDuLieu`. `[đã chạy lệnh]` Node ESM trên `ba289205`: `tuChoiKho: true, web: {text:'x'}, luuTru: {co_so: 7 phần tử}` trả `5` thẻ; `suaThe` và `lichV2` trả `0`. |
| **Bẫy (4a): `undo.py` + `route_deps.py` khớp `[n]`, giữ `dong_du_bao` & `tinh_chinh`** | **ĐẠT** | `[chỉ đọc code]` `undo.py:50-145` (`_undo_sources_with_map` + `_sync_item_citations`) đồng bộ `[n]` theo `rel_to_id` kể cả khi 2 điểm dùng chung bài Markdown; `route_deps.py:221-244` (`build_saved_itinerary`) gọi lại `dong_du_bao` từ `tt.tu_cache()` và gắn `itinerary["tinh_chinh"] = goi_y_tinh_chinh(...)`. |
| **Bẫy (4b): `weather_alternatives.py` không lộ `d['luu_y']` & trần `<= 2` quán tối mưa** | **ĐẠT** | `[chỉ đọc code]` `weather_alternatives.py:30, 136-168, 234` bỏ nối `d['luu_y']`, đặt `MAX_QUAN_TOI = 2` cho `buoi == "toi"`. `[đã chạy lệnh]` chạy `loc_diem` & `ket_qua` (`6bd985af` + `diem_v17.json`, `buoi='toi'`): ra `4` điểm trong đó `2` quán (`n_quan = 2 <= 2`), `has_luu_y_text = False`. |
| **Bẫy (4c): `TrangBanDo.jsx` & `BanDoLich.jsx` giữ `.leaflet-container` khi đổi Sáng↔Tối** | **ĐẠT** | `[chỉ đọc code]` `TrangBanDo.jsx:557` và `BanDoLich.jsx:279` giữ tĩnh `className="bd-khung"`, chuyển nền sang CSS `[data-theme="light"] .bd-khung` (`index.css:893-894`), `autoPanPaddingTopLeft: laManHep ? [16, 72] : [16, 20]`. |
| **Khớp nối 1: `SoTay.jsx` ↔ `handbook.py` (`dan_y.lich_rev`)** | **KHỚP** | `[chỉ đọc code]` `handbook.py:211` (stream) & `handbook.py:317` (replay) gửi `lich_rev` trong `dan_y`; `SoTay.jsx:37, 294` đọc `du?.lich_rev` và `danY?.lich_rev` cho `taiWord()`, đồng thời `revThuLoiRef` chặn lặp `409 khong_co_lich`. |
| **Khớp nối 2: `HoiBangAnh.jsx` ↔ `images.py` (`error.message`)** | **KHỚP** | `[chỉ đọc code]` `images.py:85, 96, 113, 122, 137, 146, 151, 157` trả khung `{"error": {"code", "message"}}` qua `error_response`; `HoiBangAnh.jsx:200-209` ưu tiên `du?.error?.message`. |
| **Khớp nối 3: `chat.py` ↔ `planning_service.py` & `trace.py` (`sua_the`)** | **KHỚP 1 PHẦN** *(Giỏ 1 Finding #2)* | `[chỉ đọc code]` Khớp ở nhánh thuần thẻ `not kq["da_ap"]` (`planning_service.py:620-624`, `trace.py:99`, `chat.py:208`). **Lệch** ở nhánh hỗn hợp `kq["da_ap"]` + `kq["the"]` trên Sync `POST /api/chat` (`planning_service.py:646` không gán `trace.sua_the` và `chat.py:284-292` thiếu `sua_the=...`). |
| **Khớp nối 4: `TrangBanDo`/`LenKeHoach` ↔ `portal.py` (`toa_do_lich`)** | **KHỚP** | `[chỉ đọc code]` `portal.py:290` truyền `flags.toa_do_lich if flags.ban_do_lich else None` vào `lt2.dung_lich(...)`; `LichV2.jsx:295, 308` đọc `m.toa_do` qua `toaDoHopLe`. |
| **3 tệp cấm xóa** | **ĐẠT (`3/3` còn nguyên)** | `[đã chạy lệnh]` `ls -la`: `backend/llm/itinerary_v1.py`, `backend/api/ics_export.py`, `frontend/src/lich_ics.js` còn nguyên vẹn và không xuất hiện trong diff của bất kỳ nhánh nào. |
| **Ngoài Git: `diem_v17.json` (`bac_thang`)** | **ĐẠT** | `[đã chạy lệnh]` đọc trực tiếp `diem_v17.json`: `lang_tu_duc` là `'vua'`; `lang_khai_dinh`, `doi_vong_canh`, `nui_ngu_binh` là `'nhieu'` (tổng `10` điểm `'nhieu'`, `1` `'vua'`, còn lại `None`); `catalog.py:207` trên `6bd985af` nhận `'vua'` và `place_comparison.py:118-124` tách 3 nhãn rõ nghĩa. |

---

## 2. Bảng 10 nhóm kiểm cấu trúc (`session_prompt/REVIEWER.md` mục 3)

| Nhóm kiểm | Số đếm & vị trí `file:dòng` | Nhãn |
|---|---|---|
| **1. Đồ thị import & ranh giới module** | `0` cặp import vòng trong phần sửa. **`2` hằng số nội bộ (`_...`) import chéo module sản phẩm:** `backend/llm/assistant_parts/planning_flow.py:43` (`_HOI_DU_KIEN_CHUNG`, `_KHAN_CAP_TU_DO` từ `llm.freeform_planning`) + `weather_alternatives.py:232` (`kc._km`, `kc._phut` cũ). **`8` file test import từ file test khác** (`2` mới: `test_nhip1_sec_api.py:21-22`, `test_nhip1_llm_data.py:28-29`; `6` cũ chạm diff: `test_portal_routes.py:30-34`, `test_sec_deploy_patches.py:31`, `test_wave9_concurrency_and_guards.py:24`, `test_wave9_security_harness.py:38-39`, `test_freeform_planning.py:27-28,640`, `test_wave7_image_and_lodging.py:52,578`, `test_wave8_generation.py:22-23` — tổng `8` file có import chéo test). | `[đã chạy lệnh]` (AST scan 65 tệp diff) |
| **2. Một việc một cửa & chữ lặp lại** | **`4` điểm lặp đáng chú ý trên vùng chạm:** (1) `_is_complete_profile_json` lặp ở `rate_limit.py:102` & `profiles.py:372` với **logic lệch nhau** (Finding #1); (2) `_CONVERSATION_COOKIE_NAME = "conversation_id"` ở `rate_limit.py:39` lặp `CONVERSATION_COOKIE` ở `route_deps.py:32`; (3) chuỗi lỗi `"cross_site"` / `"Yêu cầu từ nguồn bên ngoài không được phép."` lặp ở `app.py:85` & `images.py:26`; (4) kiểm allowlist `www.booking.com`/`www.google.com` khác nhau giữa `markdown.js:61-65` (đã siết `pathname`) với `TheKhachSan.jsx:33,43` (chưa chạm ở Nhịp 1). Trong code backend sửa mới: `4` chỗ gọi `os.getenv(` (cũ giữ nguyên ở `app.py` (2), `rate_limit.py` (1), `route_deps.py` (1), `slide_designer.py` (1) — `0` biến env mới bị đọc rải rác). | `[đã chạy lệnh]` + `[chỉ đọc code]` |
| **3. Cơ chế gốc framework vs tự chế** | **`2` điểm tự viết trên pure ASGI/FE có lý do rõ:** `CrossSitePostGuardMiddleware` (`app.py:69-94`, viết pure ASGI tránh buffer SSE giống `SecurityHeadersMiddleware`), `parseHash` (`route.js:28-44`, router hash 0 thư viện ngoài). `ChatRequest._clean_query_unicode` (`route_deps.py:68-71`) dùng chuẩn `@field_validator("query", mode="before")` của Pydantic v2; `DailyRateLimiter` (`rate_limit.py:194-242`) dùng `collections.OrderedDict` chuẩn. | `[chỉ đọc code]` |
| **4. Biên tin cậy LLM ↔ Code** | **`0` tham số nhạy cảm mới giao cho LLM:** `goi_y_luu_tru` giữ trong mảng tool (`planning_flow.py:123`) nhưng hàm Python `goi_y_luu_tru_for_turn` (`tools_trip.py:489-495`) tự chặn bằng `trace.lam_thay` và `la_luot_nguy_hiem_bao_lu` (*Mask, Don't Remove*); `build_answer_input` (`prompt_messages.py:19-46`) bọc `<cau_hoi_nguoi_dung>` và bóc `[Nguồn n]`/`Ngữ cảnh truy xuất:` phía code trước khi gửi model; `LapLichTuDoOutput` (`freeform_planning.py`) vẫn đi qua `TruongInput` + `chuan_hoa_nhap`. | `[chỉ đọc code]` + `[đã chạy lệnh]` |
| **5. Lời dặn (prompt) theo mục tiêu vs kịch bản cứng** | **`0` danh sách bước đánh số ép thứ tự mới** trong các nhánh Nhịp 1. Thay đổi nội dung đưa cho model chỉ gồm vỏ XML `<cau_hoi_nguoi_dung>` (`prompt_messages.py:42`), bỏ trường `notes_header` khỏi schema `SlideDeckPlan` (`slide_designer.py:130-134`), và bỏ nối `d['luu_y']` nội bộ trong chuỗi tool `weather_alternatives.py:234`. | `[chỉ đọc code]` |
| **6. Tính nguyên tử trạng thái & race condition** | **`0` lỗi race mới trên `ConversationStore`:** `_evict_one_locked`, `has_any_slide_cache`, `peek_planning_draft`, `get_planning_draft`, `save_itinerary` (`conversations.py:182-426`) đều chạy trong `with self._state_lock:`. `SoTay.jsx:275-295` khóa 1 lần thử qua `revThuLoiRef`. **`1` nợ cũ giữ nguyên (đã có kế hoạch Nhịp 2/4):** `profiles.py:320` ghi `profile_json_cache[topic.ma]` chưa có lock theo `topic.ma` (`M-P1-19`, chặn mở cờ bằng `HIEN_TRANG.md §4`). | `[chỉ đọc code]` |
| **7. Timeout, retry & khởi tạo lúc `import`** | **`0` I/O nặng lúc `import`** ở các file sửa. `RateLimitMiddleware._read_body_prefix` (`rate_limit.py:66-92`) chặn đọc tối đa `_MAX_INSPECT_BODY_BYTES = 4096` byte và replay đủ stream; `images.py:read_image_body` chặn stream theo `max_bytes` kể cả khi thiếu `Content-Length`, `IMAGE_SEMAPHORE` giữ timeout `5.0s` (`503`). `SoTay.jsx:282-294` giới hạn retry `409 khong_co_lich` tối đa `1` lần/rev. | `[chỉ đọc code]` |
| **8. An toàn log, xác thực & cô lập bí mật** | **`0` lỗ hổng lộ bí mật hoặc đọc payload trước guard mới:** `SecurityHeadersMiddleware -> CrossSitePostGuardMiddleware -> RateLimitMiddleware` (`app.py:294-298`) chặn `Sec-Fetch-Site: cross-site` ở tầng ngoài trước khi tính quota hoặc vào route; `images.py:56-71` kiểm `sec-fetch-site`/`origin`/`content-type` trước khi đọc body; `markdown.js:49-70` chặn `username/password/port`, control chars, `..`, `%2e%2e`, non-HTTPS và khóa cứng `pathname`; `docx_export.py:24,199-200` lọc ký tự điều khiển XML và link Markdown; `conftest.py:419-429` không in giá trị `OPENAI_API_KEY`. | `[chỉ đọc code]` + `[đã chạy lệnh]` |
| **9. Kích thước & độ phức tạp hàm/file mới** | **`2` tệp mới ở Nhịp 1 gọn (`<= 314` dòng):** `test_nhip1_sec_api.py` (`314`), `test_nhip1_llm_data.py` (`191`), `check_fast.sh` (`17`). Các tệp cũ chạm vào vẫn `> 400` dòng (nợ cũ, không phình bất thường ở Nhịp 1): `chat.jsx` (`1192`), `index.css` (`1127`), `planning_service.py` (`701`), `LichV2.jsx` (`666`), `apply.py` (`655`), `route_deps.py` (`619`), `freeform_planning.py` (`577`), `TrangBanDo.jsx` (`563`), `tools_trip.py` (`537`), `postprocess.py` (`533`), `planner.py` (`520`), `slide_designer.py` (`519`), `profiles.py` (`511`), `web_fallback.py` (`507`), `portal.py` (`493`), `conversations.py` (`466`), `handbook.py` (`443`), `SoTay.jsx` (`435`), `docx_export.py` (`427`), `chat_stream.py` (`421`), `catalog.py` (`416`). `ruff check` trên mọi file `.py` của cả 2 nhánh backend đạt `0` lỗi (kể cả `C901`). | `[đã chạy lệnh]` |
| **10. Độ thật của kiểm thử & khớp tài liệu/giao diện** | **`1` test chạm cache giả `503` (Finding #1):** `test_nhip1_sec_api.py:103-117` assert `prof.status_code != 429` trong khi `POST /api/ho_so` thực chất rớt xuống `503` vì thiếu `"dan_y"`. **`2` điểm logic mới chưa có test riêng:** `weather_alternatives.py` (`MAX_QUAN_TOI = 2` & không lộ `d['luu_y']`, `test_nhip1_llm_data.py:640` chỉ assert `hasattr`) và `place_cards.py` (`performing_arts/arts/`, `_NHAN_DC_CHI_NHANH`, `_NHAN_GIO_PHU`). Khớp `HIEN_TRANG.md §4`: giữ `attributionControl: false`, `.reading-paper`, `use_llm: false`, `0` ghi công ảnh, `0` chữ nội bộ, `0` `.ics`. | `[đã chạy lệnh]` + `[chỉ đọc code]` |

---

## 3. Ba giỏ phát hiện (`0 blocker / 2 major`)

### Giỏ 1 — Bắt buộc sửa ngay trước bước `1D`

1. **`[major]` Lệch logic kiểm cache JSON Hồ sơ giữa `rate_limit.py` và `profiles.py` + test `test_nhip1_sec_api.py` không đi qua hit thật**
   - **Vị trí:** `backend/api/rate_limit.py:102-109` (`_is_complete_profile_json`), `backend/api/routes/profiles.py:372-383` (`_is_complete_profile_json`), `backend/tests/test_nhip1_sec_api.py:103-117`.
   - **Bằng chứng:** `[đã chạy lệnh]` chạy so sánh trực tiếp hai hàm trên code `fb10f436`:
     - Với `{"dan_y_do_code": False, "muc_by_id": {"m1": {"trang_thai": "xong"}}}` (chính dữ liệu trong `test_nhip1_sec_api.py:104`), `rate_limit._is_complete_profile_json` trả **`True`** (miễn trừ `weight=8`), nhưng `profiles._is_complete_profile_json` trả **`False`** (thiếu `dan_y.muc`).
     - Với `{"dan_y_do_code": False}` (thiếu `muc_by_id`) hoặc `muc_by_id` thiếu mục so với `dan_y.muc`, `rate_limit` vẫn trả **`True`** (`return True` ở cuối hàm) trong khi `profiles` trả **`False`**.
     - Hệ quả trong `test_nhip1_sec_api.py:116`: `POST /api/ho_so` thực chất đi qua `RateLimitMiddleware` miễn phí rồi trượt cache ở `profiles.py:438`, trả `503 retrieval_unavailable`, nhưng test chỉ kiểm `prof.status_code != 429` nên không bắt được.
   - **Tác động:** Mâu thuẫn hợp đồng miễn trừ hạn ngạch ở endpoint tốn nhiều token nhất (`weight=8`); nếu `ho_so_dem_json` có mục thiếu/lệch sẽ miễn quota nhưng vẫn gọi model OpenAI trả phí, đồng thời test mới chưa chứng minh được hit cache JSON `200 SSE`.
   - **Tiêu chí đóng:** Xuất một hàm công khai duy nhất `is_complete_profile_json` tại `backend/api/routes/profiles.py` và dùng lại ở `backend/api/rate_limit.py` (xóa bản sao trùng); cập nhật `test_nhip1_sec_api.py:103-117` dùng dữ liệu cache đầy đủ (`chu_de`, `dan_y.muc`, `muc_by_id`) kèm `assert prof.status_code == 200` và 1 ca âm (cache thiếu mục vẫn tính quota).

2. **`[major]` Sync `POST /api/chat` bỏ sót `sua_the` khi lượt sửa vừa áp dụng được một phần (`kq["da_ap"]`) vừa có thẻ chọn (`kq["the"]`)**
   - **Vị trí:** `backend/llm/planning_service.py:619-647` (`answer_sua`) và `backend/api/routes/chat.py:284-292` (`ChatResponse`).
   - **Bằng chứng:** `[chỉ đọc code]` `schedule_edit/apply.py:638` (`elif h.loai == "thay_diem" and (early_card := _apply_replace_place(...)) is not None: return early_card`) cho phép `kq` chứa đồng thời `kq["da_ap"]` (các hành động trước đó đã áp dụng) và `kq["the"]` (thẻ chọn cho `thay_diem` chưa nêu điểm mới). Nhánh stream `planning_service.stream_sua` (`planning_service.py:678-679`) đã xử lý nhánh hỗn hợp này (`yield "sua_the", ...` sau `stream_v2`), nhưng:
     - `planning_service.answer_sua` chỉ gán `trace.sua_the` ở `if kq["the"] is not None and not kq["da_ap"]:` (dòng 621), không gán sau `answer_v2` (dòng 646) khi `kq["the"] is not None`;
     - `routes/chat.py:284-292` chỉ truyền `sua_the=getattr(trace, "sua_the", None)` ở `_fixed_outcome_response` (dòng 208), không truyền ở `ChatResponse` cuối `_execute_chat_turn` (dòng 284-292).
   - **Tác động:** Mất dữ liệu `sua_the` trên `POST /api/chat` ở ca sửa hỗn hợp (`da_ap` + `the`), gây lệch hợp đồng với `/api/chat/stream` và `ChatResponse`.
   - **Tiêu chí đóng:** Sau `trace.lich_v2["loai"] = kq["luu"]["loai"]` trong `planning_service.answer_sua`, bổ sung `if kq["the"] is not None: trace.sua_the = {**kq["the"], "thay_doi": thay_doi, "sua_ap": sua["sua_ap"]}`; truyền `sua_the=getattr(trace, "sua_the", None)` tại `backend/api/routes/chat.py:284-292`; thêm test kiểm chứng ca `kq["da_ap"]` + `kq["the"]` qua `POST /api/chat`.

*(Các điểm `minor` ghi nhận thêm — không tự động chặn nhưng nên gom sửa cùng lượt vá 2 mục trên nếu tiện:)*
- `[minor]` `backend/tests/test_nhip1_llm_data.py:640` chưa test trực tiếp hai hành vi mới của `weather_alternatives.py` (`MAX_QUAN_TOI = 2` khi `buoi="toi"` và không lộ `d['luu_y']`), và `test_place_cards.py` chưa có ca phủ nhánh `performing_arts/arts/`, `_NHAN_DC_CHI_NHANH`, `_NHAN_GIO_PHU`.
- `[minor]` `frontend/src/App.jsx:347` truyền `onAsk={chat.pending ? null : ...}` sang `LenKeHoachV2` khiến `TinhChinhLich` (`LichV2.jsx:137`: `if (!chips.length || !onAsk) return null`) bị ẩn biến mất lúc đang pending thay vì hiện trạng thái `disabled={pending}` như `chat.jsx:713`.
- `[minor]` `backend/llm/assistant_parts/planning_flow.py:43` import 2 hằng nội bộ có gạch dưới (`_HOI_DU_KIEN_CHUNG`, `_KHAN_CAP_TU_DO`) từ `llm.freeform_planning` — nên đổi sang tên công khai ở `freeform_planning.py`.

---

### Giỏ 2 — Nợ cấu trúc cũ (ghi nhận, KHÔNG sửa ngoài phạm vi Nhịp 1)

1. `backend/api/routes/profiles.py:320`: ghi `profile_json_cache[topic.ma]` chưa có per-topic lock (`M-P1-19`, đã nằm trong phạm vi Nhịp 4 cùng cờ mở `HUE_MO_SO_TAY_HO_SO=1`).
2. `frontend/src/TheKhachSan.jsx:33,43` (`linkPhongHopLe`): kiểm `pathname` của `www.booking.com`/`www.google.com` lỏng hơn `frontend/src/markdown.js:61-65` (`SEC-02`) — đồng bộ ở Nhịp 2.
3. Các file lớn lâu năm (`chat.jsx` `1192` dòng, `index.css` `1127` dòng, `planning_service.py` `701` dòng, `apply.py` `655` dòng, `route_deps.py` `619` dòng, `LichV2.jsx` `666` dòng) và `8` file test import helper từ file test khác (nên tách `tests/helpers/` ở đợt dọn riêng).
4. Trong `rate_limit.py:39`, `app.py:85` ↔ `images.py:26`, `handbook.py:286` ↔ `rate_limit.py:203`: còn vài hằng/kiểm trùng (`_CONVERSATION_COOKIE_NAME`, thông báo `cross_site`, `_is_complete_handbook_cache`).

---

### Giỏ 3 — Gợi ý luật / rào máy cho code mới

1. **Rào kiểm hit cache ở middleware:** bất kỳ hàm kiểm tra cache nào nằm trong `RateLimitMiddleware` phải import trực tiếp hàm điều kiện từ route sở hữu cache (hoặc module chung), cấm viết bản sao thứ hai; test miễn trừ quota phải assert `status_code == 200` (không dùng `!= 429` vốn cho qua cả `503`).
2. **Rào đối xứng Sync/SSE:** thêm kiểm tra hợp đồng đối xứng giữa `answer_sua` (`POST /api/chat`) và `stream_sua` (`POST /api/chat/stream`) cho mọi trường hợp nhánh trả về (`the` đơn thuần, `da_ap` đơn thuần, và `da_ap + the`).
3. **Ruff / AST check cấm import `_...` chéo module sản phẩm** (trừ test) và kiểm tra mọi hàm sửa trong PR mới đều có ít nhất 1 assertion trên hành vi biên mới trong `test_nhip*`.

---

## 4. Cách kiểm lại thật & Kết quả quan sát trong lượt review này

| Lệnh đã chạy (chỉ đọc trên `main` + `git show` / stdin) | Kết quả quan sát thật |
|---|---|
| `git diff --name-only f4b0bc84..{ba289205,fb10f436,6bd985af}` & `git diff --check` | `14 / 20 / 31` tệp, giao giữa 3 cặp nhánh đều `set()` (`0` chồng lấn), `DIFF_CHECK_OK`. |
| `ls -la backend/llm/itinerary_v1.py backend/api/ics_export.py frontend/src/lich_ics.js` | Cả 3 tệp tồn tại nguyên vẹn, `0` dòng diff trong cả 3 nhánh. |
| Đọc trực tiếp `/home/minhhieu/hue_rag/data/phase_9/lich_trinh/diem_v17.json` (Python) | `lang_tu_duc: 'vua'`; `lang_khai_dinh, doi_vong_canh, nui_ngu_binh: 'nhieu'`; tổng `10` điểm `'nhieu'`, `1` `'vua'`, còn lại `None`. |
| `uv run ruff check --stdin-filename <file> -` qua mọi file `.py` đổi trong `fb10f436` & `6bd985af` | `RUFF_STDIN_DONE` (`0` lỗi lint/complexity ở cả 2 nhánh). |
| Node ESM trên `ba289205` (`route.js`, `markdown.js`, `theKhachSan.js`) | `parseHash` 6 route alias khớp đúng; `laLinkTraLoiHopLe` 12/12 URL (3 hợp lệ `true`, 8 độc hại/lệch path `false`, `#/kham-pha` `true`); `theKhachSan` trả `5` với `tuChoiKho: true, web` và `0` với `suaThe`/`lichV2`. |
| Python probe qua `git show` (`fb10f436` + `6bd985af`) | `pm_ok` (`\u200b` về `""`, lọc `</CAU_HOI_NGUOI_DUNG>` & `[Nguồn 99]`); `dcm_ok` (`usd_bo` không cộng đúp trên `sua_lich`); `lc_ok` (`món bánh/cơ sở/buổi thứ hai` = `False`, `thứ hai tuần sau` = `True`); `wf_ok`; `catalog_and_wa_ok` (`wa_toi_len=4, n_quan=2 <= 2, has_luu_y_text=False`). |
| Python đối chiếu `rate_limit._is_complete_profile_json` vs `profiles._is_complete_profile_json` (`fb10f436`) | Cả 3 mẫu (`test_entry` từ `test_nhip1_sec_api.py:104`, `missing_muc_map`, `partial_sections`) đều ra `rate_limit: True \| profiles: False` (bằng chứng Finding #1). |

---

## 5. Bảng phạm vi minh bạch

| Hạng mục | Chi tiết |
|---|---|
| **Đã mở** | `AGENTS.md`, `HIEN_TRANG.md`, `VIEC_DANG_MO.md`, `MEMORY.md`, `REVIEWER.md`, `TEMPLATE_REVIEW.md`, `skills/risk-gated-agent-review/SKILL.md`, `LO_TRINH_4_NHIP_CHIA_NHO.md`; toàn bộ `git diff` 3 nhánh (`14 + 20 + 31` tệp); 3 báo cáo bàn giao (`e_nhip1_fe_ui.md`, `b_nhip1_sec_api.md`, `c_nhip1_llm_data.md`); `diem_v17.json`; các phần liên quan của `app.py`, `chat_stream.py`, `chat.py`, `images.py`, `profiles.py`, `handbook.py`, `route_deps.py`, `planning_service.py`, `schedule_edit/apply.py`, `streaming_parallel.py`, `postprocess.py`, `planning_flow.py`, `freeform_planning.py`, `delegated_action_guard.py`, `place_cards.py`, `weather_alternatives.py`, `App.jsx`, `chat.jsx`, `SoTay.jsx`, `LenKeHoach.jsx`. |
| **Chưa mở** | Toàn bộ file cũ không chạm trong diff ngoài các đoạn đối chiếu ở trên; `backend/tests/test_wave6..9` phần không nằm trong diff; `knowledge-base-hue/`, `.env`, `*sealed*` (cấm mở theo luật cứng). |
| **Đã chạy** | Kiểm tra chồng lấn file, `git diff --check`, `ls` 3 tệp cấm xóa, parse `diem_v17.json`, `ruff check --stdin` toàn bộ file `.py` sửa của `sec-api` & `llm-data`, Node ESM probes trên `fe-ui`, Python probes trên `prompt_messages`, `dem_chat_metrics`, `lunar_calendar`, `web_fallback`, `catalog + weather_alternatives`, đối chiếu `rate_limit` vs `profiles`, AST scanner 65 tệp cho bảng 10 nhóm. |
| **Chưa chạy** | `npm run build`, `check_fast.sh`, `pytest` tích hợp cả 3 nhánh sau gộp, Playwright trên bản build gộp, smoke HTTP `:8022`, và cuộc gọi OpenAI thật (do cây chính `/home/minhhieu/hue_rag` đang đứng ở `main @ f4b0bc84` trước bước `1D` và reviewer không sửa worktree/bật server; các phép chạy trên nhánh lẻ dựa theo bằng chứng trong báo cáo `e/b/c` và chờ kiểm xác nhận sau khi vá 2 finding rồi gộp ở `1D`). |

**Một dòng khép (Vòng 1):** Lượt review này KHÔNG đo được hiệu ứng tích hợp thực thi khi gộp cả 3 nhánh (do chưa chạy `pytest` đầy đủ, `npm run build` và smoke `:8022` trên cây đã gộp) · hướng rộng hơn: vá gọn 2 finding `major` ở Giỏ 1 (cùng 1 vòng kiểm nhanh trong worktree ở `1A`/`1B`) rồi mới sang `1D` gộp `--squash`, thay vì giữ lỗ hổng lệch cache `weight=8` và mất `sua_the` trên Sync API.

---

## 6. Kiểm lại Vòng 2 (`12:31 05/12/2026` — `APPROVED`)

- **Delta đã kiểm:**
  - `p33-nhip1-sec-api` (`fb10f436..fabfba0e`): `backend/api/routes/profiles.py`, `backend/api/rate_limit.py`, `backend/api/routes/chat.py`, `backend/tests/test_nhip1_sec_api.py`.
  - `p33-nhip1-llm-data` (`6bd985af..b171ba91`): `backend/llm/planning_service.py`, `backend/llm/freeform_planning.py`, `backend/llm/assistant_parts/planning_flow.py`, `backend/tests/test_nhip1_llm_data.py`.
  - `p33-nhip1-fe-ui @ ba289205`: giữ nguyên `0` đổi.
- **Đối chiếu đóng finding Giỏ 1 & kiểm hồi quy (`[đã chạy lệnh]` + `[chỉ đọc code]`):**
  1. **Đóng Finding #1 (`rate_limit.py` ↔ `profiles.py`):** `profiles.py:373` xuất `is_complete_profile_json` (giữ alias `_is_complete_profile_json`); `rate_limit.py:19,313` import và gọi trực tiếp `is_complete_profile_json` (đã xóa bản copy yếu cũ); kiểm đầu `profiles.py` xác nhận không import `api.rate_limit` hay `api.app` (`0` import vòng). `test_nhip1_sec_api.py:113-162` kiểm cả hit thật `lang_tam` (`status_code == 200` + `"event: xong" in prof.text`) lẫn miss thiếu `dan_y.muc` ở `kinh_thanh` (trừ `weight=8` và chạm `429` ở lần gọi 2).
  2. **Đóng Finding #2 (`sua_the` hỗn hợp `da_ap + the` trên `/api/chat`):** `planning_service.py:642-643` gán `trace.sua_the = {**kq["the"], "thay_doi": thay_doi, "sua_ap": sua["sua_ap"]}` sau `answer_v2` khi `kq["the"] is not None`; `routes/chat.py:291` trả `sua_the=getattr(trace, "sua_the", None)` trong `ChatResponse` cuối `_execute_chat_turn`. Cả `test_nhip1_sec_api.py:178-188` và `test_nhip1_llm_data.py:189-221` kiểm chứng đường này.
  3. **Gộp đóng 2 `minor` ở `b171ba91`:** `freeform_planning.py` xuất `KHAN_CAP_TU_DO`, `HOI_DU_KIEN_CHUNG` và `planning_flow.py:44-45` đổi sang tên công khai (`0` import `_...` mới ở code sản phẩm); `test_nhip1_llm_data.py:224-243` kiểm chứng trực tiếp `MAX_QUAN_TOI = 2` và không lộ `d['luu_y']`.
  4. **Kiểm tra sạch nhánh trước gộp `1D`:** `git diff --check f4b0bc84..fabfba0e` và `f4b0bc84..b171ba91` đều mã `0`; `git diff --name-only` trên `ba289205` (`14`), `fabfba0e` (`20`), `b171ba91` (`31`) vẫn **`0` chồng lấn** (`fe&sec = ∅`, `fe&llm = ∅`, `sec&llm = ∅`); `ruff check --stdin-filename` trên cả `8` file Python chạm ở Vòng 2 đạt `RUFF_V2_DONE` (`0` lỗi).
- **Ghi chú `minor` còn lại (không chặn gộp `1D`):**
  - `frontend/src/App.jsx:347` truyền `onAsk={chat.pending ? null : ...}` sang `LenKeHoachV2` khiến `TinhChinhLich` ẩn tạm lúc đang pending thay vì hiện mờ `disabled={pending}` như ở `chat.jsx:713`.
  - `backend/tests/test_place_cards.py` chưa có thêm ca đơn vị riêng cho `performing_arts/arts/`, `_NHAN_DC_CHI_NHANH`, `_NHAN_GIO_PHU` (đã ghi nhận để bổ sung sau).
- **Một dòng khép (Vòng 2):** Lượt kiểm Vòng 2 chỉ xác minh diff, import, `ruff` từng tệp qua stdin và đối chiếu test báo cáo ở worktree (chưa tự chạy `pytest` toàn bộ sau gộp `3` nhánh, `npm run build` và smoke `:8022`) · hướng rộng hơn: đủ điều kiện sang ngay bước `1D` (`git merge --squash` cả 3 nhánh vào `main`, `npm run build`, `check_fast.sh`, `pytest` offline 1 lượt và smoke `:8022`).
