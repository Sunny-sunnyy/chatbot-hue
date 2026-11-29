# Việc đang mở (sổ việc — cập nhật `20:29 29/11/2026`: ĐÃ VÁ ĐỦ P0/P1/P2 HẬU 6.2 SOL (`73a69e14`) · ĐỒNG BỘ GIÁO TRÌNH (`9ac6302d`) · SẴN SPEC DEPLOY `01 → 05` CHỜ HIẾU TEST LOCAL & DUYỆT)

> Sổ điều phối. Luật: `Session_Prompt.md`; cách làm: `WORKFLOW.md`. Hạn 120 dòng.

## A. Đợt 9 + Vá hậu GPT 6.2 Sol — ĐÃ HOÀN TẤT & `--squash` VÀO `main`

- **Code trên `main @ 73a69e14` (gồm Đợt 9 `e192cb78` + vá 6.2 Sol `73a69e14`):**
  1. **P0 (`frontend/src/chat.jsx`):** bấm chip số ngày ở `LapLichTuDoCard` (`thieu_ngay`) nay chuyển sang thẻ xác nhận `san_sang` qua `chonNgayNhap` — KHÔNG ghi đè lịch đang mở trước khi bấm `"Xếp lịch"`.
  2. **P1-1 (`backend/ops/preflight.py`):** đọc đúng khoá `"anh"` (`list[dict]`) trong manifest ảnh lịch (`47` mục), tách profile `aws` (kiểm runtime + `frontend/dist/index.html`, không đòi `deploy/`) khỏi `build-host`/`demo-local`.
  3. **P1-2 & P2-1 (`backend/llm/lap_lich_tu_do.py`, `assistant.py`):** thêm rào khẩn cấp `_KHAN_CAP_TU_DO` & làm-thay ghép `_LAM_THAY_GHEP` trước router; mở rộng hẹp `_TAO_LICH_MOI` bắt câu tự nhiên *"Lên lại giúp mình lịch 3 ngày mới hoàn toàn"* (vẫn giữ âm mọi câu sửa lịch).
  4. **P1-3 (`backend/api/conversations.py`, `concurrency.py`, `routes/chat.py`, `xuat.py`, `so_tay.py`, `hoan_tac.py`):** thêm `lay_lock(cid)` (tuần tự tạo/sửa lịch cùng cuộc), `lay_lich_va_rev` nguyên tử, `commit_truoc_done` (ghi lịch trước khi phát sự kiện `done`), `POST /api/lich/pptx` đọc `await request.json()` trước chụp rev.
  5. **P1-4 (`backend/api/concurrency.py`, `routes/anh.py`, `routes/xuat.py`):** `PerLoopSemaphore(2)` (dùng `WeakKeyDictionary` theo event loop) bọc xử lý ảnh (timeout 5s → `503`) và đẩy dựng `.pptx` sang `asyncio.to_thread` để bảo vệ `2 GiB` RAM và không nghẽn SSE.
  6. **P1-5 (`backend/llm/tra_web.py`):** chuẩn hoá khoảng tiền `"100–200 nghìn" ↔ "100.000–200.000đ"` trong `_so_tien_chuan` & `_chuoi_so`, chặn tự ghi `"miễn phí"` khi nguồn `[w n]` trong đoạn ghi giá `> 0` (`mien_phi_ngoai_trich`).
  7. **P2-2 (`frontend/src/SoTay.jsx:322-323`):** thông báo `409 lich_da_cu` gọn đúng 1 câu, không lặp.
  8. **Kiểm chứng trực tiếp:** `260 passed` trên `main @ 73a69e14` (`8` file hồi quy gồm `test_dot9_hau_62sol.py`), `ops.preflight --strict-demo` `7/7 OK`, Playwright E2E trên `:8019` (`KIEM_DINH_HAU_62SOL.md`) đạt `5/5` ca trên cả `1536×695` và `390×844` (`0` lỗi JS, `0` tràn ngang).
- **Giáo trình trên `main @ 9ac6302d` (`6` tệp + biên bản review):** đồng bộ đủ 5 mục §5 báo cáo 6.2 Sol + bản vá `73a69e14` (`0` từ `"cờ"`).
- **Spec Deploy mới:** `docs/superpowers/specs/2026-11-29-deploy-aws-chuan-hoa-01-05.md` (kiến trúc EC2 `t3a` 24/7 + ECR + SSM Parameter Store + CloudWatch + `5` khối `01 → 05` trong ngân sách `$100` AWS mới của Hiếu).

### A.2. Việc đang mở & Đợi Hiếu quyết định (`29/11/2026`)
1. **Hiếu tự test toàn bộ bản local:** chạy `/home/minhhieu/hue_rag/scripts/bat_he_thong.sh` để test toàn bộ tính năng/UX và báo nhóm sửa lần cuối (nếu có).
2. **Duyệt xây bộ `deploy/` mới `01 → 05`:** duyệt bản thiết kế `docs/superpowers/specs/2026-11-29-deploy-aws-chuan-hoa-01-05.md` để nhóm tạo đủ code Terraform, script, Docker và guide từng bước (giữ ẩn ghi nguồn OSM trên 2 bản đồ theo xác nhận `20:19 29/11` của Hiếu).
3. **Tuỳ Hiếu chốt trước deploy thật:** chạy `1` lượt cuối trên bộ câu kín (`*sealed*`, và/hoặc bộ câu mù do 6.2 Sol sinh cho phiên độc lập chấm) + duyệt xoá `10` nhánh `p26-*` Đợt 9 + `stash@{0}`.

### A.3. Hàng đợi các session
- **A (điều phối), B, C, D, E:** **trống hàng đợi** — sẵn sàng nhận phản hồi test local của Hiếu hoặc triển khai code bộ `deploy/` `01 → 05`.

### A.4. Nhánh Git đang giữ
- **10 nhánh Đợt 9 trên `origin` đã `--squash` vào `main` (chờ Hiếu duyệt xoá, cùng local `p26-dot9-fix62` và `stash@{0}`):** `p26-b-dot9-backend`, `p26-b-dot9-nhip2`, `p26-b-dot9-fix62`, `p26-c-dot9-frontend`, `p26-c-dot9-nhip2`, `p26-c-dot9-fix62`, `p26-d-giao-trinh-dot9`, `p26-d-giao-trinh-fix62`, `p26-dot9-full`, `p26-dot9-nhip1`.
- **9 nhánh hồ sơ / bản thử còn giữ đối chiếu:** `thu-b-mo-doc-tiep` · `thu-c-khung-truoc` · `thu-b-ba-duong-tim` · `thu-b-dem-loi-dan` · `p9-b-dem-y-go-tat-2` · `p9-c-ve-loi-nho` · `p9-c-sua-2-het-vong` · `p9-b-vong-cuoi-chu-2` · `p9-e-chi-sang-len-ke-hoach`.

## B. Chỉ số nền & Trần OpenAI của nhóm
- **Model viết mặc định:** `gpt-6-luna` (`full_corpus_generation.provider: openai`).
- **Tính năng (`backend/config/settings.yaml`):** **76 MỞ · 9 TẮT** (`75` công tắc `assistant:` + `anh.bat: true`, cộng `slide_designer_cfg.use_llm: true` local / `dong_goi.sh` ép `false`, `cong_cong_cu: linh_hoat`, `ho_so_muc_reasoning: low`, `anh.che_do_tu_choi: mac_dinh`).
- **Kho & Chỉ mục Qdrant (`hue_full_corpus_7a2_e5_small_384`):** **269 bài · 9.540 đoạn** (`269/269` ảnh Khám phá).
- **Kiểm chứng trên `main @ 73a69e14` (`0 USD`):** `260 passed` (`8` tệp hồi quy Đợt 9/UI/web/hậu 6.2 Sol) trên Qdrant `:6335` (+ quét rộng 57 tệp `1.464 passed` ở mốc `e192cb78`).
- **Chi phí OpenAI phần test của nhóm:** **~$4,29 USD** + vài lượt live Playwright hậu 6.2 Sol trong trần `<= $0,05 USD`.
