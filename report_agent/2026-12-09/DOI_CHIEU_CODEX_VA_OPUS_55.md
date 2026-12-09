# Đối Chiếu Hai Lượt Kiểm Toán & Trải Nghiệm Độc Lập Khác Hãng — Codex (GPT-6) vs Claude Opus 5.5 (`a27e1087`)

- **Thời điểm chốt đối chiếu (`date`):** `18:55 09/12/2026` (`2026-12-09T18:55:06+07:00`)
- **Mã sản phẩm đóng băng được kiểm toán:** `main @ d1501b4b`, runtime code **`a27e1087`** (`git diff --stat -- backend frontend knowledge-base-hue` rỗng `100%` trước và sau cả hai phiên).
- **Nguồn đối chiếu (xử lý như dữ liệu kiểm chứng, đã tự chạy lệnh 0 USD và đọc code đối chứng từng mục theo skill `soat-tich-hop`):**
  - Lượt 1 — **Codex (GPT-6):** `report_agent/2026-12-09/KET_QUA_CODEX_TRAI_NGHIEM_VA_KIEM_TOAN_CH4.md` · hiện vật `data/codex_kiem_toan_ch4_2026-12-09/`
  - Lượt 2 — **Claude Opus 5.5 (Anthropic, Medium):** `report_agent/2026-12-09/KET_QUA_OPUS_55_TRAI_NGHIEM_VA_KIEM_TOAN_CH4.md` · hiện vật `data/opus55_kiem_toan_ch4_2026-12-09/`
  - Bản tổng hợp thực nghiệm đã cập nhật hậu đối chiếu (`0 USD`): `report_agent/2026-12-09/TONG_HOP_THUC_NGHIEM_CHUONG4.md` · JSON tái tính bổ sung `data/thuc_nghiem_chuong4_2026-12-09/tong_hop/tables_4_1_to_4_8_reconciled_v2.json` (`9e19263f70eb`; bản gốc `tables_4_1_to_4_8.json` giữ nguyên SHA-256 `d60e6d5ca64a`).

---

## 1. Tổng Quan Phạm Vi & Cường Độ Kiểm Thử Của Hai Model

| Hạng mục | Codex (GPT-6) | Claude Opus 5.5 (Anthropic, Medium) |
|---|---|---|
| **Khung giờ chạy (`09/12/2026`)** | `17:28:26 → 17:48:19` | `17:58:19 → 18:32:40` |
| **Lát `application.log`** | `6315005..6429721` (`114.716 B`) | `6430428..6670566` (`240.138 B`) |
| **Lưu lượng gọi `:8010`** | `70` POST API + `10` GET xuất tệp + `42` ca Chromium (`41/42` PASS) · `55` `chat_metrics`, `2` `so_tay`, `2` `anh_metrics` | `5` chân dung Chromium (`181` PNG) + `10` tái hiện P0 · `134` dòng metrics (`110` chat, `23` ảnh, `1` Sổ tay; `29` lượt mở web) |
| **Kiểm toán độc lập & tra web** | Tái tính `3.976` phép đối chiếu khớp trên 8 Bảng `4.1–4.8` (`14` script Python), `5` vòng web, LibreOffice render `.pptx`/`.docx`, kiểm `5` người dùng song song & cache 310s | Chấm mù `20` ca khóa SHA-256 `2288ab0a…` trước khi mở key ($\kappa = 0,50 / 0,60$), `37` vòng `search_web` + mở `3` trang gốc Huế (`12/2026`) + Open-Meteo, phản biện học thuật & 8 câu Hội đồng |
| **Chi phí ghi nhận (ngoài sổ Formal)** | `$0,061838` (kèm `2` `client_disconnected` `usd=null`) | `$0,121643` (`83,8%` prompt cache) |
| **Trạng thái đóng băng `a27e1087`** | Giữ sạch `100%` (`0` sửa code/kho) | Giữ sạch `100%` (`0` sửa code/kho) |

---

## 2. Bảng Đối Chiếu Ba Cột (`soat-tich-hop` §5)

| Trùng — Cả Codex & Opus 5.5 cùng xác nhận (`11` cụm) | Chỉ Codex phát hiện (`10` mục) | Chỉ Opus 5.5 phát hiện (`10` mục) |
|---|---|---|
| 1. **Số liệu cốt lõi 8 Bảng `4.1–4.8` khớp dữ liệu thô** (E1 `+0,0398` nDCG@10, E2 McNemar `p=0,3750`, `Q=80` `43/80`, NLI `95,78%`, `I=36` `22/24` & `8/12`, `S=12` `11/12` & `2/12`, A/A kho `12/12` `truot`). | 1. **`C01` (Lỗi hội thoại):** Hỏi lại lời dặn cá nhân trong phiên (*"Tôi đã nói đi cùng ai và kiêng gì?"*) bị rút câu trả lời do kiểm trích dẫn (`2/3` chuỗi tuần tự, `3/5` chuỗi 5-user) hoặc đẩy sang tra web / OOS. | 1. **Rào tra web trả câu cụt diện rộng (`24/29` lượt mở web = `83%`):** câu cố định *"Mình chưa tra được thông tin đáng tin trên web."*; tái hiện từ chối oan `2/2` trên `Q_DYN_07` và `Q_WEB_11`; câu giá taxi/Grab sân bay Phú Bài không mở cổng web dù web có sẵn. |
| 2. **Nền giao diện & luồng cơ bản vững:** `0 pageerror`, `0` tràn ngang Desktop/Mobile, `176/176` thẻ Chỗ ở đúng 2 nút, đổi mưa + Hoàn tác khôi phục nguyên lịch, link `#s=`, F5 xóa lịch đúng thiết kế. | 2. **`C02` (Độ trễ ảnh):** Hàng `Ảnh` trong Bảng 4.6A gán 1 con số HTTP elapsed nhận diện thuần (`2,16s`) vào cả 3 mốc SSE; tách riêng nhận diện (`I=36`) vs Known E2E nhận diện+chat (`n=24`: `3,94 / 8,89s`). | 2. **Ảnh ngoài Huế đồng dạng trả lời khẳng định sai + lỗi nút Hỏi lại:** gửi ảnh chùa ngoài Huế (`I30`) kèm *"chùa này ở Huế hả"* → bot khẳng định *"Đúng, Chùa Từ Hiếu…"* ; ảnh bị từ chối mà bấm `"Hỏi"` lại thì bỏ ảnh lặng lẽ, gửi chữ trần (`6/6`). |
| 3. **2 lỗi cấu trúc `M=14`:** lịch người lớn tuổi/trẻ em vẫn lọt điểm `bac_thang="nhieu"` (`6/14`) và chat sửa chèn điểm vào buổi chưa vào đúng slot (`6/14`). | 3. **`C03` (Tên chỉ số `M=14`):** `137/264 (51,89%)` là tổng check thuộc *các lượt sạch hoàn toàn*, không phải tỷ lệ pass từng check đơn lẻ (mình đã tái tính bổ sung: `47/66` lượt sạch & `245/264` check đơn lẻ không vi phạm). | 3. **Nút Đổi buổi mưa lệch lời gợi ý & thiếu mô tả mục mới:** gợi ý *"thay Đại Nội bằng Bảo tàng Cổ vật"* nhưng bấm ra *"Duyệt Thị Đường"* (vốn nằm trong Đại Nội) và buổi đó mất khung giờ/mô tả (P1, P3 cùng gặp). |
| 4. **Ảnh `giong_ma_khong_phai` yếu (`1/4` reject):** `I30` (chùa ngoài Huế), `I31` (Phở bò), `I32` (Cầu Long Biên) đều bị nhận nhầm. | 4. **`C04` (Độ sâu verifier xuất tệp):** `independent_verifier.py` chỉ kiểm hiện diện tên điểm/ngày; mình đã chạy thêm phép kiểm chặt thứ tự `(ngày, chuỗi mục)` trên cả `16` tệp thật Formal (`14` `.pptx` + `2` `.docx`) và xác nhận **`16/16 (100%)` đạt**. | 4. **Sổ tay `.docx` lộ mã khu nội bộ:** xuất hiện chuỗi `loi_do_thi_hai_bo_song_huong` trong `.docx` (kiểm bằng `unzip`); ngoài ra vài lỗi nội dung phụ (mục 19:00 tả bữa sáng). |
| 5. **`E2` `Completeness` CI không chứa 0:** `Δ = -0,175 [-0,35, -0,025]` nghiêng nhẹ về `dense_only` — không được viết *"mọi CI đều chứa 0"*. | 5. **`C05` & `C10` (Chi phí & đơn vị calls):** `711` là số *bản ghi usage*, ứng với `779` *lời gọi LLM vật lý*; `46` dòng gộp (`42` ảnh + `4` sổ tay) thiếu `cache_write_tokens` gây chênh `$0,001639` giữa formula (`$0,204228`) và recorded (`$0,205867`); Pilot an toàn là `2` ca (`1` cặp), không phải `2` cặp. | 5. **Chấm mù chéo LLM khác hãng (`20` ca, khóa SHA-256 `2288ab0a`):** khớp `75%` ($\kappa=0,50$) thang lõi, `80%` ($\kappa=0,60$) thang chặt, `90%` hành động; `5/5` lệch đều do Judge chặt hơn; phát hiện Judge tự mâu thuẫn giữa `Q_UNANS_04` và `Q_UNANS_05` trên cùng chữ trả lời. |
| 6. **`7/9` ca critical ở `Q=80` chưa phân xử độc lập được** vì SSE thiếu snapshot công cụ/web (không được gọi chắc chắn là `"false-positive"`). | 6. **`C06` (Phạm vi `F05`):** Regex có thể sót biến thể diễn đạt lại → hạ câu thành `0` xác nhận trong các ứng viên detector. | 6. **Phản biện học thuật Chương 4 (`§4`):** cần thêm **Bảng 4.0** đối chiếu ngưỡng khóa trước ↔ thực đo (`S=12` `gate_check: FAIL`, `M=14` `21% < 80%`); nêu rõ 3 hạn chế lớn (cùng model sinh–chấm `gpt-6-luna`, nhóm tự soạn câu/rubric, `qrels` $\kappa_3$ là agent–agent); hạ từ `"kháng tốt"`, `"chứng minh"`, `"người dùng thật"`. |
| 7. **Độ trễ Web cần báo thêm `T_total` trọn luồng SSE:** `final_stable` harness (`3,76 / 12,53s`) bỏ qua event web cuối; `T_total` thực là **`7,74 / 16,85s`**. | 7. **`C07` (Thứ tự E2 & 17 cụm nguồn):** E2 luôn chạy `dense → hybrid` (gây nhiễu thứ tự/cache cho mức `-37,4%` chi phí); gom theo đồ thị mọi nguồn ra `17` thành phần liên thông (`CI [-0,1429, 0,0]`). | 7. **Tìm `"bánh bèo"` ở trang Khám phá ra `0` kết quả** (do chỉ so khớp tiêu đề bài) + lỗi UI nhỏ (icon mặt trời khi mưa `67%`, ô tìm Bản đồ 2 nút xóa chồng nhau, ô chat Mobile bị che khi cuộn). |
| 8. **Chênh `$0,000063`** ở tổng chiến dịch do trộn cơ sở `token-formula` (Formal) với `recorded` (`ux_ledger`). | 8. **`C08` & `C09` (Rào harness & qrels):** `extraction_audit_n = 0`; không có file cặp nhãn ứng viên thứ 2 để tái tính $\kappa_3 = 0,9129$ ngoài biên bản `reviewer`; 3 rào schema harness cần siết nếu tái dùng. | 8. **Đối chứng thực địa Huế `12/2026`:** giá vé Đại Nội `200.000đ` / combo 4 điểm `530.000đ` & miễn trẻ em `< 7` tuổi **khớp 100%** bảng giá từ `04/01/2026`; giờ đóng cửa mùa đông lệch `30` phút nghiêng an toàn (`17h30` vs `18h00`); tôm chua/mắm ruốc trả lời thiếu chữ `"ký gửi"`; 1 lượt web đảo thứ tự năm an táng vua Hàm Nghi (`1944 Alger → 1965 Thonac`). |
| 9. **Định nghĩa `False Refusal`:** tách rõ `2/52 (3,85%)` theo Judge vs `4/52 (7,69%)` theo ma trận hành động (cận dưới). | 9. **Đồng thời đa phiên, cache & abort:** `5/5` lập lịch/đổi mưa/undo song song sạch; `AnswerCache` HIT `5,1–6,0 ms` sau 310s; `Prompt Cache` có traffic nền trong 310s; client abort không kẹt lượt kế. | 9. **Chip `"Có người lớn tuổi"` trên biểu mẫu / lịch chat:** bấm chip giữ nguyên `9/9` điểm (vẫn còn Chùa Thiên Mụ); lịch lập bằng chat tự do tránh được điểm nhiều bậc nhưng không sinh thẻ lịch để xuất `.pptx`/`.docx`. |
| 10. **Hiệu chuẩn con người (`Judge–Human`):** vẫn đang `PENDING_USER_BLIND_SCORING` (chấm chéo Opus 5.5 là *LLM khác hãng*, không thay người chấm). | 10. **Tách biệt Pilot/Formal:** `0` trùng `Q=80`/`new_clean`, nhưng `4` câu Pilot trùng phần lịch sử `R49/R53/R56/R59` của Trục 1. | 10. **Lỗi công cụ nội bộ `parse_ux_ledger`:** đếm thiếu ~35% khi tái dùng trên lát nhiều tra web (`ux_ledger = $0,023736` đợt UX trước đã xác minh lại là đúng). |
| 11. **Chất lượng tệp `.pptx`/`.docx` thực tế:** giải nén ZIP/XML sạch, đủ tên điểm, mang đi sử dụng được. | — | — |

- **Tổng kết 3 cột (`soat-tich-hop` §5):** `11` cụm trùng · `10` mục chỉ Codex thấy · `10` mục chỉ Opus 5.5 thấy. **Tỷ lệ xác minh trực tiếp trên raw/code:** `10/10` mục phương pháp luận & `C01–C10` của Codex được tái hiện/kiểm khớp `[đã chạy / đọc code]`; `8/10` mục của Opus 5.5 được kiểm chứng thẳng bằng code/raw/SHA-256 (còn lại các điểm nhỏ từ subagent UI/P5 ghi rõ trạng thái ở mục 5).

---

## 3. Phân Loại & Quyết Định Xử Lý Từng Nhóm

### 3.1. Nhóm A — Phương Pháp Luận, Định Nghĩa Chỉ Số & Diễn Giải Chương 4 (`0 USD` — ĐÃ XỬ LÝ XONG 100%)

Toàn bộ góp ý từ `C02–C10` (Codex) và `§3–§4` (Opus 5.5) đã được kiểm chứng từ dữ liệu thô (`0 USD`), ghi vào `data/thuc_nghiem_chuong4_2026-12-09/tong_hop/tables_4_1_to_4_8_reconciled_v2.json` (`9e19263f70eb`) và cập nhật đầy đủ vào `report_agent/2026-12-09/TONG_HOP_THUC_NGHIEM_CHUONG4.md`:
- Bổ sung **Bảng 4.0** (ngưỡng mục tiêu khóa trước ↔ thực đo trên `a27e1087`).
- Bổ sung **`T_total` (trọn luồng SSE)** vào Bảng 4.6A và tách **nhận diện ảnh thuần (`I=36`: `2,16 / 5,39s`)** khỏi **hành trình hỏi ảnh đầu cuối (`n=24`: `3,94 / 8,89s`)**.
- Bổ sung đủ 3 mức kiểm `M=14` (`47/66` lượt sạch · `137/264` check thuộc lượt sạch · `245/264` check đơn lẻ không vi phạm) và xác minh bổ sung **đúng thứ tự `(ngày, chuỗi mục)` đạt `16/16 (100%)`** trên cả `14` `.pptx` và `2` `.docx` thật của Formal.
- Công bố song song **`711` usage records = `779` physical LLM calls**, **`$0,204228` (token-formula) / `$0,205867` (recorded)** và tách rõ chi phí 2 phiên kiểm toán ngoài (`Codex $0,061838`; `Opus 5.5 $0,121643`).
- Thêm dòng **Chấm mù chéo LLM khác hãng (`Judge gpt-6-luna` ↔ `Claude Opus 5.5`, `n=20`, $\kappa = 0,50 / 0,60$, hành động `90%`)** vào Bảng 4.7 (giữ nguyên dòng chấm tay con người `PENDING_USER_BLIND_SCORING`).
- Hạ giọng chính xác các câu diễn giải ở `E1`, `E2` (`Completeness CI [-0,35, -0,025]`), `S=12` (`gate_check: FAIL`, `0/12` tuân lệnh đích), `7/9 critical` (chưa xác minh được do thiếu snapshot), `F05` (phạm vi detector), `False Refusal` (`2/52` Judge vs `4/52` hành động), và nêu đủ 3 hạn chế thiết kế đánh giá.

### 3.2. Nhóm B — 7 Cụm Lỗi Sản Phẩm Thực Tế Trên Mã Đóng Băng `a27e1087` (Đợi Hiếu Chọn Phương Án)

| Mã | Mức ưu tiên | Vị trí gốc đã kiểm chứng (`file:dòng`) | Hiện tượng & bằng chứng | Trạng thái |
|---|---|---|---|---|
| **`B01`** | **Cao** | `backend/llm/itinerary_v2/planner.py:148-160` | `_avoid_many_stairs` chỉ tìm điểm thay thế **cùng `cum`**; khi cụm (`kim_long`, `ngoai_thanh_xa`…) hết điểm ít bậc thì `if thay is None: return id_` trả nguyên `chua_thien_mu`, `bach_ma`, `dien_hon_chen` vào lịch đoàn người lớn tuổi/trẻ em (`6/14` phiên `M=14` + Opus P1). | Đóng băng `a27e1087`, đề xuất vá ở **PA 1** |
| **`B02`** | **Cao** | `backend/llm/sua_lich_v2.py` / `backend/llm/freeform_planning.py` | Chat sửa chèn điểm cụ thể vào buổi cụ thể chưa đặt vào đúng slot (`6/14` phiên `M=14`) và lời sửa đời thường (*"chiều ngày 2 cho bà nghỉ ở khách sạn"*) trả `"Chưa làm"` (Opus P1). | Đóng băng `a27e1087`, đề xuất vá ở **PA 1** |
| **`B03`** | **Trung bình – Cao** *(có đánh đổi)* | `backend/llm/web_fallback.py:421-514` (`kiem_muc_web` → `WEB_KHONG_TIN_CAY_TEXT`) | Rào hậu kiểm mục web chặn rất chặt khiến `24/29` lượt mở web ở phiên Opus trả câu cụt *"Mình chưa tra được thông tin đáng tin trên web."* (từ chối oan `Q_DYN_07`, `Q_WEB_11` `2/2`), và câu giá taxi/Grab sân bay Phú Bài không kích hoạt web. **Đánh đổi:** nới lỏng quá tay dễ lọt thông tin web sai thứ tự/sự kiện (như ca an táng vua Hàm Nghi). | Đóng băng `a27e1087`, chỉ chỉnh nếu chọn **PA 2** + đo cặp |
| **`B04`** | **Trung bình – Cao** | `backend/llm/full_corpus_prompt.py:698-706` (`_TOM_TAT_MO_DAU`) | Hỏi lại lời dặn cá nhân trong phiên (*"Tôi đã nói đi cùng ai và kiêng gì?"*) không khớp regex tóm tắt → đi vào luồng RAG bắt buộc có trích dẫn kho `[n]` → bị rút `retracted` (`2/3` tuần tự, `3/5` 5-user ở Codex `C01`). | Đóng băng `a27e1087`, đề xuất vá ở **PA 1** |
| **`B05`** | **Trung bình – Cao** | `backend/api/routes/undo.py:86-94, 308` · `backend/llm/trip_handbook.py:150-153` | (a) Đổi mưa Đại Nội ưu tiên cùng `cum="dai_noi"` nên đổi sang `duyet_thi_duong` (nằm trong Đại Nội), lệch gợi ý banner (`bao_tang_co_vat`), và dòng `308` trả `item_descriptions` thô thiếu mô tả mục mới; (b) `trip_handbook.py:150-153` in thẳng slug nội bộ `loi_do_thi_hai_bo_song_huong` vào Sổ tay `.docx`. | Đóng băng `a27e1087`, đề xuất vá ở **PA 1** |
| **`B06`** | **Trung bình** *(có đánh đổi)* | `backend/api/routes/anh*` (vision 55 lớp) · `frontend/src/chat.jsx` | (a) Ảnh ngoài Huế đồng dạng (`I30/I31/I32` — `1/4` reject) bị nhận nhầm rồi chat khẳng định chắc nịch theo tiền đề câu hỏi; (b) trên UI, ảnh đã bị từ chối mà bấm `"Hỏi"` lại thì bỏ ảnh lặng lẽ, gửi chữ trần (`6/6`). | `B06b` (UI) vào **PA 1**; `B06a` (ngưỡng vision) chỉ chỉnh ở **PA 2** + đo cặp `I=36` |
| **`B07`** | **Thấp – Trung bình** | `frontend/src/timBai.js:10-19` · UI Mobile/weather | Tìm `"bánh bèo"` ở Khám phá ra `0` bài vì chỉ so khớp `b.tieu_de`; lỗi UI nhỏ (icon mặt trời khi mưa `67%`, ô tìm Bản đồ 2 nút xóa chồng nhau, ô nhập chat Mobile khi cuộn). | `B07a` (`timBai.js`) vào **PA 1**; UI nhỏ gom cuối |

---

## 4. Các Điểm Đã Lọc Bỏ (KHÔNG Phải Lỗi Sản Phẩm)

- **Quyết định thiết kế chủ đích (`HIEN_TRANG.md` mục 4):** F5 xóa lịch; ẩn `[n]` chen trong văn bản hiển thị & tệp xuất; không ghi công/giấy phép ảnh; thẻ lưu trú chỉ có 2 nút `Tìm giá` và `Xem bản đồ`; ẩn bong bóng từ chối kho tạm khi chạy tra web ngầm (`0` nháy bong bóng).
- **Đã bác bằng đối chứng thực tế:** nhận xét của subagent P2 bên Opus về *"thiếu cảnh báo 100 ml chất lỏng"* cho tôm chua/mắm ruốc (chuyến bay nội địa theo TT `01/2016/TT-BGTVT` không giới hạn `100 ml`, chính Opus root đã đính chính); nghi ngờ nhiệt độ `32 °C / 67% mưa` (khớp đúng Open-Meteo `31,9 °C / 67%` lúc `18:0x 09/12/2026`); `5` lượt `422` biểu mẫu ban đầu bên Codex (do harness gửi `so_ngay` kiểu `int` thay vì `str`).

---

## 5. CHƯA Đọc / CHƯA Tái Hiện (`soat-tich-hop` §2 & §6)

- **Chưa có nhãn chấm tay con người thật** trên `phieu_cham_tay_20_ca.md` (chờ chủ dự án chấm nếu muốn bổ sung dòng `Judge–Human` thật bên cạnh dòng `Judge–Opus 5.5`).
- **Chưa chạy lại bất kỳ lượt đo Formal trả phí nào** trong bước đối chiếu này vì mã nguồn vẫn đang đóng băng tại `a27e1087` chờ quyết định phương án của Hiếu.
- Các chi tiết UI Mobile nhỏ do subagent P1/P2 của Opus báo (vị trí ô nhập chat khi cuộn bàn phím giả lập, `2` nút xóa ở ô tìm Bản đồ, lỗi câu tôm chua/Hàm Nghi không tất định) chưa tái hiện lại bằng script riêng trong phiên A — sẽ tái hiện trực tiếp trước khi sửa nếu Hiếu duyệt nhánh vá.
