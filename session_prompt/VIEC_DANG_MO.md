# Việc đang mở (sổ việc — cập nhật `10:56 30/11/2026`: KẾT PHIÊN TRƯA `30/11` · CHỜ KẾT QUẢ 6.2 SOL ĐỂ TRIỂN KHAI ĐỢT NÂNG CẤP UI/BẢN ĐỒ & CÀO DỮ LIỆU CHỌN LỌC)

> Sổ điều phối. Luật: `Session_Prompt.md`; cách làm: `WORKFLOW.md`. Hạn 120 dòng.

## A. Đợt kế tiếp — Nâng cấp UI/UX/Animation/Bản đồ & Cào dữ liệu chọn lọc (`main @ 1be32480`)

- **Đã xong sáng `30/11/2026`:**
  - `deploy/ 01–05` (`24552ed8`) và `backend/` sửa `A-12`/retry/triệu chứng cấp tính/cache (`1f59ab97`) qua 2 vòng soát GPT 6.2 Sol.
  - Tài liệu kiểm thử E2E: `guides/KICH_BAN_TEST_E2E_TOAN_BO_DU_AN.md` (`be350e4b`, 36 ca gồm 20 ca `[Lõi]`).
  - Khảo sát E2E 4 mũi `https://huetripo.hue.gov.vn/` (`data/tham_khao_huetripo_2026-11-30/01..04*.md` + ảnh chụp thật):
    - `01_UI_UX_VA_ANIMATION.md`: trang chủ họ dùng `GSAP ScrollTrigger` `once: true` mượt 1 lần (nhưng không check giảm chuyển động, `4/10` trang desktop tràn ngang); khung chat có nút phóng to `.is-expanded`.
    - `02_TRO_LY_AI_VA_HARNESS.md` & `03_TRIP_PLANNER_VA_BAN_DO.md`: lúc test `10:25–10:43` toàn bộ `apihuetripo.hue.gov.vn` lỗi `502` thiếu CORS; `hue_rag` vượt trội về Harness/streaming/deterministic planner/lưới bão lũ; trang `/ban-do-du-lich` của họ có ô tìm kiếm + popup ảnh/chi tiết rất đáng học.
    - `04_DU_LIEU_VA_KE_HOACH_CAO.md`: `11` endpoint `/api/Public/*` (`3.894` thực thể, `pageSize=100`); `/dat-phong` 404 (chỉ là danh bạ tĩnh, `622/826` lưu trú & `377/419` điểm tham quan có giá/giờ seed, `910` sự kiện/lễ hội cũ 0 bản ghi 2026); có mỏ dữ liệu sạch gồm `183` homestay + `44` phường/xã mới, `162` quán ăn giàu dữ liệu, `26` đặc sản kèm điểm bán, `155+12` phương tiện/thuê xe.
  - Hiếu đã đồng ý hướng nâng cấp & cho phép cào dữ liệu công khai có chọn lọc (không cần đặt phòng thật), đã gửi đề bài `gửi chatgpt/2026-11-30/DE_BAI_6_2_SOL_KHAO_SAT_HUETRIPO_VA_NANG_CAP_HUE_RAG.md`.
- **Bộ B niêm phong (`data/bo_kin_moi_2026-11-29/sealed/bo_b_final_sealed.jsonl`):** `35` ca / `60` lượt (`54` lượt chat + `3` `.pptx`), **CHƯA TỪNG MỞ**, giữ chấm 1 lần trên bản đóng băng cuối.

### A.1. 5 đầu việc dự kiến triển khai ở phiên mới (chốt gọn khi có `KET_QUA_6_2_SOL...md`)
1. **Khung chat nổi (`frontend/src/index.css:235`, `App.jsx`):** mở rộng kích thước cho thoáng trên màn `1536×695` / `1440×900` + thêm nút Phóng to / Thu gọn ngay header khung chat (bên cạnh `Mở trang đầy đủ`).
2. **Câu tiêu đề & câu dẫn Trang chủ (`frontend/src/song/Song.jsx:121–122`):** đổi sang câu chữ trang trọng, thu hút hơn nhưng vẫn giữ đúng bản sắc đồ án trợ lý có nguồn kiểm chứng (Hiếu chọn từ 3 phương án của GPT 6.2 Sol / nhóm).
3. **Hiệu ứng chuyển động (`frontend/src/hieu_ung.css`, `hieuUng.js`):** chuyển hiệu ứng kéo xuống từ bám nấc cuộn sang hiện dần mượt **1 lần** (`IntersectionObserver` + CSS `transition` `cubic-bezier`, giữ 0 thư viện ngoài, giữ nút Dừng chuyển động & `prefers-reduced-motion`).
4. **Trang Bản đồ (`frontend/src/TrangBanDo.jsx`):** thêm ô tìm kiếm tên địa điểm bay tới ghim + popup có ảnh và nút mở bài chi tiết trong kho (vẫn giữ `attributionControl: false`).
5. **Cào dữ liệu có chọn lọc từ `huetripo.hue.gov.vn` (`pageSize=100`):** chia **Giỏ A** (bảng cấu trúc JSON: `183` homestay + `44` phường/xã mới + `162` quán ăn giàu thông tin + phương tiện nếu chốt) và **Giỏ B** (bài Markdown chọn lọc `26` đặc sản + điểm mới có mô tả sâu — chỉ sau kiểm trùng, duyệt nháp & cổng đo `run-experiment` không làm rớt Golden `156/158`); tuyệt đối không nhồi dữ liệu seed rỗng/lễ hội cũ vào Qdrant.

### A.2. Lộ trình sau đợt nâng cấp
1. Đón `KET_QUA_6_2_SOL_KHAO_SAT_HUETRIPO_VA_NANG_CAP_HUE_RAG.md` → nhắc lại cách hiểu chốt 1 lượt → mở `/swarm` xây song song + review chéo + cập nhật giáo trình cuối.
2. Hiếu tự test E2E local theo `guides/KICH_BAN_TEST_E2E_TOAN_BO_DU_AN.md` → vá gọn lần cuối (nếu có) → chấm **Bộ B niêm phong** đúng `1` lần → bật Docker Desktop dựng/thử ảnh local (`02`) → Hiếu chạy AWS `01 → 05` → dọn nhánh.

### A.3. Nhánh Git đang giữ (chờ Hiếu duyệt xoá)
- Đợt 9 + `deploy/` đã `--squash`: `p26-b-dot9-backend`, `p26-b-dot9-nhip2`, `p26-b-dot9-fix62`, `p26-c-dot9-frontend`, `p26-c-dot9-nhip2`, `p26-c-dot9-fix62`, `p26-d-giao-trinh-dot9`, `p26-d-giao-trinh-fix62`, `p26-dot9-full`, `p26-dot9-nhip1`, `p26-dot9-fix62`, `p27-deploy-infra`, `p27-deploy-docs`, `p27-fix-deploy-infra`, `p27-fix-deploy-docs`, `p27-fix-bo-a`, `p27-fix2-deploy-infra`, `p27-fix2-deploy-docs`, `p27-fix2-bo-a`, `p27-e2e-test-guide`, `stash@{0}`, 8 worktree `swarm-*`.
- 9 nhánh hồ sơ giữ đối chiếu: `thu-b-mo-doc-tiep` · `thu-c-khung-truoc` · `thu-b-ba-duong-tim` · `thu-b-dem-loi-dan` · `p9-b-dem-y-go-tat-2` · `p9-c-ve-loi-nho` · `p9-c-sua-2-het-vong` · `p9-b-vong-cuoi-chu-2` · `p9-e-chi-sang-len-ke-hoach`.
