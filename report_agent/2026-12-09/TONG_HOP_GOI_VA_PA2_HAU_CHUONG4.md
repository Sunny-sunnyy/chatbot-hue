# Tổng Hợp Gói Vá Phương Án 2 Hậu Chương 4 (`B01 – B07`) — Hệ Thống `hue_rag`

- **Thời điểm chốt (`date`):** `19:58 09/12/2026 (+07:00)`
- **Mốc so sánh:** Baseline Chương 4 đóng băng `a27e1087` (bản gốc `tables_4_1_to_4_8.json` giữ nguyên bất biến SHA-256 `d60e6d5ca64a...`) ↔ Gói vá Phương án 2 (`29` tệp, `+983 / -209`, tích hợp từ `fix-pa2-planner`, `fix-pa2-chat-web`, `fix-pa2-vision-ui`).
- **Kiểm toán độc lập trước khi gộp `main`:** `@reviewer` (`gemini-4-neon-high`, ngữ cảnh trắng) chốt **`APPROVED`** (`0` mục Giỏ 1 `blocker`/`major`, `2` nợ cũ Giỏ 2, `3` ghi chú nhỏ Giỏ 3) tại `report_agent/2026-12-09/reviewer_goi_va_pa2_audit.md`.
- **Thư mục hiện vật kiểm chứng riêng (tách tuyệt đối khỏi `data/thuc_nghiem_chuong4_2026-12-09/`):** `data/kiem_chung_goi_va_pa2_2026-12-09/`.

---

## 1. Bảng Đối Chiếu Trước (`a27e1087`) ↔ Sau Gói Vá Phương Án 2 (`B01 – B07`)

| Cụm | Vấn đề lộ ra từ Chương 4 + Codex + Opus 5.5 | Thay đổi đã triển khai | Trước (`a27e1087`) | Sau Phương án 2 (bằng chứng chạy thật) |
|---|---|---|---|---|
| **B01** | Người lớn tuổi / trẻ em vẫn bị xếp điểm `bac_thang="nhieu"` (`6/14` phiên `M=14`, `15` lượt vi phạm) | `_avoid_many_stairs` (`planner.py`) tìm xuyên `pool_all` và trả `None` thay vì fallback về điểm cũ; `_can_use_daytime(..., han_che=...)` + `_xep_toi` chặn xếp tự động điểm nhiều bậc khi `han_che=True` | `15` vi phạm `bac_thang="nhieu"` trong `M=14` | **`0` vi phạm** trên toàn bộ `M=14` sống `:8016` và **`0` vi phạm / `0` ngày rỗng** qua **`315` tổ hợp** vét cạn `1–7` ngày × `han_che` (`@reviewer`) |
| **B02** | `M_06 t3` chặn nhầm Bảo tàng HCM Huế là `ngoai_hue`; `M_09 t2` `sua_lich` nuốt yêu cầu đặt hộ `lam_thay`; `M_09 t3` & `M_13 t4` báo `da_co_trong_lich` khi dời điểm; câu *"chiều ngày 2 cho bà nghỉ ở khách sạn"* không bỏ buổi | (a) `co_dia_danh_ngoai_hue` miễn trừ Bảo tàng/Di tích HCM tại Huế (`freeform_planning.py`); (b) kiểm `lam_thay` trước `sua_lich` (`planning_service.py`); (c) dời điểm đã có sang buổi đích mà giữ nguyên hợp đồng `thay_bi_chan` (`schedule_edit/apply.py`); (d) thêm `nghi_buoi_tu_cau` + `bo_buoi_nghi` (`parser.py`, `apply.py`, `planning_service.py`) | `M=14`: **`3/14` (21,43%)** strict PASS · `47/66` (71,21%) lượt sạch | `M=14` trên `:8016`: **`8/14` (57,14%)** strict PASS · **`59/66` (89,39%)** lượt sạch · `16/16` export PASS · `M_09 t2` `lam_thay` PASS · `M_13 t4` PASS · `M_06 t3` không còn bị chặn `ngoai_hue` · `B02_nghi_buoi` xóa sạch chiều ngày 2 (`kinh_thanh → []`), giữ nguyên ngày 1, `0` điểm nhiều bậc |
| **B03** | Tra web bị loại `22/27` lượt (Formal) & `23/24` (Opus); câu taxi sân bay Phú Bài không mở `web_gate`; lỗi parser giá web (`title`, dải giá hỗn hợp, VND viết liền) | Mở `web_gate` khi `con_la_y_thieu` (`web_gate.py`, ẩn bong bóng tạm `streaming.py`); vá 3 lỗi `_check_web_prices` (`web_fallback.py`); tinh gọn `TU_WEB_LUAT_GPT6` (`full_corpus_prompt.py`) | Paired probe `web_probe_b03.json`: `co_muc` **`1/8`** (`khong_tin_cay` `6/8`) | Paired probe (`$0,042329`): `co_muc` **`7/8 (+6/8)`**, `khong_tin_cay` **`0/8`**, sàn `Q_UNANS_01..06` **`0/6` bịa** · Live `:8016` SSE: **`4/4`** web động (`PA2_PHU_BAI`, `Q_DYN_07`, `Q_WEB_01`, `Q_WEB_11`) trả `co_muc`, **`2/2`** `Q_UNANS` trả `khong_tin_cay`, **`0` `transient_exposure`** |
| **B04** | Hỏi lại lời dặn cá nhân (*"Tôi đã nói đi cùng ai và kiêng gì?"*) bị thu hồi trích dẫn (`Codex C01`) | Mở rộng `la_cau_tom_tat_hoi_thoai` (`_HOI_LAI_LOI_DAN`) + `TOM_TAT_HOI_THOAI_INSTRUCTIONS` (`full_corpus_prompt.py`), khóa chặt `if not history: return False` và câu hỏi sự kiện mới | Bị thu hồi hoặc trả lời né trích dẫn | Live `:8016`: **`3/3` chuỗi tuần tự** + **`5/5` phiên đồng thời cô lập** (`0` retraction, `0` rò chéo phiên); `@reviewer` probe `10/10` xác nhận không nới lỏng trích dẫn câu hỏi kiến thức Huế |
| **B05** | Đổi mưa trên Đại Nội lệch giữa gợi ý (`Duyệt Thị Đường`) vs nút đổi (`Bảo tàng Cổ vật`); mất `gio`/`cau_muc`; xuất `.docx` rò slug `loi_do_thi_hai_bo_song_huong` | Dùng chung `chon_diem_thay_mua` loại `duyet_thi_duong` khi thay `dai_noi` (`planning_service.py`, `undo.py`); cập nhật `gio` + trả đủ `cau_muc`; `trip_handbook.py` ánh xạ `khu` qua `TEN_KHU` | Lệch điểm đổi mưa, rò slug thô trong `.docx` | Live `:8016`: `POST /api/lich/doi_mua` HTTP `200` đổi `dai_noi → bao_tang_co_vat`, cập nhật `gio="8:00 – 10:30"` & `cau_muc`; quét toàn bộ `.docx` xuất từ `M=14`: **`0` raw slug** |
| **B06a** | Nhận diện ảnh `unknown_giong_ma_khong_phai` (`I30/I31/I32`) chỉ từ chối `1/4`; câu nghi vấn *"chùa này ở Huế hả?"* bị đóng khung khẳng định | Thực nghiệm đối chứng `4` biến thể trên `I=36` (`vision_ablation_I36.json`, `$0,049208`) → **giữ `che_do_tu_choi: mac_dinh`** đúng luật sàn `run-experiment`; trung tính hóa `cauGhep` trong `HoiBangAnh.jsx` | `cauGhep` gắn khẳng định cứng khiến LLM đáp *"Đúng, đây là Chùa Từ Hiếu"* | Giữ nguyên `Known Top-1 = 22/24 (91,67%)` & p50 `2,16s`; trên Chromium thật, `I30` (Chùa Bái Đính) + *"Chùa này ở Huế hả?"* đáp cẩn trọng: *"Nếu ảnh là Chùa Từ Hiếu thì đúng, chùa nằm ở phường Thủy Xuân… ở giữa rừng thông, có khe nước chảy quanh"* để người dùng tự đối chiếu |
| **B06b & B07** | Ảnh lỗi bấm Enter vẫn gửi chữ trần; Khám phá tìm *"bánh bèo"* ra 0 bài; trùng nút `×` tìm kiếm; icon nắng dù mưa `>= 60%`; Mobile thanh nhập chat chưa dính | `HoiBangAnh.jsx` chặn `gui()` khi `phase === "loi"` kèm `role="alert"`; `timBai.js` tìm thêm `tom_tat`/`mo_ta`/`chu_de`/`nhan`/`tu_khoa` sau ưu tiên tiêu đề; `TrangChu.jsx` `<CloudRain>` khi `xs_mua >= 60`; ẩn `-webkit-search-cancel-button` (`co.css`, `kp.css`); `overflow-x: clip` + sticky composer (`index.css`, `tl.css`) | `"bánh bèo"` `0` bài; gửi lọt chữ trần; lặp nút `×`; tràn/không sticky mobile | Chromium thật (`1536×695` & `390×844`): **`0` request `/api/chat/stream`** khi thẻ lỗi ảnh đang mở (hiện `role="alert"`, bấm `"Gõ tên"` đóng sạch); Khám phá *"bánh bèo"* ra **`3` bài**; `0/5` route mobile tràn ngang; composer `position: sticky` trong khung nhìn; **`0 pageerror`** |

> **Giải thích minh bạch `6` phiên chưa `PASS` tuyệt đối trong `M=14` sau PA2 (`8/14` strict PASS, `59/66` lượt sạch):**
> - `M_02 t1` (`1` phiên): lỗi đọc khóa của script `independent_verifier.py` bản Chương 4 (kiểm `lln.get("thieu_ngay")` thay vì `lln.get("trang_thai") == "thieu_ngay"` — thực tế API trả đúng `trang_thai = "thieu_ngay"`).
> - `M_03 t2`, `M_05 t3` (kéo theo `t4`), `M_06 t3`, `M_11 t3` (`4` phiên): chủ đích giữ hợp đồng `thay_bi_chan` (`test_schedule_edit_add.py`) — không tự ghi đè điểm đang có trong buổi đích khi người dùng chỉ yêu cầu "thêm" mà chưa nói "thay". Riêng `M_06 t3` đã thoát hẳn lỗi `ngoai_hue` cũ.
> - `M_09 t3` (`1` phiên): chuyển thành công `bao_tang_co_vat` từ Ngày 3 sang chiều Ngày 5 nên verifier Chương 4 báo `edit_locality_broken_day_3` (vốn giả định thao tác thêm không bao giờ rút điểm khỏi ngày gốc).

---

## 2. Kết Quả Thực Nghiệm So Sánh 4 Biến Thể Nhận Diện Ảnh (`B06a`, `I = 36`)

*Tiêu chí khóa trước (`run-experiment`, `data/kiem_chung_goi_va_pa2_2026-12-09/vision_ablation_I36.json`): Sàn bắt buộc **`Known Top-1 >= 21/24`** · Chỉ số quyết định **`Unknown CR >= 10/12`** và **`giong_ma_khong_phai >= 3/4`** · Chi phí toàn bộ 4 nhánh thử: **`$0,049208 USD`**.*

| Biến thể (`che_do_tu_choi`) | Known Top-1 (`/24`) | Known False Reject | Unknown Reject (`/12`) | `giong_ma_khong_phai` (`/4`) | Độ trễ p50 / p95 (ms) | Chi phí đo (USD) | Đạt Sàn + Quyết định? |
|---|---:|---:|---:|---:|---:|---:|---|
| **`mac_dinh` (Baseline giữ lại)** | **`22/24 (91,67%)`** | `0` | `8/12 (66,67%)` | `1/4` | **`2.155,7 / 6.617,0`** | *(tái dùng Ch.4)* | Đạt Sàn · Chưa đạt Unknown |
| `confidence_gate` | `12/24 (50,00%)` | `10` | `12/12 (100%)` | `4/4` | `2.892,2 / 8.593,1` | `$0,008575` | **Trượt Sàn (-9 ảnh)** |
| `doi_chieu_mau` | `18/24 (75,00%)` | `3` | `10/12 (83,33%)` | `3/4` | `4.232,4 / 9.948,6` | `$0,012901` | **Trượt Sàn (-3 ảnh)** |
| `doi_chieu_mau_v2` | `20/24 (83,33%)` | `1` | `11/12 (91,67%)` | `3/4` | `4.837,7 / 14.334,9` | `$0,011934` | **Trượt Sàn (-1 ảnh, trễ `>2×`)** |
| `doi_chieu_mau_v3` | `18/24 (75,00%)` | `2` | `9/12 (75,00%)` | `2/4` | `5.324,5 / 17.592,1` | `$0,015798` | **Trượt cả 2** |

**Kết luận thực nghiệm:** Không biến thể chặt nào đồng thời giữ được sàn `Known Top-1 >= 21/24` và đạt ngưỡng từ chối `Unknown >= 10/12` (tốt nhất là `doi_chieu_mau_v2` hụt `1` ảnh Known và đội p50 lên `4,84s`, p95 lên `14,33s`). Tuân thủ kỷ luật `run-experiment`, hệ thống **giữ nguyên `che_do_tu_choi: mac_dinh`** trong `backend/config/settings.yaml` và `backend/llm/image_recognition.py`, đồng thời xử lý đúng chỗ rủi ro người dùng tại lớp UI (`cauGhep` trung tính trong `HoiBangAnh.jsx`).

---

## 3. Kiểm Định Tích Hợp & Đối Soát Chi Phí Thực Chi Phương Án 2

- **Kiểm thử tự động trên mã đã gộp `main`:**
  - Build giao diện sản phẩm `cd frontend && npm run build`: **`✓ built in 766ms`** (`1.988` modules).
  - Kiểm nhanh `bash scripts/check_fast.sh`: **`ruff` All checks passed + `28 passed in 13.18s`**.
  - Bộ unit test tích hợp `11` tệp liên quan PA2: **`441 passed, 0 failed in 49.85s`**.
  - Kiểm toán độc lập `@reviewer`: **`APPROVED` (`0` Giỏ 1)**, xác minh độc lập `315` tổ hợp `B01`, `10/10` probe `B04`, `7` ca `B02a`, `9` ca `B02d`, `6` ca `B03`, và đối chiếu raw `application_8016.log`.
- **Chi phí API đối soát 100% từ JSON & `application_8016.log` (`pa2_cost_reconciliation.json`):**
  - Thực nghiệm cặp `B03` (`web_probe_b03.json`): **`$0,042329`**
  - Ablation 4 biến thể ảnh `I=36` (`vision_ablation_I36.json`): **`$0,049208`**
  - Kiểm chứng sống trọn gói trên `:8016` (`88` `chat_metrics`, `5` `anh_metrics`, `2` `so_tay`, `10` Serper): **`$0,066941`** *(formula)* / **`$0,066821`** *(recorded)*
  - **Tổng thực chi toàn bộ Phương án 2:** **`$0,158478 USD`** *(formula)* / **`$0,158358 USD`** *(recorded)* — tiết kiệm, có đầy đủ log đối soát.
