# Việc đang mở — cập nhật `19:55 07/12/2026`: ĐÃ VÁ 4 LỖI HẬU CODEX (`c84c201d`, `APPROVED`); CHỜ HIẾU TEST FULL E2E & BÀN BÁO CÁO Ở PHIÊN SAU

> Sổ điều phối; luật Session_Prompt.md, cách làm WORKFLOW.md. Hạn 60 dòng. Đừng nhầm Đề bài 02 Codex 07/12 với Đề bài 02 Carbon 04/12.

## A. Hiện trạng

- Lộ trình `report_agent/2026-12-05/LO_TRINH_4_NHIP_CHIA_NHO.md`: 16/16 bước `1A..4D` và UI Khám phá đã hoàn tất/gộp trước đó; CI xanh theo lần kiểm đã ghi, không chạy lại trong QA.
- Code đánh giá: main `fbaeeba8`. Không sửa code/kho/deploy trong đánh giá; lượt cập nhật này chỉ đồng bộ sổ, chưa commit/push.
- Đề bài 01 Codex: `data/danh_gia_codex_2026-12-07/KET_QUA_01_NGUOI_DUNG_THUC_TE.md` đã có, Đề bài 02 đã đọc và truy nguyên UX.
- Đề bài 02: `data/danh_gia_codex_2026-12-07/KET_QUA_02_HOI_DONG_KN_DMST_VA_QA.md` — đã bàn giao báo cáo/hiện vật/log; có Partial/chưa xác minh, không đánh dấu tất cả PASS.
- QA7,7 / AWS7,0 / Hội đồng7,2; GO WITH MINOR FIXES cho thử AWS có mật khẩu/giám sát; đây không phải User duyệt deploy.
- Chi phí riêng Đề bài 02 $0,03465994 theo usage log (có nhánh hủy), không phải tổng ngày/hóa đơn. Log ở cùng thư mục `logs_de_bai_02/`, biên nhận SHA256; dem_chat_metrics --sha HEAD exit0, 45 lượt có phí/$0,0347; nguồn data/chat_metrics.jsonl không tồn tại.

### A.1. Findings còn mở / bước kế tiếp

**Đã vá & gộp vào `origin/main @ c84c201d` (`19:55 07/12`, `$0 USD`, review chéo Vòng 2 `APPROVED`, `103 passed`, `check_fast` `28 passed`, `npm run build` `978ms`):** `QA02-P1-01` (`planning_service.py` `dong_neu_mua`), `QA02-P1-02` (`theKhachSan.js` + `chat.jsx`), `QA02-P1-03` (`freeform_planning.py` + `planning_flow.py`), và `UX05` (`chat.jsx` `laBaiCuThe`), khóa bằng `backend/tests/test_fix_codex4.py`.

**Còn mở (P2 nhẹ — chờ Hiếu tự test full E2E xong quyết có cần gom vá hay không):**

| ID | Ưu tiên / kết quả cần có | Điểm vào code / bằng chứng trong hien_vat_02 |
|---|---|---|
| QA02-P2-01 | Xử lý còn thay_chu (4/28 SSE), kiểm đúng ca có viết lại | chat_stream.py, citations.py, rewrite.py; 05_ve/15_festival/budget_3/budget_4.json |
| QA02-P2-02 | Ẩn web không xác nhận đối tượng dù có thông tin địa điểm khác | web_fallback.py; 10_fake.json |
| QA02-P2-03 | Citation hỗ trợ đúng mệnh đề, không gắn vé xe buýt vào ý thiếu giá máy bay | citations.py / hậu kiểm; 08_multi.json, chưa quy duy nhất cho CiteFix |

- Giới hạn/quan sát chưa nâng thành regression: 23 tọa độ ngoài danh sách distance tool; một ERR_FILE_NOT_FOUND chưa URL/stack; ảnh lăng nhiều ứng viên; chip title công cụ theo Đề bài01. Không biến quan sát chưa xác minh thành PASS/bug đã chứng minh.
- Giữ quyết định: reload mất lịch/chat; không giá phòng cụ thể; bỏ attribution theo UI đã chốt; rủi ro quyền ảnh/map trong báo cáo chưa phải kết luận pháp lý. Không tự đảo quyết định.
- Chưa xác minh: AWS apply/restart/recovery/load; điện thoại vật lý/4G; DOM đủ15câu; quota runtime; ảnh ngoài miền có nhãn; người dùng thật/CAC/LTV/doanh thu; hóa đơn provider. Không phải việc nào cũng cần làm trước demo, không tự tạo thêm cổng duyệt.
- Chuẩn bị báo cáo/slide: có bốn trục hiệu quả, BMC9 ô, Unit Economics100/1k/10kDAU, 12Q&A, top5 trong báo cáo02; chưa sửa PIPELINE_THUYET_TRINH_20P.md hay giáo trình.
- **Deploy thật AWS $100:** vẫn chờ Hiếu duyệt `terraform apply` tầng01/03/04, Guide0→5. Không suy quyền deploy từ kết luận GO WITH MINOR FIXES.
- Lúc đo server :8010 do Hiếu bật health OK; không bật/tắt server/Qdrant. Phiên sau kiểm lại health trước lượt thật, không tự tắt tiến trình của Hiếu.
- Mốc thi công/review cũ và bốn bẫy: CURRENT_HANDOFF.md, LO_TRINH_4_NHIP_CHIA_NHO.md và báo cáo Carbon04/12; đã hoàn tất, không thực thi lại như việc mới.

### A.2. Nhánh Git đang giữ *(Đã dọn `11:55 07/12`: xoá 82 nhánh local `p26..p36`, `refactor-2a-*`, `swarm-*` + `stash@{0}` + 11 nhánh remote cũ; `check_fast.sh` 28 passed)*
- **Đang giữ:** `main` (`origin/main`), **9 nhánh hồ sơ đối chiếu** (`thu-b-mo-doc-tiep` · `thu-c-khung-truoc` · `thu-b-ba-duong-tim` · `thu-b-dem-loi-dan` · `p9-b-dem-y-go-tat-2` · `p9-c-ve-loi-nho` · `p9-c-sua-2-het-vong` · `p9-b-vong-cuoi-chu-2` · `p9-e-chi-sang-len-ke-hoach`), và tạm giữ 1 nhánh local `tich-hop-spec-03-12`.
