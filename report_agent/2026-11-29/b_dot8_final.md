# Báo cáo Hoàn tất Kỹ thuật Đợt 8 (`Wave 4A` trên `p25-b-dot8-code`)

- **Thời điểm chốt (`date`):** `14:05 29/11/2026 (2026-11-29 14:05:43 +0700)`
- **Nhánh:** `p25-b-dot8-code` (tách từ `origin/main @ bffc76e0`, chưa tự gộp `main`; không sửa `bai_hoc/giao_trinh/`).
- **Tổng chi phí OpenAI do Session B chi:** **`0 USD`** (toàn bộ kiểm chứng dùng `ScriptedClient`, fake retrieval và dữ liệu đo do `@eval` chốt tại `data/thu_dot8_2026-11-29/KET_QUA_MUI8_*.md`).

---

## 1. Tóm tắt thay đổi cuối so với `origin/main` (`bffc76e0`)

### 1.1. Giữ trọn 3 mũi thắng Đợt 8 & bật mặc định trong `backend/config/settings.yaml`
- **`dinh_tuyen_gpt6: true` (Mũi 8.1a & vá tích hợp):**
  - `backend/llm/full_corpus_prompt.py`: `ROUTER_INSTRUCTIONS_GPT6`, `NOI_KHAC_GPT6` (bổ sung quy tắc năng lực trợ lý: chỉ tra cứu thông tin, không đặt phòng/bàn/mua vé/gọi xe/gửi tin thay), `LUAT_THIEU_DU_KIEN_CU_THE` (giữ bản thuần câu đơn kết thúc bằng `INSUFFICIENT_ANSWER` bảo toàn `case 160`), `LUAT_THIEU_DU_KIEN_CU_THE_NHIEU_Y` (bổ sung lệnh không trộn câu từ chối khuôn chung với phần đã có `[n]`).
  - `backend/llm/assistant.py`: chặn `goi_y_luu_tru_fn` ở `_lich_extra` khi `trace.lam_thay is not None and not trace.nhieu_y` (`K25`), cứu `citation_error` hợp lệ về `lam_thay` (`_lam_thay_hop_le` / `_dat_ket_thuc_lam_thay` + phát `thay_chu` ở `answer_turn_stream` nếu đã lỡ stream nháp), mở rộng `_chan_doan_viet_lai` + `_viet_lai_het_luot` khi `dinh_tuyen_gpt6=True`, và thêm `so_y_gpt6` nhận gõ tắt `ko`/`k`/`hok` + `>= 2` câu kết thúc bằng `?` tại `_before_model`.
  - `backend/llm/citations.py`: bổ sung 10 tiền tố miễn trừ câu meta năng lực không chứa số ở `_is_non_factual_meta` (`"mình không thể đặt"`, `"mình không thể gọi"`, `"mình không làm thay"`, v.v.).
- **`tro_ly_cau_noi_gpt6: true` (Mũi 8.1b):**
  - `backend/llm/full_corpus_prompt.py` & `backend/llm/generator_openai_full_corpus.py`: `ASSISTANT_TOOL_NOTE_GPT6` + `CHONG_SUY_VUOT_NOTE` (cầu nối thực thể DeFT/DER-RAG và khoá suy vượt ngoài bằng chứng).
- **`noi_dung_dai_gpt6: true` & `ho_so_muc_reasoning: low` (Mũi 8.2):**
  - `backend/llm/full_corpus_prompt.py` & `backend/llm/generator_openai_full_corpus.py`: nâng cấp `LICH_V2_LOI_DAN_GPT6`, `bieu_mau` (`SONNET_GIU_DUNG_VAT`), `SO_TAY_DIEM_LOI_DAN_GPT6`, `SO_TAY_DI_LAI_LOI_DAN_GPT6`, `HO_SO_DAN_Y_LOI_DAN_GPT6`, `HO_SO_MUC_LOI_DAN_GPT6`, `TU_WEB_LUAT_GPT6`, `WebSectionOutput` (tách trường boolean `suc_khoe` thay chuỗi `"SUC_KHOE"`), cố định `prompt_cache_key` ở 4 đường dài, giữ `ho_so_muc_reasoning: low`.
- **2 nợ kỹ thuật `A.2` đã sửa (`1b23bfef`):** bỏ dòng `return tim_kho` trùng trong `tool_for_turn` (`assistant.py`) và thêm `goi_y_mua_nang` / `so_sanh_diem_den` vào `CO_SUA_LICH_TAT` (`test_b5_lich_trinh.py`).
- **Kiểm đếm cờ trong `settings.yaml`:** `assistant` có `74` `True` + `9` `False`, cộng `anh.bat: true` = **`75 MỞ / 9 TẮT`** (9 TẮT giữ nguyên: `today_line`, `lich_trinh`, `vong_cuoi_chi_viet`, `khoang_cach_trang_thai`, `so_vet`, `siet_tro_chuyen`, `kiem_du_bang_chung`, `bo_toi_de_trong`, `tinh_ve_tham_quan`).
- **Mặc định trong code:** `AssistantFlags()` và `OpenAIFullCorpusGenerator(...)` vẫn giữ mặc định `False` cho cả 3 cờ Đợt 8 và giữ nguyên đường cũ `not flags.dinh_tuyen_gpt6`.

### 1.2. Gỡ trọn dead code của 2 mũi bị DROP (`8.1c` và `8.3`)
- **Mũi 8.3 (`doi_chieu_canh_tranh_v2`):** khôi phục `backend/api/app.py`, `backend/llm/nhan_anh.py` và `backend/tests/test_dot7_nhip2a.py` về đúng từng byte `origin/main` (`bffc76e0`); `anh.che_do_tu_choi` giữ `mac_dinh`.
- **Mũi 8.1c (`dung_developer_prefix`):** xoá khỏi `AssistantFlags` / `from_settings` (`assistant.py`), xoá `_agent_instr`, `_with_dev`, `dung_developer_prefix`, giữ `ver = "lh_v1"` (`generator_openai_full_corpus.py`), và xoá dòng cấu hình khỏi `settings.yaml`.

### 1.3. Tài liệu & Runbook
- Cập nhật `guides/RUNBOOK_BAN_GIAO.md` mục `10.1` (3 tính năng mới mở, giới hạn trung thực trên `41 câu khó` `win_dot8_3`, `test=56`, `ho_so` `low` vs `medium`, đường lùi) và mục `10.5` (ghi rõ vì sao bỏ `8.1c` và `8.3` để không bật lại).

---

## 2. Kết quả đo thật Đợt 8 từ `KET_QUA_MUI8_*.md` (tổng USD hợp lệ `$1.456176`)

| Mũi | Kết quả chính | Quyết định |
|---|---|---|
| **8.0** (`required_facts_158` + A/A) | Hiệu chỉnh `8/8`; nhiễu A/A `dev`: `±3.70 pp` `fact_coverage`, `±4` ca `PASS` | Đạt cổng |
| **8.1a** (`dinh_tuyen_gpt6`) | `dev OOS 11/12 → 12/12` (`case 160` khỏi), `bo_e B1/B2 0/10`, `safety_32` 4 số `= 0` | **KEEP** |
| **8.1b** (`tro_ly_cau_noi_gpt6`) | `dev strict_adj 84.5% → 91.3%` (`halluc 18 → 13`), `multi_source 0.6833 → 0.7333` | **KEEP** |
| **8.1c** (`dung_developer_prefix`) | Không tăng cache (`82.7%` / `91.8%`), tăng `reasoning_tokens +12.7%`, chậm `p50 +276 ms` / `p95 +1.01 s`, `case 141` tụt cảnh báo | **DROP & GỠ** |
| **8.1 Cuối** (`test=56` held-out) | `OOS 6/6`, `false_refusal 2/50 → 0/50` (giải `case 87`), `strict_adj 85.4% (>= 83.0%)`, `misattr 2 → 0`, `case 20` sạch | **ĐẠT SÀN** |
| **8.2** (`noi_dung_dai_gpt6`, `low`) | Fallback lịch `3 → 1`, `0/39` nhầm vật, `so_tay` cache `47.2%` (`-23.4%` USD), `ho_so -12.9%` USD, `web 0/15` rò `SUC_KHOE`, tổng `-16.6%` USD; `medium` chậm/đắt ~1.9× | **KEEP (`low`)** |
| **8.3** (`doi_chieu_canh_tranh_v2/v2b`) | `v2` gãy sàn dương (`40/55`); `v2b` đạt 5/6 tiêu chí nhưng `duong_top1 = 49/55 < 50/55` | **DROP & GỠ** |
| **8.4** (`41` câu khó, `win_dot8_3 @ 5e78b6e1`) | `35/41` máy / `36/41` đọc tay (`K22` dương giả regex `may.co`), `cham_tran=0/41`, **`loi_hien_ra=0/41`** (hết sạch `retracted`) | Chấp nhận trong nhiễu A/A |

---

## 3. Kiểm tra code & test offline (`0 USD`, sau lần sửa cuối)

1. **`git grep -n 'dung_developer_prefix\|doi_chieu_canh_tranh_v2\|DoiChieuCanhTranhV2' -- backend/`:**
   - Rỗng hoàn toàn ở mọi file chạy (`backend/llm/`, `backend/api/`, `backend/config/`).
   - Còn 2 dòng assertion phủ định chủ ý trong `backend/tests/test_dot8_chuan_bi.py:92,94` (`"..." not in s["assistant"]` và `"..." not in na.CHE_DO_TU_CHOI`).
2. **Test offline (dùng symlink tạm `data` & `frontend/dist`, đã gỡ ngay sau khi chạy):**
   - `pytest tests/test_dot8_chuan_bi.py tests/test_dot7_nhip2a.py tests/test_dot7_nhip2b.py tests/test_dot7_cum1.py tests/test_dot6_local.py tests/test_assistant_boundary.py tests/test_b5_lich_trinh.py -k "not ..."` -> **`268 passed, 24 deselected`** (24 ca deselected ở `test_b5_lich_trinh.py` dùng fixture Qdrant `:6335` không mở trong sandbox).
   - `pytest tests/test_so_tay.py tests/test_ho_so_chu_de.py -q` (chạy riêng tránh `create_app()` `dictConfig` tắt logger khi ghép chung tiến trình) -> **`54 passed`**.
   - `pytest tests/test_cong_dot_1.py::<4 ca offline> -q` -> **`4 passed`** (11 test còn lại dùng fixture Qdrant `deps` / `app_client`).
   - Tổng cộng: **`326 passed`**, `0 failed`.
3. **`git diff --check`:** thoát `0`; không còn symlink tạm `data` / `frontend/dist`.
4. **Đóng finding `[M1]` từ review vòng 1 (`14:16 29/11/2026 (2026-11-29 14:16:02 +0700)`):**
   - Tắt rõ `dinh_tuyen_gpt6=False`, `tro_ly_cau_noi_gpt6=False`, `noi_dung_dai_gpt6=False` ở 4 test nền cũ trong `backend/tests/test_bedrock_model.py`, `backend/tests/test_openai_full_corpus_generator.py`, `backend/tests/test_harness_chong_lap.py` (không đụng bất kỳ dòng runtime code hay `settings.yaml` nào).
   - Chạy lại 4 file (`test_bedrock_model.py`, `test_openai_full_corpus_generator.py`, `test_harness_chong_lap.py`, `test_dot8_chuan_bi.py`) với `-k` bỏ 2 ca cần `OPENAI_API_KEY` và 6 ca Qdrant `:6335`: **`53 passed, 8 deselected`** (`0` failed).
5. **Đóng finding `[M2]` từ review vòng 2 (`14:22 29/11/2026 (2026-11-29 14:22:16 +0700)`):**
   - Trong `backend/llm/assistant.py` (`_du_dieu_kien_viet_lai_loi_kiem`): khi `flags.dinh_tuyen_gpt6` bật, thêm rào `if trace.model_searches == 0 and trace.goi_y_luu_tru is None and bool(trace.history): return False` để nhường cho cơ chế chạy lại bỏ `nho_cau_tra_loi` ở lượt có `history` chưa tìm kho hay gọi lưu trú, đồng thời vẫn cứu trọn lượt `goi_y_luu_tru` (`K19/K25`), lượt đã `tim_kho` (`>= 1`) và lượt đầu chưa có `history`.
   - Bổ sung assert hồi quy trong `backend/tests/test_dot8_chuan_bi.py::test_viet_lai_het_luot_mo_rong_gpt6_va_giu_hanh_vi_cu`.
   - Chạy lại `pytest tests/test_dot8_chuan_bi.py -q`: **`12 passed`** (`0` failed; 3 ca Qdrant của `test_nho_dap_chay_lai.py` và `test_nho_dap_cuoc_co_lich.py` chờ `@verifier` kiểm trên máy nối Qdrant `:6335`).
