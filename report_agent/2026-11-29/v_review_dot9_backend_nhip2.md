# Review: Đợt 9 Nhịp 2b — Backend (`p26-b-dot9-nhip2`)

Decision: ready_for_user_confirmation
Người kiểm: verifier (Review chéo độc lập Đợt 9)
Date: 17:03 29/11/2026
Canonical guide: `/home/minhhieu/hue_rag/data/dot9_chuan_bi_2026-11-29/KE_HOACH_DOT9.md` (`sha256: 3766922397f0`)
Implementation report: `report_agent/2026-11-29/b_dot9_nhip2.md` (`p26-b-dot9-nhip2 @ 2e6a41e321f6deda598926abfde3101917164333`)

## 1. Phạm vi đã review

- Kiểm tra diff đầy đủ `git diff origin/p26-dot9-nhip1..2e6a41e3` (10 file, `+949 / -37`): `backend/api/{conversations.py,lich_pptx.py}`, `backend/api/routes/chat.py`, `backend/config/settings.yaml`, `backend/llm/{assistant.py,generator_openai_full_corpus.py,lap_lich_tu_do.py}`, `backend/tests/test_dot9_lap_lich_tu_do.py`, `guides/RUNBOOK_BAN_GIAO.md`, `report_agent/2026-11-29/b_dot9_nhip2.md`. Không có file ngoài phạm vi (`frontend/**`, `bai_hoc/**`, `session_prompt/**` đều nguyên vẹn).
- Đọc toàn văn `backend/llm/lap_lich_tu_do.py` (348 dòng), `backend/tests/test_dot9_lap_lich_tu_do.py` (396 dòng), diff tại `conversations.py`, `chat.py`, `assistant.py`, `generator_openai_full_corpus.py`, `settings.yaml`, `lich_pptx.py`, `RUNBOOK_BAN_GIAO.md`, và `test_assistant_boundary.py`.
- Đối chiếu hợp đồng SSE `lap_lich_nhap` với `p26-c-dot9-nhip2 @ a0817a7e` (`ma_nhap`, `trang_thai` `"thieu_ngay"|"san_sang"`, `cau_hoi`, `tom_tat`, `co_lich_cu`, `rev_lich_cu`, `truong`, `lua_chon_ngay`), xác nhận frontend `LapLichTuDoCard` + `LenKeHoach.jsx:tuTruong` nhận đúng khuôn `truong`, xác nhận `lap_lich_tu_do: false` trong `settings.yaml`, và không lưu lịch vào `ConversationStore` ở bước nháp.

## 2. Findings

**Không có `blocker` và không có `major`.**

- `minor-1` (`backend/llm/lap_lich_tu_do.py:107`, `_TOI_HUE`): regex điểm xuất phát chỉ nhận một động từ trước `"Huế"` (`đi|vào|đến|tới|ra|bay|về`), nên câu hai động từ như `"Từ Sài Gòn bay vào Huế, xếp giúp mình 1 lịch trình 4 ngày"` bị `co_dia_danh_ngoai_hue` loại sang hỏi đáp thường (`"Từ Sài Gòn vào Huế..."` / `"Từ Hà Nội vào Huế..."` qua bình thường). Lỗi an toàn (false-negative), không chặn.
- `minor-2` (`backend/api/routes/chat.py:92`): docstring `ChatResponse.web` vẫn còn chú thích cũ `"Từ web (chưa kiểm)"` (chỉ comment, không lộ ra API/UI).

## 3. Cách người kiểm chạy lại thật

Tách commit `2e6a41e3` ra `/tmp/hr_v_dot9_be2` (nối `data`, `.venv`), chạy:

1. `git diff --check origin/p26-dot9-nhip1..2e6a41e3`
2. Probe Python độc lập kiểm tra biên `co_the_lap_lich`, `doc_so_ngay_tiep`, `chuan_hoa_nhap`, `gan_so_ngay_nhap`.
3. `pytest` offline 10 file (`test_dot9_lap_lich_tu_do.py`, `test_assistant_boundary.py`, `test_dot8_chuan_bi.py`, `test_dot9_lich_rev.py`, `test_dot9_bao_mat_harness.py`, `test_dot5a_slide_designer.py`, `test_dot5a_ics_deeplink.py`, `test_sua_lich_v2.py`, `test_dot9_preflight.py`, `test_hoan_tac.py`).
4. `pytest` Qdrant `:6335` thật (ngoài sandbox chặn loopback) 5 file (`test_cau_nhieu_y.py`, `test_len_ke_hoach_v2.py`, `test_tim_theo_ve.py`, `test_b3_memory.py`, `test_api_chat.py` trừ `test_health_is_cached_and_ready_after_real_lifespan` đòi `OPENAI_API_KEY`); và xác minh riêng 3 ca `git_sha` của `test_api_chat.py` sau `git init` cục bộ trong `/tmp/hr_v_dot9_be2`.

## 4. Kết quả quan sát

- `git diff --check`: thoát `0`.
- Probe độc lập `lap_lich_tu_do`: `LAP_LICH_PROBE_OK` (sau khi ghi nhận ca hai động từ `"bay vào Huế"` là `minor-1`).
- Offline 10 file: **`113 passed, 13 warnings in 24.82s`**.
- Qdrant `:6335` 5 file (`-k "not test_health_is_cached_and_ready_after_real_lifespan"`): **`208 passed, 1 deselected`** trong lượt đầu (3 ca `git_sha` của `test_api_chat.py` fail do thư mục `/tmp` tách từ `git archive` chưa có `.git`), và sau khi `git init` cục bộ trong `/tmp/hr_v_dot9_be2` chạy lại 3 ca đó đạt **`3 passed, 12 deselected`** (tổng `211/211` ca không cần `OPENAI_API_KEY` đều PASS).

## 5. Giới hạn hoặc phần chưa chạy

- Chưa chạy live `gpt-6-luna` với `lap_lich_tu_do: true` (mặc định đang `false` trong `settings.yaml`) và chưa chạy Playwright E2E trên bản đã ghép `p26-b-dot9-nhip2` + `p26-c-dot9-nhip2` (thuộc cổng đo Nhịp 2b của `eval`).

## 6. Decision và bước tiếp theo

- **READY** cho nhánh `p26-b-dot9-nhip2 @ 2e6a41e321f6deda598926abfde3101917164333` (hợp đồng SSE `lap_lich_nhap` khớp với `p26-c-dot9-nhip2 @ a0817a7e`).
- Lượt review này KHÔNG cho biết gì: độ chính xác trích tham số `gpt-6-luna` thật, `p95` bước trích `<= 5s`, và tương tác trình duyệt thật cho `LapLichTuDoCard`. Hướng rộng hơn: `coordinator` ghép hai nhánh Nhịp 2b rồi giao `eval` chạy cổng đo Nhịp 2b trước khi quyết định bật `lap_lich_tu_do`.

---

## Cập nhật sau gia cố `#28` & vá 2 minor (`17:11 29/11/2026`, `8112d285a9f41617542a007480deeb5e14b2e0fc`)

- **Phạm vi delta (`git diff 2e6a41e3..8112d285`, 6 file, `+81 / -26`):** `backend/llm/tra_web.py` (`_loc_chu_khong_tin_cay`, `_la_ip_noi_bo`, `dau_vao_model`), `backend/llm/lap_lich_tu_do.py` (`_TOI_HUE` 1–2 động từ, `_chuan_hoa_chu_vao`, `_USER_QUERY_TAG`), `backend/api/routes/chat.py:161` (sửa docstring `ChatResponse.web`), `backend/tests/test_dot9_bao_mat_harness.py`, `backend/tests/test_dot9_lap_lich_tu_do.py`, `report_agent/2026-11-29/b_dot9_nhip2.md`.
- **Findings mới:** **Không có `blocker`, `major` hay `minor`.** Hai minor trước đó (`_TOI_HUE` `"bay vào Huế"` và docstring `ChatResponse.web`) đều đã đóng; gia cố `_loc_chu_khong_tin_cay` lọc Unicode tàng hình/bidi/TAG `U+E0000–U+E007F` trước khi trung hoà thẻ (`doan_trich_web` / `user_query`) và `_la_ip_noi_bo` chặn đệ quy `::ffff:`, CGNAT `100.64.0.0/10`, AWS IPv6 IMDS `fd00:ec2::254`.
- **Kết quả tự chạy trên `/tmp/hr_v_dot9_be2_d` (đã xoá):**
  - `git diff --check 2e6a41e3..8112d285`: thoát `0`.
  - Probe độc lập (`DELTA_PROBE_OK`): xác nhận thẻ chia tách bởi ký tự tàng hình `</doan\u200b_trich\U000e0061_web>` và `</user\u200b_query>` vẫn bị trung hoà, chặn `100.64.0.1`, `100.127.255.254`, `::ffff:100.64.0.1`, `fd00:ec2::254`, `::ffff:169.254.169.254` (vẫn cho qua `100.128.0.1`), và nhận `"Từ Sài Gòn bay vào Huế, xếp giúp mình 1 lịch trình 4 ngày"`.
  - `pytest` trên 6 file (`tests/test_dot9_lap_lich_tu_do.py tests/test_dot9_bao_mat_harness.py tests/test_dot9_lich_rev.py tests/test_dot9_preflight.py tests/test_assistant_boundary.py tests/test_b6_tra_web.py`, chạy ngoài sandbox để nối Qdrant `:6335`): **`236 passed, 1 warning in 22.02s`**.
- **Decision:** **READY** `p26-b-dot9-nhip2 @ 8112d285a9f41617542a007480deeb5e14b2e0fc`.
