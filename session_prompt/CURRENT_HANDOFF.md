# Bàn giao hiện tại — hue_rag (`10:56 30/11/2026`, Kết phiên trưa `30/11` — Sẵn sàng mở phiên mới đón kết quả 6.2 Sol & triển khai đợt nâng cấp UI/Bản đồ/Dữ liệu)

## Phiên sau đọc trước
- **Bối cảnh chốt lại tại `main @ 1be32480` (+ commit kết phiên này):**
  1. **Deploy AWS `01 → 05` & Vá `A-12` đã xong trọn 2 vòng soát GPT 6.2 Sol (`9dd1c863`, `9ad1c283`, `24552ed8`, `1f59ab97`)** và đã có hướng dẫn kiểm thử E2E đầy đủ cho Hiếu tại `guides/KICH_BAN_TEST_E2E_TOAN_BO_DU_AN.md` (`be350e4b`, 36 ca gồm 20 ca `[Lõi]`).
  2. **Khảo sát thật 4 mũi trang tham khảo `https://huetripo.hue.gov.vn/` đã xong** (`data/tham_khao_huetripo_2026-11-30/01_UI_UX_VA_ANIMATION.md`, `02_TRO_LY_AI_VA_HARNESS.md`, `03_TRIP_PLANNER_VA_BAN_DO.md`, `04_DU_LIEU_VA_KE_HOACH_CAO.md` + ảnh chụp thật):
     - UI/Animation: trang chủ họ mượt nhờ `GSAP ScrollTrigger` `once: true` (trong khi `hue_rag` dùng `animation-timeline: view()` scrub theo con lăn); khung chat họ có nút phóng to tại chỗ.
     - Trợ lý AI & Trip Planner: lúc test `10:25–10:43` toàn bộ `apihuetripo.hue.gov.vn` trả `502` thiếu CORS; qua mã công khai thấy Harness của `hue_rag` vượt trội hơn hẳn; điểm sáng nhất cần học là `/ban-do-du-lich` (ô tìm kiếm + popup ảnh/chi tiết).
     - Dữ liệu (`11` endpoint `/api/Public/*`, `3.894` thực thể, `pageSize=100`): `/dat-phong` 404 (chỉ là danh bạ tĩnh có nhiều giá/giờ seed), nhưng có nguồn dữ liệu sạch giá trị gồm `183` homestay + `44` phường/xã mới, `162` quán ăn giàu dữ liệu, `26` đặc sản kèm điểm bán, `155+12` phương tiện/thuê xe.
  3. **Quyết định mới của Hiếu (`10:56 30/11`):** Hiếu đồng ý các hướng nâng cấp UI/UX (mở rộng khung chat nổi + nút Phóng to/Thu gọn, đổi câu Trang chủ, animation mượt 1 lần, nâng cấp Bản đồ) và cho phép **cào dữ liệu công khai có chọn lọc từ `huetripo.hue.gov.vn`** (không cần đặt phòng thật). Đã soạn và Hiếu đã gửi đề bài `gửi chatgpt/2026-11-30/DE_BAI_6_2_SOL_KHAO_SAT_HUETRIPO_VA_NANG_CAP_HUE_RAG.md`.
- **Việc ĐẦU TIÊN khi mở phiên mới:**
  1. Đón file kết quả `gửi chatgpt/2026-11-30/KET_QUA_6_2_SOL_KHAO_SAT_HUETRIPO_VA_NANG_CAP_HUE_RAG.md` (khi Hiếu báo có kết quả), đọc kỹ phần kiểm chéo & 3 mẫu câu Trang chủ + phản biện cào dữ liệu.
  2. Nhắc lại cách hiểu chốt 1 lượt với Hiếu (chọn câu Trang chủ, chốt Giỏ A/Giỏ B dữ liệu cào & tiêu chí giữ chất lượng kho 269 bài), rồi nhắc Hiếu gõ `/swarm` để chia nhánh xây song song + review chéo.
  3. **Lưu ý máy & dữ liệu:** Qdrant `:6335` đang tắt (bật lại bằng `scripts/bat_he_thong.sh` khi cần test/server/eval); **Bộ B niêm phong (`data/bo_kin_moi_2026-11-29/sealed/bo_b_final_sealed.jsonl`) CHƯA TỪNG MỞ**, giữ nguyên để chấm đúng 1 lần sau khi xong đợt nâng cấp và Hiếu test E2E xong; thư mục `report_agent/2026-11-30/nhận xét của hiếu/` (chứa ảnh `1.png` của Hiếu) là untracked trên máy, không tự commit.
