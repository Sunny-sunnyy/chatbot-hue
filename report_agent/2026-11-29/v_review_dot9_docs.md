# Review: Giáo trình Đợt 9 (`p26-d-giao-trinh-dot9 @ 698ebf96f7dd34bf0442a56b5a8b3455393f812f`)

Decision: ready_for_user_confirmation
Người kiểm: verifier (Review chéo độc lập Đợt 9)
Date: 18:13 29/11/2026
Canonical guide: `/home/minhhieu/hue_rag/data/dot9_chuan_bi_2026-11-29/KE_HOACH_DOT9.md` (`sha256: 3766922397f0`)
Target: `p26-d-giao-trinh-dot9 @ 66821293a6d363d3fbdb3569f7881de6cba5dce3` (so với `main @ e192cb78290987cbac6b46b3f943faacaa541647`; sửa tiếp từ `698ebf96`)

## 1. Phạm vi đã review

- Kiểm tra phạm vi diff `git diff --stat e192cb78..698ebf96`: đúng **37 file**, 100% nằm trong `bai_hoc/giao_trinh/` (`+354 / -161`), `git diff --check`: thoát `0`.
- Trích xuất bản `698ebf96` ra `/tmp/hr_v_dot9_docs` (đã xoá sạch sau khi kiểm), rà toàn bộ `bai_hoc/giao_trinh/*.md`:
  - Kiểm `\bcờ\b` (không phân biệt hoa/thường): **`0` hit**.
  - Kiểm đếm số hàng dữ liệu thực tế ở `PL_A`..`PL_J` (`PL_A` 209, `PL_B` 156, `PL_C` 296 hàng ở 7 bảng chặng + 8 hàng bảng tổng = 304, `PL_E` 246 + 222, `PL_F` 226, `PL_G` 368, `PL_H` 224, `PL_I` 230 + 8, `PL_J` 50 qua 4 bảng chính).
  - Kiểm tra `"chưa kiểm"`, quy tắc tin nhiều ý (`16`, `23`, `PL_I`), và đối chiếu toàn bộ số liệu / hằng số / lời dặn Đợt 9 với `DEM_ALIAS_0D.md`, `DEM_NHIP2BC_0D.md`, `KIEM_DINH_NHIP1.md`, `KIEM_DINH_NHIP2B.md`, `HERMES_AGENT_PHAN_TICH.md` §4, `gửi chatgpt/2026-11-29/KET_QUA_6_2_SOL_SAU_DOT8.md` §5 và mã nguồn trên `main @ e192cb78` (`settings.yaml`, `chat.jsx`, `LichV2.jsx`, `lap_lich_tu_do.py`, `xuat.py`, `so_tay.py`, `luu_tru_lich.py`, `quan_lich.py`, `goi_y_luu_tru.py`, `ops/preflight.py`, 5 file test Đợt 9/UI).

## 2. Findings

### `major-1`: `PL_I_GIOI_HAN_DA_BIET.md:88` ghi sai khổ Playwright Đợt 9 (`1280×800` thay vì `1536×695`)
- **Vị trí:** `bai_hoc/giao_trinh/PL_I_GIOI_HAN_DA_BIET.md:88`.
- **Yêu cầu liên quan:** Mọi con số kiểm định Đợt 9 trong giáo trình phải khớp tuyệt đối báo cáo kiểm định thật (`KIEM_DINH_NHIP1.md`, `KIEM_DINH_NHIP2B.md`).
- **Bằng chứng:** `PL_I_GIOI_HAN_DA_BIET.md:88` ghi: ``4 lượt Playwright `1280×800` + `390×844` sạch``. Trong khi cả `KIEM_DINH_NHIP1.md` §3 (dòng 34) lẫn `KIEM_DINH_NHIP2B.md` §3 (dòng 61) đều chạy trên hai khổ **`1536×695` (Desktop) & `390×844` (Mobile)** (khớp các bài `00`, `27`, `38`, `PL_J`).
- **Tác động:** Hiếu đọc `PL_I` khi ôn bảo vệ có thể báo nhầm kích thước màn hình đã kiểm thử ở Đợt 9.
- **Tiêu chí đóng:** Sửa `1280×800` thành **`1536×695`** ở `PL_I_GIOI_HAN_DA_BIET.md:88` (và kiểm lại rõ số lượt/khổ khớp `KIEM_DINH_NHIP1.md` & `KIEM_DINH_NHIP2B.md`).

### `major-2`: `41_KE_LAI_TOAN_BO.md:104` vẫn trích nguyên văn chuỗi UI cũ `"Theo danh mục, chưa kiểm giá / phòng trống."`
- **Vị trí:** `bai_hoc/giao_trinh/41_KE_LAI_TOAN_BO.md:104` (khối `<details> Nguồn`).
- **Yêu cầu liên quan:** Nhánh Đợt 9 yêu cầu không còn chỗ nào tả UI hiện tại vẫn mang nhãn `"chưa kiểm"`.
- **Bằng chứng:** `41_KE_LAI_TOAN_BO.md:104` (file nằm trong 37 file đã sửa của nhánh) vẫn giữ: ``"Theo danh mục, chưa kiểm giá / phòng trống." `chat.jsx` dòng 629``. Trên `main @ e192cb78`, `frontend/src/chat.jsx:745` đã đổi thành `"Theo danh mục lưu trú. Xem giá và phòng còn trống trên trang đặt phòng."`.
- **Tác động:** Lệch lời giải thích nguyên văn UI hiện tại trong bài tổng hợp `41`.
- **Tiêu chí đóng:** Cập nhật trích dẫn ở `41_KE_LAI_TOAN_BO.md:104` khớp `frontend/src/chat.jsx:745` (hoặc ghi rõ nhãn cũ trước Đợt 9 và nhãn mới Đợt 9).

### `minor-1`: `PL_G_MOI_QUYET_DINH.md:29` còn diễn đạt UI cũ cho mục web
- **Vị trí:** `bai_hoc/giao_trinh/PL_G_MOI_QUYET_DINH.md:29`.
- **Bằng chứng:** Cột `Cái giá` viết *"chỉ có mục web chưa kiểm, mở đầu bằng câu dẫn sang mục web (mục web trắng thì trang giữ câu từ chối)"*, trong khi từ 25/11 đã ẩn câu dẫn lặp khi mục web có nội dung và Đợt 9 bỏ nhãn `"chưa kiểm"` sang **"Tham khảo thêm từ web"**.
- **Tiêu chí đóng (nên sửa cùng lượt):** Đổi sang **"Tham khảo thêm từ web"** (và ghi đúng việc ẩn câu từ chối phía trên khi mục web có nội dung).

### `minor-2`: Dấu phẩy hàng nghìn ở `1,464 passed` chưa thống nhất định dạng Việt
- **Vị trí:** `bai_hoc/giao_trinh/38_BO_TEST.md:3`, `40_LAM_DUOC_TOI_DAU.md:3`, `41_KE_LAI_TOAN_BO.md:145`.
- **Bằng chứng:** Ba chỗ trên viết ``1,464 passed`` (dấu phẩy), trong khi `00_GIAO_TRINH.md`, `38_BO_TEST.md:260`, `PL_F`, `PL_I`, `PL_J` đều dùng `1.464 passed`.
- **Tiêu chí đóng (nên sửa cùng lượt):** Thống nhất `1.464 passed`.

## 3. Các phần đã kiểm đạt (khớp hệ thống thật `e192cb78`)

- **Đếm tính năng `76` mở / `9` tắt:** khớp `backend/config/settings.yaml` (`75` `True` + `9` `False` dưới `assistant:`, cộng `anh.bat: True` = `76/9`, `noi_khac_tu_choi: True` giải thích khớp chênh `74` của `AssistantFlags` + `slide_designer_cfg.use_llm`).
- **Quy tắc câu nhiều ý (`02`, `04`, `16`, `23`, `PL_G`):** đã sửa rõ câu nhiều ý trả phần kho có và ghi rõ phần kho thiếu, không mở web khi đã trả được một phần.
- **Số liệu Đợt 9 (`00`, `13`, `16`, `25`, `27`, `36`, `37`, `38`, `40`, `PL_A..PL_J`):** khớp `DEM_ALIAS_0D.md` (`1/158`, `case 120`, `155/158`, `p50 28,96 → 53,95 ms`, `p95 37,01 → 71,34 ms`), `DEM_NHIP2BC_0D.md` (`9/9`, `5/7`, `2/2`, `3/4`, `I1` `63/892 + 23/176 = 86` / `0/86`, `I2` `0/1.077`), `KIEM_DINH_NHIP1.md` (`7/7 OK`, `2.543,5 ms` / `2.380,2 ms`, `3` cặp `#18–#20`, `$0,000635`), `KIEM_DINH_NHIP2B.md` (`47 passed`, `25/25`, `5d98febf3b4cb472`, `16/16` live, `p50=1,41s`, `p95=1,86s`, `$0,003264`), tổng Đợt 9 `$0,003899`, không có USD Bedrock hay nhận vơ mock.
- **Hằng số & prompt trong `PL_D`:** `CAU_HOI_THIEU_NGAY`, `CAU_LICH_DA_CU`, `CAU_KHONG_CO_LICH`, `luu_tru_lich.NHAN`, `quan_lich.NHAN`, `_MO_TA_CACH_DUNG` và `LAP_LICH_TU_DO_INSTRUCTIONS` khớp 100% mã nguồn trên `main @ e192cb78`.
- **Tổng hợp phụ lục (`PL_A..PL_J`) và mục đọc mẫu số (`00_GIAO_TRINH.md`):** đúng số dòng bảng và khớp `KET_QUA_6_2_SOL_SAU_DOT8.md` §5 & `HERMES_AGENT_PHAN_TICH.md` §4.

## 4. Bước tiếp theo

- Giao `@docs` xử lý gọn 2 điểm `major` (`PL_I_GIOI_HAN_DA_BIET.md:88` và `41_KE_LAI_TOAN_BO.md:104`) cùng 2 điểm `minor` trên nhánh `p26-d-giao-trinh-dot9`, rồi báo lại `@verifier`.

---

## Đóng toàn bộ finding sau vá của `@docs` (`18:13 29/11/2026`, `p26-d-giao-trinh-dot9 @ 66821293a6d363d3fbdb3569f7881de6cba5dce3`)

- **Diff đã kiểm (`git diff -U0 698ebf96..66821293a6d363d3fbdb3569f7881de6cba5dce3` & `git diff --stat e192cb78..66821293`):** vẫn đúng **37 file** trong `bai_hoc/giao_trinh/` (`+356 / -163`), `git diff --check e192cb78..66821293`: thoát `0`.
- **Kiểm tra độc lập từng điểm trên cây `66821293`:**
  - `major-1` (`PL_I_GIOI_HAN_DA_BIET.md:105`): đã sửa thành `Playwright trên 2 khổ 1536×695 + 390×844 sạch ở cả Nhịp 1 & Nhịp 2b` (không còn `1280×800` ở Đợt 9).
  - `major-2` (`41_KE_LAI_TOAN_BO.md:104`): đã cập nhật sang `"Theo danh mục lưu trú. Xem giá và phòng còn trống trên trang đặt phòng." frontend/src/chat.jsx dòng 745`.
  - `minor-1` (`PL_G_MOI_QUYET_DINH.md:29`): đã đồng bộ `"Tham khảo thêm từ web"` và ẩn câu từ chối lặp khi mục web có nội dung.
  - `minor-2` (`38_BO_TEST.md:3`, `40_LAM_DUOC_TOI_DAU.md:3`, `41_KE_LAI_TOAN_BO.md:3,145`): quét cả `bai_hoc/giao_trinh/` trên `66821293` cho `1,464` = **`0` hit**, `\bcờ\b` = **`0` hit**.
- **Decision mới:** **READY** (`ready_for_user_confirmation` — đủ sạch để `@coordinator` gộp `p26-d-giao-trinh-dot9 @ 66821293a6d363d3fbdb3569f7881de6cba5dce3` vào `main`).
- *Lượt review này KHÔNG cho biết chất lượng sư phạm hay độ dễ hiểu khi Hiếu đọc trọn 37 file mới; hướng rộng hơn tôi thấy: giáo trình Đợt 9 đã khớp hệ thống `e192cb78`, `0` phát hiện sai số/nhãn UI cũ, đủ điều kiện gộp thẳng vào `main` và chốt Đợt 9.*
