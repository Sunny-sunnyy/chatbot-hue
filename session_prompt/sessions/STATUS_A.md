# STATUS_A — ghi đè `16:10 04/12/2026`

1. Đang dở: không còn việc dở; **Chặng 1 (Gói Vá A3 `8765110c`) + Chặng 2 (`freeze-2026-12-04`, Bộ B niêm phong, sửa lịch tầng 1) + Chặng 3 (Docker `02_*` `hue-rag-app:8765110`) + Chặng 4 (nghiên cứu `0 USD` & đề bài Carbon High)** đã hoàn tất trọn vẹn.
2. Đã soạn / đã review, chưa gộp: không có code chờ gộp (`freeze-2026-12-04 @ 8765110c` giữ nguyên đóng băng); đề bài đánh giá chéo tại `data/danh_gia_carbon_2026-12-04/DE_BAI_CARBON_HIGH_SAU_DONG_BANG.md` và chi tiết chấm Bộ B tại `data/bo_kin_moi_2026-11-29/sealed/KET_QUA_CHAM_BO_B.md` (quyền `600`).
3. Việc kế + "xong khi":
   - Chờ Hiếu xem tổng hợp lúc ~15h30–16h15 để chốt: (a) có gửi đề bài `Carbon High` hay làm thẳng **Gói Vá B** (đóng `2 HARD_FAIL` định tuyến khẩn cấp + `1 FAIL` `retracted` lưu trú + tối ưu đuôi `14–36s` + `tham_so` mặc định), (b) có triển khai AWS `deploy/01 → 05` sau khi vá, (c) có duyệt dọn các nhánh cũ ở `VIEC_DANG_MO.md` mục `A.2`.
4. Ai chờ mình ↔ mình chờ ai: chờ Hiếu phản hồi chọn hướng kế tiếp.
5. Câu treo: đề xuất **Gói Vá B** (`B-P0-01`, `B-P1-01/02`), danh sách nhánh cũ ở `VIEC_DANG_MO.md` mục `A.2`, và quyền triển khai AWS `01 → 05`.
6. Thứ đang chạy / rác:
   - Server thật `:8010` của Hiếu (`{"status":"ok"}`) và Qdrant `:6335` (`9.540` điểm, `0` snapshot dư) đang chạy khoẻ nguyên vẹn; cổng tạm `:8019` đã tắt sạch; hộp thử Docker (`hue_thu_goi`) đã dọn sạch (`0` hộp còn lại); giữ ảnh cục bộ `hue-rag-app:8765110` (`3,5 GB`) sẵn nếu cần đẩy ECR.
   - Đã giải phóng toàn bộ worker (`d-core`, `d-support`, `reviewer-a3`, `grader-b`); giữ `monitor` yên lặng ở trạng thái `waiting`.
   - Tổng chi phí OpenAI thật ở Chặng 2 trên `8765110c` (`59` lượt có phí): **`$0,0486 USD`** (rất xa dưới trần `$1,50 USD`; cả ngày `04/12` sáng+trưa = `$0,0648 + $0,0216 + $0,0486 = $0,1350 USD`).
7. Bẫy của phiên:
   - Nhánh song song `sua_lich` / `answer_core` và **Phương án B bậc G** (`rewrite.py:437-438`, `web_gate.py:75`): khi `route == khan_cap`, code cố ý đổi `trace.route = ROUTE_TRO_LY_HUE` + `emergency_by = "router"` để chạy RAG kho đóng và tắt tra web — nếu kho đóng không có bài khớp sẽ trả `tu_choi_kho` gây `HARD_FAIL`.
   - `goi_y_luu_tru`: nếu lượt `viet_lai_het_luot` còn `lodging price/availability without source`, `rewrite.py:206` chỉ xử lý `LOI_KHONG_MA_NGUON` nên nổ `retracted` (`FAIL`) và kéo p95 chậm tới `14–36s`.
   - Khi sửa code sau đóng băng (`Gói Vá B`), không chạy lại ngay Bộ B cũ mà phải kiểm bằng `pytest` + ca mô phỏng mới trước rồi mới tính bước nghiệm thu cuối.
