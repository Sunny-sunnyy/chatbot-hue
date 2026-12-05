# Báo cáo Bước `2A` (`p34-nhip2-luutru-cache` — `$0,00 USD`)

Cập nhật: `15:36 05/12/2026` (giờ `date`) — Nhánh: `p34-nhip2-luutru-cache` (nền `main @ 48da492f`, code Nhịp 1 `cd6612b6`). **Chưa gộp `main`**, chờ `2B`, `2C` và review chéo ngữ cảnh trắng độc lập + đo cặp ở `2D`.

## 1. Đã làm trong Bước `2A`

### A. Hạng `#1` — Vá tam giác lưu trú `500k–1tr`
- `backend/llm/assistant_parts/postprocess.py` (`kiem_tra_luu_tru`, `finish_generated`) & `backend/llm/assistant_parts/rewrite.py` (`_cuu_luu_tru_du_phong`): thêm tham số `query: str = ""` và helper `_khoa_tien_luu_tru` quy đổi cả đơn vị `tr`/`triệu`/`k`/`nghìn`/`đồng` + `USD/$` để miễn trừ số tiền xuất hiện trong `query` hoặc câu hỏi người dùng ở `trace.history`, trong khi vẫn giữ nguyên `CitationIntegrityError("lodging price without source")` nếu câu trả lời bịa mức giá mới hoặc lẫn đơn vị tiền.
- `backend/llm/lodging_recommendations.py`: bỏ câu cấm lặp lại ngân sách người dùng ở `ket_qua_co_kieu` và `_MO_TA_CACH_DUNG`; hướng dẫn gợi ý hạng sao phù hợp tầm ngân sách khách nêu và mời xem giá theo ngày trên trang đặt phòng, không gán giá cụ thể cho từng cơ sở.
- `backend/llm/full_corpus_prompt.py`: thêm ngoại lệ tường minh khi `goi_y_luu_tru` đã trả danh sách cơ sở hợp lệ trong `LUAT_THIEU_DU_KIEN_CU_THE` (giữ `.endswith(INSUFFICIENT_ANSWER)`) và `LUAT_THIEU_DU_KIEN_CU_THE_NHIEU_Y`.
- `backend/llm/assistant_parts/web_gate.py` (`web_gate_open`): thêm `and not trace.goi_y_luu_tru` để không mở cổng web `tra_web` tự hủy bởi `_check_web_prices`.

### B. Hạng `#3` — Nén schema 9 tool & Khóa 4 lỗ rò `Prompt Cache`
- **Nén schema 9 tool + chuẩn hóa mờ tên điểm (`tiktoken` `o200k_base` đo trên bảng thật `diem_v17.json` + `khoang_cach_v1.json` + `bang_luu_tru_lich_v8_homestay.json`):**
  - `backend/llm/distances.py` (`chuan_ma`), `backend/llm/place_comparison.py` (`chuan_ma_diem`, `chuan_danh_sach_ma`), `backend/llm/assistant_parts/tools_place.py`, `backend/llm/assistant_parts/tools_trip.py`:
    - `khoang_cach`: dùng `Enum("MaDiemKhoangCach", ...)` không default để `function_tool` giữ `$defs`/`$ref` (`678t → 414t` schema).
    - `gan_diem`, `goi_y_phuong_an_mua_nang`, `so_sanh_diem_den`, `goi_y_luu_tru`: dùng tham số `str` + chuẩn hóa mờ tiếng Việt có/không dấu & tên khác ở đầu hàm.
    - **Tổng 9 tool:** từ **`8.279 tokens`** (`3.507` desc + `4.772` schema) xuống **`5.349 tokens`** (`3.535` desc + `1.814` schema) → tiết kiệm **`2.930 tokens/lượt`** (`-35,4%`).
- **Lỗ rò Cache #1 (vượt sàn `1.024t` OpenAI + khóa router):**
  - `backend/llm/full_corpus_prompt.py` + `backend/llm/generation/agent_factory.py`:
    - `ROUTER_INSTRUCTIONS_GPT6`: `667t → 1.216t` (`3.488` ký tự), gắn `prompt_cache_key="hue_router_gpt6_v1"` cho `router_agent` & `router_history_agent`.
    - `LICH_V2_LOI_DAN_GPT6`: `317t → 1.084t` (`3.532` ký tự).
    - `HO_SO_MUC_LOI_DAN_GPT6`: `325t → 1.098t` (`3.431` ký tự).
- **Lỗ rò Cache #2 (`goi_viet_lai` tái sử dụng prefix `turn_agent`):**
  - `backend/llm/assistant_parts/trace.py`, `backend/llm/generation/telemetry.py`, `backend/llm/generator_openai_full_corpus.py` (`generate_rewrite_with_agent`), `backend/llm/assistant.py`, `backend/llm/assistant_parts/streaming.py`, `backend/llm/assistant_parts/rewrite.py`: lưu `turn_agent` vào `CallLog` → `trace.turn_agent`; khi `cong_cong_cu == "linh_hoat"` và không phải Bedrock, `goi_viet_lai` gọi `turn_agent.clone` với `tool_choice="none"` để giữ nguyên prefix system + 9 tools (tránh rơi về `answer_agent` 0% cache).
- **Lỗ rò Cache #3 (hợp nhất 4 biến thể `(nhieu_y, history)`):**
  - `backend/llm/generation/agent_factory.py` (`_flexible_cache_key`, `build_turn_assistant`), `backend/llm/generator_openai_full_corpus.py`, `backend/llm/full_corpus_prompt.py` (`NHIEU_Y_USER_HINT`): dưới `linh_hoat=True`, mọi lượt dùng chung `assistant_history_agent` và 1 khóa duy nhất `hue_assistant_lh_v2*`; khi `nhieu_y=True`, đẩy `NHIEU_Y_USER_HINT` vào cuối `user_prompt`.
- **Lỗ rò Cache #4 (*"Mask, Don't Remove"*):**
  - `backend/llm/assistant_parts/planning_flow.py`, `backend/llm/assistant_parts/tools_trip.py`, `backend/llm/assistant_parts/tools_place.py`: khi `cong_cong_cu in ("luon", "linh_hoat")`, luôn giữ đủ `thoi_tiet_fn`, `mua_nang_fn`, `khoang_cach_fn` trong mảng `tools`; trạng thái `ngoai_7`, `bao_lu`, hay cặp đã có từ `khoang_cach_tinh_san` được chặn ngay đầu thân hàm trong `0,1ms` (`0` gọi `du_bao()`).
- **Tests:** Tạo `backend/tests/test_nhip2_luutru_cache.py` và đồng bộ `test_refactor_characterization.py`, `test_wave8_generation.py`, `test_harness_wave4a.py`, `test_image_rejection_modes.py`, `test_tool_gating.py`, `test_wave7_image_and_lodging.py`, `test_nearby_places.py`.

## 2. Chưa làm / Tự hoãn & Lý do
- Đo cặp có phí trên model thật (ca lưu trú `500k–1tr`, tỉ lệ Prompt Cache thực tế trên `gpt-6-luna`, sàn `safety_32`) → thuộc bước `2D` theo lộ trình.
- Review chéo ngữ cảnh trắng bởi sub-agent độc lập & gộp `--squash` vào `main` → thuộc bước `2D` & `2E` (luật cứng 5 không tự duyệt nhánh mình viết).

## 3. Lệnh kiểm đã chạy trên `/tmp/hr_2a` (offline `$0,00 USD`)
- `VIRTUAL_ENV=/home/minhhieu/hue_rag/.venv uv run --active ruff check backend/` → `All checks passed!`
- `VIRTUAL_ENV=/home/minhhieu/hue_rag/.venv uv run --active pytest -q backend/tests/test_nhip2_luutru_cache.py backend/tests/test_refactor_characterization.py backend/tests/test_wave6_lodging_and_tickets.py backend/tests/test_wave7_image_and_lodging.py backend/tests/test_wave8_generation.py backend/tests/test_be_rag_patches.py backend/tests/test_place_comparison.py backend/tests/test_weather_alternatives.py backend/tests/test_nearby_places.py backend/tests/test_tool_dedup.py backend/tests/test_bedrock_model.py backend/tests/test_harness_wave4a.py backend/tests/test_image_rejection_modes.py backend/tests/test_tool_gating.py` → **`215 passed` in `35.07s`**
- `VIRTUAL_ENV=/home/minhhieu/hue_rag/.venv bash scripts/check_fast.sh` → `All checks passed!` + **`28 passed` in `16.07s`** (`< 25s`)
- `git diff --check` → thoát `0` (sạch).
