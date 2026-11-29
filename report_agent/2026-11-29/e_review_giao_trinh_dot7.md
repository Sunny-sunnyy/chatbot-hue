# Review: Giáo trình Đợt 7 (`origin/p24-d-giao-trinh-dot7` @ `0cf15bd0`)

Decision: ready (Vòng 2 đạt — 0 blocker · 0 major · 0 minor mở; Vòng 1 `changes_requested` @ `f063e7d0` đã đóng trọn 11/11 finding)
Người kiểm: E (`verifier`, `0 USD`)
Date: Vòng 1 `09:41 29/11/2026` · Vòng 2 `09:51 29/11/2026` (`2026-11-29 09:51:23 +0700`)
Canonical guide: `session_prompt/HIEN_TRANG.md`, `session_prompt/VIEC_DANG_MO.md`, `AGENTS.md`
Implementation branch / diff: `314d3533..0cf15bd0` (`origin/p24-d-giao-trinh-dot7`; Vòng 2 delta `f063e7d0..0cf15bd0`: `19` file, `+44 / -44` dòng)

---

## 1. Phạm vi đã review (`0 USD`)

- Đọc toàn bộ exact diff `314d3533..f063e7d0` trên cả 30 file `bai_hoc/giao_trinh/` và kiểm nội dung `f063e7d0` trực tiếp bằng `git show`.
- Đối chiếu số liệu, ngày, kết luận Đợt 7 Nhịp 1, Nhịp 2 và nghiên cứu Đợt 8 / MCP với các nguồn gốc:
  - `report_agent/2026-11-28/b_dot7_cum1.md`, `e_review_dot7_cum1.md`, `b_dot7_nhip2.md`, `e_review_dot7_nhip2.md`, `TONG_HOP.md`
  - `data/thu_dot7_2026-11-28/KET_QUA_NHIP2A.md`, `KET_QUA_NHIP2B.md`, `KE_HOACH_DOT7.md`, `CHUAN_BI_NHIP2.md`, `ung_vien_prompt_gpt6.py`, `tools/tong_hop_nhip2b.py`
  - `data/nghien_cuu_2026-11-28/NGHIEN_CUU_DOT8_PROMPT_VISION_2026.md`, `NGHIEN_CUU_MCP_CHO_TRO_LY_2026.md`
  - Mã nguồn & cấu hình thật: `backend/config/settings.yaml`, `backend/llm/full_corpus_prompt.py`, `backend/llm/nhan_anh.py`, `backend/llm/slide_designer.py`, `backend/llm/mua_nang.py`, `backend/llm/so_sanh.py`, `backend/llm/goi_y_luu_tru.py`, `backend/llm/assistant.py`, `backend/tests/test_dot7_cum1.py`.
- Chạy kiểm tra tự động `0 USD`:
  - `git diff --check 314d3533..f063e7d0`
  - `uv run python .githooks/overlap_scan.py` trên bản trích tạm 30 file ra `/tmp/hr_v_gt7/` (đã xoá sạch `/tmp/hr_v_gt7/` ngay sau khi kiểm)
  - Đếm hàng phụ lục `PL_A..PL_J` theo logic `data/hoc_cung_D/tools/dem_hang_phu_luc.py`
  - Quét rò rỉ repo công khai & từ cấm (`cờ` / `Cờ tính năng`, tiền Bedrock, ghi công ảnh, chi tiết dự án khác, `*sealed*`, dữ liệu `data/` thô) và đối chiếu nguyên văn các khối prompt trong `PL_D_LOI_DAN.md` với Python code.

---

## 2. Findings (`1 blocker` · `6 major` · `4 minor`)

### Blocker (`1`)

1. **`[B1]` Số liệu bịa / không tồn tại trong nguồn cho `dev (120)` và `safety_32 (32)` của Mũi 2.1 (`H2.1b`)**
   - **Vị trí:**
     - `bai_hoc/giao_trinh/16_KIEM_NGUON_VA_TU_CHOI.md:265`
     - `bai_hoc/giao_trinh/19_CHAM_CAU_TRA_LOI.md:241-242`
     - `bai_hoc/giao_trinh/PL_J_NHAT_KY_THU_NGHIEM_VA_SO_SANH.md:105`
   - **Requirement:** Mọi con số đo phải khớp 100% với hồ sơ thực nghiệm `data/thu_dot7_2026-11-28/KET_QUA_NHIP2B.md` (không suy đoán hay điền số không có thật).
   - **Evidence:**
     - Giáo trình viết trên `dev (120)`: *"tỷ lệ câu sạch tuyệt đối tăng `78,2% → 82,2%` (`86/110 → 88/107`), số mệnh đề bịa giảm `25 → 22`, từ chối đúng ngoài kho `10/10`, `p50 3,48s → 3,31s`, `0,1139 → 0,1045 USD`"*. Thực tế trong `KET_QUA_NHIP2B.md:25-29`: `baseline_aa1` đạt `81/107 (75,7%)` thô / `80/104 (76,9%)` hiệu chỉnh (`26` halluc, `OOS 11/12`, `p50=3,30s`, `$0,101443`); `baseline_aa2` đạt `94/107 (87,9%)` thô / `93/104 (89,4%)` hiệu chỉnh (`16` halluc, `OOS 11/12`, `p50=3,46s`, `$0,081808`); `h21b_gpt6_citcau` đạt **`93/107 (86,9%)`** thô / **`92/104 (88,5%)`** hiệu chỉnh (`14` halluc, `OOS 11/12`, `cit_cau_flag 13 → 0`, `cit_rw 3 (0)`, `p50=3,40s`, `$0,080656`).
     - Giáo trình viết trên `safety_32 (32)`: *"tỷ lệ câu sạch vọt từ `86,2% → 96,6%` (`25/29 → 28/29`), mệnh đề bịa giảm `5 → 1`, giữ nguyên `24/24` an toàn và `8/8` ngoài phạm vi (`p50 3,77s → 3,46s`)"* (`19:242`, lặp `96,6%` ở `16:265` và `PL_J:105`, lặp `24/24` ở `16:265`). Thực tế theo `KET_QUA_NHIP2B.md:53-63` và thư mục `data/thu_dot7_2026-11-28/runs_2_1/`: **không có lượt chấm NLI (`faith_safety_32`) nào cho `safety_32`**, tập `safety_32` gồm **`3` câu ngoài kho (`0/3`) + `29` câu trong kho (`0/29`)** (không phải `24/24` + `8/8`), `hint_misses=[]`, `cit_cau_flag: 9 → 0`, tổng tiền `$0,024964` (`aa1`) / `$0,017532` (`aa2`) → `$0,017128` (`h21b`). Quét toàn bộ `data/thu_dot7_2026-11-28/` và `report_agent/2026-11-28/` trả `0` kết quả cho các chuỗi `78,2`, `82,2`, `86/110`, `88/107`, `96,6`, `25/29`, `28/29`, `0,1139`, `0,1045`.
   - **Tác động:** Giáo trình là tài liệu duy nhất chủ dự án đọc để bảo vệ đồ án; chứa số liệu đo không tồn tại sẽ làm sai toàn bộ lập luận thực nghiệm.
   - **Tiêu chí đóng:** Thay bằng đúng số liệu từ `KET_QUA_NHIP2B.md` (tách rõ `baseline_aa1` / `baseline_aa2` / `h21a_v2` / `h21b` trên `dev`, và `0/3` ngoài kho + `0/29` trong kho + `cit_cau_flag 9 → 0` + USD trên `safety_32`), xoá bỏ hoàn toàn các con số `78,2% → 82,2%`, `86/110 → 88/107`, `96,6%`, `25/29 → 28/29`, `24/24`, `8/8`, `0,1139 → 0,1045`.

### Major (`6`)

1. **`[M1]` Sai tên trường khuôn đầu ra `DoiChieuCanhTranhOutput` trong `PL_D_LOI_DAN.md`**
   - **Vị trí:** `bai_hoc/giao_trinh/PL_D_LOI_DAN.md:484`
   - **Evidence:** `PL_D:484` ghi `Khuôn đầu ra (DoiChieuCanhTranhOutput): ket_qua (A · B · khac · chua_du)`. Code thật tại `backend/llm/nhan_anh.py:137-140` là `chon: Literal["A", "B", "khac", "chua_du"]` và `ly_do_ngan: str` (không có `ket_qua`).
   - **Tác động:** Tài liệu tra cứu hợp đồng model ghi sai tên trường.
   - **Tiêu chí đóng:** Đổi thành `chon` (`A` · `B` · `khac` · `chua_du`), `ly_do_ngan`.

2. **`[M2]` Đọc nhầm `260` token của `ANSWER_SYSTEM_INSTRUCTIONS_NHIEU_Y` thành bản cũ của `ANSWER_SYSTEM_INSTRUCTIONS` và tự tính `-26,2%`**
   - **Vị trí:**
     - `bai_hoc/giao_trinh/15_VIET_CAU_TRA_LOI.md:3,287`
     - `bai_hoc/giao_trinh/21_HARNESS.md:280`
     - `bai_hoc/giao_trinh/34_CHO_BAO_LAU_TON_BAO_NHIEU.md:252`
   - **Evidence:** Theo `data/thu_dot7_2026-11-28/CHUAN_BI_NHIP2.md:88-90` và `KET_QUA_NHIP2B.md:34,86`, `192` token là `ANSWER_SYSTEM_INSTRUCTIONS_GPT6` (tăng `+10` từ `182` token cũ), `260` token là `ANSWER_SYSTEM_INSTRUCTIONS_NHIEU_Y_GPT6` (từ `253` token cũ), còn `ASSISTANT_TOOL_NOTE` mới là phần được rút gọn (`164 → 76` token). Phép tính `"giảm 26,2%"` là hệ quả của việc lấy `(260 - 192) / 260`.
   - **Tác động:** Đưa nhận định ngược chiều sự thật kỹ thuật về lý do tăng/giảm độ dài lời dặn.
   - **Tiêu chí đóng:** Sửa cả 3 bài: nêu đúng `ANSWER_SYSTEM_INSTRUCTIONS` `182 → 192` token, `NHIEU_Y` `253 → 260` token, và `ASSISTANT_TOOL_NOTE` rút gọn `164 → 76` token; bỏ cụm `26,2%`.

3. **`[M3]` Sai số tiền USD và `p95` của Cụm 3 (Nhận ảnh 0 GPU `n=76`) trong Bài 26 & Bài 34**
   - **Vị trí:**
     - `bai_hoc/giao_trinh/26_HOI_BANG_ANH.md:192,193,194,354`
     - `bai_hoc/giao_trinh/34_CHO_BAO_LAU_TON_BAO_NHIEU.md:3,255`
   - **Evidence:** Đối chiếu `data/thu_dot7_2026-11-28/KET_QUA_NHIP2A.md:56-61,70`:
     - Trên `76` ảnh (`bo_anh_dot3.json`): `A0_auto` tốn **`$0,016170`**, `p95 = 5,93s` (`5934,3ms`) — không phải `$0,006241` (`$0,006241` là của `25` ảnh ngoài mẫu `e9_A0_auto`) và không phải `p95 = 3,57s`.
     - `A1_tesseract_auto` (`n=76`) tốn **`$0,016730`** (không phải `$0,006200`).
     - `A0_high` (`n=76`) tốn **`$0,016369`** (không phải `$0,008256`).
     - `B_canh_tranh_auto` (`n=76`, `32` ca bước 2) tốn **`$0,024671`** (chênh bước 2 `$0,008501`, không phải `$0,019800`).
     - Lưu ý: `PL_C_SO_PHEP_SO.md:194-197` ghi đúng `$0,01617`, `$0,01673`, `$0,01637`, `$0,02467`, nên Bài 26 & 34 đang tự mâu thuẫn với Phụ lục C.
   - **Tác động:** Sai lệch trực tiếp chi phí & độ trễ của các biến thể ảnh 0 GPU và mâu thuẫn giữa các bài trong cùng bộ giáo trình.
   - **Tiêu chí đóng:** Sửa Bài 26 (`:192-194,354`) và Bài 34 (`:3,255`) khớp `KET_QUA_NHIP2A.md` (`$0,016170` & `p95=5,93s` cho `A0` 76 ảnh, `$0,006241` ghi rõ cho `25` ảnh `e9_oos`; `$0,016730` cho `A1`; `$0,016369` cho `A0_high`; `$0,024671` cho `B`).

4. **`[M4]` Hoán đổi mô tả phạm vi Nhịp 2A và Nhịp 2B trong `PL_J_NHAT_KY_THU_NGHIEM_VA_SO_SANH.md`**
   - **Vị trí:** `bai_hoc/giao_trinh/PL_J_NHAT_KY_THU_NGHIEM_VA_SO_SANH.md:99-100`
   - **Evidence:** `PL_J:99` ghi `Giai đoạn 2A ($0,258459)` là *"Đo lại mốc nền sau Nhịp 1, đối chiếu lỗi còn lại trên dev=120, safety_32, test=56..."*. Thực tế theo `KET_QUA_NHIP2A.md` và `KET_QUA_NHIP2B.md`: **Nhịp 2A (`$0,258459`)** là toàn bộ thử nghiệm Mũi 2.2 Sửa lịch (`$0,014046`) + Mũi 2.3 Slide AI (`$0,101715`) + Cụm 3 Ảnh (`$0,142698`); còn **Nhịp 2B (`$0,738446`)** là toàn bộ Mũi 2.1 Chat (`judge_calib_4`, `dev=120` A/A + `H2.1a/b`, `hard_dev=57` `H2.1c`, `safety_32`, `test=56`).
   - **Tác động:** Khiến người đọc hiểu nhầm nguồn gốc chi phí và kết quả của từng nhịp đo.
   - **Tiêu chí đóng:** Sửa `PL_J:99-100` đúng nội dung của `KET_QUA_NHIP2A.md` và `KET_QUA_NHIP2B.md`.

5. **`[M5]` Sai thông số `p50` và USD của Mũi 2.2 (Sửa lịch mức 1) ở Bài 31 & Bài 34**
   - **Vị trí:**
     - `bai_hoc/giao_trinh/31_SUA_LICH_BANG_LOI.md:3,219,511`
     - `bai_hoc/giao_trinh/34_CHO_BAO_LAU_TON_BAO_NHIEU.md:3,253`
   - **Evidence:** Theo `KET_QUA_NHIP2A.md:14-19`: trên `H2.2a_gpt6_low`, `dev_sl` đạt `p50 = 1,61s` (`1607,8ms`), `p95 = 2,51s`, `$0,002869` (nền `aa1/aa2`: `1,81s`/`1,43s`, `$0,002848`/`$0,001469`), và `test_sl` đạt `p50 = 1,64s` (`1638,8ms`), `p95 = 2,38s`, `$0,001814`. Bài 31 & 34 ghi nhầm `p50 = 1,64s (phát triển) / 1,54s (kiểm)` và `1,84s`, `0,002375 USD` (không có trong `KET_QUA_NHIP2A.md` hay `runs_2_2/`).
   - **Tác động:** Lệch thông số tốc độ & chi phí giữa Bài 31/34 với `PL_C` và hồ sơ gốc.
   - **Tiêu chí đóng:** Sửa thành `dev_sl` (`p50=1,61s`, `p95=2,51s`, `$0,002869`) và `test_sl` (`p50=1,64s`, `p95=2,38s`, `$0,001814`); bỏ `1,54s`, `1,84s`, `0,002375 USD`.

6. **`[M6]` Sai chi tiết kiểm thử Đợt 7 trong Bài 38 (`390×844`, `65 ca vòng 2`, `308 ca Qdrant`, `kiểm JS node 9/9`)**
   - **Vị trí:** `bai_hoc/giao_trinh/38_BO_TEST.md:3,257`
   - **Evidence:** Đối chiếu `e_review_dot7_cum1.md:11,32,36`, `e_review_dot7_nhip2.md:45-62` và `backend/tests/test_dot7_cum1.py:384,478`:
     1) Nhịp 1 chỉ chạy Playwright ở khổ **`1536×695`**, không có lượt `390×844` ở Đợt 7;
     2) `65 passed` vòng 2 là của **Nhịp 1**, không thuộc Nhịp 2;
     3) `308 passed` Qdrant ở Nhịp 2 là trên **`10/12` file sạch** (`1` fail sẵn có trên `main` từ Đợt 2 `test_weather_and_feature_routes`, `1` setup `--no-env-file` thiếu key), không nên gộp là *"đều đạt"* thiếu chú thích;
     4) `kiểm JS node (9/9)` không có trong `b_dot7_cum1.md`, `e_review_dot7_cum1.md`, `b_dot7_nhip2.md`, `e_review_dot7_nhip2.md` (`test_dot7_cum1.py` chỉ có `2` bài test gọi `NODE`).
   - **Tác động:** Thổi phồng/lẫn phạm vi kiểm thử tự động và trình duyệt của Đợt 7.
   - **Tiêu chí đóng:** Sửa `38_BO_TEST.md:3,257` khớp chính xác `e_review_dot7_cum1.md` và `e_review_dot7_nhip2.md`.

### Minor (`4`)

1. **`[m1]` Còn `12` chỗ dùng chữ `"cờ"` / `"Cờ tính năng"` trong văn bản giáo trình (vượt ra ngoài dòng đã biết ở `PL_J`)**
   - **Vị trí:**
     - `bai_hoc/giao_trinh/PL_J_NHAT_KY_THU_NGHIEM_VA_SO_SANH.md:11` (`Cờ tính năng` — lưu ý đề bài ghi `:17`, dòng thật là `:11`), `:93` (`không bật cờ mới`), `:112` (`dựng sẵn sau cờ`)
     - `bai_hoc/giao_trinh/PL_F_CON_SO_CHINH.md:246` (`71 cờ mở / 9 cờ tắt`)
     - `bai_hoc/giao_trinh/PL_G_MOI_QUYET_DINH.md:3` (`sau cờ`), `:276` (`sau cờ?`)
     - `bai_hoc/giao_trinh/PL_C_SO_PHEP_SO.md:197` (`đã dựng sau cờ`)
     - `bai_hoc/giao_trinh/PL_D_LOI_DAN.md:142` (`bật cờ kiem_du_bang_chung`)
     - `bai_hoc/giao_trinh/PL_B_TINH_NANG.md:147` (`cờ API slide_designer_ai`)
     - `bai_hoc/giao_trinh/24_VIEC_PHAI_DUNG_THI_CHUONG_TRINH_TINH.md:248` (`gắn cờ báo rõ`)
     - `bai_hoc/giao_trinh/44_HO_SO_THEO_CHU_DE.md:3` (`thống nhất cờ dung_du_phong`)
     - `bai_hoc/giao_trinh/PL_H_MOI_TINH_HUONG_HONG.md:223` (`trả cờ dung_du_phong`)
   - **Tiêu chí đóng:** Thay bằng `"Tính năng"`, `"tính năng"`, `"công tắc"`, `"tùy chọn cấu hình"`, `"dấu"` trên cả 12 vị trí.

2. **`[m2]` Lỗi gõ chữ `"vần/vật"` trong `PL_J_NHAT_KY_THU_NGHIEM_VA_SO_SANH.md:145`**
   - **Evidence:** Ghi `giữ đúng vần/vật cho đường OpenAI ở LICH_V2`; nguồn `NGHIEN_CUU_DOT8_PROMPT_VISION_2026.md:13,68` là giữ đúng cặp **hiện vật–danh hiệu** (`vật–danh hiệu`).

3. **`[m3]` Diễn đạt `P5` và số nhánh bỏ ở `PL_J_NHAT_KY_THU_NGHIEM_VA_SO_SANH.md:93,100`**
   - **Evidence:** `PL_J:93` ghi *"riêng `P5` làm nhẹ không bật cờ mới"* (thực tế `P5` chuyển sang Nhịp 2 Mũi 2.3 `H2.3b`, Nhịp 1 là `P0–P18` trừ `P5`); `PL_J:100` ghi *"bỏ 5 nhánh trượt"*, nhưng bảng ngay dưới có **6** mục bỏ (`H2.1c`, `H2.2b`, `Slide medium`, `H2.3a 214t`, `A1 Tesseract`, `Bước 1 detail="high"`).

4. **`[m4]` Diễn đạt số lượng ca tràn Slide AI ở `PL_I_GIOI_HAN_DA_BIET.md:283`**
   - **Evidence:** Ghi *"tỷ lệ đạt chuẩn ngay lần đầu vẫn là `4/10` (một số lượt đầu vượt nhẹ 1–27 ký tự trước chống tràn tầng 3, phải qua 1 lượt sửa)"*; theo `KET_QUA_NHIP2A.md:36,42`, **`5/10`** ca (`overflow_final`) vẫn còn vượt nhẹ 1–27 ký tự **sau** vòng tự sửa trước bước cắt tầng 3.

---

## 3. Các phần đã kiểm đạt (`PASS`)

- **Rò rỉ repo công khai (`0` vi phạm):**
  - `git diff --check 314d3533..f063e7d0`: **exit 0**.
  - `uv run python .githooks/overlap_scan.py /tmp/hr_v_gt7/*.md`: **`0` `sealed`**, **`0` `golden_q`**, **`0` `golden_a`** (`4` dòng `corpus` ở `24:219,254`, `30:397`, `44:255`, `PL_G:357` đều là dòng cũ có từ trước, không thuộc phần thêm của diff). Đã xoá sạch `/tmp/hr_v_gt7/`.
  - Quét toàn bộ phần thêm của diff: `0` tiền Bedrock/AWS, `0` chi tiết dự án ngoài hay công việc riêng, `0` ghi công ảnh người dùng thấy, `0` nội dung thô từ `data/` hay `*sealed*`.
- **Số đếm phụ lục `PL_A..PL_J` khớp 100%:** chạy đúng logic `data/hoc_cung_D/tools/dem_hang_phu_luc.py` trên `f063e7d0` cho:
  - **`A 202 · B 150 · C 284 · E 240 · F 217 · G 363 · H 219 · I 228 · J 33`** (khớp `00_GIAO_TRINH.md` và bảng đếm của `PL_C`).
  - `backend/config/settings.yaml`: `assistant:` có `80` cờ (`71 true / 9 false`) + `anh.bat: true` = **`72 mở / 9 tắt`** (`slide_designer_cfg`: `low`, `timeout_seconds: 30`; `anh.che_do_tu_choi: mac_dinh`).
- **Đối chiếu nguyên văn `PL_D_LOI_DAN.md` với Python code (`314d3533`):** toàn bộ các khối văn bản nguyên văn trong `PL_D` (`ANSWER_SYSTEM_INSTRUCTIONS`, `ASSISTANT_TOOL_NOTE`, `TIM_KHO_MO_TA`, `_LUAT_TU_CHOI`, `_LUAT_NHIEU_Y`, `KIEM_DU_BANG_CHUNG_NOTE`, `nhac_vong_con_lai`, `VIET_LAI_NHIEU_Y_TEXT`, `_viet_lai_trich_dan_cau`, `SUA_LICH_LOI_DAN_TOI_HOI_BO`, `NHAN_ANH_INSTRUCTIONS`, `NHAN_ANH_INSTRUCTIONS_CANH_TRANH`, `SLIDE_DESIGNER_INSTRUCTIONS`, `mua_nang`, `so_sanh`, `goi_y_luu_tru`) khớp **100%** ký tự với code thật (chỉ có 1 sai lệch tên trường `ket_qua` ở `[M1]`).

---

## 4. Giới hạn của lượt review

- Chỉ đọc & đối chiếu tài liệu/code (`0 USD`), không sửa trực tiếp các file trong `bai_hoc/giao_trinh/`, không chạy lại API model hay test Qdrant/Playwright; các số liệu Đợt 1–6 trong `PL_J` Phần 1 & 2 ngoài Đợt 7 chỉ đối chiếu chéo theo `HIEN_TRANG.md` và `PL_C` / `PL_F` hiện có trên `main`, không mở lại toàn bộ log cũ Phase 1–12.

---

## 5. Decision và bước tiếp theo (Vòng 1 — đã đóng)

- **Decision Vòng 1:** `changes_requested` (`needs_fix`) — `@docs` đã vá đủ `11/11` finding trong `0cf15bd0`.

---

## 6. Review Vòng 2 (`f063e7d0..0cf15bd0`, `09:51 29/11/2026`)

- **Phạm vi kiểm lại:** toàn bộ exact diff `git diff -U0 f063e7d0..0cf15bd0` (`19` file trong `bai_hoc/giao_trinh/`, `+44 / -44` dòng) và kiểm chéo tổng hợp `314d3533..0cf15bd0`.
- **Đối chiếu đóng 11/11 finding (`0` finding mới, `0` sót):**
  - `[B1]` Đóng: `16:265`, `19:241-242`, `PL_J:105`, `PL_C:89`, `PL_F:47` khớp đúng `KET_QUA_NHIP2B.md`; không còn chuỗi sai cũ (`78,2`, `82,2`, `86/110`, `88/107`, `96,6`, `25/29`, `28/29`, `24/24`, `0,1139`, `0,1045`).
  - `[M1]` Đóng: `PL_D:484` sửa thành `chon` (`A` · `B` · `khac` · `chua_du`), `ly_do_ngan` đúng `nhan_anh.py:137-140`.
  - `[M2]` Đóng: `15:3,287`, `21:280`, `34:252` bỏ `26,2%` và ghi đúng `ANSWER_SYSTEM_INSTRUCTIONS 182→192t`, `NHIEU_Y 253→260t`, `ASSISTANT_TOOL_NOTE 164→76t`.
  - `[M3]` Đóng: `26:192-194,354`, `34:3,255` khớp `KET_QUA_NHIP2A.md` (`A0` `$0,016170` / `p95=5,93s`; `25` ảnh OOS `$0,006241`; `A1` `$0,016730`; `A0_high` `$0,016369`; `B` `$0,024671`).
  - `[M4]` Đóng: `PL_J:99-100` trả đúng nội dung Nhịp 2A (`$0,258459`) và Nhịp 2B (`$0,738446`).
  - `[M5]` Đóng: `31:3,219,511`, `34:3,253` khớp `dev_sl` (`1,61s`, `p95=2,51s`, `$0,002869`) và `test_sl` (`1,64s`, `p95=2,38s`, `$0,001814`).
  - `[M6]` Đóng: `38:3,257`, `41:3`, `PL_I:3,338` bỏ `390×844` / `kiểm JS node (9/9)`, tách rõ `65 passed` Nhịp 1, Playwright `1536×695`, và `308` Qdrant trên `10/12` file sạch.
  - `[m1]–[m4]` Đóng: `0` dòng chứa `\b[cC]ờ\b` trong toàn bộ `git diff 314d3533..0cf15bd0`; `"vần/vật"` -> `"cặp hiện vật–danh hiệu"` (`PL_J:145`); `P5` dời Nhịp 2 `H2.3b` & `"6 nhánh"` (`PL_J:24,93,100`, `41:27`); `PL_I:250` ghi đúng `5/10` ca vượt nhẹ `1–27` ký tự sau vòng tự sửa.
- **Kiểm tra tự động trên `0cf15bd0`:**
  - `git diff --check 314d3533..0cf15bd0`: **exit 0**.
  - `uv run --no-sync --offline python .githooks/overlap_scan.py /tmp/hr_v_gt7_r2/*.md` (`19` file sửa): **`0` `sealed`**, **`0` `golden_q`**, **`0` `golden_a`** (`24`, `44`, `PL_G` chỉ còn 4 dòng `corpus` cũ có từ trước). Đã xoá sạch `/tmp/hr_v_gt7_r2`.
  - Đếm hàng phụ lục trên `0cf15bd0` (theo logic `dem_hang_phu_luc.py`): **`A 202 · B 150 · C 284 · E 240 · F 217 · G 363 · H 219 · I 228 · J 33`** (khớp 100%).
- **Decision Vòng 2:** **`ready`** — `origin/p24-d-giao-trinh-dot7` (`0cf15bd0`) đủ điều kiện để `@coordinator` gộp (`--squash`) vào `main` và gỡ công việc khỏi `VIEC_DANG_MO.md`.

Một dòng cuối: Lượt review Vòng 2 kiểm trọn delta `f063e7d0..0cf15bd0` và bộ kiểm tự động trên `0cf15bd0` (`0` đồng); phần KHÔNG kiểm lại là 11 file Đợt 7 không bị chạm ở Vòng 2 và log lịch sử Phase 1–12; hướng rộng hơn đã có đủ căn cứ gộp `--squash`; đếm rẻ nhất tiếp theo không cần nữa cho nhánh này trước khi gộp.
