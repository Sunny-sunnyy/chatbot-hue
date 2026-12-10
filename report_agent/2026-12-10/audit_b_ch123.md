# Kiểm Toán Kỹ Thuật Độc Lập — Phần Đầu, Chương 1–3, APA & Hình Ảnh (`audit_b_ch123.md`)

- **Thời điểm chốt (`date`):** `10:08 10/12/2026`
- **Vai trò:** `audit-ch123` (kiểm toán kỹ thuật độc lập, chỉ đọc tệp của Session B, `0 USD`, không bật server/Qdrant).
- **Mốc đối chiếu mã nguồn gốc:** `main @ eb0122b1` (gồm Phần 1–2 `08/12`, mốc đóng băng Chương 4 `a27e1087`, và Gói vá Phương án 2 `B01–B07` tại `4135afeb`).
- **Phạm vi kiểm thực tế:**
  - Văn bản: `data/viet_bao_cao_datn/draft_vi/00_phan_dau.md` (100 dòng), `01_chuong1_gioi_thieu.md` (87 dòng), `02_chuong2_tong_quan_ly_thuyet.md` (232 dòng), `03_chuong3_thiet_ke_phat_trien.md` (383 dòng), `06_tai_lieu_tham_khao_apa.md` (61 dòng), `data/viet_bao_cao_datn/assets/assets_manifest.md` (53 dòng).
  - Hình ảnh đã mở xem trực tiếp bằng `read_file`: `hinh_2_1.png`, `hinh_3_1.png` .. `hinh_3_10.png` (đủ `11/11` hình).

---

## Tóm Tắt Nhanh

| Giỏ | Số lượng | Nội dung chính |
|---|---:|---|
| **Giỏ 1 — Nặng (sai sự thật code/dữ liệu/số học, lỗi hình vẽ sai ngữ nghĩa, thiếu nguồn hình)** | **7** | Nhầm bản ghi `null` ở `diem_toa_do_v12` (`aeon_mall` vs `kg_le_ba_dang`); sai cơ chế `lich_rev` (`r+1`) & HTTP `409` ở sửa lịch song song; sai tên sự kiện SSE `lich`; lỗi cắt dấu `)` và mũi tên đâm xuyên lifeline ở `hinh_3_9.png`; sai lược đồ payload Qdrant (gắn trường điều kiện thành trường cấp 1); lệch số học tăng trưởng du lịch Huế 2026 (`6,3 → 7,5 tr.` là `+19,05%`, không phải `+27,5%` nếu thiếu chú thích gốc); nguồn `VnEconomy (12/2026)` trên `hinh_2_1.png` không có trong `06_tai_lieu_tham_khao_apa.md`. |
| **Giỏ 2 — Nên sửa (lệch mốc hậu PA2 `B01–B07`, lệch chi tiết cấu hình/UI/APA, dễ bị vặn)** | **10** | Nhiều hạn chế nêu ở Tóm tắt/SWOT/Ch.3 đã được vá ở PA2 (`4135afeb`) hoặc bị thực nghiệm bác bỏ (nhất là khuyến nghị *"nâng ngưỡng từ chối ảnh"*); số vòng lặp công cụ cơ sở (`5–6` vs `4–6`); đếm `27 route decorator` vs `26 + 1 app.mount`; đếm `9 trang SPA` nhưng liệt kê `10`; diễn đạt `SO_THICH_TOI_DA` & `TRAN_PHUT_KHU`; cơ cấu lưu trú `133 KS + 2 biệt thự + 1 khác + 40 HS`; chuẩn APA 7th cho $\ge 3$ tác giả + thiếu trích dẫn đối thủ (`Hue-S`, `Huế TRIPO`); lặp git SHA nội bộ & cụm `404/lọc`, `Booking.com`, `khung vàng` trên hình; giải thích `17/18` vs `16 PASS / 2 PARTIAL` và `41/42` ngoài Formal; chi tiết cờ tắt & AWS (`c7i-flex`/`m7i-flex`, `HUE_TRA_WEB:-false`). |
| **Giỏ 3 — Gợi ý nhỏ** | **5** | Lỗi dính chữ `setHUE_STATE_DB_PATH` ở `hinh_3_10.png`; tên rút gọn 9 Metric Filters ở `hinh_3_6.png`; đồng nhất `HueRAG` vs `hue_rag`; chi tiết định dạng APA nhỏ (`03 tháng 01`, `arXiv v5`); thống nhất `10 MiB`/`10 MB`, `455` tên quán duy nhất/`467` dòng, chú thích hộp `context_manifest.yaml`. |

**Kết quả quét từ cấm nội bộ (`00`, `01`, `02`, `03`, `06`):**
- **SẠCH (`0` lần lọt)** các từ khóa cấm: `Session A/B/C/D/E`, `Codex`, `Opus`, `Bedrock`, `Claude`, `sealed`, `P2QA`, `B01`..`B07`, `F01`..`F13`, `Nhịp 1..4`, `Đợt 1..9`, `thu-*`, `p9-*`.
- Lưu ý duy nhất: `assets_manifest.md:3,5` (tệp quản lý nội bộ của B) có nhắc `visual-docx`, `Bedrock`, `a27e1087` — tuyệt đối không chép sang `.docx`; chân hình `hinh_3_1.png` có nhắc phủ định `Booking.com` (nên bỏ hẳn tên thương hiệu ở Giỏ 2); `03_chuong3` lặp mã commit `a27e1087` (11 lần) và `c0f07a29` (1 lần, dòng 321).

---

## GIỎ 1 — NẶNG (Sai Code / Sai Dữ Liệu / Sai Số Học / Lỗi Hình Vẽ / Thiếu Nguồn)

### G1-01. Nhầm bản ghi `null` trong bảng `diem_toa_do_v12.json` (`aeon_mall` vs `kg_le_ba_dang`)
- **Bên B:** `data/viet_bao_cao_datn/draft_vi/03_chuong3_thiet_ke_phat_trien.md:349` — Bảng 3.12 ghi:
  > ``| `diem_toa_do_v12` | **64 dòng** (**63** có tọa độ thực; `aeon_mall` `null`) |``
- **Bằng chứng gốc:** Kiểm đếm trực tiếp trên `data/phase_9/lich_trinh/diem_toa_do_v12.json` và `data/phase_9/lich_trinh/diem_v17.json`:
  - Trong 64 dòng của `diem_toa_do_v12.json`, dòng duy nhất có `vi_do: null, kinh_do: null` là **`kg_le_ba_dang`** (*Không gian lưu niệm Lê Bá Đảng*, `ly_do_null`: *"Overpass ... và Photon không có đối tượng ở thôn Kim Sơn, Thủy Xuân; kho chỉ ghi thôn / phường ⇒ không đoán"*).
  - **`aeon_mall` không hề tồn tại trong `diem_toa_do_v12.json`** (`set(diem_v17) - set(diem_toa_do_v12) == {'aeon_mall'}`), đây mới là lý do `diem_toa_do_v12` có 64 dòng so với 65 mục của `diem_v17`.
- **Đề xuất sửa:** Đổi thành: **`64 dòng` (`63` có tọa độ thực; `kg_le_ba_dang` để `null` do không đoán tọa độ; riêng mục tối `aeon_mall` trong `diem_v17` không nằm trong bảng tọa độ này)**.

### G1-02. Sai cơ chế `lich_rev` (`rev=r+1`) và mã HTTP `409` trong luồng sửa lịch song song
- **Bên B:**
  - `data/viet_bao_cao_datn/draft_vi/03_chuong3_thiet_ke_phat_trien.md:233`: *"Nhánh sửa lịch chỉ ghi đè vào phiên sau khi kiểm tra trùng khớp `lich_rev` (trả mã `409` nếu có cập nhật đồng thời) và tạo mã hoàn tác `undo_token`."*
  - `data/viet_bao_cao_datn/assets/hinh_3_9.png` bước 5: `5. Kiểm tra rev == r (lệch → 409); lưu lich_truoc + rev=r+1`.
- **Bằng chứng gốc:**
  - `backend/api/conversations.py:471-475, 504-505`: `lich_rev` **không phải bộ đếm số nguyên tăng dần (`r+1`)** mà là chuỗi hex ngẫu nhiên 12 ký tự sinh bởi `secrets.token_hex(6)` (`if not isinstance(rev, str) or not rev or rev == conversation.lich_rev: rev = secrets.token_hex(6)`).
  - `backend/api/routes/chat_stream.py:364-395`: Trong luồng sửa lịch qua `POST /api/chat/stream`, backend **không so `lich_rev` để trả HTTP `409`**. Thay vào đó, máy chủ tuần tự hóa các lượt chạm lịch trong cùng phiên bằng khóa bất đồng bộ `conv_lock = store.get_lock(conversation_id)` (`chat_stream.py:364-365`), rồi lưu nguyên tử và xoay vòng `lich_rev` trong `save_itinerary`.
  - Mã HTTP `409` (`lich_da_cu`) chỉ do `check_itinerary_rev` (`backend/api/route_deps.py:209-217`) kiểm tra ở các điểm cuối **xuất tệp / dựng sổ tay** (`GET/POST /api/lich/pptx` tại `backend/api/routes/export.py:215`, `POST /api/so_tay` & `GET /api/so_tay/docx` tại `backend/api/routes/handbook.py`), còn `POST /api/lich/hoan_tac` (`backend/api/routes/undo.py:199`) trả `409 khong_hoan_tac_duoc` khi mã chữ ký `ma` (`itinerary_signature(conversation.lich)`) không khớp lịch hiện hành (`backend/api/conversations.py:493`).
- **Đề xuất sửa:** Sửa cả `03_chuong3:233` và vẽ lại bước 5 của `hinh_3_9.png`: nêu đúng cơ chế khóa phiên `conv_lock` chống ghi đè đồng thời trên `POST /api/chat/stream`, xoay vòng chuỗi phiên bản `lich_rev` mới (`token_hex(6)`), còn mã `409` áp dụng cho xuất tệp/sổ tay (`rev` cũ) và hoàn tác (`ma` hết hiệu lực).

### G1-03. Sai tên sự kiện SSE `lich` (không tồn tại trong backend lẫn frontend)
- **Bên B:**
  - `data/viet_bao_cao_datn/draft_vi/03_chuong3_thiet_ke_phat_trien.md:308` (Bảng 3.11): *"luồng SSE phát `status`, `delta`, `thay_chu`, `sources`, `web`, `lich`, `lap_lich_nhap`, `done`"*.
  - `data/viet_bao_cao_datn/assets/hinh_3_9.png` bước 6: `6. SSE lich + thông báo xanh + nút 'Hoàn tác' + done`.
- **Bằng chứng gốc:**
  - `backend/api/routes/chat_stream.py:132-218` và `frontend/src/chat.jsx:192-228`: không hề tồn tại sự kiện SSE nào mang tên `lich`. Tập sự kiện SSE thật gồm: `status`, `delta`, `thay_chu`, `sources`, `notice`, `sua_the`, `clarify`, `lap_lich_nhap`, `lich_khung`, `lich_cau`, `lich_xong` (luồng lịch v2), `lich_trinh` (v1), `luu_tru`, `web`, `error`, `done`.
- **Đề xuất sửa:** Thay `lich` bằng `lich_khung`, `lich_cau`, `lich_xong` (và có thể nêu thêm `notice`, `sua_the`, `luu_tru`) ở cả Bảng 3.11 và `hinh_3_9.png`.

### G1-04. Lỗi vẽ và cắt ký tự trên sơ đồ tuần tự `assets/hinh_3_9.png` (bước `3a`)
- **Bên B:** Mở trực tiếp `data/viet_bao_cao_datn/assets/hinh_3_9.png`, bên trong khung `par [sua_song_song = True]`:
  1. Nhãn `3a. hieu_va_ap (<=3 hành động` bị **cắt mất dấu ngoặc đóng `)`**.
  2. Trên đúng đường ngang của `3a`, nối tiếp sau mũi tên xanh từ `API Gateway` → `Nhánh Sửa lịch`, xuất hiện **một mũi tên xám thừa** đi từ `Nhánh Sửa lịch` → `Nhánh Hỏi đáp` — sai hoàn toàn ngữ nghĩa sơ đồ tuần tự (hai nhánh chạy song song từ `API Gateway`, `hieu_va_ap` không gọi `answer_core`).
  - Ghi nhận kèm: `data/viet_bao_cao_datn/assets/assets_manifest.md:5` khẳng định *"0 chồng chữ, 0 vỡ dấu"* nhưng đã bỏ sót lỗi này (cùng lỗi dính chữ ở `hinh_3_10.png`).
- **Bằng chứng gốc:** Đối chiếu trực tiếp ảnh `data/viet_bao_cao_datn/assets/hinh_3_9.png` và luồng chạy song song tại `backend/llm/planning_service.py` / `backend/api/routes/chat_stream.py`.
- **Đề xuất sửa:** Vẽ lại `hinh_3_9.png` (đồng thời sửa bước 5–6 theo G1-02 và G1-03): thêm đủ dấu `)` cho `3a`, xóa mũi tên xám thừa từ `Nhánh Sửa lịch` sang `Nhánh Hỏi đáp`.

### G1-05. Sai lược đồ payload Qdrant: mô tả "trường điều kiện" là trường cấp 1 của payload
- **Bên B:**
  - `data/viet_bao_cao_datn/draft_vi/03_chuong3_thiet_ke_phat_trien.md:338`: *"Tải trọng (`payload`, `on_disk_payload: true`) của mỗi điểm tuân theo lược đồ `FullCorpusChunk`, gồm các trường: `chunk_id`..., `source`..., `domain`..., `title`..., `heading_path`..., `search_text`..., `evidence_parts`..., và các trường điều kiện ghép từ `full_corpus_conditions.json`."*
  - `data/viet_bao_cao_datn/assets/hinh_3_10.png` (ô `Payload FullCorpusChunk`): liệt kê bullet riêng `• Trường điều kiện (full_corpus_conditions.json)`.
- **Bằng chứng gốc:** `backend/retrieval/full_corpus.py:166-198`:
  - `REQUIRED_PAYLOAD_FIELDS` khóa cứng **chính xác 7 trường cấp 1** (`search_text`, `source`, `title`, `heading_path`, `evidence_parts`, `chunk_id`, `domain`).
  - Hàm `validate_point_payload` (dòng 190–198) báo lỗi `RetrievalDependencyError` (fail-closed) nếu có bất kỳ trường thừa nào (`extra = sorted(keys - REQUIRED_PAYLOAD_FIELDS)`).
  - Các điều kiện ghép từ `full_corpus_conditions.json` được nhúng làm phần tử mang `role = "condition"` (`ALLOWED_EVIDENCE_ROLES = {"body", "header", "condition"}`, dòng 178) **bên trong mảng `evidence_parts`** và nối vào `search_text`.
- **Đề xuất sửa:** Diễn đạt chính xác: payload Qdrant gồm **đúng 7 trường bắt buộc**, trong đó các luật điều kiện từ `full_corpus_conditions.json` được gắn dưới dạng phần tử `role = "condition"` trong `evidence_parts` (và vào `search_text`). Sửa tương ứng trên `hinh_3_10.png` và đưa `full_corpus_conditions (3 luật)` về đúng hộp 5 bảng bổ trợ.

### G1-06. Mâu thuẫn số học tăng trưởng lượt khách Huế 2026 trên Bảng 2.1 và Hình 2.1 (`6,3 tr. → 7,5 tr.` là `+19,05%`, không phải `+27,5%`)
- **Bên B:**
  - `data/viet_bao_cao_datn/draft_vi/02_chuong2_tong_quan_ly_thuyet.md:20-21` (Bảng 2.1): năm `2025` ghi `Ước đạt 6,3 triệu lượt (+>61%)`, năm `2026` ghi `Ước đạt 7,5 triệu lượt (+~27,5%)`.
  - `data/viet_bao_cao_datn/draft_vi/02_chuong2_tong_quan_ly_thuyet.md:24`: *"mức tăng doanh thu năm 2026 (>51%) cao gần gấp đôi mức tăng lượt khách (27,5%)"*.
  - `data/viet_bao_cao_datn/assets/hinh_2_1.png`: in nổi `6,3 tr. (+61%)` ngay cạnh `7,5 tr. (+27,5%)` và phụ đề `Tốc độ tăng doanh thu năm 2026 (+51,6%-53,8%) cao gần gấp đôi tốc độ tăng lượt khách (+27,5%)`.
- **Bằng chứng kiểm toán số học:**
  - Nếu lấy gốc 2025 là `6,3 triệu` thì mức tăng lên `7,5 triệu` là $\frac{7,5 - 6,3}{6,3} = \mathbf{+19,05\%}$ (chênh tới `8,45` điểm phần trăm so với `+27,5%`, con số `+27,5%` tương ứng gốc thực hiện sau hiệu chỉnh của 2025 $\approx 5,88$ triệu lượt trong bản tin cuối năm 2026).
  - Nếu đặt hai con số khác nguồn/khác kỳ chốt sát nhau mà không có chú thích gốc so sánh, người đọc hoặc hội đồng lấy máy tính bấm thử `7,5 / 6,3` sẽ bắt lỗi số học ngay lập tức.
- **Đề xuất sửa:** Thêm chú thích ngay dưới Bảng 2.1 và chân Hình 2.1 giải thích rõ: số `6,3 triệu` là số ước công bố tháng 12/2025 (Báo Điện tử Chính phủ, 2025), còn tỷ lệ `+~27,5%` năm 2026 được trích theo số gốc 2025 sau rà soát của bản tin VietnamPlus (2026a) (nếu tính trực tiếp trên số ước `6,3 triệu` thì tương đương `+19,05%`, vẫn cho thấy doanh thu tăng nhanh hơn rất nhiều so với lượt khách).

### G1-07. Thiếu tài liệu tham khảo `VnEconomy (12/2026)` xuất hiện trên `assets/hinh_2_1.png`
- **Bên B:** Dòng nguồn dưới chân biểu đồ `data/viet_bao_cao_datn/assets/hinh_2_1.png` ghi:
  > `Nguồn: Cục Du lịch Quốc gia Việt Nam (01/2025), Báo Điện tử Chính phủ (12/2025), TTXVN/VietnamPlus & VnEconomy (12/2026).`
- **Bằng chứng gốc:** Đối chiếu toàn bộ 29 mục trong `data/viet_bao_cao_datn/draft_vi/06_tai_lieu_tham_khao_apa.md:1-61` và Bảng 2.1 (`02_chuong2_tong_quan_ly_thuyet.md:17-22`): **không có mục tài liệu tham khảo nào của `VnEconomy`**.
- **Đề xuất sửa:** Hoặc bổ sung đúng bài báo `VnEconomy (2026)` vào `06_tai_lieu_tham_khao_apa.md` và Bảng 2.1 (nếu có trích số liệu từ đó), hoặc gỡ `& VnEconomy` khỏi chân hình `hinh_2_1.png` để khớp 100% với Bảng 2.1 và danh mục TLTK.

---

## GIỎ 2 — NÊN SỬA (Lệch Mốc PA2 `B01–B07` / Lệch Cấu Hình–UI / Lệch APA 7th / Dễ Bị Vặn)

### G2-01. Khoảng trễ sau Gói vá Phương án 2 (`4135afeb`, `B01–B07`): nhiều lỗi cũ đã vá và khuyến nghị SWOT bị thực nghiệm bác bỏ
- **Bên B:**
  - `00_phan_dau.md:100` (Tóm tắt): vẫn chốt hạn chế ở *"sửa lịch đa lượt (`3/14`), nhận diện ảnh nhóm dễ nhầm (`1/4`) và an toàn tổng hợp (`2/12`)"*.
  - `02_chuong2_tong_quan_ly_thuyet.md:103, 106` (Bảng 2.5 SWOT): ghi điểm yếu là *"Hai lỗi tất định ở lập/sửa lịch đa lượt (`M=14` đạt `3/14`...)"* và chiến lược **WO**: *"Sửa triệt để hai lỗi tất định `M=14`, **nâng ngưỡng từ chối ảnh**..."*.
  - `03_chuong3_thiet_ke_phat_trien.md:158`: ghi *"câu hỏi nhắc lại lời dặn cá nhân không khớp mẫu tóm tắt sẽ đi vào nhánh RAG đòi `[n]` (khắc phục ở Chương 5)"*.
  - `03_chuong3_thiet_ke_phat_trien.md:188, 192, 204, 233, 236, 244, 321`: mô tả trạng thái `a27e1087` chưa có ghi chú bổ sung cho cụm nâng cấp hậu kiểm `4135afeb` (`main @ eb0122b1`).
- **Bằng chứng gốc (`4135afeb`, `report_agent/2026-12-09/TONG_HOP_GOI_VA_PA2_HAU_CHUONG4.md:14-41`):**
  1. **Quan trọng nhất — mâu thuẫn SWOT vs thực nghiệm ảnh (`B06a`):** Thực nghiệm đối chứng 4 biến thể siết ngưỡng từ chối ảnh trên `I=36` (`TONG_HOP_GOI_VA_PA2_HAU_CHUONG4.md:29-41`) chứng minh cả 4 phương án đều trượt sàn `Known Top-1 >= 21/24` (`12–20/24`) và tăng trễ p50 lên `2,89–5,32s` (>2×). Do đó hệ thống **giữ nguyên `che_do_tu_choi: mac_dinh`** và trung tính hóa câu ghép `cauGhep` ở `frontend/src/HoiBangAnh.jsx`! Giữ câu *"nâng ngưỡng từ chối ảnh"* trong SWOT là **tự phủ định kết quả thực nghiệm của chính mình**.
  2. **Sửa lịch (`B01–B02`):** Đã vá `_avoid_many_stairs` (`backend/llm/itinerary_v2/planner.py`) → **`0` vi phạm `bac_thang="nhieu"`** trên `M=14` và `315` tổ hợp; bổ sung `nghi_buoi_tu_cau`/`bo_buoi_nghi` (`backend/llm/schedule_edit/parser.py`, `apply.py`), chặn `lam_thay` trước `sua_lich` (`planning_service.py`), miễn trừ Bảo tàng HCM Huế (`freeform_planning.py`) → `M=14` tăng từ **`3/14` lên `8/14`** (`59/66` lượt sạch).
  3. **Trí nhớ hội thoại (`B04`):** Đã vá `_HOI_LAI_LOI_DAN` trong `backend/llm/full_corpus_prompt.py` (`3/3` tuần tự + `5/5` đồng thời, `0` retraction) — không còn là việc "để Chương 5".
  4. **Tra web (`B03`), Đổi mưa & `.docx` (`B05`), Ảnh lỗi & UI (`B06b`, `B07`):** Đã mở `web_gate_open` khi `con_la_y_thieu(ans)` (`backend/llm/assistant_parts/web_gate.py:114`) + vá 3 lỗi `_check_web_prices` (`web_fallback.py:406-421`, paired `1/8 → 7/8`); thống nhất `chon_diem_thay_mua` loại `duyet_thi_duong` khi thay `dai_noi` (`undo.py:67`) + bỏ raw slug `khu` trong `.docx` (`trip_handbook.py`); chặn gửi chữ trần khi ảnh lỗi (`HoiBangAnh.jsx`), mở rộng tìm bài `timBai.js`, sửa icon `<CloudRain>` khi `xs_mua >= 60` (`TrangChu.jsx`), sticky composer mobile (`tl.css`).
- **Đề xuất sửa:** Giữ nguyên các bảng gốc Chương 4 ở mốc đóng băng `a27e1087` (không trộn hai SHA), nhưng cập nhật Tóm tắt (`00_phan_dau:100`), SWOT (`02_chuong2:103,106` — bỏ *"nâng ngưỡng từ chối ảnh"*, thay bằng hướng bổ sung tầng đối chiếu thị giác/vector ảnh tách riêng như CLIP/SigLIP) và thêm 1 đoạn ngắn ở cuối Chương 3 ghi nhận đợt khắc phục hậu kiểm toán (bằng lời thường, không dùng mã `B01–B07`), đồng thời bỏ cụm *"(khắc phục ở Chương 5)"* ở `03_chuong3:158`.

### G2-02. Số vòng lặp công cụ cơ sở trong vận hành thật là `5–6` vòng (không phải `4–6` vòng)
- **Bên B:**
  - `03_chuong3_thiet_ke_phat_trien.md:136`: *"với cơ sở `ASSISTANT_MAX_TURNS = 4` và trần tối đa `MAX_VONG_CONG_CU_TOI_DA = 6` vòng"*.
  - `02_chuong2_tong_quan_ly_thuyet.md:144`, `assets/hinh_3_2.png`, `assets/hinh_3_4.png`: ghi `4–6 vòng`.
- **Bằng chứng gốc:** `backend/core/settings_loader.py:79` đặt `"so_vong_cong_cu": 5` trong `_PRESET_V1`; `backend/llm/generator_openai_full_corpus.py:126` nạp `"max_turns": asst.get("so_vong_cong_cu", ASSISTANT_MAX_TURNS)`; `backend/llm/generation/schemas.py:202-210` cộng thêm công cụ phụ và ghim trần `MAX_VONG_CONG_CU_TOI_DA = 6`. Hằng `ASSISTANT_MAX_TURNS = 4` chỉ là fallback khi khóa cấu hình không được đặt.
- **Đề xuất sửa:** Ghi chính xác: cơ sở cấu hình vận hành `so_vong_cong_cu = 5` (hằng dự phòng `ASSISTANT_MAX_TURNS = 4`), trần tối đa `MAX_VONG_CONG_CU_TOI_DA = 6` vòng (tối đa `so_lan_tim_kho = 3` lượt tìm kho).

### G2-03. Gọi nhầm `27 route decorator` thay vì `26 route decorator + 1 mount tĩnh /static/*`
- **Bên B:** `data/viet_bao_cao_datn/draft_vi/03_chuong3_thiet_ke_phat_trien.md:301`: *"hệ thống định nghĩa tổng cộng 27 route decorator (gồm 24 đường dẫn `/api/*`, đường dẫn gốc `/`, điểm kiểm tra `/health` và nhánh tài nguyên tĩnh `/static/*`)."*
- **Bằng chứng gốc:** Quét toàn bộ `backend/api/**/*.py` cho đúng **26** decorator (`24` `/api/*` + `@app.get("/")` tại `backend/api/app.py:320` + `@router.get("/health")` tại `backend/api/health.py:39`). Riêng `/static/*` được gắn qua `app.mount("/static", FrontendStaticFiles(...))` (`backend/api/app.py:318`), không phải route decorator.
- **Đề xuất sửa:** Sửa thành *"26 route decorator (24 đường dẫn `/api/*`, `/`, `/health`) cùng 1 điểm gắn tài nguyên tĩnh `app.mount("/static")` — tổng 27 đầu vào HTTP (24 đang bật, 3 trả `404`)"*.

### G2-04. Lệch đếm "9 trang SPA / 9 không gian trải nghiệm" nhưng liệt kê 10 trang
- **Bên B:**
  - `03_chuong3_thiet_ke_phat_trien.md:319`: *"Tổ chức theo chín không gian trải nghiệm chính qua hash routing (`route.js`). Gồm: Trang chủ (`#/`), Khám phá và Đọc bài (`#/kham-pha`, `#/kham-pha/bai/<id>`), Bản đồ ba lớp (`#/ban-do`), Chỗ ở (`#/cho-o`), Lên kế hoạch (`#/len-ke-hoach`), Trợ lý hội thoại và Hỏi ảnh (`#/tro-ly`), Sổ tay (`#/so-tay`), trang Lịch chia sẻ chỉ đọc (`#s=<token>`), cùng Giới thiệu (`#/gioi-thieu`) và Theo dõi quản trị (`#/theo-doi`)."* → Đếm danh sách là **10** mục!
  - `assets/hinh_3_1.png` và `assets/hinh_3_2.png` đều gắn nhãn `9 trang SPA` / `9 trang`.
- **Bằng chứng gốc:** `frontend/src/App.jsx:303-365` và `frontend/src/route.js:17-44` có đúng **9 không gian cho du khách** (`trang-chu`, `kham-pha`/`linh-vuc`/`bai`, `ban-do`, `cho-o`, `len-ke-hoach`, `tro-ly`, `so-tay`, `chia-se`, `gioi-thieu`) + **1 trang quản trị** (`theo-doi`) = **10 không gian hoạt động** (chưa tính `chu-de`/`ho-so` đang tắt).
- **Đề xuất sửa:** Thống nhất cách gọi: *"9 không gian cho du khách cùng 1 trang Theo dõi quản trị (tổng 10 trang SPA)"* ở cả văn bản lẫn `hinh_3_1.png`, `hinh_3_2.png`.

### G2-05. Diễn đạt dễ gây hiểu nhầm về `4 sở thích hiển thị` và vai trò `TRAN_PHUT_KHU` trong `xep_v2`
- **Bên B:**
  - `03_chuong3_thiet_ke_phat_trien.md:214` & `assets/hinh_3_5.png`: ghi *"tối đa 4 sở thích hiển thị"*. Thực tế `backend/llm/clarify_form.py:101` đặt `SO_THICH_TOI_DA = 5`, còn `backend/core/settings_loader.py:161` ẩn `chup_anh` nên UI chỉ hiển thị **4 nhóm sở thích** (`di_tich`, `am_thuc`, `thien_nhien`, `le_hoi_nghe_thuat`) và người dùng chọn thoải mái cả 4 (`frontend/src/LenKeHoach.jsx:308`).
  - `03_chuong3_thiet_ke_phat_trien.md:217` & `assets/hinh_3_5.png`: gán `TRAN_PHUT_KHU` (60 phút, `backend/llm/itinerary_v2/catalog.py:20`) vào bước gom cụm của `xep_v2`. Thực tế `planner.py` gom cụm theo `DI_CUM_KE` và ngân sách thời gian `QUY`/`PHUT`; còn `TRAN_PHUT_KHU` được dùng ở `backend/llm/itinerary_v2/validator.py:86, 139` và `backend/llm/schedule_edit/models.py:62` (chặn chặng vượt 60 phút khi kiểm hợp lệ và sửa lịch liên khu).
- **Đề xuất sửa:** Chỉnh diễn đạt thành *"4 sở thích hiển thị (ẩn `chup_anh`, cho phép chọn tự do)"* và tách rõ `TRAN_PHUT_KHU = 60 phút` thuộc tầng kiểm hợp lệ (`validator.py`) & sửa lịch liên khu (`schedule_edit`).

### G2-06. Cơ cấu loại hình lưu trú `136 khách sạn + 40 homestay` cần chú thích theo đúng cột `loai_hinh` trong JSON
- **Bên B:** `01_chuong1:33`, `02_chuong2:133`, `03_chuong3:22, 351`, `assets/hinh_3_10.png` đều ghi *"176 cơ sở (136 khách sạn + 40 homestay)"*.
- **Bằng chứng gốc:** Kiểm đếm `loai_hinh` trên `data/cao_huetripo_homestay_2026-11-30/bang_luu_tru_lich_v8_homestay.json`: `{'Khách sạn': 133, 'Homestay': 40, 'Biệt thự du lịch': 2, 'Khác': 1}`. (136 là nhóm cơ sở lưu trú không phải homestay, khớp cách gọi gọn trong `context_manifest.yaml:39`.)
- **Đề xuất sửa:** Tại Bảng 3.12 (`03_chuong3:351`) chú thích 1 lần: *"176 cơ sở (136 cơ sở khách sạn/lưu trú gồm 133 khách sạn, 2 biệt thự du lịch, 1 loại khác + 40 homestay)"* để chặt chẽ nếu hội đồng kiểm dữ liệu JSON.

### G2-07. Lệch chuẩn APA 7th cho nhóm $\ge 3$ tác giả và thiếu nguồn trích dẫn số liệu đối thủ
- **Bên B:**
  - `06_tai_lieu_tham_khao_apa.md:3` cam kết chuẩn **APA 7th**, nhưng `02_chuong2_tong_quan_ly_thuyet.md:9, 211` liệt kê đủ 3 họ tác giả: *Kelly, Schild và Jafari (2025)*, *Cruz, Jardim và de Castro Neto (2025)*, *Chang, Chang và Lee (2024)*, *Banerjee, Satish và Wörndl (2024)*, *Cormack, Clarke và Büttcher (2009)*.
  - Theo **APA 7th (§8.17)**, tài liệu có từ **3 tác giả trở lên** luôn dùng `et al.` ngay từ lần trích dẫn đầu tiên (trừ trường hợp trùng tác giả đầu + năm cần phân biệt như 2 sách của Kotler năm 2021). Chính Chương 1 (`01_chuong1:19`) đã dùng `et al.` nên Chương 2 đang tự lệch chuẩn với Chương 1.
  - `02_chuong2_tong_quan_ly_thuyet.md:38-39` đưa số liệu cụ thể về đối thủ (*Hue-S hơn 1,3 triệu tài khoản tính đến 04/2026*; *Huế TRIPO ra mắt ngày 31/10/2026*) nhưng **không có trích dẫn APA** trong văn bản và không có trong `06_tai_lieu_tham_khao_apa.md`.
- **Đề xuất sửa:** Chuẩn hóa 5 trích dẫn 3 tác giả ở `02_chuong2:9, 211` sang dạng `et al.` (riêng hai mục Kotler 2021 giữ `Kotler, Bowen, & Baloglu, 2021` và `Kotler, Kartajaya, & Setiawan, 2021` là đúng APA 7th §8.18); bổ sung nguồn chính thống cho số liệu Hue-S và Huế TRIPO vào `02_chuong2` + `06_tai_lieu_tham_khao_apa.md`.

### G2-08. Dấu vết kỹ thuật nội bộ / diễn đạt chưa mượt trên văn bản & sơ đồ (`c0f07a29`, `404/lọc`, `Booking.com`, `khung vàng`)
- **Bên B:**
  - `03_chuong3_thiet_ke_phat_trien.md:321`: dẫn trực tiếp git hash nội bộ `(`c0f07a29`)` trong câu mô tả UX; `a27e1087` lặp 11 lần trong Ch.3 và trên 4 hình (`hinh_3_1`, `3_2`, `3_4`, `3_7`).
  - `assets/hinh_3_1.png`: cột trái ghi `• 404/lọc: 0 đặt phòng, 0 lưu F5` (rất tối nghĩa, dễ bị hiểu lầm thành mã lỗi HTTP 404); chân hình viết *"không có nút Booking.com"* (dù ở dạng phủ định, vẫn đưa tên nền tảng thương mại đã bỏ theo Phần 2 `08/12`).
  - `assets/hinh_3_4.png`: ô cuối viết *"kiểm `du_thong_tin` trước khi xuất khung vàng"* — tuy `frontend/src/tl.css:96` vẫn dùng nền `--warning-bg` cho `.web`, cách gọi *"khung vàng"* mang sắc thái mô tả màu giao diện nội bộ; nên đổi thành *"khối thông tin bổ sung"* cho đồng bộ ngôn ngữ học thuật.
- **Đề xuất sửa:** Chỉ giữ mã đóng băng `a27e1087` 1–2 chỗ cần thiết cho tính tái lập (bỏ `c0f07a29` ở dòng 321 và bỏ SHA khỏi tiêu đề sơ đồ kiến trúc/use case); sửa `404/lọc` → `Ranh giới MVP`, bỏ tên `Booking.com` trên `hinh_3_1.png`, đổi `khung vàng` → `khối thông tin bổ sung` trên `hinh_3_4.png`.

### G2-09. Giải thích chưa rõ hai con số Chromium `17/18` (`16 PASS / 2 PARTIAL`) và `41/42` trong Tóm tắt
- **Bên B:** `00_phan_dau.md:98` viết *"kiểm thử Chromium đạt `17/18` ca phổ thông và `41/42` ca kiểm toán."* (cũng nhắc lại ở `01_chuong1:35`).
- **Bằng chứng gốc:**
  - `report_agent/2026-12-09/TONG_HOP_THUC_NGHIEM_CHUONG4.md:132`: 18 kịch bản mô phỏng UX phổ thông đạt **`16 PASS / 2 PARTIAL / 0 FAIL`** (`17/18` đạt kịch bản khi tính 1 ca PARTIAL nhỏ đạt yêu cầu chính, 1 ca PARTIAL nhận diện ảnh `UX-18` nhầm thực thể) — và tách khỏi sổ Formal.
  - `report_agent/2026-12-09/DOI_CHIEU_CODEX_VA_OPUS_55.md:18`: `41/42` là lượt kiểm thử trình duyệt độc lập ngoài sổ Formal.
- **Đề xuất sửa:** Làm rõ ngắn gọn ở Tóm tắt/Ch.1 (ví dụ *"17/18 ca mô phỏng hành trình phổ thông [16 đạt hoàn toàn, 2 đạt một phần] và 41/42 ca kiểm thử trình duyệt độc lập ngoài sổ Formal"*) để khớp tuyệt đối với Bảng 4.5.

### G2-10. Thiếu liệt kê ngắn phần cờ tắt còn lại & chi tiết AWS `c7i-flex`/`m7i-flex`, `HUE_TRA_WEB`
- **Bên B:**
  - `03_chuong3_thiet_ke_phat_trien.md:24` (Bảng 3.1) chỉ nêu 4 cờ tắt (`lich_trinh`, `tinh_ve_tham_quan`, `today_line`, `so_vet`) trong khi `backend/core/settings_loader.py:96-150` và `HIEN_TRANG.md:15` còn tắt thêm 5 cờ thử nghiệm (`vong_cuoi_chi_viet`, `khoang_cach_trang_thai`, `bo_toi_de_trong`, `siet_tro_chuyen`, `kiem_du_bang_chung`).
  - `assets/hinh_3_6.png` ô Tầng 03 chỉ ghi `EC2 Ubuntu 24.04 (t3a.medium/large)`, thiếu lựa chọn `c7i-flex.large` / `m7i-flex.large` cho AWS Free Plan đã nêu ở `03_chuong3:265` và `deploy/03_mang_va_may_chu/terraform/variables.tf:34, 40`.
  - `deploy/02_dong_goi_va_day_len/docker/compose.yml:43` đặt mặc định `HUE_TRA_WEB: ${HUE_TRA_WEB:-false}` (khác với `settings.yaml:27` `tra_web: true` ở local) — nên mở ngoặc chú thích ở §3.2.6 để tránh cảm giác mâu thuẫn khi giảng viên đọc `compose.yml`.

---

## GIỎ 3 — GỢI Ý NHỎ

1. **G3-01 (`assets/hinh_3_10.png`):** Thiếu dấu cách trong ô `conversations (SQLite WAL)`: `Bật khi setHUE_STATE_DB_PATH` → sửa thành `Bật khi đặt HUE_STATE_DB_PATH`.
2. **G3-02 (`assets/hinh_3_6.png`):** Tên 9 Metric Filters bị rút gọn (`SystemErrors, Retracted, Refusals, CacheHits, WebFallbacks, SoTay, HoSo, Anh`); tên thật trong `deploy/04_giam_sat_va_quan_sat/terraform/main.tf:11-62` là `ChatRequests`, `ChatSystemErrors`, `ChatRetracted`, `ChatRefusals`, `ChatCacheHits`, `ChatWebFallbacks`, `SoTayRequests`, `HoSoRequests`, `AnhRequests`.
3. **G3-03 (Đồng nhất tên sản phẩm):** Văn bản Chương 1–3 dùng `HueRAG` (`00_phan_dau:96`, `01_chuong1:27`, `02_chuong2:47`), nhưng sơ đồ `hinh_3_1.png`, `hinh_3_2.png`, `hinh_3_7.png` dùng `hue_rag`. Khuyến nghị thống nhất `HueRAG` cho tên sản phẩm trên mọi sơ đồ (chỉ dùng `hue_rag` khi chỉ tên repo/container).
4. **G3-04 (`06_tai_lieu_tham_khao_apa.md:15, 19, 51, 53`):** Bỏ số `0` thừa ở ngày/tháng tiếng Việt theo APA 7th (`03 tháng 01` → `3 tháng 1`; `08 tháng 12` → `8 tháng 12`); đồng bộ số hiệu phiên bản `arXiv:2312.10997v5` (dòng 19) với URL cuối (`https://arxiv.org/abs/2312.10997`).
5. **G3-05 (Chính xác hóa nhỏ trong văn bản & hình):**
   - Thống nhất đơn vị dung lượng ảnh: `10 MiB` (`03_chuong3:202`, khớp `10485760` byte tại `backend/core/settings_loader.py:174`) vs `10 MB` (`02_chuong2:136,162`, `03_chuong3:284,309`).
   - Ghi chú nhỏ tại Bảng 3.12 (`03_chuong3:350`): `bang_quan_lich_v5` có `467` dòng (`455` tên quán duy nhất, gồm một số quán có nhiều cơ sở) để tránh thắc mắc về trùng tên.
   - Trên `assets/hinh_3_10.png`, hộp `Bảng bổ trợ (context_manifest.yaml)` hiện chỉ ghi 4 bảng (thiếu `full_corpus_conditions`, và thực tế `backend/config/context_manifest.yaml:1-68` khai báo tập trung cả **9 bảng** = 4 bảng lõi + 5 bảng bổ trợ).

---

## Bảng Đối Chiếu Các Hạng Mục ĐÃ KHỚP (Không Cần Sửa)

| Hạng mục kiểm tra | Tệp B đã kiểm | Bằng chứng gốc trên `main @ eb0122b1` | Kết luận |
|---|---|---|---|
| Tên đề tài, Khoa KHMT — Định hướng KN & ĐMST | `00_phan_dau.md:4-10` | `session_prompt/HIEN_TRANG.md:54` | **KHỚP** |
| Kho tri thức `269` bài / `5` lĩnh vực / `9.540` đoạn | `01_chuong1:33`, `03_chuong3:74,333` | `discover_full_corpus_files`: `269` (`foods:111, travel:64, festivals:40, heritages:39, performing_arts:15`); `HIEN_TRANG.md:13` | **KHỚP** |
| Danh mục 9 công cụ đang bật + 2 công cụ tắt (`lich_trinh`, `tinh_ve_va_gio_tham_quan`) | `03_chuong3:136-150`, `hinh_3_4.png` | `backend/llm/assistant_parts/planning_flow.py:59-160`, `tools_place.py`, `tools_trip.py` | **KHỚP** |
| Nén lược đồ 9 công cụ `8.279 → 5.349` token (`−35,4%`) | `03_chuong3:136` | `session_prompt/CURRENT_HANDOFF.md:180` | **KHỚP** |
| Tra web Serper (`gl=vn, hl=vi, location, num=8`, tối đa 2 query `zip_longest`, `WebSectionOutput(answer, suc_khoe, du_thong_tin)`, lọc PII/SSRF) | `03_chuong3:188-194` | `backend/llm/web_fallback.py:21, 126-175, 248-250`, `web_gate.py:85-95, 214-237`, `generation/schemas.py:39-44` | **KHỚP** |
| Thời tiết Open-Meteo (`16.4637, 107.5909`, timeout `3s`, cache `30` phút, `7` ngày, khuyến cáo NCHMF/112) | `03_chuong3:198` | `backend/llm/weather_forecast.py:22-46` | **KHỚP** |
| Nhận diện ảnh (`JPEG/PNG/WEBP`, `10 MiB`, `40 MP`, `1024 px`, `IMAGE_SEMAPHORE(2)`, xóa EXIF, 55 thực thể) | `03_chuong3:202-204` | `backend/api/routes/images.py:21-23`, `backend/core/settings_loader.py:172-179`, `danh_sach_ten_55.json` (`55`) | **KHỚP** |
| Bộ nhớ `ConversationStore` (`MAX_TURNS=5`, `giu_dap_rut_gon=700`, `TTL=30` phút, `500` phiên, SQLite WAL 2 bảng, không `pickle`, quyền `0700`/`0600`) | `03_chuong3:158, 356-358` | `backend/api/conversations.py:22-24`, `backend/api/app.py:196`, `backend/api/state_sqlite.py:25-41, 151-166` | **KHỚP** |
| Lịch `1–7` ngày, `CanonicalItinerary`, `itinerary_hash` 16 ký tự, `MAX_HANH_DONG=3` và 10 loại hành động | `03_chuong3:214-233` | `backend/llm/itinerary_v2/catalog.py` (`SO_NGAY_TOI_DA=7`), `backend/api/canonical_itinerary.py:203`, `backend/llm/schedule_edit/models.py` | **KHỚP** |
| Xuất `.pptx` (`use_llm: false`, 3 themes, 9 layouts, QR `segno`) & link `#s=` (`v=1`, `zlib` level 9, `base64url`) | `03_chuong3:243-245` | `backend/core/pptx_contract.py:10-68`, `backend/api/share_link.py:24-69`, `backend/config/settings.yaml:24` | **KHỚP** |
| 2 nút chỗ ở (`Tìm giá`, `Xem bản đồ`), bỏ `Booking.com`, tắt `ho_so_chu_de: false` (`3` route trả `404`) | `03_chuong3:22-23, 313, 320` | `frontend/src/TheKhachSan.jsx:138-142`, `TrangBanDo.jsx:149-160`, `settings.yaml:33` | **KHỚP** |
| Thứ tự Middleware (`SecurityHeaders → CrossSitePostGuard → RateLimit`) & `/api/theo_doi` (16 ký tự, 5 sai khóa 15p, 14 ngày) | `03_chuong3:62, 312` | `backend/api/app.py:309-313`, `backend/api/monitoring.py:24-37, 129-160` | **KHỚP** |
| Quy mô bảng dữ liệu (`diem_v17`: 65/39 trường; `bang_quan_lich_v5`: 467/12 trường; `khoang_cach_v1`: 40 gốc/1560 cặp; `su_kien_theo_ngay_v2`: 27; `bang_anh_v10`: 47; `full_corpus_conditions`: 3) | `03_chuong3:348-352` | Kiểm trực tiếp trên 9 tệp JSON thật | **KHỚP** *(trừ G1-01 & G2-06)* |
| Phiên bản thư viện Bảng 3.13 (`Python >=3.13`, `FastAPI >=0.135`, `React 19.3.1`, `Vite 8.3.4`, `Tailwind 4.3.3`, `Leaflet 1.9.4`, `marked 18.1.1`, `dompurify 3.4.17`, `pyvi 0.1.1`, `lunar-vn 1.4.0`, `python-pptx 1.0.2`, `Caddy 2.11.7`...) | `03_chuong3:364-376` | `pyproject.toml:5-43`, `frontend/package.json:8-24`, `deploy/02_dong_goi_va_day_len/docker/compose.yml:86` | **KHỚP 100%** |
| Kiểm khớp danh mục APA (`06_tai_lieu_tham_khao_apa.md` → `00..03`) | `06_tai_lieu_tham_khao_apa.md:1-61` | Toàn bộ `29/29` mục trong `06` đều được trích dẫn trong `01`–`03` (0 mục thừa) | **KHỚP 29/29** *(còn G1-07 & G2-07)* |

---

## Điểm Hội Đồng VKU (Khoa KHMT — Định Hướng KN & ĐMST) Dễ Hỏi Xoáy ở Chương 1–3

1. **Tại sao không dùng luôn `native_hybrid_rrf` thay cho `dense_bm25_rrf`?**
   - *Điểm hở ở Ch.3:* `03_chuong3:84, 88, 120` thừa nhận BM25 trong `dense_bm25_rrf` chỉ xếp hạng lại top-30 của `dense_only` (nên đoạn nào rơi ngoài top-30 dense thì mất hẳn, như ca `R33`), trong khi Qdrant đã lưu sẵn vector thưa và `native_hybrid_rrf` cho `nDCG@10 = 0,7628` (`+0,0188` trên `0,7440`).
   - *Chuẩn bị trả lời & viết chắc hơn:* Nhấn rõ `native_hybrid_rrf` chỉ mới đo ưu thế trên E1 (`R=60`) ở mốc đóng băng (và có `Ctx Evidence Recall Strict = 0,8917`, thấp hơn nhẹ `0,9083` của `dense_bm25_rrf` tại `TONG_HOP_THUC_NGHIEM_CHUONG4.md:65-66`), nên theo kỷ luật thực nghiệm chưa đảo cấu hình sản phẩm khi chưa chạy E2 đầu cuối.
2. **E1 nói `dense_bm25_rrf` thắng (`+0,0398` nDCG@10), nhưng E2 đầu cuối (`n=40`) lại không thắng (thậm chí `Completeness` thấp hơn `-0,175`) — vậy chọn hybrid có mâu thuẫn không?**
   - *Điểm hở ở Tóm tắt (`00_phan_dau:98`) & Ch.3 (`03_chuong3:120`):* Chỉ trích số đẹp của E1 (`+0,0398`) mà không nhắc câu cầu nối trung thực về E2. Hội đồng đọc sang Chương 4 sẽ xoáy ngay tính nhất quán.
   - *Gợi ý:* Nhấn rõ vai trò bổ trợ của vòng lặp `tim_kho` (giảm độ nhạy đầu cuối trước khác biệt thứ hạng ban đầu ở `n=40`), và sự cần thiết của kiểm định cỡ mẫu lớn hơn + cân bằng thứ tự AB/BA.
3. **Toán học Bảng 2.1 (`6,3 triệu → 7,5 triệu` mà ghi `+27,5%`):**
   - Đã nêu ở **G1-06** — hội đồng chắc chắn kiểm tra chéo bảng số thị trường đầu báo cáo. Phải giải thích rõ gốc chốt 2025.
4. **Kiến trúc tất định `CanonicalItinerary` được nhấn mạnh là đóng góp chính, vậy sao Tóm tắt và SWOT vẫn để `3/14` (`21,4%`)?**
   - *Điểm hở:* Nếu không cập nhật kết quả hậu vá PA2 (`3/14 → 8/14` strict PASS, `59/66` lượt sạch, `0` vi phạm `bac_thang="nhieu"` qua 315 tổ hợp, và giải thích minh bạch 4/6 ca còn lại là chủ đích giữ hợp đồng `thay_bi_chan`), hội đồng sẽ nghi ngờ giá trị cốt lõi của kiến trúc lập lịch lai.
5. **Đối đầu thế nào với `Huế TRIPO` (chính quyền thành phố ra mắt 31/10/2026) và `Hue-S` (>1,3 triệu tài khoản)?**
   - *Góc KN & ĐMST:* Hội đồng sẽ hỏi vì sao khách sạn/homestay chịu trả phí B2B SaaS cho một sản phẩm không có vé điện tử, không đặt phòng, không lưu lịch qua F5. Cần sắc nét hơn ở `02_chuong2:59, 106` về *tính nhúng white-label* cho từng khách sạn/homestay (tùy biến kho gợi ý quanh vị trí cơ sở, hỏi đáp văn hóa kiểm chứng NLI, đổi mưa tức thì, xuất `.pptx`/`.docx` mang thương hiệu khách sạn cho khách check-in).
6. **Chi phí `$0,000645/lượt` và Prompt Cache `84,77%` có giữ được khi ra thị trường thực tế không?**
   - *Điểm hở ở `01_chuong1:81` & `02_chuong2:174` (`BR-02` `< $0,001`/lượt):* `84,77%` đạt được trong đợt chạy tuần tự liên tục trên 1 máy (cửa sổ TTL Prompt Cache ấm liên tục) và chỉ tính riêng tuyến kho; còn tuyến web tốn `$0,00215/lượt` (`TONG_HOP_THUC_NGHIEM_CHUONG4.md:145`). Hội đồng KN & ĐMST sẽ hỏi ngay bài toán *unit economics* khi lưu lượng thưa (cache lạnh) hoặc tỷ lệ hỏi web tăng lên 25–30%.
7. **Vì sao không lưu lịch trình vào `localStorage` của trình duyệt (vẫn 0-PII trên server, không cần tài khoản)?**
   - *Điểm hở ở `03_chuong3:50`:* Giải thích *"lịch không được lưu qua tải lại trang vì hệ thống không có tài khoản người dùng"* dễ bị phản biện vì `localStorage` chạy hoàn toàn phía client không cần tài khoản. Cần giải thích rõ lý do thiết kế thật (tránh lệch trạng thái giữa bộ nhớ phiên server `ConversationStore`/khóa `lich_rev` với trình duyệt sau F5 hoặc khi dùng chung máy, và đã có đường chia sẻ không trạng thái `#s=...` để lưu/mở lại tức thì).
8. **Rủi ro phụ thuộc đơn mô hình (`gpt-6-luna` cho cả 8 vai trò) và khả năng mở rộng bảo trì kho (269 bài + 4 bảng JSON):**
   - Hội đồng sẽ hỏi: (a) nếu đổi nhà cung cấp/model, các prompt và Structured Output (`WebSectionOutput`, `SuaLichOutputToiHoiBo`) có vỡ không (chỉ đổi 1 dòng `provider` trong `settings.yaml` có thực sự đủ?); (b) 467 quán ăn (422 từ OSM) và 176 chỗ ở sẽ được cập nhật ra sao khi quán đóng cửa theo mùa mà không làm lệch đồng bộ giữa 4 bảng JSON và 269 bài Markdown?
