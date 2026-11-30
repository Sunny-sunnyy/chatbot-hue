# Việc đang mở (sổ việc — cập nhật `12:09 30/11/2026`: ĐÃ XONG ĐỢT NÂNG CẤP UI/BẢN ĐỒ + 40 HOMESTAY + GIÁO TRÌNH · CHỜ HIẾU `13:00` XÁC NHẬN & TEST E2E)

> Sổ điều phối. Luật: `Session_Prompt.md`; cách làm: `WORKFLOW.md`. Hạn 120 dòng.

## A. Đợt hiện tại — Chờ Hiếu chốt câu Trang chủ, tự test E2E, chấm Bộ B & Deploy (`main @ 03de6b1e` + giáo trình đang gộp)

- **Đã xong trọn vẹn (`11:16 – 12:09 30/11/2026`, `0 USD` OpenAI):**
  1. Đọc & đối chiếu `gửi chatgpt/2026-11-30/KET_QUA_6_2_SOL_KHAO_SAT_HUETRIPO_VA_NANG_CAP_HUE_RAG.md`.
  2. **Giao diện & Bản đồ (`main @ 3221956f`):**
     - **Khung chat nổi (`App.jsx`, `index.css`):** mặc định `512×595` (`1536×695`) / `512×660` (`1440×900`) + nút **Phóng to / Thu gọn** (`672×602` / `672×760`, giữ nguyên `<ChatView />`, câu nháp, ảnh nháp, thẻ lịch); mobile giữ 1 chế độ toàn màn gọn + khóa cuộn nền + giữ focus.
     - **Trang chủ (`Song.jsx`, `song.css`):** áp tạm PA A (`"Khám phá Huế"` + câu dẫn mới) `[cách đọc, CHƯA xác nhận — Hiếu chốt lại hoặc đổi B/C lúc 13:00]`; bỏ blur lúc tải để ô hỏi dùng ngay.
     - **Chuyển động cuộn mượt 1 lần (`hieuUng.js`, `hieu_ung.css`, `gt.css`, `kp.css`, `lkh.css`):** bỏ hết 4 khối `@supports (animation-timeline: view())`, gom về 1 `IntersectionObserver` (`once: true`), không đè `.nang:hover`, tôn trọng `giamChuyenDong()`.
     - **Trang Bản đồ (`cong.py`, `TrangBanDo.jsx`, `co.css`, `test_ban_do_lich.py`):** thêm ô tìm kiếm không dấu (`timBai.js` + chọn phím), zoom 16 rồi mở popup nằm trọn khung (`autoPanPadding`) với ảnh tự host (`45/45`) + **"Đọc bài chi tiết"** (`45/45` bài kho) + **"Mở Google Maps"** (0 ghi công ảnh, 0 attribution OSM).
     - Kiểm: `24 passed` (`test_ban_do_lich.py` + `test_static_ui.py`) + Playwright thật `1536×695`, `1440×900`, `390×844` & `prefers-reduced-motion: reduce` (`verifier_review_p28_ui_bando.md`).
  3. **Phương án 2 — Thử cào & tích hợp 40 Homestay sạch (`main @ 03de6b1e`):**
     - Script `data/cao_huetripo_homestay_2026-11-30/tools/cao_homestay_huetripo.py` tải `826/826` cơ sở từ `huetripo.hue.gov.vn` (`0` CAPTCHA), lọc `183` homestay → `155` đạt rào sạch → chọn `40` homestay (`28` trung tâm, `5` phía tây, `2` ven biển bắc, `5` phía nam; `0` giá phòng, `0` SĐT/email, `0` ảnh ngoài, `<= 25 km`).
     - Bảng mới `data/cao_huetripo_homestay_2026-11-30/bang_luu_tru_lich_v8_homestay.json` (`176` cơ sở = `136` khách sạn `v7` giữ nguyên + `40` homestay; `v7` nguyên vẹn). Giữ nguyên Lên kế hoạch khách sạn (`o_dau`), mở lọc `"Homestay"` ở `#/cho-o` và `hang_sao="homestay"` ở `goi_y_luu_tru`.
     - Kiểm: `102 passed` trên 8 bộ test (`test_luu_tru_lich.py`…`test_ban_do_lich.py`) + Playwright `#/cho-o` (`verifier_review_p28_homestay.md`).
  4. **Giáo trình (`bai_hoc/giao_trinh/`):** đồng bộ 14 bài/phụ lục (`0` từ `"cờ"`), qua `@verifier` duyệt sạch.
- **Bộ B niêm phong (`data/bo_kin_moi_2026-11-29/sealed/bo_b_final_sealed.jsonl`):** `35` ca / `60` lượt (`54` chat + `3` `.pptx`), **CHƯA TỪNG MỞ**, giữ chấm đúng `1` lần trên bản đóng băng cuối.

### A.1. Lộ trình tiếp theo (chờ Hiếu lúc `13:00`)
1. Hiếu xác nhận nhanh mẫu câu Trang chủ (`A: "Khám phá Huế"` giữ hay đổi sang `B`/`C`) + tự chạy `scripts/bat_he_thong.sh` kiểm nhanh giao diện mới & trang `#/cho-o` + test E2E theo `guides/KICH_BAN_TEST_E2E_TOAN_BO_DU_AN.md`.
2. Vá gọn (nếu Hiếu thấy điểm chưa ưng) → chấm **Bộ B niêm phong** đúng `1` lần → bật Docker Desktop dựng/thử ảnh local (`02`) → Hiếu chạy AWS `01 → 05` → dọn nhánh.

### A.2. Nhánh Git đang giữ (chờ Hiếu duyệt xoá)
- Đợt 9 + `deploy/` + `p28-*` đã `--squash`: `p26-*` (11 nhánh), `p27-*` (9 nhánh), `p28-ban-do-nang-cap`, `p28-ui-chat-hieu-ung`, `p28-homestay-huetripo`, `p28-giao-trinh-ui-bando`, `stash@{0}`, 12 worktree `swarm-*`.
- 9 nhánh hồ sơ giữ đối chiếu: `thu-b-mo-doc-tiep` · `thu-c-khung-truoc` · `thu-b-ba-duong-tim` · `thu-b-dem-y-go-tat-2` · `p9-b-dem-y-go-tat-2` · `p9-c-ve-loi-nho` · `p9-c-sua-2-het-vong` · `p9-b-vong-cuoi-chu-2` · `p9-e-chi-sang-len-ke-hoach`. *(Lưu ý: `thu-b-dem-loi-dan` vẫn là nhánh hồ sơ thứ 9).*
