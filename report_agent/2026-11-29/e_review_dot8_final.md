# Review: Bản cuối Đợt 8 Code (`origin/p25-b-dot8-code` @ `54d479e4`)

Decision: ready (Vòng 3 đạt — `[M1]` & `[M2]` đều đã đóng, `0 blocker · 0 major · 0 minor` mở)
Người kiểm: E (`verifier`, `0 USD` OpenAI API)
Date: Vòng 1 `14:14` · Vòng 2 `14:20` · Vòng 3 `14:32 29/11/2026` (`2026-11-29 14:32:13 +0700`)
Canonical guide: `session_prompt/HIEN_TRANG.md`, `session_prompt/VIEC_DANG_MO.md`, `skills/risk-gated-agent-review/SKILL.md`
Implementation report: `report_agent/2026-11-29/b_dot8_final.md` (trên `54d479e4`)

---

## 1. Phạm vi đã review (`0 USD` API)

- Đối chiếu diff `origin/main...938924c7` (tách từ merge-base `8f531aff`, `10` file chạm: `settings.yaml`, `assistant.py`, `citations.py`, `full_corpus_prompt.py`, `generator_openai_full_corpus.py`, `test_b5_lich_trinh.py`, `test_dot8_chuan_bi.py`, `guides/RUNBOOK_BAN_GIAO.md`, `report_agent/2026-11-29/b_dot8_code_prep.md`, `b_dot8_final.md`; `0` chạm tới `bai_hoc/giao_trinh/`, lưu ý diff 2-chấm với `origin/main @ bffc76e0` chỉ chênh phần giáo trình đã gộp ở `bffc76e0`).
- Kiểm tra `0 diff` vs `origin/main` trên `backend/api/app.py`, `backend/llm/nhan_anh.py`, `backend/tests/test_dot7_nhip2a.py`.
- Quét sạch dead code `8.1c` & `8.3` trong `backend/llm/`, `backend/api/`, `backend/config/`.
- Kiểm đếm boolean trong `backend/config/settings.yaml`, kiểm tra `git diff --check`, quét rò rỉ `.env` / `data/` / `*sealed*`.
- Xuất bản sạch `git archive 938924c7` ra `/tmp/hr_e_dot8_final` (chỉ symlink tạm `data` & `frontend/dist`, đã `rm -rf /tmp/hr_e_dot8_final` sạch sau khi chạy) để chạy kiểm thử độc lập CẢ offline lẫn Qdrant `localhost:6335` (`OPENAI_API_KEY=""`).
- Đối chiếu toàn bộ số liệu trong `guides/RUNBOOK_BAN_GIAO.md` §10 và `b_dot8_final.md` với 8 file `data/thu_dot8_2026-11-29/KET_QUA_MUI8_*.md` (`0, 1A, 1B, 1C, 1_TEST56, 2, 3, 4`).

---

## 2. Findings (`0 blocker` · `1 major` · `0 minor`)

**Không có `blocker` và không có `minor`.** Mã nguồn runtime (`backend/llm/`, `backend/api/`, `backend/config/settings.yaml`), gỡ dead code `8.1c/8.3`, 12 file test trong yêu cầu kiểm (`456 passed`), và toàn bộ số liệu đối chiếu trong `RUNBOOK_BAN_GIAO.md` §10 + `b_dot8_final.md` đều chính xác 100%.

### Major (`1`)

1. **`[M1]` Bật mặc định 3 cờ Đợt 8 trong `backend/config/settings.yaml` làm hỏng `4` unit test cũ đang đọc `settings.yaml` để kiểm chuỗi lời dặn nền**
   - **Vị trí:**
     - `backend/tests/test_bedrock_model.py:394,400` (`test_sonnet_only_instructions_are_appended_on_bedrock_and_absent_on_openai`)
     - `backend/tests/test_bedrock_model.py:437,446` (`test_other_province_note_is_added_when_switched_on_for_both_model_paths`)
     - `backend/tests/test_openai_full_corpus_generator.py:63,74` (`test_answer_call_sends_exactly_the_messages_counted_for_context`)
     - `backend/tests/test_harness_chong_lap.py:300,303` (`test_siet_tro_chuyen_wires_prompts_only_when_enabled`)
   - **Requirement:** Toàn bộ bộ test hồi quy offline/Qdrant trên nhánh chuẩn bị `--squash` vào `main` phải xanh; các test cũ kiểm hành vi khi cờ mới tắt không được gãy khi bật cờ mặc định trong `settings.yaml`.
   - **Evidence:** Khi `938924c7` đổi `dinh_tuyen_gpt6: true`, `tro_ly_cau_noi_gpt6: true`, `noi_dung_dai_gpt6: true` trong `settings.yaml`, cả 4 test trên đều nạp `load_settings()` và chỉ tắt `noi_khac_tu_choi` hoặc `siet_tro_chuyen` mà không tắt 3 cờ Đợt 8, khiến:
     - `test_bedrock_model.py`: `luna.answer_agent.instructions` / `tat.answer_agent.instructions` bị nối `LUAT_THIEU_DU_KIEN_CU_THE` + `CHONG_SUY_VUOT_NOTE` nên không bằng `p.ANSWER_SYSTEM_INSTRUCTIONS` (FAILED);
     - `test_openai_full_corpus_generator.py`: `sent["instructions"]` bị nối Đợt 8 nên không bằng `build_answer_messages()` (FAILED);
     - `test_harness_chong_lap.py`: `gen_off.router_agent.instructions` là `ROUTER_INSTRUCTIONS_GPT6` thay vì `ROUTER_INSTRUCTIONS` (FAILED).
   - **Tác động:** Không ảnh hưởng runtime sản phẩm (3 cờ mới chạy đúng như thiết kế), nhưng nếu `--squash` vào `main` ngay sẽ làm đỏ 4 test hồi quy có sẵn.
   - **Tiêu chí đóng (`0 USD`, không đổi runtime code hay phải đo lại API):** Chỉ cần tắt rõ 3 cờ Đợt 8 (`dinh_tuyen_gpt6=False`, `tro_ly_cau_noi_gpt6=False`, `noi_dung_dai_gpt6=False`) trong phần dựng `settings` của 4 test trên (`test_bedrock_model.py:394,437`, `test_openai_full_corpus_generator.py:63`, `test_harness_chong_lap.py:300`), rồi chạy lại chính 3 file test đó đạt 100% trước khi `--squash` vào `main`.

---

## 3. Các kiểm tra đã đạt (`PASS`)

- **Cấu hình, gỡ dead code & rò rỉ:**
  - `backend/api/app.py`, `backend/llm/nhan_anh.py`, `backend/tests/test_dot7_nhip2a.py`: **0 diff** vs `origin/main` (`bffc76e0`).
  - `git grep -n 'dung_developer_prefix\|doi_chieu_canh_tranh_v2\|DoiChieuCanhTranhV2\|NHAN_ANH_INSTRUCTIONS_CANH_TRANH_V2\|DOI_THU_MAC_DINH_V2' 938924c7 -- backend/llm/ backend/api/ backend/config/`: **rỗng** (`0` kết quả).
  - `backend/config/settings.yaml`: `dinh_tuyen_gpt6: true`, `tro_ly_cau_noi_gpt6: true`, `noi_dung_dai_gpt6: true`, `ho_so_muc_reasoning: low`, `anh.che_do_tu_choi: mac_dinh`; đếm trực tiếp trong `assistant:` là **`74` `True` + `9` `False`**, cộng `anh.bat: true` = **`75 MỞ / 9 TẮT`** (9 TẮT giữ nguyên).
  - `git diff origin/main...938924c7`: `0` chạm `bai_hoc/giao_trinh/`; `git diff --check`: **exit 0**; `0` rò rỉ secret / `data/` / `*sealed*`.
- **Kiểm thử độc lập trên `/tmp/hr_e_dot8_final` (`0 USD` OpenAI API, cả offline lẫn Qdrant `localhost:6335`):**
  - Nhóm 1 (offline): `test_dot8_chuan_bi.py`, `test_dot7_nhip2a.py`, `test_dot7_nhip2b.py`, `test_dot7_cum1.py`, `test_dot6_local.py`, `test_assistant_boundary.py`: **`47 passed`** (`0` failed, `0` deselected).
  - Nhóm 2 (offline, tiến trình riêng tránh `create_app()` `dictConfig`): `test_so_tay.py`, `test_ho_so_chu_de.py`: **`54 passed`** (`0` failed, `0` deselected).
  - Nhóm 3 (Qdrant `:6335`, `OPENAI_API_KEY=""`): `test_b5_lich_trinh.py`, `test_tim_theo_ve.py`, `test_cau_nhieu_y.py`, `test_cong_dot_1.py`: **`355 passed`** (`0` failed, `0` deselected).
  - Nhóm 4 (hồi quy mở rộng, Qdrant `:6335`): `test_dot4a_harness.py`, `test_b6_tra_web.py`, `test_noi_that_lam_thay.py`, `test_web_chi_khi_tu_choi.py` đều **`0` failed**, và `test_b5b_thoi_tiet.py`, `test_lich_vao_hoi_thuong.py`, `test_ngay_lich.py`, `test_toc_do_song_song.py`: **`240 passed`** (`0` failed, `0` deselected); chỉ `test_harness_chong_lap.py` lỗi 1 ca `[M1]`, cùng 3 ca `[M1]` ở `test_bedrock_model.py` (`83 passed, 2 failed`) & `test_openai_full_corpus_generator.py` (`6 passed, 1 failed, 2 deselected` cần key). *(Ghi nhận `test_phase6_settings.py::test_openai_api_key_exists_without_leaking` fail do cố ý chạy không nạp `.env` để giữ `0 USD`.)*
- **Đối chiếu 100% số đo `RUNBOOK_BAN_GIAO.md` §10 & `b_dot8_final.md` với `KET_QUA_MUI8_0..4.md`:**
  - Tổng hợp lệ tính lại bằng Python: `0.069989 + 0.170255 + 0.141798 + 0.119836 + 0.077644 + 0.035713 + 0.042048 + 0.059519 + 0.211807 + 0.032729 + 0.210364 + 0.016374 + 0.011423 + 0.038561 + 0.218116` = **`$1.456176`** (khớp chính xác từng xu).
  - Toàn bộ thông số `8.0` (`8/8`, `±3.70 pp`), `8.1a` (`dev OOS 12/12`, `bo_e B1/B2 0/10`, `safety_32` 4 số `= 0`), `8.1b` (`strict_adj 91.3%`, `halluc 18→13`), `8.1c` (bỏ, `+12.7%` reasoning, `p50 +276ms`, `case 141`), `8.1 Cuối` (`test=56`: `OOS 6/6`, `false_refusal 0/50`, `strict_adj 85.4%`, `misattr 2→0`), `8.2` (`low`, fallback `3→1`, `0/39`, `so_tay` cache `47.2%`, `-16.6%` USD vs `medium` `+89.9%`), `8.3` (bỏ `v2b 49/55 < 50/55`), `8.4` (`win_dot8_3`: `35/41` máy / `36/41` đọc tay gồm `K22` regex `may.co`, `0/41` chạm trần, `0/41` `retracted`) đều khớp nguyên văn nguồn gốc.

---

## 4. Giới hạn của lượt review

- Chưa gọi live OpenAI API hay Playwright UI (`0 USD`, không nạp `.env`); `test_phase6_settings.py::test_openai_api_key_exists_without_leaking` không áp dụng khi chạy `OPENAI_API_KEY=""`.

---

## 5. Decision và bước tiếp theo (Vòng 1 — `[M1]` đã đóng)

- `[M1]` đã đóng trọn vẹn ở `9fc27668` (`938924c7..9fc27668` chỉ sửa 3 file test + `b_dot8_final.md`, `0` dòng runtime code bị chạm).

---

## 6. Review Vòng 2 (`938924c7..9fc27668`, `14:20 29/11/2026`)

### 6.1. Kiểm delta `[M1]` & quét mở rộng `load_settings` / `create_app` trên `9fc27668` (`0 USD` API)
- **Delta `938924c7..9fc27668`:** chỉ 4 file (`test_bedrock_model.py`, `test_harness_chong_lap.py`, `test_openai_full_corpus_generator.py`, `b_dot8_final.md`), `+7 / -4` dòng, `git diff --check origin/main...9fc27668` exit `0`.
- **Chạy lại bộ `[M1]` trên `/tmp/hr_e_dot8_final` (đã xóa sạch sau khi chạy):**
  - `test_bedrock_model.py` + `test_dot8_chuan_bi.py`: **`40 passed`** (`0` failed).
  - `test_openai_full_corpus_generator.py` (offline): **`7 passed, 2 deselected`** (`0` failed).
  - `test_harness_chong_lap.py` (nối Qdrant `:6335`, không deselected) + `test_b2_tool_loop.py`, `test_b3_memory.py`, `test_cache_tra_loi.py`, `test_liet_ke_bai.py`, `test_nho_ten_goi_y.py`, `test_assistant.py`, `test_hoan_tac.py`, `test_feedback.py`: toàn bộ các file này đều **PASS**, chỉ riêng `test_nho_dap_chay_lai.py` và `test_nho_dap_cuoc_co_lich.py` bị gãy **3 ca** (`162 passed, 3 failed` trong nhóm Qdrant này).
  - `test_startup_model_missing.py`, `test_su_kien_ten_bai.py`, `test_the_noi.py` (Qdrant `:6335`): **`24 passed`**.
  - Các file `load_settings` / `create_app` offline còn lại (`test_chot_deploy.py`, `test_settings_env.py`, `test_dot5a_ics_deeplink.py`, `test_dot5a_slide_designer.py`, `test_lich_pptx.py`, `test_ban_do_lich.py`, `test_mua_nang.py`, `test_so_sanh.py`): **PASS** (`test_static_ui.py:76` chỉ báo lỗi `git check-ignore` do chạy từ bản xuất `git archive` không có `.git`).

### 6.2. Finding mới phát hiện khi quét toàn bộ `load_settings` / `create_app` (`1 major`)

- **`[M2]` (major) — Lệch tích hợp `_du_dieu_kien_viet_lai_loi_kiem` (`dinh_tuyen_gpt6=True`) cướp lượt trước `nho_cau_tra_loi` làm hỏng 3 test nhớ câu trả lời (`test_nho_dap_chay_lai.py`, `test_nho_dap_cuoc_co_lich.py`)**
  - **Vị trí:** `backend/llm/assistant.py:1847-1856` (`_du_dieu_kien_viet_lai_loi_kiem`)
  - **Requirement:** Theo docstring gốc của `_viet_lai_het_luot` (`assistant.py` trên `main`), lượt model KHÔNG gọi công cụ tìm (`model_searches == 0`, kiểu chép lại câu trả lời nhớ từ `history`) không được phép bị `_viet_lai_het_luot` chặn — phải đi qua cơ chế chạy lại bỏ câu trả lời nhớ (`nho_cau_tra_loi` trong `answer_turn_stream_parallel`), hoặc giữ nguyên lỗi cũ nếu `nho_dap_cuoc_co_lich=False`.
  - **Evidence:**
    - Trong `assistant.py:1852-1856`: khi `dinh_tuyen_gpt6=False`, code kiểm `trace.model_searches >= 1`. Khi `dinh_tuyen_gpt6=True` (bật mặc định ở `settings.yaml`), nhánh dưới bỏ `trace.model_searches >= 1` (để cứu `goi_y_luu_tru` ở `K19` khi `model_searches == 0`) nhưng **không giữ rào** cho lượt có `history` không gọi công cụ (`model_searches == 0 and goi_y_luu_tru is None`).
    - Hậu quả trên `9fc27668` (chạy Qdrant `:6335`): khi model chép lại câu trả lời nhớ (`NHAN_LOI_TRUOC`) không có `[n]`, `_viet_lai_het_luot` cướp lượt trước `nho_cau_tra_loi`, gọi `generate_answer` với **cùng `history` còn `NHAN_LOI_TRUOC`**, model lại không trích nguồn, rồi `_viet_lai_het_luot` ép thành `INSUFFICIENT_ANSWER` (`tu_choi=True` + `tra_web`), làm **FAIL 3 test thật**:
      1. `backend/tests/test_nho_dap_chay_lai.py:165` (`test_whole_route_reruns_and_the_user_gets_an_answer_instead_of_the_error_screen`: `assert thay_dap == [False, True, False]` nhận `[False, True, True]`, log ghi `viet_lai_het_luot tu_choi=True`)
      2. `backend/tests/test_nho_dap_cuoc_co_lich.py:107` (`test_retracted_ordinary_turn_in_a_saved_plan_conversation_is_rerun_once_without_understanding_the_edit_again`: `assert r.thay_dap == [True, False]` nhận `[True, True]`)
      3. `backend/tests/test_nho_dap_cuoc_co_lich.py:119` (`test_switch_off_keeps_the_old_error_in_a_saved_plan_conversation`: `assert r.thay_dap == [True]` nhận `[True, True]`)
  - **Tác động:** Ảnh hưởng thật lên người dùng khi bật `dinh_tuyen_gpt6: true` cùng `nho_cau_tra_loi: true`: các lượt hỏi tiếp mà model chép câu trả lời cũ mất trích dẫn sẽ bị biến thành `"Tôi không tìm thấy đủ thông tin..."` thay vì tự chạy lại sạch không mang câu trả lời nhớ.
  - **Tiêu chí đóng (`0 USD`):** Trong `_du_dieu_kien_viet_lai_loi_kiem` (`assistant.py:1854-1856`), không cho `_viet_lai_het_luot` chạy khi `trace.model_searches == 0 and trace.goi_y_luu_tru is None and bool(trace.history)` (giữ nguyên cứu `K19`/`K25` có `goi_y_luu_tru is not None`, các lượt đã gọi `tim_kho`, và các lượt đầu chưa có `history`), bổ sung ca kiểm hồi quy vào `test_dot8_chuan_bi.py`, và chạy lại `test_nho_dap_chay_lai.py`, `test_nho_dap_cuoc_co_lich.py`, `test_dot8_chuan_bi.py` đạt 100%.

### 6.3. Decision Vòng 2 (đã đóng)
- **Decision Vòng 2:** `needs_fix` (`[M2]`) — đã đóng ở `54d479e4`.

---

## 7. Review Vòng 3 (`9fc27668..54d479e4`, `14:32 29/11/2026`)

- **Kiểm delta `9fc27668..54d479e4`:** chỉ 3 file (`backend/llm/assistant.py:1856-1857` thêm đúng 2 dòng rào `if trace.model_searches == 0 and trace.goi_y_luu_tru is None and bool(trace.history): return False`, `backend/tests/test_dot8_chuan_bi.py:370,442-451` thêm 10 dòng assert hồi quy, và `report_agent/2026-11-29/b_dot8_final.md` mục 5). `git diff --check origin/main...54d479e4`: exit `0`.
- **Kiểm thử toàn bộ trên `/tmp/hr_e_dot8_final` sạch từ `54d479e4` (`0 USD` API, `OPENAI_API_KEY=""`, đã `rm -rf /tmp/hr_e_dot8_final` sạch sau khi chạy):**
  1. **Xác nhận đóng `[M2]` (`Qdrant :6335`):** `test_nho_dap_chay_lai.py` + `test_nho_dap_cuoc_co_lich.py` + `test_dot8_chuan_bi.py`: **`39 passed`** (`0` failed).
  2. **Quét nốt `67` file chưa chạy ở Vòng 1–2 (`Qdrant :6335`):** `test_anh_tra_loi.py` .. `test_vong_cuoi_chi_viet.py` (loại trừ 4 file cần `OPENAI_API_KEY`/ingestion: `test_api_chat.py`, `test_phase6_live_smoke.py`, `test_phase6_settings.py`, `test_full_corpus_qdrant_ingestion.py`, và `test_static_ui.py` kiểm riêng git): **`1,279 passed`** (`0` failed).
  3. **Chạy lại trọn bộ `#77` & Vòng 1–2 trên `54d479e4`:**
     - Offline (`test_dot8_chuan_bi.py`, `test_dot7_nhip2a/2b`, `test_dot7_cum1`, `test_dot6_local`, `test_assistant_boundary`, `test_bedrock_model`): **`75 passed`** (`0` failed).
     - Riêng tiến trình `test_so_tay.py` + `test_ho_so_chu_de.py`: **`54 passed`** (`0` failed).
     - `test_openai_full_corpus_generator.py` (offline): **`7 passed, 2 deselected`** (2 ca cần `OPENAI_API_KEY`).
     - `Qdrant :6335` (`24` file: `test_b5_lich_trinh`, `tim_theo_ve`, `cau_nhieu_y`, `cong_dot_1`, `harness_chong_lap`, `dot4a_harness`, `b6_tra_web`, `noi_that_lam_thay`, `web_chi_khi_tu_choi`, `b5b_thoi_tiet`, `lich_vao_hoi_thuong`, `ngay_lich`, `toc_do_song_song`, `b2_tool_loop`, `b3_memory`, `cache_tra_loi`, `liet_ke_bai`, `nho_ten_goi_y`, `assistant`, `hoan_tac`, `feedback`, `startup_model_missing`, `su_kien_ten_bai`, `the_noi`): **`988 passed`** (`0` failed).
     - `8` file offline còn lại (`test_chot_deploy`, `settings_env`, `dot5a_ics_deeplink`, `dot5a_slide_designer`, `lich_pptx`, `ban_do_lich`, `mua_nang`, `so_sanh`): **`68 passed`** (`0` failed).
  - **Tổng kết trên `54d479e4`:** **`111/116`** file `test_*.py` thực thi trực tiếp sau sửa cuối (**`2,498` ca duy nhất PASS**, `0` failed, `2` deselected cần `OPENAI_API_KEY`; 5 file không chạy trên bản export gồm 4 file `OPENAI_API_KEY`/ingestion và `test_static_ui.py` đã giải thích ở mục 6.1).

- **Decision Vòng 3:** **`ready`** (`0 blocker · 0 major · 0 minor` mở) — `origin/p25-b-dot8-code` (`54d479e4`) đủ điều kiện gộp `--squash` vào `main`.

---
Một dòng cuối: Lượt review Vòng 3 đã kiểm sau sửa cuối trên `111/116` file test (`0` đồng API; chưa chạy `test_api_chat.py`, `test_phase6_live_smoke.py`, `test_phase6_settings.py`, `test_full_corpus_qdrant_ingestion.py` đòi key/ingestion và `test_static_ui.py` ở bản không có `.git`); hướng rộng hơn là chạy thêm `pytest backend/tests/test_static_ui.py` ngay trên cây chính sau khi `--squash`; đếm rẻ nhất tiếp theo (`0` đồng) là `pytest backend/tests/test_static_ui.py` trên `main` ngay sau gộp.
