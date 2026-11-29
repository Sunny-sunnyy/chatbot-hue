# Review: Đợt 9 Nhịp 1 — Backend (`p26-b-dot9-backend`)

Decision: ready_for_user_confirmation
Người kiểm: verifier (Review chéo độc lập Đợt 9)
Date: 16:38 29/11/2026
Canonical guide: `/home/minhhieu/hue_rag/data/dot9_chuan_bi_2026-11-29/KE_HOACH_DOT9.md` (`sha256: 3766922397f0`)
Implementation report: `report_agent/2026-11-29/b_dot9_nhip1.md` (`p26-b-dot9-backend @ 0456fd4ede0428cf7cd857a8d95a31365f1596e4`)

## 1. Phạm vi đã review

- Kiểm tra diff đầy đủ `git diff 741eb370..0456fd4e` (23 file, `+1620 / -64`): `backend/api/{conversations.py,lich_ics.py,lich_pptx.py}`, `backend/api/routes/{chat.py,hoan_tac.py,so_tay.py,xuat.py}`, `backend/llm/{assistant.py,goi_y_luu_tru.py,len_ke_hoach.py,luu_tru_lich.py,quan_lich.py,tra_web.py}`, `backend/ops/preflight.py`, 5 file test cập nhật (`test_dot5a_ics_deeplink.py`, `test_dot5a_slide_designer.py`, `test_hoan_tac.py`, `test_luu_tru_lich.py`, `test_so_tay.py`), 3 file test mới (`test_dot9_lich_rev.py`, `test_dot9_bao_mat_harness.py`, `test_dot9_preflight.py`) và `report_agent/2026-11-29/b_dot9_nhip1.md`. Không có file ngoài phạm vi (`frontend/**`, `backend/tests/test_static_ui.py`, `bai_hoc/**`, `session_prompt/**`, `backend/retrieval/**` đều nguyên vẹn).
- Đọc đầy đủ `backend/ops/preflight.py`, `backend/tests/test_dot9_lich_rev.py`, `backend/tests/test_dot9_bao_mat_harness.py`, `backend/tests/test_dot9_preflight.py`, phần sửa trong `tra_web.py`, `chat.py`, `len_ke_hoach.py`, `xuat.py`, `so_tay.py`, `hoan_tac.py`, `full_corpus_prompt.py:276,632` trong thư mục kiểm tách riêng `/tmp/hr_v_dot9_backend` (đã xoá sạch sau khi xong).
- Đối chiếu hợp đồng hai chiều giữa `p26-b-dot9-backend` và `p26-c-dot9-frontend`:
  - `lich_rev` được tạo ở `len_ke_hoach.chuan_bi`, lưu và xoay vòng trong `ConversationStore`, truyền qua sự kiện SSE `lich_khung` / `lich_trinh` / `/api/chat` / `POST /api/lich/hoan_tac`, khớp đúng nơi frontend đọc (`lich.lich_rev`) và gửi lại qua `?rev=` / `body.rev`.
  - `409 lich_da_cu` trên cả 4 endpoint (`GET /api/lich/ics`, `GET/POST /api/lich/pptx`, `POST /api/so_tay`) kèm tương thích ngược khi bỏ trống `rev`.
  - Câu `409` của `so_tay.py` (`"Bạn cần một lịch để tạo sổ tay."`), `hoan_tac.py`, và bộ chữ bỏ `"chưa kiểm"` ở `luu_tru_lich.py`, `lich_pptx.py`, `lich_ics.py` (`"Gợi ý giờ nhận phòng"` / `"Gợi ý giờ trả phòng"`), `quan_lich.py`, `goi_y_luu_tru.py`, `assistant.py` khớp hoàn toàn với frontend; giữ nguyên câu dặn chống tiêm lệnh ở `full_corpus_prompt.py:276,632`.

## 2. Findings

**Không có `blocker` và không có `major`.**

- `minor-1` (`backend/api/lich_pptx.py:320`): điều kiện chống lặp nhãn dùng `if "giá và phòng còn trống" not in disclaimer:` thay vì kiểm hằng `DISCLAIMER_O_DAU` trực tiếp. Với `ltl.NHAN` hiện tại không gây lặp.
- `minor-2` (`backend/ops/preflight.py:438`): với `--profile demo-local`, khi chạy trên nhánh backend chưa có `frontend/dist/index.html`, `local_assets` trả `DEGRADED` (`missing_frontend_dist`, `exit_code=1`); sau khi gộp cùng `p26-c-dot9-frontend` (đã dựng `frontend/dist`) thì điều kiện này thông qua bình thường.

## 3. Cách người kiểm chạy lại thật

Tách mã commit `0456fd4e` ra `/tmp/hr_v_dot9_backend` (nối `data`, `.venv`), chạy lần lượt:

1. `git diff --check 741eb370..0456fd4e`
2. `grep -rni "chưa kiểm" /tmp/hr_v_dot9_backend/backend/api /tmp/hr_v_dot9_backend/backend/llm /tmp/hr_v_dot9_backend/backend/ops /tmp/hr_v_dot9_backend/backend/tests`
3. Probe Python độc lập (`tra_web._link_sach` với `0.0.0.0`, `127.1`, `2130706433`, `user@host`, strip `utm_*` + `kiem_muc_web` đối chiếu số tiền/giờ theo đúng `[w1]` vs `[w2]` từng đoạn).
4. `pytest` không mạng (`0 USD`) trên 14 file (`test_dot9_*`, `test_hoan_tac`, `test_dot5a_*`, `test_luu_tru_lich`, `test_so_tay`, `test_quan_lich`, `test_lich_pptx`, `test_dot7_cum1`, `test_p10_anh`, `test_b6_tra_web`, `test_b3_memory`).
5. `pytest` có Qdrant `:6335` thật (ngoài sandbox chặn loopback) cho `tests/test_b3_memory.py tests/test_b6_tra_web.py`.
6. `python -B -m ops.preflight --profile demo-local --json` với `OPENAI_API_KEY="" SERPER_API_KEY=""` (ngoài sandbox chặn loopback/mạng).

## 4. Kết quả quan sát

- `git diff --check 741eb370..0456fd4e`: thoát `0`, không lỗi whitespace/conflict.
- `grep -rni "chưa kiểm"`: chỉ còn `full_corpus_prompt.py:276,632` (giữ theo kế hoạch), comment/docstring nội bộ và fixture mô phỏng `test_dot8_chuan_bi.py:404`.
- Probe độc lập `tra_web`: `TRA_WEB_PROBE_OK`.
- `pytest` trong sandbox trên 14 file: `352 passed, 20 deselected` (6 ca Qdrant trong `test_b3_memory.py` báo `ConnectError [Errno 111]` do sandbox chặn loopback `:6335`).
- `pytest` với Qdrant `:6335` thật (`tests/test_b3_memory.py tests/test_b6_tra_web.py`): **`181 passed, 1 warning in 31.68s`** (`0` lỗi).
- `ops.preflight --profile demo-local --json` (chạy ngoài sandbox, `OPENAI_API_KEY=""`, `SERPER_API_KEY=""`): `elapsed_ms: 1631.3`; `qdrant: OK (68.4ms, qdrant_ok)`, `open_meteo: OK (697.4ms)`, `nchmf: OK (528.8ms)`, `osm_tiles: OK (1575.9ms)`, `openai: BLOCKED (missing_api_key)`, `serper: DEGRADED (missing_api_key)`, `local_assets: DEGRADED (missing_frontend_dist)`.

## 5. Giới hạn hoặc phần chưa chạy

- Chưa chạy `ops.preflight --live` với `OPENAI_API_KEY`/`SERPER_API_KEY` thật, chưa chạy 3 ca live bảo mật (`#18–#20`), và chưa chạy Playwright E2E trên bản đã gộp cả `backend` + `frontend` (thuộc bước đo kế tiếp của `eval`).

## 6. Decision và bước tiếp theo

- **READY** cho nhánh `p26-b-dot9-backend @ 0456fd4ede0428cf7cd857a8d95a31365f1596e4` (hợp đồng với `p26-c-dot9-frontend @ e7d0f1030cfc825451761e19990dccfb77cdae2e` đã khớp).
- Lượt review này KHÔNG cho biết gì: hành vi model/OpenAI thật ở `#18–#20`, `ops.preflight` với `.env` thật và Playwright E2E sau khi gộp hai nhánh. Hướng rộng hơn: `coordinator` gộp hai nhánh Nhịp 1, rồi giao `eval` chạy `ops.preflight` với `.env` + 3 ca live bảo mật + Playwright E2E.
