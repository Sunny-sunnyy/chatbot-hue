# STATUS_A — Phiên điều phối A (`agy` CLI)

Cập nhật: `15:23 29/11/2026` (giờ `date`) — **KẾT PHIÊN SẠCH SAU TRỌN ĐỢT 8 (`a766a188` code, `c82f5b1c` giáo trình, `75 MỞ / 9 TẮT`, `$1,456176` hợp lệ OpenAI) + VÒNG TỰ CẢI TIẾN `improve-workflow`.**

## 1. Đang giữ vai trò & phạm vi
- Phiên điều phối A khép phiên `/swarm` ngày 29/11/2026 sau khi hoàn tất trọn vẹn Giáo trình Đợt 7 (`bffc76e0`), trọn Đợt 8 (`8.0 → 8.4`), gộp code (`a766a188`) + giáo trình (`c82f5b1c`), chạy vòng tự cải tiến (`SO_CAI_TIEN_CACH_LAM.md`) và cập nhật đầy đủ hồ sơ kết phiên (`WORKFLOW.md` §8).

## 2. Đã xong trong phiên hiện tại (`$1,456176` hợp lệ OpenAI / `~$1,492` gồm `~$0,036` vá harness ban đầu)
- Review chéo 2 vòng & `--squash` giáo trình Đợt 7 lên `main` (`bffc76e0`).
- Thiết kế, kiểm toán `0 USD` và chạy đủ 5 mũi Đợt 8 (`8.0`, `8.1a`, `8.1b`, `8.1c` bỏ, `test=56`, `8.2`, `8.3` bỏ, `8.4` 41 câu khó `win_dot8_3`: `35/41` máy / `36/41` đọc tay, `0/41` chạm trần, `0/41` `retracted`).
- Gỡ dead code `8.1c` & `8.3`, bật 3 công tắc thắng (`75 MỞ / 9 TẮT`), review chéo 3 vòng qua `2,498` + `5` ca test (`0` failed) & `--squash` lên `main` (`a766a188`).
- Cập nhật `31` file `bai_hoc/giao_trinh/`, review chéo 3 vòng (`0/0/0`, `0` từ `"cờ"`) & `--squash` lên `main` (`c82f5b1c`).
- Chạy vòng `improve-workflow` (`0` luật chữ mới), dọn sạch `/tmp/hr_e_dot8_run` + cổng `8015`, cập nhật toàn bộ sổ trạng thái + `MEMORY.md` + `report_agent/2026-11-29/TONG_HOP.md`.

## 3. Việc đầu tiên tiếp theo (khi mở phiên mới)
- Đọc `VIEC_DANG_MO.md` §A.2 và hỏi Hiếu từng câu: (1) `A0` vs `doi_chieu_canh_tranh` (`v1`); (2) duyệt xoá 7 nhánh Đợt 6–8 đã `--squash`; (3) mở **Đợt 9** (nhãn web `"Tham khảo thêm từ web"`, Alias, lập lịch tự do `CanonicalItinerary`, chống tiêm lệnh gián tiếp + test bẫy, `Pre-flight Check` 6 dịch vụ ngoài, và đề bài chi tiết/chuyên sâu cho GPT 6.2 Sol nếu Hiếu mở).

## 4. Tài nguyên & Chi phí khi cập nhật
- `git worktree list`:
  - `/home/minhhieu/hue_rag` (`[main]`)
  - `/home/minhhieu/.gemini/antigravity-cli/worktrees/e5113bcb-3107-4aaa-ad1f-08e890d0d883/swarm-builder-01507bd6` (`[p25-b-dot8-code]`, hết phiên `/swarm` tự dọn)
  - `/home/minhhieu/.gemini/antigravity-cli/worktrees/e5113bcb-3107-4aaa-ad1f-08e890d0d883/swarm-docs-7bc2e035` (`[p25-d-giao-trinh-dot8]`, hết phiên `/swarm` tự dọn)
- `ls -d /tmp/hr_*`: rỗng (`NO_TMP_HR`).
- `ss -ltn | grep -E ':80[0-9][0-9]'`: rỗng (`PORTS_CLEAN`).
- **Qdrant (`hue_rag-qdrant-1`, cổng 6335):** đang BẬT (`9.540` điểm).
- **Chi phí OpenAI phần test nhóm:** Đợt 8 **`$1,456176`** hợp lệ từ log (`~$1,492` gồm vá harness `8.2/8.3`), lũy kế toàn dự án **`~$4,28 USD`** (`~$4,31 USD`).

## 5. Đã thử / Tự kiểm trước kết phiên
- Kiểm `2,498` ca Qdrant/offline (`111/116` file `test_*.py`) trên `54d479e4` + `5` ca `test_static_ui.py` trên `main @ a766a188`.
- Kiểm `git diff --check`, `0` từ `"cờ"` trên `bai_hoc/giao_trinh/`, `wc -c` các file mở phiên `< 24.000` B, và `git status` sạch sau commit bàn giao.

## 6. Nợ / Hoãn có lý do
- `K19` dấu chấm, `K12/K32` dao động 1 lượt (nằm trong dải nhiễu `41` câu khó); chạy bù 1 lượt sửa lịch & bộ kín cuối sau khi xong Đợt 9 trước Deploy AWS.

## 7. Bẫy phiên này
- Đừng quên chạy toàn bộ file `load_settings`/`create_app` trên Qdrant `:6335` (`0 USD`) ngay khi đổi mặc định `settings.yaml`; luôn đưa đường dẫn `/home/minhhieu/hue_rag/...` dạng text thuần cho Hiếu; không gõ `@tên_worker` trong tin báo của worker.
