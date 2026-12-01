# Việc đang mở (sổ việc — cập nhật `15:48 01/12/2026`: KẾT PHIÊN CHIỀU `01/12` · `main @ 4c854a70` · QDRANT `:6335` ĐANG BẬT SẴN · CHỜ HIẾU TEST TỐI `01/12`)

> Sổ điều phối. Luật: `Session_Prompt.md`; cách làm: `WORKFLOW.md`. Hạn 120 dòng.

## A. Đợt kế tiếp — Đón test tối `01/12`, xử lý mục `4.2–4.3`, đồng bộ guide & giáo trình, chấm Bộ B & Deploy (`main @ 4c854a70`)

- **Đã hoàn tất & gộp `main` trong ngày `01/12` (`0 USD` build/test offline; `$0,02042` E2E Chromium):**
  1. **Nghiên cứu 3 tuần AI FDE & Review cấu trúc `hue_rag` (`/swarm`, `0 USD`):** lưu 4 báo cáo tại `data/nghien_cuu_fde_2026-12-01/01..04` (`verifier` ĐẠT).
  2. **`main @ 08ea221a` (`0 USD`, qua `verifier`):** tạo `session_prompt/REVIEWER.md` (thứ tự đọc bối cảnh, tư thế `request changes` + review mù, 10 nhóm đếm được, khuôn 3 giỏ + phản biện 2 chiều) + gắn con trỏ ở `AGENTS.md`, `START_SESSION.md` (kèm quy tắc `/compact` ở `35–50%` khi dùng `/swarm`), `WORKFLOW.md`, `skills/risk-gated-agent-review/SKILL.md`.
  3. **`main @ 4c854a70` (17 file, `0 USD`, qua `@reviewer` theo `REVIEWER.md`):** vá đủ 5 lỗi Giỏ 1 (`ConversationStore` bọc `_state_lock` 9 hàm + `co_nhap_lap_lich` + chặn cookie lạ lọt `_locks`; `hoan_tac` `async def` giữ `lay_lock`; `_can_khoa_cuoc` khoá `lap_lich_tu_do`; `App.jsx:269` ẩn footer `#/ban-do` khi tắt tính năng; `SuaLichOutput*` thêm `ConfigDict(extra="forbid")`), nâng cấp **Hỏi bằng ảnh đi thẳng kiểu ChatGPT/Gemini web** (bỏ dòng đoán đầu bong bóng, nút `Hỏi lại với`, thẻ chọn tên lúc bận, 3 CSS chết), dọn sạch `"có thể sai"`/`"kho tư liệu"`/`"trong kho"`/`"từ kho"`/`"bài kho"` trên UI mặt tiền & `lich_pptx.py:19`, thêm `backend/tests/test_gio1_fixes.py`, rebuild `frontend/dist/` (`240` passed offline).
  4. **Kiểm trước cho buổi Hiếu test tối nay:** `ops.preflight 7/7`, `61` pytest Qdrant PASS (`0 USD`), và chạy E2E Chromium thật qua `playwright.sync_api` phủ `0, 1, 2.4 → 9` (`19` lượt, `$0,02042`, `0` lỗi 500/`Traceback`, chi tiết ở `data/e2e_2026-12-01_ket_qua.md`).
- **Bộ B niêm phong (`data/bo_kin_moi_2026-11-29/sealed/bo_b_final_sealed.jsonl`):** `35` ca / `60` lượt (`54` chat + `3` `.pptx`), **CHƯA TỪNG MỞ**, giữ chấm đúng `1` lần trên bản đóng băng cuối.

### A.1. Lộ trình phiên sau
1. Nhận phản hồi sau buổi Hiếu tự test tối `01/12` (`scripts/bat_he_thong.sh` — Qdrant `:6335` đã bật sẵn `9.540` điểm; kiểm Hỏi ảnh mới, `Sao chép lịch` trên trình duyệt thường, xem sơ đồ HTML, chốt mẫu câu Trang chủ *"Khám phá Huế"* & `#34 Nhà nghỉ Mỹ Lem`).
2. **Xử lý mục `4.2–4.3` (Lập lịch câu tự do):**
   - `4.2`: câu mẫu `"Cuối tuần này mình đi Huế với gia đình có trẻ em"` không khớp regex `co_the_lap_lich` vì thiếu từ `"lịch/kế hoạch"` (thêm `"Lên lịch..."` thì chạy đúng).
   - `4.3`: câu `"Đổi ý, xếp lại giúp mình lịch..."` hoặc `"Tạo lại lịch đi Huế 3 ngày mới..."` khi đã có lịch rẽ sang `sua_lich_v2` thay vì mở thẻ cảnh báo `Dùng lịch mới này (sẽ thay lịch đang mở)`.
3. Cập nhật 4 chỗ lệch trong `guides/KICH_BAN_TEST_E2E_TOAN_BO_DU_AN.md` (`1.1`, `1.2`, `4.2–4.3`, `7.1`) + đồng bộ `bai_hoc/giao_trinh/` (`p29` + `01/12`) → chấm **Bộ B niêm phong** đúng `1` lần → Docker local (`02`) → AWS `01 → 05` → duyệt dọn nhánh/worktree cũ.

### A.2. Nhánh Git đang giữ (chờ Hiếu duyệt xoá)
- Đợt 9 + `deploy/` + `p28-*` + `p29-*` đã `--squash`: `p26-*` (11 nhánh), `p27-*` (9 nhánh), `p28-*` (4 nhánh), `p29-ui-polish`, `p29-backend-trace`, `p29-pipeline-diagrams`, `stash@{0}`, 15 worktree `swarm-*`.
- 9 nhánh hồ sơ giữ đối chiếu: `thu-b-mo-doc-tiep` · `thu-c-khung-truoc` · `thu-b-ba-duong-tim` · `thu-b-dem-loi-dan` · `p9-b-dem-y-go-tat-2` · `p9-c-ve-loi-nho` · `p9-c-sua-2-het-vong` · `p9-b-vong-cuoi-chu-2` · `p9-e-chi-sang-len-ke-hoach`.
