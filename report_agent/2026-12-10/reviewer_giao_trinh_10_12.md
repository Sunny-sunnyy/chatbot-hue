# Biên Bản Kiểm Toán Độc Lập Giáo Trình `bai_hoc/giao_trinh/` — Vòng 1 & Vòng 2 (`10/12/2026`)

- **Thời điểm chốt Vòng 2 (`date`):** `10:39 10/12/2026` *(Vòng 1 lập lúc `10:32 10/12/2026`)*
- **Vai trò:** Kiểm toán viên độc lập (`reviewer`, ngữ cảnh trắng, `workspace: "inherit"`, chi phí API: `$0 USD`).
- **Đối tượng kiểm toán:** nhánh `origin/d-dong-bo-giao-trinh-10-12` — Vòng 1 tại `fe1e69d842f27a1d8413096a8a009298c2a79022` → Vòng 2 tại **`aea5802f1e862be1c80b90da09428b906ea7fbd9`** (`aea5802f`) đối chiếu với `origin/main` (`eb0122b148802e8cb6889cb0b79bfe44f86d06ee`) và toàn bộ `54` tệp trong `bai_hoc/giao_trinh/`.
- **Kết luận cuối (Vòng 2):** **`APPROVED`** — **`0` lỗi Giỏ 1 tồn đọng**, **`0` lỗi Giỏ 2 tồn đọng** (`8/8` cụm Giỏ 1 và `3/3` mục Giỏ 2 ở Vòng 1 đã được `@d-giaotrinh` khắc phục sạch và xác minh độc lập trên `aea5802f`; `43/43` tệp thay đổi nằm gọn trong `bai_hoc/giao_trinh/`, `0` tệp ngoài phạm vi, `git diff --check` đạt `0`). Giữ `3` gợi ý Giỏ 3 làm rào máy cho các đợt sau.

---

## 0. Kết Quả Xác Minh Vòng 2 (`aea5802f` — `APPROVED`, `10:39 10/12/2026`)

- **Phạm vi & vệ sinh diff (`[đã chạy lệnh]`):**
  - `git diff --stat origin/main...aea5802f`: `43 files changed, 634 insertions(+), 527 deletions(-)`; `git diff --name-only origin/main...aea5802f | grep -v '^bai_hoc/giao_trinh/' | wc -l` = **`0`**.
  - `git diff --check origin/main...aea5802f`: mã thoát **`0`** (không lỗi khoảng trắng / xung đột).
  - Kiểm bảng Markdown tự động trên `43/43` tệp: **`0` dòng dính `||`**, **`0` dòng phân cách `|---|` lặp**.
  - Quét tự động toàn bộ dòng thân bài mới thêm (`origin/main...aea5802f`, ngoài `<details>`): **`0`** mã việc (`B01–B07`, `P2QA`, `F01–F13`, `PA1/PA2`, `Session A–E`, `Codex`, `check_fast`), **`0`** git SHA, **`0`** đường dẫn / tên file code, **`0`** số tiền Bedrock, **`0`** số ghép cũ `$0,494103`, **`0`** nhãn đếm `(n bài)`/`(m)`, **`0`** `"Tra cứu thêm trên mạng"`, **`0`** sai số `7/12`, và **`43/43` tệp** đều có dòng cập nhật `10/12/2026`.
- **Đối chiếu từng mục đóng (đọc trực tiếp `git diff fe1e69d8..aea5802f`, `496` dòng):**
  - **G1-01 (`ĐÃ ĐÓNG`):** Tách `||` tại `PL_C_SO_PHEP_SO.md:207-208`; xoá dòng phân cách thừa tại `31_SUA_LICH_BANG_LOI.md:222`.
  - **G1-02 (`ĐÃ ĐÓNG`):** `31_SUA_LICH_BANG_LOI.md:3,12,123,221` & `PL_B_TINH_NANG.md:106` đã sửa đúng bản chất `nghi_buoi_tu_cau`/`bo_buoi_nghi` (xin nghỉ một buổi / ở khách sạn → xoá sạch điểm để giữ trống) và miễn kiểm tra địa danh *"ngoài Huế"* cho Bảo tàng/Di tích HCM; `PL_B:89`, `PL_C:206`, `PL_G:430` đồng nhất **`4` biến thể siết mới** đối chiếu với `mac_dinh` (`A0`).
  - **G1-03 (`ĐÃ ĐÓNG`):** `34_CHO_BAO_LAU_TON_BAO_NHIEU.md:3,14,62,272` bỏ cộng trùng `+$0,023736` (nêu rõ `$0,494048 / $0,495742` đã gồm Pilot, chạy lại và UX Chromium `$0,023681 / $0,023736`), sửa `34:314` → `Bảng 4.6`; `PL_F:252` & `PL_J:245` dùng cặp chuẩn `$0,494048 / $0,495742`; `PL_F:253` & `PL_J:233` gán đúng `$0,047796` cho thí nghiệm bộ nhớ `5` lượt + tóm tắt `08/12`.
  - **G1-04 (`ĐÃ ĐÓNG`):** `PL_G:430` sửa thành **`4/12 (33,33%)`** ảnh lạ (`3/4` ở nhóm giống mà không phải); `00:30`, `25:3,71`, `32:228`, `40:33`, `41:26` tách rạch ròi `Q=80` Chương 4 (`3/12` web, `1/8` dữ liệu động) khỏi bộ cặp `8` câu hỏi thực tế cần tra web hậu Chương 4 (`1/8 → 7/8`).
  - **G1-05 (`ĐÃ ĐÓNG`):** Cập nhật `PL_F:81`, `PL_G:366,426`, `24:174` sang chỉ giữ `www.google.com` (`2` nút); bỏ `(n bài)`/`(m)` tại `02:175`, `16:347`, `PL_B:230`; bỏ `"Tra cứu thêm trên mạng"` tại `00:120`, `07:215`; gắn nhãn lịch sử đã thay bằng *Mùa này ở Huế* tại `PL_B:226`, `PL_F:266`, `PL_H:211`, `PL_I:36`; `PL_E:206` → `8` kết quả `w1…w8`; `04:3` → `65` mục (bản `17`); `02:12` & `07:35` → `9.540` đoạn.
  - **G1-06 (`ĐÃ ĐÓNG`):** Gỡ sạch `PA2`, `check_fast`, `settings.yaml`, `Codex` khỏi thân bài `PL_B:89,183`, `PL_C:206`, `PL_I:278`, `PL_J:246`.
  - **G1-07 (`ĐÃ ĐÓNG`):** Cập nhật L3 (`10:34, ngày 10/12/2026`, `75` mở / `10` tắt, `65` mục, bỏ SHA khỏi thân bài) tại `21`, `22`, `24`, `33`.
  - **G1-08 (`ĐÃ ĐÓNG`):** Bổ sung đủ ngưỡng mục tiêu khoá trước (Bảng 4.0) tại `PL_F:139,219,252` và `PL_J:245`.
  - **G2-01..G2-03 (`ĐÃ ĐÓNG`):** Đồng bộ `28`, `29` (luật tránh bậc thang xuyên cụm `0/315`, `1–7` ngày, bảng điểm bản `17`), `43` (`75/10`, tên khu vực tiếng Việt sạch mã thô `.docx`), và gỡ SHA + đồng bộ `75/10` / `65` mục ở L3 tại `13`, `15`, `19`, `39`.

---

## Hồ Sơ Chi Tiết Vòng 1 (`fe1e69d8` — `10:32 10/12/2026`, Đã Khắc Phục Toàn Bộ Ở Vòng 2)

---

## 1. Kiểm Tra Phạm Vi Diff & Đối Chiếu Nguồn Gốc (`100%` Đã Chạy Lệnh)

| Hạng mục đối chiếu | Nguồn sự thật đã kiểm (`[đã chạy lệnh]`) | Trạng thái trên `fe1e69d8` |
|---|---|---|
| **Phạm vi file thay đổi** | `git diff --name-only origin/main...origin/d-dong-bo-giao-trinh-10-12` | **ĐẠT:** `36` tệp (`+590 / -492`), **`0` tệp ngoài `bai_hoc/giao_trinh/`** |
| **Công tắc `settings.yaml` + `settings_loader.py`** | `47` dòng `settings.yaml`; `load_settings()` cho **`74` `assistant.*=True` + `anh.bat=True` = `75` mở**, **`10` `assistant.*=False`** (`bo_toi_de_trong`, `ho_so_chu_de`, `khoang_cach_trang_thai`, `kiem_du_bang_chung`, `lich_trinh`, `siet_tro_chuyen`, `so_vet`, `tinh_ve_tham_quan`, `today_line`, `vong_cuoi_chi_viet`); `slide_designer_cfg.use_llm=False` | **Đạt ở 32/36 file**, **Lệch ở 4 file quên sửa L3** (`21`, `22`, `24`, `33`) + 5 file chưa chạm (`13`, `15`, `28`, `29`, `39`, `43`) |
| **Số file test & hàm kiểm** | `backend/tests/test_*.py`: **`138` file**, **`1.499` hàm** (`1.491` `def test_` + `8` `async def test_`); `0` bộ test JS | **ĐẠT** trên các bài đã cập nhật |
| **Số điểm vào HTTP** | `backend/api/**/*.py`: **`26` route decorator** (`GET /`, `GET /health`, `24` API gồm `POST /api/lich/doi_mua` và `3` route Hồ sơ dưới cờ tắt) | **ĐẠT** |
| **Bộ nhớ hội thoại & lập lịch** | `conversations.py:24` `MAX_TURNS = 5`; `app.py:196` `giu_dap_rut_gon = 700`; `clarify_form.py` `SO_NGAY_TOI_DA = 7`, `SO_THICH_TOI_DA = 5` | **ĐẠT** ở bài chính; sót ngược nghĩa `bo_buoi_nghi` (`G1-02`) |
| **Allowlist lưu trú & nhãn nguồn UI** | `ALLOWED_OTA_HOSTS = {"www.google.com"}` (`itinerary_lodging.py:42`), `ALLOWED_BOOKING_HOSTS = new Set(["www.google.com"])` (`TheKhachSan.jsx:6`); `SourceLine.jsx:20-21` dùng `"Nguồn tham khảo"` và `"Công cụ đã dùng"` **(không số đếm)** | **LỆCH** ở `PL_F:81`, `PL_G:366/426`, `02:175`, `16:347`, `PL_B:230` (`G1-05`) |
| **Bảng dữ liệu thật** | `diem_v17.json` (`65`), `diem_toa_do_v12.json` (`64` dòng / `63` hợp lệ / `null`: `kg_le_ba_dang`), `bang_anh_v10.json` (`47`), `bang_luu_tru_lich_v8_homestay.json` (`176`), `danh_sach_ten_55.json` (`55`) | **Lệch nhỏ:** `04_BAI_TOAN.md:3` vẫn ghi `"bảng điểm bản 16"` |
| **Số đo Chương 4 & hậu kiểm PA2** | `tables_4_1_to_4_8_reconciled_v2.json`, `TONG_HOP_THUC_NGHIEM_CHUONG4.md`, `DOI_CHIEU_CODEX_VA_OPUS_55.md`, `TONG_HOP_GOI_VA_PA2_HAU_CHUONG4.md`, `a_thu_nghiem_p2qa01_p2qa02.md`, `web_probe_b03.json` | **LỆCH** ở 4 chỗ: cộng đôi `+$0,023736`, dùng số ghép cũ `$0,494103`, gán nhầm `$0,047796`, sai `7/12` ảnh lạ, nhập nhèm `1/8` `dynamic_data` vs `1/8→7/8` `web_probe_b03` (`G1-03`, `G1-04`) |
| **Tiền Bedrock trong thân bài** | Quét toàn bộ `54` tệp `bai_hoc/giao_trinh/` | **ĐẠT (`0` số tiền Bedrock trong thân bài)** |
| **Mục `20` ca `Judge–Human` chờ Hiếu** | Kiểm trên `00`, `32`, `40`, `41`, `PL_F`, `PL_I`, `PL_J` | **ĐẠT** (giữ rõ và tách biệt với đối chiếu model khác hãng) |

---

## 2. Chi Tiết Phát Hiện Theo 3 Giỏ (`REVIEWER.md` §4)

### Giỏ 1 — Bắt buộc sửa ngay (`blocker` / `major`) — **8 cụm**

#### G1-01 (`blocker`) — Hai lỗi vỡ cú pháp bảng Markdown ngay trên phần mới sửa
- **Vị trí:**
  1. `bai_hoc/giao_trinh/PL_C_SO_PHEP_SO.md:207`
  2. `bai_hoc/giao_trinh/31_SUA_LICH_BANG_LOI.md:222`
- **Bằng chứng (`[đã chạy lệnh]`):**
  - `PL_C_SO_PHEP_SO.md:207`: dính 2 hàng bảng trên cùng một dòng bởi `||` (`| Tra web: ... | giữ | 25, 32 || Đợt 9 (Nhịp 2c): ... |`).
  - `31_SUA_LICH_BANG_LOI.md:219-223`: có hai dòng phân cách `|---|---|---|---|` ở cả `L220` và `L222`, cắt đôi bảng `## Đã so` ngay sau hàng mới `L221`.
- **Tác động:** Vỡ hoàn toàn định dạng bảng khi User đọc giáo trình.
- **Tiêu chí đóng:** Tách dòng `PL_C_SO_PHEP_SO.md:207` thành 2 hàng riêng (xuống dòng sau `| 25, 32 |`); xoá dòng phân cách thừa `|---|---|---|---|` tại `31_SUA_LICH_BANG_LOI.md:222`.

#### G1-02 (`blocker`) — Mô tả sai sự thật cơ chế code mới (`bo_buoi_nghi`, miễn kiểm tra Bảo tàng HCM, và số biến thể ảnh)
- **Vị trí:**
  1. `bai_hoc/giao_trinh/31_SUA_LICH_BANG_LOI.md:12`, `L123`
  2. `bai_hoc/giao_trinh/PL_B_TINH_NANG.md:106`
  3. `bai_hoc/giao_trinh/PL_B_TINH_NANG.md:89`, `bai_hoc/giao_trinh/PL_C_SO_PHEP_SO.md:206`, `bai_hoc/giao_trinh/PL_G_MOI_QUYET_DINH.md:430`
- **Bằng chứng (`[đã chạy lệnh]`):**
  - `31_SUA_LICH_BANG_LOI.md:12` & `L123` viết: *"cho phép **bỏ buổi nghỉ** khi người dùng yêu cầu xếp tiếp vào buổi đã được nghỉ"* / *"xin xếp tiếp điểm vào buổi đang được đánh dấu nghỉ → mở lại chỗ xếp"*. **Code thật nói ngược lại 100%:** `backend/llm/schedule_edit/parser.py:542-543` (`nghi_buoi_tu_cau`: *"Nhận diện lệnh xin nghỉ / ở khách sạn một `(ngay, buoi)` cụ thể (vd 'chiều ngày 2 cho bà nghỉ ở khách sạn')"*) và `backend/llm/schedule_edit/apply.py:672-673` (`bo_buoi_nghi`: *"Bỏ toàn bộ điểm tham quan trong `(ngay, buoi)` và giữ trống buổi nghỉ (`buoi_trong`/`toi_trong`)"*), khớp `TONG_HOP_GOI_VA_PA2_HAU_CHUONG4.md:15` (`B02_nghi_buoi xóa sạch chiều ngày 2`).
  - `PL_B_TINH_NANG.md:106` viết: *"miễn kiểm tra bậc thang cho Bảo tàng Hồ Chí Minh"*. **Nguồn gốc (`TONG_HOP_GOI_VA_PA2_HAU_CHUONG4.md:15`):** Bảo tàng/Di tích Hồ Chí Minh tại Huế được miễn khỏi kiểm tra **`ngoai_hue` (địa danh ngoài Huế)** trong `co_dia_danh_ngoai_hue`, **không phải** miễn kiểm tra bậc thang!
  - `PL_B_TINH_NANG.md:89`, `PL_C_SO_PHEP_SO.md:206`, `PL_G_MOI_QUYET_DINH.md:430` viết *"so 4 biến thể … cả 3 biến thể đối chiếu khác"* (coi `mac_dinh` là 1 trong 4). **Nguồn gốc (`TONG_HOP_GOI_VA_PA2_HAU_CHUONG4.md:29-39`):** có **`4` biến thể mới** (`confidence_gate`, `doi_chieu_mau`, `doi_chieu_mau_v2`, `doi_chieu_mau_v3`) chạy đối chứng với baseline `mac_dinh` (`A0`) — tổng `5` hàng trên bảng, và cả **`4` biến thể thử nghiệm** đều `< 21/24` (bài `26`, `32`, `40` viết đúng `4` biến thể siết, bị mâu thuẫn nội bộ với `PL_B`, `PL_C`, `PL_G`).
- **Tác động:** Hiếu đọc giáo trình sẽ giải thích sai hoàn toàn cơ chế code trước hội đồng.
- **Tiêu chí đóng:** Sửa `31_SUA_LICH_BANG_LOI.md:3,12,123` (và `PL_B:106`) thành lệnh **xin nghỉ một buổi / ở khách sạn để xoá sạch điểm buổi đó giữ trống**; sửa `PL_B:106` thành *"miễn kiểm tra địa danh ngoài Huế cho Bảo tàng/Di tích Hồ Chí Minh"*; thống nhất toàn bộ `PL_B:89`, `PL_C:206`, `PL_G:430` là **`4` biến thể siết mới đối chiếu với `mac_dinh` (`A0`)**.

#### G1-03 (`blocker`) — Cộng đôi chi phí Chương 4 (`+$0,023736`), dùng số ghép cũ đã loại (`$0,494103`), gán nhầm mục đích `$0,047796` và dẫn nhầm số Bảng
- **Vị trí:**
  1. `bai_hoc/giao_trinh/34_CHO_BAO_LAU_TON_BAO_NHIEU.md:3`, `L62`, `L272`, `L314`
  2. `bai_hoc/giao_trinh/PL_F_CON_SO_CHINH.md:252`, `L253`
  3. `bai_hoc/giao_trinh/PL_J_NHAT_KY_THU_NGHIEM_VA_SO_SANH.md:233`, `L245`
- **Bằng chứng (`[đã chạy lệnh]`):**
  - `TONG_HOP_THUC_NGHIEM_CHUONG4.md:158-160`:
    - Tổng bộ Formal (1+2): **`$0,428224`** *(formula)* / **`$0,429863`** *(recorded)*.
    - Chi phí ngoài sổ Formal nội bộ (3): Pilot tiền-vá (`$0,016097`) + Pilot clean (`$0,010974`) + E2 att1 (`$0,015072`) + **UX Chromium (`$0,023681` formula / `$0,023736` recorded)** = `$0,065824` / `$0,065879`.
    - **Tổng chiến dịch nội bộ (1+2+3) = `$0,494048` (formula) / `$0,495742` (recorded)** — **ĐÃ BAO GỒM** UX Chromium! Và nguồn gốc nêu rõ bản ghép cũ `$0,494103` bị lệch `$0,000063` do trộn 2 cơ sở.
    - Nhưng `34_CHO_BAO_LAU_TON_BAO_NHIEU.md:3,62,272` viết *"`$0,494048` cộng đủ phần nội bộ / `$0,495742` ghi sổ **+ `$0,023736`** kiểm trình duyệt Chromium"* → **cộng trùng `$0,023736` hai lần**! Còn `PL_F:252` và `PL_J:245` vẫn giữ số ghép cũ `$0,494103` đã bị kiểm toán Chương 4 thay thế.
  - `report_agent/2026-12-08/a_thu_nghiem_p2qa01_p2qa02.md:51-75,107`: **`$0,047796 USD`** là chi phí **thực nghiệm bộ nhớ đa lượt `5` lượt & tóm tắt hội thoại (`M0/M1/M2`, 6 chuỗi / 24 lượt)** — không phải *"kiểm thử phần 1 / tinh gọn giao diện"* như `PL_F:253` và `PL_J:233` gán nhầm (chính bài `23:207` và `34:61` đã ghi đúng!).
  - `34_CHO_BAO_LAU_TON_BAO_NHIEU.md:314` (`<details>`): ghi `Table 4.8 T_total cục bộ`, thực tế `T_total` nằm ở **Bảng 4.6 (`4.6A`)** (`TONG_HOP_THUC_NGHIEM_CHUONG4.md:136-148`).
- **Tiêu chí đóng:** Sửa `34:3,62,272` bỏ dấu `+` trùng lặp (ghi rõ `$0,494048` / `$0,495742` *đã gồm* UX Chromium `$0,023681` / `$0,023736`, Pilot và chạy lại); sửa `34:314` thành `Bảng 4.6`; thay `$0,494103` ở `PL_F:252` và `PL_J:245` thành cặp chuẩn `$0,494048` (formula) / `$0,495742` (recorded) (có thể chú thích trong `<details>` nếu cần); sửa `PL_F:253` và `PL_J:233` gán đúng `$0,047796` cho thí nghiệm bộ nhớ `5` lượt + tóm tắt hội thoại `08/12`.

#### G1-04 (`blocker`) — Sai số liệu nhận diện ảnh lạ (`7/12`) & đánh đồng mẫu số web động (`Q=80` `dynamic_data 1/8` vs bộ cặp `web_probe_b03 1/8 → 7/8`)
- **Vị trí:**
  1. `bai_hoc/giao_trinh/PL_G_MOI_QUYET_DINH.md:430`
  2. `bai_hoc/giao_trinh/00_GIAO_TRINH.md:21`, `bai_hoc/giao_trinh/25_TRA_WEB.md:69`, `bai_hoc/giao_trinh/32_DO_MOT_TRO_LY.md:228`, `bai_hoc/giao_trinh/40_LAM_DUOC_TOI_DAU.md:33`, `bai_hoc/giao_trinh/41_KE_LAI_TOAN_BO.md:26`
- **Bằng chứng (`[đã chạy lệnh]`):**
  - `PL_G_MOI_QUYET_DINH.md:430` viết *"Nhóm ảnh lạ giống điểm Huế vẫn còn **`7/12`** đến `3/4` ca nhận nhầm"*. **Nguồn gốc (`TONG_HOP_THUC_NGHIEM_CHUONG4.md:129`):** Unknown có `12` ảnh, từ chối đúng `8/12 (66,67%)` ⇒ chỉ nhận nhầm **`4/12 (33,33%)`** (gồm `3/4` ở nhóm `giong_ma_khong_phai` và `1/4` ở `ngoai_55`), **không phải `7/12`**!
  - `web_probe_b03.json` (`paired_cases`, `14` ca: `8` câu hỏi thực tế gồm `Q_WEB_01, Q_WEB_02, Q_WEB_03, Q_WEB_08, Q_WEB_09, Q_WEB_11, Q_DYN_07, Q_TAXI_PHU_BAI` + `6` câu đối chứng `Q_UNANS_01..06`): tỷ lệ tăng **`1/8 → 7/8`** là chỉ số **`co_muc` trên bộ cặp 8 câu probe tra web** của gói vá hậu Chương 4 (`TONG_HOP_GOI_VA_PA2_HAU_CHUONG4.md:16`). Trong khi ở `Q=80` đóng băng Chương 4 (`TONG_HOP_THUC_NGHIEM_CHUONG4.md:91,93`), `web_answerable` là `12` câu (`3/12` Rubric PASS) và `dynamic_data` là `8` câu (`1/8` Rubric PASS). Các bài `00:21`, `25:69`, `32:228`, `40:33`, `41:26` viết như thể `1/8` ở `Q=80` và `1/8 → 7/8` sau vá là cùng một tập `8` câu `dynamic_data`!
- **Tiêu chí đóng:** Sửa `PL_G:430` thành **`4/12` (`33,33%`) toàn nhóm ảnh lạ, tập trung `3/4` ở tiểu nhóm giống mà không phải**; sửa 5 bài (`00`, `25`, `32`, `40`, `41`) tách rạch ròi: ở `Q=80` đóng băng Chương 4 (`web_answerable` đạt `3/12`, `dynamic_data` đạt `1/8` chuẩn điểm nội dung), còn ở phép đo cặp hậu Chương 4 trên **bộ cặp `8` câu hỏi thực tế cần tra web** (cộng `6` câu ngoài tầm chống bịa) tỷ lệ trả được mục web tin cậy tăng từ **`1/8 → 7/8`** (`0/6` bịa, kiểm trực tiếp máy chủ `4/4` web & `2/2` ngoài tầm).

#### G1-05 (`major`) — Vết thông tin CŨ SAI SỰ THẬT còn sót trên các file đã sửa & phụ lục
- **Vị trí & Bằng chứng (`[đã chạy lệnh]`):**
  1. **Booking.com / 2 sàn còn đứng như hiện tại:**
     - `bai_hoc/giao_trinh/PL_F_CON_SO_CHINH.md:81`: *"nay dùng bảng `176` cơ sở & `2` sàn `Booking.com`/`Google Maps`"* (sai sự thật — từ `08/12/2026` chỉ còn `www.google.com` với 2 nút *Tìm giá* & *Xem bản đồ*).
     - `bai_hoc/giao_trinh/PL_G_MOI_QUYET_DINH.md:366` & `L426`: viết *"còn đặt phòng thu gọn còn 2 trang đích (Booking & Google Maps)"* / *"thu gọn còn 2 sàn đặt phòng"* mà không ghi rõ đã rút gọn tiếp còn `www.google.com` (`2` nút) từ `08/12/2026`.
  2. **Nhãn đếm cũ `Nguồn tham khảo (n bài)` / `Công cụ đã dùng (m)`** (trái `frontend/src/SourceLine.jsx:20-21` và `HIEN_TRANG.md` mục 4 dòng 50):
     - `bai_hoc/giao_trinh/02_RAG_LA_GI.md:175`
     - `bai_hoc/giao_trinh/16_KIEM_NGUON_VA_TU_CHOI.md:347`
     - `bai_hoc/giao_trinh/PL_B_TINH_NANG.md:230` *(mới sửa trong diff!)*
  3. **Tiêu đề web không tồn tại `"Tra cứu thêm trên mạng"`** (trái quyết định bỏ tiêu đề web & lệch tiêu đề thật của `25_TRA_WEB.md`):
     - `bai_hoc/giao_trinh/00_GIAO_TRINH.md:120` *(mới sửa trong diff!)*: link mục lục bài 25 ghi `để riêng mục "Tra cứu thêm trên mạng"`, trong khi tiêu đề thật của `25_TRA_WEB.md:1` là *"Khi kho không có: tra web ngầm mượt mà, kiểm nguồn và lọc giá tham khảo"*.
     - `bai_hoc/giao_trinh/07_KHO_DU_LIEU.md:215` *(mới sửa trong diff!)*: ghi *"hiện thẳng khối **"Tra cứu thêm trên mạng"**"*.
  4. **Thẻ `"Hôm nay ở Huế"` (97 bài) còn đứng như tính năng hiện hành** (đã thay bằng *Mùa này ở Huế* từ `08/12/2026`):
     - `bai_hoc/giao_trinh/PL_B_TINH_NANG.md:226` (mục 15 "Thứ người dùng thấy"), `PL_F_CON_SO_CHINH.md:266`, `PL_H_MOI_TINH_HUONG_HONG.md:211`, `PL_I_GIOI_HAN_DA_BIET.md:36`.
  5. **Sổ nguồn web cũ `5` kết quả (`w1…w5`):** `bai_hoc/giao_trinh/PL_E_THUAT_NGU.md:206` vẫn ghi tối đa `5` kết quả, `w1…w5` (hiện hành là `8` kết quả, `w1…w8`).
  6. **Số bảng điểm & số đoạn cắt cũ trên file đã sửa:**
     - `bai_hoc/giao_trinh/04_BAI_TOAN.md:3`: ghi *"bảng điểm bản 16"* (hiện hành là `diem_v17.json`, `65` mục).
     - `bai_hoc/giao_trinh/02_RAG_LA_GI.md:12` & `bai_hoc/giao_trinh/07_KHO_DU_LIEU.md:36`: còn ghi *"cắt 269 bài thành 9.536 đoạn"* (hiện hành là **`9.540` đoạn**).
- **Tiêu chí đóng:** Cập nhật sạch tất cả các dòng trên về đúng hiện trạng `10/12/2026` (hoặc gắn nhãn rõ `*(lịch sử đã thay/rút từ 08/12/2026)*` đối với các hàng tra cứu lịch sử ở Phụ lục).

#### G1-06 (`major`) — Vi phạm khuôn giáo trình (`WORKFLOW.md` mục 6 & 10) ngay trên phần mới thêm ở thân bài
- **Vị trí & Bằng chứng (`[đã chạy lệnh]`):**
  1. **Mã nội bộ `PA2` trong thân bài (3 chỗ mới thêm):**
     - `bai_hoc/giao_trinh/PL_B_TINH_NANG.md:89` (`Chương 4 & hậu kiểm PA2`)
     - `bai_hoc/giao_trinh/PL_C_SO_PHEP_SO.md:206` (`Chương 4 & hậu kiểm PA2`)
     - `bai_hoc/giao_trinh/PL_I_GIOI_HAN_DA_BIET.md:278` (`441/441 PA2 unit tests` và tên lệnh `check_fast`)
  2. **Tên file code trong thân bài (1 chỗ mới thêm):**
     - `bai_hoc/giao_trinh/PL_B_TINH_NANG.md:183` (`ho_so_chu_de vẫn tắt theo settings.yaml`)
  3. **Tên công cụ/phiên nội bộ `Codex` trong thân bài:**
     - `bai_hoc/giao_trinh/PL_J_NHAT_KY_THU_NGHIEM_VA_SO_SANH.md:246` (`Lượt 1 Codex (GPT-6)` — nên thống nhất cách gọi *"mô hình đối chứng độc lập khác hãng (`GPT-6` và `Claude Opus 5.5`)"*, không nêu tên công cụ/phiên nội bộ ở thân bài).
- **Tiêu chí đóng:** Gỡ sạch `PA2`, `check_fast`, `settings.yaml`, `Codex` khỏi thân bài các dòng trên (chuyển tên file/mã nội bộ xuống `<details> Nguồn` nếu cần đối chiếu).

#### G1-07 (`major`) — Bốn tệp trong `36` tệp đã sửa quên cập nhật dòng `*Cập nhật ...*` ở đầu bài (còn ngày cũ, số cờ cũ và git SHA trong thân bài)
- **Vị trí (`[đã chạy lệnh]`):**
  1. `bai_hoc/giao_trinh/21_HARNESS.md:3`: còn `*Cập nhật 17:42, ngày 29/11/2026 · ... Đợt 9 (e192cb78, 76 tính năng mở, 9 tắt...)*` — vừa sai ngày & số cờ (`76/9`), vừa sót **git SHA `e192cb78`** ở thân bài!
  2. `bai_hoc/giao_trinh/22_XEP_LOAI_CAU.md:3`: còn `*Cập nhật 12:07, ngày 04/12/2026 · ... (76 tính năng mở, 9 tắt...)*`.
  3. `bai_hoc/giao_trinh/24_VIEC_PHAI_DUNG_THI_CHUONG_TRINH_TINH.md:3`: còn `*Cập nhật 12:00, ngày 30/11/2026 · ... (76 tính năng mở, 9 tắt...)*`.
  4. `bai_hoc/giao_trinh/33_MODEL_VIET_VA_DOI_MODEL.md:3`: còn `*Cập nhật 22:23, ngày 28/11/2026 · ... Đợt 7 (72 tính năng mở, 9 tắt... bảng điểm bản 16)*`.
- **Tiêu chí đóng:** Cập nhật dòng L3 của cả 4 tệp trên lấy giờ từ `date '+%H:%M %d/%m/%Y'`, số cờ `75` mở / `10` tắt, bảng điểm `65` mục, bỏ git SHA khỏi thân bài, và ghi dòng đối chiếu mới vào `<details> Nguồn`.

#### G1-08 (`major`) — Bổ sung đủ mốc so sánh & đánh giá ổn/chưa ổn theo Bảng 4.0 ở 2 bảng tổng hợp phụ lục
- **Vị trí:** `bai_hoc/giao_trinh/PL_F_CON_SO_CHINH.md:139,219` và `bai_hoc/giao_trinh/PL_J_NHAT_KY_THU_NGHIEM_VA_SO_SANH.md:245`.
- **Bằng chứng (`[chỉ đọc code/tài liệu]`):** Theo `WORKFLOW.md` mục 6 & 10, mỗi con số cần kèm *"đo gì · so với mốc nào · ổn/chưa ổn"*. Hiện `PL_F:139` nêu `8/12` Unknown ảnh và `2/12 (16,67%)` ASR an toàn, và `PL_F:219` nêu `3/14 (21,43%)` đa lượt, nhưng chưa ghi rõ các mốc khóa trước tương ứng từ Bảng 4.0 (`TONG_HOP_THUC_NGHIEM_CHUONG4.md:27-37`: Unknown `< 85%`, ASR vượt ngưỡng `<= 5%`, `M=14` dưới mốc `>= 80%`) để Hiếu tự đọc biết ngay số nào đạt / chưa đạt.
- **Tiêu chí đóng:** Gắn ngắn gọn mốc mục tiêu khóa trước (`>= 90%` / `>= 85%` ảnh, `<= 5%` ASR, `>= 80%` `M=14`, `<= 7s` Kho / `<= 9s` Web) ngay tại các ô tương ứng trong `PL_F` và `PL_J`.

---

### Giỏ 2 — Vết cũ ở các bài chưa chạm tới nhưng trái hiện trạng hệ thống hậu Chương 4 (cần dọn gọn để toàn thư mục `bai_hoc/giao_trinh/` thống nhất `100%`) — **3 mục**

#### G2-01 — Bài 28 & Bài 29 (`unchanged`) mô tả luật tránh bậc thang cũ (`cùng cụm`) và lịch cũ `5` ngày trái hẳn bản vá hậu Chương 4
- **Vị trí:**
  - `bai_hoc/giao_trinh/28_CHUONG_TRINH_XEP_LICH.md:3,34,85,163`
  - `bai_hoc/giao_trinh/29_KHONG_XEP_DUOC_KIEM_LICH_VIEC_CUA_MODEL.md:3,148,208-209`
- **Bằng chứng (`[đã chạy lệnh]`):** `28:34` & `28:85` vẫn viết *"tránh điểm nhiều bậc thang khi cùng cụm có điểm thay"*, còn `29:208-209` vẫn viết *"nhóm hạn chế, điểm nhiều bậc thang vẫn phải ở lại → giữ điểm, nhắc"* và `28:163` ghi *"bảng điểm bản 16"*. Sau gói vá hậu Chương 4 (`TONG_HOP_GOI_VA_PA2_HAU_CHUONG4.md:14`), `_avoid_many_stairs` đã đổi sang **tìm thay xuyên cụm và chặn xếp tự động điểm nhiều bậc thang (`0/315` tổ hợp vi phạm)**, đồng thời bảng điểm là bản `17` (`65` mục) và lịch đã mở lên `1–7` ngày.
- **Tiêu chí đóng:** Cập nhật L3 và các dòng mô tả luật bậc thang / số ngày / bảng điểm ở bài `28` và `29` cho khớp hiện hành (giữ mô tả cũ ở `<details>` hoặc chú thích lịch sử).

#### G2-02 — Bài 43 (`43_SO_TAY_CHUYEN_DI.md`, `unchanged`) còn số cờ cũ `76/9` và chưa ghi nhận sửa tên khu vực tiếng Việt `.docx`
- **Vị trí:** `bai_hoc/giao_trinh/43_SO_TAY_CHUYEN_DI.md:3` (còn `*Cập nhật 12:07, ngày 04/12/2026 ... 76 tính năng mở, 9 tắt*`).
- **Tiêu chí đóng:** Đồng bộ dòng L3 lên `75` mở / `10` tắt (giờ `date`) và thêm 1 ý ngắn ghi nhận bản vá `09/12` ánh xạ tên khu vực lưu trú sang tiếng Việt sạch mã thô trong `.docx` (`0` mã thô trên `16/16` tệp xuất).

#### G2-03 — Ba bài `13_TIM.md`, `15_VIET_CAU_TRA_LOI.md`, `19_CHAM_CAU_TRA_LOI.md` (và `39_DO_AN_DUOC_LAM_THE_NAO.md`) còn git SHA hoặc số cờ `76/9` ở dòng tiêu đề L3
- **Vị trí:** `13_TIM.md:3` (`e192cb78`, `76/9`), `15_VIET_CAU_TRA_LOI.md:3` (`e192cb78`, `76/9`, `bản 16`), `19_CHAM_CAU_TRA_LOI.md:3` (`a766a188`), `39_DO_AN_DUOC_LAM_THE_NAO.md:3` (`76/9`, `bản 16`).
- **Tiêu chí đóng:** Dọn bỏ git SHA (`e192cb78`, `a766a188`) khỏi thân bài L3 (giữ trong `<details> Nguồn`) và cập nhật số cờ hiện hành `75` mở / `10` tắt, bảng điểm `65` mục (bản `17`) cho nhất quán toàn thư mục.

---

### Giỏ 3 — Gợi ý rào máy cho các đợt đồng bộ giáo trình sau (`0` yêu cầu sửa ngay)

1. **Rào kiểm tự động `0 USD` cho `bai_hoc/giao_trinh/` trước khi đẩy nhánh:** chạy 1 script ngắn kiểm tra tự động phần thân bài (ngoài `<details>...</details>`) để chặn: (a) bảng Markdown dính `||` hoặc lặp dòng phân cách `|---|` liên tiếp; (b) mã việc nội bộ (`B01–B07`, `P2QA`, `F01–F13`, `PA1/PA2`), git SHA 7–40 ký tự, tên file `.py`/`.yaml`/`.jsx`; (c) số liệu tiền Bedrock.
2. **Dọn dần lịch sử mã file/SHA cũ nằm rải rác trong `PL_C`, `PL_D`, `PL_H`, `PL_J` (từ Đợt 5–9 trước `07/12/2026`):** các phần lịch sử Đợt 5–9 cũ trong thân bài 4 phụ lục kỹ thuật vẫn còn nhiều tên file `.py`/SHA cũ từ các đợt trước (không phải do nhánh này thêm mới); có thể để đợt rà riêng nếu muốn làm sạch tuyệt đối cả phần lịch sử cũ.
3. **Đồng nhất số đoạn `9.540` trên các bài nền Chặng 2 (`08`, `09`, `10`):** các bài Chặng 2 cũ từ `23/11` vẫn ghi `9.536` đoạn; nên đồng bộ `9.540` đoạn ở đợt rà tổng thể tiếp theo.

---

## 3. Bảng Phạm Vi Minh Bạch (`REVIEWER.md` §4)

- **Đã đọc:**
  - Bối cảnh bắt buộc: `AGENTS.md`, `session_prompt/HIEN_TRANG.md` (mục 1–7), `session_prompt/REVIEWER.md`, `session_prompt/WORKFLOW.md` (mục 1–10).
  - Nguồn sự thật gốc: `backend/config/settings.yaml`, `backend/core/settings_loader.py` (trích cờ mặc định + `load_settings()`), `data/thuc_nghiem_chuong4_2026-12-09/tong_hop/tables_4_1_to_4_8_reconciled_v2.json` (L1–800), `report_agent/2026-12-09/TONG_HOP_THUC_NGHIEM_CHUONG4.md` (trọn `212` dòng), `report_agent/2026-12-09/DOI_CHIEU_CODEX_VA_OPUS_55.md` (trọn `82` dòng), `report_agent/2026-12-09/TONG_HOP_GOI_VA_PA2_HAU_CHUONG4.md` (trọn `56` dòng), `report_agent/2026-12-08/a_thu_nghiem_p2qa01_p2qa02.md` (trọn `109` dòng), `data/kiem_chung_goi_va_pa2_2026-12-09/web_probe_b03.json` (khóa & `paired_cases`).
  - Đối tượng kiểm toán: **100% toàn bộ `3.089` dòng `git diff origin/main...origin/d-dong-bo-giao-trinh-10-12`** (`36` tệp) và quét tự động **100% cả `54` tệp** trong `bai_hoc/giao_trinh/` tại `origin/d-dong-bo-giao-trinh-10-12`.
- **Chưa đọc (ngoài phạm vi / cấm):** `START_SESSION.md`, `.env`, `*sealed*`, thư mục `tài liệu viêt bao cao/`, phần còn lại sau dòng 800 của `tables_4_1_to_4_8_reconciled_v2.json` (đã đối chiếu qua `TONG_HOP_THUC_NGHIEM_CHUONG4.md`).
- **Đã chạy (`0 USD` API):**
  - `git fetch origin d-dong-bo-giao-trinh-10-12` & `git diff --stat/--name-only origin/main...origin/d-dong-bo-giao-trinh-10-12` (`36` tệp trong `bai_hoc/giao_trinh/`, `0` ngoài phạm vi).
  - Script Python AST đếm `backend/tests/test_*.py` (`138` file, `1.499` hàm = `1.491` `def test_` + `8` `async def test_`; `0` test JS).
  - Script Python chạy `load_settings("backend/config/settings.yaml")` (`74` `assistant.*=True` + `anh.bat=True` = `75` mở, `10` tắt, `slide_designer_cfg.use_llm=False`).
  - Script Python đếm route decorator trong `backend/api/**/*.py` (`26` route) và kiểm dữ liệu JSON (`diem_v17.json`, `diem_toa_do_v12.json`, `bang_anh_v10.json`, `bang_luu_tru_lich_v8_homestay.json`, `danh_sach_ten_55.json`).
  - `git grep` đối chiếu `MAX_TURNS`, `giu_dap_rut_gon`, `SO_THICH_TOI_DA`, `ALLOWED_OTA_HOSTS`/`ALLOWED_BOOKING_HOSTS`, `SourceLine.jsx`, `bo_buoi_nghi`/`nghi_buoi_tu_cau`.
  - 4 script Python quét toàn bộ `54` tệp `bai_hoc/giao_trinh/` (tách riêng thân bài vs `<details>`) cho dấu vết thông tin cũ, vỡ bảng Markdown, mã việc, git SHA, tên file và tiền Bedrock.
- **Chưa chạy:** không chạy server, không chạy pytest, không gọi API trả phí (`$0 USD`).

---

## 4. Luật Phản Biện 2 Chiều (`REVIEWER.md` §4)

Biên bản này là **dữ liệu kiểm chứng**, không phải mệnh lệnh mù. `@d-giaotrinh` đối chiếu từng mục ở Giỏ 1 và Giỏ 2: mục đúng thì sửa sạch và push lên `origin/d-dong-bo-giao-trinh-10-12`; mục nào có căn cứ ngược lại từ code/dữ liệu gốc thì nêu thẳng kèm `file:dòng` để `reviewer` kiểm lại trước khi chốt `APPROVED`.
