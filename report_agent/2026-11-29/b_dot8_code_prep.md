# Triển khai hạ tầng code Đợt 8 (`0 USD`) & vá 2 nợ A.2 — `p25-b-dot8-code`

- **Thời điểm (`date`):** `09:49 29/11/2026 (2026-11-29 09:49:59 +0700)`
- **Nhánh:** `p25-b-dot8-code` (từ `origin/main` @ `8f531aff`, code nền `backend/` giống `314d3533`).
- **Phạm vi & chi phí:** `0 USD` OpenAI API; toàn bộ tính năng Đợt 8 nằm sau công tắc mặc định TẮT (giữ nguyên hành vi `main` giống byte khi tắt), kèm vá 2 nợ nhỏ mục A.2 của `VIEC_DANG_MO.md`.

## 1. Đã làm (theo từng mũi Đợt 8 & nợ A.2)

| Hạng mục | Công tắc / Chế độ (mặc định) | Thay đổi chính (`file:ký hiệu`) |
|---|---|---|
| **8.1a** | `assistant.dinh_tuyen_gpt6: false` | `full_corpus_prompt.py`: `ROUTER_INSTRUCTIONS_GPT6`, `NOI_KHAC_GPT6`, `LUAT_THIEU_DU_KIEN_CU_THE`, `LUAT_THIEU_DU_KIEN_CU_THE_NHIEU_Y`, `tao_loi_dan_nhieu_y`, `answer_instructions_dot8`. Sửa điều kiện tạo `assistant_agent_nhieu_y` trong `generator_openai_full_corpus.py` (`_LUAT_TU_CHOI in answer_instructions`) để đường nhiều ý không bị bỏ qua khi mở rộng lời dặn. |
| **8.1b** | `assistant.tro_ly_cau_noi_gpt6: false` | `full_corpus_prompt.py`: `ASSISTANT_TOOL_NOTE_GPT6` (chiến lược cầu nối thực thể DeFT-RAG/DER-RAG) + `CHONG_SUY_VUOT_NOTE` (Closed-World Anti-Inference). |
| **8.1c** | `assistant.dung_developer_prefix: false` | `generator_openai_full_corpus.py` + `assistant.py`: `Agent(instructions=None)` + `_with_dev` đặt lời dặn tĩnh vào `input[0]` (`role="developer"`, tách `prompt_cache_key` `hue_assistant_*_lh_v2`); xử lý đủ 5 điểm neo (`assistant.py:825` đọc tĩnh khi `instructions is None`, `generator` kiểm `KIEM_DU_BANG_CHUNG_NOTE` trên chuỗi tĩnh, giữ `assistant_instructions` cho `CacheTraLoi`, bỏ qua tự động khi `bedrock_model is not None`). |
| **8.2** | `assistant.noi_dung_dai_gpt6: false`<br>`assistant.ho_so_muc_reasoning: "low"` | `full_corpus_prompt.py`: `LICH_V2_LOI_DAN_GPT6`, `SO_TAY_DIEM_LOI_DAN_GPT6`, `SO_TAY_DI_LAI_LOI_DAN_GPT6`, `HO_SO_DAN_Y_LOI_DAN_GPT6`, `HO_SO_MUC_LOI_DAN_GPT6`, `TU_WEB_LUAT_GPT6`. `generator_openai_full_corpus.py`: `WebSectionOutput(answer: str, suc_khoe: bool)`, `GeneratedText.suc_khoe`, gắn `SONNET_GIU_DUNG_VAT` cho `bieu_mau_agent` trên OpenAI, gắn `prompt_cache_key` cho các vai viết dài, `reasoning="low"` cho `web_agent`, `ho_so_muc_reasoning` (`low`\|`medium`) cho `ho_so_muc`. `assistant.py`: `cong_web` đọc `generated.suc_khoe` khi cờ bật (tắt giữ `tw.tach_suc_khoe`). |
| **8.3** | `anh.che_do_tu_choi` thêm `"doi_chieu_canh_tranh_v2"` (`settings.yaml` giữ `"mac_dinh"`) | `nhan_anh.py`: `DoiChieuCanhTranhV2Output`, `NHAN_ANH_INSTRUCTIONS_CANH_TRANH_V2`, `DOI_THU_MAC_DINH_V2["lang_duc_duc"] = "kinh_thanh"`, `tao_agent_doi_chieu_canh_tranh_v2`, `dau_vao_canh_tranh` nâng `detail="high"` cho Mẫu A/B/Ảnh khách (chuẩn hoá mẫu `canh_dai <= 1024` qua `chuan_bi_anh`), hậu kiểm trả `[]` khi `muc_che_khuat == "che_trung_tam"` hoặc `chon not in ("A", "B")`. Nối tại `api/app.py`. |
| **Nợ A.2** | — | (1) Xoá dòng `return tim_kho` trùng không tới được ở `backend/llm/assistant.py` (sau dòng 789); (2) Bổ sung `"goi_y_mua_nang": False, "so_sanh_diem_den": False` vào `CO_SUA_LICH_TAT` ở `backend/tests/test_b5_lich_trinh.py:51`. |

## 2. Chỗ lệch đã đối chiếu giữa `NGHIEN_CUU_DOT8_PROMPT_VISION_2026.md` và code thật

1. `nhan_anh.py`: tài liệu ghi `detail="low"` ở dòng `257`, thực tế dòng `257` là `khop=(bool, ...)` trong `tao_agent_doi_chieu`; `detail="low"` nằm ở `nhan_anh.py:297` (`dau_vao_doi_chieu`) và `:332, 334` (`dau_vao_canh_tranh`), đồng thời `NHAN_ANH_INSTRUCTIONS_CANH_TRANH`, `DOI_THU_MAC_DINH`, `DoiChieuCanhTranhOutput` đã nằm sẵn ở `nhan_anh.py:108-140`.
2. Số dòng `full_corpus_prompt.py` trong tài liệu dịch so với `314d3533` (`ROUTER_INSTRUCTIONS` câu đi 1 chiều/kiến thức chung ở `:110` không phải `114`; `SONNET_NOI_KHAC` ở `:445-455`; `LICH_V2_LOI_DAN` ở `:180-189`; `SO_TAY_*` ở `:461-477`; `HO_SO_*` ở `:481-494`; `TU_WEB_LUAT` ở `:267-274`).
3. Tên agent biểu mẫu lịch trong `generator_openai_full_corpus.py` là `self.bieu_mau_agent` (`:477`) cùng `self.lich_v2_agent` (`:482`), không có `lich_trinh_agent`.

## 3. Probe SDK & Kiểm thử (`0 USD`, chạy thật trong `.venv`)

| Kiểm tra | Lệnh | Kết quả | Phạm vi / Điều kiện |
|---|---|---|---|
| Probe SDK `role="developer"` (`[Chạy]`) | `/home/minhhieu/hue_rag/.venv/bin/python .../probe_sdk_developer.py` | Đạt: `_build_response_create_kwargs`, `Runner.run` & `Runner.run_streamed` (`Agent(instructions=None)` + `input[0]` `developer` + 2 lượt `function_tool` + `history` + `today_line`) đều giữ `instructions=Omit` và `input[0]` bất biến | Client giả không mạng (`0 USD`) |
| Ranh giới + Đợt 8 + Đợt 7 + Bedrock + Ảnh + Sổ tay + Hồ sơ + OpenAI retry | `pytest tests/test_assistant_boundary.py tests/test_dot8_chuan_bi.py tests/test_dot7_nhip2a.py tests/test_dot7_nhip2b.py tests/test_bedrock_model.py tests/test_p10_anh.py tests/test_so_tay.py tests/test_ho_so_chu_de.py tests/test_openai_goi_lai.py -q` | **`151 passed`** | Trong worktree có symlink tạm `data` & `frontend/dist` (đã gỡ ngay sau khi chạy) |
| Nợ A.2 `CO_SUA_LICH_TAT` (`test_cong_dot_1`) | `pytest tests/test_cong_dot_1.py -k test_weather_and_feature_routes -q` | **`1 passed, 22 deselected`** | Chỉ chạy test bị nợ A.2 ảnh hưởng |
| Generator offline (`test_openai_full_corpus_generator`) | `pytest tests/test_openai_full_corpus_generator.py -k "not test_real_environment_builds_openai_generator and not test_empty_or_blank_input_rejected_before_network" -q` | **`7 passed, 2 deselected`** | Loại 2 test cần `OPENAI_API_KEY` (`0 USD`) |
| `2B/3A` + `tra_web` offline + `dot4a` | `pytest tests/test_nang_cap_2b_3a.py -q`, `pytest tests/test_b6_tra_web.py -k "..." -q`, `pytest tests/test_dot4a_harness.py -k test_dot4a_flags_default_off_in_code_and_settings -q` | **`9 passed`** + **`154 passed, 13 deselected`** + **`1 passed, 7 deselected`** | Loại các ca Qdrant loopback (`127.0.0.1` bị chặn trong sandbox) |
| Sạch diff | `git diff --check` | Exit `0` (không lỗi khoảng trắng) | Toàn bộ diff nhánh |

**Chưa làm / tự hoãn:** chưa chạy test Qdrant live và chưa gọi OpenAI API có phí — chờ `@eval` đo từng mũi trên nhánh/công tắc theo `KE_HOACH_DOT8.md` đã được duyệt.

**Dòng kết:** Phép kiểm offline chưa chứng minh chất lượng trả lời/chi phí thực tế của model `gpt-6-luna` (chỉ kiểm cấu trúc request, schema và bất biến cờ tắt); hướng kế tiếp là giữ nguyên công tắc mặc định tắt trên nhánh để `@eval` đo cặp từng mũi 8.1a → 8.1b → 8.1c → 8.2 → 8.3 bằng nguồn đã chốt; phép kiểm rẻ tiếp theo là các lệnh `--dry-run` (`0 USD`) của từng harness Đợt 8.
