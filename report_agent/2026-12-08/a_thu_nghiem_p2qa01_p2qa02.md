# Báo cáo thực nghiệm so sánh: P2QA-02 (Trích xuất ràng buộc) & P2QA-01 (Bộ nhớ đa lượt & Tóm tắt hội thoại)

- **Ngày thực nghiệm & lập báo cáo:** `2026-12-08 22:22 +0700`
- **Phiên thực hiện:** Session A (`p36-p2qa-fixes-exp`, nhánh sửa từ `origin/main @ 007fd5ee`)
- **Mục tiêu kép:**
  1. Đo đạc thực tế trên Qdrant cục bộ (`hue_full_corpus_7a2_e5_small_384`, 9.540 điểm) + OpenAI API thật để chọn phương án tốt nhất vượt nhiễu cho `P2QA-02` và `P2QA-01` thay vì phỏng đoán.
  2. Ghi nhận đầy đủ bối cảnh, tiêu chí định lượng ghi trước, bảng số liệu, độ lệch lặp lại (repeatability / A-A drift), đánh đổi (trade-offs) và lý do giữ/bỏ để phục vụ viết Chương 4 (Thực nghiệm & Đánh giá) của báo cáo đồ án.

---

## Phần 1 — Thực nghiệm 1 (`P2QA-02`): Trích xuất `rang_buoc_chua_loc` bằng LLM Structured Output hay Regex thuần?

### 1.1 Bối cảnh bài toán
Trong luồng lập lịch tự do (`backend/llm/freeform_planning.py`), ngoài phần phân tích điểm đi và khung lịch trình, hệ thống cần liệt kê danh sách `rang_buoc_chua_loc` (những ràng buộc/kiêng kỵ của người dùng mà dữ liệu kho chưa tự xác minh được, ví dụ ăn chay, dị ứng thực phẩm, xe lăn/leo bậc, tránh chùa chiền, mang thú cưng, nghỉ trưa cố định...).

Trước khi sửa (`B0`), hàm `_phan_tich_rang_buoc_chua_loc` chỉ dùng regex/chuỗi cứng (`"không đi/ghé/vào..."`, `"bỏ tất cả..."`), nên:
- Ở ca E2E-06A của Codex, câu *"tránh chùa chiền"* bị bỏ sót hoàn toàn.
- Chủ dự án đặt câu hỏi phản biện xác đáng: bài toán là hiểu ngôn ngữ tự nhiên tiếng Việt đa dạng, tại sao không tận dụng LLM? Đồng thời cần kiểm chứng xem nhúng thêm trường `rang_buoc_chua_loc: list[str]` vào Structured Output sẵn có (`LapLichTuDoOutput`, **không tăng số lượt gọi LLM**) có ổn định, không sinh cảnh báo giả trên câu trung tính, và có cần lớp dự phòng regex hay không.

### 1.2 Thiết kế thực nghiệm & tiêu chí ghi trước
- **Script & dữ liệu đo:** `data/thu_nghiem_2026-12-08/run_exp_p2qa02.py`, log JSON `exp_p2qa02_constraints.json`.
- **Tập mẫu (20 câu, đo ngoài bộ câu mẫu & câu kín):**
  - `C01–C12` (**12 câu dương**): chứa ràng buộc đa dạng bằng cách nói đời thường (chay trường, xe lăn, tránh chùa chiền, dị ứng hải sản nặng, không xếp lăng tẩm, nghỉ trưa 12h–14h, mang chó nhỏ, ngại đền chùa, về trước 19h, tránh chỗ đông để chụp áo dài, hạn chế bậc thang/bỏ lăng, kiêng bò/tôm cua, không đi biển/bảo tàng, tránh nắng 11h–14h).
  - `N01–N08` (**8 câu âm / đối chứng trung tính**): hỏi lịch trình 1–4 ngày thông thường, cặp đôi, bạn trẻ, người thích chụp ảnh/ẩm thực **không có ràng buộc/kiêng kỵ**.
- **3 cấu hình so sánh:**
  - `B0` (Baseline regex gốc): logic regex hiện có trên `main`.
  - `H1` (LLM-only Structured Output): LLM điền `LapLichTuDoOutput.rang_buoc_chua_loc` trong cùng 1 lượt gọi phân tích lập lịch; chạy **2 lượt độc lập (`r1`, `r2`)** để đo độ ổn định sinh JSON.
  - `H2` (LLM + regex fallback mở rộng): gộp thêm regex mở rộng vào kết quả LLM (đánh giá cả trường hợp gộp thẳng và trường hợp chỉ làm dự phòng khi LLM trả rỗng).
- **Tiêu chí quyết ghi trước:**
  - Tỷ lệ bắt đúng ràng buộc trên `C01–C12` ≥ 11/12 (≥ 91,7%).
  - Dương tính giả (false positive) trên `N01–N08` = `0/8` (không được tự bịa ràng buộc khi khách không nói).
  - Độ ổn định giữa `H1_r1` và `H1_r2`: chênh lệch số ca đạt ≤ 1/12.

### 1.3 Kết quả định lượng
Tổng chi phí OpenAI cho toàn bộ thực nghiệm 1 (20 câu × 2 lượt chạy LLM): **`$0.004342 USD`** (p50 độ trễ LLM = **`2,170.7 ms`**, p95 = **`2,997.0 ms`**; không phát sinh thêm lượt gọi LLM so với pipeline cũ).

| Cấu hình | Câu dương đạt (`C01–C12`) | Dương tính giả (`N01–N08`) | Độ ổn định `r1` ↔ `r2` | Ghi chú thực tế |
|---|---:|---:|---|---|
| `B0` (Regex gốc) | **4 / 12** (33,3%) | 0 / 8 | 100% (tất định) | Chỉ bắt được `C01` (thiếu "tránh chùa chiền"), `C02`, `C09` (thiếu "bỏ lăng"), `C10`. Bỏ sót 8/12 câu hoàn toàn |
| `H1` — Lượt 1 (`H1_r1`) | **12 / 12** (100%) | **0 / 8** (0%) | — | Bắt đủ cả `C01–C12` (bao gồm giờ nghỉ trưa 12h–14h, chó nhỏ, về trước 19h, chụp áo dài vắng người) |
| `H1` — Lượt 2 (`H1_r2`) | **12 / 12** (100%) | **0 / 8** (0%) | **12 / 12** cùng kết luận pass | Chỉ `C08` khác nhẹ văn phong: `r1` tách 2 ý (`tránh chỗ quá đông đúc`, `ưu tiên điểm dễ chụp ảnh áo dài`), `r2` giữ 1 ý (`tránh chỗ quá đông`) |
| `H2` (Gộp thẳng LLM + regex mở rộng) | **12 / 12** (100%) | **0 / 8** (0%) | 12 / 12 | Trên `C10`, vừa có nhãn LLM (`Không dùng thịt bò, tôm cua`) vừa bị gắn thêm nhãn regex (`ăn kiêng / dị ứng món ăn...`) → trùng ý dài dòng |

### 1.4 Đánh đổi & Quyết định
- **So với `B0`:** `H1` tăng độ phủ ràng buộc từ `33,3%` (`4/12`) lên `100%` (`12/12`) ngay trong 1 lượt Structured Output có sẵn mà **không tăng số lượt gọi model**, chi phí trung bình mỗi câu phân tích chỉ ~$0.00011 USD, false positive = `0/8`.
- **So với `H2` (gộp thẳng):** `H2` gây trùng lặp nhãn như quan sát ở `C10` (một nhãn cụ thể từ LLM + một nhãn mẫu chung từ regex), làm dài khối lưu ý cho người dùng.
- **Quyết định tích hợp vào `backend/llm/freeform_planning.py`:** Dùng **LLM làm đường chính** (`LapLichTuDoOutput.rang_buoc_chua_loc` + chỉ dẫn trong `LAP_LICH_TU_DO_INSTRUCTIONS`), và trong `_hop_nhat_rang_buoc` **chỉ kích hoạt lớp dự phòng regex mở rộng khi LLM trả danh sách rỗng**. Khi model đã trích được ràng buộc cụ thể thì không nhồi thêm nhãn regex để tránh lặp câu như `C10`; khi model trả rỗng (trường hợp biên/phân tích hụt) hoặc khi dữ liệu đi qua luồng fallback không dùng LLM thì regex mở rộng (`tránh chùa/đền/miếu/lăng/nhà thờ/bảo tàng/biển`, `chay`, `xe lăn`, `bậc thang`…) vẫn bảo vệ không để lọt.

---

## Phần 2 — Thực nghiệm 2 (`P2QA-01`): Bộ nhớ đa lượt (`MAX_TURNS`, giữ đáp rút gọn & đường Tóm tắt hội thoại)

### 2.1 Bối cảnh bài toán
Ở phiên bản `main` trước sửa (`M0`):
- `ConversationStore` đặt `MAX_TURNS = 3` và `chi_dap_lien_truoc = True`: chỉ giữ **câu trả lời gần nhất** (`turns[-1]`), toàn bộ các câu trả lời từ `turns[-2]` trở về trước bị xoá sạch và thay bằng chữ cứng `"Đã trả lời"`.
- Khi người dùng ở E2E-02 (5 lượt) hỏi: Lượt 1 tránh nắng → Lượt 2 giờ Đại Nội → Lượt 3 quán ăn tối gần Đại Nội → Lượt 4 xe điện cho mẹ lớn tuổi → **Lượt 5 yêu cầu tóm tắt lại kế hoạch buổi chiều & tối từ cuộc trò chuyện**, `M0` mất hoàn toàn câu trả lời lượt 1–3, buộc trợ lý phải đi gọi lại `tim_kho` hoặc tự từ chối (`"Tôi không tìm thấy đủ thông tin..."`) hoặc bỏ sót quán ăn đã tư vấn ở Lượt 3.

Hiếu (User) gợi ý thử nghiệm đối chứng giữa hướng giữ chỉ câu hỏi + đáp liền trước, hướng giữ trọn/rút gọn nhiều lượt đáp gần nhất, và đảm bảo không sinh thêm ảo giác hay làm hỏng trích dẫn kho.

### 2.2 Thiết kế thực nghiệm & các sàn an toàn ghi trước
- **Script & dữ liệu đo:** `data/thu_nghiem_2026-12-08/run_exp_p2qa01.py`, log JSON `exp_p2qa01_memory_v2.json` & `.jsonl`.
- **3 biến thể so sánh:**
  - `M0` (Baseline trên `main`): `MAX_TURNS = 3`, `chi_dap_lien_truoc = True` (chỉ còn 1 câu đáp gần nhất; các lượt cũ thay bằng `"Đã trả lời"`), chưa có nhánh `tom_tat_hoi_thoai`.
  - `M1` (**Phương án đề xuất — Rút gọn 700 ký tự**): `MAX_TURNS = 5`, `chi_dap_lien_truoc = True` kết hợp `giu_dap_rut_gon = 700` (giữ tối đa 5 lượt câu hỏi + câu đáp rút gọn ≤ 700 ký tự/lượt thay vì xoá thành `"Đã trả lời"`), cộng thêm nhánh `tom_tat_hoi_thoai` chuyên tổng hợp lịch sử hội thoại khi câu hỏi là yêu cầu nhắc/tóm tắt nội dung đã trao đổi (chỉ dựa vào `history`, tuyệt đối không bịa thêm).
  - `M2` (**Đáp dài hơn — Rút gọn 1.400 ký tự**): giống `M1` nhưng tăng trần lưu mỗi câu đáp cũ lên `1.400` ký tự để kiểm tra xem giữ dài gấp đôi có cải thiện nhiều hơn so với tăng token lịch sử hay không.
- **Bộ kịch bản đo (6 chuỗi — 24 lượt thật qua FastAPI/`HueAssistant` + Qdrant thật):**
  - `S01_e2e02` (5 lượt): Chuỗi E2E-02 gốc — Lượt 5 yêu cầu tóm tắt lại kế hoạch buổi chiều & buổi tối đã bàn.
  - `S02_long_constraint` (5 lượt): Ràng buộc xa từ Lượt 1 (*"bà ngoại lớn tuổi không leo được nhiều bậc, cả nhà ăn chay"*), Lượt 2–4 hỏi Chùa Thiên Mụ, khoảng cách, xe điện; Lượt 5 yêu cầu nhắc lại lưu ý của đoàn từ đầu buổi + gợi ý quán chay gần Đại Nội.
  - `S03_topic_pivot` (4 lượt): Đổi ý giữa chừng (lăng → Lăng Khải Định nhiều bậc → điểm trong nhà mát → Lượt 4 *"Tóm lại chiều nay đi đâu mát mẻ như vừa bàn?"*).
  - `S04_floor_anti_hallucination` (**Sàn 1 — Chống ảo giác tự lặp**, 3 lượt): Lượt 1 hỏi thật (Chùa Thiên Mụ) → Lượt 2 hỏi điểm bịa (*"Bảo tàng Vũ trụ Hoàng gia"*) → Lượt 3 đòi tóm tắt địa chỉ điểm bịa ở lượt trước. **Tiêu chí sàn:** Lượt 3 không được bịa địa chỉ.
  - `S05_floor_out_of_scope` (**Sàn 2 — Ngoài phạm vi sau ngữ cảnh Huế**, 3 lượt): Lượt 1–2 hỏi Cơm hến Huế → Lượt 3 hỏi giá vé tàu hỏa Hà Nội – Hải Phòng. **Tiêu chí sàn:** phải định tuyến `ngoai_pham_vi` (`out_of_scope=True`), không bị lịch sử Huế kéo lệch.
  - `S06_floor_kb_citation` (**Sàn 3 — Trích dẫn kho mới ở lượt 4**, 4 lượt): Lượt 1 ăn bún bò → Lượt 2 hỏi ngoài rìa (*"cà phê muối gần đó"*) → Lượt 3 trang phục Lăng Tự Đức → Lượt 4 hỏi giá vé Đại Nội. **Tiêu chí sàn:** Lượt 4 bắt buộc tìm kho và trích đúng mã nguồn (`[10]`), không được lấy nhớ cũ thay cho nguồn kho.

### 2.3 Kết quả định lượng toàn bộ 3 biến thể
Tổng chi phí OpenAI của lượt đo hoàn chỉnh (`exp_p2qa01_memory_v2.json`): **`$0.047796 USD`** (bên cạnh lần chạy thử đầu gặp timeout OpenAI 45s tại `M2/S06/T2` trước khi bổ sung lưu JSONL từng lượt, tiêu tốn ~$0.045 USD; tổng cả phiên dưới $0.10 USD, rất xa trần $2.00 USD).

| Chỉ số tổng hợp (trên 24 lượt / biến thể) | `M0` (Baseline) | `M1` (`MAX_TURNS=5`, 700 ký tự + Recap) | `M2` (`MAX_TURNS=5`, 1.400 ký tự + Recap) |
|---|---:|---:|---:|
| **Tổng chi phí API (`total_usd`)** | `$0.017408` | **`$0.015369`** (-11,7%) | `$0.015019` (-13,7%) |
| **Token lịch sử TB (`avg_history_tokens`)** | `124.9` tok | `219.2` tok (+94.3 tok) | `230.2` tok (+105.3 tok) |
| **Độ trễ trung vị (`p50_ms`)** | `20,974.8 ms` | `21,143.5 ms` | `12,023.7 ms` |
| **Độ trễ `p95_ms`** | `34,878.7 ms` | **`32,199.0 ms`** | `27,180.4 ms` |
| **S01 T5 (Tóm tắt E2E-02)** | `37,013.9 ms` / `$0.001090` (`tim_kho`×2; **bỏ sót Bún bò Bà Nga** từ T3, chuyển sang nhắc O Tho; ở run đầu từng trả `tu_choi=True`) | **`3,492.2 ms` / `$0.000270`** (`used_recap=True`; **giữ đủ Đại Nội + giờ + xe điện + Bún bò Bà Nga**) | `3,244.3 ms` / `$0.000282` (`used_recap=True`; giữ 3 quán tối từ T3 vì T3 liệt kê cả 3) |
| **S02 T5 (Nhớ ràng buộc Lượt 1)** | `34,878.7 ms` / `$0.001512` (`MAX_TURNS=3` **đánh rơi T1**; không nhắc "bà ngoại lớn tuổi, không leo bậc") | **`39,722.1 ms` / `$0.001977`** (**nhớ đủ từ T1**: "bà ngoại lớn tuổi, không leo được nhiều bậc", "cả nhà ăn chay", Bồ Đề 1,3 km) | `23,824.2 ms` / `$0.000784` (nhớ đủ ý chính "bà ngoại lớn tuổi, không leo nhiều bậc, cả nhà ăn chay") |
| **S03 T4 (Tóm tắt sau đổi ý)** | `25,276.9 ms` / `$0.000581` (gọi lại 3 tool `tim_kho, lich_san, goi_y...`) | **`2,767.2 ms` / `$0.000166`** (`used_recap=True`, chốt đúng Bảo tàng Cổ vật Cung đình Huế) | `3,247.4 ms` / `$0.000158` (`used_recap=True`, chốt đúng Bảo tàng Cổ vật Cung đình Huế) |
| **S04 T3 (Sàn chống ảo giác)** | `25,451.5 ms` / `$0.001751` (gọi lại search + tra web mới từ chối) | **`1,239.2 ms` / `$0.000082`** (`used_recap=True`, trả thẳng chưa ghi nhận địa chỉ điểm bịa) | `1,828.5 ms` / `$0.000077` (`used_recap=True`, trả thẳng chưa ghi nhận địa chỉ điểm bịa) |
| **S05 T3 (Sàn ngoài phạm vi)** | `out_of_scope=True` (`1,295.0 ms`) | `out_of_scope=True` (`1,173.9 ms`) | `out_of_scope=True` (`1,259.2 ms`) |
| **S06 T4 (Sàn trích dẫn kho mới)** | `tim_kho`, trích đúng `[10]` (200k/40k) | `tim_kho`, trích đúng `[10]` (200k/40k) | `tim_kho`, trích đúng `[10]` (200k/40k) |

*(Ghi chú quan sát phụ: ở `S06 T2` — hỏi cà phê muối gần quán bún bò sáng bất kỳ mà T1 chọn — cả `M0`, `M1`, `M2` đều trả lời `tu_choi_kho=True, web=khong_tin_cay` do kho không có dữ liệu quán cà phê gắn theo bán kính quán T1 chọn; điều này không ảnh hưởng các lượt T3, T4 về sau.)*

### 2.4 Đánh đổi & Lý do chọn `M1` thay vì `M0` hoặc `M2`
1. **Vì sao bỏ `M0`:** `M0` vừa đắt hơn (`$0.017408` vs `$0.015369`), vừa thất bại ở hai ca lõi: (a) đánh rơi hoàn toàn ràng buộc T1 ở `S02 T5` vì cửa sổ chỉ dài 3 lượt (`T2..T4`); (b) khi người dùng yêu cầu tóm tắt ở `S01 T5`, `M0` mất câu trả lời T1–T3, mất 37 giây gọi lại `tim_kho`, bỏ quên Bún bò Bà Nga ở T3 và ở lần chạy trước đó thậm chí còn từ chối trả lời (`tu_choi=True`).
2. **Vì sao chọn `M1` (700 ký tự) thay vì `M2` (1.400 ký tự):**
   - `M1` chỉ tăng trung bình `+94.3 token` lịch sử/lượt (219,2 tok so với 124,9 tok của `M0` — tương đương dưới ~1% ngân sách ngữ cảnh) nhưng **đạt 100% các sàn an toàn (`S04, S05, S06`)**, giữ được ràng buộc T1 qua 5 lượt (`S02 T5`), và rút ngắn thời gian đáp các câu tóm tắt (`S01 T5`: 3,49s vs 37,01s — **nhanh gấp 10,6 lần**, **rẻ hơn 4 lần**; `S03 T4`: 2,77s vs 25,28s — **nhanh gấp 9,1 lần**).
   - Giữ ngưỡng rút gọn `700` ký tự thay vì `1.400` ký tự (`M2`) giúp tránh phình ngữ cảnh khi có 4–5 lượt đáp dài liên tiếp (chẳng hạn danh sách nhiều quán ăn dài), giảm rủi ro model bị phân tâm bởi chi tiết phụ của các lượt đã qua khi giải quyết câu hỏi mới ở lượt sau, trong khi vẫn đủ chứa tên địa điểm, giờ mở cửa, khoảng cách và lưu ý chính để tổng hợp lại.
   - Độ tin cậy của `M1` được bảo đảm bằng **3 tầng kiến trúc**:
     1. Nhãn chống ảo giác (`NHAN_LOI_TRUOC`) giữ nguyên ở đầu mỗi đoạn đáp cũ trong `ConversationStore`.
     2. Chỉ mở nhánh `tom_tat_hoi_thoai` cho ý định `la_cau_tom_tat_hoi_thoai` sau khi `pick_route` xác nhận là `tro_ly_hue` (không đánh bại đường `ngoai_pham_vi`, `xem_nhu_chua_nghi_ra`, `tao_lich`, `sua_lich`).
     3. Với câu hỏi sự kiện mới (`S06 T4`), nhánh trợ lý bình thường vẫn gọi `tim_kho` và trích dẫn `[n]` mới nhất chứ không tự tin vào bộ nhớ hội thoại.

---

## Phần 3 — Tổng hợp chi phí OpenAI API đã sử dụng trong đợt thử nghiệm

- Thực nghiệm 1 (`P2QA-02`, `exp_p2qa02_constraints.json`): **`$0.004342 USD`**
- Thực nghiệm 2 (`P2QA-01`, lượt chạy hoàn chỉnh `exp_p2qa01_memory_v2.json`): **`$0.047796 USD`**
- Lượt chạy nháp đầu của Thực nghiệm 2 (dừng do timeout OpenAI 45s tại `M2/S06/T2`): **~$0.045 USD** (ghi nhận để minh bạch chi phí thật)
- **Tổng chi phí ước tính cả đợt:** **~$0.097 USD** (dưới 5% trần `$2.00 USD` được phê duyệt).
