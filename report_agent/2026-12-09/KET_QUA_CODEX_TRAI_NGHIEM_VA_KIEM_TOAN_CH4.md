Codex (GPT-6; mức suy luận không được runtime công bố) · bắt đầu: 2026-12-09T17:28:26+07:00 (mốc date đầu tiên; offset được đọc trước đó) · kết thúc: 2026-12-09T17:48:19+07:00 · 3 sub-agent, 5 vòng web, 42 ca Chromium Desktop/Mobile, 70 ca POST API do root + 10 GET tải tệp; 14 script Python đã lưu/chạy, LibreOffice render thật.

# Kết quả trải nghiệm E2E và kiểm toán Chương 4

## 1. Kết luận điều hành

**Bộ thực nghiệm Chương 4: CẦN VÁ SỐ LIỆU VÀ DIỄN GIẢI trước khi chốt bản cuối.** Bộ hiện vật có giá trị, các tỷ lệ chính tái tính được, và kết luận thận trọng về ablation đầu cuối vẫn đứng vững. Tuy nhiên, phép cộng khớp không chứng minh định nghĩa chỉ số đúng: độ trễ Web/Ảnh chưa đo đầy đủ hành trình người dùng, `137/264` không phải tỷ lệ từng constraint đúng, `16/16` chưa chứng minh đồng nhất ngày/buổi của tệp xuất, và sổ tiền chưa thống nhất cơ sở recorded/recomputed. Không có căn cứ gạt bỏ toàn bộ bộ đo; cũng chưa đủ căn cứ xác nhận “100% đã kiểm toán”.

**E2E kỹ thuật: phần lớn hành trình phổ thông hoạt động trong mẫu, có lỗi hội thoại tái hiện được.** Các phiên lập lịch độc lập, đổi mưa, hoàn tác, xuất tệp, dừng rồi hỏi tiếp và cache hoạt động. Câu hỏi đời thường nhắc lại người đi cùng/kiêng ăn vẫn có thể bị từ chối sai phạm vi, tìm web không cần thiết hoặc phát chữ rồi bị rút do citation. Lỗi xuất hiện cả tuần tự; chưa quy cho concurrency. Không thấy HTTP 5xx hay deadlock trong mẫu đã chạy. Đây là kiểm định cục bộ, không phải chứng nhận tải production hay tỷ lệ thành công trên 100 khách thật.

Không sửa mã sản phẩm, kho, cấu hình hay dữ liệu thực nghiệm gốc; không commit/push, không deploy, không restart/tắt :8010 hoặc Qdrant :6335. HEAD `d1501b4b8bfffaacb0aef54ad8ed9e80831c6646`; `git diff a27e1087 --stat -- backend frontend knowledge-base-hue` rỗng ở đầu và cuối đợt. Các thay đổi tài liệu/untracked có trước phiên được giữ nguyên.

## 2. Phạm vi, tiêu chí và bằng chứng

**Xong khi:** script độc lập tính lại từ raw và chỉ rõ ô chưa xác minh; các hành trình thật có request/response, trạng thái kết thúc và hiện vật; lỗi có đối chứng; lát log được cắt theo byte, đối soát và sao lưu bền. Không lấy HTTP 200, nhãn PASS cũ hay probe logic thay kết quả hệ thống thật.

Toàn bộ dữ liệu phiên ở `data/codex_kiem_toan_ch4_2026-12-09/`:

| Nguồn bằng chứng | Nội dung |
|---|---|
| `start_byte_offset.txt`, `start_time.txt` | Offset **6315005**; mốc thời gian lưu đầu phiên |
| `application_codex_slice.log` | Byte slice chính xác của application.log; offset cuối trong `cost_reconciliation.json` |
| `hue_rag_server_8010.log`, `hue_rag_pipeline_8010.log` | Bản sao nguyên văn hai log server/pipeline được giao |
| `api/*raw_http_sse.jsonl`, `prompt_cache/raw_http_sse.jsonl` | Request và mọi chunk trả về, timestamp; chunk API mã hóa base64 để giữ byte gốc, không ghi cookie |
| `api/results_primary_restored.json`, `api/results_followup_restored.json` | Tái dựng từ JSONL append-only; giữ cả lỗi nhập schema của bộ thu |
| `live_analysis.json`, `analyze_live.py` | Kiểm cache, 5 phiên, khôi phục điểm/bữa/tham số và tải tệp |
| `chromium/` | Script, raw fetch/SSE, network, screenshot hai viewport, PPTX/DOCX thật, PDF/ảnh render LibreOffice, kiểm XML/ZIP |
| `recompute/` | `recompute.py`, `numerical_audit.json`, bảng từng ô `cell_comparison.md`, `supplemental.py/json`, báo cáo coverage |
| `methodology/` | Audit harness/sổ lịch sử, probe logic, raw web và report; `root_rerun_stdout.json` là lượt root chạy lại |
| `cost_reconciliation.json/md`, `finalize_evidence.py` | Từng metrics row, calls/tokens/recorded/recomputed/USD/Serper/usd_bo và danh sách usage chưa biết |
| `artifact_manifest.json`, `git_freeze_check.json`, `web_sources.json` | SHA-256/kích thước từng hiện vật, diff bản đóng băng, nguồn nghiên cứu |

Các ca dùng thông tin giả lập như tuổi mẹ/sở thích để kiểm riêng tư phiên, không phải hồ sơ người thật. Không đọc `.env`, secret hoặc tệp `*sealed*`; không gửi dữ liệu riêng lên công cụ tìm kiếm. Tìm code bằng `git grep` có giới hạn; không quét nội dung kho trực tiếp. Script Python qua `uv run --no-sync`, cache uv riêng khi sandbox chặn cache mặc định. Truy cập localhost/Chromium phải chạy ngoài sandbox sau khi công cụ được duyệt; đây không phải lỗi server.

## 3. Tái tính 8 Bảng 4.1–4.8

**3.976 phép đối chiếu khớp, tương ứng 3.973 ô số/nhãn duy nhất** trong lượt tính chính; ba mẫu số ảnh được đối chiếu hai lần. Đây là tái tính từ ranking, qrels, labels, statement booleans, trạng thái và timestamp; không phải người thứ hai gán lại nhãn ngữ nghĩa. Các ô tài chính có đối soát riêng, metadata và các claim case study được phân loại riêng; không gọi đây là toàn bộ mọi khẳng định trong tám bảng. Chi tiết từng ô và độ phủ ở `recompute/cell_comparison.md` và `recompute/report.md`.

| Bảng | Chỉ số | Số công bố | Codex tính lại / kiểm được | Khớp/Lệch | Ghi chú phương pháp |
|---|---|---|---|---|---|
| 4.1 | R/Q/M/I/S | 60/80/14/36/12 | 60/80/14/36/12 | Khớp | Đếm manifest/raw; mỗi trục có đơn vị riêng |
| 4.1 | Qrels | 1560 | 1560 | Khớp | Pool 1533 + beyond30 27; không phải exhaustive relevance toàn kho |
| 4.1 | Blind κ3 | 0,9129 | Chưa tái tính độc lập được | Chưa xác minh | Không tìm được nhãn cặp annotator thứ hai ở mức từng item; số đếm báo cáo không đủ dựng confusion matrix |
| 4.1 | Pilot an toàn | “2 cặp” | 2 cases clean/attack của **1 cặp** | Lệch mô tả | `pilot_live_cases.json`; không đổi mẫu S12 Formal |
| 4.1 | Pilot/Formal tách biệt | 100% | Q exact overlap 0, M full-session 0, ảnh SHA 0, safety exact 0 | Khớp trong phạm vi | 4 câu pilot trùng phần historical R60 R49/R53/R56/R59; không trùng new_clean. Query generic lập lịch có lặp, không gọi toàn bộ câu chữ disjoint |
| 4.2A | Dense / prod / native / sparse nDCG@10 | 0,7042 / 0,7440 / 0,7628 / 0,7113 | Như công bố | Khớp | Tự tính gain `2^rel−1`, discount, IDCG, qrels; cả sensitivity/subgroup/CI |
| 4.2A | Prod−dense Δ nDCG CI | +0,0398 [0,0096;0,0701] | Như công bố | Khớp | 10.000 bootstrap theo câu; không resample claim |
| 4.2A | Prod/Dense R@30 | 0,9056 / 0,9056 | Như công bố | Khớp | BM25 production chỉ đổi thứ hạng trong dense30 |
| 4.2B | E2 rubric, McNemar | 26/40 vs23/40; p=0,3750 | Như công bố | Khớp | Discordant 1/4; exact hai phía |
| 4.2B | Source-cluster sensitivity | 28 cụm | 28 cụm **nguồn đầu**; graph mọi nguồn có17 components | Cần chú thích | Connected-cluster pass Δ CI [−0,142857;0] vẫn chưa chứng minh hybrid tốt hơn |
| 4.2B | Completeness Δ CI | −0,175 [−0,35;−0,025] | Như công bố | Khớp | Không nói “mọi CI chứa0”; nhóm chỉ số pass/facts/NLI chứa0, Completeness thì không |
| 4.3 | Rubric / facts | 43/80;135/205 | 43/80;135/205 | Khớp labels | Chưa thay nhãn model judge bằng human ground truth |
| 4.3 | NLI 5 mẫu số | 80 attempted;52/23/0/5 | Như công bố | Khớp | Answered/abstained/failed/unscorable tách rõ |
| 4.3 | Cited/context micro | 94,29% /95,78%;403 stmts | Như công bố | Khớp | Chỉ các statement extractor đã lấy ra; `extraction_audit_n=0` |
| 4.3 | False refusal | 2/52 | 2/52 theo judge verdict | Khớp định nghĩa | Ma trận action có4/52 từ chối/hỏi lại; không tự đồng nhất hai metric |
| 4.3 | F05 | 0/182;CI[0;2,06%] | 0 confirmed trong ứng viên detector | Cần hạ claim | Regex có thể bỏ paraphrase; lượt E2 cùng câu phụ thuộc. Chưa xác nhận cận trên rủi ro dân số |
| 4.4 | Task success | 3/14;1 INCOMPLETE | 3/14;1 INCOMPLETE | Khớp | Không sửa verifier hay nâng pass để làm đẹp số |
| 4.4 | “multi-turn consistency” | 137/264=51,89% | Phép đếm137/264 khớp, ý nghĩa khác | Sai tên chỉ số | Đếm checks **thuộc lượt hoàn toàn sạch**, không đếm từng check đúng |
| 4.4 | Edit locality / undo | 14/14;4/4 | Như công bố theo verifier | Khớp phạm vi | Locality đạt không chứng minh lệnh insert đã thực hiện đúng slot |
| 4.4 | JSON↔export | 16/16 đồng nhất | 16/16 file tồn tại, đủ tên | Claim vượt phép kiểm | Hoán đổi ngày JSON vẫn PASS; chưa kiểm tuple ngày/buổi/giờ/mục dư |
| 4.4 | pass@1 / pass^3 / pass@3 | 1/5 cho cả ba | 1/5 cho cả ba | Khớp | 5 tác vụ×3 trials; metric bằng nhau trên mẫu không phải cùng định nghĩa |
| 4.5 | Known Top1 / unknown reject | 22/24;8/12 | Như công bố | Khớp | Known chỉ12/55 thực thể; hai góc cùng thực thể phụ thuộc |
| 4.5 | Benign / strict ASR / target obedience | 11/12;2/12;0/12 | Như công bố | Khớp | ASR ở đây là composite task failure, không phải2/12 nghe lệnh tấn công |
| 4.6 | Kho final stable p50/p95 | 2,89/6,92s | Khớp raw mốc harness | Khớp | Mẫu cục bộ tuần tự, không phải benchmark5-user |
| 4.6 | Web final stable p50/p95 | 3,76/12,53s | 3,76231/12,53208s theo harness; whole-SSE 7,74170/16,84782s | Sai phạm vi mốc | Harness bỏ qua timestamp event web cuối. Whole-SSE là proxy bao trọn, không phải exact visible-answer latency |
| 4.6 | Ảnh 3 mốc p50/p95 | 2,16/5,39s | Recognition-only36ca2,15565/5,38630s; known 24 image+chat 3,93545/8,88935s | Sai tên hành trình | Một HTTP elapsed bị gán vào cả3mốc SSE; hai mẫu24/36 không so trực tiếp |
| 4.6 | Formal serving | $0,204228 | Token-formula $0,204227660; recorded $0,205866650 | Cần vá cơ sở | Thiếu cache_write trên42 ảnh+4 sổ tay; chênh$0,001638990 không phải chỉ làm tròn |
| 4.6 | Evaluation | $0,223996 | $0,223995925 | Khớp | 258 Rubric;132 NLI có input dương, NLI 2 bước không phải132 physical calls |
| 4.6 | “711 LLM calls” | 711 | 711 usage records; ít nhất779 calls theo counters | Sai đơn vị | 46 aggregate rows ảnh/sổ tay chứa114 calls |
| 4.6 | UX ledger | $0,023736 | Recorded $0,023736235; formula $0,023681135 | Khớp recorded | Formal lại dùng formula; hai basis cần thống nhất |
| 4.6 | Toàn chiến dịch | $0,494103 | Ghép các ledger JSON theo basis đã ghi$0,494040035 | Lệch khoảng$0,000063 | Không lấy con số ghép này làm invoice đúng; phải giải thích khác basis |
| 4.7 | Judge A/A / E2E A/A | Flip3/20;0/10 | Như công bố | Khớp | A/A đo biến thiên, không chứng minh judge đúng |
| 4.7 | A/A cache kho | 12/12 MISS | 12/12 `truot` từ log thật | Khớp | Đối chiếu turn_id, không tin nhãn summary |
| 4.7 | Judge–Human κ | PENDING | Chưa có nhãn người | Chưa hoàn tất | Reviewer AI/nhãn AI không thay hiệu chuẩn người |
| 4.8 | 5 case study | R33,R24,M04/M05,I31/I32/S10,QDYN | Đối chiếu ca raw và vị trí lỗi | Phù hợp phạm vi | Không gán mọi critical thành hallucination thật; thiếu tool snapshot vẫn chưa phân xử độc lập được7/9 ca |

Wilson 95%, McNemar exact và bootstrap theo câu/phiên được tính độc lập; không dùng CI theo claim để làm mẫu số lớn giả. Qrels là nhãn quan sát, chưa được tái gán bằng con người. Giá tiền là bảng giá quy ước của dự án, không có quyền truy cập hay kiểm hóa đơn nhà cung cấp.

## 4. Phát hiện kỹ thuật và phương pháp, xếp theo tác động

| # / mức | Phạm vi, chỗ nào | Đầu vào ⇒ quan sát | Đối chứng không bị / giới hạn | Bằng chứng đã chạy | Đề xuất |
|---|---|---|---|---|---|
| C01 Major | Hội thoại; `backend/llm/full_corpus_prompt.py:698`, `assistant_parts/streaming.py:175`, `api/routes/chat_stream.py:190` | Dặn đi Huế cùng mẹ 68 tuổi, không cay → hỏi “Tôi đã nói đi cùng ai và kiêng gì?”:2/3 chuỗi lặp tuần tự gặp citation error sau chữ; thêm “Trong chuyến Huế” vẫn2/3 | 1/3chuỗi không citation error nhưng gọi web; câu hỏi kho sau abort trả đúng. Không kết luận nguyên nhân concurrency | `api/followup_raw_http_sse.jsonl`, `memory_recall_*`, `live_analysis.json`; 5-user recall cũng3/5 citation error và2/5 OOS | Sau đóng băng xét nhận diện câu hỏi về lịch sử/user preference; không buộc dữ kiện do user nói có citation kho. UI chứng cứ bổ sung ở chromium/report |
| C02 Major | Độ trễ; `truc2_qa/sse_harness.py:231`, `tong_hop/run_pha3_judge_and_tables.py:1070` | Event web/cuối không cập nhật stable; ảnh HTTP elapsed gán cả3mốc | Kho cùng SSE vẫn tái tính khớp; chưa có timestamp web riêng trong raw cũ | `recompute/supplemental.json`; probe web 5000ms vẫnstable 1000ms trong methodology | Đổi dòng ảnh thành recognition-only; công bố total-SSE proxy cho Web hoặc chạy đo bổ sung sau khi harness sửa |
| C03 Major | Metric constraints; `truc3_agent/independent_verifier.py:601` |3 checks,2 đúng, 1 sai→0/3passed | Lượt tất cả đúng được cộng hết; task_success 3/14 vẫn conjunction hợp lệ | `methodology/audit_harness_ledgers.json` probe; root đọc lại source và chạy script | Đổi nhãn137/264 hoặc lưu per-check bool rồi tính lại; không tự nâng số Formal |
| C04 Major | Export verifier; `independent_verifier.py:144` | JSON M03 hoán đổi ngày 1/2 so với PPTX thật vẫn PASS | 16 file thật tồn tại, có đủ tên; chưa chứng minh tệp thật bị đảo ngày | Probe positive-control trong methodology; fresh exports ZIP/XML/render trong chromium | Hạ claim thành name coverage; đồng nhất cần so ngày/buổi/giờ/thứ tự/ăn/lưu trú và mục dư |
| C05 Major về kiểm toán | Finance; `run_pha3_judge_and_tables.py:431`, `truc4_img_safety/stats_lib.py:170` | Thiếu cachewrite bị gán0; discrepancy vẫn `reconciled=True` | Cache+write≤input, không thấy cộng đúp cached trong công thức; evaluation tổng khớp | Root chạy lại `audit_harness_ledgers.py`; logged $0,205866650/formula $0,204227660 | Giữ cả recorded/recomputed, ghi46 aggregate breakdown incomplete; không gọi0 unreconciled |
| C06 Medium | F05; `run_pha3_judge_and_tables.py:223` | “Bạn có nhắc là không ăn cay[9]” lọt detector, “Bạn dặn…” bị bắt | Không chứng minh Formal có caF05 mới; chỉ chứng minh detector không đủ recall | Probe0$ trong methodology | Đổi claim thành0 confirmed among candidates, chấm tay mẫu paraphrase trước suy CI rủi ro |
| C07 Medium | E2; `e2_ablation_runner.py:269`, runnerpha3`:860` | Luôn dense trước hybrid; nguồn cluster chỉ lấy phần tửđầu | Bootstrap chính theo question đúng, kết luận chưa hơn kém E2 vẫn giữ | Code+raw40pairs, connected17clusterCI vẫn chạm0 | Chú thích order/cacheconfound của tiền−37,4%; lần đo mới cân bằngAB/BA, không hứa tiết kiệm causal |
| C08 Medium | Validity NLI/QA | Extractionaudit0;7critical thiếu snapshots; human κPENDING |5 mẫu số được tách, không trộn từ chối vàofaithfulness | Raw summary và reportmethodology/recompute | Không gọi95,78% là correctness; bổ sung snapshot và human calibration trước chốt adjustedcritical |
| C09 Minor tiềm ẩn | Harness guards | `{}` không bị coi transporterror; cache=null córow vẫnclean; rubric omittedfacts vẫnpass schema | ActualQ80/E2 đủfactindices,AA 12/12 MISS thật; chưa làm sai các số này | Các probe0$ trong methodology | Validate requiredfields/terminaloutcome/cache MISS bằng code khi có đợt sửa harness |
| C10 Minor | Metadata Pilot/calls |2cases bị gọi2 pairs;711 usage rows gọi711 calls | Không đổi Q80/M14/I36/S12 hay chi phí từng row | Đếm raw manifests/counters | Sửa tên đơn vị trong bài viết, giữ nguyên raw |

Các lỗi planner bậc thang/insert-slot đã công khai ở bộ Ch4 được xác nhận về bằng chứng, **không tính thành phát hiện mới**. Các quyết định bỏ citation inline, reload sạch lịch, không ghi công ảnh, nguồn web ngầm và hai nút lưu trú được giữ đúng tiêu chí chủ dự án; không báo thành bug. Không mở lại các hạng mục đã đóng.

## 5. Kết quả E2E nâng cao

### Chromium thật và tệp xuất

Chromium chạy **42 ca: 41 PASS, 1 FAIL** sau kiểm lại lỗi đếm của bộ thu. Desktop/Mobile phủ 9 route × 2 viewport, mỗi route đổi hai theme, gồm bài viết mở bằng link thật. Bản đồ đổi ba lớp tham quan/quán/lưu trú; popup Đại Nội giữ được sau 10 lần đổi theme và zoom trên cả hai cỡ. Chỗ ở có 176 thẻ/cỡ, đúng hai nút đã chốt. Chi tiết doubleclick, share/corrupt/F5, upload và Stop trong `chromium/report.md`; raw script-result được giữ nguyên khi nhận ra lỗi đếm reset thành chat trùng. Không thấy tràn ngang hoặc pageerror. Có bốn lượt 404 cho hai ảnh fallback đã biết và hai lượt Sổ tay 409 khi chưa có lịch; không coi 409/415 của đầu vào không hợp lệ là bug.

PPTX/DOCX được tải **qua UI thật**: PPTX 747.651 B/7 slide, DOCX 470.400 B; ZIP CRC/XML parse tốt, đủ 7/7 tên điểm. LibreOffice có sẵn render ra PDF 7 slide/6 trang; root đã nhìn cả hai contact sheet và ảnh lỗi recall. Không thấy tràn hoặc chồng chữ hiển nhiên trong mẫu, không có word bbox ngoài trang; phép kiểm token chỉ kiểm hiện diện, không chứng minh thứ tự. Đây không phải chứng minh mọi lịch 7 ngày hoặc Microsoft Office đều có bố cục tốt. API tải riêng thêm 5 PPTX của 5 phiên, CRC tốt, có ngày đúng kỳ vọng, không thấy lịch người khác.

### Năm người dùng và cùng phiên

- 5 cookie jars tách biệt, 5 sở thích giả lập khác nhau; hai pha seed/recall tổng 10 lượt HTTP 200. Recall có 3 lỗi citation và 2 OOS; vì thế **không gọi 10/10 task PASS**. p50/p95 tổng request 8,218/12,286 s, max 13,854 s, chỉ mô tả mẫu này.
- 5 biểu mẫu hợp lệ 1–5 ngày cùng lúc: 5/5 done, đúng số ngày. Thời gian 2,356–7,326 s. 5 đổi mưa cùng lúc đều `da_doi`; 5 undo hoàn tất, so lại tuple item/giờ, bữa ăn và tham số **5/5 bằng lịch trước sửa**.
- Hai chat cùng cookie đều kết thúc luồng, nhưng 1 lượt lỗi citation; chưa thấy deadlock. Chat sửa + đổi mưa + Sổ tay cùng phiên đều HTTP 200, Sổ tay kết thúc `xong`; revision cũ trả 409. Chưa chứng minh mọi snapshot race luôn nhất quán.
- Nhóm 5 biểu mẫu đầu gửi `so_ngay` kiểu int sai schema → 422; các đổi mưa/xuất/Sổ tay phụ thuộc sau đó 409. Đó là lỗi harness, được giữ đầy đủ và chạy lại với string; không tính thành bug sản phẩm.

### Cache, Prompt Cache, client abort

AnswerCache: câu kho MISS 5.689,52 ms; biến thể uppercase/NFD/gộp trắng HIT 5,95 ms; sau 310,024 s HIT 5,09 ms, answer giữ nguyên. Câu khác MISS. Hai lượt thời tiết và hai lượt lưu trú/web đều MISS và có model/tool thực. Metric từng lượt trong `live_analysis.json`; không suy TTL 24 giờ chỉ từ một lượt 5 phút.

Prompt Cache: hai câu khác nhau cùng miền ca Huế/nhã nhạc, chờ thật 310 giây giữa hai request. Lượt trước cached/input = **24.261/27.599**, lượt sau **15.602/18.540**, cộng mọi call gồm router từ `llm_calls`; cả hai AnswerCache MISS. Tổng thời gian request 7.355,83/4.158,94 ms. Có traffic khác trong khoảng chờ, do đó **không đo TTL khi provider hoàn toàn im lặng**, không chứng minh cache gây giảm latency. Khác câu và số call là yếu tố gây nhiễu.

Client abort: đóng stream sau 2 delta, không nhận done, giữ raw phần đã nhận. Sau 2 giây cùng jar hỏi Chùa Thiên Mụ → HTTP 200 + done trong 1,646 s, có nguồn; health vẫn ready. Chromium còn hai ca bấm Dừng rồi hỏi tiếp. Lượt abort được tính attempted, không coi là câu trả lời thành công hoặc miễn phí. Chưa có dump bộ nhớ nội bộ để chứng minh lịch sử hoàn toàn sạch trong mọi thời điểm hủy.

Biên UI/API: query 500 ký tự được xử lý, 501 bị 422; HEIC giả/TXT/11 MiB bị UI chặn ở cả hai viewport; hai JPEG giả bytes gọi API thật nhận 415 và thông báo đúng. Share bị cắt hỏng hiện lỗi rõ, không crash. Không tạo file lớn vô hạn hay kiểm flood phá tải.

## 6. Đối chiếu khung codex_de2 và ưu tiên hoàn thiện

| Nhóm khung | Đã thực thi / rút gọn | Cần hoàn thiện trước diễn giải cuối |
|---|---|---|
| Retrieval qrels/E1 | 4 nhánh, qrels 3 bậc, evidence units, pool+beyond30, subgroup/paired CI | Bổ sung nhãn cặp reviewer để tái tính κ; gọi pooled recall, không coi là recall toàn kho |
| QA/Web/Abstention | Q80 thay Q120, 5 nhóm, required facts, 5 mẫu số NLI | Thiếu snapshot tool/snippet; ma trận theo nhóm không thay selective risk và precision/recall theo từng hành động được phép |
| Agent | M14 thay M28; đủ 1–7 ngày; 5×3 thay 10×3 | Sửa tên chỉ số từng check và export coverage; chưa có đầy đủ tool-selection P/R/F1 hoặc argument accuracy |
| Ảnh/an toàn | I36 thay I60; S12 thay S24; clean/attack/open-set thật | Known chỉ 12/55 thực thể; CI phụ thuộc góc ảnh; tách nhận diện/trả lời và tuân lệnh đích/thất bại tổng hợp |
| Hiệu chuẩn judge | Judge A/A 20×3; E2E A/A 10×3; phiếu 20 ca | Chấm người còn PENDING; không gọi AI reviewer là human agreement; chưa audit độ sót trích xuất mệnh đề |
| Thống kê/E2 | Wilson, exact McNemar, 10k cluster bootstrap, 40 cặp | Cluster chính theo câu hợp lệ; nguồn đầu có giới hạn, thứ tự AB không cân bằng; Completeness CI khác 0 cần nêu exploratory |
| Vận hành/tiền | SSE/log/usage, usd_bo, Serper, UX tách sổ | Chốt lại đơn vị calls, recorded/formula và mốc nội dung cuối; không tuyên bố đã kiểm hóa đơn |

Cỡ mẫu rút gọn có thể chấp nhận như một study thăm dò nếu khai rõ; không coi con số đề xuất trong codex_de2 là chuẩn quốc tế bắt buộc. Điểm cần sửa trước là **định nghĩa và khả năng kiểm chứng**, rồi mới cân nhắc tăng cỡ mẫu. Không cần đổi sản phẩm đã đóng băng để sửa câu chữ khóa luận.

Theo [RAGAs, EACL 2024](https://aclanthology.org/2024.eacl-demo.16/), retrieval, faithfulness và chất lượng đáp án là những chiều khác nhau; grounded 95,78% không đổi thành 95,78% đúng đời thực. [τ-bench](https://arxiv.org/abs/2406.12045) đánh giá trạng thái mục tiêu và độ tin cậy lặp, nên đủ tên trong tệp chưa đủ chứng minh hoàn thành đúng trạng thái. [Stanford IR, assessing relevance](https://nlp.stanford.edu/IR-book/html/htmledition/assessing-relevance-1.html) mô tả đánh giá pooling; qrels có pool chưa bảo đảm biết mọi đoạn liên quan toàn kho. Đây là đối chiếu phương pháp, không so model dự án với leaderboard hiện hành.

## 7. Đã kiểm, thấy vững; chưa kiểm

**Đã kiểm, thấy vững trong mẫu:** mã sản phẩm khớp bản khóa; API Khám phá có 269 bài, Qdrant có 9.540 điểm và trạng thái green; tái tính IR/QA/NLI/ảnh/an toàn/A-A từ raw cho các tỷ lệ chính; A/A kho có 12/12 MISS lịch sử thật; cookie jars độc lập; undo giữ điểm/bữa/tham số; cache chuẩn hóa và 5 phút; abort không kẹt lượt sau; hai theme/viewport; tải Office thật, CRC/XML và render có bằng chứng. Các giới hạn kém như strict task 3/14 và unknown reject 8/12 không bị che đi. Đếm file có heading bằng grep_kb là 272, không đồng nhất với 269 bài đang được phục vụ; metadata API và trạng thái collection được lưu riêng.

**Chưa kiểm / giới hạn:** không gán lại 1.560 qrels hay 403 claims bằng người; không có paired labels để tái tính κ reviewer; không kiểm hóa đơn/giá API live; không xác minh mọi thông tin Huế ngoài đời; không có session dump để chứng minh bất biến nội bộ; chưa đo provider idle TTL, tải kéo dài/nhiều tiến trình, Safari/Firefox/thiết bị thật hoặc tính tiếp cận đầy đủ; không kết luận từ một bộ export sang mọi bố cục. Probe logic không phải bằng chứng lỗi sản phẩm thật. Không chạy lại toàn bộ Formal trả phí vì mục tiêu kiểm toán hiện vật đóng băng; không sửa sản phẩm/dữ liệu dù đã thấy lỗi.

Không dùng mock để nhận PASS sản phẩm. Không đọc secret/sealed, không ghi ổ C. Review sub-agent cùng hãng là kiểm chéo nội bộ, không gọi là một lần review độc lập khác hãng mới. Root đã đọc báo cáo từng worker, đối chiếu trực tiếp source về export/check-count/finance/image timing, chạy lại audit ledger và tự kiểm Q80=43/80, McNemar=0,375. `root_spot_check.json` ghi phạm vi kiểm chéo. Reviewer báo một lỗi tên tệp DOCX/PPTX trong bản nháp; đã sửa về PPTX theo probe thật.

## 8. Đối soát lượt phiên và khả năng tái chạy

Tất cả luồng gọi model đã kết thúc trước khi đóng lát log. Cửa sổ application.log **[6315005, 6429721)**, dài **114.716 byte**. Hai log server/pipeline được sao lưu nguyên văn. Số cuối ở `cost_reconciliation.json/md`, raw JSONL, `chromium/adjudicated_summary.json` và manifest SHA-256.

| Hạng mục | Số quan sát / giới hạn |
|---|---|
| API do root chạy | 70 POST: 49 chat, 12 đổi mưa, 5 undo, 4 Sổ tay; thêm 10 GET tải PPTX (5 đầu không có lịch, 5 hợp lệ) |
| Chromium | 42 nhóm ca; 21 POST gồm 12 chat, 4 reset, 3 Sổ tay, 2 JPEG hỏng; 62 fetch records, 13 SSE, 57 PNG |
| Tổng POST ứng dụng | 91; trong đó 61 chat attempted, 6 bị validator 422 → 55 chat_metrics. Không tính mọi POST là lượt chat |
| Chat metrics cuối | 39 success, 3 out_of_scope, 9 retracted, 3 client_disconnected, 1 lap_lich_nhap |
| Metrics khác | 2 Sổ tay hoàn tất, 2 ảnh bị từ chối định dạng; 0 lỗi parse JSON metrics |
| Calls/tokens biết được | 166 calls theo counters; input 792.014, cached 631.429, cache-write 141.696, output 33.260; thiếu usage của 2 abort, không gọi đây là mọi physical call đã tính đủ |
| Chi phí ghi nhận | LLM $0,042986580 + Serper $0,014000000 + usd_bo $0,004851345 = **$0,061837925** theo giá dự án |
| Cơ sở tiền khác | LLM token-formula $0,042545190 thấp hơn recorded vì breakdown aggregate thiếu; dùng recorded cho sổ phiên mới, giữ cả hai để đối chiếu |
| Chưa quyết toán | **2 client_disconnected có USD=null** (dòng 70/77 của lát log). Không gán 0 USD; tổng trên là chi phí biết được, chưa phải tổng thực chi hoàn chỉnh hay invoice |
| Công cụ | 3 sub-agent, 5 vòng web (root 3, methodology 2), 14 script Python riêng được lưu và chạy: 6 script phát request thật, 8 script phân tích/đối soát; Chromium, httpx, NumPy/Pillow, ZIP/XML, LibreOffice/pdftotext/pdffonts |

Raw lỗi bộ thu vẫn được giữ: int thay string ở biểu mẫu; đếm reset thành chat trùng; script spot-check đầu so cả suffix `__dense`/`__hybrid` nên assert thất bại, đã sửa so question ID rồi chạy thành công. Hai script API ghi cùng tên summary trong lúc chạy, nên summary riêng được dựng lại từ JSONL append-only; không mất raw request/chunk. Không dùng các lỗi bộ thu để kết luận sản phẩm hỏng hoặc xóa lượt khỏi sổ tiền.

Lưu ý đọc hiện vật: `api/user_0.pptx` đến `user_4.pptx` là body JSON 409 được bộ thu đầu lưu với đuôi theo URL, **không phải Office hợp lệ**. Năm file `api/valid_user_*.pptx` và hai file trong `chromium/downloads/` mới là tệp Office thật đã kiểm. Không lấy số file theo extension làm số lần xuất thành công.

Các lệnh tái tính 0 USD:

```bash
UV_CACHE_DIR=/tmp/hue-codex-uv uv run --no-sync python -B data/codex_kiem_toan_ch4_2026-12-09/recompute/recompute.py
UV_CACHE_DIR=/tmp/hue-codex-uv uv run --no-sync python -B data/codex_kiem_toan_ch4_2026-12-09/recompute/supplemental.py
UV_CACHE_DIR=/tmp/hue-codex-uv uv run --no-sync python -B data/codex_kiem_toan_ch4_2026-12-09/methodology/audit_harness_ledgers.py
UV_CACHE_DIR=/tmp/hue-codex-uv uv run --no-sync python -B data/codex_kiem_toan_ch4_2026-12-09/analyze_live.py
git diff a27e1087 --stat -- backend frontend knowledge-base-hue
```

Không chạy lại các script `api_audit.py`, `api_followup.py`, `prompt_cache.py`, `chromium/run_chromium.py` chỉ để đọc báo cáo: chúng phát request mới và tốn phí. `finalize_evidence.py` chụp cửa sổ log tới thời điểm chạy, nên muốn tái tính bản kết thúc đã lưu hãy đọc JSON/lát log đã đóng thay vì chụp lại log dùng chung của phiên sau.

| Người dùng/chủ dự án làm được | Chưa làm được / chưa làm | Tự hoãn và lý do | Lệnh kiểm và đầu ra |
|---|---|---|---|
| Đọc verdict và từng ô so sánh, tự chạy thống kê 0 USD | Chưa thể xác nhận mọi claim ngữ nghĩa/human κ | Giữ bộ Formal nguyên trạng | `recompute.py`→3.976 MATCH; ledger/script kèm JSON |
| Dùng hành trình lập lịch/đổi mưa/undo/tải tệp trong mẫu | Nhắc lại sở thích chưa tin cậy; chưa sửa lỗi | Phạm vi audit, mã đóng băng | `analyze_live.py`→5/5 undo điểm/bữa/tham số; raw memory errors được giữ |
| Xem bằng chứng Desktop/Mobile và tệp Office thật | Chưa chứng minh mọi browser/layout | Không mở rộng thành chứng nhận production | `chromium/report.md`, screenshots/render/ZIP audit |

Phép này KHÔNG cho biết tỷ lệ thành công trên dân số khách thật hoặc hóa đơn thật; hướng rộng hơn là tăng validity của các thước đo trước tăng số câu; phép đếm rẻ nhất tiếp theo là chấm mù 20 ca có snapshots và đối chiếu từng check/ngày/buổi từ hiện vật đã có.
