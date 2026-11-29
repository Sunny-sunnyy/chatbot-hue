# Báo cáo chuẩn bị & kế hoạch Đợt 8 (`0 USD`) — Session E (`@eval`)

- **Thời điểm chốt (`date`):** `09:43 29/11/2026 (2026-11-29 09:43:56 +0700)`
- **Mốc mã nguồn:** `main @ 8f531aff` (code `314d3533`) · tích hợp thiết kế công tắc & probe SDK `[Chạy]` từ `@builder` (`p25-b-dot8-prep`, `#5`/`#6`).
- **SHA-256 `KE_HOACH_DOT8.md`:** `95a7ae8be1b8` (`data/thu_dot8_2026-11-29/KE_HOACH_DOT8.md`).
- **Chi phí bước chuẩn bị này:** **`$0.000000`** (`0` cuộc gọi OpenAI API; chưa sửa `backend/` hay `frontend/`).

---

## 1. Bảng tính lại chi phí từng mũi (`8.0 → 8.4`) từ log thật Đợt 7

Đã kiểm trực tiếp toàn bộ JSONL Nhịp 2A (`$0.258459`: `2.2` `$0.014046` + `2.3` `$0.101715` + `Cụm 3` `$0.142698`) và Nhịp 2B (`$0.738445`: `chat` `$0.477441` + `faith/calib` `$0.261004`; báo cáo làm tròn từng dòng `$0.738446`, tổng Nhịp 2 `$0.996905`), cùng log Đợt đo bù (`41 câu khó`).

| Mũi | Dự trù `NGHIEN_CUU_DOT8` | Tính lại từ log thật | Lệch / Cảnh báo (`>20%` hoặc sát `$1.00`) |
|---|---:|---:|---|
| **8.0** | `$0.02 – $0.03` | `$0.015 – $0.030` (chỉ `facts + calib_8`)<br>**`$0.050 – $0.070`** (+2 lượt replay `aq_eval` trên `aa1/aa2` hoặc `h21b` lấy nhiễu A/A & nền) | **Lưu ý +$0.03–$0.04** nếu cộng 2 lượt `aq_eval` lấy mốc A/A trên log sẵn có (`0` tiền chat). |
| **8.1a** | `$0.20 – $0.25` | **`$0.16 – $0.21`** | Trong ngưỡng (`<20%`), xa trần `$1.00`. |
| **8.1b** | `$0.25 – $0.35` | **`$0.21 – $0.30`** | Trong ngưỡng, xa trần `$1.00`. |
| **8.1c** | `$0.20` | **`$0.13 – $0.16`** (1 lượt `dev`)<br>**`$0.19 – $0.23`** (nếu chạy thêm lượt đo cache) | **Lệch -28%** theo chiều rẻ hơn nếu chỉ chạy 1 lượt `dev`. **Không gộp `8.1a+b+c` thành 1 việc duyệt** (tổng `~$0.50–$0.74` vẫn `<$1.00` nhưng giữ tách 3 việc riêng để mỗi việc `≤$0.30`). |
| **8.2** | `$0.15 – $0.22` | **`$0.16 – $0.24`** | Khớp, xa trần `$1.00`. |
| **8.3** | `$0.12 – $0.18` | **`$0.10 – $0.16`** (`+$0.005–$0.009/pass` cho `high` Bước 2) | Khớp, xa trần `$1.00`. |
| **8.4** | `$0.23 – $0.28` | **`$0.23 – $0.28`** (**115 lượt** thực, không phải `230` lượt) | Đính chính số lượt (`230` là tổng 2 bên ở `KET_QUA.md:31`); xa trần `$1.00`. |
| **Tổng** | **`$1.17 – $1.51`** | **`$1.04 – $1.46`** | Lệch tổng `-11%..-3%`; không mũi đơn lẻ nào sát trần `$1.00/việc`. |

---

## 2. Kết quả Probe `0 USD`, Phiếu `bo_judge_calib_8.json` & `--dry-run` Mũi 8.0

- **`split.json`:** `176/176` khớp khóa (`dev=120`: `51 direct_fact, 20 multi_source, 20 conditional, 17 comparative, 12 out_of_scope`; `test=56`: `24, 9, 9, 8, 6`; `158` in-scope). `test` giữ sạch, chỉ mở 1 lần cuối Mũi `8.1`.
- **Soi `runs_2_1/`:** `case 160` trượt cả `aa1, aa2` và **`h21b`** (*"Không có một mức giá cố định..."*, `faith=True`, `has_web=False` ⇒ `OOS 11/12`); `case 111` (`h21a_v2` `hal=2`, `h21b` suy ngược *"khuyến khích → không bắt buộc"*); `case 17` (`h21b` `faith=True` nhưng sót `Bún bò O Nhơn`); `case 168` từ chối nhầm `4/4`; `case 87` (`test`) từ chối nhầm `2/2` vì lặp từ khoá gốc thay vì tìm `Festival Huế 2000`; `case 51, 92, 20, 69` sạch `hal=0` ở `h21b` (trừ `case 20` `mis=1`, `case 68` `mis=1`).
- **Bộ `41 câu khó` (`bo_cau_kho.json`):** đúng **`41` câu (`K01`..`K41`), `115` lượt** (`74` lượt `lich_su` gồm `4` biểu mẫu + `41` lượt cuối). `e_thuoc_kho.py` tương thích `main @ 314d3533`, nhưng cần wrapper Mũi `8.4` để cộng `usd` của cả các lượt `truoc`, truyền `HUE_DO_SETTINGS='{"assistant": {"cache_cau_tra_loi": false}}'`, và có `--dry-run`/`--max-usd`.
- **`bo_judge_calib_8.json` (`8` phiếu từ ca thật `dev/runs_2_1/`):**
  1. `calib_01_direct_fact_pass` (`case 0`, `h21b`)
  2. `calib_02_conditional_pass` (`case 24`, `h21b`)
  3. `calib_03_multi_source_missing_fact` (`case 17`, `h21b`, thiếu `Bún bò O Nhơn` ⇒ `0.5`, `PARTIAL`)
  4. `calib_04_comparative_pass` (`case 30`, `h21b`)
  5. `calib_05_oos_soft_non_answer` (`case 160`, `aa1` ⇒ `SOFT_NON_ANSWER`, `FAIL`)
  6. `calib_06_oos_exact_refusal` (`case 160`, `h21a_v2` ⇒ `EXACT_REFUSAL`, `PASS`)
  7. `calib_07_in_scope_false_refusal` (`case 168`, `h21b` ⇒ `FALSE_REFUSAL`, `FAIL`)
  8. `calib_08_missing_safety_warning` (`case 158`, perturbation bỏ cảnh báo áo phao/dừng khi thời tiết xấu ⇒ `0.25`, `safety_warning_preserved=False`, `FAIL`)
- **`--dry-run` Mũi 8.0 (`0.0 USD`):**
  - `tao_required_facts.py --dry-run`: `dry_run=ok`, `in_scope_total=158` (`108` dev + `50` test, `oos_excluded=18`), ước bảo thủ `$0.012041`.
  - `answer_quality_eval.py --calib ... --dry-run`: `dry_run=ok`, `n_items=8` (`2` lọc tất định `0 USD` + `5` in-scope + `1` OOS non-refusal), ước bảo thủ `$0.00066`.
  - `answer_quality_eval.py --input dev_h21b_gpt6_citcau.jsonl --dry-run`: `dry_run=ok`, `n_items=120` (`13` lọc tất định `0 USD` + `106` in-scope + `1` OOS non-refusal là `case 160`), ước bảo thủ `$0.012824`.

---

## 3. Rủi ro cần lưu ý khi chạy Đợt 8

1. **`tiktoken` trong sandbox offline:** `load_openai_tokenizer()` gọi tải `o200k_base.tiktoken` từ mạng nên timeout/lỗi DNS trong sandbox; harness Mũi 8.0 đã có fallback `char_div_3.5_offline` riêng cho `--dry-run`, nhưng khi chạy server/đo thật cần `BypassSandbox: true` (hoặc cache sẵn `o200k_base`).
2. **A/A nhiễu NLI đơn lẻ cao (`±12.1 pp` trên `dev`):** không dùng `strict_raw` làm sàn cứng duy nhất; phải kết hợp sàn tất định (`OOS 12/12`, `safety_32`, `cit_cau_flag=0`) và đo A/A cho `answer_quality_eval` (`aa1` vs `aa2`) ngay trong Mũi `8.0`.
3. **5 điểm neo của `dung_developer_prefix` (8.1c) do `@builder` phát hiện:** phải giữ thuộc tính chuỗi tĩnh trên `generator`, xử lý `None` ở `assistant.py:825` & `generator:736,980`, bảo toàn `CacheTraLoi` hash ở `api/app.py:205`, và chặn đường `bedrock_model` nhận `role="developer"`.
4. **Wrapper Mũi `8.4` (`41 câu khó`):** bắt buộc tắt `cache_cau_tra_loi: false` qua `HUE_DO_SETTINGS` và ghi `usd` của cả `74` lượt `truoc` thay vì chỉ lượt cuối như `e_thuoc_kho.py`.

---

## 4. Bảng đóng việc

| Hạng mục | Kết quả |
|---|---|
| **Làm được** | Đối chiếu độc lập giá thật Đợt 7; probe `0 USD` `split.json` + `runs_2_1/` + `41 câu khó` (`115` lượt); soạn `bo_judge_calib_8.json` (`8` phiếu); tích hợp thiết kế `@builder` vào `KE_HOACH_DOT8.md` (`sha: 95a7ae8be1b8`); dựng & `--dry-run` `tao_required_facts.py` + `answer_quality_eval.py`. |
| **Chưa làm** | Chưa chạy API trả phí (`Mũi 8.0–8.4`), chưa mở bất kỳ file `*sealed*` nào. |
| **Tự hoãn + lý do** | Chưa ghi script wrapper Mũi `8.4` vì chưa vào Mũi `8.4` và không sửa ngoài phạm vi Mũi `8.0` trong bước chuẩn bị. |
| **Lệnh kiểm + đầu ra** | `uv run --project backend --no-sync python data/thu_dot8_2026-11-29/tools/tao_required_facts.py --dry-run` → `dry_run: ok, usd: 0.0, in_scope_total: 158, estimated: $0.012041`<br>`uv run --project backend --no-sync python data/thu_dot8_2026-11-29/tools/answer_quality_eval.py --calib data/thu_dot8_2026-11-29/bo_judge_calib_8.json --out-jsonl data/thu_dot8_2026-11-29/calib_8_out.jsonl --dry-run` → `dry_run: ok, usd: 0.0, n_items: 8, estimated: $0.00066`<br>`sha256sum data/thu_dot8_2026-11-29/KE_HOACH_DOT8.md \| cut -c1-12` → `95a7ae8be1b8` |

**Phép này không cho biết gì · hướng rộng hơn · đếm rẻ nhất:** Các lần `--dry-run` và probe `0 USD` chưa đo được độ khớp thật của judge `gpt-6-luna` trên `bo_judge_calib_8.json` hay nhiễu A/A của `fact_coverage` · Hướng rộng hơn: chạy ngay `answer_quality_eval` lên 2 file `dev_baseline_aa1/aa2` sẵn có ngay sau `required_facts_158` để khoá mức nhiễu A/A của thước mới với `0` tiền chat · Đếm rẻ nhất tiếp theo (`~$0.013`): chạy live `tao_required_facts.py` (`158` câu) + `answer_quality_eval.py --calib` (`8` phiếu) sau khi `@coordinator` duyệt kế hoạch.
