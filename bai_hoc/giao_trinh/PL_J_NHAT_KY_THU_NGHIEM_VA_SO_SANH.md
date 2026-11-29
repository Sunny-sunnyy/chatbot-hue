# Phụ lục J — Nhật ký thử nghiệm, thông số và so sánh theo từng giai đoạn phát triển

*Cập nhật 22:42, ngày 28/11/2026 · tổng hợp theo dòng thời gian toàn bộ các đợt thử nghiệm, thông số cấu hình, bảng đối chứng giữ / bỏ từ Phase 1 đến Đợt 7 (`28/11/2026`) và phần nghiên cứu `0 USD` chuẩn bị Đợt 8 · hệ thống hiện tại: **`72` tính năng mở, `9` tắt**, kho 269 bài / **9.540 đoạn**, bảng điểm bản 16, `gpt-6-luna` · nguyên tắc ghi số: chỉ ghi chi phí OpenAI đo được trên hệ thống thật, tuyệt đối không ghi bất kỳ con số chi phí Bedrock/AWS nào.*

**Cách dùng trang này.** Nếu [Phụ lục C](PL_C_SO_PHEP_SO.md) liệt kê từng phép so lẻ theo chặng kỹ thuật và [Phụ lục F](PL_F_CON_SO_CHINH.md) giữ các con số rời theo từng mảng, thì Phụ lục J sắp mọi kết quả theo **trình tự thời gian của các đợt phát triển** để nhìn rõ ba việc: hệ thống đổi thông số nào qua từng nấc, vì sao các phương án không qua ngưỡng bị loại bỏ, và tổng chi phí – chất lượng tiến triển ra sao. Mọi kết luận giữ hay bỏ đều bám theo điều kiện ghi trước khi chạy (bài 20).

---

## Phần 1 — Bức tranh tiến hoá theo từng giai đoạn (Phase 1 → Đợt 7)

| Giai đoạn / Ngày / Mốc code | Tính năng & cấu hình chính | Bộ đánh giá & cỡ mẫu | Chỉ số chất lượng chính | Tốc độ & Chi phí OpenAI | Kết luận chính |
|---|---|---|---|---|---|
| **Phase 1–7** *(01–12/11/2026)* — Dựng nền RAG & chuẩn hoá bộ đo | Kho `263` bài, tìm ghép `dense_bm25_rrf` (`30` ứng viên → giữ `10` đoạn, `e5-small-384`), xếp loại 4 tuyến `ROUTER`, `tra_web` một lần khi từ chối, tách câu hỏi ngày do code tính (`ngay_lich`) | `176` câu mẫu (`120` dev / `56` test; `158` trong kho + `18` ngoài kho) + `32` câu an toàn; chạy trên `gpt-6-luna` | Mở `10` đoạn: đủ ý **`+0,26`**, từ chối nhầm `13 → 7/88`; tính ngày: giảm `9` ca từ chối nhầm (`0` sai ngày); mở tự tìm kho: đủ ý **`+1,17`**, từ chối nhầm `12 → 4–6/158`; kiểm nguồn `[n]` & `[Nguồn n]`: lỗi `69 → 14 / 1.600` lượt (`0/489`) | Xếp loại song song nhanh hơn **`1,37s`**; chi phí phát triển giai đoạn dựng nền tính riêng từng thí nghiệm | Khép khung nền RAG kiểm nguồn + bộ thước `176` câu chia `dev/test` (bài 10–19, 24) |
| **Phase 8–10** *(14–19/11/2026)* — Trợ lý, lịch trình & nhận ảnh | Mở `thoi_tiet`, `bao_lu_cong_cu`, `khoang_cach` (`40` điểm / `1.560` cặp), `len_ke_hoach_v2` (41 điểm), `sua_lich_v2`, `anh.bat` (`42` tên), `lich_vao_hoi_thuong`, `xuat_pptx` | Lên lịch `F-a 12/12`; sửa lịch `10` chuỗi; hỏi bằng ảnh `66` lượt; `gpt-6-luna` | Sửa lịch `9/10` chuỗi (`0` sửa sai); hỏi ngày/tiết `27/28`; hỏi tiếp lịch `0/57` bị rút; ảnh sai nơi `6/66` (`14/66` nếu trả thẳng) | Sửa lịch `p50/p95 = 2,65s / 4,01s`; giữ tìm kiếm & lịch chạy bằng code xác định `0` đồng | Chốt tách "code tính – model diễn đạt" cho lịch trình và bảng 40 điểm (bài 24–31) |
| **Phase 11–12 & đợt thử tạm Claude** *(21–25/11/2026)* — Mở rộng công cụ, giao diện mới & sổ tay | Chuyển tạm sang `bedrock` (`Claude Sonnet 5.5`), mở `gan_diem`, `gan_diem_gio`, `liet_ke_bai`, `su_kien_theo_ngay`, `sua_lich_hoi_truoc`, `toi_nhe`, `toi_goi_ten`, giao diện "Dòng sông dẫn đường", `so_tay`, `ho_so_chu_de`; kho `269` bài / `9.536` đoạn; `59 → 63` mở | 12 vai mô phỏng (`21–22/11`), `10` bước demo, `761` ảnh giao diện, lưới `108` lịch (`6.209` ca hoàn tác `0` lỗi), `73` ảnh 55 tên | `12` vai: `7 · 7 · 8 / 12` (21/11) và `8 / 12` (22/11); `0/93` lỗi nguồn; hỏi lại sửa lịch: `5.572/5.572` ca thiếu ngày/buổi hỏi trước; 20 chủ đề phủ `220/269` bài | Demo `0,2s` khung / `9,3s` mô tả; tin dài ~`13s` trung vị; *không ghi chi phí Bedrock/AWS theo quy định dự án* | Hoàn thiện toàn bộ tính năng người dùng cuối & cơ chế hỏi trước mức 1 (bài 5, 21, 31, 43, 44) |
| **Mốc trả về `gpt-6-luna` & bộ câu kín** *(chiều–tối 25/11, `ea96e47c`)* | Trả mặc định về `openai` (`gpt-6-luna`), gỡ sạch nút `vi_sao`: **`62` mở / `6` tắt**, `anh.danh_sach` `55` tên, `sua_lich_hoan_tac` mở | Đo bù `41` câu khó (`18:10`, trước đoạn dặn tỉnh khác), **4 bộ câu kín** + kiểm mù `14/14` đồng thuận, `17` lượt trình duyệt hoàn tác | `37/41` câu khó (mốc cũ `20–21`); bộ câu kín: **`7/7`** ngày mới (mốc RAG `5/7`), **`27/28`** đối chứng, **`8/8`** xã giao, **`4/4`** nhớ tên, thắng `2–3/5` cặp hỏi tiếp; lộ `5` mã trượt sàn, `L kín = NOT RUN` | Tổng phí OpenAI bộ câu kín 25/11: **`$0,0665833`** (hoàn tác trên trình duyệt `+$0,008213`) | Xác nhận `gpt-6-luna` giữ vững chất lượng bản deploy & đóng mốc bộ câu kín (bài 32, 33) |
| **Đợt 1** *(sáng 27/11/2026)* — Ổn định bộ công cụ & đóng gói | **`66` mở / `7` tắt**, kho `9.540` đoạn, Khám phá `269/269`, Docker rút còn `3,49 GB`, `RLock` + `to_thread`, bật `chong_lap_cong_cu` + `cuu_max_turns`, giữ tắt `siet_tro_chuyen` | `smoke_eval` `14/14`; nhóm `1A` (`n=14`), `1B` (`siet_tro_chuyen`), `1C` trên `gpt-6-luna` | `cuu_max_turns` hạ chạm trần **`1/14 → 0/14`**; giữ tắt `siet_tro_chuyen` vì đội phí **`+8,5%`** không cải thiện | `1A` hạ `p95` **`14,5s → 12,0s`**; wall thời gian đóng gói giảm `-38%` tới `-45,5%` | Không làm mất câu trả lời khi chạm trần nếu đã có tài liệu trong lượt (bài 21, 36) |
| **Đợt 2 & Nấc 2B** *(trưa 27/11/2026)* — Mưa/nắng, so sánh & cổng linh hoạt | Bật `goi_y_mua_nang`, `so_sanh_diem_den`, chuyển `cong_cong_cu: linh_hoat` (đưa đủ công cụ, cố định danh sách & tiền tố cache) | Mưa/nắng `n=16`, so sánh `n=14`, Nấc 2B `n=20` (`gpt-6-luna`) | Mưa/nắng **`1/8 → 5/8`** (`0/4` bão/lũ, `0/4` OOS); so sánh **`1/8 → 6/8`**; Nấc 2B lách từ khoá **`0/10 → 9/10`** | Mưa/nắng **`-40,5%`** USD (`p95 24,4 → 12,4s`); so sánh **`-37,3%`** USD (`22,2 → 13,2s`); Nấc 2B cache **`46,5% → 76,9%`**, **`-15,23%`** USD | Lật cơ chế bật công cụ từ "chặn từ khoá" sang "để model tự chọn trên tiền tố ổn định" (bài 21, 24) |
| **Đợt 3A** *(chiều 27/11/2026)* — Thử cổng từ chối ảnh | Thử `confidence_gate` cho nhận diện ảnh trên `gpt-5-nano`; quyết giữ `anh.che_do_tu_choi: mac_dinh` | `n=76` (`55` Huế + `18` ngoài Huế + `3` bẫy), `gpt-5-nano` | Hạ nhận nhầm ngoài Huế `-50%`, nhưng rơi mất **`-17`** ảnh Huế đúng đầu tiên (`49/55 → 32/55`) | *(tổng OpenAI Đợt 1–3A + nền trước Đợt 4A nằm trong mức tích luỹ `~0,82 USD`)* | Thà giữ độ phủ ảnh đúng của Huế, chưa bật cổng siết làm rơi ảnh thật (bài 26) |
| **Đợt 4A** *(tối 27/11/2026, `cd217536` / `f245963c` / `442055ba`)* — Đánh giá 3 tầng & tinh chỉnh | **`68` mở / `8` tắt**: dựng `faithfulness_eval` + `ToolCallAccuracy` `0đ`, bật `canh_bao_vong_con_lai` + `toi_uu_dot2_va_viet_lai`, giữ tắt `kiem_du_bang_chung` | Thẩm định bộ chấm `15/15` + mốc `20` câu; `V1` (`n=18`), `V2` (`n=38`), `V3` (`n=36`); `gpt-6-luna` | `V1`: cứu trần **`2 → 0`**, gọi thừa `6 → 3`, cache `91,00% → 94,58%`; `V2`: mưa/nắng **`4/8 → 8/8`**, so sánh **`5/8 → 7/8`**; `V3`: `+0/18` bịa mới ⇒ giữ tắt | `V1` **`-6,84%`**, `V2` **`-10,02%`**, `V3` **`+10,7%`** (bỏ); tổng Đợt 4A: **`$0,265824`** *(tích luỹ từ đầu ~`$1,35`)* | Có thước đo bám nguồn từng mệnh đề; vá xong lỗi mưa/nắng và lộ ca `vl_01` *"qua đêm"* (bài 19, 21, 24) |
| **Đợt 5A** *(sáng 28/11/2026, `f3501e52`)* — Tách 3 vai xuất lịch & PowerPoint AI | **`70` mở / `8` tắt**: bật `xuat_nang_cao` (`.ics` v2 + 3 sàn OTA + mẫu hỏi phòng), `slide_designer` + `slide_designer_cfg` (`use_llm: false` ở deploy), `68 passed` | `.ics` `n=20`; OTA `n=15+12`; PPTX `n=24` + A/A `n=10` trên `gpt-6-luna` | `.ics` **`95,81% → 100%`** (`191/191`); OTA **`1/3 → 3/3`** sàn (`12/12` rào allowlist); PPTX code **`0% → 100%`** sạch tràn; AI `6,23` bố cục (`23/24` AI + `1` timeout `20s`) | Code v2 `p50/p95 = 0,211s / 0,358s` (`$0`); AI `17,24s / 28,68s`; tổng Đợt 5A: **`$0,120794`** *(tích luỹ ~`$1,47`)* | Khắc phục hoàn toàn lỗi vỡ bố cục PowerPoint, tách hẳn phần định dạng khỏi LLM (bài 30, 36) |
| **Đợt 6** *(trưa–chiều 28/11/2026, `76f65ff3`)* — Đo trọn 176 câu, lưu trú & 3 `KEEP_BASE` | **`71` mở / `9` tắt**: mở `goi_y_luu_tru`, giữ tắt `tinh_ve_tham_quan`, vá `vl_01`, tách 2 nút PPTX Nhanh/AI, thanh tiến độ công cụ; `595` ca + `31 + 8` vá | Trọn **`176` câu mẫu** (`$0,153266`); `goi_y_luu_tru` `n=16`; `tinh_ve` `n=20`; `doi_chieu_mau` `n=76`; `dense_only` `158+33`; Playwright 2 khổ | `golden_176`: **`156/158` (`98,73%`)**, **`18/18`** OOS, bám nguồn **`89,99%`** (chặt **`80,13%`**); `goi_y_luu_tru` **`0/10 → 9/10`** (`F1=0,875`), `vl_01` **`0`** nhầm; bỏ `dense_only` (`90,45%` vs `92,04%`), `tinh_ve` (`F1=0,500`), `doi_chieu_mau` (`49→45/55`) | Đợt 6 **`$0,346181`** (`247` lượt đo; tích luỹ tới Đợt 6 **`~$1,82 USD`**) | Đo đủ toàn bộ 176 câu với chuẩn ngữ nghĩa; đóng hẳn Đợt 5B & Cloud Vision API (bài 13, 19, 24, 26) |
| **Đợt 7 — Nhịp 1** *(28/11/2026, `1e79ea0a`)* — Vá cứng 5 lỗi an toàn + 9 lỗi dữ liệu/giao diện | **`71` mở / `9` tắt** (không đổi công tắc): sửa `P0–P18` (trừ `P5`), nhận *"sạt"* đường/đèo vẫn chặn *"qua đêm"*, khoá ngược lưu trú & mưa/nắng khi bão/lũ, ngưỡng mưa `>=100mm`, giữ `112` khi hoàn tác, thẻ lưu trú JSON, tách `UID` `.ics`, tách đệm PPTX, nối bảng SSE | `65` ca duyệt lại v2 + `15` ca chuyên biệt (`test_dot7_cum1.py`) + Playwright `1536×695` | `65/65` + `15/15` + Playwright `0` lỗi; khoá sạch mọi lỗ hổng rò cảnh báo an toàn, bịa giá lưu trú, trộn cache PPTX fallback & đè lịch `.ics` | **`$0`** (không gọi LLM trong nhịp vá cơ chế/giao diện) | Dọn sạch 14 lỗi vận hành & an toàn cốt lõi trước khi tối ưu prompt ở Nhịp 2 (bài 21, 24, 30, 31) |
| **Đợt 7 — Nhịp 2** *(28/11/2026, `314d3533`)* — Chuẩn `GPT-6` trên toàn hệ thống | **`72` mở / `9` tắt** (bật `kiem_trich_dan_cau: true`): lời dặn kho chuẩn `GPT-6` + kiểm trích dẫn cấp câu (`H2.1a+b`), sửa lịch `low` (`H2.2a`), Slide AI `low`/`30s` + tách tin sửa (`H2.3b`), ảnh `A0` + dựng sẵn `B` (`doi_chieu_canh_tranh`) | `dev=120`, `safety_32`, `test=56`, `hard_dev=57`; sửa lịch `20` dev + `14` test; Slide AI `10` mẫu; ảnh `n=76` (`55+18+3`); máy kiểm `200` offline + `308` Qdrant + `5/5` ranh giới | Kho `test=56`: bám nguồn chặt **`72,0% → 83,3%`** (`23 → 12` bịa, `10 → 0` thiếu `[n]`, OOS **`6/6`**); sửa lịch **`20/20`** & **`14/14`** (`0` sửa nhầm); Slide AI lần 1 **`2/10 → 4/10`**, cache **`96–98%`**, **`10/10`** AI sạch; ảnh `A0` **`50/55`** (`16/16` biển tên, `7/18` FP), `B` dựng sẵn **`3/18`** | Kho `p50` **`3,63 → 3,47s`** (`$0,0536 → $0,0521`); Slide AI `p50` **`16,00s`**; ảnh `p50` **`2,17s`** (`B +1,16s`); tổng Nhịp 2: **`$0,996905`** (`$0,258459` 2A + `$0,738446` 2B) | Tổng OpenAI tích luỹ tới hết Đợt 7 **`~$2,82 USD`**; giữ `5` hướng thắng vượt nhiễu, bỏ `6` nhánh không hiệu quả |

---

## Phần 2 — Hồ sơ chi tiết từng đợt thử nghiệm (`Đợt 1 → Đợt 7`)

### 1. Đợt 1 (`27/11/2026`) — Chặn lặp công cụ, cứu chạm trần & giữ gọn hội thoại

- **Mục tiêu & cấu hình nền:** Chạy trên `gpt-6-luna` với kho `9.540` đoạn. Khoá cứng chống lặp cùng cặp công cụ + tham số (`chong_lap_cong_cu`), cứu lượt chạm trần vòng khi `trace.documents` đã có tài liệu (`cuu_max_turns`), và thử siết độ dài hội thoại (`siet_tro_chuyen`).
- **Bảng đối chứng:**

| Nhánh thử | Cấu hình & bộ mẫu | Kết quả so với nền | Kết luận & lý do |
|---|---|---|---|
| `1A` — Chống lặp & cứu chạm trần (`chong_lap_cong_cu`, `cuu_max_turns`) | `n=14` câu nhiều vòng trên `gpt-6-luna` | Chạm trần mất câu trả lời: **`1/14 → 0/14`**; độ trễ `p95`: **`14,5s → 12,0s`** | **Giữ & bật.** Không đánh mất câu trả lời khi model đã lấy đủ tài liệu mà chỉ thiếu vòng tổng hợp cuối |
| `1B` — Siết độ dài hội thoại (`siet_tro_chuyen`) | Bộ hội thoại kiểm thử trên `gpt-6-luna` | Chi phí API tăng **`+8,5%`** USD, chất lượng câu trả lời không đổi | **Bỏ (giữ tắt).** Tăng chi phí mà không giải quyết lỗi cụ thể |

### 2. Đợt 2 & Nấc 2B (`27/11/2026`) — Công cụ cấu trúc & cổng công cụ linh hoạt

- **Mục tiêu & cơ chế kỹ thuật:** Mở hai công cụ tra bảng xác định cho nhóm câu hỏi hay trượt (`goi_y_mua_nang`, `so_sanh_diem_den`), đồng thời ở Nấc 2B xử lý triệt để hai nút thắt: (1) cổng từ khoá cũ chặn nhầm các câu hỏi lách từ khoá; (2) chèn động danh sách công cụ qua từng vòng làm vỡ **ngưỡng `1.024` token tiền tố tĩnh** của OpenAI prompt cache.
- **Bảng đối chứng:**

| Thí nghiệm | Cấu hình & bộ mẫu | Kết quả nền → biến thể | Kết luận & lý do |
|---|---|---|---|
| `goi_y_mua_nang: true` | `n=16` (`8` câu mưa/nắng + `4` bão/lũ + `4` OOS), `gpt-6-luna` | Đúng: **`1/8 → 5/8`** · `0/4` bão/lũ · `0/4` OOS · **`-40,5%`** USD · `p95` **`24,4 → 12,4s`** | **Giữ & bật.** Giảm vòng tìm kho lòng vòng, chặn sạch bão/lũ nhờ bảng cấu trúc |
| `so_sanh_diem_den: true` | `n=14` (`8` so sánh + `3` hụt văn hoá + `3` OOS), `gpt-6-luna` | Đúng: **`1/8 → 6/8`** · `0/3` hụt · `0/3` OOS · **`-37,3%`** USD · `p95` **`22,2 → 13,2s`** | **Giữ & bật.** Đưa thẳng thuộc tính đối chiếu từ `diem_v16` thay vì gom mảnh rời |
| Nấc 2B (`cong_cong_cu: linh_hoat`) | `n=20` (`10` lách từ khoá + `10` thường), cố định danh sách công cụ & `prompt_cache_key` | Lách từ khoá: **`0/10 → 9/10`** · `cached_tokens`: **`46,5% → 76,9%`** · chi phí: **`-15,23%`** USD | **Giữ & bật.** Cố định tiền tố giúp OpenAI khớp cache liên tục giữa các vòng |

### 3. Đợt 3A (`27/11/2026`) — Cổng từ chối nhận diện ảnh

- **Thí nghiệm:** Bật `confidence_gate` trên `n=76` ảnh (`55` Huế + `18` ngoài Huế + `3` bẫy) bằng `gpt-5-nano`.
- **Kết quả:** Hạ nhận nhầm ảnh ngoài Huế **`-50%`**, nhưng làm ảnh Huế đúng ở vị trí đầu tiên tụt mạnh **`-17` ảnh (`49/55 → 32/55`)**.
- **Kết luận:** **Bỏ**, giữ nguyên `anh.che_do_tu_choi: mac_dinh` để bảo toàn độ phủ ảnh chụp tại Huế.

### 4. Đợt 4A (`27/11/2026`, tổng chi phí `$0,265824`) — Đánh giá 3 tầng & tối ưu vòng lặp

- **Xây dựng bộ chấm 3 tầng (`faithfulness_eval` + `ToolCallAccuracy` `0đ`):** Tầng ngữ nghĩa từng mệnh đề đạt đồng thuận **`15/15` (`100%`)** với kiểm tra tay và lập mốc **`88,33%`** trên `20` câu nền; tầng gọi công cụ ngoại tuyến (`0 đồng`) đạt **`19/20` (`95%`)** khi chuẩn hoá trước mô hình ra lệnh.
- **Bảng đối chứng `V1`, `V2`, `V3` (`gpt-6-luna`):**

| Biến thể | Bộ mẫu & mục đích | Kết quả so với nền | Kết luận & lý do |
|---|---|---|---|
| `V1` (`canh_bao_vong_con_lai: true`) | `n=18`: nhắc nhẹ khi còn `<= 2` vòng & giữ nguyên bộ công cụ giữa các vòng | Cứu chạm trần **`2 → 0`**, gọi thừa **`6 → 3` (`-50%`)**, cache bước `>=2` **`91,00% → 94,58%`**, `ToolCallAccuracy` F1 `0,831 → 0,849`, **`-6,84%`** USD | **Giữ & bật.** Giảm rõ gọi thừa mà vẫn giữ cache liên vòng cao |
| `V2` (`toi_uu_dot2_va_viet_lai: true`) | `n=38`: khử lặp bảng 47 địa điểm ở công cụ mưa/nắng + ví dụ gọi mẫu ngắn + chẩn đoán lỗi viết lại | Mưa/nắng **`4/8 → 8/8`** (`-4,3%` USD), so sánh **`5/8 → 7/8`** (F1 `0,500 → 0,875`, `-16,4%` USD), viết lại `-10,4%` USD (`3 → 2`), tổng **`-10,02%`** USD | **Giữ & bật.** Giải quyết dứt điểm hai nhóm công cụ tính còn sót từ Đợt 2 |
| `V3` (`kiem_du_bang_chung: true`) | `n=36`: nhắc rà đủ dữ kiện trước khi viết câu hỏi chi tiết hẹp | Bản nền đã tránh bịa `18/18` (`13` từ chối + `5` nêu phần thiếu); bật thêm **`+0/18`**, đội chi phí **`+10,7%`**, cache giảm `-6,6` điểm %, `1` ca hỗn hợp bỏ sót khoảng cách | **Bỏ (giữ tắt).** Không thêm lợi ích chống bịa mà làm đắt và tụt cache |

### 5. Đợt 5A (`28/11/2026`, tổng chi phí `$0,120794`) — Chuẩn hoá xuất lịch & Slide Designer AI

- **Kiến trúc kỹ thuật:** Tách hẳn làm ba vai qua `CanonicalItinerary` (`hanh_trinh_chuan.py`): (1) `.ics` dựng bằng code xác định ở máy chủ kèm `VTIMEZONE Asia/Ho_Chi_Minh`, kiểm điều kiện thiếu ngày đi; (2) 3 sàn đặt phòng (`Booking`, `Agoda`, `Traveloka`) có allowlist tên miền hai chiều và nút *"Chép mẫu hỏi phòng"* 6 trường (`0 đồng`); (3) PowerPoint v2 tách bố cục (9 kiểu, 3 bảng màu, chống tràn 3 tầng, cắt ảnh trung tâm không méo) và `Slide Designer Agent` (`gpt-6-luna`, lúc này thử `timeout 20s`; bản deploy ép `use_llm: false`).
- **Số liệu đo cặp & A/A:**
  - `.ics` (`n=20`): bao phủ mục lịch **`95,81% → 100%`** (`191/191`), `VTIMEZONE` **`18/18`**, check-in/out **`17/17`**, `UID` **`5/5`**.
  - Đặt phòng (`n=15+12`): sàn hoạt động **`1/3 → 3/3`**, **`15/15`** lịch đủ tham số & mẫu 6 trường, **`12/12`** chặn rào allowlist.
  - PowerPoint (`n=24` + A/A `n=10`): bản v1 `0%` sạch tràn (`277` tràn, `102` cụt) → bản code v2 **`100%` sạch tràn**, `5,95` bố cục TB, `100%` trang chỗ ở, `0%` méo ảnh `>5%`, `p50/p95 = 0,211s / 0,358s` (`$0`); bản AI **`100%` sạch tràn**, `6,23` bố cục, `23/24` AI + `1` timeout fallback ở `20s`, `p50/p95 = 17,239s / 28,676s` (`$0,120794` tổng 2 vòng + A/A; vòng 2 `$0,039778`).
- **Kết luận:** **Giữ & gộp `f3501e52`** (`68 passed`), giao diện tách 2 nút Nhanh/AI ở bản demo và tự ẩn nút AI ở bản deploy.

### 6. Đợt 6 (`28/11/2026`, tổng chi phí `$0,346181` / `247` lượt đo) — Đo trọn 176 câu mẫu & ba lần `KEEP_BASE`

- **Những phần được giữ & mở (`76f65ff3`, `595` ca kiểm tự động + `31 + 8` ca vá hẹp + Playwright `0` lỗi):**
  - **Đo trọn 176 câu mẫu (`$0,153266`):** **`156/158` (`98,73%`)** câu trong kho trả lời đúng, **`18/18`** ngoài phạm vi từ chối sạch, `0` lỗi hệ thống; bám nguồn ngữ nghĩa trung bình **`89,99%`** (mức chặt `125/156 = 80,13%`); lộ rõ 9 ca cần xử lý ở Đợt 7–8 (`2` từ chối nhầm `case 87, 126`, `5` lệch chỉ số `[n]`, `2` tự suy diễn).
  - **`goi_y_luu_tru: true` (`n=16` vòng 2, `$0,020881`):** câu dương **`0/10 → 9/10`** (còn `1` ca `lt_03` trả từ kho), đối chứng **`6/6`**, `ToolCallAccuracy F1 = 0,875 >= 0,85`, `0` vi phạm bão/lũ, `0` bịa giá phòng, `cached_tokens_ratio = 76,98%`.
  - **Vá `vl_01` (`$0,002982`):** câu 4 vế *"phí gửi xe qua đêm"* đạt **`0` lần** gọi nhầm `thoi_tiet(bao_lu)`.
- **Ba phương án thử rồi bỏ (`KEEP_BASE`):**

| Phương án bỏ | Bộ mẫu & số đo so với bản nền | Vì sao bỏ |
|---|---|---|
| `dense_only` (bỏ BM25) | `158` câu + `33` ca trượt (`0 USD`): **`90,45%`** vs **`92,04%`** RRF (`+3` lên / `-8` tụt; cứu `0/2` ca từ chối nhầm `87, 126`) | Giảm chất lượng tìm tổng thể và không cứu được câu trượt mục tiêu |
| `tinh_ve_va_gio_tham_quan` | `n=20` (`$0,035469`): bản tắt đã đạt **`14/14`** dương & `5/6` đối chứng; bật đạt `14/14` (`+0`), `F1 = 0,500 < 0,85`, đắt **`+7,8%`** | Tìm kho bảng giá vé đã đủ chuẩn, thêm công cụ vừa thừa vừa giảm F1 gọi đúng |
| `doi_chieu_mau` (nhận ảnh) | `n=76`: giảm nhận nhầm ngoài Huế **`11/18 → 5/18` (`-54,5%`)**, nhưng tụt ảnh Huế đúng **`49/55 → 45/55`**, `p50` chậm hơn gấp đôi **`2,61 → 5,58s`**, vẫn lọt **`1/3`** bẫy chữ dán (`bay_02`) | Phá sàn ảnh Huế đúng và làm người dùng chờ gấp đôi |

### 7. Đợt 7 — Nhịp 1 (`28/11/2026`, `1e79ea0a`, chi phí `$0`) — Vá cứng 5 lỗi an toàn + 9 lỗi dữ liệu/giao diện

- **Phạm vi & lý do `0 USD`:** Toàn bộ Nhịp 1 xử lý lỗi logic xác định ở backend/frontend (`P0–P18` trừ `P5` — riêng `P5` dời sang Nhịp 2 Mũi 2.3 `H2.3b`), xác minh bằng **`65`** ca duyệt lại v2, **`15`** ca chuyên biệt mới (`test_dot7_cum1.py`) và Playwright `1536×695` `0` lỗi:
  - **5 vá an toàn (`P0`, bão/lũ, ngưỡng mưa, hoàn tác `112`, Hồ sơ nhiều bài):** (1) `P0`: nhận diện câu *"sạt"* đường/đèo mà vẫn chặn câu *"phí gửi xe qua đêm"* bằng danh sách từ khoá giữ gọn phạm vi gửi xe; (2) Khoá ngược gợi ý lưu trú & gợi ý mưa/nắng nhất quán trong lượt bão/lũ ngay cả khi đảo thứ tự gọi công cụ hoặc chạy lại; (3) Luôn kiểm ngưỡng mưa cực đoan `>= 100mm` cả khi người dùng không nêu ngày cụ thể; (4) Hoàn tác sửa lịch (`P8`) giữ nguyên cảnh báo 112 ở giao diện, PPTX và Sổ tay; (5) Hồ sơ theo chủ đề giữ đủ cảnh báo an toàn ngay cả khi một ý trích từ nhiều bài kho khác nhau.
  - **9 vá dữ liệu & giao diện:** (1) `goi_y_luu_tru` trả JSON có cấu trúc riêng (`P1` + `P3+P4+P11`) để giao diện dựng thẻ + 3 nút `Booking / Agoda / Traveloka`, báo rõ khi phải nới hạng sao, chặn nhớ lượt lưu trú qua bộ đệm và hậu kiểm chặn bịa giá phòng; (2) Slide AI hậu kiểm đủ `overview_summaries` & `day_number` (`P9` + `P13+P14`); (3) Tách mã lịch vào `UID` tệp `.ics` tránh đè lịch khi xuất nhiều phương án (`P10`); (4) Tách bộ đệm tải PPTX nhanh và bản AI, không ghi bản rơi code fallback vào đệm AI; (5) Phân biệt lỗi hết lượt `429` khi hỏi bằng ảnh; (6) Xoá danh sách bài tìm cũ khi bắt đầu lượt mới; (7) Vá nối dòng bị gãy bảng Markdown khi chữ chạy dần SSE.

### 8. Đợt 7 — Nhịp 2 (`28/11/2026`, `314d3533`, chi phí thật `$0,996905` = `$0,258459` 2A + `$0,738446` 2B)

- **Giai đoạn 2A (`$0,258459`):** Thử nghiệm và chốt 3 mũi không thuộc đường chat: Mũi 2.2 Sửa lịch mức 1 (`$0,014046`, `20` dev + `14` test), Mũi 2.3 Slide Designer AI (`$0,101715`, `n=10`), và Cụm 3 Nhận ảnh 0 GPU (`$0,142698`, `76` ảnh + `25` ảnh ngoài mẫu).
- **Giai đoạn 2B (`$0,738446`) & tổng kết 4 cụm thử nghiệm trên `gpt-6-luna` (giữ những nhánh thắng rõ, bỏ 6 nhánh không vượt ngưỡng):** Nhịp 2B đo riêng Mũi 2.1 Chat (`judge_calib_4` `4/4`, A/A + `H2.1a/b` trên `dev=120`, `H2.1c` trên `hard_dev=57`, `safety_32`, và xác nhận `1` lần trên `test=56`); bảng dưới tổng hợp kết quả toàn bộ cả 2A lẫn 2B:

| Cụm / Phương án | Thông số thử nghiệm | Kết quả so với nền Nhịp 1 | Giữ / Bỏ & lý do kỹ thuật |
|---|---|---|---|
| **Kho `H2.1a`** — Lời dặn chuẩn `GPT-6` + mô tả `tim_kho` | Chuẩn hoá cấu trúc lời dặn cho `gpt-6-luna` | `dev` (`120`): `cit_cau_flag 13 → 1`, OOS **`11/12 → 12/12`** (chặn được `case 160`), `strict_adj 80/104 → 87/103` (`84,5%`); `safety_32`: `0` lỗi, `cit_cau_flag 9 → 5` | **Giữ.** Loại lỗi cấu trúc lời dặn và khôi phục OOS `12/12` |
| **Kho `H2.1b`** — Bật **`kiem_trich_dan_cau: true`** | Hậu kiểm bắt buộc gắn `[n]` cho từng câu có dữ kiện | `test` (`56`): bám nguồn chặt **`72,0% → 83,3%`** (`36/50 → 40/48`; hiệu chỉnh `75,0% → 83,0%`), mệnh đề sai/bịa **`23 → 12`**, sai mã `4 → 2`, thiếu `[n]` **`10 → 0`**, OOS **`5/6 → 6/6`**, `p50` **`3,63s → 3,47s`**, phí **`$0,0536 → $0,0521`**; `dev` (`120`): **`93/107` (`86,9%`)** thô / **`92/104` (`88,5%`)** hiệu chỉnh, bịa **`14`** (thấp nhất, nền `aa1/aa2` `26/16`), `cit_cau_flag 13 → 0` (`$0,080656`); `safety_32`: `0/3` ngoài kho, `0/29` từ chối nhầm, `0` sót cảnh báo, `cit_cau_flag 9 → 0` (`$0,017128`); tỷ lệ viết lại `1–3%` với `0` rút nhầm | **Giữ & bật mặc định.** Kéo độ bám nguồn chặt tăng `+11,3` điểm % trên `test` trong khi vừa nhanh vừa rẻ hơn |
| **Kho `H2.1c`** — Thử mức suy luận `high` | `reasoning_effort: high` trên `hard_dev=57` câu khó | `strict_adj` `46/54` vs `46/53` (không tăng), vẫn còn `2` sai mã / `8` bịa; token suy luận tăng **`+58,5%`** (`5.404` vs `3.410`) và chi phí chat đội **`+46,5%`** (`$0,03553` vs `$0,02425`) | **Bỏ.** Tốn tiền và chậm hơn đáng kể mà không giải được lỗi suy diễn |
| **Sửa lịch `H2.2a`** — Lời dặn chuẩn `GPT-6` mức `low` | `reasoning_effort: low`, `20` dev + `14` test | Đạt **`20/20`** tập dev và **`14/14`** tập test (bản cũ `13/14`), **`0`** sửa nhầm câu hỏi thường | **Giữ (`314d3533`).** Độ chính xác 100 % trên cả tập dev lẫn tập kiểm độc lập |
| **Sửa lịch `H2.2b`** — Nâng lên `medium` | `reasoning_effort: medium` trên cùng bộ | Không vượt được `14/14` của `low` nhưng chậm hơn và tốn token suy luận hơn | **Bỏ.** Dư thừa khi `low` đã đạt tuyệt đối |
| **Slide AI `H2.3b`** — Nâng `low` (`30s`) + tách tin sửa | Bỏ `none` → `low`, `timeout_seconds: 30`, giữ tiền tố tĩnh `>= 1.024` token | Đạt chuẩn ngay lần đầu tăng **`2/10 → 4/10`**, vòng tự sửa ăn **`96–98%` prompt cache**, `p50 = 16,00s`, **`10/10` AI sạch** | **Giữ.** Ngưỡng `>= 1.024` token giữ cache gần như nguyên vẹn qua vòng sửa |
| **Slide AI `medium` & `H2.3a 214t`** | (i) `reasoning_effort: medium`; (ii) rút prompt xuống `214` token | `medium` chậm hơn `low`; còn `H2.3a 214t` rơi xuống dưới ngưỡng `1.024` token làm **tỷ lệ cache rớt về `0%`** | **Bỏ cả hai.** Rút prompt ngắn dưới `1.024` token phá huỷ cơ chế cache của OpenAI |
| **Ảnh `A0`** — Lời dặn chuẩn `GPT-6` | Bỏ giả định *"ảnh chụp ở Huế"*, đặt danh sách `55` tên cố định **trước** ảnh | `n=76`: nhận đúng Huế **`46–48/55 → 50/55`** (`16/16` biển tên thật), nhận nhầm ngoài Huế **`10–11/18 → 7/18`**, `p50 = 2,17s`; còn `bay_02` **`1/3`** | **Giữ làm mặc định (`mac_dinh`).** Vượt rõ bản cũ cả độ phủ Huế lẫn giảm nhầm ngoài Huế mà vẫn giữ tốc độ ~2,2s |
| **Ảnh `B` (`doi_chieu_canh_tranh`)** | Chế độ đối chiếu cạnh tranh 2 bước (dựng sẵn sau công tắc cấu hình, chưa bật mặc định) | Giữ **`50/55`** ảnh Huế đúng và hạ nhận nhầm ngoài Huế xuống **`3/18`** (`2/18` nếu trừ câu phố cổ), thêm **`+1,16s`** p50 | **Dựng sẵn, chờ chủ dự án quyết** có bật mặc định hay tinh chỉnh Bước 2 trước ở Đợt 8 |
| **Ảnh `A1` Tesseract & Bước 1 `detail="high"`** | (i) che chữ bằng Tesseract trước khi gửi ảnh; (ii) bật `detail="high"` ở Bước 1 | `A1` che sạch `17` ô chữ bẫy nhưng **`bay_02` vẫn nhầm Đại Nội** (tờ giấy che mất mặt tiền); `detail="high"` Bước 1 tăng độ trễ/chi phí mà không tăng chất lượng | **Bỏ cả hai.** Không giải được bài toán che khuất mặt tiền và tốn phí vô ích ở Bước 1 |

- **Kiểm tra máy sau gộp `314d3533`:** `200` ca ngoại tuyến + `308` ca nối Qdrant trên `10/12` file test chạm + `5/5` kiểm tra ranh giới đạt `100%` (`0` lỗi).

---

## Phần 3 — Nghiên cứu `0 USD` (`27–28/11`) & phương hướng chuẩn bị cho Đợt 8 *(CHƯA xây vào code)*

> [!NOTE]
> Toàn bộ mục dưới đây là **kết quả nghiên cứu trên tài liệu và mã nguồn hiện có (`0 USD`)**, **chưa thay đổi hành vi sản phẩm Đợt 7**. Ghi lại ở đây để nhìn liền mạch từ các giới hạn còn mở của Đợt 7 sang các mũi thử nghiệm tiếp theo nếu chủ dự án duyệt.

### 1. Vì sao `hue_rag` KHÔNG gắn `MCP Server` ngoài ở Đợt 8 / bản deploy 1 EC2

Nghiên cứu đối chiếu mã nguồn cho thấy thư viện `openai-agents 0.19.4` hỗ trợ sẵn `MCPServerStdio` / `Sse` / `StreamableHttp`, `MCPServerManager` và bộ lọc `create_static_tool_filter`, nhưng **không nên gắn bất kỳ MCP server ngoài nào** vì 4 lý do kỹ thuật & bảo mật:
1. **Phá luật kho kín 269 bài:** gắn MCP đọc ngoài (như Wikipedia, OpenStreetMap, thời tiết mở) làm model tiếp xúc dữ kiện ngoài kho mà không qua rào `"Từ web (chưa kiểm)"` hay cơ chế kiểm trích dẫn nguồn `[n]`.
2. **Không khớp hạ tầng đóng gói 1 EC2:** ảnh Docker hiện đóng trên `python:3.13-slim`, không cài Node.js/Go, giới hạn RAM **`mem_limit: 2g`** (Python + `e5-small` đã chiếm khoảng `1.021 MiB`), chạy bằng `USER hue` cùng `cap_drop: [ALL]` và `no-new-privileges:true`.
3. **Rủi ro bảo mật nghiêm trọng ("Bộ ba chết người"):** gọi `MCPServerStdio` mặc định kế thừa biến môi trường `os.environ` (gồm `OPENAI_API_KEY`, `SERPER_API_KEY`, `HUE_KHOA_THEO_DOI`), kết hợp nội dung tra web bên ngoài tạo nguy cơ *Indirect Prompt Injection*, *Tool Poisoning*, và *SSRF* nội bộ vào `http://qdrant:6333`.
4. **Hiệu năng & chi phí kém hơn công cụ Python sẵn có:** các `@function_tool` viết trực tiếp trong Python dùng bảng OSRM tiền tính (`42` quán kho + `40` điểm trong **`~0 ms`**) và `tra_web.py` qua Serper (`$0,001`/lượt với `5` lớp kiểm an toàn) nhanh, rẻ và kiểm soát chặt hơn.

### 2. Năm bài học rút ra từ kiến trúc `Harness²` (và 4 thứ không chép)

- **Năm điểm nên áp dụng:**
  1. Đặt quy tắc đúng điểm chạm (`c8/c7` theo từng ngữ cảnh/công cụ) thay vì nhồi thêm lời dặn dài cố định lên toàn bộ cuộc chat (`always_on_max`).
  2. Chuẩn hoá cấu trúc sản phẩm đầu ra (như đã làm với `CanonicalItinerary` và JSON lưu trú Đợt 7).
  3. Kiểm chứng trực tiếp trên kết quả hiển thị thực tế (*rendered verification*: đọc file `.pptx`/`.ics` và ảnh chụp trình duyệt).
  4. Tách rạch ròi sự thật của không gian làm việc (`workspace fact`, đo trực tiếp trên code/test) với quy trình vận hành (`procedure`).
  5. Giữ kỷ luật **`KEEP_BASE`** nghiêm ngặt khi biến thể không thắng vượt nhiễu.
- **Bốn thứ KHÔNG chép:** không áp quy trình *Propose–Probe–Compose* (~16 lượt gọi/tác vụ — quá tốn kém); không thay bộ thước `176` câu mẫu và `faithfulness_eval`; không cho agent tự động sửa file luật hay hook; không tích luỹ thư viện quy tắc phình to thiếu kiểm soát.

### 3. Năm trục cải tiến nghiên cứu cho Đợt 8 (`Mũi 8.0 → 8.4`, dự kiến `~$1,17–$1,51`, trần `<$0,40`/mũi)

1. **Trục 1 — `ROUTER` & câu `case 160` (*"Vé tàu Hà Nội–Huế giá bao nhiêu?"*):** hay trượt OOS `11/12` ở nền cũ do các bài kho có câu chung *"giá thay đổi theo mùa, xem trên dsvn.vn"* khiến `gpt-6-luna` tự viết tóm tắt thay cho chuỗi từ chối cố định `INSUFFICIENT_ANSWER`; hướng thử chuẩn hoá `ROUTER_INSTRUCTIONS_GPT6` và luật *Missing Specific Fact = Strict Refusal*, kèm xử lý nốt ca Đà Nẵng `1/5`.
2. **Trục 2 — Đồng bộ 4 điểm lệch code ↔ lời dặn ở các tính năng viết dài (`LICH_V2`, `SO_TAY`, `HO_SO`, `TU_WEB`):** bổ sung luật giữ đúng cặp hiện vật–danh hiệu cho đường OpenAI ở `LICH_V2`; sửa lệch `"<30 từ"` vs `TRAN_KY_TU = 200` + thêm `prompt_cache_key` ở `SO_TAY`; khớp giới hạn `2–8` mục vs `SO_MUC_TOI_DA = 10` ở `HO_SO`; thay mã chữ ma thuật `SUC_KHOE` ở `TU_WEB` bằng cấu trúc đầu ra `WebSectionOutput(answer: str, suc_khoe: bool)` kèm `reasoning_effort: low`.
3. **Trục 3 — Hỏi bằng ảnh `doi_chieu_canh_tranh_v2`:** giải thích được vì sao `bay_02` và `am_09, am_10` lọt ở Đợt 7: Bước 2 đang gửi Mẫu A, Mẫu B và ảnh người dùng ở `detail="low"` (≤ `512×512`), đồng thời schema thiếu cổng kiểm tra mức che khuất; hướng thử gửi **`detail="high"` riêng ở Bước 2**, bổ sung trường `muc_che_khuat` (`khong | che_nhe | che_trung_tam`) & `giong_va_khac_mau_a` theo *O-Bench* / *OCC-MLLM*, và chỉnh cặp đối thủ mặc định ở `lang_duc_duc`.
4. **Trục 4 — Cầu nối đa bước (`case 87`), chống tự suy diễn & vị trí tiền tố `developer`:** *(lưu ý `case 126` đồng danh Suối Mệ/Suối Voi đã ổn định `3/3` từ Đợt 2B trên chỉ mục `9.540` đoạn)*; với `case 87` (Festival Huế 2000 → Lễ hội Áo dài) thử luật giữ thực thể cầu nối trong `ASSISTANT_TOOL_NOTE` (*DER-RAG* / *DeFT-RAG*), thêm luật *Closed-World Anti-Inference* cho các ca suy diễn (`case 51, 111, 20, 69`), và chuyển tiền tố tĩnh vào `input[0]` `role: "developer"` vì `instructions=` cấp cao của OpenAI Responses API có thể xếp sau `input` trên `GPT-6.2`.
5. **Trục 5 — Bộ chấm độ đủ ý `required_facts` & lộ trình đo kiểm tới 41 câu khó:**
   - `Mũi 8.0` (`~$0,02–$0,03`): gắn `required_facts` theo *Q-CARE* / *RubricRAG* để đo đủ ý song song với bám nguồn.
   - `Mũi 8.1a / 8.1b / 8.1c`: Router + `case 160` (`dev=120`, mục tiêu OOS `12/12`) · Cầu nối + chống tự suy (`dev` + `test`) · `input[0] developer` (`dev`).
   - `Mũi 8.2`: các tính năng viết dài (`5` lịch trình, `4` chủ đề hồ sơ, `15` lượt web).
   - `Mũi 8.3`: `doi_chieu_canh_tranh_v2` (mục tiêu `bay_fooled = 0/3`, ngoài Huế `<= 2–3/18`).
   - `Mũi 8.4`: đo lại toàn bộ **41 câu khó** (`230` lượt, ngưỡng đạt `>= 37/41`, kỳ vọng `>= 38/41`).

---

<details>
<summary>Nguồn (hồ sơ đối chiếu từng con số và nhận định — anh không cần đọc)</summary>

- **Phase 1–12 & tổng chi phí tích luỹ OpenAI:** `session_prompt/HIEN_TRANG.md` (các mốc 01–28/11/2026; tuyệt đối tuân thủ quy định không ghi chi phí Bedrock/AWS); `bai_hoc/giao_trinh/PL_C_SO_PHEP_SO.md`, `PL_F_CON_SO_CHINH.md` & `41_KE_LAI_TOAN_BO.md`.
- **Đợt 1 – Đợt 6:** `session_prompt/HIEN_TRANG.md`, `data/thu_dot5a_2026-11-28/KET_LUAN_DOT5A.md`, `BASELINE_DOT5A.md`, `data/thu_dot6_2026-11-28/KET_LUAN_DOT6.md` và `BAO_CAO_LOI_GOLDEN_176.md`.
- **Đợt 7 — Nhịp 1 (`1e79ea0a`) & Nhịp 2 (`314d3533`):** `report_agent/2026-11-28/b_dot7_cum1.md`, `e_review_dot7_cum1.md`, `b_dot7_nhip2.md`, `e_review_dot7_nhip2.md`, `data/thu_dot7_2026-11-28/KET_QUA_NHIP2A.md` và `KET_QUA_NHIP2B.md`.
- **Phần 3 — Nghiên cứu `0 USD` (`27–28/11`, chưa xây):** `data/nghien_cuu_2026-11-28/HARNESS2_PHAN_TICH.md`, `data/nghien_cuu_2026-11-28/NGHIEN_CUU_MCP_CHO_TRO_LY_2026.md`, và `data/nghien_cuu_2026-11-28/NGHIEN_CUU_DOT8_PROMPT_VISION_2026.md`.

</details>
