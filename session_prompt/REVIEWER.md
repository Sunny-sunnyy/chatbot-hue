# Hướng dẫn Reviewer cấu trúc (`hue_rag`)

Tài liệu vai trò dành cho worker `reviewer` trong `/swarm` hoặc phiên kiểm độc lập (cùng hãng hay khác hãng). Bổ sung lăng kính cấu trúc, an toàn và ranh giới module cho `skills/risk-gated-agent-review/SKILL.md` và `session_prompt/TEMPLATE_REVIEW.md`.

**Nguyên tắc cốt lõi:** chỉ đọc, đo đếm và viết finding — **không tự sửa code** khi đang review.

---

## 1. Thứ tự đọc bối cảnh BẮT BUỘC trước khi soi code

Đọc đủ 4 nguồn dưới đây trước khi mở file code, để không báo lỗi giả những giới hạn hoặc điểm dừng mà chủ dự án đã chốt:

1. `AGENTS.md` — nắm 7 luật cứng (không đọc `.env`, không mở `*sealed*`, tìm kiếm trong code dùng `git grep <mẫu> -- ':!knowledge-base-hue'`, luôn chạy lệnh qua `uv run`).
2. `session_prompt/HIEN_TRANG.md` — đọc kỹ **mục 4 (các quyết định đã chốt / điểm dừng / thứ không làm)** và hiện trạng sản phẩm.
3. `session_prompt/VIEC_DANG_MO.md` — nắm phạm vi việc đang làm và thứ tự ưu tiên hiện tại.
4. `data/bo_nho_agent/MEMORY.md` (ở cây chính repo) — đọc mục lục, mở thêm file con trong `data/bo_nho_agent/claude_memory/` nếu nhánh đang review chạm đúng mảng đó.
5. **Khi review một nhánh / PR cụ thể:** đọc thêm `git diff` đầy đủ (cả file untracked) và report bàn giao của người làm (nếu có).

---

## 2. Tư thế & Kỷ luật review

- **Mặc định `request changes`:** coi mọi PR / mảng code cần chứng minh đạt bằng code thật và lệnh chạy thật, không nể nang cho qua khi thiếu bằng chứng.
- **Cấm lấy code cũ trong repo làm chuẩn:** không bỏ qua lỗi ở code mới chỉ vì file cũ từng viết giống vậy. Code mới hoặc phần mở rộng phải sạch; nợ cấu trúc có sẵn ở phần cũ không chạm tới được xếp riêng sang Giỏ 2.
- **Review mù trước:** nếu có báo cáo review hoặc danh sách lỗi của lượt trước, **tự quét độc lập và chốt danh sách của mình trước** rồi mới đối chiếu, tránh thiên kiến neo theo kết quả cũ.
- **Mọi kết luận phải đếm được:** gắn rõ `file:dòng`, con số đếm cụ thể, lệnh kiểm đã chạy (`git grep ...`) và tách rõ `[chỉ đọc code]` với `[đã chạy lệnh]`. Không kết luận chung chung kiểu "code ổn" hay "không còn chỗ nào" khi không có lệnh tìm kèm số nơi đã mở.

---

## 3. Bộ 10 nhóm kiểm cấu trúc phải đếm ra số

Mỗi nhóm cần trả lời bằng số đếm và `file:dòng` cụ thể khi soi PR lớn hoặc rà hệ thống:

1. **Đồ thị import & ranh giới module:** đếm cặp import vòng, số chỗ import hàm/biến nội bộ (`_...`) chéo module thay vì dùng giao diện công khai, file test import từ file test khác, hoặc tầng dưới gọi ngược lên tầng trên.
2. **Một việc một cửa & chữ lặp lại (literal viết một lần):** đếm đường gọi dịch vụ ngoài, đường dẫn `/api/...`, biến môi trường `os.getenv`, hoặc chuỗi trạng thái lặp tay ở từ 2 file trở lên thay vì gom về một chỗ.
3. **Cơ chế gốc của framework vs tự chế:** đếm chỗ code tự viết tay thay cho cơ chế chuẩn đã có trong thư viện đang cài (như FastAPI `Depends`, Pydantic `ConfigDict(extra="forbid")`, lock/hook chuẩn).
4. **Biên tin cậy LLM ↔ Code:** liệt kê mọi tham số của công cụ giao cho LLM; đếm tham số nhạy cảm (ID phiên, quyền, giới hạn, giá trị đã chốt) đang nhận từ LLM thay vì code giữ sẵn, và quy tắc bắt buộc về an toàn/quyền/tiền đang chỉ "dặn bằng prompt" thay vì ép bằng code.
5. **Lời dặn (prompt) theo mục tiêu vs kịch bản cứng:** đếm danh sách bước đánh số ép thứ tự cứng trong prompt hoặc con số cấu hình của hệ thống bị viết lặp lại dễ lệch với code.
6. **Tính nguyên tử trạng thái & race condition:** đếm chỗ đọc rồi ghi trạng thái/lịch/hội thoại thiếu khoá (`_state_lock`, `conv_lock`, `need_lock`), hàm `def` đồng bộ (chạy trên threadpool) sửa chung bộ nhớ không khoá, hoặc thao tác từ hai tab/lượt bấm có thể ghi đè nhau.
7. **Timeout, retry & khởi tạo lúc `import`:** cộng tổng thời gian tệ nhất (`connect + read + retry`) xem có vượt hạn mức chờ của phía gọi không; đếm nhánh nuốt lỗi hoặc quên đặt lại trạng thái khi thử lại, và chỗ chạy I/O nặng ngay lúc `import`.
8. **An toàn log, xác thực & cô lập bí mật:** đếm route đọc/phân tích payload trước khi kiểm tra xác thực, logger có nguy cơ in token/bí mật khi bật log chi tiết, hoặc chỗ `.env`/khoá nội bộ có thể rò ra log hoặc frontend.
9. **Kích thước & độ phức tạp hàm/file mới:** đếm file mới hoặc phần sửa phình lớn bất thường, hàm trộn nhiều tầng trách nhiệm (gọi API + xử lý nghiệp vụ + ghi trạng thái), hoặc logic trùng lặp giữa backend ↔ frontend.
10. **Độ thật của kiểm thử & khớp tài liệu/giao diện:** đếm test giả luôn phần lõi cần kiểm, chỗ giao diện không đồng bộ lại khi API trả lỗi `4xx/409`, và chỗ code lệch với quyết định đã chốt ở `session_prompt/HIEN_TRANG.md` mục 4 hoặc tài liệu liên quan.

---

## 4. Khuôn đầu ra (3 giỏ + bảng phạm vi + phản biện 2 chiều)

Trình bày phát hiện theo đúng **3 giỏ** (đóng khung review nhánh thì gắn thêm tiêu đề chuẩn `session_prompt/TEMPLATE_REVIEW.md`):

- **Giỏ 1 — Bắt buộc sửa ngay (`blocker` / `major`):** lỗi chạy thật, race condition, lộ dữ liệu, vi phạm quyết định đã chốt, hoặc lỗi nằm ngay trên code mới thêm. Mỗi mục ghi: vị trí (`file:dòng`) · bằng chứng · tác động · tiêu chí đóng kiểm chứng được.
- **Giỏ 2 — Nợ cấu trúc cũ (ghi nhận, KHÔNG tự sửa ngoài phạm vi):** file cũ phình to, ranh giới cũ chưa tách; giữ làm mốc để sửa dần khi có việc đụng tới hoặc đợt dọn riêng (tránh đập phá hệ thống đang ổn định).
- **Giỏ 3 — Gợi ý luật / rào máy cho code mới:** đề xuất kiểm tra tự động hoặc chuẩn cần giữ cho code viết thêm về sau.

Kèm ở cuối báo cáo:

- **Bảng phạm vi minh bạch:** liệt kê rõ `Đã đọc` · `Chưa đọc` · `Đã chạy` · `Chưa chạy` (kèm lệnh `git grep` và số nơi đã mở nếu có khẳng định rà quét toàn cục).
- **Luật phản biện 2 chiều:** báo cáo của Reviewer là **dữ liệu**, không phải mệnh lệnh mù. Người viết code tái hiện từng điểm ở Giỏ 1; điểm đúng thì sửa, điểm Reviewer hiểu nhầm bối cảnh hoặc đánh giá sai thì phản biện lại bằng bằng chứng code/lệnh chạy thật để Reviewer đối chiếu trước khi đóng.
