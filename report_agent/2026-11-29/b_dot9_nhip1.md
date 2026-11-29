# Báo cáo Session B — Đợt 9 Nhịp 1 (Backend P0 / Bảo mật / Copy / Pre-flight)

- **Thời điểm:** `16:33 29/11/2026` (giờ `date`)
- **Nhánh:** `p26-b-dot9-backend` (từ `main @ 741eb370`)
- **Chi phí OpenAI:** `0 USD` (toàn bộ unit test và smoke Qdrant dùng `OPENAI_API_KEY=""`)

## 1. Bảng bàn giao

| Đã làm | Chưa làm / ngoài phạm vi | Tự hoãn + lý do |
|---|---|---|
| **(a) P0 `lich_rev` & chặn xuất lịch cũ `409`:** bổ sung `lich_rev` (hex ngắn đổi sau mỗi lần lưu / sửa / hoàn tác) ở `backend/api/conversations.py`, gắn vào `lich` / `lich_v2` tại `backend/llm/len_ke_hoach.py`, `backend/api/routes/chat.py`, `backend/api/routes/hoan_tac.py`; đối chiếu `rev` (tương thích ngược khi bỏ trống) tại `backend/api/routes/xuat.py` (`GET /api/lich/ics`, `GET/POST /api/lich/pptx`) & `backend/api/routes/so_tay.py` (`POST /api/so_tay?rev=...`), trả HTTP `409` `error.code="lich_da_cu"`. Viết `backend/tests/test_dot9_lich_rev.py`, cập nhật `backend/tests/test_hoan_tac.py`. | 3 ca live bảo mật (`#18–#20`), chạy `ops.preflight` với khoá thật từ `.env` và Playwright E2E (thuộc phạm vi phiên đo). | Không dựng `frontend/dist` trong worktree backend (độc lập nhánh `p26-c-dot9-frontend`). |
| **(b) P0 hậu kiểm nguồn web & URL công khai (`backend/llm/tra_web.py`):** nâng `kiem_muc_web` đối chiếu số tiền và chuỗi số theo đúng các ID `[w n]` được trích trong **từng đoạn văn** (không dùng hợp tập cả sổ web); siết `_link_sach` chặn credentials (`user:pass@`), ký tự điều khiển (kể cả percent-encoded), hostname đơn nhãn, `localhost`/`.local`/`.internal` và IP private/loopback/link-local/IPv4-mapped qua `ipaddress`. | — | — |
| **(c) Đồng bộ câu chữ bỏ `"chưa kiểm"` & câu `409`:** cập nhật `luu_tru_lich.py`, `lich_pptx.py`, `lich_ics.py` (`"Gợi ý giờ nhận phòng"` / `"Gợi ý giờ trả phòng"` + `DISCLAIMER_O_DAU` dùng hằng số), `quan_lich.py`, `goi_y_luu_tru.py`, `assistant.py`, `so_tay.py`, `hoan_tac.py` và 4 bộ test cũ (`test_dot5a_ics_deeplink.py`, `test_dot5a_slide_designer.py`, `test_luu_tru_lich.py`, `test_so_tay.py`). Giữ nguyên lời dặn chống tiêm lệnh ở `full_corpus_prompt.py:276,632`. | — | — |
| **(d) Bộ `17` test phòng vệ `0 USD`:** tạo `backend/tests/test_dot9_bao_mat_harness.py` phủ đủ 17 ca #1–#17 Mục 3c (`KET_QUA_6_2_SOL_SAU_DOT8.md`). | — | — |
| **(e) CLI `Pre-flight Check`:** tạo `backend/ops/preflight.py` (`python -m ops.preflight --profile demo-local|aws [--json] [--strict-demo] [--live]`) không import `api.app`, không nạp embedding; kiểm 6 nhóm đích ngoài + gói ảnh/manifest + `dong_goi.sh`/`compose.yml`, timeout `4.5s`/đích, deadline `15s`, mã `OK/SLOW/DEGRADED/BLOCKED/SKIPPED`, exit `0/1/2`, không lộ secret/body. Viết `backend/tests/test_dot9_preflight.py`. | — | — |

## 2. Lệnh kiểm & đầu ra thật

| Lệnh kiểm | Đầu ra |
|---|---|
| `cd backend && PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 UV_OFFLINE=1 OPENAI_API_KEY="" uv run --no-sync --no-cache python -B -m pytest -p no:cacheprovider -q tests/test_dot9_lich_rev.py tests/test_dot9_bao_mat_harness.py tests/test_dot9_preflight.py tests/test_hoan_tac.py tests/test_dot5a_ics_deeplink.py tests/test_dot5a_slide_designer.py tests/test_luu_tru_lich.py tests/test_so_tay.py tests/test_quan_lich.py tests/test_lich_pptx.py tests/test_dot7_cum1.py tests/test_p10_anh.py tests/test_b6_tra_web.py -k "not deps and not open_gate and not chat_route and not flag_off and not route_sends and not whole_turn and not disaster_turn and not opens_gate"` | `344 passed, 20 deselected, 23 warnings in 41.98s` |
| `cd backend && PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 UV_OFFLINE=1 OPENAI_API_KEY="" uv run --no-sync --no-cache python -B -m pytest -p no:cacheprovider -q tests/test_b3_memory.py tests/test_b6_tra_web.py` *(chạy với Qdrant `:6335` thật)* | `181 passed, 1 warning in 34.69s` |
| `cd backend && PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 UV_OFFLINE=1 OPENAI_API_KEY="" SERPER_API_KEY="" uv run --no-sync --no-cache python -B -m ops.preflight --profile demo-local --json` | `elapsed_ms: 1125.1`; `qdrant: OK (77.4ms, qdrant_ok)`, `open_meteo: OK (690.3ms)`, `nchmf: OK (496.2ms)`, `osm_tiles: OK (1059.9ms)`; `openai/serper` báo thiếu khoá theo chủ đích 0đ, `local_assets: DEGRADED (missing_frontend_dist)` do worktree chưa gộp build frontend. |
| `git diff --check` | Thoát mã `0`, rỗng (không lỗi trắng/dòng thừa). |
| `git grep -ni "chưa kiểm" -- backend/ ':!knowledge-base-hue'` | Chỉ còn `full_corpus_prompt.py:276,632` (giữ theo yêu cầu), comment/docstring nội bộ và fixture `test_dot8_chuan_bi.py:404`. |

Phép kiểm này chưa chạy OpenAI/Serper live (`--live`, `#18–#20`) và chưa gộp cùng `frontend/dist` của nhánh frontend; bước hợp lý tiếp theo là kiểm chéo tích hợp `lich_rev` giữa hai nhánh rồi giao phiên đo chạy `ops.preflight` với `.env` thật và Playwright E2E.
