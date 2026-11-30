# Trạng thái Session A (`Điều phối`, `12:09 30/11/2026` — Xong đợt nâng cấp UI/Bản đồ + 40 Homestay + Giáo trình)

## 1. Đang ở đâu
- Đón kết quả GPT 6.2 Sol (`KET_QUA_6_2_SOL_KHAO_SAT_HUETRIPO_VA_NANG_CAP_HUE_RAG.md`), điều phối `/swarm` hoàn tất và gộp vào `main`:
  - `3221956f`: Nâng cấp Khung chat nổi (`512px`/`672px`), tiêu đề Trang chủ (`"Khám phá Huế"`), chuyển động cuộn mượt 1 lần (`IntersectionObserver`), và Bản đồ tìm không dấu + popup ảnh/link bài (`24 passed` + Playwright 3 viewport + reduced motion).
  - `03de6b1e`: Thử nghiệm cào lọc sạch **40 Homestay** từ `huetripo.hue.gov.vn` (đạt cổng `155 >= 20`) vào bảng `bang_luu_tru_lich_v8_homestay.json` (`176` cơ sở), mở lọc Homestay ở `#/cho-o` và `goi_y_luu_tru` (`102 passed` + Playwright `#/cho-o`).
  - Nhánh `p28-giao-trinh-ui-bando` (`c52d05bf`): đồng bộ 14 bài/phụ lục `bai_hoc/giao_trinh/` (`0` từ `"cờ"`), đã `--squash` chuẩn bị commit cùng `TONG_HOP.md` và 2 báo cáo review.

## 2. Thứ đang chạy & Vệ sinh máy (`WORKFLOW.md §8`)
```text
12:09 30/11/2026
/home/minhhieu/hue_rag                                                                                                 03de6b1e [main]
/home/minhhieu/.gemini/antigravity-cli/worktrees/564f23e7-108a-4ad2-b3ed-f1aefa76d45b/swarm-docs-bc26ca85              c52d05bf [p28-giao-trinh-ui-bando]
/home/minhhieu/.gemini/antigravity-cli/worktrees/564f23e7-108a-4ad2-b3ed-f1aefa76d45b/swarm-homestay-scraper-ad03af2f  5b44b3a0 [p28-homestay-huetripo]
/home/minhhieu/.gemini/antigravity-cli/worktrees/564f23e7-108a-4ad2-b3ed-f1aefa76d45b/swarm-map-upgrade-85a5d32b       93f84ce0 [p28-ban-do-nang-cap]
/home/minhhieu/.gemini/antigravity-cli/worktrees/564f23e7-108a-4ad2-b3ed-f1aefa76d45b/swarm-ui-chat-motion-c1581506    ad202994 [p28-ui-chat-hieu-ung]
/home/minhhieu/.gemini/antigravity-cli/worktrees/67e5ac21-883b-4e56-ab48-dc2cd6cae76f/swarm-deploy-docs-d20ff435       239f1796 [p27-deploy-docs]
/home/minhhieu/.gemini/antigravity-cli/worktrees/67e5ac21-883b-4e56-ab48-dc2cd6cae76f/swarm-deploy-infra-bea3eb57      dc142f1d [p27-deploy-infra]
/home/minhhieu/.gemini/antigravity-cli/worktrees/7d433421-e042-4c54-a132-db834d3361df/swarm-backend-5042546d           fc9bd90d [p26-b-dot9-fix62]
/home/minhhieu/.gemini/antigravity-cli/worktrees/7d433421-e042-4c54-a132-db834d3361df/swarm-docs-a78826b9              ce805c60 [p26-d-giao-trinh-fix62]
/home/minhhieu/.gemini/antigravity-cli/worktrees/7d433421-e042-4c54-a132-db834d3361df/swarm-frontend-ff951c28          d921de32 [p26-c-dot9-fix62]
/home/minhhieu/.gemini/antigravity-cli/worktrees/c93a6947-0c77-4cbd-9785-01b9a732a5ab/swarm-backend-828cf228           f9f2a2e2 [p27-fix2-bo-a]
/home/minhhieu/.gemini/antigravity-cli/worktrees/c93a6947-0c77-4cbd-9785-01b9a732a5ab/swarm-deploy-docs-20e9e01f       d91aafe6 [p27-e2e-test-guide]
/home/minhhieu/.gemini/antigravity-cli/worktrees/c93a6947-0c77-4cbd-9785-01b9a732a5ab/swarm-deploy-infra-58cc7876      94cb9747 [p27-fix2-deploy-infra]
NO_TMP_HR
PORTS_CLEAN
```
- Qdrant `:6335` và mọi cổng `80xx`/`888x` đều trống (`PORTS_CLEAN`).
- Thư mục `report_agent/2026-11-30/nhận xét của hiếu/` giữ untracked ngoài git.

## 3. Việc giao / trạng thái worker `/swarm`
- Tất cả worker phiên này (`map-upgrade`, `ui-chat-motion`, `homestay-scraper`, `docs`, `verifier`, `monitor`) đã xong việc và ở trạng thái `waiting` (giữ nguyên worktree tới khi Hiếu duyệt dọn).

## 4. Thay đổi cấu hình & chi phí
- `settings.yaml`: cập nhật `assistant.lich_trinh_bang_luu_tru` sang `../data/cao_huetripo_homestay_2026-11-30/bang_luu_tru_lich_v8_homestay.json` (`176` cơ sở; giữ nguyên toàn bộ 76 công tắc mở / 9 tắt và `gpt-6-luna`).
- Phí OpenAI cả đợt trưa `30/11`: **`0 USD`** (chỉ chạy pytest offline, Vite build, cào danh mục công khai và Playwright Chromium không `.env`).

## 5. Bẫy ghi nhận (cho `SO_CAI_TIEN_CACH_LAM.md`)
- Trên `TrangBanDo.jsx`, gọi `marker.openPopup()` TRƯỚC `map.flyTo()` khiến `autoPan` xung đột với hoạt ảnh bay và làm nửa trên ảnh popup bị cắt ở mép trên `.bd-khung` trên ảnh chụp thật; nhờ soi trực tiếp ảnh chụp `shot_3_ban_do_popup_1536x695.png` của `verifier` đã phát hiện và vá dứt điểm bằng `map.once("moveend", ...)` + `autoPanPaddingTopLeft: [16, 20]`.

## 6. Việc dở / Tồn đọng
- Chờ Hiếu `13:00` xác nhận mẫu câu Trang chủ (A hay B/C), chạy `scripts/bat_he_thong.sh` xem giao diện & test E2E → vá gọn (nếu có) → chấm **Bộ B niêm phong** đúng `1` lần → Docker local (`02`) → AWS `01 → 05`.
