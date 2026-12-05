# Biên bản Review Chéo Ngữ Cảnh Trắng — Nhịp 2 (`2A`, `2B`, `2C`)

- **Thời điểm:** Vòng 1 `21:35 05/12/2026` · **Vòng 2 (kiểm toán vá `2C @ c81a9a69`):** `21:38 05/12/2026` (giờ `date`)
- **Vai trò:** Reviewer độc lập ngữ cảnh trắng (chỉ đọc code & `git diff`, không sửa code sản phẩm/test, `$0,00 USD`).
- **Mốc `main` hiện tại:** `3f7fc715` (cập nhật 5 file sổ sau `2A`; nền code trước đó `48da492f`).
- **Quyết định đang chờ:** Gộp `--squash` 3 nhánh vào `main` ở Bước `2E` + đo cặp live `< $0,10 USD`.
- **Kết luận tổng thể (Vòng 2):** **`APPROVED`** — **`0` blocker · `0` major mở (đã đóng cả `2/2` Giỏ 1 ở `2C @ c81a9a69`) · `4` minor (Giỏ 2) · `3` gợi ý (Giỏ 3)**.
  - Nhánh `2A` (`52fdc822`): **APPROVED (`0` Giỏ 1)** — sẵn sàng gộp.
  - Nhánh `2B` (`c252b6d5`): **APPROVED (`0` Giỏ 1)** — sẵn sàng gộp.
  - Nhánh `2C` (`c81a9a69`, vá từ `feefb083`): **APPROVED (`0` Giỏ 1 mở; `F1-01` & `F1-02` ĐÃ ĐÓNG)** — sẵn sàng gộp.

---

## 1. Bảng Tóm Tắt 3 Nhánh

| Bước | Nhánh Git | SHA | Merge-base vs `main` | Số tệp đổi thực (`main...<nhánh>`) | Dòng `+ / -` | Luật cứng `HIEN_TRANG.md` §4 | Giỏ 1 | Kết luận nhánh |
| :-: | :--- | :---: | :---: | :-: | :-: | :--- | :-: | :-: |
| **2A** | `p34-nhip2-luutru-cache` | `52fdc822` | `48da492f` *(lùi 1 commit docs so với `main @ 3f7fc715`)* | `25` | `+810 / -99` | Đạt (`0` tệp xóa, không bịa giá, không lộ bí mật) | `0` | **APPROVED** |
| **2B** | `p34-nhip2-citefix-harness` | `c252b6d5` | `3f7fc715` | `22` | `+945 / -93` | Đạt (`0` tệp xóa, `AgentOutputSchema(strict=True)` PASS) | `0` | **APPROVED** |
| **2C** | `p34-nhip2-config-fe-ci` | `c81a9a69` *(vá từ `feefb083`)* | `3f7fc715` | `11` | `+553 / -209` | Đạt (`0` tệp xóa, `settings.yaml=47` dòng `< 60`, `attributionControl: false`, không `-n auto`, `dung_ngu_canh.py` `9/9` file `data/`) | `0` *(đã đóng `2`)* | **APPROVED** |

> **Lưu ý về `merge-base` của `2A`:** `git diff main..p34-nhip2-luutru-cache` hiện 30 tệp vì `main @ 3f7fc715` có thêm 1 commit docs cập nhật 5 file sổ (`LO_TRINH_4_NHIP_CHIA_NHO.md`, `CURRENT_HANDOFF.md`, `HIEN_TRANG.md`, `VIEC_DANG_MO.md`, `STATUS_A.md`). Diff thực `git diff main...p34-nhip2-luutru-cache` (`48da492f..52fdc822`) chỉ chạm **25 tệp** và hoàn toàn không đụng 5 file sổ đó — khi `git merge --squash p34-nhip2-luutru-cache` vào `main`, 5 file sổ của `main` được giữ nguyên an toàn.

---

## 2. Ma Trận Chồng File Giữa `2A` / `2B` / `2C` & Cách Hòa Giải An Toàn Ở Bước `2E`

Tổng số tệp duy nhất trên 3 nhánh (tính theo diff thực `main...<nhánh>`): **`52` tệp**, trong đó có **`6` tệp chồng** (không có tệp nào chồng cả 3 nhánh; commit vá `c81a9a69` chỉ thêm `backend/tests/test_settings_env.py`, không làm phát sinh tệp chồng mới):

| # | Tệp chồng | Nhánh chạm | Mức xung đột khi gộp | Cách hòa giải an toàn bắt buộc ở Bước `2E` |
| :-: | :--- | :---: | :---: | :--- |
| 1 | `backend/config/settings.yaml` | `2B`, `2C` | Trùng khối `embedding_models` | **Lấy trọn `settings.yaml` của `2C`** (`46` dòng, `preset: v1`). Kiểm chứng bằng Python đã xác nhận `_PRESET_V1` trong `backend/core/settings_loader.py` của `2C` đã gỡ sẵn 2 tokenizer chết (`e5-base`, `huydang-dek21`) khớp 100% ý của `2B`. |
| 2 | `backend/llm/assistant_parts/streaming.py` | `2A`, `2B` | Sát dòng tại `_prepare_stream_call` (`L201–L205`) | **Giữ cả 2 phần theo thứ tự:** ngay sau `generator.start_tools_stream(...)`, đặt dòng của `2A` (`trace.turn_agent = getattr(st.call_log, "turn_agent", None)`) rồi đến 2 dòng của `2B` (`st.cho_kiem = ...`, `st.sent_buf = SentenceStreamBuffer() ...`), cộng toàn bộ `_handle_delta` & `_emit_post_stream` của `2B`. |
| 3 | `backend/llm/assistant_parts/rewrite.py` | `2A`, `2B` | Rời vùng (gộp tự động sạch) | Giữ cả 2: `2A` ở `goi_viet_lai` (`generate_rewrite_with_agent`) & `_cuu_luu_tru_du_phong(..., query=query)`; `2B` ở import `citefix_answer`/`select_cited_sources` & nhánh CiteFix đầu `viet_lai_trich_dan_cau`. |
| 4 | `backend/llm/distances.py` | `2A`, `2B` | Rời vùng (chỉ kiểm import đầu file) | Giữ cả 2: import `math` + `field` + `uoc_tinh_haversine` + `path_toa_do` + `bang_phut` + Haversine trong `ket_qua` của `2B`, cùng `_bo_dau` + `chuan_ma` của `2A`. |
| 5 | `backend/llm/generation/agent_factory.py` | `2A`, `2B` | Rời vùng (gộp tự động sạch) | Giữ cả 2: `router_settings` (`hue_router_gpt6_v1`), `_flexible_cache_key` (`hue_assistant_lh_v2*`), `build_turn_assistant` của `2A`, cùng `parallel_tool_calls=True` ở `L191` của `2B`. |
| 6 | `backend/tests/test_refactor_characterization.py` | `2A`, `2B` | Rời vùng (gộp tự động sạch) | Giữ cả 2 bảng SHA256: `EXPECTED_INSTRUCTION_SHA256` của `2A` (`L21–L48`) và `EXPECTED_OUTPUT_SCHEMA_SHA256` của `2B` (`L162–L191`). |

> **Thứ tự gộp khuyến nghị ở `2E`:** `2A` → `2B` → `2C` (vì `2C` ghi đè gọn `settings.yaml` cuối cùng), sau đó chạy `uv run pytest -q backend/tests/test_refactor_characterization.py backend/tests/test_context_sync.py backend/tests/test_settings_env.py backend/tests/test_be_rag_patches.py`.

---

## 3. Đối Chiếu 10 Nhóm Cấu Trúc (`REVIEWER.md`)

1. **Đồ thị import & ranh giới module:** `0` import vòng mới; `0` test import từ file test khác; `0` tầng dưới gọi ngược tầng trên. (`[chỉ đọc code]`)
2. **Một việc một cửa & chữ lặp lại:** `1` điểm lặp hàm tiện ích nhỏ (`_bo_dau` viết giống hệt nhau ở `distances.py` và `place_comparison.py` — xếp Giỏ 2 `F2-01`). Không nhân bản route `/api/*` hay `os.getenv`. (`[chỉ đọc code]`)
3. **Cơ chế gốc của framework vs tự chế:** `2A` dùng chuẩn `Enum(..., type=str)` để `function_tool` sinh `$defs/$ref`; `2B` dùng `client.retrieve` UUID5 thay `scroll` filter và `ConfigDict(extra="forbid")`; `2C` dùng `React.lazy` + `<Suspense>`. (`[chỉ đọc code]`)
4. **Biên tin cậy LLM ↔ Code:** `0` tham số nhạy cảm mới giao cho LLM. `2A` giữ kiểm tra giá phòng / còn phòng bằng code (`kiem_tra_luu_tru`) và chỉ miễn trừ đúng mốc tiền xuất hiện trong `nguon_kb`/`query`/`history`; `2A` giữ chốt *Mask, Don't Remove* chặn `ngoai_7`, `bao_lu`, `khoang_cach_san` bằng code `0,1ms` đầu thân tool; `2B` chặn CiteFix không bao giờ vá khi lượt có `0` trích dẫn (`if not sources or not self.has_citation`). (`[chỉ đọc code]`)
5. **Lời dặn (prompt) theo mục tiêu vs kịch bản cứng:** `2A` mở rộng 3 prompt phụ (`ROUTER_INSTRUCTIONS_GPT6`, `LICH_V2_LOI_DAN_GPT6`, `HO_SO_MUC_LOI_DAN_GPT6`) vượt sàn `1.024` token bằng ví dụ đúng/sai và quy tắc biên, không lặp số cấu hình cứng dễ lệch. (`[chỉ đọc code]`)
6. **Tính nguyên tử trạng thái & race condition:** `0` biến trạng thái dùng chung không khóa mới. `SentenceStreamBuffer` khởi tạo riêng theo từng `_StreamState` mỗi request; `SparseState.vocab_map` tạo một lần trong `__post_init__` của dataclass frozen. (`[chỉ đọc code]`)
7. **Timeout, retry & khởi tạo lúc `import`:** `0` I/O nặng lúc `import`; `0` vòng lặp retry tăng timeout tệ nhất; `CiteFix` chạy `< 5ms` trước khi gọi LLM viết lại nên giảm độ trễ thực tế. (`[chỉ đọc code]`)
8. **An toàn log, xác thực & cô lập bí mật:** `0` chỗ đọc/in `.env`, không chạm `*sealed*`, không lộ bí mật ra log/frontend. `2C` giữ nguyên `settings_loader.py` kiểm `apply_env_overrides`. (`[đã chạy lệnh]`)
9. **Kích thước & độ phức tạp hàm/file mới:** Các hàm mới tách gọn (`uoc_tinh_haversine`, `_khoa_tien_luu_tru`, `_neo_bua_khong_doi`, `_build_sua_payload`, `citefix_sentence`, `citefix_answer`, `evaluate_handover_criteria`); riêng `settings_loader.py` tăng `+190` dòng do chuyển `_PRESET_V1` từ YAML sang dict tĩnh (hợp lý theo mục tiêu Pha 1 `< 60` dòng YAML). (`[chỉ đọc code]`)
10. **Độ thật của kiểm thử & khớp tài liệu/giao diện:**
    - Đạt toàn bộ luật cứng `HIEN_TRANG.md` §4 (`itinerary_v1.py`, `ics_export.py`, `lich_ics.js` còn nguyên; `attributionControl: false` giữ nguyên ở `BanDoLich.jsx` & kế thừa qua `TUY_CHON_BAN_DO` ở `TrangBanDo.jsx`; `0` ghi công ảnh; `0` `-n auto` trong CI; `dung_ngu_canh.py --ref p34-nhip2-config-fe-ci --du-lieu data --chi-kiem` báo `9` file `data/`, thiếu `0`). (`[đã chạy lệnh]`)
    - **Phát hiện 2 lỗi Giỏ 1 ở `2C`:** rút `settings.yaml` xuống `preset: v1` làm vỡ 2 file test hiện có (`test_settings_env.py:17` và `test_be_rag_patches.py:466`) vì 2 test này đọc trực tiếp raw `settings.yaml` mà `2C` chưa chạy kèm trong lượt test của nhánh. (`[đã chạy lệnh]` + `[chỉ đọc code]`)

---

## 4. Danh Sách Finding Theo 3 Giỏ

### Giỏ 1 — Bắt Buộc Sửa Ngay (`blocker` / `major`): `0` lỗi mở (`2/2` ĐÃ ĐÓNG ở Vòng 2 `c81a9a69`)

1. **`[F1-01 | major | Nhánh 2C | ĐÃ ĐÓNG @ c81a9a69]`** Vỡ test hiện có `test_no_env_keeps_file_values` do `load_settings()` mở rộng `preset: v1` khác raw `settings.yaml`
   - **Vị trí:** `backend/config/settings.yaml:2`, `backend/core/settings_loader.py:193-198`, `backend/tests/test_settings_env.py:7-11`.
   - **Kiểm chứng đóng Vòng 2 (`[đã chạy lệnh]` + `[chỉ đọc code]`):** `git diff feefb083..c81a9a69` tách `expand_preset(raw)` sạch sẽ trong `settings_loader.py` và cập nhật `from_file()` trong `test_settings_env.py` dùng `expand_preset(yaml.safe_load(...))`; so sánh đệ quy `expand_preset(c_yaml)` khớp 100% giá trị `main` (chỉ bỏ 2 embedding model chết). Kết quả tự kiểm của tác giả: `27 passed in 12.31s` + `ruff` 0 lỗi.

2. **`[F1-02 | major | Nhánh 2C | ĐÃ ĐÓNG @ c81a9a69]`** Vỡ test hiện có `test_be_rag_patches.py` do gỡ dòng `xuat_nang_cao:` khỏi `settings.yaml`
   - **Vị trí:** `backend/config/settings.yaml:34` đối chiếu `backend/tests/test_be_rag_patches.py:464-467`.
   - **Kiểm chứng đóng Vòng 2 (`[đã chạy lệnh]` + `[chỉ đọc code]`):** `settings.yaml:34` giữ `xuat_nang_cao: true # Booking.com + Google deep link (không .ics)`, tổng số dòng là **`47` dòng (`< 60`)**; kiểm Python trực tiếp `assert "Booking.com" in xuat_line and ".ics v2" not in xuat_line` → `PASS`; `dung_ngu_canh.py --ref c81a9a69 --du-lieu data --chi-kiem` → `9` file `data/`, thiếu `0`.

---

### Giỏ 2 — Minor / Nợ Nhỏ (không chặn gộp `2E`, ghi nhận để dọn dần): `4` mục

1. **`[F2-01 | minor | Nhánh 2A]` Trùng lặp hàm `_bo_dau`**
   - **Vị trí:** `backend/llm/distances.py:126-128` và `backend/llm/place_comparison.py:59-61`.
   - **Chi tiết (`[chỉ đọc code]`):** Hai hàm `_bo_dau(text: str) -> str` có thân giống nhau từng ký tự; có thể gom về 1 nguồn dùng chung (vd tái dùng `kc._bo_dau` hoặc helper chuẩn hoá chữ) trong đợt dọn sau.

2. **`[F2-02 | minor | Nhánh 2B]` Nhánh xả tràn `_max_chars` của `SentenceStreamBuffer.feed()` không cập nhật `self.has_citation`**
   - **Vị trí:** `backend/llm/citations.py:523-527`.
   - **Chi tiết (`[chỉ đọc code]`):** Khi dòng dài `>= 420` ký tự không có dấu chấm câu, `feed()` đẩy thẳng `self._buf[:cut]` ra `ready` mà không kiểm `CITATION_PATTERN.search(chunk)` nên nếu đoạn đó chứa `[1]` thì `self.has_citation` vẫn là `False` cho câu kế tiếp (chỉ làm bỏ lỡ cơ hội vá stream, vẫn được `citefix_answer` ở cuối lượt cứu lại, không sai dữ liệu).

3. **`[F2-03 | minor | Nhánh 2B]` `SuaLichOutput.cau_hoi_kem` và `SuaLichOutputChuan` mới khai báo ở schema, chưa nối vào luồng `agent_factory` / `schedule_edit`**
   - **Vị trí:** `backend/llm/generation/schemas.py:124, 159`.
   - **Chi tiết (`[đã chạy lệnh]`):** `git grep -n "SuaLichOutputChuan\|cau_hoi_kem" p34-nhip2-citefix-harness -- backend/` chỉ khớp ở `schemas.py` và `test_nhip2_citefix_harness.py`. Tương thích ngược hoàn toàn (không lỗi), nhưng mục tiêu hợp nhất các biến thể `SuaLichOutput*` và tận dụng `cau_hoi_kem` mới dừng ở tầng schema.

4. **`[F2-04 | minor | Nhánh 2B]` Mô tả số lượng trong `context_manifest.yaml` lệch nhẹ 1–2 đơn vị so với `HIEN_TRANG.md`**
   - **Vị trí:** `backend/config/context_manifest.yaml:12, 26` (`"65 mục (41 điểm tham quan + 24 quán cà phê / mục tối)"` và `"64 điểm có kinh độ/vĩ độ"`), so với `HIEN_TRANG.md:10` (`43 điểm + 22 quán`, `diem_toa_do_v12.json` `63` điểm có tọa độ + `1` null `kg_le_ba_dang`). Chỉ là chuỗi mô tả đọc người, không ảnh hưởng test/runtime.

---

### Giỏ 3 — Gợi Ý Luật / Rào Máy Cho Code Mới: `3` mục

1. **`[F3-01]` Bổ sung `test_settings_env.py` và `test_be_rag_patches.py` khi sửa `settings.yaml` / `settings_loader.py`:** Mọi nhánh chạm `backend/config/settings.yaml` nên chạy `git grep -n "settings\.yaml" -- backend/tests/` để tránh bỏ sót test đọc raw YAML như `F1-01`/`F1-02`.
2. **`[F3-02]` Thêm `test_context_sync.py` vào `.github/workflows/ci_tier1.yml` (sau khi gộp `2B` + `2C`):** Tệp `test_context_sync.py` chạy `< 1s`, `$0 USD`, bảo vệ đồng bộ 9 bảng JSON ↔ 269 bài Markdown; lưu ý chỉ chạy được trên máy có `data/` (trên GitHub Actions repo public không có `data/`, nên giữ `ci_tier1.yml` không phụ thuộc `data/` như `2C` đang làm là hợp lý — có thể thêm `test_nhip2_config_fe_ci.py` vào `ci_tier1.yml` nếu kiểm tra không cần `data/`).
3. **`[F3-03]` Kiểm tra `thay_chu` & `Prompt Cache` trên model thật ở Bước `2D`:** Sau khi vá `F1-01`/`F1-02` ở `2C`, chạy đo cặp live `< $0,10 USD` xác nhận 4 chỉ số mà kiểm offline không đo được: (a) ca lưu trú `500k–1tr` `< 6s`, `0` bịa giá; (b) `Prompt Cache >= 85%` với `hue_assistant_lh_v2*` + `generate_rewrite_with_agent`; (c) tỷ lệ `thay_chu` giảm `> 90%` với `SentenceStreamBuffer + CiteFix`; (d) `parallel_tool_calls=True` không gây gọi tool thừa hay vỡ thứ tự `trace.so_nguon`.

---

## 5. Phạm Vi Minh Bạch (`ĐÃ MỞ / CHƯA MỞ / CHƯA LÀM`)

### ĐÃ MỞ (`[chỉ đọc code]`)
- Tài liệu bối cảnh & luật: `/home/minhhieu/hue_rag/session_prompt/REVIEWER.md`, `/home/minhhieu/hue_rag/report_agent/2026-12-05/LO_TRINH_4_NHIP_CHIA_NHO.md`, `/home/minhhieu/hue_rag/session_prompt/HIEN_TRANG.md`, `/home/minhhieu/hue_rag/session_prompt/VIEC_DANG_MO.md`, `/home/minhhieu/hue_rag/data/bo_nho_agent/MEMORY.md`.
- Toàn bộ diff code sản phẩm của 3 nhánh: `2A` (`48da492f..52fdc822`, `backend/llm/`), `2B` (`main..c252b6d5`, `backend/api/`, `backend/config/`, `backend/embedding/`, `backend/llm/`, `backend/retrieval/`), `2C` (`main..feefb083`, `.github/`, `backend/config/`, `backend/core/`, `backend/evaluation/`, `frontend/`).
- Báo cáo bàn giao 3 nhánh: `a_nhip2_luutru_cache.md`, `a_nhip2_citefix_harness.md`, `a_nhip2_config_fe_ci.md`.
- File nền đối chiếu: `backend/evaluation/faithfulness_eval.py` (`L1–L120`, `L203–L255`, `L430–L490`), `backend/tests/test_settings_env.py` (`L1–L32`), `backend/tests/test_be_rag_patches.py` (`L458–L470`), `backend/llm/generator_openai_full_corpus.py` (`L330–L395`), `backend/llm/citations.py` (`L160–L256`), `backend/llm/assistant_parts/postprocess.py` (`L370–L425`), `backend/llm/generation/agent_factory.py` (`L155–L215`), `backend/llm/assistant_parts/rewrite.py` (`L120–L190`), `backend/llm/distances.py` (`L195–L225`), `backend/tests/test_context_sync.py` (`2B`), `backend/tests/test_nhip2_config_fe_ci.py` (`2C`), `backend/tests/test_refactor_characterization.py` (diff `2A` & `2B`).

### ĐÃ CHẠY (`[đã chạy lệnh]`)
- Đối chiếu ma trận file chồng & thống kê 3 nhánh bằng Python + `git diff`.
- So sánh đệ quy 100% giá trị `load_settings()` giữa `main` và `2C` (`_PRESET_V1` + `settings.yaml` 46 dòng): chỉ khác đúng `embedding_models` bỏ 2 model chết.
- `python3 deploy/02_dong_goi_va_day_len/docker/dung_ngu_canh.py --ref p34-nhip2-config-fe-ci --du-lieu data --chi-kiem` → PASS (`9` file `data/`, thiếu `0`).
- `uv run python` kiểm `AgentOutputSchema(..., strict_json_schema=True)` trên `SuaLichOutput` và `LapLichTuDoOutput` (mẫu `2B`) → PASS.
- `git grep` kiểm đọc trực tiếp `settings.yaml`, kiểm `SuaLichOutputChuan`/`cau_hoi_kem`, kiểm `-n auto`, kiểm 3 file cấm xóa (`itinerary_v1.py`, `ics_export.py`, `lich_ics.js`), kiểm `attributionControl: false`.
- **Vòng 2 (`21:38 05/12/2026`):** đọc `git diff feefb083..c81a9a69`, kiểm đệ quy `expand_preset(c_yaml)` so với `main`, kiểm `settings.yaml = 47` dòng `< 60` + dòng `xuat_nang_cao`, chạy `python3 deploy/02_dong_goi_va_day_len/docker/dung_ngu_canh.py --ref c81a9a69 --du-lieu data --chi-kiem` (`9/9` file `data/`, thiếu `0`).

### CHƯA MỞ / CHƯA LÀM
- **Chưa mở:** `.env`, mọi file `*sealed*`, toàn bộ `knowledge-base-hue/`, nội dung chi tiết từng test case của `backend/tests/test_nhip2_luutru_cache.py` (`462` dòng) và `backend/tests/test_nhip2_citefix_harness.py` (`270` dòng).
- **Chưa làm (theo đúng ranh giới Reviewer):** Không sửa code/test, không checkout/gộp nhánh trên cây chính, không bật server, không chạy `pytest` hay `npm run build` trong worktree mới, không gọi API trả phí.
