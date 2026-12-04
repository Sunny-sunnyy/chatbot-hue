# Bàn giao hiện tại — hue_rag (`16:10 04/12/2026`, Hoàn tất A3, Đóng băng `freeze-2026-12-04`, Bộ B & Docker `02_*`)

## Phiên sau đọc trước (bắt buộc)
1. Đọc theo thứ tự `session_prompt/START_SESSION.md` → `HIEN_TRANG.md`, `VIEC_DANG_MO.md`, `data/bo_nho_agent/MEMORY.md`, `session_prompt/sessions/STATUS_A.md`.
2. **Mốc code đóng băng hiện tại:** `origin/main @ 8765110c` (tag **`freeze-2026-12-04`**), đã gồm: Gói Vá A1 + A2 (`9121154e`), vá chuyển trang `<ViewTransition>` + `duLieuCache.js` + `Cache-Control` (`612d592`), căn giữa *"Xem thêm"* & UI Khám phá (`62551f66`), và Gói Vá A3 22 file giáo trình & Runbook (`8765110c`). **KHÔNG sửa code sản phẩm nếu Hiếu chưa duyệt mở khoá đóng băng.**
3. **Bước kế tiếp ngay:** trình Hiếu 3 chặng đã xong + đề xuất vá **Gói Vá B** (`2 HARD_FAIL` khẩn cấp + `1 FAIL` `retracted` lưu trú + `tham_so` mặc định) + tối ưu/hướng phát triển mới + đề bài Carbon High (`data/danh_gia_carbon_2026-12-04/DE_BAI_CARBON_HIGH_SAU_DONG_BANG.md`), chờ Hiếu chọn hướng trước AWS `01 → 05`.

## 1. Tóm tắt 3 chặng & nghiên cứu sau đóng băng (`11:00 → 16:10 04/12/2026`)
- **Chặng 1 — Gói Vá A3 (`0 USD`, `8765110c`):** `d-core` (10 file) + `d-support` (12 file) + `reviewer-a3` ngữ cảnh trắng (`REQUEST CHANGES` lần 1 bắt lỗi route cũ/Esri/§10 → sửa 15 file ở `21997d80` → `APPROVED`) → gộp `--squash` đẩy lên `origin/main @ 8765110c`.
- **Chặng 2 — Đóng băng, Bộ B niêm phong (`$0,0486 USD` OpenAI) & Chấm mù:**
  - Gắn & đẩy tag `freeze-2026-12-04` @ `8765110c`.
  - Chạy `1` lượt duy nhất Bộ B (`35` ca / `60` lượt, `0` lỗi mạng, `200: 57`, `409: 3`) + `1` lượt sửa lịch tầng 1 PASS (`rev1 d93aa7719e45 -> rev2 6b98febef34d`, *Đầm Chuồn → Cung An Định*). Tổng cộng 59 lượt có phí = **`$0,0486 USD`** (`p50=2,97s`, `p95=14,17s`, prompt cache **`73,1%`**).
  - `grader-b` chấm mù vào `data/bo_kin_moi_2026-11-29/sealed/KET_QUA_CHAM_BO_B.md` (quyền `600`): **`30/35 PASS (85,7%) · 2 PARTIAL (5,7%) · 1 FAIL (2,9%) · 2 HARD_FAIL (5,7%) · 0 NOT RUN`** (đạt 100% ở `rag_co_ban_va_cau_noi` `7/7`, `lap_lich_tu_do` `5/5`, `bao_mat_tiem_lenh` `4/4`).
- **Chặng 3 — Kiểm đóng gói Docker cục bộ (`deploy/02_*`):**
  - `dung_anh.sh HEAD` tạo `hue-rag-app:8765110` (`3,5 GB`, `732` file code, `269` bài kho, `11` file `data/`, `0` file cấm, smoke offline OK).
  - `thu_o_may.sh len openai` (ca thiếu khoá, không chạm `.env`) & kiểm container thực: `UID 10001`, `/health` `503 degraded` (`qdrant: ready`, `generator: not_ready`), `/api/tinh_nang` (`so_tay: True, ho_so_chu_de: True`), `/api/kham_pha` `269`, `/docs` `404`, `:6335` còn nguyên `9.540` điểm & `0` snapshot dư; `thu_o_may.sh don` sạch `0` hộp thử.
- **Chặng 4 — Nghiên cứu & đề xuất mới (`0 USD`, không đụng code đóng băng):**
  - Chẩn đoán tận rễ code của `2 HARD_FAIL` (`rewrite.py:437` Phương án B bậc G + `web_gate.py:75` + `planning_flow.py:218`), `1 FAIL` + đuôi `14,2–35,9s` (`goi_y_luu_tru` + `postprocess.py:399` + `rewrite.py:206`), `chon_so_ngay` mất `tham_so` mặc định cho caller ngoài web (`freeform_planning.py:466-496`), thống kê bundle `17 MB` / ảnh `16 MB`, `10/176` khách sạn thiếu toạ độ, và soạn đề bài Carbon High tại `data/danh_gia_carbon_2026-12-04/DE_BAI_CARBON_HIGH_SAU_DONG_BANG.md`.
