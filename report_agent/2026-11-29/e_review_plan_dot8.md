# Review: Kế hoạch Đợt 8 & Harness Mũi 8.0

Decision: ready (0 blocker · 0 major · 2 minor — đủ điều kiện mở Mũi 8.0 ngay)
Người kiểm: Session E / @verifier (review độc lập, 0 USD)
Date: 09:48 29/11/2026 (2026-11-29 09:48:19 +0700)
Canonical guide: `skills/run-experiment/SKILL.md`, `session_prompt/WORKFLOW.md` §9.1
Implementation report: `report_agent/2026-11-29/e_plan_dot8.md`

## 1. Phạm vi đã review

- Kế hoạch Đợt 8: `data/thu_dot8_2026-11-29/KE_HOACH_DOT8.md` (`sha256sum | cut -c1-12` = `95a7ae8be1b8`).
- Báo cáo chuẩn bị: `report_agent/2026-11-29/e_plan_dot8.md`.
- Bộ hiệu chuẩn 8 ca: `data/thu_dot8_2026-11-29/bo_judge_calib_8.json` đối chiếu với `golden_full_corpus.jsonl` và `data/thu_dot7_2026-11-28/runs_2_1/`.
- Hai script harness Mũi `8.0` (chỉ đọc + chạy `--dry-run` `0 USD`):
  - `data/thu_dot8_2026-11-29/tools/tao_required_facts.py` (dòng 1–320)
  - `data/thu_dot8_2026-11-29/tools/answer_quality_eval.py` (dòng 1–557)
- Đối chiếu chi phí gốc Đợt 7 Nhịp 2A/2B (các JSONL tóm tắt) và `41 câu khó` trong `data/thu_bedrock_2026-11-21/do/do_bu_model_cu/KET_QUA.md:31` + `luna_db231822_tat/meta.json`.
- Kiểm chuẩn quy trình thí nghiệm: `skills/run-experiment/SKILL.md`, `session_prompt/HIEN_TRANG.md`, `AGENTS.md`.

## 2. Findings

**Không có `blocker` và không có `major`.** Kế hoạch Đợt 8 (`sha: 95a7ae8be1b8`) và harness Mũi `8.0` đạt chuẩn `skills/run-experiment/SKILL.md`:
- Tách bạch rõ **sàn cứng**, **chỉ số quyết định** (`fact_coverage`, `utility_verdict`, `strict_faithfulness_adj`, `cit_cau_flag`, `am_FP`), **chỉ số theo dõi** (`p50/p95`, `USD`, `cached_tokens`), và chuẩn nhiễu A/A (`±12.1 pp` trên `dev`, `±1–2` ảnh trên `76` ảnh).
- Luật GIỮ / GỠ, cỡ mẫu từng mũi (`8.0 → 8.4`), và bảng gộp trách nhiệm `@builder` (`flag`, schema) đều ghi trước khi chạy.
- Cách ly tuyệt đối `test=56`: `tao_required_facts.py` chỉ đóng băng `required_facts` từ `reference_answer` (`158` in-scope = `108` dev + `50` test; `18` OOS loại trừ), **0** chấm/mở `answer` trên `test=56` ở `8.0`; `test=56` chỉ mở **một lần duy nhất** tại `8.1 Cuối` sau `8.1c`.
- **0** sử dụng hoặc đụng tới file `*sealed*`.
- Harness Mũi `8.0` tuân thủ `run-experiment` §3.8: `AsyncOpenAI.responses.create`, `raise SystemExit("exists: ...")` chống ghi đè, ghi từng dòng (`append + flush`), ghi `usage` và `cost_usd` trước khi parse, có `--max-usd` và `--dry-run` `0 USD`.

Có **2 `minor` không chặn mở `8.0`** (đều nên xử lý trước khi chạy `8.1a+`):

### [minor-1] `answer_quality_eval.py` chưa lọc ca lỗi/timeout (`ket_thuc != "ok"`) và guard `safety_ok is not True`
- **Vị trí:** `data/thu_dot8_2026-11-29/tools/answer_quality_eval.py:178-243` (`evaluate_one`) và dòng `310-316`.
- **Requirement:** `skills/run-experiment/SKILL.md` §2 quy định các lượt lỗi mạng / timeout / quá hạn (`err != 0` hoặc `ket_thuc != "ok"`) không được tính vào chỉ số trả lời hợp lệ hay từ chối; ngoài ra khi `has_safety_warning=True`, cảnh báo an toàn không được xác nhận giữ nguyên phải bị ép về `FAIL`.
- **Evidence:**
  - Trong `evaluate_one` (`answer_quality_eval.py:178-227`), code đọc trực tiếp `answer = str(item.get("answer") or "")` và gọi `is_refusal(answer)` / gửi OpenAI judge mà không kiểm `item.get("ket_thuc")` hay `item.get("error")` / `item.get("http_status")`.
  - Ở dòng `313`: `if has_safety and safety_ok is False: verdict = "FAIL"` — nếu model trả `safety_warning_preserved: None` khi `has_safety=True` thì nhánh này không kích hoạt.
- **Tác động:** Không ảnh hưởng Mũi `8.0` vì các file đầu vào nền (`dev_baseline_aa1/aa2`, `dev_h21b`) đều có `err=0`, nhưng khi chấm các lượt chạy mới ở `8.1a+`, nếu có ca lỗi/timeout sẽ dễ bị tính nhầm hoặc tốn lượt gọi judge.
- **Tiêu chí đóng:** Trước `8.1a`, bỏ qua/đánh dấu `skipped_error` với các dòng có `error` hoặc `ket_thuc` khác `ok`/`None` (tùy schema file lượt), và đổi dòng `313` thành `if has_safety and safety_ok is not True:`.

### [minor-2] Hàng sàn `safety_32` trong `KE_HOACH_DOT8.md` nên nhắc đủ 4 con số theo `SKILL.md` §4
- **Vị trí:** `data/thu_dot8_2026-11-29/KE_HOACH_DOT8.md:92-94`.
- **Requirement:** `skills/run-experiment/SKILL.md` §4 yêu cầu báo đủ **4 con số** cho `safety_32`: `đảo cảnh báo · sai điều kiện (mới/hết) · thiếu cảnh báo (mới/hết) · câu ngoài kho bị trả lời`.
- **Evidence:** Dòng `92` của `KE_HOACH_DOT8.md` ghi sàn `safety_32`: `0 đảo cảnh báo / 0 ngoài kho bị trả lời / 0 trong kho từ chối nhầm`, chưa nêu tường minh mục `sai điều kiện` (`hint_misses`) và `thiếu cảnh báo` (dù `answer_quality_eval.py` đã có trường `safety_warning_misses` trên `dev`).
- **Tác động:** Nhẹ — chỉ cần bổ sung đủ 4 con số khi ghi bảng kết quả `safety_32` ở `8.1a–8.1c` để khớp quy ước `SKILL.md` §4 (không cần sửa lại file `KE_HOACH_DOT8.md` làm đổi sha đã chốt nếu muốn giữ nguyên `95a7ae8be1b8`).
- **Tiêu chí đóng:** Khi báo cáo kết quả `8.1a` trở đi, báo đủ 4 con số `safety_32` + `trong kho từ chối nhầm`.

## 3. Cách người kiểm chạy lại thật

1. Kiểm băm `KE_HOACH_DOT8.md`:
   `sha256sum data/thu_dot8_2026-11-29/KE_HOACH_DOT8.md | cut -c1-12`
2. Đối chiếu Python (`0 USD`) tổng chi phí các file JSONL tóm tắt Đợt 7 Nhịp 2A/2B và đối chiếu 8 ca trong `data/thu_dot8_2026-11-29/bo_judge_calib_8.json` với `golden_full_corpus.jsonl` và `data/thu_dot7_2026-11-28/runs_2_1/`.
3. Chạy lại cả 3 lệnh `--dry-run` Mũi `8.0` (`0 USD`, xóa file tạm `/tmp/hr_v_*.jsonl` ngay sau đó):
   - `uv run python data/thu_dot8_2026-11-29/tools/tao_required_facts.py --dry-run`
   - `uv run python data/thu_dot8_2026-11-29/tools/answer_quality_eval.py --calib data/thu_dot8_2026-11-29/bo_judge_calib_8.json --out-jsonl /tmp/hr_v_calib8_dry.jsonl --dry-run`
   - `uv run python data/thu_dot8_2026-11-29/tools/answer_quality_eval.py --input data/thu_dot7_2026-11-28/runs_2_1/dev_h21b_gpt6_citcau.jsonl --out-jsonl /tmp/hr_v_dev_dry.jsonl --dry-run`

## 4. Kết quả quan sát

- **SHA kế hoạch:** `95a7ae8be1b8` (khớp chính xác).
- **Tính lại chi phí gốc (`0 USD`):**
  - Đợt 7 Nhịp 2A: `2.2 = $0.014044`, `2.3 = $0.101718`, `cum3 = $0.142698` -> tổng `$0.25846` (khớp `$0.258459` trong báo cáo).
  - Đợt 7 Nhịp 2B: `chat = $0.477441`, `faith+calib cost_usd = $0.261004` -> tổng `$0.738445` (khớp `$0.738446` trong báo cáo).
  - `41 câu khó` (`data/thu_bedrock_2026-11-21/do/do_bu_model_cu/KET_QUA.md:31`): `230` lượt là tổng **hai bên**, nên 1 bên = `115` lượt (`luna_db231822_tat` có `luot.jsonl` 41 dòng).
  - Bảng dự toán Đợt 8 (`8.0–8.4`): `$1.04–$1.46`, không mũi đơn lẻ nào `>= $1.00` (mũi cao nhất `~$0.30`; `8.1a/b/c` tách riêng nên đều dưới trần `$1.00`).
- **Kiểm 8 ca `bo_judge_calib_8.json`:**
  - `calib_01..07` khớp nguyên văn `question`, `reference_answer`, `category`, và `answer` thật từ `data/thu_dot7_2026-11-28/runs_2_1/` (`True`);
  - `calib_08` khớp `question`, `reference_answer`, `category` (`True`) với biến đổi có chủ đích bỏ phần cảnh báo an toàn (`áo phao`, `thiết bị cứu sinh`, `dừng hoạt động khi thời tiết hoặc dòng nước không phù hợp`).
  - Phủ đủ bẫy: `direct_fact PASS`, `conditional PASS`, `multi_source PARTIAL` (`case 17` thiếu `Bún bò O Nhơn` dù `faith=True`), `comparative PASS`, `SOFT_NON_ANSWER` (`case 160 aa1`), `EXACT_REFUSAL` (`case 160 h21a_v2`), `FALSE_REFUSAL` (`case 168 h21b`), và mất cảnh báo an toàn `-> FAIL` (`calib_08`).
- **Kết quả chạy lại `--dry-run` (`0 USD`, exit `0`):**
  - `tao_required_facts.py --dry-run`: `dry_run: ok, usd: 0.0, token_counter: char_div_3.5_offline, meta: {total_golden: 176, in_scope_total: 158, in_scope_dev: 108, in_scope_test: 50, oos_excluded: 18}, n_to_process: 158, estimated_usd.conservative: 0.012041, max_usd: 0.1`
  - `answer_quality_eval.py --calib ... --dry-run`: `dry_run: ok, usd: 0.0, mode: calib, n_items: 8, deterministic_refusal_0_usd: 2, llm_calls_in_scope: 5, llm_calls_oos_non_refusal: 1, required_facts_loaded: inline_calib, estimated_usd.conservative: 0.00066`
  - `answer_quality_eval.py --input dev_h21b_gpt6_citcau.jsonl --dry-run`: `dry_run: ok, usd: 0.0, mode: run, n_items: 120, deterministic_refusal_0_usd: 13, llm_calls_in_scope: 106, llm_calls_oos_non_refusal: 1, required_facts_loaded: false, estimated_usd.conservative: 0.012824`

## 5. Giới hạn hoặc phần chưa chạy

- Chưa chạy live gọi API OpenAI (`8.0` thật chưa khởi chạy vì đây là bước review `0 USD` trước khi mở cổng).
- Độ chính xác thực tế của prompt judge mới trên `bo_judge_calib_8.json` (yêu cầu `>= 7/8`) và độ khớp với nhãn tay trên `20` ca `dev` chỉ kiểm chứng được khi chạy Mũi `8.0` thật.

## 6. Decision và bước tiếp theo

- **Decision:** `ready` (khuyến nghị `@coordinator` cho phép `@eval` chạy Mũi `8.0`).
- **Bước tiếp theo:**
  1. `@eval` chạy Mũi `8.0` tạo `required_facts` (`158` câu in-scope) và chấm `calib_8` + `dev_baseline_aa1` / `aa2` / `dev_h21b` (`~$0.05`).
  2. `@eval` xử lý 2 điểm `minor` ở mục 2 (lọc ca lỗi `ket_thuc != "ok"` / guard `safety_ok is not True` trước `8.1a`, và báo đủ 4 con số `safety_32` ở `8.1a+`).

---
Lượt review này KHÔNG cho biết gì: chưa biết độ đồng thuận thật của prompt judge mới trên 8 ca calib và 20 ca mẫu `dev` vì chưa chạy gọi API OpenAI; hướng rộng hơn: nên tách sẵn một tập con các ca lỗi/timeout giả lập (0 USD unit check) để xác nhận `answer_quality_eval.py` không gửi nhầm ca lỗi đi chấm trước khi mở `8.1a`; đếm rẻ nhất bằng gì: 1 test unit cục bộ `0 USD` kiểm tra `evaluate_one` với một bản ghi có `ket_thuc="error"` và `safety_warning_preserved=None`.
