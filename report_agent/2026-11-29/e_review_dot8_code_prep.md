# Review: Hạ tầng code Đợt 8 & vá 2 nợ A.2 (`origin/p25-b-dot8-code` @ `1b23bfef`)

Decision: ready (0 blocker · 0 major · 2 minor — không chặn gộp)
Người kiểm: E (`verifier`, `0 USD`)
Date: 09:55 29/11/2026 (2026-11-29 09:55:51 +0700)
Canonical guide: `session_prompt/HIEN_TRANG.md`, `session_prompt/VIEC_DANG_MO.md`, `session_prompt/WORKFLOW.md` §4c, `skills/risk-gated-agent-review/SKILL.md`
Implementation report: `report_agent/2026-11-29/b_dot8_code_prep.md` (trên `1b23bfef`)

---

## 1. Phạm vi đã review (`0 USD`)

- Đọc trọn bộ diff `origin/main..1b23bfef` (`10` file, `+877 / -104` dòng):
  - `backend/api/app.py`
  - `backend/config/settings.yaml`
  - `backend/llm/assistant.py`
  - `backend/llm/full_corpus_prompt.py`
  - `backend/llm/generator_openai_full_corpus.py`
  - `backend/llm/nhan_anh.py`
  - `backend/tests/test_b5_lich_trinh.py`, `backend/tests/test_dot7_nhip2a.py`, `backend/tests/test_dot8_chuan_bi.py`
  - `report_agent/2026-11-29/b_dot8_code_prep.md`
- Quét toàn bộ `.instructions` và điểm gọi `self._run` / `self._start_stream` / `Runner.run_streamed` trong `backend/llm/` và `backend/api/` trên `1b23bfef`.
- Kiểm `git diff --check origin/main..1b23bfef` và quét rò rỉ secret / `data/` / `*sealed*`.
- Xuất bản đọc sạch `1b23bfef` ra `/tmp/hr_e_dot8_review` (chỉ symlink tạm `data` và `frontend/dist` để chạy test, đã `rm -rf /tmp/hr_e_dot8_review` sạch sau khi chạy) để chạy độc lập các bộ test offline và probe §4c trong `.venv`.

---

## 2. Findings (`0 blocker` · `0 major` · `2 minor`)

**Không có `blocker` và không có `major`.** Toàn bộ hạ tầng Đợt 8 (`8.1a, 8.1b, 8.1c, 8.2, 8.3`) nằm sau công tắc mặc định TẮT, giữ nguyên hành vi & giống byte với `main` khi tắt, `dung_developer_prefix` tự động bỏ qua trên Bedrock (`generator_openai_full_corpus.py:429`), mọi chỗ đọc `.instructions` (`assistant.py:834`) và mọi `Agent` dùng `_agent_instr` đều đi cặp an toàn với `_with_dev`, và cả 2 nợ A.2 (`assistant.py:798-800` + `test_b5_lich_trinh.py:51`) đã được vá đúng.

### Minor (`2`, không chặn gộp)

1. **`[minor-1]` Độ phủ test §4c cho `bieu_mau=True` và `lượt đầu` `8.1a+b` trong `test_dot8_chuan_bi.py`**
   - **Vị trí:** `backend/tests/test_dot8_chuan_bi.py:166-274`
   - **Evidence:** `test_dot8_chuan_bi.py` đã kiểm rất kỹ `lượt có lịch sử + cau_nhieu_y + today_line + kdbc` (`test_81c`, cả sync lẫn stream), `Bedrock bỏ qua 8.1c`, `WebSectionOutput`, và `doi_chieu_canh_tranh_v2`; tuy nhiên chưa chạy qua `ScriptedClient` riêng cho: (a) `lượt đầu` bật `dinh_tuyen_gpt6 + tro_ly_cau_noi_gpt6` (mới assert `.instructions` ở `test_81a_and_81b`), và (b) `lượt ghép sau khi bấm nút (bieu_mau=True)` khi bật đồng thời `dung_developer_prefix=True + noi_dung_dai_gpt6=True`.
   - **Tác động:** Người kiểm đã chạy probe `0 USD` xác nhận cả hai đường này hoạt động đúng (xem mục 4), nên không phải lỗi code; khuyến nghị bổ sung nếu muốn hồ sơ test §4c tự đủ 100%.

2. **`[minor-2]` Khóa `prompt_cache_key` `lh_v1` khi bật `8.1a/8.1b` mà giữ `dung_developer_prefix=False`**
   - **Vị trí:** `backend/llm/generator_openai_full_corpus.py:926-938`
   - **Evidence:** `ver = "lh_v2" if self.dung_developer_prefix else "lh_v1"` chưa tách khóa riêng nếu chỉ bật `dinh_tuyen_gpt6` hoặc `tro_ly_cau_noi_gpt6` với `dung_developer_prefix=False`. OpenAI vẫn định danh cache theo nội dung prefix thực tế nên không sai kết quả, nhưng khi đo A/B song song tách khóa riêng sẽ sạch log định tuyến cache hơn.

---

## 3. Cách người kiểm chạy lại thật (`0 USD`)

1. Kiểm tra diff, khoảng trắng và quét rò rỉ trên `1b23bfef`:
   - `git diff --check origin/main..1b23bfef`
   - `git grep -n '\.instructions' 1b23bfef -- backend/llm/ backend/api/`
   - `git grep -n 'self\._run\|self\._start_stream\|Runner\.run_streamed\|_execute_agent' 1b23bfef -- backend/llm/generator_openai_full_corpus.py`
2. Xuất bản đọc sạch `git archive 1b23bfef` sang `/tmp/hr_e_dot8_review` (xóa ngay sau khi chạy) và chạy trong `.venv`:
   - `pytest tests/test_assistant_boundary.py tests/test_dot8_chuan_bi.py tests/test_dot7_nhip2a.py tests/test_dot7_nhip2b.py tests/test_bedrock_model.py tests/test_p10_anh.py tests/test_so_tay.py tests/test_ho_so_chu_de.py tests/test_openai_goi_lai.py tests/test_nang_cap_2b_3a.py -q`
   - `pytest tests/test_cong_dot_1.py -k test_weather_and_feature_routes -q`
   - `pytest tests/test_openai_full_corpus_generator.py -k "not test_real_environment_builds_openai_generator and not test_empty_or_blank_input_rejected_before_network" -q`
   - `pytest tests/test_dot4a_harness.py -k test_dot4a_flags_default_off_in_code_and_settings -q`
   - `pytest tests/test_b6_tra_web.py -k "not qdrant and not real_environment and not route and not live and not startup" -q`
   - Chạy probe `0 USD` bổ sung với `ScriptedClient` cho `lượt đầu` (`8.1a+b`), `bieu_mau=True` (`8.1c+8.2`), và `generate_lich_v2` / `viet_so_tay` (`8.1c+8.2`).

---

## 4. Kết quả quan sát

- **Khớp `main` & cô lập công tắc:**
  - `backend/config/settings.yaml:171-176,190`: tất cả 4 cờ bool mới (`dinh_tuyen_gpt6`, `tro_ly_cau_noi_gpt6`, `dung_developer_prefix`, `noi_dung_dai_gpt6`) đều `false`, `ho_so_muc_reasoning: low`, `anh.che_do_tu_choi: mac_dinh`.
  - `git grep '\.instructions' 1b23bfef -- backend/llm/ backend/api/` chỉ còn `assistant.py:834` (có nhánh fallback `generator.assistant_instructions_for(trace.history, nhieu_y=True)` khi `ag.instructions is None`).
  - `git diff --check origin/main..1b23bfef`: exit `0`; `0` secret / `data/` thô / `*sealed*`.
- **Kết quả chạy pytest thật (`0 USD`):**
  - Bộ `10` file offline cốt lõi (`test_assistant_boundary.py`, `test_dot8_chuan_bi.py`, `test_dot7_nhip2a.py`, `test_dot7_nhip2b.py`, `test_bedrock_model.py`, `test_p10_anh.py`, `test_so_tay.py`, `test_ho_so_chu_de.py`, `test_openai_goi_lai.py`, `test_nang_cap_2b_3a.py`): **`160 passed, 1 warning`** (`14.91s`).
  - `test_cong_dot_1.py -k test_weather_and_feature_routes`: **`1 passed, 22 deselected`**.
  - `test_openai_full_corpus_generator.py` (offline): **`7 passed, 2 deselected`**.
  - `test_dot4a_harness.py -k test_dot4a_flags_default_off_in_code_and_settings`: **`1 passed, 7 deselected`**.
  - `test_b6_tra_web.py` (lọc bỏ Qdrant/live): **`153 passed, 4 deselected, 10 errors`** (toàn bộ `10` error setup tại Qdrant `localhost:6335` `[Errno 111] Connection refused` do sandbox chặn kết nối loopback; tương tự với các ca Qdrant trong `test_b5_lich_trinh.py` / `test_b2_tool_loop.py`).
  - Probe §4c bổ sung (`0 USD`): xác nhận chạy thật với `ScriptedClient` cho **lượt đầu** (`8.1a+8.1b` gửi đúng `ROUTER_INSTRUCTIONS_GPT6`, `NOI_KHAC_GPT6`, `LUAT_THIEU_DU_KIEN_CU_THE`, `CHONG_SUY_VUOT_NOTE`, `ASSISTANT_TOOL_NOTE_GPT6`), **lượt ghép sau bấm nút `bieu_mau=True`** (`8.1c+8.2` gửi `instructions=Omit`, `input[0]` `developer` chứa `LICH_TRINH_LUAT` + `SONNET_GIU_DUNG_VAT`, `prompt_cache_key="hue_bieu_mau_gpt6_v1"`), và **`generate_lich_v2` / `viet_so_tay`** (`8.1c+8.2`).

---

## 5. Giới hạn hoặc phần chưa chạy

- Không chạy các test kết nối Qdrant (`localhost:6335`) trong sandbox vì kết nối TCP loopback bị chặn (`Connection refused`).
- Chưa gọi OpenAI API thật (`0 USD`): hiệu quả chất lượng/tỉ lệ cache/chi phí của các lời dặn Đợt 8 chỉ đo được khi `@eval` mở từng mũi `8.1a → 8.1b → 8.1c → 8.2 → 8.3`.

---

## 6. Decision và bước tiếp theo

- **Decision:** **`ready`** (`0 blocker · 0 major · 2 minor`) — `origin/p25-b-dot8-code` (`1b23bfef`) đủ điều kiện gộp `--squash` vào `main` (hoặc dùng trực tiếp cho lượt đo `8.1–8.3`) vì toàn bộ công tắc mới đang tắt mặc định và đã xác minh qua kiểm thử offline.
- **Bước tiếp theo:** `@coordinator` quyết định gộp `--squash` nhánh `p25-b-dot8-code` (có thể chọn kèm vá hoặc ghi nhận 2 `minor` ở mục 2).

---
Một dòng cuối: Lượt review này KHÔNG kiểm chứng được các ca test nối Qdrant loopback (`6335`) trong sandbox và chưa đo chất lượng/cache thật trên OpenAI API; hướng rộng hơn là chạy lại trọn bộ Qdrant `:6335` trên máy ngoài sandbox ngay sau khi gộp; đếm rẻ nhất tiếp theo là `pytest backend/tests/test_b5_lich_trinh.py backend/tests/test_b2_tool_loop.py` (`0` đồng) nối Qdrant `:6335` trước khi `@eval` bật cờ đo Mũi `8.1a`.
