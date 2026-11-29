# CURRENT_HANDOFF — nhật ký theo giờ của ngày

Cập nhật: `15:23 29/11/2026` (phiên điều phối A — **HOÀN TẤT & `--squash` TRỌN ĐỢT 8 (`a766a188` code + `c82f5b1c` giáo trình 31 file, `75 MỞ / 9 TẮT`, `$1,456176` OpenAI) · ĐÃ `--squash` GIÁO TRÌNH ĐỢT 7 (`bffc76e0`) · ĐÃ CHẠY VÒNG TỰ CẢI TIẾN `improve-workflow` & KẾT PHIÊN SẠCH**). Sổ việc — việc đang mở, ai làm, quyết định đang chờ — là `session_prompt/VIEC_DANG_MO.md`; trang này KHÔNG chép bước kế.

## PHIÊN SAU ĐỌC TRƯỚC
1. `AGENTS.md` (tự nạp) ⇒ `session_prompt/START_SESSION.md` ⇒ `session_prompt/HIEN_TRANG.md` (đủ) ⇒ `data/bo_nho_agent/MEMORY.md` (cây chính, ngoài git) ⇒ `session_prompt/VIEC_DANG_MO.md` khối đầu + mục `A.2` ⇒ `session_prompt/sessions/STATUS_<X>.md`.
2. Máy mở lại: kiểm Qdrant (`docker compose up -d qdrant`, cổng **6335**, phải đủ **9.540 điểm**; kiểm loopback trong sandbox chuẩn bị chặn); cổng `80xx`/`888x` trống (`0` tiến trình uvicorn tạm). Nếu bật hệ thống cho Hiếu xem kết quả Đợt 8, nhắc Hiếu tự chạy `scripts/bat_he_thong.sh` để nạp bản `main` mới.
3. Mở phiên mới, hỏi Hiếu **từng câu một** 3 việc trong `VIEC_DANG_MO.md` §A.2: (1) chọn `A0` vs `doi_chieu_canh_tranh` (`v1`); (2) duyệt xoá 7 nhánh Đợt 6–8 đã `--squash`; (3) mở **Đợt 9** (nhãn web bỏ `"chưa kiểm"` → `"Tham khảo thêm từ web"`, Alias, lập lịch câu tự do `CanonicalItinerary`, chống tiêm lệnh gián tiếp + test bẫy, `Pre-flight Check` 6 dịch vụ ngoài, và/hoặc soạn đề bài **chi tiết, chuyên sâu toàn bộ** cho GPT 6.2 Sol có Playwright E2E UX).
4. Nhật ký trước đó: `report_agent/2026-11-29/TONG_HOP.md`, `report_agent/2026-11-28/TONG_HOP.md`, `session_prompt/archive/CURRENT_HANDOFF_LICH_SU_2026-11-28.md`.

## Ghi trong ngày 29/11/2026
- `15:23 29/11/2026` — KẾT PHIÊN SẠCH SAU TRỌN ĐỢT 8 + VÒNG TỰ CẢI TIẾN (`improve-workflow`, `0 USD`):
  - **Giáo trình Đợt 7 (`bffc76e0`):** `@verifier` (`e_review_giao_trinh_dot7.md`) review 2 vòng (`1B+6M+4m` ⇒ `0/0/0`), `@docs` sửa sạch ở `0cf15bd0`, `--squash` 30 file lên `main`.
  - **Đợt 8 đo thực nghiệm (`$1,456176` hợp lệ / `~$1,492` gồm `~$0,036` vá harness `8.2/8.3`):**
    - `8.0` (`$0,069989`): `required_facts_158`, `calib_8 = 8/8`, A/A `fact_cov ±3,70 pp`, `±4 PASS`, nền `h21b` `92/120` (`OOS 11/12` lọt `case 160`).
    - `8.1a` (`$0,170255` — GIỮ): `dev OOS 12/12` (cứu `case 160`), `safety_32 = 0` cả 4 chỉ số, `bo_e B1/B2 = 0/10`, `so_y_gpt6` + cứu citation `lam_thay`.
    - `8.1b` (`$0,141798` — GIỮ): `dev strict_adj 91,3%`, `halluc 18 → 13`, `fact_cov 0,8202`; xác nhận held-out `test=56` (`$0,059519`): `OOS 6/6`, `false_refusal 2/50 → 0/50` (`case 87` Festival Huế 2000), `strict_adj 83,0% → 85,4%`, `misattr 2 → 0`, `halluc 12 → 9`, `cit_cau_flag = 0`.
    - `8.1c` (`$0,119836` — BỎ): `0,0 pp` cache (`82,7%/91,8%`), `+46,8%` reasoning `tim_kho`, `case 141` tụt.
    - `8.2` (`$0,077644` — GIỮ `low`): `bieu_mau` `so_cau_du_phong 3 → 1`, `so_tay` cache `0% → 47,2%` (`-23,4%` USD), `ho_so low` (`10,5s`, `-12,9%` USD vs `med +89,9%`), `tra_web WebSectionOutput` `0/15` rò `SUC_KHOE` (`-8,2%` USD), tổng `-16,6%` USD.
    - `8.3` (`$0,077761` — BỎ `v2/v2b`): `v2` `40/55`, `v2b` `49/55 < 50/55` ⇒ giữ `mac_dinh` `A0` & `v1` dự phòng.
    - `8.4` (`41 câu khó`, 3 lượt `win_dot8_1/2/3` + Bước A = `$0,699445`, lượt cuối `$0,218116`): vá tích hợp `lam_thay` ↔ `dinh_tuyen_gpt6`, cứu `K19/K20/K23/K25` và tách sạch `so_y_gpt6` để giữ `case 160` `3/3` độc lập; `win_dot8_3` (`5e78b6e1`) đạt **`35/41` máy / `36/41` đọc tay**, **`0/41` chạm trần**, **`0/41` `retracted`**, `K17,20,23,25,26 = 5/5`.
  - **Gộp Đợt 8 code (`a766a188`) & giáo trình (`c82f5b1c`):** `@builder` dọn sạch dead code `8.1c`/`8.3`, bật 3 tính năng (`75 MỞ / 9 TẮT`), vá `[M1]` (4 test cũ) và `[M2]` (`assistant.py:1856` nhường `nho_cau_tra_loi`); `@verifier` chạy Vòng 3 **`111/116` file `2,498` ca PASS** (`0` failed) + A chạy `test_static_ui.py` **`5 passed`** trên `a766a188`. `@docs` cập nhật `31` file giáo trình + `@verifier` review 3 vòng (`0/0/0`, `0` từ `"cờ"`).
  - **Vòng tự cải tiến & Kết phiên (`improve-workflow`):** `0` luật chữ mới; ghi 4 con số + đối chiếu hai chiều + 4 bẫy mới ngày 29/11 vào `SO_CAI_TIEN_CACH_LAM.md`; dọn sạch `/tmp/hr_e_dot8_run`, cổng `8015`, cập nhật `HIEN_TRANG.md`, `VIEC_DANG_MO.md`, `STATUS_A.md`, `TONG_HOP.md`, `MEMORY.md`.
- `09:34–10:01 29/11/2026` — Chốt Phương án 1 Đợt 8 + đóng hẳn MCP ngoài + mở `/swarm` Wave 1 (`KE_HOACH_DOT8.md` `95a7ae8be1b8`) & Mũi `8.0`.
