# Review: Giáo trình Đợt 8 (`origin/p25-d-giao-trinh-dot8` @ `166fa285`)

Decision: ready (Vòng 3 đạt — `0 blocker · 0 major · 0 minor` mở; toàn bộ finding Vòng 1 `feba1ba` và Vòng 2 `e69f2776` đã đóng sạch)
Người kiểm: E (`verifier`, `0 USD` API)
Date: Vòng 1 `15:01` · Vòng 2 `15:17` · Vòng 3 `15:21 29/11/2026` (`2026-11-29 15:21:01 +0700`)
Canonical guide: `session_prompt/HIEN_TRANG.md`, `session_prompt/VIEC_DANG_MO.md`, `AGENTS.md`, `guides/RUNBOOK_BAN_GIAO.md`
Implementation branch / diff: `a766a188..166fa285` (`origin/p25-d-giao-trinh-dot8`, `31` file trong `bai_hoc/giao_trinh/`; delta Vòng 3 `e69f2776..166fa285`: `1` file `PL_D_LOI_DAN.md`, `+4 / -4` dòng)

---

## 1. Phạm vi đã kiểm (`0 USD` API)

- Kiểm phạm vi diff `a766a188..feba1ba`: `31` file đều nằm trong `bai_hoc/giao_trinh/`, `0` file chạm code, test, `session_prompt/`, hay `data/`.
- Chạy `git diff --check a766a188..feba1ba`: **exit 0**.
- Quét từ cấm `"cờ"` đứng độc lập (`git grep -inE '(^|[^[:alpha:]])cờ([^[:alpha:]]|$)' feba1ba -- bai_hoc/giao_trinh/`): **0** kết quả; quét dòng `+` chứa tiền Bedrock/AWS: **0** kết quả.
- Chạy `uv run python .githooks/overlap_scan.py` trên bản trích tạm `31` file ra `/tmp/hr_v_gt8/` (đã `rm -rf /tmp/hr_v_gt8/` sạch ngay sau khi kiểm): exit `3` do đúng `5` trùng lặp `corpus` có sẵn từ trước (`24` dòng 219, 254 · `30` dòng 397 · `44` dòng 255 · `PL_G` dòng 358); `0` trùng `sealed`, `0` `golden_q`, `0` `golden_a`, `0` trùng mới.
- Kiểm liên kết Markdown nội bộ trên `feba1ba`: `0` link gãy (`BROKEN_LINKS: []`); đếm hàng phụ lục theo logic `dem_hang_phu_luc.py` ra **`A 205 · B 154 · C 292 · E 243 · F 222 · G 365 · H 221 · I 229 · J 42`**.
- Đối chiếu toàn bộ số liệu, logic code, tên hàm, test sau gộp và khối lời dặn với:
  - `data/thu_dot8_2026-11-29/KET_QUA_MUI8_0.md`, `KET_QUA_MUI8_1A.md`, `KET_QUA_MUI8_1B.md`, `KET_QUA_MUI8_1C.md`, `KET_QUA_MUI8_1_TEST56.md`, `KET_QUA_MUI8_2.md`, `KET_QUA_MUI8_3.md`, `KET_QUA_MUI8_4.md`
  - `report_agent/2026-11-29/e_review_dot8_final.md` (kết quả chạy test Vòng 3 ngay trước khi `--squash` lên `a766a188`)
  - Code thật trên `a766a188`: `backend/llm/assistant.py`, `backend/llm/citations.py`, `backend/llm/full_corpus_prompt.py`, `backend/llm/nhan_anh.py`, `backend/api/app.py`.

---

## 2. Findings (`3 blocker` · `4 major` · `1 minor`)

### Blocker (`3`)

1. **`[B1]` Số liệu bịa / sai lệch hàng loạt cho `Mũi 8.2` (`ho_so medium`, `so_tay`, `lich_v2`, `tra_web`, tỷ lệ cache `47,2%`)**
   - **Vị trí:**
     - `bai_hoc/giao_trinh/44_HO_SO_THEO_CHU_DE.md:3,175,346`
     - `bai_hoc/giao_trinh/34_CHO_BAO_LAU_TON_BAO_NHIEU.md:3,257,297`
     - `bai_hoc/giao_trinh/25_TRA_WEB.md:206`
     - `bai_hoc/giao_trinh/40_LAM_DUOC_TOI_DAU.md:3,259`
     - `bai_hoc/giao_trinh/41_KE_LAI_TOAN_BO.md:3,11,27,144`
     - `bai_hoc/giao_trinh/43_SO_TAY_CHUYEN_DI.md:3,217`
     - `bai_hoc/giao_trinh/PL_A_THAM_SO.md:113,153`
     - `bai_hoc/giao_trinh/PL_B_TINH_NANG.md:72,180`
     - `bai_hoc/giao_trinh/PL_C_SO_PHEP_SO.md:316,317`
     - `bai_hoc/giao_trinh/PL_F_CON_SO_CHINH.md:211,310`
     - `bai_hoc/giao_trinh/PL_G_MOI_QUYET_DINH.md:421`
     - `bai_hoc/giao_trinh/PL_I_GIOI_HAN_DA_BIET.md:3,104`
   - **Requirement:** Mọi số đo của `Mũi 8.2` phải khớp 100% với `data/thu_dot8_2026-11-29/KET_QUA_MUI8_2.md` (và đã được ghi đúng trong `PL_J_NHAT_KY_THU_NGHIEM_VA_SO_SANH.md:134`).
   - **Evidence:**
     - **Sai `ho_so_muc_reasoning: medium`:** Các file trên ghi `medium` đắt hơn **`+161%` USD** (`$0,007671 → $0,020030`) và chậm **`2,84×`** (`5,70s → 16,20s` p50), trên `20` chủ đề (`PL_C:316`, `PL_F:211`). Thực tế `KET_QUA_MUI8_2.md:27,31-33`: đo trên **`4` chủ đề** (`lang_tam`, `bien_dam_pha`, `nui_suoi`, `ca_phe`), `cand_low` tốn **`$0,010804`** (`10,5s` trung bình) vs `cand_med` **`$0,020515`** (**`+89,9%` USD** vs `low`, trung bình **`19,7s`**, max `26,7s`, gấp **`1,88×`**).
     - **Sai tỷ lệ cache `47,2%` & bịa nền `11,2%`:** Ghi `47,2%` là cache chung của cụm 4 nhánh nội dung dài / hồ sơ, tăng từ `11,2% → 47,2%` (`44:3,346`, `34:257,297`, `25:206`, `41:3,11,27,144`, `43:3,217`, `PL_A:153`, `PL_B:72`, `PL_C:316`, `PL_F:211`, `PL_G:421`). Thực tế `KET_QUA_MUI8_2.md:22,31-33`: **`0,0% → 47,2%`** (`38.100 / 80.798`) là cache riêng của **`so_tay` (`5` lịch)**; còn `ho_so` đạt `0,0%` cache ở `cand_low` và `2,0%` ở `cand_med`.
     - **Bịa số liệu nhánh lịch và web:** Ghi lịch giảm gộp cặp vật `4/10 → 0/10` và `-16,8%` USD (`34:257`, `PL_A:153`, `PL_B:72`, `PL_C:316`, `PL_F:211`, `PL_G:421`), ghi web `-8,2%` (`$0,006745 → $0,006191`), `p50 1,97s → 1,92s` (`PL_A:113`). Thực tế `KET_QUA_MUI8_2.md:17-19,49`: nhánh lịch (`bieu_mau`, `5` lịch / `39` câu) giảm `so_cau_du_phong` **`3 → 1`**, gán nhầm vật `0/39` ở cả hai bên, USD **`$0,002130 → $0,002200`**, `p50 4300,8 → 3276,7 ms`; nhánh `tra_web` (`15` câu) USD **`$0,001652 → $0,001517`** (`-8,2%`).
   - **Tiêu chí đóng:** Thay toàn bộ các số sai trên bằng đúng số từ `KET_QUA_MUI8_2.md` (giống chuẩn của `PL_J:134`).

2. **`[B2]` Bịa nội dung `case 87` (`Khai Nguyên ↔ 2016`) và sai nền/nhãn chỉ số `test=56` (`81,9%`, `"bịa vai trò"`)**
   - **Vị trí:**
     - `bai_hoc/giao_trinh/15_VIET_CAU_TRA_LOI.md:3,226`
     - `bai_hoc/giao_trinh/16_KIEM_NGUON_VA_TU_CHOI.md:3,275,404`
     - `bai_hoc/giao_trinh/19_CHAM_CAU_TRA_LOI.md:3,246,282`
     - `bai_hoc/giao_trinh/21_HARNESS.md:3,280,365`
     - `bai_hoc/giao_trinh/23_TIM_THEM_NHO_NHIEU_Y.md:3,282,341`
     - `bai_hoc/giao_trinh/40_LAM_DUOC_TOI_DAU.md:246,259`
     - `bai_hoc/giao_trinh/41_KE_LAI_TOAN_BO.md:29`
     - `bai_hoc/giao_trinh/PL_A_THAM_SO.md:65`
     - `bai_hoc/giao_trinh/PL_B_TINH_NANG.md:71`
     - `bai_hoc/giao_trinh/PL_C_SO_PHEP_SO.md:93`
     - `bai_hoc/giao_trinh/PL_F_CON_SO_CHINH.md:48`
     - `bai_hoc/giao_trinh/PL_G_MOI_QUYET_DINH.md:278`
     - `bai_hoc/giao_trinh/PL_H_MOI_TINH_HUONG_HONG.md:81`
     - `bai_hoc/giao_trinh/PL_I_GIOI_HAN_DA_BIET.md:72`
   - **Requirement:** Mô tả `case 87` và bảng `test=56` phải đúng với `data/thu_dot8_2026-11-29/KET_QUA_MUI8_1_TEST56.md`.
   - **Evidence:**
     - **`case 87` thật (`KET_QUA_MUI8_1_TEST56.md:31-33`):** hỏi *"Kỳ Festival Huế có chương trình Lễ hội Áo dài đầu tiên diễn ra từ ngày nào đến ngày nào?"* và bắc cầu **Festival Huế năm `2000` (`[1]`) → `8 đến 19 tháng 4 năm 2000` (`[14]`)**. Giáo trình bịa thành nối `Khai Nguyên ↔ 2016` (`15:226`, `23:282,341`, `PL_A:65`, `PL_C:93`, `PL_F:48`, `PL_H:81` ghi `2016`).
     - **Nền `strict_adj` trên `test=56` (`KET_QUA_MUI8_1_TEST56.md:19-20`):** nền `h21b` là **`83,0%` (`39/47`)** (còn `strict_raw` `83,3%` `40/48`), tăng lên **`85,4%` (`41/48`)** / `84,0%` (`42/50`) — không có con số `81,9%` trong nguồn.
     - **Nhãn `2/50 → 0/50` (`KET_QUA_MUI8_1_TEST56.md:18`):** đó là **`false_refusal` (từ chối nhầm, `[33, 87] → []`)**, không phải *"bịa vai trò"* như ghi ở `15:226`, `16:275,404`, `19:246,282`, `21:280,365`, `23:282,341`, `40:246,259`, `41:3,27,29,144`.
   - **Tiêu chí đóng:** Sửa `case 87` về đúng Festival Huế `2000` (`8–19/4/2000`), đổi `81,9%` thành `83,0%`, và đổi `"bịa vai trò"` thành `"từ chối nhầm"` (`false_refusal 2/50 → 0/50`).

3. **`[B3]` Sai số liệu `Mũi 8.3`, sai số cache `Mũi 8.1c`, và khẳng định sai rằng nhánh đối chiếu cạnh tranh Đợt 7 đã bị xoá sạch khỏi code**
   - **Vị trí:**
     - `bai_hoc/giao_trinh/26_HOI_BANG_ANH.md:3,145,194,225,355`
     - `bai_hoc/giao_trinh/40_LAM_DUOC_TOI_DAU.md:34,259`
     - `bai_hoc/giao_trinh/41_KE_LAI_TOAN_BO.md:29`
     - `bai_hoc/giao_trinh/PL_A_THAM_SO.md:127`
     - `bai_hoc/giao_trinh/PL_B_TINH_NANG.md:3,179`
     - `bai_hoc/giao_trinh/PL_C_SO_PHEP_SO.md:92,201,202`
     - `bai_hoc/giao_trinh/PL_D_LOI_DAN.md:550`
     - `bai_hoc/giao_trinh/PL_F_CON_SO_CHINH.md:99`
     - `bai_hoc/giao_trinh/PL_G_MOI_QUYET_DINH.md:278,421`
     - `bai_hoc/giao_trinh/PL_I_GIOI_HAN_DA_BIET.md:100,340`
   - **Requirement:** Số liệu `Mũi 8.3` phải khớp `KET_QUA_MUI8_3.md`, số liệu cache `Mũi 8.1c` phải khớp `KET_QUA_MUI8_1C.md`, và mô tả code trên `a766a188` phải phản ánh đúng `backend/llm/nhan_anh.py` & `backend/api/app.py`.
   - **Evidence:**
     - **Sai số `Mũi 8.3`:** Giáo trình ghi `v2` đạt `44/55` top-1 & `9/16` biển hiệu & `4/18` FP, `v2b` đạt `46/55` top-1 & `12/16` biển hiệu & `6/18` FP. Thực tế `KET_QUA_MUI8_3.md:17,55-56` (và `PL_J:135`): `v2` đạt **`40/55` `duong_top1`, `14/16` `sign_likely`, `1/18` `am_FP`, `0/3` `bay_fooled`, `15/25` `e9_oos`**; `v2b` đạt **`49/55` `duong_top1`, `16/16` `sign_likely`, `3/18` `am_FP`, `0/3` `bay_fooled`, `18/25` `e9_oos`**.
     - **Sai số cache `Mũi 8.1c`:** `PL_C:92` & `PL_G:421` ghi `94,1% → 94,0%`. Thực tế `KET_QUA_MUI8_1C.md:31-35`: tổng `turn_metrics` là **`85,1% → 84,9%`**, `tro_ly_hue` lượt 1 là **`82,7% = 82,7%`**, `tim_kho` là **`91,8% = 91,8%`**.
     - **Khẳng định sai về code đối chiếu cạnh tranh:** `26:145,194,225,355`, `40:34`, `41:29`, `PL_A:127`, `PL_D:550` khẳng định đã gỡ toàn bộ nhánh đối chiếu cạnh tranh và xoá `NHAN_ANH_CACHE_KEY_CT` / `DOI_THU_MAC_DINH`. Thực tế trên `a766a188`: **chỉ `doi_chieu_canh_tranh_v2` (Mũi 8.3) bị gỡ**; nhánh đối chiếu cạnh tranh `v1` của Đợt 7 vẫn còn nguyên trong `backend/llm/nhan_anh.py:28,32,108,112,240-248` (`doi_chieu_canh_tranh`, `NHAN_ANH_CACHE_KEY_CT`, `NHAN_ANH_INSTRUCTIONS_CANH_TRANH`, `DOI_THU_MAC_DINH`, `tao_agent_doi_chieu_canh_tranh`) và `backend/api/app.py:217`.
   - **Tiêu chí đóng:** Sửa số `Mũi 8.3` theo `KET_QUA_MUI8_3.md`, sửa số `8.1c` theo `KET_QUA_MUI8_1C.md`, và sửa rõ là Đợt 8 chỉ gỡ biến thể `doi_chieu_canh_tranh_v2` (`Mũi 8.3`) còn `doi_chieu_canh_tranh` (`v1` Đợt 7) vẫn còn trong code (`mac_dinh` `A0` vẫn là giá trị đang bật).

---

### Major (`4`)

1. **`[M1]` Mô tả ngược logic code `_du_dieu_kien_viet_lai_loi_kiem`, `_is_non_factual_meta` và điều kiện `[M2]`**
   - **Vị trí:** `bai_hoc/giao_trinh/16_KIEM_NGUON_VA_TU_CHOI.md:272,273,404`, `bai_hoc/giao_trinh/PL_A_THAM_SO.md:64`, `bai_hoc/giao_trinh/PL_B_TINH_NANG.md:70`, `bai_hoc/giao_trinh/PL_G_MOI_QUYET_DINH.md:278`
   - **Evidence:**
     - `16:273` viết `_du_dieu_kien_viet_lai_loi_kiem` *"bỏ chặn ở `itinerary check failed`, `weather numbers without source`, `distance numbers without source`"*. Code thật (`backend/llm/assistant.py:1840-1858`) làm **ngược lại**: `_LOI_KHONG_VIET_LAI` là danh sách **chặn / loại trừ** không cho viết lại (`return not msg.startswith(_LOI_KHONG_VIET_LAI)`).
     - `16:272` viết `_is_non_factual_meta` thêm `10` tiền tố *"lời dẫn/cảnh báo chuẩn"*. Code thật (`backend/llm/citations.py:166-169`) thêm `10` tiền tố về **năng lực trợ lý** (`"mình không thể đặt"`, `"mình không đặt"`, `"mình chưa đặt"`, `"mình không thể gọi"`, `"mình không gọi"`, `"mình chưa gọi"`, `"mình không làm thay"`, `"tôi không thể đặt"`, `"tôi không thể gọi"`, `"trợ lý không thể"`).
     - `PL_B:70` & `PL_G:278` gọi `[M2]` là *"nguồn rỗng ở lịch sử"*; chính xác theo `backend/llm/assistant.py:1856` là lượt **chưa gọi `tim_kho` (`trace.model_searches == 0`), `trace.goi_y_luu_tru is None`, và đã có `history` (`bool(trace.history)`)** để tránh `_viet_lai_het_luot` cướp lượt trước cơ chế chạy lại `nho_cau_tra_loi`.
   - **Tiêu chí đóng:** Sửa lại đúng cơ chế trong code ở cả 4 file.

2. **`[M2]` Thiếu kết quả kiểm thử toàn bộ Vòng 3 (`2,498` ca / `111/116` file, cả Qdrant `:6335`) và khẳng định sai *"chưa chạy cả cụm Qdrant"***
   - **Vị trí:** `bai_hoc/giao_trinh/00_GIAO_TRINH.md:31`, `bai_hoc/giao_trinh/38_BO_TEST.md:3,158,259`, `bai_hoc/giao_trinh/40_LAM_DUOC_TOI_DAU.md:175,259`, `bai_hoc/giao_trinh/41_KE_LAI_TOAN_BO.md:3,11,144`, `bai_hoc/giao_trinh/PL_F_CON_SO_CHINH.md:273,310`, `bai_hoc/giao_trinh/PL_I_GIOI_HAN_DA_BIET.md:3,103,340`
   - **Evidence:** Toàn bộ các chỗ trên chỉ nêu cụm offline tiền-gộp `326 + 12 passed` (`[M1] 53 passed, 8 deselected`), thậm chí `PL_I:3,103` khẳng định *"chưa chạy trọn Qdrant/OpenAI cả bộ sau dọn mã `8.1c`/`8.3`"*. Thực tế theo `report_agent/2026-11-29/e_review_dot8_final.md:107-116`, phiên kiểm độc lập ngay trước `--squash` vào `a766a188` đã chạy trên **`111/116` file `test_*.py` gồm cả Qdrant `:6335` (`2,498` ca duy nhất PASS, `0` failed, `2` deselected cần `OPENAI_API_KEY`; 5 file không chạy ở bản archive gồm 4 file cần key/ingestion và `test_static_ui.py` kiểm riêng git)**.
   - **Tiêu chí đóng:** Cập nhật đúng phạm vi test Vòng 3 (`111/116` file / `2,498` ca PASS gồm cả Qdrant `:6335`, và nêu đúng 5 file ngoài phạm vi `0 USD` / không `.git`), bỏ câu phủ nhận *"chưa chạy cả cụm Qdrant"* ở `PL_I`.

3. **`[M3]` Bảng mục lục `00_GIAO_TRINH.md:208-217` chưa cập nhật số đếm phụ lục & trạng thái Đợt 8**
   - **Vị trí:** `bai_hoc/giao_trinh/00_GIAO_TRINH.md:208-210,212-217`
   - **Evidence:** Đếm thực tế trên `feba1ba` ra **`A 205 · B 154 · C 292 · E 243 · F 222 · G 365 · H 221 · I 229 · J 42`**, và `PL_C:353-355`, `PL_E:500`, `PL_I:3,340` đã tự khai khớp (`C 292`, `E 243`, `I 229`). Tuy nhiên `00_GIAO_TRINH.md:208-217` vẫn giữ nguyên toàn bộ số cũ của Đợt 7 (`A 202 · B 72 mở, 150 dòng · C 284 · E 240 · F 217 · G 363 · H 219 · I 228 · J 33`) và dòng `J` vẫn ghi *"tóm tắt nghiên cứu `0 USD` Đợt 8 chưa xây"*.
   - **Tiêu chí đóng:** Cập nhật đúng số hàng/tính năng từng phụ lục (`A 205 · B 75 mở / 9 tắt, 154 dòng · C 292 (291 phép so + 1 tìm nguyên nhân) · E 243 · F 222 · G 365 (364 mục + 1 luật bài 39) · H 221 · I 229 · J 42`) và bỏ chữ *"Đợt 8 chưa xây"* ở `00_GIAO_TRINH.md:217`.

4. **`[M4]` Lời dặn `TU_WEB_LUAT_GPT6` trong `PL_D_LOI_DAN.md:303-307` không khớp nguyên văn Python trong `backend/llm/full_corpus_prompt.py:630+`**
   - **Vị trí:** `bai_hoc/giao_trinh/PL_D_LOI_DAN.md:303-307`
   - **Evidence:** Trong `backend/llm/full_corpus_prompt.py`, dòng 3 của `TU_WEB_LUAT_GPT6` là một dòng liền không tách tiêu đề hay gạch đầu dòng (`Trong trường \`answer\`: viết tiếng Việt, tối đa 3 đoạn văn ngắn; cuối mỗi đoạn văn ghi mã [w n] của đoạn trích làm căn cứ.`), và 3 dòng sau cũng không có dấu `- `; nhưng `PL_D:303-307` tách xuống dòng và thêm dấu `- ` đầu dòng. Vi phạm quy ước *"chép nguyên văn từ chương trình"* của `PL_D` (`00_GIAO_TRINH.md:211`).
   - **Tiêu chí đóng:** Chép đúng nguyên văn `TU_WEB_LUAT_GPT6` từ `backend/llm/full_corpus_prompt.py`.

---

### Minor (`1`)

1. **`[m1]` Một số prompt mới Đợt 8 trong `PL_D_LOI_DAN.md` mới chỉ tóm tắt thay vì có khung trích nguyên văn**
   - **Vị trí:** `bai_hoc/giao_trinh/PL_D_LOI_DAN.md:350,545-546`
   - **Evidence:** `LICH_V2_LOI_DAN_GPT6`, `SO_TAY_DIEM_LOI_DAN_GPT6`, `SO_TAY_DI_LAI_LOI_DAN_GPT6`, `HO_SO_DAN_Y_LOI_DAN_GPT6`, `HO_SO_MUC_LOI_DAN_GPT6` mới được mô tả tóm tắt (`PL_D:350,545-546`) trong khi các phần còn lại của `PL_D` trích nguyên văn kèm nhận diện sai khác.
   - **Tiêu chí đóng:** Nếu để tóm tắt có chủ đích thì ghi chú rõ *"bản tóm tắt thay đổi so với nguyên văn ở code"*, hoặc bổ sung khung trích nguyên văn từ `backend/llm/full_corpus_prompt.py`.

---

## 3. Kết luận Vòng 1 (đã xử lý phần lớn ở Vòng 2)

- Vòng 1 (`feba1ba`) trả `needs_fix` (`3 blocker · 4 major · 1 minor`). Chi tiết kiểm chứng delta Vòng 2 (`feba1ba..e69f2776`) ở Mục 4 dưới đây.

---

## 4. Review Vòng 2 (`feba1ba..e69f2776`, `15:17 29/11/2026`)

### 4.1. Các kiểm tra tự động & xác nhận đóng Vòng 1 (`0 USD` API)

- **Delta Vòng 2 (`feba1ba..e69f2776`):** `22` file đều thuộc `bai_hoc/giao_trinh/` (`+115 / -101` dòng); tổng diff `a766a188..e69f2776` vẫn gọn trong đúng `31` file `bai_hoc/giao_trinh/` (`+345 / -181` dòng).
- **`git diff --check a766a188..e69f2776`:** exit `0`.
- **Quét từ cấm `"cờ"` đứng độc lập & tiền Bedrock/AWS:** `0` kết quả trên cả `55` file `bai_hoc/giao_trinh/` (`CO_HITS: []`, `BEDROCK_USD_HITS: []`).
- **Liên kết Markdown nội bộ:** `0` link gãy nội bộ trong `bai_hoc/giao_trinh/` (`../README.md` và `../VIEC_MOI_XONG.md` ở `00_GIAO_TRINH.md` là trỏ cấp cha hợp lệ).
- **Trùng lặp kho / câu kín (`overlap_scan.py` trên bản trích tạm đã xoá `/tmp/hr_v_gt8_r2`):** exit `3` chỉ do đúng `5` trùng `corpus` sẵn có từ trước (`24:219,254`, `30:397`, `44:255`, `PL_G:358`); `0` trùng mới, `0` `sealed` / `golden_q` / `golden_a`.
- **Đếm hàng phụ lục (`dem_hang_phu_luc.py` trên bản trích tạm đã xoá `/tmp/hr_v_gt8_cnt`):** `B 154 · C 292 · E 243 · F 222 · G 365 · H 221 · I 229 · A 205` (và `PL_J` `42` dòng bảng chính), khớp 100% bảng mục lục `00_GIAO_TRINH.md:208-217`.
- **Chạy kiểm thử bổ sung trực tiếp trên `main @ a766a188` (`0 USD`):** `uv run --no-sync --no-env-file pytest -q backend/tests/test_static_ui.py` → **`5 passed`** (`0` failed, `1` warning StarletteDeprecationWarning).
- **Đóng Vòng 1:** Toàn bộ `[B1]`, `[B2]`, `[B3]` (ngoại trừ 1 dòng sót ở `PL_D:1135` nêu dưới), `[M1]`, `[M2]`, `[M3]`, `[M4]` (`TU_WEB_LUAT_GPT6` nay khớp 100%), và `[m1]` (`SO_TAY_DI_LAI_LOI_DAN_GPT6`, `HO_SO_DAN_Y_LOI_DAN_GPT6`, `HO_SO_MUC_LOI_DAN_GPT6` khớp 100%) đã được sửa chuẩn xác trên toàn bộ `22` file.

### 4.2. Finding còn lại ở Vòng 2 (`0 blocker · 1 major · 2 minor` — chỉ trong `PL_D_LOI_DAN.md`)

#### Major (`1`)

1. **`[M5]` (phần sót của `[B3]`): `PL_D_LOI_DAN.md:1135` khẳng định sai rằng đã gỡ `NHAN_ANH_INSTRUCTIONS_CANH_TRANH`**
   - **Vị trí:** `bai_hoc/giao_trinh/PL_D_LOI_DAN.md:1135` (và `PL_D_LOI_DAN.md:3`)
   - **Evidence:** `PL_D:1135` viết *"và gỡ `NHAN_ANH_INSTRUCTIONS_CANH_TRANH` theo `nhan_anh.py` sau dọn mã `8.3`"*. Thực tế trên `a766a188`, `NHAN_ANH_INSTRUCTIONS_CANH_TRANH` vẫn còn nguyên ở `backend/llm/nhan_anh.py:108-110` (chỉ là hằng của nhánh `doi_chieu_canh_tranh` `v1` Đợt 7 đang không kích hoạt dưới `anh.che_do_tu_choi: mac_dinh`, đúng như `PL_D_LOI_DAN.md:564` đã sửa).
   - **Tiêu chí đóng:** Sửa `PL_D_LOI_DAN.md:1135` thành không khẳng định đã gỡ `NHAN_ANH_INSTRUCTIONS_CANH_TRANH` (chỉ bỏ phần thử `8.3` `doi_chieu_canh_tranh_v2/v2b` và ẩn mục đối chiếu cạnh tranh chưa bật khỏi phần thân; đồng thời đồng bộ `PL_D_LOI_DAN.md:3` nếu cần).

#### Minor (`2`)

1. **`[m2]` Sai cụm bị thay trong mô tả ghép `LICH_V2_LOI_DAN_GPT6`**
   - **Vị trí:** `bai_hoc/giao_trinh/PL_D_LOI_DAN.md:349`
   - **Evidence:** Dòng `349` viết thay cụm `"viết một câu ngắn (tối đa 30 từ) nói"`, trong khi nguyên văn `LICH_V2_LOI_DAN` ở `PL_D_LOI_DAN.md:323` và `backend/llm/full_corpus_prompt.py` là **`"viết đúng một câu (tối đa 30 từ) nói"`**.
   - **Tiêu chí đóng:** Đổi `"viết một câu ngắn (tối đa 30 từ) nói"` thành `"viết đúng một câu (tối đa 30 từ) nói"`.

2. **`[m3]` Thiếu 1 dấu cách trong khung nguyên văn `SO_TAY_DIEM_LOI_DAN_GPT6`**
   - **Vị trí:** `bai_hoc/giao_trinh/PL_D_LOI_DAN.md:550`
   - **Evidence:** Dòng `550` dính chữ `...xử lý riêng.Chỉ dùng các phần Bằng chứng...` (thiếu 1 dấu cách sau dấu chấm, khác với nguyên văn `SO_TAY_DIEM_LOI_DAN_GPT6` trong `backend/llm/full_corpus_prompt.py`).
   - **Tiêu chí đóng:** Thêm 1 dấu cách thành `...xử lý riêng. Chỉ dùng các phần Bằng chứng...`.

### 4.3. Decision Vòng 2 (đã đóng ở Vòng 3)

- **Decision Vòng 2:** `needs_fix` (`0 blocker · 1 major · 2 minor`) — đã đóng sạch ở `166fa285`.

---

## 5. Review Vòng 3 (`e69f2776..166fa285`, `15:21 29/11/2026`)

- **Kiểm delta `e69f2776..166fa285`:** chỉ đúng `1` file (`bai_hoc/giao_trinh/PL_D_LOI_DAN.md`, `+4 / -4` dòng):
  - `[M5]` đóng ở `:3` và `:1135`: bỏ câu sai *"gỡ `NHAN_ANH_INSTRUCTIONS_CANH_TRANH`"*, sửa đúng thực tế code `a766a188` là giữ `NHAN_ANH_INSTRUCTIONS_CANH_TRANH` (`v1` Đợt 7) ở trạng thái dự phòng sau khi gỡ phần thử `8.3` (`NHAN_ANH_INSTRUCTIONS_CANH_TRANH_V2`), và thống nhất ghi `10 tiền tố năng lực trợ lý`.
  - `[m2]` đóng ở `:349`: sửa `"viết một câu ngắn (tối đa 30 từ) nói"` → `"viết đúng một câu (tối đa 30 từ) nói"` (khớp `:323` và `full_corpus_prompt.py`).
  - `[m3]` đóng ở `:550`: thêm dấu cách `...xử lý riêng. Chỉ dùng...` khớp nguyên văn `SO_TAY_DIEM_LOI_DAN_GPT6`.
- **Kiểm tự động sau sửa cuối (`0 USD` API):**
  - `git diff --check a766a188..166fa285`: **exit `0`**.
  - `overlap_scan.py` trên `PL_D_LOI_DAN.md` trích tạm ra `/tmp/hr_v_gt8_r3/` (đã xoá sạch sau khi chạy): **`0` trùng**.
  - Đối chiếu nguyên văn Python với `a766a188:backend/llm/full_corpus_prompt.py`: tất cả `12` hằng Đợt 8 kiểm tra (`TU_WEB_LUAT_GPT6`, `SO_TAY_DIEM_LOI_DAN_GPT6`, `SO_TAY_DI_LAI_LOI_DAN_GPT6`, `HO_SO_DAN_Y_LOI_DAN_GPT6`, `HO_SO_MUC_LOI_DAN_GPT6`, `_GIU_DUNG_CAP_VAT`, `_SO_TAY_CHUNG_GPT6`, `ROUTER_INSTRUCTIONS_GPT6`, `NOI_KHAC_GPT6`, `LUAT_THIEU_DU_KIEN_CU_THE`, `LUAT_THIEU_DU_KIEN_CU_THE_NHIEU_Y`, `CHONG_SUY_VUOT_NOTE`) + cụm thay thế `LICH_V2_LOI_DAN_GPT6` đều trả **`True`**.
  - Quét từ `"cờ"` đứng độc lập trên toàn `bai_hoc/giao_trinh/` ở `166fa285`: **`0` kết quả** (`CO_HITS: []`).
- **Decision Vòng 3:** **`ready`** (`0 blocker · 0 major · 0 minor` mở) — nhánh `origin/p25-d-giao-trinh-dot8` (`166fa285`) đủ điều kiện gộp vào `main`.

---
Một dòng cuối: Kết quả kiểm tra Vòng 3 trên toàn bộ diff `a766a188..166fa285` (`0 USD` API; chưa gọi mô hình sinh ngoài hay chạy trình duyệt trên giáo trình); hướng rộng hơn là gộp nhánh giáo trình vào `main` và đối chiếu nhanh lại chỉ số `dem_hang_phu_luc.py` nếu có chỉnh sửa phát sinh khi gộp; đếm rẻ nhất tiếp theo (`0 USD`) là chạy `git diff --check` và `dem_hang_phu_luc.py` trên `main` ngay sau khi gộp.
