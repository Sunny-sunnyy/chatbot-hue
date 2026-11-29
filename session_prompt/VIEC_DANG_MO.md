# Việc đang mở (sổ việc — cập nhật `20:41 29/11/2026`: ĐÃ KẾT PHIÊN 29/11 SAU VÁ 6.2 SOL (`73a69e14`) + GIÁO TRÌNH (`9ac6302d`) + SPEC DEPLOY `01 → 05` (`3187c173`) · SẴN LỘ TRÌNH PHIÊN MỚI)

> Sổ điều phối. Luật: `Session_Prompt.md`; cách làm: `WORKFLOW.md`. Hạn 120 dòng.

## A. Đợt 9 + Vá hậu GPT 6.2 Sol — ĐÃ HOÀN TẤT & `--squash` VÀO `main`

- **Code trên `main @ 73a69e14` (gồm Đợt 9 `e192cb78` + vá 6.2 Sol `73a69e14`):** vá trọn P0 (`LapLichTuDoCard` bấm chip chuyển `san_sang` không ghi đè lịch đang mở), 5 P1 (`ops.preflight` khoá `"anh"` + profile `aws`, chặn khẩn cấp `_KHAN_CAP_TU_DO` & đặt phòng ghép `_LAM_THAY_GHEP`, `lay_lock(cid)` + `lay_lich_va_rev` nguyên tử + `commit_truoc_done` + `POST /api/lich/pptx`, `PerLoopSemaphore(2)` cho ảnh/`.pptx`, `tra_web.kiem_muc_web` khoảng tiền & `"miễn phí"`), và 2 P2 (`_TAO_LICH_MOI`, `SoTay 409`). Kiểm trực tiếp: `260 passed` (`8` tệp), `ops.preflight --strict-demo` `7/7 OK`, Playwright E2E `:8019` `5/5` (`KIEM_DINH_HAU_62SOL.md`).
- **Giáo trình trên `main @ 9ac6302d`:** cập nhật 37 tệp Đợt 9 (`151494a3`) + đồng bộ 6 tệp theo §5 của 6.2 Sol (`9ac6302d`), `0` từ `"cờ"`.
- **Spec Deploy mới (`3187c173`):** `docs/superpowers/specs/2026-11-29-deploy-aws-chuan-hoa-01-05.md` (`EC2 t3a` 24/7 + `ECR` + `SSM Parameter Store` + `S3` + `CloudWatch` + `5` khối `01 → 05`, ngân sách `$100` tới `12/01/2027`, giữ ẩn ghi nguồn OSM).

### A.2. Lộ trình 4 bước cho PHIÊN MỚI (mở sau khi Hiếu tự test local)
1. **Bước 1 — Tiếp nhận phản hồi Hiếu test local & vá lần cuối (nếu có):** Hiếu chạy `/home/minhhieu/hue_rag/scripts/bat_he_thong.sh` để test toàn bộ tính năng, nhóm vá gọn điểm cuối (nếu phát sinh) rồi khoá mã nguồn local.
2. **Bước 2 — Cổng câu kín (`*sealed*`) + Đề bài 6.2 Sol tạo bộ câu kín mù mới:**
   - Chạy `1` lượt cuối trên bộ câu kín sẵn có của dự án.
   - Đồng thời viết đề bài đầy đủ ngữ cảnh gửi **GPT 6.2 Sol** sinh vài bộ câu kín mới → **CHÍNH HIẾU hoặc 1 phiên chấm độc lập tách hẳn phiên viết code** rà soát/chỉnh hợp lệ rồi chạy chấm đúng `1` lần sau đóng băng (giữ nguyên tính "chưa từng nhìn đề").
3. **Bước 3 — Chốt chi tiết & Dựng trọn bộ `deploy/` mới `01 → 05`:** duyệt triển khai `docs/superpowers/specs/2026-11-29-deploy-aws-chuan-hoa-01-05.md`, viết đủ Terraform + Docker + Guide 6 mục từng bước dễ theo (`01`→`05`, kèm script phá ngược sạch), chạy kiểm `terraform fmt`/`validate` & đóng gói Docker thử trên máy local trước khi Hiếu chạy lên tài khoản AWS `$100`.
4. **Bước 4 — Dọn nhánh & Cập nhật giáo trình cuối:** xoá `10` nhánh `p26-*` + `stash@{0}` khi Hiếu duyệt, đồng bộ nốt kết quả câu kín & `deploy/` vào `bai_hoc/giao_trinh/`.

### A.3. Hàng đợi các session
- **A (điều phối), B, C, D, E:** **kết phiên sạch `20:41 29/11`** — sẵn sàng bàn giao trọn bối cảnh sang phiên mới.

### A.4. Nhánh Git đang giữ
- **10 nhánh Đợt 9 trên `origin` đã `--squash` vào `main` (chờ Hiếu duyệt xoá ở phiên mới, cùng local `p26-dot9-fix62` và `stash@{0}`):** `p26-b-dot9-backend`, `p26-b-dot9-nhip2`, `p26-b-dot9-fix62`, `p26-c-dot9-frontend`, `p26-c-dot9-nhip2`, `p26-c-dot9-fix62`, `p26-d-giao-trinh-dot9`, `p26-d-giao-trinh-fix62`, `p26-dot9-full`, `p26-dot9-nhip1`.
- **9 nhánh hồ sơ / bản thử còn giữ đối chiếu:** `thu-b-mo-doc-tiep` · `thu-c-khung-truoc` · `thu-b-ba-duong-tim` · `thu-b-dem-loi-dan` · `p9-b-dem-y-go-tat-2` · `p9-c-ve-loi-nho` · `p9-c-sua-2-het-vong` · `p9-b-vong-cuoi-chu-2` · `p9-e-chi-sang-len-ke-hoach`.

## B. Chỉ số nền & Trần OpenAI của nhóm
- **Model viết mặc định:** `gpt-6-luna` (`full_corpus_generation.provider: openai`).
- **Tính năng (`backend/config/settings.yaml`):** **76 MỞ · 9 TẮT** (`75` công tắc `assistant:` + `anh.bat: true`, cộng `slide_designer_cfg.use_llm: true` local / `dong_goi.sh` ép `false`, `cong_cong_cu: linh_hoat`, `ho_so_muc_reasoning: low`, `anh.che_do_tu_choi: mac_dinh`).
- **Kho & Chỉ mục Qdrant (`hue_full_corpus_7a2_e5_small_384`):** **269 bài · 9.540 đoạn** (`269/269` ảnh Khám phá).
- **Kiểm chứng trên `main @ 73a69e14` (`0 USD`):** `260 passed` (`8` tệp hồi quy) trên Qdrant `:6335` (+ quét rộng 57 tệp `1.464 passed` ở mốc `e192cb78`).
- **Chi phí OpenAI phần test của nhóm:** **~$4,29 USD** + vài lượt live Playwright hậu 6.2 Sol trong trần `<= $0,05 USD`.
