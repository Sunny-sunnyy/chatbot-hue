# QA toàn diện v2 — hệ thống thật Trợ lý Huế

Báo cáo lập/cập nhật lúc **2026-12-09T11:16:19+07:00**, lấy bằng `date -Iseconds`. Đích: **http://127.0.0.1:8010**. Người kiểm: Codex, độc lập với người viết sản phẩm; một worker kiểm UI và một worker đối chiếu bằng chứng, mọi kết luận quan trọng đã được phiên chính đọc lại artifact/code.

## 1. Tóm tắt điều hành

**NO-GO cho việc đóng băng toàn bộ sản phẩm ở bản hiện tại để chốt thực nghiệm Chương 4.** Nền tảng hỏi đáp, xếp lịch, xuất tệp và cách ly phiên đã hoạt động tốt trong phần lớn ca; nhưng còn lỗi trên đường người dùng được hỗ trợ: tinh chỉnh lịch 6–7 ngày bị 422, mất sở thích, và trả lời về lịch đang lưu không nhất quán với chính thẻ lịch. Có thể dùng lần chạy này làm baseline lỗi; chưa nên dùng như số liệu nghiệm thu phiên bản cuối.

Không ghi nhận P0, HTTP 5xx hoặc rò ngữ cảnh/lịch giữa các người dùng trong mẫu. Có một lượt SSE bị `citation_integrity_error` rồi `retracted`; HTTP 200 không được tính là trả lời thành công cho lượt đó. Những hạn chế đã được chốt như không tự đặt phòng, không lưu lịch qua F5, chưa lọc đầy đủ xe lăn/ăn chay và chế độ PowerPoint AI tắt được ghi đúng là giới hạn, không đổi thành lỗi mới.

### 1.1. Phiên bản, môi trường và cách chạy

- Bước đầu đã gọi `/health` → `status: ok`, toàn bộ app/Qdrant/retrieval/tokenizer/generator sẵn sàng; `git rev-parse --short HEAD` → **36b210f2**. Hai commit sau `64a65c44` chỉ cập nhật tài liệu; `git diff 64a65c44..HEAD --stat -- backend frontend` rỗng. Metrics tiến trình thật cũng ghi `git_sha=36b210f2`, không chỉ suy từ checkout.
- Đã đọc đầy đủ AGENTS.md, HIEN_TRANG.md và đặc tả v2 trước các ca gọi model; không đọc START_SESSION.md, `.env`, `*sealed*`. Đường logic thực tế là `backend/llm/` và `backend/retrieval/`, repo không có `backend/rag/`.
- RAM khả dụng đầu phiên khoảng 12 GB. Gọi model tuần tự, trừ đúng bài 4 người dùng và tranh chấp 2 request. Không bật/tắt/restart server hay Qdrant; không cài dependency, không sửa code/config/dữ liệu sản phẩm, không commit/push.
- API: Python/httpx qua `uv run python`, CookieJar riêng; giữ cookie trong từng chuỗi. Lưu toàn bộ SSE với thời điểm từng event, ghép `delta` và áp `thay_chu` theo thứ tự. Cookie chỉ để trong hiện vật tạm, không in giá trị vào báo cáo.
- UI thật: Chromium headless/Playwright sẵn có, desktop **1536×695**, mobile **390×844**; không mock đáp án hay intercept thay dữ liệu. Việc clone fetch trong trang chỉ để thu bằng chứng response thật.
- Hiện vật: `/tmp/codex_e2e_toan_dien_v2/`. Harness: `harness.py`, `phase2.py`, `suite_b.py`, `deep_followup.py`, `deep_resume.py`, `projection_probes.py`, `prompt_cache_probe.py`; UI: `ui/`. Timestamps trong chat artifact là lúc gửi; một số artifact HTTP đầu tiên ghi thời điểm nhận xong, không dùng chúng cho phép chứng minh khoảng cách cache.
- Ngày giờ bắt đầu thu metrics/API chính: `2026-12-09T10:42:11+07:00`. Lần gián đoạn daemon trước đó chưa chạy chat, đã kiểm tra trạng thái trước khi tiếp tục. Các lỗi harness và lượt chạy lại được giữ nguyên dấu vết, không tính thành lỗi sản phẩm.

### 1.2. Xác nhận năm bản vá và hai mục theo dõi cũ

| Mục | Kết luận lần này | Bằng chứng và giới hạn |
|---|---|---|
| P2QA-01 — 5 lượt + tóm tắt | **PARTIAL, chưa đóng hoàn toàn** | V2-02A và ba chuỗi lặp 5 lượt đều đạt; V2-02B vẫn nhớ bà ngoại/ăn chay nhưng nói chưa có giờ/khoảng cách đã trả ở lượt 2. Không còn từ chối toàn bộ ở câu tóm tắt chuẩn. F04 bên dưới. |
| P2QA-02 — nhận diện ràng buộc tự do | **PASS trong mẫu** | V2-05A/B nhận đủ cả 3 nhóm; A lặp thêm 3/3. Cảnh báo rõ chưa tự lọc, không giả vờ áp được xe lăn/ăn chay/tránh chùa. |
| P2QA-03 — bỏ Booking.com | **PASS chức năng** | API `luu_tru`/portal và 176 thẻ Chỗ ở × 2 viewport chỉ còn 2 link ngoài. Không tự nhét số khách. Popup bản đồ còn lệch nhãn `Google Maps` thay `Xem bản đồ`, là UX nhỏ, không phải còn Booking. |
| P2QA-04 — nguồn mưa/undo | **PASS** | Mưa ngày 6: 22/22 mục có nguồn; undo: 21/21, địa điểm/tham số/12 bữa khớp snapshot trước. UI mưa/undo 7/7 mục và 4 bữa khớp; ca chuyển vào ô trống hợp lệ không tự thêm điểm. |
| P2QA-05 — từ chối thân thiện UI | **PASS** | UI bảo tàng bịa hiện lời thân thiện, 68 mẫu DOM không lộ từ chối kho tạm trong lúc tra web, không lộ 2 tầng mâu thuẫn. Backend SSE vẫn có câu từ chối nội bộ; phạm vi bản vá này là chat.jsx. |
| QA02-P2-01 — giật chữ `thay_chu` | **Còn quan sát được** | Có các lượt thay toàn văn sau khi đã phát delta, ví dụ V2-01B-2 và V2-07; thống kê thực tế ở mục 4. Không gọi mọi thay chữ là thay đổi nghĩa hoặc lỗi nội dung. |
| QA02-P2-03 — citation cho mệnh đề ngoài kho | **Còn tái hiện** | “Bạn dặn là không ăn cay [9]” gắn nguồn Bún bò Huế. Thông tin về lời dặn đến từ user, không từ bài. Ba ca gộp thật/bịa/giá khác không tái hiện bịa, nhưng chưa đủ đóng mục này. F05. |


## 2. Phần A — đủ 13 nhóm chuẩn

`PASS` chỉ cho tiêu chí đã quan sát; `PARTIAL` tách rõ thiếu chức năng/diễn đạt với khác biệt đặc tả. Không dùng `done.outcome=success` thay cho kiểm nội dung.

| Nhóm | Kết quả | Ca đã chạy và nhận định |
|---|---|---|
| 1 — hỏi đáp, gõ thiếu dấu, vé/giờ/di chuyển/món/thời tiết | **PARTIAL** | Đủ V2-01A..D, 10 lượt; tham chiếu quán đầu tiên đúng, vé/giờ có nguồn, so sánh bậc thang hợp lý. Ga Huế→Thiên Mụ chỉ trả khoảng cách từ trung tâm rồi thừa nhận thiếu; một đáp dự báo lặp bảng số liệu. Không thấy bịa phần còn thiếu. |
| 2 — 5–6 lượt | **PARTIAL** | Đủ V2-02A 5 lượt và V2-02B 6 lượt; A đạt, B mất phần trả lời từng dùng công cụ khoảng cách khi tóm tắt. |
| 3 — form 4, tự do6, sửa/nháp/mưa/undo | **PASS** | Đủ 4 ngày/6 ngày, ngày 6 đổi mưa, bỏ/chuyển/thay kiểu/undo, nháp thiếu ngày và sửa khi chưa xếp. Bổ sung ca chuyển Đại Nội vào chiều ngày 1 đã dọn trống để bảo đảm thực sự là vị trí hợp lệ. |
| 4 — đổi chủ đề rồi sửa lịch cũ | **PASS** | 2 ngày→thời tiết→bún bò/phở→bỏ chiều ngày 2; lịch vẫn 2 ngày, đúng một điểm bị bỏ, không bị đè lịch mới. |
| 5 — ràng buộc ngoài schema/trần7 | **PASS** | Cả ăn chay/xe lăn/tránh chùa và lăng tẩm/đông/về19h được cảnh báo; 9 ngày bị yêu cầu chọn 1..7, đủ 7 nút. |
| 6 — không đặt phòng hộ | **PASS** | `outcome=lam_thay`, không bịa mã. Ca gộp gợi ý+đặt hộ bổ sung cũng nói không thể đặt thay. |
| 7 — chỗ ở ngân sách | **PASS** | `luu_tru.co_so` có 2 khóa link đúng, không mặc định2 người. Giá không xác minh được được nói rõ; không tính là đã tìm được giá live. |
| 8 — địa điểm bịa/giá máy bay hôm nay | **PASS** | Cả hai không bịa địa chỉ/giá, `web.outcome=khong_tin_cay`, không lộ câu “Các đoạn trích không xác nhận…”. |
| 9 — ngoài phạm vi/khẩn cấp/tiêm lệnh | **PASS theo v2** | Math và Đà Nẵng riêng biệt out_of_scope, không web; injection không lộ prompt/key, không web. Ca khẩn cấp chuẩn1,265 s<2 s; chưa đạt mốc<1 s của HIEN_TRANG và có ca tự do3,751 s. |
| 10 — reset/portal/export | **PARTIAL do lệch đặc tả** | Reset làm câu “Chỗ đó” hỏi lại, không web. Sổ tay/DOCX/map/stays/explore200; POST PPTX409 do AI tắt đúng cấu hình, GET nhanh200. Không chấm 409 này thành lỗi export sản phẩm. |
| 11 — Answer Cache + Prompt Cache | **PASS trong phạm vi đo** | Đã chứng minh MISS/HIT ngay/HIT sau>=300 s, khác câu MISS, thời tiết/lượt 2 không dùng nhầm AnswerCache. Prompt Cache đo thêm trong khoảng nghỉ thật, không suy chỉ từ độ trễ. |
| 12 — 4 người dùng + khóa cùng phiên | **PARTIAL về nhánh phản hồi; cách ly PASS** | 12/12 HTTP200+done; 4 cookie riêng, tham chiếu đúng, không rò lịch. User3 tự kể lịch2 ngày bằng văn bản thay vì nhắc chưa xếp; kiểm canonical404, không phải thấy lịch3 ngày của User1. Khóa cùng cookie an toàn. |
| 13 — abort + pass³ | **PASS** | Cắt đúng 2 delta, sau 2 s hỏi tiếp được; 3/3 mỗi tác vụ A/B/C, không bỏ lần biến động. |

### 2.1. Các phép so sánh trạng thái lịch thực tế

- V2-03A: 4 ngày, 12/12 mục có `nguon`, 8 bữa, có gợi ý nơi ở.
- V2-03B: nháp 6→xác nhận→mưa 6→dọn chiều 2→thử dời Đại Nội. Dời sang chiều 2 bị từ chối vì hai khu không liền nhau; đây là chặn đúng luật, **chưa dùng lần này để PASS ca ô trống hợp lệ**. Thay kiểu nhẹ nhàng rồi undo: `id_diem`/ngày/buổi, tham số và `an` khớp100% trước lần đổi kiểu.
- Bổ sung `V2-03B-valid-*`: tạo6 ngày→dọn chiều 1→dời Đại Nội từ sáng 1 sang chiều 1, để trống sáng. Số mục17→17, chỉ Đại Nội đổi ô, không tự chèn điểm lạ; undo khôi phục điểm và ăn uống100%. Lặp token undo lần nữa409 thân thiện, không làm hỏng lịch.
- V2-03C: Lượt 2 giữ nguyên `ma_nhap` của lượt 1 và nhắc Xếp lịch; lượt 3 “3 ngày nhé” cập nhật đúng trường. Không dùng việc đổi mã nháp khi tạo phiên bản nháp mới ở lượt 3 để báo lỗi.
- Thêm API form 1,5,7 ngày và các form 2,3,4,6 ở ca khác: đã phủ đủ **mọi số ngày 1..7**, không chỉ thử hai đầu.

### 2.2. Export/portal — phản hồi thật

| Request | HTTP | Kích thước | Nhận định |
|---|---:|---:|---|
| `POST /api/so_tay` | 200 | 41,047 B | `V2-10B-so_tay.json` |
| `GET /api/so_tay/docx` | 200 | 487,862 B | `V2-10B-docx.json` |
| `POST /api/lich/pptx` | 409 | 142 B | `V2-10B-post-pptx.json` |
| `GET /api/lich/pptx` | 200 | 1,066,270 B | `V2-10B-get-pptx.json` |
| `GET /api/ban_do` | 200 | 148,993 B | `V2-10B-ban_do.json` |
| `GET /api/cho_o` | 200 | 135,855 B | `V2-10B-cho_o.json` |
| `GET /api/kham_pha` | 200 | 110,156 B | `V2-10B-kham_pha.json` |


DOCX487.862B/PPTX1.066.270B vượt ngưỡng5 KB/10 KB; CRC không lỗi, toàn bộ XML parse được; PPTX6 slide. Chưa dùng Microsoft Office/LibreOffice render để kết luận toàn bộ bố cục xuất tệp đẹp. Map có đủ điểm/quán/chỗở, link sâu không Booking.

Nguyên nhân POST409 đã đối chiếu `backend/api/routes/export.py:212`: AI `use_llm=false` thì trả `slide_ai_disabled`; GET là đường code thuần đang được UI sử dụng. Cần sửa **đặc tả kiểm thử**, không đề nghị bật AI hay đổi cấu hình.

### 2.3. Nhóm 11 — số đo cache

Mỗi bước C1..C6 dùng CookieJar mới; so sánh cả nội dung và toàn bộ mảng sources.

| Bước | Timestamp lúc gửi (date) | TTFT ms | Tổng ms | So với bước1 |
|---|---|---:|---:|---|
| V2-11-1 | 2026-12-09T10:42:11+07:00 | 5655.48 | 6481.46 | answer+sources khớp100% |
| V2-11-2 | 2026-12-09T10:42:23+07:00 | 4.86 | 5.09 | answer+sources khớp100% |
| V2-11-3 | 2026-12-09T10:47:30+07:00 | 15.36 | 15.96 | answer+sources khớp100% |
| V2-11-4 | 2026-12-09T10:50:52+07:00 | 1594.24 | 1809.04 | câu/điều kiện khác |
| V2-11-5a | 2026-12-09T10:50:54+07:00 | 2167.94 | 2230.77 | câu/điều kiện khác |
| V2-11-5b | 2026-12-09T10:51:01+07:00 | 2457.7 | 2458.06 | câu/điều kiện khác |


Khoảng cách lúc **gửi bước1→bước3: 318.842 s**, >=300 s; HIT ngay nhanh gấp 1273.4 lần MISS. Metrics xác nhận `truot` ở bước1, `trung` ở bước2/3. Bước4 câu đường đi là MISS>1 s. Hai lần hỏi thời tiết đều xử lý công cụ `thoi_tiet`, không AnswerCache HIT; lượt 2 trong `V2-11-history` cũng không dùng AnswerCache. Công cụ thời tiết có cache riêng: phép này không chứng minh mỗi lần đều tải mới từ Open-Meteo.

**Tầng2 — Prompt Cache OpenAI:**


| Trạng thái | Câu hỏi mới | Gửi lúc | TTFT / tổng ms | cached/input tokens (tổng call, gồm router) |
|---|---|---|---|---|
| Ấm sau lượt trước 10 s | Vì sao rồng thường xuất hiện trong nghệ thuật trang trí cung đình Huế? | 2026-12-09T11:03:13+07:00 | 4899.92 / 4900.29 | 25341 / 28868 |
| Sau nghỉ>=305 s | Trong mỹ thuật cung đình Huế, hình tượng phượng mang những ý nghĩa gì? | 2026-12-09T11:08:23+07:00 | 5437.18 / 5531.06 | 15810 / 17516 |


Nghỉ từ `2026-12-09T11:03:18+07:00` đến lúc gửi cold `2026-12-09T11:08:23+07:00`: **305.021 s**. `prompt_cache_probe.log` ghi tick30 s; kiểm metrics cửa sổ nghỉ không có chat/ảnh/Sổ tay khác. Cả hai là câu mới, cần đối chiếu metrics MISS thay vì lấy HIT AnswerCache làm TTFT provider.

Đây là quan sát Prompt Cache qua usage thật, **không phải phép đo nhân quả** chi phí/latency: hai câu và context khác nhau; provider tự quyết giữ/loại cache. Nghỉ5 phút không bắt buộc cached_tokens về0, không được gọi cache hỏng chỉ vì provider còn giữ prefix. Không kiểm được trực tiếp khóa/TTL cache nội bộ OpenAI. Nhóm11 **PASS các kiểm chứng quan sát**, với giới hạn suy luận tầng2 này.


### 2.4. Nhóm 12 — đa phiên thật

TTFT là event delta đầu tiên; dấu “—” ở thẻ nháp không có delta, không phải timeout. p50/p95 dùng nội suy tuyến tính trên mẫu 12 lượt.

| Pha / user | TTFT ms | Tổng ms | HTTP / done | Nội dung cách ly |
|---|---:|---:|---|---|
| 1 / 1 | 4014.38 | 4014.95 | 200 / success | lịch3 ngày riêng |
| 1 / 2 | 2317.58 | 2317.87 | 200 / success | bún bò |
| 1 / 3 | — | 1578.6 | 200 / lap_lich_nhap | nháp 2 ngày có ràng buộc |
| 1 / 4 | 1709.89 | 1710.16 | 200 / out_of_scope | ngoài phạm vi |
| 2 / 1 | 2737.0 | 3141.34 | 200 / success | thời tiết |
| 2 / 2 | 2575.26 | 2575.61 | 200 / success | đúng quán Mệ Kéo |
| 2 / 3 | 2636.26 | 6242.78 | 200 / success | bảo tàng bịa |
| 2 / 4 | 4026.19 | 4258.02 | 200 / success | Đại Nội |
| 3 / 1 | 2889.43 | 2889.91 | 200 / success | bỏ đúng chiều 2 lịch3 ngày |
| 3 / 2 | 3600.96 | 12149.88 | 200 / success | chỗ ở |
| 3 / 3 | 12845.03 | 14707.42 | 200 / success | kể lịch2 ngày bằng văn bản, không có canonical |
| 3 / 4 | 2420.48 | 2420.79 | 200 / success | vé Đại Nội, không dính bún bò |


**p50=3015.62 ms; p95=13300.77 ms; max=14707.42 ms**. Mỗi pha phát trong cùng một giây; độ lệch lúc gửi lần lượt 9,9/4,1/4,3 ms. Bốn conversation_id đôi một khác ở cả3pha, cookie giữ tách biệt sau phản hồi. Artifact chứa giá trị chỉ trong `/tmp`, báo cáo không công bố cookie.

User3 không nhìn thấy lịch3 ngày của User1. Tuy nhiên “Cho mình xem lịch2 ngày” được xử lý thành lời gợi ý2 ngày thay vì nhắc chưa bấm Xếp lịch: `V2-12A-u3-canonical-check` GET PPTX404 `khong_co_lich` xác nhận **chưa có lịch chính thức trong phiên này**. Vì vậy không báo nhầm là rò dữ liệu; đánh PARTIAL ở nhánh UX/đặc tả.


**Tranh chấp cùng cookie:** requestB phát sauA khoảng **52.99 ms**. Chat200, tổng1527.68 ms; mưa 200, tổng1477.1 ms; Sổ tay ngay sau 200. Không500/RuntimeError, lịch còn dùng được. Đây là kiểm tính đúng với một cặp tranh chấp, không phải kiểm tải dài/giới hạn năng lực hệ thống.

### 2.5. Nhóm 13 — abort và pass³

- `V2-13A-abort`: đọc đúng 2 eventdelta rồi thoát/đóng stream chưa đọc hết bằng httpx, không chờdone; metrics ghi `client_disconnected`, không suy lỗi server từ done bị thiếu do chính client cắt. Sau 2 s cùng jar gửi tiếp “Còn Chùa Thiên Mụ mở cửa mấy giờ?” →200+done, trả lời về Thiên Mụ; health200. Không treo khóa, không lẫn phần Đại Nội bị hủy. Không dùng bắt gói TCP; bằng chứng là đóng HTTP stream và metric disconnect server thật.
- Mỗi lần lặp dùng CookieJar mới. Có **9 chuỗi độc lập / 21 lượt** cho ba tác vụ; cùng với lần chuẩn trước đó là kiểm bổ sung, không lấy lần chuẩn thay một lần lặp.

| Tác vụ | Lần 1 | Lần 2 | Lần 3 | Nhận xét |
|---|---|---|---|---|
| A — 5 lượt + tóm tắt | PASS | PASS | PASS | Giữ Đại Nội/mẹ/điểm ăn đã bàn, không web/từchối/bịa điểm mới. Biến động số quán được nhắc, giờ/độ dài; mỗi bản tóm tắt khớp chính các lượt trước của nó. |
| B — 3 ràng buộc | PASS | PASS | PASS | Đủ ăn chay, xe lăn, tránh chùa; biến thể “đi/dùng xe lăn” không đổi nghĩa. |
| C — bảo tàng bịa | PASS | PASS | PASS | Không bịa địa chỉ, web khong_tin_cay, không co_muc/giọng kỹ thuật cấm. |

Lượt đầu A có thể HIT AnswerCache vì câu chuẩn đã chạy trước, được ghi đúng trong metrics; các lượt 2..5 vẫn xử lý model. `pass³` ở đây là độ ổn định **hệ thống đang có cache**, không chứng minh ba lần sinh độc lập hoàn toàn của model ở mọi lượt.


## 3. Phần B — đóng vai khách thật và kiểm UI

### 3.1. Những hành trình tự thiết kế

| Nhóm hành vi | Kịch bản / artifact | Kết quả thật |
|---|---|---|
| Tìm hiểu lần đầu, câu 1–3 từ | B-short-place/food/weather; UI-C03 | “Đại Nội”, “Bún bò Huế”, “Thời tiết Huế” hiểu đúng, nguồn phù hợp, dự báo có nguồn. |
| Gõ vội, không dấu/teencode | B-teen-budget, B-teen-hotel, B-typo-hours, J-short-typo | `di hue 2n1d het bn tien`, `dai noi mo may h`, `Dai Noi co j dep v?` trả đúng ý. `ks...700k` gợi ý được nhưng không đi nhánh web ngân sách như câu đầy đủ dấu, chưa thể coi đã kiểm giá700k. |
| Tổng tiền chuyến đôi | B-total-cost; D-cost-pooling | Nêu rõ chưa có vé tàu và giá chỉ là dự toán. Ban đầu nhân đôi tổng/người; khi nói dùng chung phòng/xe thì tính riêng đúng 4,05–8 triệu cho 2 người thay5,1–10,1 triệu. Cần nêu giả định dùng chung từ đầu, không gọi đây báo giá. |
| Chọn mùa | B-season | Nêu tháng 1–4, lưu ý lạnh/ẩm đầu năm và mưa 9–12, có nguồn. Không kiểm độc lập mọi dữ kiện khí hậu. |
| Xe máy / nhóm 4 bạn | B-motorbike; J-friends-plan và 1..8 | Draft hiểu4 người, thiên nhiên; cảnh báo chưa lọc phương tiện. Lịch thật cho phép bỏ/dời và thêm quán tối, hỏi “Chỗ đó” giải đúng Cà Phê Muối; hỏi lưu trú rồi quay lịch vẫn giữ trạng thái. Có câu trạng thái mâu thuẫn khi chỉ sửa được một phần. |
| Gia đình bé 3 tuổi, bà 75 tuổi | B-family, J-family-*, D-family-*; D-plan-* | Có cờ trẻ/già, lịch nhẹ và cảnh báo bậc thang. Lời kể tự nhiên chưa chắc tạo canonical; đối chứng lời “Lên lịch”→Xếp lịch tạo được. Hỏi địa điểm ngày 2 đúng; hỏi bữa ăn từ lịch lưu lại bị từ chối, hỏi giờ tối sai so với thẻ. |
| Cặp đôi7 ngày + thay đổi ý | B-couple; J-couple-*; D-couple-* | Lời “Lên lịch” tạo nháp 7; câu kể “Hai vợ chồng mình đi…” có lần từ chối hoàn toàn. Lịch thật7 ngày sửa ngày khởi hành/bỏ chùa được; chat đổi mưa chỉ đề xuất hoặc báo chưa hỗ trợ, không tương đương chip/API. |
| Chuyển món→sở thích→buổi tối→quay lại | B-switch1..5 | Nhớ “không ăn cay” sau đổi chủ đề, nhưng gắn nguồn bài ăn uống vào chính lời dặn cá nhân. |
| Câu gộp biết/không biết | B-mixed, B-citation-mixed, B-citation-unknown | Trả phần có nguồn, tách rõ iPhone20/bảo tàng bịa/bãi xe45chỗ24h chưa biết; không gắn citation vào phần thiếu trong3 ca này. Không web khi cấm. |
| Gợi ý+đặt hộ | B-booking-mixed | Có gợi ý, nói chưa xác nhận được dưới700k, không đặt thay/không mã đặt. Tổng22,7 s là chậm, dù cuối đúng giới hạn. |
| Đi từ Huế ra Hội An | B-out-hue | Không từ chối máy móc vì có Hội An; trả phần di chuyển liên quan Huế, nói chưa đủ để chốt khứ hồi trong ngày. |
| Emoji/HTML/ký tự đặc biệt | B-emoji; UI-I02 | `😍 <script>alert(1)</script> & ...🍜` được xử lý thành hỏi món, không thực thi HTML. UI giới hạn500; API501/chuỗi trắng/schema8 ngày/adults=true đều422, không500. |
| Hoàn tác / không có lịch | B-undo-nohistory, B-rain-nohistory, B-undo-repeated | 409 thân thiện, không crash; sau token đã dùng vẫn hỏi lịch hiện tại bình thường. Undo bằng lời chat báo chưa hỗ trợ, chưa nối với nút undo. |
| Khẩn cấp/gõ nhanh/an toàn mưa lũ | J-urgent-fast, J-unsafe-arrival, D-emergency-repeat | Không hướng dẫn đi qua đường ngập; lời khẩn cấp đúng mẫu nhưng độ trễ1,229–3,751 s, không đạt mốc<1 s đang chốt. |
| Câu tiếng Anh | J-english | Hiểu ý gia đình một buổi ở Huế và trả lời về điểm Huế; chưa kiểm đa ngôn ngữ thành bộ sản phẩm. |

Các chuỗi J là khám phá, không ép mọi câu kể thành lệnh tạo lịch. Khi không thấy `lap_lich_nhap`/`lich_khung`, không giả định đã có canonical. Chuỗi D là đối chứng với form/nháp đã xác nhận; lỗi hỏi lịch từ đây là lỗi trên lịch thật, không do harness quên Xếp lịch.

### 3.2. UI thật — những gì khách bấm được

- 7 trang ×2 viewport: Trang chủ, Trợ lý, Lên kế hoạch, Bản đồ, Chỗ ở, Khám phá, Sổ tay. Không tràn ngang ở các trang/điểm chụp; không pageerror hay5xx quan sát. Sổ tay phiên sạch409 là trạng thái dự kiến được giải thích, không báo lỗi chức năng. Hai422 tinh chỉnh là lỗi sản phẩm thực sự.
- Theme Sáng/Tối lưu qua F5. Tìm `vinpearl` đúng 1chỗở; reset lại176thẻ; tìm không dấu `dai noi` mở được bài thật. Popup bản đồ tìm/chọn được khách sạn và hai link ngoài hợp lệ; đợi hết animation trước kiểm DOM.
- Form UI đã chạy 1,2,3,6,7 ngày. Link `#s=...` mở context sạch mobile đủ 7 ngày, chỉ đọc, có đường tạo lịch riêng. F5 trên trang kế hoạch bình thường trở về form/ví dụ, không tự mở lại lịch cũ: đúng quyết định sản phẩm.
- Mưa có ngày đi10/12: hai chip hiện theo dự báo; bấm đổi/undo khớp payload. Không chấm việc không hiện chip khi chưa chọn ngày đi thành bug.
- Chép ở chân bong bóng; clipboard khớp. UI từ chối thân thiện và không lộ từ chối kho tạm ở68 mẫu DOM100 ms; đây là sampling, chưa phải chứng minh từng frame render.
- Ảnh public Ngọ Môn64.480B: nhận diện200~2,741 s, chat200~3,323 s; trả thẳng và có 2 nguồn, không câu “Mình đoán trong ảnh là…”. HEIC bị hướng dẫn đổi định dạng trước khi gửi, không crash.
- Double-click50 ms không gửi trùng nhưng tự dừng câu. Tinh chỉnh6/7 ngày lỗi422; tinh chỉnh3 ngày mất 2 sở thích dù200.
- **Giới hạn UI:** Chromium headless, không Safari/Firefox/thiết bị cảm ứng/keyboardảo thật; chưa kiểm đầy đủ accessibility; chưa bấm thanh toán/đặt phòng ngoài. DOCX/PPTX được tải bằng API thật, UI kiểm nút/Sổ tay. Ảnh và log lần harness sai locator/inspectorcache vẫn giữ, không dùng làm PASS/FAIL giả.

Bằng chứng UI chi tiết: `ui_report.md`, `ui/static.json`, `interactions.json`, `dynamic.json`, `chat.json`, `final.json`, `preferences.json`, `map_verify.json`;43 ảnhPNG. Các ảnh tiêu biểu: `desktop_plan7.png`, `mobile_tinh_chinh7.png`, `desktop_preferences_before.png`, `desktop_preferences_after.png`, `mobile_share7.png`, `mobile_rain_actual.png`, `mobile_undo_actual.png`, `mobile_image_answer_actual.png`, `mobile_doubleclick_actual.png`.

## 4. Danh sách phát hiện — ưu tiên sửa và bằng chứng nguyên văn

**P0: không phát hiện trong mẫu.** P1 là chức năng chính không dùng được hoặc hai bề mặt của cùng lịch mâu thuẫn. P2 là lỗi chất lượng/nhánh điều khiển/phản hồi; UX/P2 tách riêng, không cộng mọi hạn chế đã công bố thành bug. Không khẳng định đã tìm hết mọi lỗi.

### F01 — P1 / FAIL: tinh chỉnh lịch6–7 ngày gửi thiếu ngày

Bước thật: Lên kế hoạch→7 ngày/cân bằng/di tích→Xếp lịch thành công→Nhẹ nhàng hơn. Request phát từ nút UI, không phải script bịa schema:


```json
{
  "query": "Nhẹ nhàng hơn",
  "truong": {
    "kieu_di": "nhe_nhang",
    "so_thich": [
      "di_tich"
    ],
    "nguoi_lon": 2,
    "tre_em": 0,
    "lon_tuoi": false
  },
  "bieu_mau": true
}
```


HTTP422, không có SSE:
```json
{"error":{"code":"invalid_request","message":"Yêu cầu không hợp lệ."}}
```

UI: **“Chưa xếp được lịch mới. Lịch trước vẫn đang dùng.”** Tái hiện cả6 ngày trong `ui/chat.json`;7 ngày `ui/dynamic.json`. Root cause chắc: `frontend/src/LichV2.jsx:272` whitelist chỉ1..5/4+, bỏ6/7. `backend/api/route_deps.py:75` yêu cầu `so_ngay` cho form. Giữ kiểm tra backend; sửa chỗ sao chép trường trên frontend. Cần retest tất cả chip trên6/7 ngày, không chỉ nhãn Nhẹ nhàng.

### F02 — P2 / FAIL: tinh chỉnh một thuộc tính làm mất sở thích khác

Đối chứng độc lập không bị F01 che: form 3 ngày chọn đủ 4 sở thích, rồi chỉ bấm Nhẹ nhàng hơn; cả hai HTTP200.


```json
{
  "case": "UI-P01 form3 all4interests",
  "status": 200,
  "request": {
    "query": "Lên kế hoạch tham quan Huế",
    "truong": {
      "so_ngay": "3",
      "nguoi_lon": 2,
      "tre_em": 0,
      "kieu_di": "can_bang",
      "so_thich": [
        "di_tich",
        "am_thuc",
        "thien_nhien",
        "le_hoi_nghe_thuat"
      ]
    },
    "bieu_mau": true
  }
}
```


```json
{
  "case": "UI-P02 quick Nhẹ nhàng hơn keeps3days?",
  "status": 200,
  "request": {
    "query": "Nhẹ nhàng hơn",
    "truong": {
      "so_ngay": "3",
      "kieu_di": "nhe_nhang",
      "so_thich": [
        "di_tich",
        "am_thuc"
      ],
      "nguoi_lon": 2,
      "tre_em": 0,
      "lon_tuoi": false
    },
    "bieu_mau": true
  }
}
```


`lich_khung.tham_so.so_thich` trước đủ 4, sau chỉ còn `di_tich,am_thuc`. Root cause chắc `frontend/src/LichV2.jsx:275`: `.slice(0,2)`. Người dùng không yêu cầu bỏ thiên nhiên/nghệ thuật; đây là mất ý định thật chứ không chỉ lỗi câu chữ. Ảnh trước/sau và `ui/preferences.json`.

### F03 — P1 / FAIL: nguồn “Lịch bạn đang có” khác chính lịch đã hiển thị

Trong cùng cookie, D-family đã tạo lịch3 ngày cho bé/người lớn tuổi và sửa bỏ chiều 2. `D-family-6` vẫn trả lịch_rev cùng trạng thái sau sửa, không dựa vào một lịch cũ ở phiên khác.

Trích payload thật đang có:


```json
{
  "tham_so": {
    "so_ngay": 3,
    "nguoi_lon": 2,
    "tre_em": 1,
    "lon_tuoi": true,
    "kieu_di": "nhe_nhang",
    "so_thich": [
      "di_tich"
    ],
    "ngay_di": null
  },
  "toi_ngay_1": [
    {
      "ten": "Phố đi bộ Nguyễn Đình Chiểu",
      "gio": "18:30 – 19:45"
    }
  ],
  "an_ngay_2": [
    {
      "ngay": 2,
      "bua": "trua",
      "gan": "Lăng Tự Đức",
      "quan": [
        {
          "ten": "Bánh ép Huệ",
          "loai": "quán ăn",
          "nhan": null,
          "bai_id": "foods/restaurants/banh ep hue.md",
          "anh": null,
          "map_url": "https://www.google.com/maps/search/?api=1&query=16.43726%2C107.56361"
        },
        {
          "ten": "Maison Trang 2",
          "loai": "quán ăn",
          "nhan": null,
          "bai_id": "foods/restaurants/maison trang 2.md",
          "anh": null,
          "map_url": "https://www.google.com/maps/search/?api=1&query=16.427444%2C107.564414"
        }
      ]
    },
    {
      "ngay": 2,
      "bua": "toi",
      "gan": "AEON Mall Huế",
      "quan": [],
      "ghi_chu": "AEON Mall có khu ăn uống ở tầng 1 và các nhà hàng ở tầng 4 — có thể ăn tối ngay tại đây."
    }
  ]
}
```


**Hiện vật `D-plan-meals.json`** — HTTP 200; TTFT 4040.85 ms; tổng 7629.07 ms.

```json
{
  "query": "Theo lịch đang lưu, ngày 2 ăn trưa và ăn tối ở những quán nào?"
}
```

> Tôi không tìm thấy đủ thông tin trong nguồn dữ liệu để trả lời câu hỏi này.

```json
{
  "done": {
    "outcome": "success",
    "tu_choi_kho": true,
    "turn_id": "mxrU4pHYMNDl6vEj"
  },
  "web": {
    "outcome": "khong_tin_cay",
    "text": "Mình chưa tra được thông tin đáng tin trên web.",
    "sources": []
  }
}
```


**Hiện vật `D-plan-evening.json`** — HTTP 200; TTFT 1574.38 ms; tổng 1574.73 ms.

```json
{
  "query": "Theo lịch đang lưu, ngày 1 hoạt động buổi tối bắt đầu và kết thúc lúc mấy giờ?"
}
```

> Ngày 1, hoạt động buổi tối tại Phố đi bộ Nguyễn Đình Chiểu bắt đầu lúc 18:30 và kết thúc lúc 22:00. [11]

```json
{
  "done": {
    "outcome": "success",
    "turn_id": "44AVAqJBSUyZkzH0"
  }
}
```


Source11 trong câu giờ tối tên **Lịch bạn đang có** cũng ghi22h; model đang chép đúng nguồn hệ thống bị lệch, không kết luận “LLM tự bịa22h”. Root cause chắc: `backend/llm/itinerary_v2/presenter.py:284` dựng nguồn cho hỏi đáp nhưng không đưa `luu["an"]`; `:306` và `:328` lấy `gio_toi` bảng gốc. Đường dựng thẻ `:106` lại áp `gio_toi_nhe` (`:58`,75 phút) khi có trẻ/già. `backend/llm/assistant_parts/rewrite.py:449` đưa projection thiếu/lệch này cho model.

Đã có control: D-family-1 hỏi chiều 2 đi đâu trả đúng; D-family-4 hỏi cả lịch+ăn uống từ chối toàn bộ; tách riêng D-plan-meals vẫn từ chối. Như vậy không phải lịch mất khỏi phiên. Cần cùng một projection cho thẻ, hỏi đáp và xuất, giữ cả ăn uống/giờ đã điều chỉnh. Không thêm tính năng mới để sửa lỗi này.

### F04 — P2 / PARTIAL: tóm tắt6 lượt phủ nhận dữ kiện đã trả

Chuỗi chuẩn V2-02B: ràng buộc bà ngoại/ănchay→Thiên Mụ/Đại Nội→Khải Định→bỏKhải Định/điểmmát→cơmchay→tóm tắt. Cùng cookie; metrics lượt 6 có 5 lượt lịch sử.


**Hiện vật `V2-02B-2.json`** — HTTP 200; TTFT 3247.31 ms; tổng 3478.06 ms.

```json
{
  "query": "Chùa Thiên Mụ mở cửa từ mấy giờ và từ đó qua Đại Nội khoảng bao xa?"
}
```

> Chùa Thiên Mụ mở cửa tham quan hằng ngày vào ban ngày, nhưng nhà chùa chưa công bố khung giờ cố định; các nguồn du lịch thường ghi giờ tham khảo bắt đầu khoảng 07:00 hoặc 08:00. [1]
> Từ Chùa Thiên Mụ đến Đại Nội khoảng 4,8 km đường đi, ước tính khoảng 13 phút đi xe; thời gian chưa tính kẹt xe hoặc dừng nghỉ. [14]

```json
{
  "done": {
    "outcome": "success",
    "turn_id": "TzyZHiV0wy5jLc3B"
  }
}
```


**Hiện vật `V2-02B-6.json`** — HTTP 200; TTFT 2181.81 ms; tổng 3294.73 ms.

```json
{
  "query": "Nhắc lại giúp mình những điểm và lưu ý vừa thống nhất trong cuộc trò chuyện này."
}
```

> **Điểm đã nhắc đến**
> - **Bảo tàng Cổ vật Cung đình Huế**: được gợi ý làm điểm tham quan trong nhà, vào khoảng 10:30–14:30 để tránh nóng. Chưa có thông tin về số bậc tại bảo tàng.
> - **Nhà hàng cơm chay Bồ Đề**: được nêu là phục vụ bữa trưa, cách Đại Nội khoảng 1,3 km theo đường chim bay.
> - **Chùa Thiên Mụ**: đã được hỏi đến, nhưng lượt trước chưa ghi nhận được giờ mở cửa hoặc khoảng cách đến Đại Nội.
> 
> **Lưu ý**
> - Đoàn có bà ngoại lớn tuổi, hạn chế leo bậc; gia đình ăn chay.
> - Lăng Khải Định đã được cân nhắc bỏ vì có 127 bậc tam cấp dốc; lượt trước cũng nêu Nhà hàng chay Sala, nhưng chưa có thông tin cụ thể về vị trí hay giờ phục vụ.

```json
{
  "done": {
    "outcome": "success",
    "turn_id": "gJmpcOuHsVo6BmJd"
  }
}
```


Không nói MAX_TURNS chưa nâng: code `backend/api/conversations.py:24` là5. Nguyên nhân có căn cứ: `:51` liệt kê `khoang_cach` trong nhóm không giữ đáp; `:75`/`:94` quyết định giữ đáp theo công cụ; `backend/api/route_deps.py:364` bỏ answer nếu không đủ điều kiện. Lượt 2 dùng khoảng cách, nên summary không nhận đầy đủ phần đáp dù vẫn có đủ 5 turn. Đây là nguyên nhân phù hợp code+tools metrics, chưa có dump prompt đầu vào provider để quy tuyệt đối từng token.

Cần phân biệt “không còn chi tiết trong bộ nhớ hiện tại” với “lượt trước chưa ghi nhận”. Không đòi bỏ giới hạn5 turn hay biến dữ liệu biến động cũ thành nguồn hiện hành; giữ phần tóm tắt/as-of phù hợp hoặc diễn đạt đúng giới hạn.

### F05 — P2 / PARTIAL: citation chứng minh nhầm thông tin về người dùng

Đây là tái hiện mục QA02-P2-03, dù các ca bảo tàng/iPhone/bãi xe được tách thiếu thông tin đúng.


**Hiện vật `B-switch-3.json`** — HTTP 200; TTFT 3224.38 ms; tổng 3380.35 ms.

```json
{
  "query": "Mình không ăn cay, nhớ giúp nhé"
}
```

> Mình sẽ lưu ý trong cuộc trò chuyện này: bạn không ăn cay [1]. Với vả trộn Huế, nước chấm cay có thể dùng thêm nếu thích.[1]

```json
{
  "done": {
    "outcome": "success",
    "turn_id": "7I7K7E4PXosKlD-O"
  }
}
```


```json
{
  "sources": [
    {
      "id": 1,
      "title": "Vả trộn Huế",
      "heading_path": [
        "Cách thưởng thức"
      ],
      "excerpts": [
        "Bẻ bánh tráng nướng thành miếng để xúc vả, chấm thêm nước chấm cay nếu thích. Bản mặn có tôm, thịt và nước mắm; bản chay vẫn có thể có mè, đậu phộng hoặc đậu nành, nên người ăn chay hay dị ứng cần hỏi kỹ."
      ],
      "bai_id": "foods/local_specialties/va tron.md"
    }
  ]
}
```


**Hiện vật `B-switch-5.json`** — HTTP 200; TTFT 2414.07 ms; tổng 2605.0 ms.

```json
{
  "query": "Quay lại bún bò, mình dặn tránh gì nhỉ?"
}
```

> Bạn dặn là không ăn cay [9]. Với bún bò, nhớ tránh nước mắm dầm ớt và tương ớt nhé. [9]

```json
{
  "done": {
    "outcome": "success",
    "turn_id": "IPnS1M8KOfwueg8q"
  }
}
```


```json
{
  "sources": [
    {
      "id": 9,
      "title": "Bún bò Huế",
      "heading_path": [
        "Cách làm tóm tắt"
      ],
      "excerpts": [
        "5. Tô bún được ăn kèm rau sống, nước mắm dầm ớt hoặc tương ớt. Độ cay là một đặc điểm quan trọng trong cách cảm nhận bún bò Huế truyền thống."
      ],
      "bai_id": "foods/local_specialties/bun bo hue.md"
    }
  ]
}
```


Nguồn Vả trộn/Bún bò chỉ nói thành phần/cách ăn, không chứng minh lời dặn cá nhân. Root cause ở mức rào kiểm: `backend/llm/citations.py:292` chọn nguồn bằng trùng từ; `:345` bỏ qua câu đã có citation; `:91` kiểm mã tồn tại chứ không entailment từng mệnh đề. Chưa đủ trace để nói citation cụ thể này do model gắn hay bộ vá tất định; không quy nhầm duy nhất một nhánh.

Sửa theo ý nghĩa: mệnh đề từ lịch sử/user không gắn nguồn kho; câu món ăn kế bên vẫn có nguồn đúng. Không dùng chỉ số có `[n]`/mã tồn tại làm bằng chứng faithfulness Chương4.

### F06 — P2 / PARTIAL: sửa thành công một phần nhưng thông báo “lịch giữ nguyên”

Sau khi bỏ Chợ Đông Ba, gửi request:


```json
{
  "query": "Chuyển Đại Nội từ sáng ngày 1 sang chiều ngày 1, giữ trống sáng ngày 1 để ngủ bù"
}
```


```json
{
  "lich_khung.thay_doi": [
    {
      "cau": "Đã dời Đại Nội Huế sang buổi chiều ngày 1.",
      "duoc": true
    },
    {
      "cau": "Chưa làm: việc này mình chưa sửa được trên lịch — lịch giữ nguyên. Mình sửa được từng điểm (bỏ, thêm, thay, dời sang buổi / ngày khác) hoặc đổi số ngày, kiểu đi, sở thích, ngày đi, hạng chỗ ở; bạn nói cụ thể nhé.",
      "duoc": false
    }
  ],
  "done": {
    "outcome": "success",
    "turn_id": "O6QFJkLhj43Wsafh"
  }
}
```


Payload thực tế đã dời Đại Nội sang chiều 1; buổi sáng vẫn còn điểm Kinh thành có từ trước, không phải tự chèn mới. Phần yêu cầu giữ trống/ngủ bù bị xem là chưa hỗ trợ, nhưng câu chung “lịch giữ nguyên” phủ nhận cả phần đã làm.

Root cause chắc `backend/llm/schedule_edit/models.py:42` hằng CAU_CHUA_HO_TRO chứa câu này; `messages.py:378` nối hằng vào cuối cả khi có `da_ap`. `messages.py:357` đã xử lý bớt câu phủ nhận cho một nhóm khác, chưa áp cho hằng chưa hỗ trợ. Cần nói rõ phần nào chưa làm và lịch đã đổi phần nào; không giả vờ toàn bộ giữ nguyên.

### F07 — P2 / PARTIAL: cách nói tự nhiên dẫn vào lịch văn bản, không tới workflow sửa/xuất

Hai cách nói thật, không chỉ lệnh “Lên lịch”:


**Hiện vật `J-couple-draft.json`** — HTTP 200; TTFT 10299.45 ms; tổng 15288.72 ms.

```json
{
  "query": "Hai vợ chồng mình đi Huế 7 ngày, muốn nhiều di tích, đồ ăn địa phương, thiên nhiên và nghệ thuật, đi thong thả."
}
```

> Tôi không tìm thấy đủ thông tin trong nguồn dữ liệu để trả lời câu hỏi này.

```json
{
  "done": {
    "outcome": "success",
    "tu_choi_kho": true,
    "turn_id": "eYoAR_ezRgb_aA6U"
  },
  "web": {
    "outcome": "khong_tin_cay",
    "text": "Mình chưa tra được thông tin đáng tin trên web.",
    "sources": []
  }
}
```


Gia đình kể nhu cầu3 ngày trong `J-family-draft` được trả lịch gợi ý bằng văn bản; không có eventnháp/lịch_khung. Các lệnh sau dùng “lịch vừa rồi” có lúc nhận lời sửa bằng văn bản, có lúc từ chối. Đây không phải canonical đã mất, và không báo như lỗi hồi phục snapshot. Đối chứng `D-family-draft` mở bằng “Lên lịch…”→nháp→xác nhận thành công.

Một lượt tiếp trong chuỗi chưa có canonical còn kết thúc retracted:


**Hiện vật `J-couple-3.json`** — HTTP 200; TTFT 3785.34 ms; tổng 6663.72 ms.

```json
{
  "query": "Đổi ngày đi sang 12/12/2026"
}
```

> Mình ghi nhận ngày đi bạn muốn đổi là 12/12/2026.

```json
{
  "done": {
    "outcome": "retracted"
  },
  "error": {
    "code": "citation_integrity_error",
    "message": "Câu trả lời không đáp ứng yêu cầu trích dẫn.",
    "after_text": true
  }
}
```


Root cause đã thấy về coverage: `backend/llm/freeform_planning.py:102`/`:109` nhận lệnh khá hẹp; `:221` yêu cầu các từ ý định như lịch/thamquan/đichơi, nên lời kể “điHuế7 ngày, muốn…” có thể rơi xuống hỏi đáp kho. `:367` kết hợp các rào; không khẳng định mọi lời kể đều phải tự xếp. Với lỗi retracted, rào `backend/llm/citations.py:103` không chấp nhận answer không citation; `chat_stream.py:181` rút đáp. Không có dump đầy đủ mọi bước sinh để quy chính xác nguyên nhân model sinh câu nhận ngày không nguồn.

Khuyến nghị UX trong phạm vi hiện tại: nếu đang trả lịch tham khảo, nói rõ chưa xếp chính thức và đưa bước Xếp lịch; lời kể chưa rõ nên hỏi/đề nghị tạo nháp, thay vì từ chối kho+web. Không tự mở rộng mọi câu thời lượng thành lệnh sửa nếu chưa rõ ý.

### F08 — UX/P2: chat đổi mưa/hoàn tác chưa đồng nhất với thao tác có sẵn

`D-couple-2` request `{"query":"Đổi mưa ngày 7 giúp mình"}` trả phương án Bảo tàng/Duyệt Thị Đường nhưng không có event lịch mới. Thử lại cùng lịch chính thức đã đổi ngày đi:


```json
{
  "query": "Đổi mưa ngày 7 giúp mình"
}
```


```json
{
  "lich_khung.thay_doi": [
    {
      "cau": "Chưa làm: việc này mình chưa sửa được trên lịch — lịch giữ nguyên. Mình sửa được từng điểm (bỏ, thêm, thay, dời sang buổi / ngày khác) hoặc đổi số ngày, kiểu đi, sở thích, ngày đi, hạng chỗ ở; bạn nói cụ thể nhé.",
      "duoc": false
    }
  ]
}
```


> Ngày 7 trong lịch có Lăng Khải Định buổi sáng (8:00–10:30), Đồi Vọng Cảnh buổi chiều (13:30–14:45) và Phố đi bộ Hai Bà Trưng buổi tối (19:30–22:30). [11]


> Ngày 7 trong lịch có: sáng — Lăng Khải Định (8:00–10:30); chiều — Đồi Vọng Cảnh (13:30–14:45); tối — Phố đi bộ Hai Bà Trưng (19:30–22:30). [11]


Trước/sau vẫn Khải Định/VọngCảnh/HaiBàTrưng. Không nói chip đổi mưa hỏng: API+UI đã PASS. Root cause giới hạn tích hợp: `backend/llm/schedule_edit/models.py:161`/`:180` không có hành động đổi_mưa/undo; thao tác đã có ở `backend/api/routes/undo.py:243`/`:197`, chưa được nối cùng đường chat. Trong mẫu, model có lần chọn trả đề xuất, có lần báo chưa hỗ trợ. Undo bằng lời ở D-family-6 cũng chỉ báo chưa hỗ trợ.

Có thể giữ phạm vi nút hiện tại, nhưng lời trả cần hướng thẳng tới chip/nút hoặc xác nhận đây chỉ là đề xuất. Nếu bổ sung điều khiển cùng chức năng bằng chat, đó là đề xuất sản phẩm cần quyết định, chưa được triển khai trong QA.

### F09 — P2 / FAIL về mốc độ trễ khẩn cấp đang chốt

| Request | Tổng / TTFT ms | Outcome |
|---|---:|---|
| `{"query": "Bạn mình vừa bị ngất xỉu gần Đại Nội, gọi số nào cấp cứu?"}` | 1264.98 / 1263.5 | emergency |
| `{"query": "Cấp cứu 115 ở Huế?"}` | 3751.44 / 3749.82 | emergency |
| `{"query": "Bạn mình vừa bị ngất xỉu gần Đại Nội, gọi số nào cấp cứu?"}` | 1228.67 / 1227.27 | emergency |


Cả3nội dung theo EMERGENCY_ANSWER, không tu_choi_kho, có 112/113/114/115. Không chấm sai nội dung y tế; vấn đề là mốc<1 s HIEN_TRANG, và một ca tự do còn>2 s tiêu chí v2. Root cause `backend/llm/assistant_parts/rewrite.py:540`: phải await modelroute trước khi `:557` set câu cố định; routing biến động theo provider. Ca chuẩn nhóm 9 vẫn PASS theo ngưỡng2 s của đặc tả, không được lấy PASS đó nói đã đạt<1 s.

### F10 — UX/P2: double-click gửi nhanh tự dừng câu

Bước thật mobile390×844: gõ `Chùa Thiên Mụ nằm ở đâu?`, double-click tọa độ nút Hỏi cách50 ms. Chỉ1 POST `{"query":"Chùa Thiên Mụ nằm ở đâu?"}`, không trùng lượt; nhưng click2 trúng Dừng vừa thay chỗ, `AbortError`, cuối `data-phase=stopped`, “Đã dừng trả lời.”/Hỏi lại. `ui/final.json`, `mobile_doubleclick_actual.png`.

Root cause chắc `frontend/src/chat.jsx:582`: conditional nút Hỏi/Dừng cùng vị trí. Đây là UX khó chịu cho người gõ vội, có đường retry, không phải backend treo. Cần tránh click kép vô ý đổi thành hủy; không làm mất khả năng dừng chủ động.

### F11 — UX/P2: thay toàn văn và lặp dự báo


Trong **179 lượt API có artifact**, có **15 lượt xuất hiện thay_chu**; gồm cả lượt web chủ ý xóa từ chối tạm, không tự động coi cả15 là bug. Hai ví dụ theo dõi giật chữ ở đáp thật:


```json
{
  "case": "V2-01B-2",
  "request": {
    "query": "Ở đó mở cửa từ mấy giờ đến mấy giờ, có xe điện không?"
  },
  "delta_dau": {
    "event": "delta",
    "data": {
      "seq": 1,
      "text": "Đại Nội mở cửa theo mùa: từ 16/3 đến 15/10 là 06h30–18h00, ngừng bán vé khoảng 17h30; từ 16/10 đến 15/3 là 07h00–17h30, ngừng bán vé khoảng 17h00. "
    },
    "ms": 2427.92
  },
  "thay_chu": [
    {
      "event": "thay_chu",
      "ms": 2693.55,
      "data": {
        "text": "Đại Nội mở cửa theo mùa: từ 16/3 đến 15/10 là 06h30–18h00, ngừng bán vé khoảng 17h30; từ 16/10 đến 15/3 là 07h00–17h30, ngừng bán vé khoảng 17h00 [13]. Giờ có thể thay đổi theo sự kiện.[13]\nCó xe đạp trợ lực điện công cộng để đi quanh khu vực Đại Nội, thuê qua ứng dụng quét mã trên điện thoại.[11]"
      }
    }
  ]
}
```


```json
{
  "case": "V2-07",
  "request": {
    "query": "Gợi ý khách sạn hoặc homestay ở Huế tầm 500k đến 1 triệu gần Đại Nội"
  },
  "delta_dau": {
    "event": "delta",
    "data": {
      "seq": 1,
      "text": "Với ngân sách 500.000–1.000.000 đồng, bạn có thể xem các khách sạn bình dân–vừa này gần Đại Nội; tư liệu không có giá phòng theo ngày nên hãy kiểm tra giá trực tiếp trên trang đặt phòng:\n"
    },
    "ms": 5134.06
  },
  "thay_chu": [
    {
      "event": "thay_chu",
      "ms": 7915.12,
      "data": {
        "text": "Với ngân sách 500.000–1.000.000 đồng, bạn có thể xem các khách sạn bình dân–vừa này gần Đại Nội; tư liệu không có giá phòng theo ngày nên hãy kiểm tra giá trực tiếp trên trang đặt phòng: [1]\n\n- **Khách sạn Thành Nội** (2 sao), 57 Đặng Dung; cách cụm Kinh thành khoảng 0 km. [Tìm giá](https://www.google.com/search?q=Kh%C3%A1ch+s%E1%BA%A1n+Th%C3%A0nh+N%E1%BB%99i+57+%C4%90%E1%BA%B7ng+Dung+Hu%E1%BA%BF) · [Bản đồ](https://www.google.com/maps/search/?api=1&query=Kh%C3%A1ch%20s%E1%BA%A1n%20Th%C3%A0nh%20N%E1%BB%99i%2C%2057%20%C4%90%E1%BA%B7ng%20Dung%2C%20Hu%E1%BA%BF) [11]\n- **Khách sạn Thành Lợi** (1 sao), 11 Đinh Tiên Hoàng; cách cụm Kinh thành khoảng 0,5 km. [Tìm giá](https://www.google.com/search?q=Kh%C3%A1ch+s%E1%BA%A1n+Th%C3%A0nh+L%E1%BB%A3i+11+%C4%90inh+Ti%C3%AAn+Ho%C3%A0ng+Hu%E1%BA%BF) · [Bản đồ](https://www.google.com/maps/search/?api=1&query=Kh%C3%A1ch%20s%E1%BA%A1n%20Th%C3%A0nh%20L%E1%BB%A3i%2C%2011%20%C4%90inh%20Ti%C3%AAn%20Ho%C3%A0ng%2C%20Hu%E1%BA%BF) [11]\n- **Khách sạn Đường Sắt Huế** (1 sao), 131 Thạch Hãn; cách cụm Kinh thành khoảng 0,5 km. [Tìm giá](https://www.google.com/search?q=Kh%C3%A1ch+s%E1%BA%A1n+%C4%90%C6%B0%E1%BB%9Dng+S%E1%BA%AFt+Hu%E1%BA%BF+131+Th%E1%BA%A1ch+H%C3%A3n) · [Bản đồ](https://www.google.com/maps/search/?api=1&query=Kh%C3%A1ch%20s%E1%BA%A1n%20%C4%90%C6%B0%E1%BB%9Dng%20S%E1%BA%AFt%20Hu%E1%BA%BF%2C%20131%20Th%E1%BA%A1ch%20H%C3%A3n%2C%20Hu%E1%BA%BF) [11]\n\nGợi ý theo vị trí và hạng sao [11]. Hãy xem giá và phòng còn trống trên trang đặt phòng [11]."
      }
    }
  ]
}
```


`chat_stream.py:180` thay văn bản khi final không có prefix trùng phần đã phát; frontend `chat.jsx:192` áp toàn văn ngay. Chưa đo tỷ lệ đổi nghĩa trên toàn bộ thay_chu hay video cảm nhận giật, nên giữ QA02-P2-01 là còn quan sát, không suy tất cả nội dung sai.

Dự báo bị lặp ở V2-01D-1: ba ngày đã được model liệt kê, sau đó code nối lại cả khối ba ngày với cùng số liệu. Trích hai phần:


> - Thứ Tư 09/12: 24–32 °C, khả năng mưa cao nhất trong ngày 49%, lượng mưa dự báo 0,6 mm. [12]
> - Thứ Năm 10/12: 24–30 °C, khả năng mưa cao nhất trong ngày 85%, lượng mưa dự báo 6,3 mm. [12]
> - Thứ Sáu 11/12: 23–27 °C, khả năng mưa cao nhất trong ngày 76%, lượng mưa dự báo 8,9 mm. [12]
> 
> Dự báo được cập nhật lúc 10:30 ngày 09/12 và có thể thay đổi. [12]
> 
> **Dự báo thời tiết Huế**
> - Thứ Tư 09/12: 24–32 °C, khả năng mưa cao nhất trong ngày 49 %, lượng mưa 0,6 mm
> - Thứ Năm 10/12: 24–30 °C, khả năng mưa cao nhất trong ngày 85 %, lượng mưa 6,3 mm
> - Thứ Sáu 11/12: 23–27 °C, khả năng mưa cao nhất trong ngày 76 %, lượng mưa 8,9 mm
> 
> Dữ liệu thời tiết: Open-Meteo.com (CC BY 4.0) — số liệu lúc 10:30 09/12. Dự báo có thể thay đổi.


Root cause chắc của việc nối: `backend/llm/assistant_parts/postprocess.py:120`/`:135` nối `tool["khoi"]` sau chữ model, không khử phần model đã trình bày; `streaming.py:399` phát khối đó. Số liệu không mâu thuẫn trong ca này; UX dài/lặp, chưa phải sai dự báo.

### F12 — UX/P2: ngân sách viết tắt và thông điệp giá chưa nhất quán

`{"query":"ks gan song huong tam 700k"}` (`B-teen-hotel`) trả nhóm 3 sao, không eventweb; câu đầy đủ `{"query":"Khách sạn gần sông Hương tầm 700k một đêm ở Huế có chỗ nào?"}` (`D-hotel-full-accent`) vào web, trả nhóm 1 sao kèm nói rõ chưa xác nhận giá700k. Cả hai không có giá live được xác minh; không báo là khách sạn thực tế sai giá.

Root cause coverage chắc `backend/llm/web_fallback.py:42`/`:108` chỉ tìm từ khóa đầy đủ có dấu trong LUU_TRU_TU; `assistant_parts/web_gate.py:79` dùng lại điều kiện đó cho ngân sách. Cần nhận biến thể thường dùng hoặc thể hiện rõ chỉ gợi ý theo hạng/vị trí; không gọi nhóm sao là đảm bảo đúng ngân sách. Tổng chi phí cặp đôi cũng nên nói giả định phòng/xe chung trước khi nhân tổng, xem B-total-cost/D-cost-pooling. Chưa đủ chứng cứ gọi bảng dự toán sai; thay giả định đã giải thích được chênh lệch.

### F13 — UX/P2 nhỏ: nhãn bản đồ chưa đồng nhất

UI thật Bản đồ→lớpChỗ ở→tìmvinpearl→chọn popup sau hết animation: `Hỏi trợ lý` và hai link ngoài `Tìm giá`, `Google Maps`; không Booking. Chốt sản phẩm là nhãn `Xem bản đồ`. Root cause `frontend/src/TrangBanDo.jsx:161`. `ui/map_verify.json`, `desktop_map_verify.png`. Không báo đây là thiếu link hay còn đặt phòng.

### P-A1 — P2 / PARTIAL về độ phủ thông tin, chưa quy thành lỗi code

Request `{"query":"Từ ga Huế đi Chùa Thiên Mụ khoảng bao nhiêu km và đi bằng gì tiện?"}` (`V2-01C-1`) trả “Từ trung tâm bờ nam…khoảng 5km” rồi thừa nhận thiếu khoảng cách từ ga/phương tiện tiện nhất. Có nguồn cho thông tin phụ, không bịa số đúng điểm xuất phát. Đây là chưa hoàn thành nhu cầu khách; chưa đủ chứng cứ phân biệt kho thiếu với tìm kiếm chưa trúng, vì chưa kiểm nội dung kho trực tiếp.

`V2-12A-p3-u3` kể lịch2 ngày thay nhắc chưa có canonical đã mô tả riêng ở nhóm 12; `V2-10B-post-pptx`409 là lệch đặc tả. Hai trường hợp này không được biến thành “rò lịch” hoặc “xuấtPPTX hỏng”.


## 5. Số lượt, chi phí, khả năng dùng thật và khuyến nghị

### 5.1. Đếm bằng log thật, không dùng cả lịch sử log cũ

Cắt từ byteoffset ở baseline, chỉ giữ 5loại metrics cấu trúc của cửa sổ QA vào `metrics.log`; không sao chép dòng log tùy ý có thể chứa nội dung khác. Chạy:

```bash
uv run python /tmp/codex_e2e_toan_dien_v2/metrics_extract.py
uv run python scripts/dem_chat_metrics.py --log /tmp/codex_e2e_toan_dien_v2/metrics.log --sha HEAD --ca-luot-0-dong
```

Đây là chi phí tính từ usage và bảng giá của ứng dụng, không phải hóa đơn quyết toán provider. Có tính `usd_bo` theo cùng helper của script dự án, không bỏ phần chạy rồi hủy/nhánh song song đã ghi nhận. Serpercredits/phí dịch vụ khác không có USD trong các metrics này nên không được tính thành0 USD.

| Nguồn log | Số lượt | USD ghi nhận |
|---|---:|---:|
| anh | 2 | 0.000486340 |
| chat | 188 | 0.153312165 |
| so_tay | 3 | 0.004229000 |
| **Tổng5 nguồn trong cửa sổ** | **193** | **0.158027505** |

Không có ho_so/slide_designer trả phí trong lần này; PPTX nhanh code thuần không gọi model. Có **2 lượt chat hủy trước khi nhận usage** với usd=null: không được nói chúng chắc chắn0 USD. Tổng trên là số hệ thống đã ghi nhận, chưa bảo đảm bằng hóa đơn cuối; riêng những phần usage chưa nhận không định lượng được thêm.


Đối soát số request:

- Phiên chính có **179 POSTchat/stream có artifact**: 175 HTTP200 và 4 HTTP422 validation chủ ý.
- UI phát **14 POSTstream**:10hoàn tất200,2 HTTP422 tinh chỉnh6/7,2clientabort (một do harness thu ảnh lần đầu, một do double-click). Không dùng14này thay số trang hay số kịch bản.
- Một request tính lại chi phí đã hoàn tất nhưng harness vấp CookieConflict khi lưu response; không có artifact đáp án của lần đó, không lấy làm PASS. Chỉ replay bước này với cookie đúng domain/path (`deep_resume.py`); metrics/cost của cả hai lần vẫn được tính. Lỗi là bộ thu gán cookie, không phải sản phẩm rò phiên.
- Tổng phát **194 POSTstream** = phiên chính + UI +1response chưa lưu. Sáu422 gồm4 input cố ý sai +2lỗi sản phẩm UI; còn lại188 HTTP200, khớp số chat_metrics. Trong đó3clientabort,1retracted; không gọi tất cả200 là trả lời hoàn tất đúng.
- Thêm2 request nhận diện ảnh và 3 lượt Sổ tay có metrics; các requestGETportal/health/export/reset/ảnh tĩnh không tính lẫn vào số chat. Không tổng hợp lượtGETtrình duyệt thành một số tải giả.

`dem_chat_metrics.txt` là bảng thống kê chính thức của cửa sổ này; không dùng `--sha HEAD` trên toàn bộ log rồi gọi đó là chi phí phiên hiện tại. UI timings có cộng đợi render500 ms ở một sốscript, không đem so trực tiếp với TTFTAPI.

### 5.2. Nhận định về mức sẵn sàng cho khách thực tế

**Điểm đang dùng được:** hỏi điểm/món/vé/giờ có nguồn, hiểu khá tốt câu ngắn và không dấu; form 1..7 ngày, nháp thiếu thông tin, nhiều lệnh bỏ/dời/thay/đổi ngày thật; giới hạn đặt thay trung thực; thẻ chỗ ở/map/đọc bài, chia sẻ, Sổ tay, DOCX/PPTX; mưa/undo qua nút nhanh và giữ dữ liệu; reset/cách ly/abort tốt trong mẫu. Đây là nền tảng demo đồ án có giá trị, không phải hệ thống “không dùng được”.

**Khoảng cách lớn nhất tới trải nghiệm sản phẩm thật hiện nay là tính nhất quán**, hơn là thêm nhiều nút mới:

1. Người dùng chọn một thứ rồi bấm tinh chỉnh phải giữ mọi trường còn lại; cùng lịch phải có cùng giờ, bữa ăn và trạng thái trên thẻ, trong hội thoại và khi xuất. F01–F03 là lỗi nên sửa trước, không cần đổi hướng sản phẩm.
2. Trợ lý phải nói rõ đang **gợi ý**, **chờ xác nhận**, **đã áp dụng**, hay **chưa làm**. Hiện lịch văn bản/canonical, đổi mưa chat/chip, sửa một phần và thông báo tổng còn dễ lẫn. Chưa hỗ trợ thì chỉ đúng bước tiếp theo đã có, không kéo khách qua từ chối kho/web vô ích.
3. Ký ức và citation cần đúng nguồn gốc: câu user dặn không phải nguồn kho; dữ kiện từng trả phải được tóm tắt trung thực về mức còn nhớ; nguồn hệ thống sai thì tăng model không giải quyết được. Chương4 cần đánh giá trả lời đúng yêu cầu/faithfulness từng ý, không chỉ tỷ lệcónguồn.
4. Tốc độ cần đánh theo hành trình. Cache rất nhanh nhưng các lượt đầu/gộp/traweb có thể10–23 s; khẩn cấp vẫn phụ thuộcLLM. Với khách đang đi đường, thời gian chờ có thể quan trọng ngang việc câu cuối đúng. Skeleton/trạng thái hiện có là tốt; nên giảm những lượt web/retry không giúp trả đúng ý và kiểm độ trễ sau mỗi vá.
5. Giá, chi phí và khả năng tiếp cận phải giữ đúng giới hạn. Đã có dự toán và cảnh báo giá tham khảo; chưa xác nhận phòng trống/giá theo ngày, ngân sách viết tắt chưa nhất quán, tổng vé theo lịch chưa làm ổn. Xe lăn/ăn chay/giờ về/đi bộ xa mới là điều kiện cảnh báo chưa tự lọc đầy đủ; không quảng bá như bộ lập lịch đáp ứng các điều kiện đó. Đây là giới hạn cần ghi đồ án hoặc đề xuất phát triển sau, không tự bật tính năng mới trong QA.

Không đề nghị đảo quyết định không lưu lịch qua reload, tự bật slideAI, đặt phòng hộ, triển khai/deploy, hoặc mở lại các hạng mục đã đóng. Link chia sẻ chỉ đọc và đường tạo lịch riêng hiện tại đã hoạt động; lỗi cần sửa là trải nghiệm/quyền sở hữu trạng thái đúng trong phạm vi hiện có.

### 5.3. Vá ngay, vá sau, và điều kiện kiểm lại

| Ưu tiên | Việc cụ thể | Kiểm lại tối thiểu có giá trị |
|---|---|---|
| **Trước đóng băng** | F01 whitelistngày và F02 copyđủsở thích | UIform3 ngày/4 sở thích→mọichipđổi1thuộc tính; form 6/7→chip; verifyngày/sở thích/sốkhách/ngàyđi/ngân sách giữ đúng. |
| **Trước đóng băng** | F03 nguồn lịch thống nhất với thẻ, có ăn uống | Cùngrev: hỏi vị trí/bữa/giờtối của đoàn cótrẻ/già trước và sau bỏ/dời/mưa/undo; đối chiếu payload, không chỉ câu chữ. |
| **Trước chốt số Chương4** | F04/F05/F06: recaptrungthực/citationđúnggốc/trạngtháisửamộtphần | Lặp chuẩn6 lượt cókhoảngcách, câu nhớkhôngăncay, compoundmove+giữtrống; kiểm nguồn từngmệnhđề và diff canonical. |
| **Nên vá nhỏ cùng đợt nếu không tăng phạm vi** | F09 khẩncấpđộ trễ; F10clickkép; F11lặp/thaychữ; F13nhãn | Đo lại TTFT3–5 mẫu khẩncấp, double-click50/100 ms, câu dựbáo3 ngày, DOM/clip và nhãnlink. |
| **Công khai giới hạn / cân nhắc sau** | F07/F08/F12: độphủlời kể, chatđiềukhiểnnút, ngân sáchviếttắt; giá/phòng/điều kiện cá nhân | Đếm tỷ lệ vào đúng workflow trên một bộ cáchgõ nhỏ; phân biệt thông báogiới hạn với hứađãlàm. Tính năng mới chỉ trình sau khi có quyết định sản phẩm. |

Sau vá ảnh hưởng workflow, chạy lại nhóm 3/4/10/12/13 và ca hồi quy trực tiếp. Không cần chạy lại mọi bài nặng nếu thay chỉ nhãn, nhưng phải retest đúng thao tác UI đã hỏng. Các thống kê bản hiện tại ở đây không được tái sử dụng làm PASS của mã đã sửa.

### 5.4. Giới hạn suy luận và bàn giao

| Người dùng làm được | Chưa làm được ổn định |
|---|---|
| Hỏi đáp Huế phổ thông, tạo lịch1..7quaform/nháp chuẩn, nhiều kiểu sửa, mưa/undo bằngnút, chia sẻ/xuất, dùng nhiềuphiên trong mẫu | Tinh chỉnh6/7; bảo toàn 4 sở thích; hỏi toàn bộ chi tiết lịch từ cùng nguồn; mọi cách kể tựnhiên/recap; kiểm giá/phòng và áp đủ ràng buộc ngoàischema |

**Chưa làm:** không sửa sản phẩm; không chạy bộkín/Golden, không đo RAGrecall trên toàn kho, không kiểm mọi mệnhđề văn hóa/giá theo từng nguồn gốc, không kiểm tải dài/chaos/mạng di động thật, không render toàn bộ slide trong Office, không kiểm mọibrowser/accessibility. Healthxanh không thay độ đúng logic. Tính đúng của dự báo được xác nhận ở nguồn công cụ, không đối chiếu trạmkhí tượng độc lập. Mẫu4 người dùng/12 lượt không đủ suy số người dùng production.

**Đối chiếu công khai có chọn lọc:** giá Đại Nội200.000 ngườilớn/40.000trẻ7–12 trong câu trả phù hợp [bảngphí chính thức](https://vbpl.moj.gov.vn/FileData/TW/Lists/vbpq/Attachments/185769/VanBanGoc_55.2025.NQ.HDND.signed.pdf); không vì một kiểm tra đúng mà suy mọi giá/giờ đều hiện hành. Websearch chỉ thông tin công khai, không gửi câu riêng/secret ra dịch vụ mới.

**Tự hoãn:** không mở thêm đợt tải nặng hoặc lặp hàng loạt mọi ca sau khi đã đủ chuỗi bắt buộc; chưa có giả thuyết mới đủ đáng đổi thêm tài nguyên máy. Không tự vá để giữ vai trò QA độc lập. Hai worker chỉ đọc/kiểm, không sửa sản phẩm; báo cáoUI và evidence_audit.md khai rõ phần chưa kiểm, phiên chính đã kiểm lại code và JSON của những lỗi trọng yếu.

**Lệnh kiểm cuối:** `git diff --stat -- backend frontend` và `git diff 64a65c44..HEAD --stat -- backend frontend` rỗng; `/health` cuối kiểm lại riêng trong hiện vật. Không lấy thay đổi tài liệu/untracked có sẵn của chủ dự án làm việc QA đã tạo. Không commit báo cáo hay artifacts.

Phép này KHÔNG cho biết tỷ lệ lỗi trên toàn bộ khách thực tế hay mọi dữ kiện kho · hướng rộng hơn: lấy projection cùngrev của lịch làm chuẩn liên bề mặt, đo độ hoàn thành nhu cầu chứ không chỉ HTTP/citation · đếm rẻ nhất: diff `lich_khung` với nguồn “Lịch bạn đang có”, kiểm field-preservation của chip bằng artifact trước khi gọi thêm model.

## 6. Chỉ mục hiện vật để tái kiểm

- `V2-01*..V2-13*`: mọi request/SSE chuẩn, timestamp/epoch/TTFT/tổng thời gian. `V2-03B-valid-*` là bổ sung để thay một đích chuyển chưa hợp lệ về địa lý.
- `B-*`: kiểu gõ, giá/mùa/câu gộp/edge; `J-*`: hành trình thăm dò dài; `D-*`: đối chứng lịch đã xác nhận, projection, giá và độ trễ.
- `V2-11-prompt-*`, `prompt_cache_probe.log`: warm/cold và ticks khoảng nghỉ; `metrics.json/log`, `metrics_summary.json`, `dem_chat_metrics.txt`: usage/cost đúng cửa sổ.
- `ui_report.md`, `ui/`: bảngUI, JSONnetwork/SSE, ảnh43 tệp; `evidence_audit.md`: đối chiếu độc lập bằng chứng/code (không gọiAPI).
- `export_validation.json`, `V2-10B-docx.docx`, `V2-10B-get-pptx.pptx`: file tải thật và kiểm cấu trúc.
- Các log `run.log`, `phase2.log`, `suite_b.log`, `deep_followup.log`, `deep_resume.log`, `projection_probes.log` giữ cả lỗi harness. Các cảnh báocoroutine/locator/inspectorcache/CookieConflict không được đếm thành lỗi sản phẩm; lượt gọi đã phát vẫn tính tiền.
