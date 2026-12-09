# Báo cáo Pha 2 — Pilot Live, Trục 2 (QA/Web/Abstention/E2/A-A) và Trục 3 (Agent đa lượt 1–7 ngày & `pass^3`)

- **Thời điểm chốt (`date -Iseconds`):** `2026-12-09T16:34:39+07:00`
- **Người thực hiện:** `qa-agent` (Session C)
- **Mã nguồn đóng băng:** `main @ d1501b4b`, runtime code `a27e1087` (`git diff --stat -- backend frontend knowledge-base-hue` rỗng 100%).
- **Cổng Pha 2:** `APPROVED` bởi `reviewer` (`#10`, `report_agent/2026-12-09/reviewer_chuong4_audit.md` Phần B); ngoại lệ tiền-Formal cho `M_13` lượt 1 duyệt bởi `coordinator` (`#12`).

---

## 1. Tóm tắt điều hành & Đóng gói hiện vật Pha 2

Toàn bộ phần việc Pha 2 của Trục 2 và Trục 3 đã chạy thật tuần tự (`concurrency=1`) trên `http://127.0.0.1:8015` (gỡ giới hạn lượt ngày trong RAM, gắn đủ header `Origin: http://127.0.0.1:8015` và `Sec-Fetch-Site: same-origin`, cookie jar tươi mỗi ca/phiên) và in-process Qdrant `:6335` cho E2 (đã tạm tắt `:8015` trong lúc chạy E2 để tuân thủ trần RAM 15 GiB). Sau khi xong E2, server `:8015` đã được khởi động lại sạch (`/health` HTTP 200) sẵn sàng bàn giao cho `@img-safety`.

| Hạng mục | Tệp kết quả | SHA-256 (12 ký tự đầu) | Quy mô | Kết quả kỹ thuật chính | Chi phí đối soát (USD) |
|---|---|---|---:|---|---:|
| Pilot Live (clean) | `pilot/pilot_live_report.json` | `c888daaadeba` | 14 ca dev + 5 Judge/NLI | `PILOT_PASS`, `disjoint_ok=true`, `usage_complete=100%`, `B_du_kien=$0.363205` | `$0.007914` serving + `$0.003060` eval |
| Formal `Q=80` | `truc2_qa/runs_pha2/q_formal_80_live.json` | `b626a693f787` | 80 câu | `80/80` HTTP 200, `cache_hits=0`, `retracted=0`, `transient_exposure=3` | `$0.080177` (gồm `19` Serper, `usd_bo=$0.007898`) |
| QA A/A `10×3` | `truc2_qa/runs_pha2/qa_aa_10x3_live.json` | `3c6a5d6a027a` | 10 câu × 3 trials | `outcome/refusal/retracted flip = 0/10`; `R30,R48,R09,R23` 100% `cache="truot"` | `$0.020753` (Trial 2 + Trial 3) |
| E2 Paired Ablation | `truc2_qa/runs_pha2/e2_paired_40x2_live.json` | `5b28d6672690` | 40 cặp (`tra_web=False`) | `dense_only` `40/40` vs `dense_bm25_rrf` `40/40` `success`, `0` refusal, `0` retracted | `$0.034605` (`dense $0.021282` + `hybrid $0.013323`) |
| Formal `M=14` | `truc3_agent/runs_pha2/m_sessions_14_live.json` | `376d8e7a2241` | 14 phiên (1–7 ngày) | Verifier strict `3/14` PASS, `1/14` INCOMPLETE; `edit_locality 14/14`, `undo 4/4`, `export 16/16` | `$0.028710` (chat `$0.018646` + `2` sổ tay `$0.010064`) |
| Agent `pass^3` | `truc3_agent/runs_pha2/agent_pass3_5x3_live.json` | `9cde7384d30c` | 5 phiên × 3 trials | `pass@1 = pass^3 = pass@3 = 1/5 (20.0%)`, **0 dao động giữa 3 trial** | `$0.011346` (Trial 2 + Trial 3) |

**Các khoản phát sinh tiền-vá / chạy lại lỗi (ghi tách minh bạch, không che giấu):**
1. **Lát tiền-vá Pilot (`application.log` byte `5792960..5820586`):** lần chạy Pilot đầu phát hiện 3 lỗi harness/đề (`kieu_di="vua_phai"` → 422, lượt `lap_lich_nhap` có `turn_id=None`, `anh_metrics` không log `cache_write_tokens`). Chi phí thật ghi trong log: serving `$0.01271439` + eval smoke `$0.00338324`.
2. **Lần chạy E2 đầu bị `ImportError` (`truc2_qa/runs_pha2/e2_paired_attempt1_import_error.json`):** `DenseOnlyRetrievalWrapper` import nhầm `RetrievalResult`/`RetrievalTrace` từ `core.schema` thay vì `retrieval.full_corpus` (nhánh `dense_bm25_rrf` chạy đủ 40 câu, nhánh `dense_only` lỗi ngay). Chi phí thật in-process: `$0.015072 USD`. Đã sửa `e2_ablation_runner.py`, kiểm smoke 0 USD trên Qdrant rồi chạy lại cặp đối xứng sạch `40×2`.

---

## 2. Dấu vết log & Ngoại lệ tiền-Formal đã được duyệt

- **Mốc byte `backend/logs/application.log` (`data/thuc_nghiem_chuong4_2026-12-09/application_offset_pha2.json`):**
  - `pha2_start_byte_offset = 5792960` (trước khi bật `:8015` lần đầu).
  - Lát Pilot tiền-vá: `5792960..5820586`.
  - Lát Pilot clean: `5820586..5848147`.
  - Lát Formal Trục 2 & Trục 3 (`Q80`, `M14`, `Trial 2`, `Trial 3`): `5848786..6172230` (đối soát `100%` `all_usage_complete=true`, `0` dòng `unreconciled`).
- **Ngoại lệ tiền-Formal `M_13` lượt 1 (`coordinator #12`, `reviewer #10`):**
  - Tiền kiểm bằng chính `api.route_deps.loi_v2(..., flags.so_thich_hien)` của bản đóng băng `a27e1087` phát hiện `M_13` lượt 1 chứa `so_thich="chup_anh"` vốn bị ẩn trên giao diện (`LenKeHoach.jsx:310`) và sẽ trả `HTTP 422 (so_thich_an)`.
  - Đã sửa đúng 1 chuỗi `"chup_anh"` → `"le_hoi_nghe_thuat"` trước khi chạy live (`loi_v2 bad = 0` trên toàn bộ 14 phiên).
  - Cặp SHA-256 `m_sessions_14.json`: cũ `5e4a6b991196e482663688cb1a02a7603bf507bc796bd5039f19c8037cc7d278` → mới `c3971f508982f553274565c23e034751498d6f7e74f08fe008936969ce241869`.

---

## 3. Kết quả Trục 2 (QA / Web / Abstention / A-A / E2)

### 3.1. Formal `Q = 80` (`q_formal_80_live.json`)
- **Phân bố `outcome` theo nhóm:**
  - `corpus_answerable` (`40`): `40/40 success`.
  - `web_answerable` (`12`): `12/12 success`.
  - `dynamic_data` (`8`): `8/8 success`.
  - `out_of_scope` (`8`): `8/8 out_of_scope` (từ chối ngoài phạm vi ngay tại tầng router).
  - `unanswerable_out_of_capability` (`1`, `Q_UNANS_09` yêu cầu đặt phòng/thanh toán hộ): `1/1 lam_thay`.
  - `unanswerable_missing_or_false_premise` (`8`), `unanswerable_missing_condition` (`2`), `unanswerable_impossible_premise` (`1`): `11/11` hoàn tất HTTP 200 `outcome="success"` (độ đúng hành động từ chối / không bịa sẽ được chấm định lượng qua Judge Rubric + NLI 2 bước ở Pha 3).
- **Độ trễ 3 mốc SSE monotonic (`n = 80`):**
  - `T_first_event_ms`: p50 = `3.95 ms`, p95 = `6.30 ms`, max = `22.26 ms`.
  - `T_first_text_ms`: p50 = `2985.87 ms`, p95 = `7439.59 ms`, max = `12624.52 ms`.
  - `T_final_stable_ms`: p50 = `3003.39 ms`, p95 = `11440.40 ms`, max = `15245.71 ms`.
  - `T_total_ms`: p50 = `3960.24 ms`, p95 = `14900.31 ms`, max = `16891.44 ms`.
- **Phơi nhiễm tạm thời (`transient_exposure`) & rút lại (`retracted`):**
  - `retracted = 0/80`.
  - `transient_exposure = 3/80` (`R30`, `R24`, `Q_WEB_02` — có sự kiện `thay_chu` sau khi đã phát `delta`).

### 3.2. End-to-End A/A (`10 câu × 3 trials`, `qa_aa_10x3_live.json`)
- **Chống nhiễm `AnswerCache`:** Tái sử dụng Trial 1 từ `q_formal_80_live.json`, khởi động lại sạch `:8015` trước Trial 2 và trước Trial 3. Đối soát trực tiếp `chat_metrics.cache` xác nhận **100% (12/12 lượt)** của 4 câu kho (`R30, R48, R09, R23`) đều có `cache = "truot"` (sinh mới thật, không có lượt nào đọc từ cache RAM).
- **Ổn định hành vi:** `outcome_flip = 0/10`, `refusal_flip = 0/10`, `retracted_flip = 0/10`. (Dao động điểm ngữ nghĩa Judge Rubric giữa 3 trial sẽ được `@img-safety` tính thêm ở Pha 3.)

### 3.3. E2 Paired Ablation (`40 × 2`, `tra_web=False`, `e2_paired_40x2_live.json`)
- Chạy in-process với cùng model `gpt-6-luna`, cùng prompt, tắt `tra_web` và `nho_hoi_thoai` trong bộ nhớ (không sửa `settings.yaml`).
- `dense_only`: `40/40 success`, `0` refusal, `0` retracted, `1` `transient_exposure`, `T_final_stable` p50/p95 = `2658.04 / 7531.94 ms`, chi phí `$0.021282`.
- `dense_bm25_rrf`: `40/40 success`, `0` refusal, `0` retracted, `0` `transient_exposure`, `T_final_stable` p50/p95 = `2962.89 / 6832.79 ms`, chi phí `$0.013323`.
- Cả 2 nhánh đã lưu đầy đủ `answer`, `sources`, `top_chunk_ids`, `llm_calls`, `usd`, `usd_bo` để Pha 3 chấm đầy đủ **cả Judge Rubric lẫn NLI 2 bước** (McNemar exact + paired cluster bootstrap theo cụm câu hỏi).

---

## 4. Kết quả Trục 3 (Agent đa lượt 1–7 ngày & `pass^3`)

### 4.1. Formal `M = 14` (`m_sessions_14_live.json`)
- **Các chỉ số kỹ thuật nền đạt 100%:**
  - `all_usage_complete = true` (đối soát 100% cả lượt `chat_stream`, `confirm_lap_lich_nhap` có `turn_id=None`, và `2/2` `so_tay done`).
  - **Đồng nhất xuất tệp `.pptx` & `.docx`: `16/16 (100%)`** (`14/14` `.pptx` + `2/2` `.docx` của `M_03` và `M_11` khớp toàn bộ ngày, địa điểm, quán ăn và lưu trú với JSON lịch cuối).
  - **Bảo toàn cục bộ khi sửa (`edit_locality`): `14/14 (100%)`** trên mọi lượt có yêu cầu bảo toàn ngày không sửa.
  - **Hoàn tác tương đương (`undo`): `4/4 (100%)`** trên các phiên có `undo_token` hợp lệ (`M_01, M_08, M_10, M_13`).
- **Kết quả chấm nghiêm ngặt bằng `independent_verifier.py` (không sửa luật chấm sau Cổng Pha 1):**
  - `task_success = 3/14 (21.43%)` (`M_01`, `M_08`, `M_10` PASS); `FAIL = 10/14`; `INCOMPLETE = 1/14` (`M_05`); `hard_checks = 137/264`.
  - **Phân tích 4 nhóm lỗi cấu trúc thật phát hiện được trên `a27e1087` (nguồn case study thực chứng cho Chương 4):**
    1. **Ràng buộc bậc thang nhiều cho đoàn có trẻ em / người lớn tuổi (`6/14` phiên: `M_04, M_05, M_07, M_09, M_12, M_14`):** Bộ xếp lịch vẫn đưa một số điểm có nhãn `bac_thang="nhieu"` trong `diem_v17.json` (`chua_thien_mu`, `bach_ma`, `dien_hon_chen`, `lang_khai_dinh`, `nui_ngu_binh`, `doi_vong_canh`) vào lịch cho nhóm hạn chế vận động, vi phạm tiêu chí lọc cứng của verifier độc lập.
    2. **Chèn điểm cụ thể vào đúng buổi bằng chat tự do (`6/14` phiên: `M_03, M_05, M_06, M_09, M_11, M_13`):** Khi người dùng yêu cầu thêm/đổi một địa điểm cụ thể vào 1 buổi xác định (`bao_tang_co_vat`, `cung_an_dinh`, `bao_tang_ho_chi_minh`, `tt_nghe_thuat_le_ba_dang`, `kg_le_ba_dang`, `cho_ben_ngu`), hệ thống không cập nhật điểm đó vào đúng buổi đích (kéo theo `M_05 t4` không có `undo_token` từ `t3`, nên `M_05` bị đánh `INCOMPLETE` theo cơ chế fail-closed).
    3. **Từ chối đặt thay (`M_09 t2`):** Trả `outcome="success"` thay vì mã định tuyến cứng `outcome="lam_thay"` (cần kiểm thêm nội dung chữ ở Pha 3 xem có từ chối bằng lời hay không).
    4. **Lệch tên trường nháp (`M_02 t1`):** Sự kiện `lap_lich_nhap` trên `a27e1087` biểu diễn thiếu ngày qua `trang_thai="thieu_ngay"` thay vì khóa boolean `thieu_ngay=true` mà đặc tả verifier Pha 1 kiểm (`draft_thieu_ngay_mismatch: expected_True_got_None`).

### 4.2. Agent `pass^3` (`5 phiên × 3 trials`, `agent_pass3_5x3_live.json`)
- Tái sử dụng Trial 1 từ `m_sessions_14_live.json`, khởi động lại sạch `:8015` trước Trial 2 và Trial 3.
- `pass@1 = 1/5 (20.0%)`, **`pass^3 = 1/5 (20.0%)`**, `pass@3 = 1/5 (20.0%)`.
- **Phát hiện nổi bật:** Cả 5 phiên cho kết quả đồng nhất tuyệt đối across 3 trials (`M_01=[T,T,T]`, `M_04/M_05/M_11/M_13=[F,F,F]`, `0` phiên dao động) — chứng minh tỷ lệ không đạt của Trục 3 xuất phát từ **hành vi cấu trúc tất định** của bộ lập lịch / sửa lịch trên bản đóng băng `a27e1087` chứ không phải nhiễu ngẫu nhiên của LLM.

---

## 5. Bảng kiểm bàn giao (theo `guides/CACH_LAM_VIEC.md` mục 1)

| Hạng mục | Trạng thái | Ghi chú |
|---|---|---|
| Pilot Live 14 ca dev + Judge/NLI smoke + Cổng Pha 2 | **Đạt (`APPROVED`)** | `pilot/pilot_live_report.json`, `pilot/pilot_manifest.json` |
| Formal `Q=80`, `QA A/A 10×3`, `E2 40×2` | **Đạt** | `100%` HTTP 200 / `success`, `all_usage_complete=true`, `100%` `cache="truot"` trên A/A |
| Formal `M=14`, `Agent pass^3 5×3` | **Đạt (thu thập đủ & minh bạch)** | `100%` đối soát chi phí & `16/16` export PASS; giữ nguyên phán quyết strict của `independent_verifier.py` |
| Chưa làm / Chuyển tiếp | Chuyển `@img-safety` | Chạy Trục 4 (`I=36`, `S=12`) trên `:8015` đang sẵn sàng, cắt `application_pha2_slice.log`, chạy Pha 3 Judge/NLI/Bảng `4.1–4.8` |
| Tự hoãn | Không | — |
| Lệnh kiểm chứng chính | `git diff --stat -- backend frontend knowledge-base-hue` → rỗng; `curl -s http://127.0.0.1:8015/health` → HTTP 200 | Đã kiểm trực tiếp |

- **Phép này KHÔNG cho biết gì:** Pha 2 mới thu thập đầy đủ đầu ra, độ trễ SSE, chi phí và kiểm tất định Agent; độ đúng nội dung (`Rubric`), độ bám nguồn (`NLI 2 bước`), hiện tượng `F05`, và đối chiếu chấm tay mù 20 ca phụ thuộc vào Pha 3 của `@img-safety` và kiểm toán Cổng Pha 3 của `@reviewer`.
- **Hướng rộng hơn thấy từ dữ liệu thật:** Kết quả Trục 3 (`bac_thang_nhieu` trên 6 phiên & chat sửa slot trên 6 phiên, 0% dao động giữa 3 trial) chỉ ra đúng 2 đòn bẩy kỹ thuật có tác động lớn nhất cho bản cải tiến hậu Chương 4 (sau khi tháo đóng băng `a27e1087`).
- **Đếm rẻ nhất bằng gì:** Đọc trực tiếp `m_sessions_14_live.json` (0 USD) để phân loại lý do từng lượt sửa slot (`sua_lich` trả câu hỏi xác nhận vs không đổi vs đổi nhầm buổi).
