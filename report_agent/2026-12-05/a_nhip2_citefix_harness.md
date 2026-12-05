# Báo cáo Bước `2B` (`p34-nhip2-citefix-harness`) — `21:23 05/12/2026`

- **Phạm vi:** Nhịp 2 Bước `2B` (Hạng `#5` `SentenceStreamBuffer + CiteFix`, Hạng `#6` & `#8` Retrieval O(1) + `context_manifest.yaml` + Haversine, Hạng `#7` `ly_do_ngan` + `SuaLichOutputChuan` + neo quán ăn + `parallel_tool_calls=True`).
- **Chi phí API:** **`$0,00 USD`** (chỉ chạy kiểm chứng offline trên `/tmp/hr_2b`, không gọi API trả phí).

## 1. Bảng kết quả (người dùng làm được / chưa làm được)

| Mục | Trạng thái | Chi tiết thực thi (`file`) |
|---|---|---|
| Hạng `#5`: `SentenceStreamBuffer + CiteFix` (`< 5ms`) | **Đã làm** | `backend/llm/citations.py` (`citefix_sentence`, `citefix_answer`, `SentenceStreamBuffer` kèm chốt an toàn chỉ vá khi lượt đã có ít nhất 1 trích dẫn `[n]`), `backend/llm/assistant_parts/streaming.py` (đệm 1 câu trước khi phát SSE `delta`), `backend/llm/assistant_parts/rewrite.py` (thử `CiteFix` tất định trước khi gọi LLM `goi_viet_lai`). |
| Hạng `#6`: Retrieval cơ học `O(1)` + `the_noi` đơn ý + lỗi nhớ `#62` | **Đã làm** | `backend/retrieval/full_corpus.py` (`lay_doan` dùng `client.retrieve` theo `UUID5` O(1)), `backend/embedding/sparse.py` (cache `SparseState.vocab_map` một lần), `backend/config/settings.yaml` (gỡ 2 tokenizer chết `e5-base`, `huydang-dek21`), `backend/llm/assistant_parts/retrieval_tools.py` (mở `the_noi_sau_tim` cho câu đơn ý `HOI_HEP`), `backend/api/conversations.py` (vá lỗi nhớ `#62` khi `lich_san` không được trích). |
| Hạng `#8`: `context_manifest.yaml` + `test_context_sync.py` + Haversine | **Đã làm** | `backend/config/context_manifest.yaml` (khai báo 9 bảng JSON kèm `nguon_goc`, `pham_vi_do_phu`, `ngay_ra_soat`), `backend/llm/distances.py` & `backend/llm/assistant_parts/flags.py` (`uoc_tinh_haversine` × `1,32` + phạt qua sông Hương, gắn nhãn `"ước tính theo tọa độ"` cho 23 điểm có tọa độ chưa có trong `khoang_cach_v1.json`), `backend/tests/test_context_sync.py` (`< 1s`). |
| Hạng `#7`: `ly_do_ngan` + `SuaLich` + neo quán ăn + `parallel_tool_calls` | **Đã làm** | `backend/llm/schedule_edit/models.py`, `backend/llm/freeform_planning.py`, `backend/llm/generation/schemas.py` (`ly_do_ngan` đứng đầu khuôn Structured Output, `cau_hoi_kem` + `SuaLichOutputChuan`), `backend/llm/itinerary_dining.py` & `backend/llm/planning_service.py` (neo quán ăn các ngày không đổi buổi, giảm trôi quán ngày giữ nguyên về `0%`), `backend/llm/generation/agent_factory.py` (`parallel_tool_calls=True`). |
| Chưa làm / tự hoãn | — | Không có trong phạm vi `2B`; đo cặp live (`thay_chu`, `p95`, `TTFT`, `ToolCallAccuracy`) nằm ở Bước `2D` (`< $0,10 USD`) sau khi hoàn tất `2C` và review chéo độc lập. |

## 2. Lệnh kiểm & đầu ra thật (trên `/tmp/hr_2b`)

| Lệnh kiểm | Đầu ra thật |
|---|---|
| `VIRTUAL_ENV=/home/minhhieu/hue_rag/.venv uv run --active ruff check backend/` | `All checks passed!` (`0` lỗi) |
| `VIRTUAL_ENV=/home/minhhieu/hue_rag/.venv uv run --active pytest -q` trên `14` tệp chạm đường đổi (`test_context_sync`, `test_nhip2_citefix_harness`, `test_citations`, `test_distances`, `test_place_cards`, `test_itinerary_dining`, `test_memory_answer_with_itinerary`, `test_full_corpus_retrieval`, `test_schedule_edit`, `test_schedule_edit_with_question`, `test_freeform_planning`, `test_refactor_characterization`, `test_chat_stream`, `test_b2_tool_loop`) | `377 passed` + `16 passed in 8.16s` sau khi đồng bộ 1 ký tự SHA256 `HanhDongToiHoi` (`100% PASS`) |
| `VIRTUAL_ENV=/home/minhhieu/hue_rag/.venv bash scripts/check_fast.sh` | `All checks passed!` + `28 passed, 10 warnings in 13.88s` (`< 25s`) |
| `git -C /tmp/hr_2b diff --check` | `0` lỗi khoảng trắng / xung đột |

- **Lưu ý gộp ở `2E`:** Nhánh `2B` và nhánh `2A` (`52fdc822`) cùng chạm `streaming.py`, `rewrite.py`, `distances.py`, `agent_factory.py`, `test_refactor_characterization.py` — khi gộp `--squash` ở `2E` cần giữ cả 2 phần thay đổi.
- **Một dòng cuối:** Phép kiểm offline này KHÔNG đo độ trễ thật `p95` / tỷ lệ `thay_chu` hay số vòng mạng `parallel_tool_calls` trên `gpt-6-luna` (sẽ đo cặp trực tiếp ở Bước `2D`); hướng rộng hơn thấy được: `kg_le_ba_dang` hiện cố ý để `vi_do=None` trong `diem_toa_do_v12.json` theo `ly_do_null` nên giữ nguyên không đoán tọa độ; đếm rẻ nhất bằng `test_context_sync.py` (`0 USD`, `< 1s`).
