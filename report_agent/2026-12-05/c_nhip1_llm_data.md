# Báo cáo Bước 1B (`p33-nhip1-llm-data`) — Nhịp 1 Logic LLM, Dữ liệu & Công cụ Kiểm nhanh

Cập nhật: `11:58 05/12/2026` (giờ `date`) — Chi phí API: `$0,00 USD`.

## 1. Bảng người dùng làm được / chưa làm được

| Hạng mục | Người dùng làm được gì sau bản sửa này | Còn chưa làm được / Ràng buộc |
|---|---|---|
| Bậc thang Lăng Tự Đức & so sánh 3 mức (`E2E-P1-05b`) | Đoàn người lớn tuổi / trẻ em vẫn được xếp tham quan *Lăng Tự Đức* (`bac_thang: "vua"` ở `data/phase_9/lich_trinh/diem_v17.json`), chỉ còn giữ chặn bậc dốc cao (`"nhieu"`) cho *Lăng Khải Định, Đồi Vọng Cảnh, Núi Ngự Bình* và các điểm leo núi/thác; bảng so sánh phân biệt rõ 3 mức (*ít bậc / bậc cấp vừa phải / nhiều bậc thang, dốc cao*). | Chưa chạy lại câu hỏi thật qua model OpenAI trên nhánh này (chờ kiểm tích hợp ở `1D`). |
| Giữ công cụ lưu trú & thoát sớm `dat_cho` (`E2E-P1-07a`, `E2E-P1-09`) | Công cụ `goi_y_luu_tru` luôn giữ cố định trong mảng tools (*Mask, Don't Remove*, tự chặn bên trong khi bão lũ / nhờ đặt thay đơn ý); câu nhờ đặt phòng lưu trú đơn ý thoát sớm `< 5 ms` (`0 USD`, không mất thời gian tìm kho/LLM) trong khi `"đặt bàn quán ăn"` và câu bão lũ vẫn đi luồng chuẩn. | Kiểm trên dữ liệu thật / giả lập offline; luồng stream sống sẽ xác nhận ở `1D`. |
| Lập/sửa lịch tự nhiên, âm lịch & hậu kiểm (`E2E-P1-07b`, `P2-04`, `P2-05`) | Câu `"2n1đ huế đi đâu"`, `"3 ngày 2 đêm ở huế đi chơi gì"` được nhận diện lập lịch tự do; `"nhóm bạn"` không còn bị hỏi ngược số trẻ em (`can_bo_sung`); xin `>= 6` ngày được báo trần `1–5 ngày`; cụm `"món bánh thứ hai"`, `"cơ sở thứ hai"`, `"buổi thứ hai"` không kích nhầm lịch âm/dương; thiếu tên điểm hoặc `"?"` khi sửa lịch trả mã `tham_so_chua_ro` sạch sẽ; `postprocess.py` bắt câu `chi_y_thieu` cả khi `nhieu_y=False`; `answer_sua` điền sẵn `trace.sua_the` cho Sync `/api/chat`. | Chờ nối kiểm end-to-end với Sync `/api/chat` của `1A` sau khi gộp ở `1D`. |
| Chuẩn hóa `usd_bo` & `TOOL_PATH_OVERHEAD` (`E2E-P1-12a`) | Nhánh `sua_lich` không còn gán trùng `phu.llm_calls` vào `trace.usd_bo`; `scripts/dem_chat_metrics.py` cộng `usd_bo` chỉ khi `m.get("sua_lich") is None`; `TOOL_PATH_OVERHEAD = 8325` phản ánh đúng kích thước 9 công cụ hiện hành trước khi nén ở Nhịp 2. | Chỉ số `usd_bo` mới trên log thật sẽ xuất hiện sau lượt chạy sống ở Nhịp 2 (`2D`). |
| Xuất Slide `.pptx` nhất quán (`29e94754`) & CI nhanh | `settings.yaml` đặt `slide_designer_cfg.use_llm: false` dùng chung bản Code v2 `~0,25s` `0 USD` ở cả local lẫn AWS, bỏ `notes_header` khỏi `SlideDeckPlan`; `conftest.py` tự `skip` test đòi key khi offline (trừ khi `HUE_REQUIRE_LIVE_KEYS=1`); `scripts/check_fast.sh` chạy sạch dưới `20s` (không `-n auto`). | Tách `test_lunar_calendar.py` và `test_place_cards.py` khỏi `check_fast.sh` để giữ tổng thời gian `< 25s`. |

## 2. Chưa làm & Tự hoãn + lý do

- **Chưa làm trong bước 1B:** Không chạy cả bộ `backend/tests/` (`2.798+` test) ở bước lẻ — để tại bước gộp `1D` sau khi review chéo `1C`; không chạy lời gọi model trả phí OpenAI (`$0,00 USD`).
- **Ràng buộc đã giữ:** `0` chồng lấn file với `p33-nhip1-fe-ui` (`ba289205`) và `p33-nhip1-sec-api` (`fb10f436`). Không xóa `itinerary_v1.py`, `ics_export.py`, `lich_ics.js`.

## 3. Phạm vi thay đổi trên nhánh `p33-nhip1-llm-data`

- Kế thừa từ `29e94754`: `backend/config/settings.yaml`, `backend/core/pptx_deck.py`, `backend/llm/itinerary_v2/catalog.py`, `backend/llm/itinerary_v2/planner.py`, `backend/llm/place_cards.py`, `backend/llm/place_comparison.py`, `backend/llm/slide_designer.py`, `backend/llm/weather_alternatives.py`, `backend/llm/web_fallback.py`, `backend/tests/test_slide_designer.py`, `guides/RUNBOOK_BAN_GIAO.md`.
- Hoàn thiện ở bước `1B`: `data/phase_9/lich_trinh/diem_v17.json` (ngoài Git, đã có `diem_v17.bak_20261205_nhip1.json`), `backend/llm/assistant.py`, `backend/llm/assistant_parts/planning_flow.py`, `backend/llm/assistant_parts/postprocess.py`, `backend/llm/assistant_parts/streaming_parallel.py`, `backend/llm/assistant_parts/tools_trip.py`, `backend/llm/assistant_parts/trace.py`, `backend/llm/freeform_planning.py`, `backend/llm/lunar_calendar.py`, `backend/llm/place_cards.py` (tách helper hết `C901`), `backend/llm/planning_service.py`, `backend/llm/schedule_edit/apply.py`, `backend/retrieval/full_corpus_context.py`, `scripts/dem_chat_metrics.py`, `scripts/check_fast.sh` (mới), `backend/tests/conftest.py`, `backend/tests/test_nhip1_llm_data.py` (mới), và cập nhật assertion tương thích ở `backend/tests/test_freeform_planning.py`, `backend/tests/test_slide_designer.py`, `backend/tests/test_wave6_lodging_and_tickets.py`, `backend/tests/test_wave7_image_and_lodging.py`, `backend/tests/test_wave8_generation.py`.

## 4. Lệnh kiểm & đầu ra thật (trong worktree `/tmp/hr_1b`)

1. Mô phỏng `960` tổ hợp lịch `0 USD` (`so_ngay` `1..5` × `tre_em` `0/1` × `lon_tuoi` `False/True` × `kieu_di` 3 mức × `so_thich` 16 tổ hợp trên `diem_v17.json`):
   - Đầu ra: `total=960 errors=0 lang_tu_duc_in_nhe=333 replaced=0 warned=0`
2. Cụm 15 file test chạm đường đổi (`test_nhip1_llm_data.py`, `test_wave6_lodging_and_tickets.py`, `test_wave7_image_and_lodging.py`, `test_wave8_generation.py`, `test_b2_tool_loop.py`, `test_b3_memory.py`, `test_itinerary_v2.py`, `test_parallel_streaming_speed.py`, `test_schedule_edit.py`, `test_freeform_planning.py`, `test_place_comparison.py`, `test_weather_alternatives.py`, `test_slide_designer.py`, `test_lunar_calendar.py`, `test_place_cards.py`):
   - Lượt gộp 15 file (trước sửa `test_freeform_planning.py:584`): `421 passed, 1 failed` (`test_4_3_doi_y_tao_lich_moi_qua_stream_giu_lich_cu_va_bo_qua_sua_cuc_bo` do chuỗi test cũ dùng `"cho nhóm bạn"` kỳ vọng `can_bo_sung`).
   - Sau khi sửa `test_freeform_planning.py:584` (`"cho nhóm bạn"` -> `"cho gia đình"`):
     `VIRTUAL_ENV=/home/minhhieu/hue_rag/.venv uv run --active pytest -q backend/tests/test_freeform_planning.py` -> `82 passed, 1 warning in 10.37s`.
3. `VIRTUAL_ENV=/home/minhhieu/hue_rag/.venv /usr/bin/time -f "ELAPSED=%E" bash scripts/check_fast.sh` (sau lần sửa cuối):
   - `ruff check backend/`: `All checks passed!`
   - `pytest -q` (4 file nhanh `test_nhip1_llm_data.py`, `test_place_comparison.py`, `test_weather_alternatives.py`, `test_slide_designer.py`): `27 passed, 10 warnings in 14.76s` (`ELAPSED=0:18.08`, đạt ngưỡng `< 25s`).

Phép này không kiểm giao diện React thật và không gọi model OpenAI thật · hướng rộng hơn: review chéo cả 3 nhánh Nhịp 1 ở `1C` và chạy full test + smoke `:8022` ở `1D` · đếm rẻ nhất tiếp theo: khởi chạy bước `1C` (sub-agent ngữ cảnh trắng kiểm diff 3 nhánh `$0`).
