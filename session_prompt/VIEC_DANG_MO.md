# Việc đang mở (sổ việc — cập nhật `13:15 30/11/2026`: KẾT PHIÊN `30/11` · CHỐT DỪNG THÊM TÍNH NĂNG Ở `main @ ff5be449` · CHỜ HIẾU TỰ TEST E2E & CHẤM BỘ B)

> Sổ điều phối. Luật: `Session_Prompt.md`; cách làm: `WORKFLOW.md`. Hạn 120 dòng.

## A. Đợt kế tiếp — Hiếu tự test E2E, vá gọn lần cuối (nếu có), chấm Bộ B & Deploy (`main @ ff5be449`)

- **Đã hoàn tất & gộp `main` trong đợt `30/11` (`0 USD` OpenAI):**
  1. Đọc & đối chiếu `gửi chatgpt/2026-11-30/KET_QUA_6_2_SOL_KHAO_SAT_HUETRIPO_VA_NANG_CAP_HUE_RAG.md`.
  2. **Giao diện & Bản đồ (`main @ 3221956f`, 13 file):** khung chat nổi `512×595/660` + nút Phóng to/Thu gọn `672×602/760` (giữ `<ChatView />`, câu/ảnh nháp, thẻ lịch; mobile khóa cuộn & giữ focus); tiêu đề Trang chủ PA A `"Khám phá Huế"` + câu dẫn mới (`[cách đọc, CHƯA xác nhận — đổi B/C trong 1 phút nếu Hiếu muốn]`); cuộn mượt 1 lần qua `IntersectionObserver` trên 4 file CSS; Bản đồ tìm không dấu (`timBai.js`) + zoom 16 + popup ảnh tự host (`45/45`) & **"Đọc bài chi tiết"** (`45/45` bài kho). Kiểm: `24 passed` + Playwright 3 màn hình + reduced motion (`verifier_review_p28_ui_bando.md`).
  3. **Phương án 2 — 40 Homestay sạch (`main @ 03de6b1e`, 7 file):** tải `826/826` lưu trú `huetripo`, lọc `183` homestay → `155` đạt rào sạch → chọn **40 homestay** (`28` trung tâm, `5` phía tây, `2` ven biển bắc, `5` phía nam; `0` giá phòng, `0` SĐT/email, `0` ảnh ngoài, `<= 25 km`) vào `data/cao_huetripo_homestay_2026-11-30/bang_luu_tru_lich_v8_homestay.json` (`176` cơ sở = `136` khách sạn `v7` giữ nguyên + `40` homestay). Lên kế hoạch giữ nguyên 136 khách sạn; `#/cho-o` thêm lọc `"Homestay"`, `goi_y_luu_tru` thêm `hang_sao="homestay"`. Kiểm: `102 passed` trên 8 bộ test + Playwright `#/cho-o` (`verifier_review_p28_homestay.md`) + `dung_ngu_canh.py --chi-kiem` đủ `9/9` file bảng riêng tư (`thiếu 0`).
  4. **Giáo trình (`main @ ff5be449`, 14 file):** đồng bộ `bai_hoc/giao_trinh/` (`0` từ `"cờ"`), qua `@verifier` duyệt.
- **Chốt dừng từ Hiếu (`13:08–13:15 30/11`):** không cào thêm homestay/mảng mới, không tạo thêm đề bài GPT 6.2 Sol trước khi tự test.
- **Bộ B niêm phong (`data/bo_kin_moi_2026-11-29/sealed/bo_b_final_sealed.jsonl`):** `35` ca / `60` lượt (`54` chat + `3` `.pptx`), **CHƯA TỪNG MỞ**, giữ chấm đúng `1` lần trên bản đóng băng cuối.

### A.1. Lộ trình phiên sau
1. Hiếu chạy `scripts/bat_he_thong.sh` xem giao diện mới và tự test E2E theo `guides/KICH_BAN_TEST_E2E_TOAN_BO_DU_AN.md` (chốt mẫu câu Trang chủ A/B/C và có giữ/bỏ 1 mục `#34 Nhà nghỉ Mỹ Lem` khỏi danh sách Homestay không).
2. Vá gọn (nếu có) → chấm **Bộ B niêm phong** đúng `1` lần → bật Docker Desktop dựng/thử ảnh local (`02`) → Hiếu chạy AWS `01 → 05` → dọn nhánh.

### A.2. Nhánh Git đang giữ (chờ Hiếu duyệt xoá)
- Đợt 9 + `deploy/` + `p28-*` đã `--squash`: `p26-*` (11 nhánh), `p27-*` (9 nhánh), `p28-ban-do-nang-cap`, `p28-ui-chat-hieu-ung`, `p28-homestay-huetripo`, `p28-giao-trinh-ui-bando`, `stash@{0}`, 12 worktree `swarm-*`.
- 9 nhánh hồ sơ giữ đối chiếu: `thu-b-mo-doc-tiep` · `thu-c-khung-truoc` · `thu-b-ba-duong-tim` · `thu-b-dem-loi-dan` · `p9-b-dem-y-go-tat-2` · `p9-c-ve-loi-nho` · `p9-c-sua-2-het-vong` · `p9-b-vong-cuoi-chu-2` · `p9-e-chi-sang-len-ke-hoach`.
