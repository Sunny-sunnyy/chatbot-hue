# Biên Bản Kiểm Chéo Độc Lập — Gói Vá Phương Án 2 (`B01 – B07`, Hậu Chương 4)

- **Vai trò:** `reviewer` (Kiểm toán viên độc lập ngữ cảnh sạch; tuân thủ `session_prompt/REVIEWER.md`, `risk-gated-agent-review`, `soat-tich-hop`)
- **Thời điểm chốt kiểm toán (`date -Iseconds`):** `2026-12-09T19:56:18+07:00`
- **Nhánh & Worktree kiểm tra:** `fix-pa2-integrated` @ `c316b536` tại `/tmp/hr_a_pa2_int` (gộp `fix-pa2-planner` @ `f299df2d`, `fix-pa2-vision-ui` @ `1d63d439`, `fix-pa2-chat-web` @ `98e5574a` trên nền `main`)
- **Phạm vi thay đổi:** `29` tệp (`+983 / -209`), `git -C /tmp/hr_a_pa2_int status -s` rỗng, cổng `:8016` đã tắt sạch (`PORT_8016_CLEAN`), chi phí API của `reviewer`: **`$0.00 USD`**.
- **Kết luận cổng trước squash-merge lên `main`:** **`APPROVED`** (`0` mục Giỏ 1 `blocker`/`major`; `2` nợ cấu trúc cũ ở Giỏ 2; `3` ghi chú nhỏ không chặn ở Giỏ 3).

---

## 1. Kiểm Tra Bất Biến & Không Xâm Phạm (`[đã chạy lệnh]`)

| Bất biến kiểm tra | Kết quả | Bằng chứng chạy thật |
|---|---|---|
| Trạng thái worktree `/tmp/hr_a_pa2_int` | **ĐẠT** | `git -C /tmp/hr_a_pa2_int status -s` rỗng; đúng `29` file (`+983/-209`) |
| Toàn vẹn số liệu Chương 4 gốc | **ĐẠT** | `sha256sum .../tables_4_1_to_4_8.json` = `d60e6d5ca64ab72799d2b2c32d886fd011e8f17b5e43efafaadb9a217f892b34` (giữ nguyên `d60e6d5ca64a...`) |
| Không xâm phạm tệp Session B | **ĐẠT** | `0` tệp chạm `STATUS_B.md`, `b_nghien_cuu_va_de_cuong_datn.md`, `tài liệu viêt bao cao/`, `data/viet_bao_cao_datn/` |
| Giữ nguyên cấu hình Vision (`B06a`) | **ĐẠT** | `backend/config/settings.yaml` và `backend/llm/image_recognition.py` **không nằm trong diff** (`che_do_tu_choi: mac_dinh` giữ nguyên theo luật ghi trước ở `vision_ablation_I36.json`) |
| Cổng tạm `:8016` đã tắt sạch | **ĐẠT** | `ss -ltn \| grep 8016` → rỗng (`PORT_8016_CLEAN`) |
| `ruff check` trên toàn bộ tệp Python đổi | **ĐẠT** | `ruff check` trên `21` file `.py` đổi trong `/tmp/hr_a_pa2_int` → `All checks passed!` |
| `git diff --check main..fix-pa2-integrated` | **1 ghi chú nhỏ** | `backend/tests/test_article_search_ui.py:105: new blank line at EOF.` (ghi vào Giỏ 3) |
| Chạy lại pytest độc lập (không sửa worktree) | **ĐẠT** | `pytest backend/tests/test_article_search_ui.py backend/tests/test_nhip3_f2_sotay.py backend/tests/test_assistant_boundary.py -v` → **`14 passed in 4.21s`** (`test_web_fallback.py`: `168 passed`; `14` setup errors chỉ do worktree sạch không gắn symlink `data/`) |

---

## 2. Đối Chiếu 7 Cụm Vá (`B01 – B07`) & Bằng Chứng Kiểm Chứng Độc Lập

1. **`B01` (`backend/llm/itinerary_v2/planner.py:74-225, 392`) — Cấm điểm `bac_thang="nhieu"` khi `han_che=True`:**
   - `[chỉ đọc code]` `_avoid_many_stairs` (dòng `147–188`) thử thay cùng `cum` → mở rộng `pool_all` → trả `None` (tuyệt đối không fallback về `id_` nhiều bậc), vẫn ghi `bi_thay.setdefault(id_, thay)` khi `id_ in uu`. `_can_use_daytime(..., han_che=ts.han_che)` và `_xep_toi` (dòng `77`) + nhánh `thien_nhien` (`_pick_first_place`) chặn xếp tự động `bac_thang=="nhieu"` khi `han_che=True` (vẫn tôn trọng điểm do người dùng ghim đích danh trong `giu`/`ghim_ids`).
   - `[đã chạy lệnh — probe vét cạn]` Chạy trực tiếp `lt2.xep_v2(bang, ts)` trên `diem_v17.json` phủ **`315` tổ hợp** (`so_ngay=1..7` × `3` cấu hình `han_che` × `3` `kieu_di` × `5` tổ hợp `so_thich`): **`stair_violations = 0`**, **`empty_days = 0`**.
   - `[đối chiếu live]` `pa2_live_verify_8016.json` xác nhận `M=14` trên `:8016` tăng từ `3/14` → **`8/14` strict PASS**, **`0` vi phạm `bac_thang_nhieu`**, `16/16` export PASS.

2. **`B02` (`freeform_planning.py:111-135`, `planning_service.py:279-415`, `schedule_edit/apply.py:272-410`, `parser.py:420-458`):**
   - **(a) `co_dia_danh_ngoai_hue`:** `[đã chạy lệnh]` Probe `7` ca đối kháng xác nhận `"Bảo tàng Hồ Chí Minh thành phố Huế"`, `"Di tích lưu niệm Chủ tịch Hồ Chí Minh ở Huế"`, `"Làng Dương Nỗ"` trả `False`, trong khi `"Đi Hồ Chí Minh 3 ngày"`, `"Đổi ngày 2 sang Đà Nẵng"` và câu ghép `"Đi Bảo tàng Hồ Chí Minh Huế xong bay vào TP Hồ Chí Minh chơi"` vẫn bị chặn đúng (`True`).
   - **(b) Thứ tự chặn `lam_thay` trước `sua_lich`:** `[chỉ đọc code]` `planning_service.py:279-281` kiểm `chon is None and (co_dau_hieu_chan_tu_do(query) or nho_lam_thay(query) is not None)` trước `_parse_edit_actions`, trả `None` (`trace.sua = {"n_hanh_dong": 0}`) để luồng đi đúng sang nhánh `lam_thay` và bảo toàn `lich_luu` (khớp `pa2_live_verify_8016.json` `M_09_t2`: `verifier_passed=true`, `outcome="lam_thay"`).
   - **(c) Dời điểm đã có sang slot đích & giữ nguyên contract `thay_bi_chan`:** `[chỉ đọc code]` `_check_replace_target_allowed` (`apply.py:272-281`) và `_dispatch_add_or_move` (`apply.py:565-575`) chỉ cho phép dời điểm đã có khi `vt[j] != target_slot` và buổi đích nằm trong `bang.theo_id[j]["buoi"]`, giữ nguyên `thay_bi_chan` theo contract `test_schedule_edit_add.py`.
   - **(d) Xin nghỉ buổi ở khách sạn (`nghi_buoi_tu_cau` / `bo_buoi_nghi`):** `[đã chạy lệnh]` Kiểm `9` ca đối kháng; các lệnh nghỉ (`"Chiều ngày 2 cho bà nghỉ ở khách sạn"`, `"Buổi sáng ngày 3 để trống để nghỉ ngơi"`, `"Ngày thứ 1 buổi tối không đi tham quan"`) và câu phủ định/hỏi/quá số ngày hoạt động đúng (khớp `pa2_b02_b05_live_8016.json`: `day2_chieu_before=["kinh_thanh"]` → `day2_chieu_after=[]`, `day1_preserved=true`, `bac_thang_nhieu_in_plan=[]`). Phát hiện 1 edge-case nhẹ trên cụm `"khu nghỉ dưỡng"` khi gọi trực tiếp hàm parser — ghi Giỏ 3.

3. **`B03` (`web_gate.py:99-117`, `streaming.py:105-120, 393-409`, `web_fallback.py:319-421`, `full_corpus_prompt.py:756-776`):**
   - `[đã chạy lệnh]` Probe `web_gate_open` xác nhận trả `True` khi toàn bộ câu chỉ gồm dòng `CAU_Y_THIEU` không trích dẫn (`nhieu_y=False`), và trả `False` khi đã có vế trả lời kèm `[1]`. Probe `_check_web_prices` xác nhận chấp nhận giá trong `title` (`800.000 đến 1,2 triệu`), VND viết liền (`390000₫`), đồng thời vẫn chặn cứng giá bịa (`500.000 đồng` và `390000₫` sai số → `['tien_ngoai_trich']`).
   - `[đối chiếu chứng cứ]` `web_probe_b03.json` (`1ad0ad2ca4f4`): nhóm web thật `co_muc` tăng `1/8 → 7/8` (`+6/8`, `1/8` còn lại là `Q_DYN_07` giữ đúng rào `chua_xac_minh`), **`0/6` bịa** trên sàn đối chứng `Q_UNANS_01..06` (`floor_unans_zero_hallucination_passed=true`). `pa2_suppl_verify_8016.json` xác nhận `PA2_PHU_BAI` và `Q_WEB_01` trả `web.outcome="co_muc"` với `transient_exposure=false`.

4. **`B04` (`full_corpus_prompt.py:700-746`):**
   - `[đã chạy lệnh]` Probe `10` ca đối kháng trên `la_cau_tom_tat_hoi_thoai`: `4/4` câu hỏi lại lời dặn cá nhân có `history` trả `True`; `1/1` câu không có `history` trả `False`; **`5/5` câu hỏi sự kiện/gợi ý mới về Huế có `history` trả `False`** (không nới lỏng kiểm trích dẫn RAG).
   - `[đối chiếu live]` `pa2_live_verify_8016.json` (`3/3` tuần tự, `0` retraction) và `pa2_suppl_verify_8016.json` (`5/5` concurrent Hue jars, `0` leak, `0` retraction).

5. **`B05` (`planning_service.py:174-250`, `undo.py:56-102, 281-299`, `trip_handbook.py:146-156`):**
   - `[đã chạy lệnh]` Chạy trực tiếp `doi_buoi_mua_khung(bang, khung, 1)` trên `diem_v17.json`: đổi `dai_noi` → `bao_tang_co_vat` (loại `duyet_thi_duong` đúng `_LOAI_THAY_MUA_THEO_DIEM`), cập nhật `new_khung["gio"]["bao_tang_co_vat"] = "8:00 – 10:30"` và xóa khóa cũ `dai_noi` khỏi `gio`. `rain_swap_schedule` trả `cau_muc: full_descriptions` khớp `van_ban`. `trip_handbook.muc_luu_tru` ánh xạ `khu` qua `TEN_KHU` viết hoa chữ đầu (`test_b05_muc_luu_tru_maps_khu_code_to_ten_khu_capitalized` PASS).

6. **`B06a`, `B06b`, `B07` (`HoiBangAnh.jsx`, `TrangChu.jsx`, `timBai.js`, `co.css`, `kp.css`, `index.css`, `tl.css`, `tc.css`):**
   - `[đối chiếu chứng cứ]` `vision_ablation_I36.json` (`9d38131863fa`, `4` biến thể, `$0,049208`): không biến thể nào đồng thời đạt Sàn `Known >= 21/24` và Chỉ số quyết `Unknown >= 10/12` (`doi_chieu_mau_v2` tốt nhất đạt `20/24` Known, trượt sàn `1` ảnh và tăng trễ `>2×`) ⇒ giữ nguyên `mac_dinh` là quyết định đúng kỷ luật `run-experiment`.
   - `[chỉ đọc code + đối chiếu browser]` `HoiBangAnh.jsx:551-583`: `cauGhep` trung tính cho câu nghi vấn xác nhận (`pa2_browser_verify_8016.json`: `I30` + `"Chùa này ở Huế hả?"` trả lời cẩn trọng `"Nếu ảnh là Chùa Từ Hiếu thì đúng..."`, không dòng đoán, không vi phạm `HIEN_TRANG.md` mục 4); `gui()` chặn gửi chữ trần khi `state?.phase === "loi"` (`chat_requests_while_error = 0`, hiện nhắc nhở `role="alert"` sau bấm gửi, bấm `"Gõ tên"` đóng sạch). `timBai.js` giữ thứ tự ưu tiên `tieu_de` (`dung → gan`) trước trường phụ (`phuDung → phuGan`, tìm `"bánh bèo"` ra `3` bài); icon mưa `>= 60%`, ẩn nút `×` gốc trên `.bd-tim`/`.kp2-tim`, `overflow-x: clip` + sticky composer Mobile `390×844` (`0` overflow, `0 page_errors`).

7. **Đối soát tài chính PA2 (`[đã chạy lệnh]` từ raw `application_8016.log` + JSON):**
   - Tự parse `application_8016.log`: `88` `chat_metrics` (`$0,055290`) + `5` `anh_metrics` (`$0,001139`) + `2` `so_tay` (`$0,010512`, `10` Serper đã nằm trong `chat_metrics.usd`) = **`$0,066941`**.
   - Cộng `web_probe_b03.json` (`$0,028383 + $0,013946 = $0,042329`) + `vision_ablation_I36.json` (`$0,049208`) = **`$0,158478 USD`** — khớp tuyệt đối tới chữ số thập phân thứ `6` với `pa2_cost_reconciliation.json` (`$0,158478` formula / `$0,158358` recorded).

---

## 3. Soát Tích Hợp (`soat-tich-hop`) & 10 Nhóm Kiểm Cấu Trúc (`REVIEWER.md`)

### A. Soát cặp cơ chế gặp nhau trong cùng một lượt
1. **`B03a` (`web_gate_open` trên `con_la_y_thieu`) × `streaming.py` × `postprocess.py:508` × `chat_stream.py:192` × `frontend/src/chat.jsx:738`:** `[chỉ đọc code + đối chiếu live]` `finish_generated` gọi `chi_y_thieu(text)` vô điều kiện (kể cả `nhieu_y=False`) → gán `trace.answer = INSUFFICIENT_ANSWER, trace.chi_y_thieu = True`. `_chu_phat` giữ `st.giu_chu` vì `not trace.bieu_mau` và `con_la_y_thieu(st.giu_chu)`; `_emit_post_stream` hoãn phát `held_delta` sang sau `web_stream` khi `web_gate_open` là `True`; `StreamEvents.finish` gán `tu_choi_kho=True` cùng `web` event ⇒ không tạo `transient_exposure` và không nháy bong bóng từ chối kho tạm (`pa2_live_verify_8016.json`: `transient_exposure_count = 0`).
2. **`B02b` (`planning_service.hieu_va_ap` chặn `lam_thay`) × `streaming_parallel.sua_song_song`:** `[chỉ đọc code + đối chiếu live]` Khi `hieu_va_ap` trả sớm `None` + `trace.sua = {"n_hanh_dong": 0}`, `sua_song_song` chuyển mượt sang nhánh trả lời thường → `lam_thay` mà không làm hỏng `lich_luu` và không tốn 1 lần gọi LLM parser sửa lịch.
3. **`B02d` (`nghi_buoi_tu_cau` / `bo_buoi_nghi`) × `B01` (`planner.py` `han_che=True`) × `edit_locality`:** `[chỉ đọc code + đối chiếu live]` `bo_buoi_nghi` đi qua `pl.thu_giu(bang, luu_moi, ts_bo, giu_con, loai_moi)` nên kế thừa toàn bộ luật `han_che=True` và bảo toàn các ngày không đụng tới (`pa2_b02_b05_live_8016.json` xác nhận `day1_preserved=true`, `bac_thang_nhieu_in_plan=[]`).
4. **`B04` (`la_cau_tom_tat_hoi_thoai`) × `ConversationStore` × kiểm trích dẫn RAG:** `[đã chạy lệnh + đối chiếu live]` Vẫn khóa bởi `if not history: return False` và `_TOM_TAT_YEU_CAU_MOI`; không mở cửa tắt trích dẫn cho câu hỏi kiến thức Huế thông thường (`10/10` probe + `5/5` concurrent jars `0` leak / `0` retraction).
5. **`B05` (`chon_diem_thay_mua` dùng chung) × `undo.rain_swap_schedule`:** `[đã chạy lệnh]` Loại trừ `duyet_thi_duong` khi thay `dai_noi` dùng chung giữa `dong_neu_mua` và `doi_buoi_mua_khung`, đồng bộ `gio`, `cau_muc`, `an`, `hoan_tac`.

### B. Tóm tắt 10 nhóm kiểm cấu trúc (`REVIEWER.md`)
1. **Đồ thị import & ranh giới module:** `0` import vòng mới (`test_assistant_boundary.py`: `5/5 passed`); `undo.py` gọi hàm công khai `ps.chon_diem_thay_mua`; `trip_handbook.py` import `TEN_KHU` công khai từ `llm.itinerary_lodging`.
2. **Một việc một cửa:** gom logic chọn điểm thay mưa về 1 cửa `planning_service.chon_diem_thay_mua` (giảm lặp giữa `planning_service.py` và `undo.py`); `0` route `/api/...` hay `os.getenv` mới.
3. **Cơ chế gốc framework vs tự chế:** không tự chế cơ chế framework mới; giữ `model_copy(update=...)` của Pydantic ở `apply.py:569`.
4. **Biên tin cậy LLM ↔ Code:** `0` tham số nhạy cảm giao thêm cho LLM; sàn `B01`, `B02b`, `B03` (`_check_web_prices`), `B06b` đều ép bằng code/UI chứ không chỉ dặn prompt.
5. **Prompt theo mục tiêu vs kịch bản cứng:** `TU_WEB_LUAT_GPT6` và `TOM_TAT_HOI_THOAI_INSTRUCTIONS` ngắn gọn theo tiêu chí quyết định, không tăng kịch bản đánh số cứng.
6. **Tính nguyên tử & race condition:** `rain_swap_schedule` vẫn nằm trong `async with lock_cm:`; kiểm chứng `5/5` phiên song song `B04` cho `0` leak.
7. **Timeout, retry & khởi tạo lúc `import`:** `0` I/O nặng mới lúc `import` ở code sản phẩm; không kéo dài chuỗi timeout/retry.
8. **An toàn log, xác thực & cô lập bí mật:** `0` log token/bí mật/PII mới; không đụng `.env` hay `*sealed*`.
9. **Kích thước & độ phức tạp:** các hàm mới tách gọn (`_finalize_edit_trace`, `chon_diem_thay_mua`, `_check_replace_target_allowed`, `bo_buoi_nghi`, `nghi_buoi_tu_cau`, `laCauNghiVanAnh`, `vanBanPhu`), độ phức tạp tương xứng.
10. **Độ thật kiểm thử & khớp `HIEN_TRANG.md` mục 4:** các worker đều ghi rõ RED trên `HEAD` → GREEN sau sửa, kết hợp bằng chứng live thật trên `:8016` + Chromium; không vi phạm bất kỳ quyết định chủ đích nào ở `HIEN_TRANG.md` mục 4 (không dòng đoán ảnh, không `[n]` chen chữ, không Booking.com, không ghi công ảnh).

---

## 4. Phân Loại 3 Giỏ

- **Giỏ 1 — Bắt buộc sửa ngay (`blocker` / `major`):** **Không có (`0` mục)** ⇒ đủ điều kiện **`APPROVED`** để squash-merge lên `main`.
- **Giỏ 2 — Nợ cấu trúc cũ (ghi nhận, KHÔNG sửa trong gói PA2 này):**
  1. `backend/llm/freeform_planning.py:118` (`_TU_XUA_PHAT`): chuỗi `"Từ TP Hồ Chí Minh ra Huế đi 3 ngày"` vẫn trả `True` ở `co_dia_danh_ngoai_hue` vì `_TU_XUA_PHAT` đòi `"từ "` sát ngay trước `"hồ chí minh"` (không cho từ đệm `"tp "`/`"thành phố "` ở giữa). Đây là hành vi cũ có trước PA2.
  2. `backend/tests/test_itinerary_v1.py:53` & `test_portal_routes.py:31`: import chéo giữa các file test và đọc `../data/` ngay lúc `import`, khiến worktree sạch không có `data/` lỗi lúc collection pytest.
- **Giỏ 3 — Gợi ý cải tiến nhỏ (không chặn merge):**
  1. **`backend/llm/schedule_edit/parser.py:428` (`_NGHI_Y_DINH` trong `nghi_buoi_tu_cau`):** nhánh `nghỉ` có các nhóm sau đều tùy chọn nên đầu vào `"Sáng ngày 2 ghé khu nghỉ dưỡng Thuận An"` (không `?`) trả `(2, 'sang')` (ca đối chứng: `"Sáng ngày 2 ghé biển Thuận An"` → `None`). Hiện chỉ là fallback khi LLM parser trả `0` hành động (`planning_service.py:407`) nên rủi ro thực tế thấp; đợt dọn sau nên chặn cụm danh từ `khu nghỉ dưỡng` / `nhà nghỉ` / `kỳ nghỉ`.
  2. **`backend/tests/test_article_search_ui.py:105`:** có 1 dòng trắng thừa cuối file (`git diff --check`).
  3. **Ghi chú đối chiếu script kiểm chứng (`data/kiem_chung_goi_va_pa2_2026-12-09/`):** `pa2_browser_verify_8016.json` báo `B06b passed=false` chỉ vì kiểm `role="alert"` trước khi bấm gửi (thực tế `HoiBangAnh.jsx:591` bật `role="alert"` sau khi chặn bấm gửi: `chat_requests_while_error=0`, hiện cảnh báo và đóng sạch khi bấm `"Gõ tên"` — hành vi UI đạt); `pa2_b02_b05_live_8016.json` ghi `gio_has_bao_tang_co_vat=false` / `cau_muc_has_bao_tang_co_vat=false` do script tìm key phẳng ở top-level thay vì theo cấu trúc `lich`/`id_muc` (chạy trực tiếp `doi_buoi_mua_khung` xác nhận `gio["bao_tang_co_vat"] = "8:00 – 10:30"` và xóa `dai_noi`).

---

## 5. Bảng Phạm Vi Minh Bạch

- **Đã đọc:**
  - `AGENTS.md`, `session_prompt/HIEN_TRANG.md` mục 4, `session_prompt/REVIEWER.md`, `.agents/skills/risk-gated-agent-review/SKILL.md`, `.agents/skills/soat-tich-hop/SKILL.md`
  - Exact diff toàn bộ `20` tệp sản phẩm trong `main..fix-pa2-integrated` (`backend/api/routes/undo.py`, `backend/llm/{freeform_planning,full_corpus_prompt,planning_service,trip_handbook,web_fallback}.py`, `backend/llm/assistant_parts/{streaming,web_gate}.py`, `backend/llm/itinerary_v2/planner.py`, `backend/llm/schedule_edit/{__init__,apply,parser}.py`, `frontend/src/{HoiBangAnh.jsx,TrangChu.jsx,timBai.js,co.css,index.css,kp.css,tc.css,tl.css}`) và các vùng gọi liên quan (`postprocess.py`, `streaming_parallel.py`, `chat_stream.py`, `frontend/src/chat.jsx`)
  - Toàn bộ `8` tệp JSON chứng cứ & `application_8016.log` trong `/home/minhhieu/hue_rag/data/kiem_chung_goi_va_pa2_2026-12-09/`.
- **Chưa đọc:** Chi tiết từng dòng của `9` tệp test diff (chỉ kiểm qua chạy pytest, `ruff`, `git diff --check` và đọc mục tiêu); toàn bộ `.env`, `*sealed*` (cấm tuyệt đối); ảnh chụp PNG trong `browser_verify/`.
- **Đã chạy (`0 USD`):**
  - `git -C /tmp/hr_a_pa2_int status -s`, `log`, `diff --stat`, `diff --check`, `git grep`
  - `sha256sum .../tables_4_1_to_4_8.json`, `ss -ltn | grep 8016`
  - `ruff check` trên `21` tệp `.py` đổi (`All checks passed!`)
  - `pytest backend/tests/test_article_search_ui.py backend/tests/test_nhip3_f2_sotay.py backend/tests/test_assistant_boundary.py -v` (`14 passed in 4.21s`) và `test_web_fallback.py` (`168 passed` unit thuần)
  - `6` probe đối kháng độc lập (`315` tổ hợp `B01`, `7` ca `B02a`, `9` ca `B02d`, `10` ca `B04`, `6` ca `B03`, `doi_buoi_mua_khung` trên `diem_v17.json`, đối soát raw `application_8016.log` = `$0,158478`).
- **Chưa chạy:** Không chạy lại pytest phụ thuộc `../data/` trong worktree sạch `/tmp/hr_a_pa2_int` (giữ nguyên tắc không sửa/gắn symlink vào worktree đang review); không tự chạy server `:8016` hay gọi API trả phí (đã kiểm từ hiện vật live và log thật).

**Lượt review này KHÔNG cho biết:** hành vi dưới tải cao nhiều người dùng thật trên mạng 4G/AWS sau khi build `frontend/dist` mới · **Hướng rộng hơn thấy được:** gói PA2 đã giải quyết trực diện các lỗi cấu trúc đòn bẩy cao nhất lộ ra từ Chương 4 (`B01` hạ `bac_thang_nhieu` về `0`, `B03` tăng web hữu ích `+6/8` giữ sàn `0/6` bịa, `B04` chặn retraction khi hỏi lại lời dặn cá nhân) và trả lời rõ quyết định sẵn sàng squash-merge lên `main`.
