# Báo cáo Trục 1 (Pha 1, 0 USD): Đánh giá & Ablation Hệ thống Truy hồi Toàn kho (`FullCorpusRetrievalService`)

- **Thời điểm chốt số liệu (`date -Iseconds`):** `2026-12-09T15:19:10+07:00`
- **Phạm vi mã nguồn đóng băng:** nhánh `main @ d1501b4b`, runtime code tag `a27e1087` ([full_corpus.py](file:///home/minhhieu/hue_rag/backend/retrieval/full_corpus.py))
- **Kho chỉ mục thật:** Qdrant `127.0.0.1:6335`, collection `hue_full_corpus_7a2_e5_small_384`, dense embedder `e5-small-384`, `HF_HUB_OFFLINE=1`
- **Chi phí API trả phí:** `0.00 USD` (chạy 100% cục bộ trên Qdrant và bộ trọng số offline)
- **Thư mục hiện vật:** [truc1_retrieval](file:///home/minhhieu/hue_rag/data/thuc_nghiem_chuong4_2026-12-09/truc1_retrieval)

---

## 1. Mục tiêu & Câu hỏi thực nghiệm

Nghiên cứu cắt lớp (ablation) trên cùng một tập truy vấn, cùng vector truy vấn và cùng ngưỡng trả về (`k = 10`, `candidate_pool = 30`, hằng số hợp nhất thứ hạng `rrf_k = 60`) nhằm trả lời ba câu hỏi:

1. Cơ chế đang chạy production (`dense_bm25_rrf` — lấy top-30 dense rồi xếp hạng lại bằng BM25 + Reciprocal Rank Fusion / RRF) có thực sự vượt trội `dense_only` khi chấm bằng nhãn ngữ nghĩa (qrels) thay vì proxy từ khóa hay không?
2. `native_hybrid_rrf` (đã cài đặt trong [full_corpus.py](file:///home/minhhieu/hue_rag/backend/retrieval/full_corpus.py) dùng kết hợp prefetch dense + sparse native trong Qdrant, nhưng chưa bật mặc định) mang lại lợi ích hay đánh đổi nào so với `dense_bm25_rrf` và `sparse_only`?
3. Độ lệch giữa phép đo **proxy khớp từ khóa** (`score_retrieval` trong [full_corpus_eval.py](file:///home/minhhieu/hue_rag/backend/evaluation/full_corpus_eval.py)) và **đánh giá ngữ nghĩa trên qrels** lớn tới mức nào?

---

## 2. Dữ liệu đánh giá (`R = 60`) & Quy trình gán nhãn mù

### 2.1. Tập câu hỏi truy hồi `R = 60`
File: [questions_R60.json](file:///home/minhhieu/hue_rag/data/thuc_nghiem_chuong4_2026-12-09/truc1_retrieval/questions_R60.json) (`SHA256: 9d1f44039b16058171db77bbf4bc4803112f927e5cfedc98d1d3a53b40dd5ca`).

- **Tách rò rỉ theo nguồn:**
  - `new_clean` (`n = 48`, `R01..R48`): xây dựng mới hoàn toàn trên các bài kho **không giao** với 128 bài nguồn của bộ Golden (`0` nguồn trùng).
  - `golden_comparison` (`n = 12`, `R49..R60`): đối chiếu trực tiếp từ 12 ca Golden có sẵn `golden_keywords` để đo độ lệch proxy ở Mục 6.
- **Phân tầng độ khó (4 nhóm):**
  - `direct_fact` (`n = 20`: `16` mới + `4` đối chiếu): hỏi trực tiếp 1 thực thể.
  - `multi_source` (`n = 15`: `12` mới + `3` đối chiếu): cần ghép bằng chứng từ từ 2 bài viết độc lập trở lên.
  - `comparative` (`n = 15`: `12` mới + `3` đối chiếu): so sánh hai/ba thực thể hoặc hạng mục trên cùng trục tiêu chí.
  - `conditional` (`n = 10`: `8` mới + `2` đối chiếu): câu hỏi có điều kiện (thời tiết, khung tuổi/giấy phép, chi phí, giờ mở cửa, khả năng tiếp cận...).
- **Ý bắt buộc (`required_facts` & `fact_units`):** mỗi câu có 2–3 ý độc lập. Với 17 câu có ý ghép hai/ba vế (như `R06, R17, R20..R22, R29, R30, R32..R36, R42..R44, R54, R58`), nhãn ghi rõ sub-unit (`0a/0b`, `1a/1b`…) để phân biệt phủ từng phần (`CtxAny`) và phủ đủ các vế (`CtxStrict`).

### 2.2. Hợp nhất ứng viên mù (Blind Union Pool) & Bằng chứng ngoài top-30 (`beyond30`)
- Chạy [run_retrieval_ablation.py](file:///home/minhhieu/hue_rag/data/thuc_nghiem_chuong4_2026-12-09/truc1_retrieval/run_retrieval_ablation.py) cho kết quả [retrieval_runs_R60.json](file:///home/minhhieu/hue_rag/data/thuc_nghiem_chuong4_2026-12-09/truc1_retrieval/retrieval_runs_R60.json) (`SHA256: ff009dbc...b0`). Bất biến `dense_stage_mismatches = 0` xác nhận `dense_only` (cắt top-10 từ `stages["dense"]`) và `dense_bm25_rrf` chia sẻ chính xác cùng tập 30 ứng viên dense ở cả 60/60 câu.
- [build_blind_pool.py](file:///home/minhhieu/hue_rag/data/thuc_nghiem_chuong4_2026-12-09/truc1_retrieval/build_blind_pool.py) trộn ngẫu nhiên và ẩn toàn bộ tên retriever / thứ hạng thành [blind_pool_R60.json](file:///home/minhhieu/hue_rag/data/thuc_nghiem_chuong4_2026-12-09/truc1_retrieval/blind_pool_R60.json) (`1,533` ứng viên duy nhất từ hợp `pool30` của 4 chế độ).
- Để tránh **thiên vị mẫu số (pool bias)** khi cả 4 chế độ đều bỏ sót đoạn đúng nằm ngoài top-30, toàn bộ các đoạn của bài nguồn (`source_articles_chunks.json`, `1,731` đoạn ngoài pool) đã được rà bổ sung (`gold_source_manual_beyond30`), phát hiện thêm **`27` đoạn dương tính ngoài pool@30** rải trên 10 câu (`R17, R21, R24, R25, R28, R29, R33, R34, R36, R41`).
- Tổng hợp trong [qrels_R60.json](file:///home/minhhieu/hue_rag/data/thuc_nghiem_chuong4_2026-12-09/truc1_retrieval/qrels_R60.json) (`SHA256: a92055db...1a`): **`1,560` bản ghi đã gán nhãn** — `rel = 0`: `1,101`; `rel = 1` (hỗ trợ gián tiếp / một phần): `170`; `rel = 2` (bằng chứng trực tiếp cho ít nhất một `required_fact`): `289`.

---

## 3. Kết quả chính — Bảng 4.2 Tổng thể (`n = 60`)

Nguồn: [table_4_2_results.json](file:///home/minhhieu/hue_rag/data/thuc_nghiem_chuong4_2026-12-09/truc1_retrieval/table_4_2_results.json) (`SHA256: 800f2166...ed`), tính bằng [build_qrels_and_score.py](file:///home/minhhieu/hue_rag/data/thuc_nghiem_chuong4_2026-12-09/truc1_retrieval/build_qrels_and_score.py). Khoảng tin cậy 95% (95% CI): **Wilson** (`z = 1.96`) cho tỷ lệ (`Hit@10`, `All-Facts Covered`), và **Bootstrap theo câu hỏi** (`10,000` vòng, `seed = 20261024`) cho các chỉ số liên tục. Chỉ số chính tính với `rel >= 1` có gộp `27` đoạn `beyond30` trong mẫu số (`|R_q|` và `IDCG_qrels@10`).

| Chế độ | Pooled R@30 (95% CI) | Hit@10 (95% Wilson CI) | Recall@10 (95% CI) | MRR@10 (95% CI) | nDCG@10 (95% CI) | Ctx Recall Strict (95% CI) | Ctx Recall Any | All Facts Covered | Latency p50 / p95 (ms) |
|---|---|---|---|---|---|---|---|---|---|
| `dense_only` | `0.9056` `[0.8649, 0.9428]` | `1.0000` `(60/60, [0.9398, 1.0000])` | `0.6971` `[0.6371, 0.7566]` | `0.9097` `[0.8542, 0.9583]` | `0.7042` `[0.6509, 0.7567]` | `0.8917` `[0.8333, 0.9417]` | `0.9250` | `46/60` (`0.7667`) | `24.90` / `45.80` |
| `dense_bm25_rrf` *(prod)* | `0.9056` `[0.8649, 0.9428]` | `1.0000` `(60/60, [0.9398, 1.0000])` | `0.7122` `[0.6533, 0.7700]` | `0.9111` `[0.8583, 0.9583]` | `0.7440` `[0.6925, 0.7949]` | **`0.9083`** `[0.8528, 0.9556]` | `0.9389` | **`48/60`** (`0.8000`) | `27.23` / `47.37` |
| `native_hybrid_rrf` | **`0.9320`** `[0.8949, 0.9644]` | `1.0000` `(60/60, [0.9398, 1.0000])` | **`0.7216`** `[0.6616, 0.7795]` | **`0.9283`** `[0.8767, 0.9750]` | **`0.7628`** `[0.7119, 0.8111]` | `0.8917` `[0.8333, 0.9444]` | **`0.9472`** | `47/60` (`0.7833`) | `28.56` / `34.91` |
| `sparse_only` | `0.8462` `[0.7937, 0.8941]` | `1.0000` `(60/60, [0.9398, 1.0000])` | `0.6645` `[0.5999, 0.7288]` | `0.9256` `[0.8683, 0.9750]` | `0.7113` `[0.6500, 0.7684]` | `0.8583` `[0.7944, 0.9167]` | `0.8972` | `43/60` (`0.7167`) | **`6.37`** / **`8.82`** |

### 3.1. Kiểm định cặp (Paired Bootstrap 95% CI, `10,000` vòng)

| So sánh cặp (A − B) | Δ Pooled R@30 | Δ Recall@10 | Δ MRR@10 | Δ nDCG@10 | Δ Ctx Recall Strict |
|---|---|---|---|---|---|
| `dense_bm25_rrf − dense_only` | `+0.0000` `[0, 0]` | `+0.0150` `[-0.0244, 0.0550]` | `+0.0014` `[-0.0472, 0.0500]` | **`+0.0398`** `[+0.0096, +0.0701]` *(W/L/T=33/22/5)* | `+0.0167` `[-0.0194, 0.0556]` |
| `native_hybrid_rrf − dense_bm25_rrf` | `+0.0263` `[-0.0019, 0.0565]` | `+0.0094` `[-0.0148, 0.0361]` | `+0.0172` `[-0.0044, 0.0500]` | `+0.0188` `[-0.0001, 0.0419]` *(W/L/T=22/13/25)* | `-0.0167` `[-0.0556, 0.0167]` |
| `native_hybrid_rrf − dense_only` | `+0.0263` `[-0.0019, 0.0565]` | `+0.0245` `[-0.0207, 0.0703]` | `+0.0186` `[-0.0294, 0.0681]` | **`+0.0586`** `[+0.0201, +0.0979]` *(W/L/T=34/21/5)* | `+0.0000` `[-0.0389, 0.0389]` |
| `native_hybrid_rrf − sparse_only` | **`+0.0858`** `[+0.0508, +0.1246]` | **`+0.0571`** `[+0.0242, +0.0905]` | `+0.0028` `[-0.0522, 0.0564]` | **`+0.0515`** `[+0.0219, +0.0811]` *(W/L/T=39/17/4)* | `+0.0333` `[-0.0028, 0.0722]` |
| `dense_bm25_rrf − sparse_only` | **`+0.0595`** `[+0.0119, +0.1095]` | **`+0.0476`** `[+0.0088, +0.0883]` | `-0.0144` `[-0.0736, 0.0433]` | `+0.0327` `[-0.0063, 0.0718]` | **`+0.0500`** `[+0.0028, +0.1000]` |
| `sparse_only − dense_only` | **`-0.0595`** `[-0.1095, -0.0119]` | `-0.0326` `[-0.0909, 0.0242]` | `+0.0158` `[-0.0503, 0.0814]` | `+0.0071` `[-0.0494, 0.0630]` | `-0.0333` `[-0.0861, 0.0167]` |

**Phát hiện chính ở mức tổng thể:**
1. **`dense_bm25_rrf` đáng tiền về mặt chất lượng xếp hạng:** nâng `nDCG@10` có ý nghĩa thống kê so với `dense_only` (`+0.0398`, 95% CI không chứa `0`) mà chỉ tốn thêm ~2.3 ms p50 (`27.23 ms` vs `24.90 ms`). Tuy nhiên, do chạy BM25 trên đúng `candidate_pool = 30` của dense, `Pooled Recall@30` hoàn toàn bị khóa ở `0.9056`.
2. **`native_hybrid_rrf` dẫn đầu chất lượng xếp hạng và độ phủ pool30, đồng thời giảm độ trễ đuôi (`p95 = 34.91 ms` so với `47.37 ms`):** đạt `nDCG@10 = 0.7628` (`+0.0586` có ý nghĩa thống kê so với `dense_only`, và `+0.0188` sát ngưỡng biên so với `dense_bm25_rrf`, `95% CI [-0.0001, 0.0419]`).
3. **`sparse_only` cực nhanh (`6.37 ms` p50) và `MRR@10` cao (`0.9256`), nhưng hụt độ phủ rõ rệt:** thua `native_hybrid_rrf` ở `Pooled Recall@30` (`-0.0858`), `Recall@10` (`-0.0571`), và `nDCG@10` (`-0.0515`), do những câu diễn đạt đồng nghĩa hoặc thiếu từ khóa bề mặt không lọt được vào tập ứng viên.
4. **Độ nhạy định nghĩa nhãn (`rel == 2` strict và `pool_only` không gồm `beyond30`):**
   - Khi thắt chặt chỉ tính **`rel == 2`**: `Pooled R@30` đạt `0.9233` (`dense_only` / `dense_bm25_rrf`), `0.9519` (`native_hybrid_rrf`), `0.8903` (`sparse_only`); `Hit@10` tụt nhẹ ở `sparse_only` xuống `0.9667` (`58/60`), còn 3 chế độ kia giữ `1.0000` (`60/60`); `MRR@10` phân hóa rõ hơn: `native_hybrid_rrf` `0.8996` > `sparse_only` `0.8861` > `dense_bm25_rrf` `0.8802` > `dense_only` `0.8399`.
   - Khi **không tính `beyond30`** (`pool_only`): `Pooled R@30` bị thổi phồng khoảng `+0.022` đến `+0.027` (`0.9056 → 0.9324` ở dense/BM25; `0.9320 → 0.9589` ở native hybrid), chứng minh bước rà ngoài pool@30 là cần thiết để không đánh giá quá cao độ phủ thật.

---

## 4. Phân tầng theo `split_group` và 4 nhóm câu hỏi (`category`)

### 4.1. Theo `split_group`: `new_clean` (`n = 48`) vs `golden_comparison` (`n = 12`)

| Nhóm | Chế độ | Pooled R@30 | Recall@10 | MRR@10 | nDCG@10 | Ctx Recall Strict |
|---|---|---|---|---|---|---|
| `new_clean` (`n = 48`) | `dense_only` | `0.9055` | `0.6943` | `0.9236` | `0.7120` | `0.8958` |
| `new_clean` (`n = 48`) | `dense_bm25_rrf` | `0.9055` | **`0.7236`** | `0.9097` | `0.7561` | **`0.9167`** |
| `new_clean` (`n = 48`) | `native_hybrid_rrf` | **`0.9292`** | `0.7198` | `0.9313` | **`0.7703`** | `0.8854` |
| `new_clean` (`n = 48`) | `sparse_only` | `0.8441` | `0.6606` | **`0.9375`** | `0.7216` | `0.8646` |
| `golden_comparison` (`n = 12`) | `dense_only` | `0.9060` | `0.7086` | `0.8542` | `0.6729` | `0.8750` |
| `golden_comparison` (`n = 12`) | `dense_bm25_rrf` | `0.9060` | `0.6664` | **`0.9167`** | `0.6954` | `0.8750` |
| `golden_comparison` (`n = 12`) | `native_hybrid_rrf` | **`0.9429`** | **`0.7289`** | **`0.9167`** | **`0.7329`** | **`0.9167`** |
| `golden_comparison` (`n = 12`) | `sparse_only` | `0.8545` | `0.6804` | `0.8778` | `0.6701` | `0.8333` |

Trên `new_clean` (`n = 48`), mức tăng `nDCG@10` của `dense_bm25_rrf` (`+0.0442`, CI `[+0.0127, +0.0765]`) và `native_hybrid_rrf` (`+0.0583`, CI `[+0.0168, +0.1017]`) so với `dense_only` đều có ý nghĩa thống kê.

### 4.2. Theo 4 nhóm độ khó (`category`)

| Loại câu | Chế độ | Pooled R@30 | Recall@10 | MRR@10 | nDCG@10 | Ctx Recall Strict | All Facts Covered |
|---|---|---|---|---|---|---|---|
| `direct_fact` (`n = 20`) | `dense_only` | `0.9895` | `0.8344` | `0.9167` | `0.8125` | **`1.0000`** | **`20/20`** |
| `direct_fact` (`n = 20`) | `dense_bm25_rrf` | `0.9895` | `0.8205` | `0.9250` | `0.8316` | `0.9750` | `19/20` |
| `direct_fact` (`n = 20`) | `native_hybrid_rrf` | **`0.9929`** | **`0.8374`** | `0.9250` | **`0.8392`** | `0.9750` | `19/20` |
| `direct_fact` (`n = 20`) | `sparse_only` | `0.9011` | `0.7672` | **`0.9417`** | `0.7611` | `0.9500` | `18/20` |
| `multi_source` (`n = 15`) | `dense_only` | `0.7858` | `0.5295` | `0.8500` | `0.5809` | `0.7556` | `6/15` |
| `multi_source` (`n = 15`) | `dense_bm25_rrf` | `0.7858` | `0.5747` | `0.9000` | `0.6146` | `0.7556` | `6/15` |
| `multi_source` (`n = 15`) | `native_hybrid_rrf` | **`0.8905`** | **`0.6004`** | **`0.9333`** | **`0.6464`** | **`0.8111`** | **`8/15`** |
| `multi_source` (`n = 15`) | `sparse_only` | `0.7490` | `0.5976` | `0.8333` | `0.6287` | `0.7778` | `7/15` |
| `comparative` (`n = 15`) | `dense_only` | **`0.8840`** | `0.5988` | `0.9333` | `0.6283` | `0.8111` | `10/15` |
| `comparative` (`n = 15`) | `dense_bm25_rrf` | **`0.8840`** | **`0.6210`** | `0.8889` | `0.6843` | **`0.9111`** | **`13/15`** |
| `comparative` (`n = 15`) | `native_hybrid_rrf` | `0.8624` | `0.6193` | `0.8800` | **`0.6933`** | `0.7889` | `10/15` |
| `comparative` (`n = 15`) | `sparse_only` | `0.8086` | `0.5264` | **`0.9467`** | `0.6472` | `0.7556` | `9/15` |
| `conditional` (`n = 10`) | `dense_only` | `0.9500` | `0.8217` | `0.9500` | `0.7862` | `1.0000` | `10/10` |
| `conditional` (`n = 10`) | `dense_bm25_rrf` | `0.9500` | **`0.8383`** | `0.9333` | `0.8523` | `1.0000` | `10/10` |
| `conditional` (`n = 10`) | `native_hybrid_rrf` | **`0.9767`** | `0.8250` | **`1.0000`** | **`0.8891`** | `1.0000` | `10/10` |
| `conditional` (`n = 10`) | `sparse_only` | `0.9383` | `0.7667` | **`1.0000`** | `0.8319` | `0.9500` | `9/10` |

**Hai phát hiện đối nghịch mang tính hành động từ bảng phân tầng:**
1. **`multi_source` là điểm nghẽn lớn nhất toàn hệ thống (chỉ `6/15` đến `8/15` câu phủ đủ ý), nhưng `native_hybrid_rrf` cứu mạnh ở bước gom pool@30:** `native_hybrid_rrf` tăng `Pooled Recall@30` trên `multi_source` tới **`+0.1046`** (`0.8905` vs `0.7858`, 95% CI `[+0.0261, +0.1885]`, có ý nghĩa thống kê) so với `dense_only`/`dense_bm25_rrf`. Lý do: một câu hỏi đa nguồn thường có 1 bài nguồn gần vector tổng quát hơn nên chiếm hết top-30 dense, còn nguồn thứ hai cần khớp tên riêng / từ khóa chuyên biệt từ sparse index mới lọt được vào pool@30.
2. **Nghịch lý trên `comparative` (`native_hybrid_rrf` có `nDCG@10` cao nhất `0.6933` nhưng tụt `Ctx Recall Strict` xuống `0.7889`, thấp hơn `dense_bm25_rrf` `0.9111` tới `-0.1222`, 95% CI `[-0.2333, -0.0333]`):** Khi một thực thể hoặc một khía cạnh (ví dụ ngày ghi danh UNESCO) trùng cả semantic lẫn sparse mạnh, `native_hybrid_rrf` dồn nhiều đoạn lặp cùng ý vào top-10, đẩy đoạn mang thông tin vế còn lại của thực thể đối chiếu ra ngoài hạng 10. Chú ý `Ctx Recall Any` của cả hai hybrid đều bằng `0.9778` — nghĩa là `native_hybrid_rrf` không mất hoàn toàn thực thể, mà mất **độ cân đối giữa các sub-unit trong top-10**.

---

## 5. Phân tích nguyên nhân lỗi cụ thể (Failure Modes từ dữ liệu thật)

1. **Áp đảo thực thể trong pool@30 (`R33` — so sánh `CỦI Coffee` và `RÚ Coffee`):** Cả 4 chế độ đều đạt `CtxStrict = 0.0000` (`CtxAny = 0.6667`): trong `top10` (và cả toàn bộ `pool30`) chỉ có các đoạn của `ru coffee.md` (`#4`, `#3`, `#14`, `#0`…), còn **toàn bộ 6 đoạn mang bằng chứng của `cui coffee.md` (`#0..#5`) đều rơi ngoài `pool30` của mọi chế độ**.
2. **Đứt mạch nguồn phụ ngoài pool@30 (`R28` — lưu trú trung tâm vs ven biển):** Cả 4 chế độ kéo được các đoạn về khách sạn 3–5 sao và ven biển/Lăng Cô, nhưng đoạn định nghĩa ưu điểm vị trí trung tâm (`#0` của bài lưu trú trung tâm) nằm ngoài `pool30` của cả 4 chế độ (`CtxStrict = 0.6667` trên mọi chế độ).
3. **Tràn một khía cạnh đẩy vế đối chiếu khỏi top-10 (`R29`, `R30`, `R35`, `R36` ở `native_hybrid_rrf`):**
   - `R29` (Cầu Trường Tiền vs Cầu Dã Viên): `dense_bm25_rrf` giữ được `Cầu Dã Viên.md#7` ở `#7` (chứa cả năm và vật liệu `1b`), nên đạt `CtxStrict = 1.0`. `native_hybrid_rrf` đẩy `Cầu Trường Tiền.md#8` lên `#3` và `Cầu Dã Viên.md#8` lên `#9`, làm `Cầu Dã Viên.md#7` và `#2` (vật liệu bê tông cốt thép có vọng lâu) trượt ra ngoài top-10.
   - `R30` (Phủ Tuy Lý Vương vs Nhà vườn An Hiên): `native_hybrid_rrf` kéo thêm `Phủ Tuy Lý Vương.md#14` vào `#9`, đẩy `Nhà vườn An Hiên.md#8` (niên đại cuối TK 19 `1b`) khỏi top-10.
   - `R35` (Mộc bản vs Châu bản): `native_hybrid_rrf` kéo hai đoạn trùng chủ đề ngày UNESCO (`heritage-guides.md#11` ở `#9` và `Quần thể Di tích Cố đô Huế.md#42` ở `#10`), đẩy `Châu bản triều Nguyễn.md#7` (quy mô 773 tập / ~200.000 tờ `1b`, đứng `#10` ở `dense_bm25_rrf`) ra ngoài top-10.
   - `R36` (3 lễ hội Diều – Thanh Trà – Cầu Ngư): nhiều đoạn `Lễ hội Thanh Trà Huế.md#3,#20` (`1a`) chiếm chỗ trong `native_hybrid_rrf` khiến `festival-guides.md#16` (`#10` ở `dense_bm25_rrf`) trượt khỏi top-10, không phủ được vế địa điểm `1b` / `2b`.
4. **Sẩy 1 fact trong `direct_fact` khi tái xếp hạng (`R50` — `Huế by Light`):** `dense_only` giữ `Huế by Light – The Live Show.md#11` (mục đích kỷ niệm quan hệ Việt–Pháp) ở `#9`, đạt `CtxStrict = 1.0`. Cả `dense_bm25_rrf`, `native_hybrid_rrf`, `sparse_only` đều đẩy `#11` khỏi top-10 (`CtxStrict = 0.50`) do ưu tiên mật độ từ khóa `"AC3 Studio"`.

---

## 6. Bảng phụ Proxy trên `golden_comparison` (`R49..R60`, `n = 12`)

So sánh thước đo `score_retrieval` (`keyword_mrr`, `keyword_ndcg`) với nhãn ngữ nghĩa `qrels` trên đúng 12 câu đối chiếu có `golden_keywords`:

| Chế độ | Proxy `keyword_MRR` (95% CI) | Qrels `MRR@10` (95% CI) | Proxy `keyword_nDCG` (95% CI) | Qrels `nDCG@10` (95% CI) |
|---|---|---|---|---|
| `dense_only` | `0.5104` `[0.3264, 0.7118]` | `0.8542` `[0.7083, 1.0000]` | `0.5388` `[0.3775, 0.7061]` | `0.6729` `[0.5370, 0.7964]` |
| `dense_bm25_rrf` | `0.5569` `[0.3694, 0.7458]` | **`0.9167`** `[0.7917, 1.0000]` | `0.5901` `[0.4088, 0.7700]` | `0.6954` `[0.5734, 0.8144]` |
| `native_hybrid_rrf` | **`0.5679`** `[0.3790, 0.7554]` | **`0.9167`** `[0.7917, 1.0000]` | **`0.6111`** `[0.4346, 0.7843]` | **`0.7329`** `[0.6062, 0.8515]` |
| `sparse_only` | `0.5214` `[0.3333, 0.7060]` | `0.8778` `[0.7000, 1.0000]` | `0.5484` `[0.3662, 0.7172]` | `0.6701` `[0.4846, 0.8257]` |

**Hai kiểu lệch điển hình của proxy từ khóa:**
- **Âm giả hoàn toàn (`R53`):** `golden_keywords` là `['Festival Huế năm 2004', 'Festival Huế năm 2008']`. Cả `dense_only`, `dense_bm25_rrf`, `native_hybrid_rrf` đều nhận **`keyword_MRR = 0.0000` và `keyword_nDCG = 0.0000`**, dù `dense_bm25_rrf` và `native_hybrid_rrf` đưa thẳng `Lễ tế Xã Tắc.md#3` (`rel = 2`) lên hạng `#1` (`qrels_MRR@10 = 1.0000`, `qrels_nDCG@10 = 0.4888`), vì văn bản viết `"Lễ tế Nam Giao được phục dựng vào năm 2004"` / `"năm 2008"` chứ không chứa cụm `"Festival Huế năm 2004"`. Lệch dạng này cũng lặp lại ở `R51` (`"280.000–850.000"` khác dấu gạch nối) và `R56` (`"chưa đầy 10 tháng"`).
- **Dương giả & đảo chiều xếp hạng (`R50`):** với từ khóa đơn `'AC3 Studio'`, `dense_bm25_rrf` và `native_hybrid_rrf` được proxy chấm kịch trần **`keyword_nDCG = 1.0000`**, trong khi `dense_only` chỉ đạt `0.9010`. Nhưng trên qrels thật, `dense_only` mới đạt `qrels_nDCG@10 = 0.7512` và `CtxStrict = 1.0` (lấy được cả `Huế by Light#11` về mục đích sự kiện), còn hai chế độ hybrid bị rớt fact 1 nên chỉ đạt `qrels_nDCG@10 = 0.5656` (`CtxStrict = 0.50`). **Kết luận phương pháp:** proxy từ khóa hữu ích để theo dõi xu hướng thô, nhưng không đủ nhạy và không thay thế được qrels ở cấp ý chứng cứ.

---

## 7. Đề xuất kỹ thuật & Bàn giao Pha 1

### 7.1. Hàm ý kiến trúc (nên thử nghiệm ở Pha cải tiến nếu mở, vẫn ở `0 USD` ở khâu truy hồi)
1. **Giữ RRF làm chuẩn, nhưng không để `dense_bm25_rrf` bị kẹt ở `candidate_pool = 30` một chiều dense:** `native_hybrid_rrf` đã có sẵn trong [full_corpus.py](file:///home/minhhieu/hue_rag/backend/retrieval/full_corpus.py), nâng `Pooled Recall@30` nhóm `multi_source` lên `+0.1046` và hạ `p95` từ `47.37 ms` xuống `34.91 ms`.
2. **Giải quyết tụt `CtxStrict` ở `comparative` (`-0.1222`) bằng đa dạng hóa top-10 (per-article / entity cap hoặc MMR nhẹ, hoặc tăng `k` / context budget cho truy vấn so sánh) thay vì chỉ đổi bộ xếp hạng thô:** dữ liệu cho thấy `CtxAny` của `native_hybrid_rrf` đã là `0.9778` trên `comparative` (`0.9472` tổng thể), tức vấn đề nằm ở *nhiều đoạn cùng một bài/cùng một ý chiếm hết 10 vị trí đầu*, đẩy vế đối chiếu xuống hạng 11–20.
3. **Bẫy so sánh nhiều thực thể (`R33` CỦI vs RÚ):** một truy vấn chứa 2 tên riêng lệch trọng số có thể bị 1 thực thể nuốt trọn top-30. Tách vế / nhận diện đa thực thể trước truy hồi (query decomposition cho câu so sánh & đa nguồn) là hướng có cơ sở rõ ràng nhất từ thực nghiệm.

### 7.2. Hạn chế cần ghi rõ
- `Pooled Recall@30` và `Recall@10` được tính trên tập `1,533` ứng viên hợp nhất + `27` đoạn dương tìm thêm trên các bài nguồn gốc; các đoạn liên quan nằm trong *những bài ngoài `source_articles`* và *ngoài `pool30` của cả 4 chế độ* không được duyệt hết (nhưng toàn bộ bộ ứng viên được đánh giá công bằng trên cùng pool chung).
- Độ trễ `p50/p95` đo trong điều kiện cục bộ đơn luồng (`127.0.0.1:6335`), phản ánh độ trễ nội bộ truy hồi khi tải thấp.
- Các phép phân tầng (`n = 10`, `n = 12`, `n = 15`) có khoảng tin cậy bootstrap rộng hơn tổng thể (`n = 60`), cần đọc cùng hướng hiệu ứng và ví dụ ca lỗi.

### 7.3. Checklist hiện vật & Bàn giao
- Bộ câu hỏi `R = 60` (đã gửi `@qa-agent` lọc tập Q): [questions_R60.json](file:///home/minhhieu/hue_rag/data/thuc_nghiem_chuong4_2026-12-09/truc1_retrieval/questions_R60.json)
- Tập chạy 4 chế độ & cache đoạn: [retrieval_runs_R60.json](file:///home/minhhieu/hue_rag/data/thuc_nghiem_chuong4_2026-12-09/truc1_retrieval/retrieval_runs_R60.json), [retrieved_chunks_cache.json](file:///home/minhhieu/hue_rag/data/thuc_nghiem_chuong4_2026-12-09/truc1_retrieval/retrieved_chunks_cache.json)
- Pool mù & Qrels chuẩn (không chứa tên retriever/hạng): [blind_pool_R60.json](file:///home/minhhieu/hue_rag/data/thuc_nghiem_chuong4_2026-12-09/truc1_retrieval/blind_pool_R60.json), [qrels_R60.json](file:///home/minhhieu/hue_rag/data/thuc_nghiem_chuong4_2026-12-09/truc1_retrieval/qrels_R60.json)
- Kết quả Bảng 4.2, mã tính toán & manifest SHA256: [table_4_2_results.json](file:///home/minhhieu/hue_rag/data/thuc_nghiem_chuong4_2026-12-09/truc1_retrieval/table_4_2_results.json), [build_qrels_and_score.py](file:///home/minhhieu/hue_rag/data/thuc_nghiem_chuong4_2026-12-09/truc1_retrieval/build_qrels_and_score.py), [manifest.json](file:///home/minhhieu/hue_rag/data/thuc_nghiem_chuong4_2026-12-09/truc1_retrieval/manifest.json)
- Mẫu soi mù 20% gợi ý cho `@reviewer` (`12/60` câu phân tầng theo `category`): `['R09', 'R10', 'R12', 'R14', 'R26', 'R27', 'R34', 'R39', 'R41', 'R44', 'R55', 'R56']`.
