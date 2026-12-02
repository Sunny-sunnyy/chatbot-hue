# Việc đang mở (sổ việc — cập nhật `13:51 02/12/2026`: KẾT PHIÊN SAU TEST TAY 02/12, CHỜ CHỐT 4 Ý ĐỂ SỬA GỘP `/swarm` TRƯỚC BỘ B)

> Sổ điều phối. Luật: `Session_Prompt.md`; cách làm: `WORKFLOW.md`. Hạn 120 dòng.

## A. Hiện trạng khi kết phiên `13:51 02/12/2026` (`origin/main` ở `6119266d` + bản bàn giao mới)

- **Đã xong trên `main` (`6119266d`, tag lùi `truoc-refactor-2a-2026-12-01` tại `e24250dd`):** Refactor 2A+PA2 + Đợt 1 vá `23` lỗi + Đợt 2 UI/sửa lịch/`deploy/`/`HUONG_DAN_AGENT_DEPLOY.md`.
- **Kết quả buổi test tay trưa `02/12` (`11:24–13:41`):**
  - Chủ dự án test xong Phần 0–5 & một phần Phần 8 (`39` chat + `3` sổ tay + `3` slide = **`$0,041263 USD`**; trần OpenAI hiện tại **`$1,00 USD`**).
  - Toàn bộ log sao lưu tại `data/test_tay_2026-12-02/` (`hue_rag_pipeline_8010.log` `1.366` dòng, `hue_rag_server_8010.log` `620` dòng, `application_2026-12-02.log` `716` dòng, `application_test_tay_1124_end.log` `58` dòng); ảnh chụp tại `report_agent/2026-12-02/ảnh hiếu gửi/` (`1.png`–`10.png`).
  - Hồ sơ chẩn đoán chi tiết: `data/test_tay_2026-12-02/TONG_HOP_TEST_TAY_VA_CHAN_DOAN.md`; báo cáo công khai: `report_agent/2026-12-02/TONG_HOP.md`.
  - Máy chủ dự án vẫn giữ nguyên Qdrant `:6335` + server `:8010` đang chạy theo yêu cầu chủ dự án.
- **Bộ B niêm phong (`data/bo_kin_moi_2026-11-29/sealed/bo_b_final_sealed.jsonl`):** `35` ca / `60` lượt (`54` chat + `3` `.pptx`), **CHƯA TỪNG MỞ**.

### A.1. Bước kế tiếp cho session mới (lần lượt)
1. **Chốt 4 quyết định sản phẩm sau test tay `02/12`** với chủ dự án trước khi bật `/swarm`:
   - **(1) Xuất file cho Sổ tay (`10.png`) & Hồ sơ:** chọn `PowerPoint (.pptx)` chi tiết từng điểm, `PDF thật` từ server, hay `Word (.docx)`; xác nhận bỏ nút `Dựng lại` & `In / Lưu PDF` trên cả Hồ sơ theo chủ đề.
   - **(2) Thay 3 link đặt phòng bị lỗi (`7.png`):** bỏ Agoda & Traveloka, thay bằng `Bản đồ` + `Tìm giá & đặt phòng` (Google Search/Hotels theo tên cơ sở + Huế) + `Trang web` chính chủ (nếu có).
   - **(3) Giao diện trang Lên kế hoạch (`6.png`) & giọng văn:** chuyển biểu mẫu sang bố cục ngang gọn trên đầu trang (giữ tông xanh Sông Hương), đổi 4 tiêu đề thân thiện, thêm chọn nhanh nhóm đi & `Homestay`, đưa nút chỉnh yêu cầu lên đầu thẻ lịch; gọt câu chữ nội bộ ở `9.png` / Sổ tay / Hồ sơ; bỏ `.ics`.
   - **(4) Hỏi lại khi thiếu thông tin (Cụm 4) & phần test còn lại:** chốt cách hỏi bổ sung trên thẻ cho lập lịch tự do (`gia đình`, `nhóm bạn`…) + gợi ý/hỏi lại cho câu nhờ đặt phòng; hỏi chủ dự án có test thêm Phần 6 (Bản đồ) / Phần 7 (Hỏi bằng ảnh) trước khi sửa không.
2. **Bật `/swarm` sửa gộp 4 cụm hậu test tay `02/12` (đã xác minh nguyên nhân gốc trong `TONG_HOP_TEST_TAY_VA_CHAN_DOAN.md`):**
   - **Cụm 1 (UI & lưu trú):** lệch icon `Chỗ ở Huế` (`Song.jsx`), textarea tự giãn (`chat.jsx`), bỏ `Chép mẫu hỏi phòng` (`ChoO.jsx`/`LichV2.jsx`), trang Lên kế hoạch mới (`LenKeHoach.jsx`/`LichV2.jsx`/`lkh.css`), link đặt phòng (`itinerary_lodging.py`), bỏ `.ics`, câu chữ `9.png` + `10.png` & xuất file Sổ tay.
   - **Cụm 2 (Harness RAG & web):** sửa chạm trần 3 lần tìm kho bị từ chối trắng câu nhiều điểm (`7 lăng tẩm`), ẩn khối web khi câu tóm tắt web phủ định không tìm ra đúng quán (`Cơm Hến Siêu Nhân`), siết `ROUTER_INSTRUCTIONS` không kéo `"giá vàng"` vào Huế.
   - **Cụm 3 (Bảng điểm & sửa lịch liên mạch):** bổ sung các quán cà phê/điểm nổi bật từ `24` bài kho vào bảng điểm lịch (`CỦI Coffee`, `Đề-Pô Cafe`…), truyền lịch sử 1–2 lượt cho `sua_lich` + nối gợi ý trong bảng lịch (`"vậy đổi đi"`), đổi chặn cứng `"quá kín"` (`Đồi Thiên An`) sang hỏi người dùng chọn hướng, từ chối thẳng ngoài Huế (`"Thêm một ngày đi Nha Trang"`).
   - **Cụm 4 (Hỏi lại khi thiếu thông tin):** mở lại mặc định `2 người lớn` của `freeform_planning.py` & từ chối ngắn của `delegated_action_guard.py` theo chốt ở mục 1.
   - Review chéo (`@reviewer`) + kiểm chứng đầy đủ + cập nhật giáo trình `bai_hoc/giao_trinh/` qua D.
3. **Khoá bản đóng băng → ước tính chi phí so với trần `$1` → chấm Bộ B niêm phong (`1` lần duy nhất).**
4. **Kiểm gói Docker local (`deploy/02_*`) → triển khai AWS (`01 → 05`)** theo `deploy/HUONG_DAN_AGENT_DEPLOY.md` (mỗi cổng hạ tầng dừng hỏi duyệt) → xin duyệt dọn `18` worktree và các nhánh cũ dưới đây.

### A.2. Nhánh Git đang giữ (chờ chủ dự án duyệt xoá)
- Đợt 9 + `deploy/` + `p28-*` + `p29-*` + `p30-*` + `refactor-2a-main` (`60a679b9`) đã `--squash`: `p26-*` (11), `p27-*` (9), `p28-*` (4), `p29-*` (3), `p30-*` (3), `stash@{0}`, các nhánh `refactor-2a-*` và `swarm-*` cũ.
- 9 nhánh hồ sơ giữ đối chiếu: `thu-b-mo-doc-tiep` · `thu-c-khung-truoc` · `thu-b-ba-duong-tim` · `thu-b-dem-loi-dan` · `p9-b-dem-y-go-tat-2` · `p9-c-ve-loi-nho` · `p9-c-sua-2-het-vong` · `p9-b-vong-cuoi-chu-2` · `p9-e-chi-sang-len-ke-hoach`.
