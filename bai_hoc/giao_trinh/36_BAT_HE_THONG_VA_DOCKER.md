# Bài 36 — Bật hệ thống trên máy, và đóng gói triển khai (`01 → 05`)

*Cập nhật 10:15, ngày 10/12/2026 · khớp hệ thống hiện hành (**`75` tính năng mở, `10` tắt**, cấu hình nạp qua preset chuẩn, kho `269` bài / **`9.540` đoạn**, bảng điểm `65` mục; OpenAI `gpt-6-luna`; bộ triển khai **tiết kiệm cho gói AWS `$100` tín dụng** ở 5 tầng `01 → 05`: ảnh Docker gọn còn **`2,63 GB`** giảm từ `3,50 GB`, lớp lưu bền cục bộ **`SQLite WAL`** giữ lịch trình qua tắt/bật máy, sao lưu góp ý `0` dữ liệu cá nhân lên S3 lúc `22:55`, trần lượt mặc định **`200/IP` · `1.000/ngày`**, mở `/health` trước mật khẩu cửa vào, hỗ trợ dòng máy **AWS Free Plan** `c7i-flex.large` / `m7i-flex.large`, cặp lịch tự tắt `23:30` / tự bật `07:00`, và CloudWatch đo đủ nguồn chi phí OpenAI).*

**Bài trước đã biết:** trang web giao tiếp với máy chủ qua `26` điểm vào HTTP (`24` đường API + điểm kiểm tra sức khoẻ + trang chủ), tiêu đề bảo mật, giới hạn lượt và các cổng dữ liệu (bài 35); kho đổi thì phải cập nhật chỉ mục (bài 12); khoá và các thiết lập lúc chạy (bài 37).
**Bài này thêm:** cách bật cả hệ thống trên máy phát triển bằng một lệnh; Qdrant chạy trong hộp Docker; kiến trúc đóng gói **3 hộp** và lộ trình triển khai **5 bước (`01 → 05`)** lên máy chủ AWS (`SSM` giữ bí mật, `ECR Private` giữ ảnh, cửa vào `auth.caddy`, trần gói gửi vào và thiết lập mặc định của gói).

## Ý chính

- **Bật trên máy phát triển chỉ bằng một lệnh.** Lệnh kiểm tra lần lượt từ file bí mật, giao diện đã dựng, bản ghi chỉ mục, bật Qdrant chờ đủ **`9.540` đoạn**, kiểm tra cổng máy chủ, rồi khởi động FastAPI kèm khung log 5 phần tiếng Việt trên màn hình dòng lệnh. Thiếu bước nào, lệnh dừng ngay và in đúng một dòng chỉ cách sửa.
- **Trên máy phát triển, chỉ Qdrant chạy trong hộp Docker.** Hộp Qdrant ghim đúng một phiên bản ổn định, gắn thư mục lưu dữ liệu ra ổ đĩa và chỉ mở cổng nội bộ trên chính máy; máy chủ Python và model embedding chạy trực tiếp trên máy để sửa và thử nhanh.
- **Bộ đóng gói gồm 3 hộp ghép thành 5 tầng hạ tầng (`01 → 05`), ảnh gọn `2,63 GB`.** Ba hộp gồm **Caddy** (cửa vào HTTPS/HTTP3 + mở riêng `/health` cho kiểm tra sống từ ngoài trước mật khẩu bảo vệ toàn trang + giới hạn thân yêu cầu `12 MB`/`64 KB` + cắt nén cho SSE), **Ứng dụng** (`uvicorn` `--limit-concurrency 64`, 1 tiến trình, tách riêng giai đoạn cài đặt để bỏ nhị phân cài gói và bỏ lớp sao chép quyền `497 MB` trùng lặp giúp ảnh giảm từ `3,50 GB` xuống **`2,63 GB`**; chờ Qdrant báo xanh và có đủ đoạn mới mở cổng) và **Qdrant** (nạp ảnh chụp chỉ mục `9.540` điểm).
- **Lưu bền trạng thái cục bộ & vận hành tiết kiệm trên gói AWS `$100`:** khi chạy trên máy chủ có gắn thư mục lưu trạng thái quyền `0700`, ứng dụng tự ghi xuyên thấu hội thoại **`5` lượt**, lịch trình và bản hoàn tác xuống tệp **`SQLite WAL` cục bộ** (quy đổi đồng hồ chạy sang giờ thực, lưu JSON thuần không dùng định dạng nhị phân không an toàn, tuyệt đối không tải lên mây) để tắt/bật máy đêm hay nâng cấp bản mới không mất lịch trình đang mở; riêng nhật ký góp ý `0` dữ liệu cá nhân được lịch hệ thống tự nén đẩy lên S3 lúc `22:55` mỗi tối. Hạ tầng hỗ trợ sẵn máy **AWS Free Plan** (`c7i-flex.large` / `m7i-flex.large` — không bao giờ trừ thẻ khi hết tín dụng), cặp lịch tự tắt `23:30` / tự bật `07:00`, trần lượt phòng bảo vệ mặc định `200/IP` và `1.000/ngày`, cùng CloudWatch đo nguồn chi phí OpenAI.
- **Thiết lập an toàn mặc định của ứng dụng và gói đóng gói:** ở ứng dụng chính từ `08/12/2026`, **Sổ tay** đang mở còn **Hồ sơ theo chủ đề** đã tắt (`75` mở / `10` tắt), đồng thời PowerPoint dùng **bản thuần code (`~0,25 giây`, `0 đồng`)**. Riêng các script đóng gói triển khai vẫn giữ sẵn công tắc môi trường cho Sổ tay/Hồ sơ (cần đặt tắt Hồ sơ nếu muốn khớp y nguyên bản giao diện mới), và luôn ép tắt nhánh thiết kế slide AI. Mọi thao tác tạo hạ tầng thật trên AWS vẫn chờ chủ dự án duyệt riêng.

## Từ dùng trong bài

| Tên trong bài | Tên gốc | Nghĩa |
|---|---|---|
| Docker | **Docker** | nền tảng đóng gói và chạy ứng dụng trong các hộp cách ly đồng nhất giữa mọi máy |
| ảnh đóng gói | **container image** | gói hoàn chỉnh gồm mã chạy, thư viện và cấu hình tĩnh, sẵn sàng bật thành hộp |
| kho ảnh riêng | **Amazon ECR Private** | kho lưu giữ ảnh đóng gói riêng tư trên AWS, máy chủ EC2 kéo ảnh về theo thẻ commit |
| kho bí mật đám mây | **AWS SSM Parameter Store** | nơi lưu khoá OpenAI và các bí mật dạng mã hoá để máy chủ kéo xuống lúc triển khai |
| cửa vào | **Caddy reverse proxy** | hộp đứng ngoài cùng lo chứng chỉ HTTPS, mật khẩu cửa vào (`auth.caddy`), giới hạn gói và chuyển tiếp vào ứng dụng |
| kiểm tra sẵn sàng | **preflight** | lệnh rà nhanh các kết nối ngoài (OpenAI, Serper, thời tiết, bản đồ), Qdrant và tài sản nội bộ trước khi demo |

## Một lệnh bật trên máy phát triển

Trên máy phát triển, một lệnh duy nhất thực hiện tuần tự các chốt kiểm trước khi mở cổng `8010`:

| Bước | Kiểm gì | Khi không đạt thì báo gì |
|---|---|---|
| 1 | Tồn tại file bí mật `.env` (chỉ kiểm tồn tại, không đọc/in nội dung) | Yêu cầu đặt lại file bí mật |
| 2 | Giao diện React đã được dựng thành gói tĩnh | Yêu cầu chạy lệnh dựng giao diện |
| 3 | Có bản ghi chỉ mục của kho hiện hành | Yêu cầu dựng lại chỉ mục |
| 4 | Nếu cấu hình đang trỏ nhà cung cấp dự phòng cần file khoá riêng, kiểm tra đường dẫn tồn tại (với **`gpt-6-luna`** mặc định chỉ cần khoá trong `.env`) | Báo thiếu đường dẫn file khoá tương ứng |
| 5 | Bật hộp Docker Qdrant, chờ tối đa 30 giây tới khi đủ đúng **`9.540` đoạn** khớp bản ghi | Báo bật Docker Desktop hoặc báo lệch số đoạn để cập nhật chỉ mục |
| 6 | Kiểm tra cổng `8010`: nếu đang có máy chủ sẵn sàng thì dùng luôn, nếu kẹt máy chủ lỗi thì báo tắt trước | Yêu cầu tắt tiến trình đang chiếm cổng |
| 7 | Khởi động máy chủ FastAPI (bật log 5 phần tiếng Việt ở môi trường phát triển), chờ `/health` trả `200` tối đa 90 giây | In mã lỗi và trỏ tới file log tạm |

Khi đạt đủ, màn hình dòng lệnh in **"SẴN SÀNG — mở http://127.0.0.1:8010"**. Khi cần kiểm tra nhanh kết nối ngoài trước buổi báo cáo mà không đụng tới khoá bí mật hay chạy nặng, chạy thêm lệnh kiểm tra sẵn sàng để nhận trạng thái từng nguồn (`OK`, `SLOW`, `DEGRADED`, `BLOCKED`).

## Kiến trúc 3 hộp Docker và cửa vào bảo vệ

```mermaid
flowchart LR
  U["Người dùng<br/>HTTPS / HTTP3"] -->|"Mật khẩu cửa vào · 12 MB ảnh / 64 KB JSON"| C["Hộp Caddy<br/>tắt nén luồng SSE"]
  C -->|"Chuyển tiếp giữ kết nối 60s"| A["Hộp Ứng dụng<br/>1 tiến trình (giới hạn 64 luồng)"]
  A -->|"Kết nối nội bộ"| Q["Hộp Qdrant<br/>ảnh chụp 9.540 điểm"]
  A -->|"API trả chữ dần & tìm web"| O["OpenAI gpt-6-luna / thời tiết"]
```

Chi tiết ba hộp khi đóng gói thành một hệ thống chạy độc lập:

1. **Hộp Caddy (Cửa vào duy nhất mở ra mạng TCP `80/443` và UDP `443`):**
   - **Khoá cửa vào tách riêng:** cấu hình mật khẩu chung bảo vệ toàn bộ trang web được gắn chỉ đọc từ thư mục ngoài gói phiên bản, giúp nâng cấp hoặc lùi phiên bản ứng dụng mà không mất mật khẩu, đồng thời có thể gỡ tạm trong khoảng một phút sát giờ trình bày công khai.
   - **Trần kích thước yêu cầu:** đặt cứng tối đa **`12 MB`** riêng cho đường gửi ảnh và **`64 KB`** cho toàn bộ các đường JSON khác nhằm chặn tấn công làm đầy RAM.
   - **Tắt nén luồng SSE và gắn tiêu đề bảo mật:** loại trừ đường phát luồng chữ dần (Chat và các luồng xuất/tổng hợp nếu bật) khỏi bước nén để từng chữ chạy ra ngay không bị dồn cục; không ghi đè chính sách tài nguyên vì máy chủ ứng dụng tự gắn riêng cho trang thường và trang bản đồ.
2. **Hộp Ứng dụng (không mở cổng trực tiếp ra ngoài):**
   - **Đóng gói theo danh sách cho phép:** bộ sinh ngữ cảnh tự động đọc cấu hình và bản ghi chỉ mục tại đúng commit đóng gói để lấy đủ các bài kho đã băm cùng `11` bảng dữ liệu riêng tư; đường dẫn lạ nằm ngoài danh sách cho phép (câu kín, bộ câu chấm, bản sao lưu) bị chặn tuyệt đối trước khi dựng ảnh.
   - **Một tiến trình giữ giới hạn đồng thời:** chạy đúng **1 tiến trình** máy chủ Python với giới hạn `64` kết nối đồng thời, chờ tắt êm `15` giây, giữ kết nối `75` giây (khớp `60` giây phía cổng web để tránh rớt kết nối dở dang) và trần RAM `2 GB`. Phải chạy đúng 1 tiến trình vì cuộc trò chuyện, lịch trình phiên bản và bộ đếm giới hạn lượt nằm trong bộ nhớ của tiến trình đó.
   - **Kiểm tra sức khoẻ từ bên trong:** bộ kiểm tra Docker gọi điểm kiểm tra sức khoẻ mỗi 5 giây; máy chủ kiểm tra Qdrant (nhớ tạm `10 giây`) và chỉ trả `200` khi mọi thành phần lõi sẵn sàng, ngược lại trả **`503`** để cổng web và hệ thống giám sát phát hiện ngay.
3. **Hộp Qdrant (nội bộ, trần RAM `768 MB`):**
   - Ghim đúng mã băm phiên bản Qdrant; hộp Ứng dụng chỉ khởi động sau khi Qdrant đã khoẻ mạnh và có sẵn bộ sưu tập `9.540` điểm vector của toàn kho.

## Năm tầng triển khai chuẩn hoá (`01 → 05`)

Toàn bộ hạ tầng đưa lên đám mây được tổ chức thành 5 tầng độc lập, mỗi tầng có hướng dẫn và cấu hình riêng, tuyệt đối giữ nguyên thứ tự dựng và thứ tự phá ngược:

| Tầng | Nội dung chính | Chi tiết đáng chú ý |
|---|---|---|
| **01 — Nền tảng & Bí mật** | Quyền truy cập tách vai trò, kho S3 chứa ảnh chụp chỉ mục, kho ảnh riêng **Amazon ECR Private**, thông báo SNS, ngân sách cảnh báo và **SSM Parameter Store** | Khoá OpenAI, tìm web và khoá theo dõi nằm ở SSM dạng mã hoá; không đưa bí mật vào Git, ảnh Docker hay tệp trạng thái |
| **02 — Đóng gói & Đẩy lên** | Dựng ảnh nền tảng Linux chuẩn, chạy thử trọn gói ở máy, tạo gói có bảng kiểm băm, đẩy ảnh lên **ECR** và gói chỉ mục lên S3 | Script đóng gói có công tắc môi trường cho Sổ tay/Hồ sơ (trong cấu hình sản phẩm từ `08/12/2026`, Sổ tay mở còn Hồ sơ đã tắt) và luôn ép Thiết kế Slide về bản code **`0 USD`**; hỗ trợ kiểm rà lỗ hổng ảnh trên ECR |
| **03 — Mạng & Máy chủ** | Dựng mạng riêng, nhóm bảo mật (mở 80/443 TCP & 443 UDP; **đóng cổng SSH 22**, thao tác qua SSM), gắn địa chỉ IP tĩnh và máy ảo `EC2 t3a.medium`, kéo bí mật bằng script SSM, nạp `auth.caddy`, nạp **`9.540` điểm Qdrant** và chạy Docker Compose | Kiểm tra đủ chuẩn bị máy, kéo khoá từ SSM xuống file quyền `600`, và chạy kiểm tra sẵn sàng đạt `7/7 OK` ngay trên máy chủ |
| **04 — Giám sát & Quan sát** | Log tập trung CloudWatch Logs, agent đo CPU/RAM/Swap/Đĩa, 6 bộ lọc lỗi, 5 cảnh báo email qua SNS, bảng theo dõi tổng quan và lịch tự tắt ban đêm tuỳ chọn | Mặc định chạy 24/7 (cờ tự tắt ban đêm để sẵn dạng tuỳ chọn khi cần tiết kiệm) |
| **05 — Vận hành & Phá sạch** | Quy trình dừng/bật máy, nâng tạm cấu hình máy nếu cần, nâng cấp/lùi bản giữ nguyên `auth.caddy`, tắt/bật mật khẩu cửa vào trước buổi báo cáo, và phá sạch hạ tầng | Khi dọn hạ tầng bắt buộc phá ngược **`04 → 03 → làm rỗng S3 & ECR → 01`** rồi chạy script kiểm tra sạch tài nguyên để đưa chi phí về `$0` |

## Quyết định và lý do

1. **Vì sao dùng danh sách cho phép sinh tự động khi đóng gói thay vì danh sách chặn?** Bản thử đầu dùng danh sách chặn từng làm lọt tệp đánh giá và ghi chú nội bộ vào ảnh. Danh sách cho phép mặc định cấm hết, chỉ chép đúng các bài khớp bản băm chỉ mục và các bảng mà cấu hình hiện hành trỏ tới; gặp đường dẫn lạ là dừng ngay.
2. **Vì sao đóng gói ảnh qua Amazon ECR Private và kéo khoá qua SSM?** Repo GitHub để công khai nên không dựng ảnh tự động trên runner công khai (vì ảnh chứa `11` bảng dữ liệu du lịch riêng tư). Đẩy ảnh qua ECR Private giữ dữ liệu và tăng tốc kéo/lùi bản; tách khoá vào SSM giúp thay khoá bất kỳ lúc nào mà không phải dựng lại ảnh.
3. **Vì sao bản đóng gói tách công tắc cho Sổ tay/Hồ sơ và luôn ép tắt Slide Designer AI?** Sau khi có bộ nhớ máy chủ `0 USD` khi tải lại cùng phiên, khoá chống gọi trùng, trọng số giới hạn lượt (`10` và `8`) và khoá `2` lượt xuất `.docx` đồng thời, phần Sổ tay đã đủ an toàn để mở, còn **Hồ sơ theo chủ đề** sau đó đã được chủ dự án rút khỏi ứng dụng chính từ `08/12/2026` để giao diện gọn nhẹ (bài 44); script đóng gói vẫn giữ sẵn công tắc để điều chỉnh nhanh khi đóng bản triển khai. Trong khi đó, bản thiết kế slide bằng code chạy dưới `1` giây ở mức `0 USD` đã đủ rõ đẹp và ổn định nên gói triển khai ép tắt nhánh AI để tránh tốn phí không cần thiết.

## Nếu… thì sao

| Nếu | Hệ thống làm gì | Người vận hành làm gì |
|---|---|---|
| Docker Desktop chưa chạy khi bật ở máy | Lệnh bật dừng ở bước 5 | Bật Docker Desktop rồi chạy lại lệnh bật |
| Chỉ mục có số đoạn khác `9.540` | Lệnh bật dừng ở bước 5 báo lệch | Chạy lệnh cập nhật chỉ mục (cần tắt máy chủ trước) rồi bật lại |
| Khởi động lại hộp Ứng dụng trên máy chủ | Phiên bản lịch, cuộc trò chuyện và bộ nhớ Sổ tay trong RAM làm mới sạch (trừ phần đã ghi xuống `SQLite WAL` nếu bật lưu bền); Qdrant vẫn giữ nguyên `9.540` điểm trên ổ gắn ngoài | Không khởi động lại ứng dụng giữa lúc đang thuyết trình hoặc chấm bài |
| Muốn gỡ mật khẩu cửa vào ngay trước buổi bảo vệ | Sửa `auth.caddy` và khởi động lại riêng hộp Caddy (khoảng 1 phút), không chạm hộp Ứng dụng hay Qdrant | Bật lại sau buổi trình bày nếu cần giới hạn truy cập |
| Phá tầng 01 trước khi phá tầng 03 | Máy chủ tầng 03 mất quyền kết nối SSM trong khi vẫn đang chạy tính tiền | Luôn thực hiện đúng thứ tự phá ngược **`04 → 03 → rỗng S3 & ECR → 01`** |

## Dễ nhầm

- **"Cả hệ thống chạy trong Docker trên máy phát triển."** Sai: ở máy phát triển chỉ Qdrant chạy trong hộp Docker; máy chủ FastAPI và model embedding chạy thẳng trên máy để thử nghiệm nhanh. Gói 3 hộp là dành cho chạy khép kín và triển khai máy chủ ngoài.
- **"Đưa lên mạng phải bật y nguyên cả Sổ tay và Hồ sơ."** Hồ sơ theo chủ đề đã được tắt ở ứng dụng chính từ `08/12/2026` (bài 44), chỉ còn Sổ tay mở; bộ script đóng gói vẫn giữ công tắc bật/tắt bằng biến môi trường (`=0` để tắt nếu cần) nhưng khi đóng gói theo giao diện mới cần kiểm lại hai cờ này trong file cấu hình đầu ra.
- **"Bộ hạ tầng `01 → 05` đã dựng sẵn trên AWS."** Chưa: toàn bộ script, hướng dẫn và Terraform đã hoàn chỉnh và kiểm tra ở máy; việc cấp phát tài nguyên thật trên AWS chỉ chạy khi chủ dự án quyết định triển khai.

## Câu hỏi tự kiểm

<details>
<summary>1. Vì sao không được chạy nhiều worker Uvicorn cùng lúc trong hộp Ứng dụng?</summary>

Vì cuộc trò chuyện, lịch trình đang chỉnh sửa, bộ nhớ JSON của Sổ tay/Hồ sơ và bộ đếm giới hạn lượt nằm trong RAM của đúng tiến trình đó. Chạy nhiều tiến trình song song khiến hai yêu cầu liên tiếp rơi vào hai vùng nhớ khác nhau và làm mất lịch, sai bộ đếm.

</details>

<details>
<summary>2. Caddy làm ba việc bảo vệ gì ngay tại cửa vào trước khi gọi tới FastAPI?</summary>

Caddy kiểm tra mật khẩu cửa vào từ file tách riêng (`auth.caddy`), chặn kích thước thân yêu cầu quá **`12 MB`** (ảnh) hoặc **`64 KB`** (JSON/khác), và tắt nén trên các đường phát luồng SSE để chữ hiện ra từng mẩu ngay lập tức.

</details>

<details>
<summary>3. Vì sao không được phá tầng 01 trước tầng 03 khi dọn sạch hạ tầng AWS?</summary>

Vì tầng 03 dùng vai trò IAM và điểm kết nối thuộc tầng 01 để điều khiển qua SSM. Phá tầng 01 trước làm mất đường quản trị máy EC2 trong khi máy vẫn chạy tốn phí. Thứ tự bắt buộc là `04 → 03 → làm rỗng S3 & ECR → 01`.

</details>

<details>
<summary>Nguồn (để giữ bài đúng — anh không cần đọc)</summary>

- Lệnh bật trên máy phát triển & khung log 5 phần: `scripts/bat_he_thong.sh`, `backend/core/debug_trace.py`, `backend/ops/preflight.py`, `backend/ops/live_smoke.py`.
- Kho & Qdrant `9.540` đoạn: `docker-compose.yml` (local Qdrant `127.0.0.1:6335:6333`), `backend/config/settings.yaml`.
- Quy trình triển khai `01 → 05`: `deploy/README.md`, `deploy/00_KIEN_TRUC_VA_CHON_CONG_NGHE.md`, `deploy/HUONG_DAN_AGENT_DEPLOY.md`.
- Tầng 01 & 02 & 03 & 04 & 05: `deploy/01_nen_tang_va_bi_mat/`, `deploy/02_dong_goi_va_day_len/`, `deploy/03_mang_va_may_chu/`, `deploy/04_giam_sat_va_quan_sat/`, `deploy/05_van_hanh_va_pha_sach/`.
- Chi tiết đóng gói & Docker & Caddy:
  - `deploy/02_dong_goi_va_day_len/docker/Caddyfile` (`max_size 12MB` cho `/api/anh/ung_vien`, `64KB` cho các đường khác, `import /etc/caddy/auth.caddy`, `encode @nen zstd gzip` loại trừ `/api/chat/stream /api/so_tay /api/ho_so`).
  - `deploy/02_dong_goi_va_day_len/docker/compose.yml` (`uvicorn api.app:app --limit-concurrency 64 --timeout-graceful-shutdown 15 --timeout-keep-alive 75`, healthcheck `/health` `status == 'ok'`, collection mặc định `hue_full_corpus_7a2_e5_small_384`, `HUE_AUTH_CADDY`, `hue.khoa.env`).
  - `deploy/02_dong_goi_va_day_len/docker/dong_goi.sh` & `thu_o_may.sh` (`MO_SO_TAY_HO_SO=${HUE_MO_SO_TAY_HO_SO:-1}`, ép `slide_designer_cfg.use_llm: false`, kiểm `yaml.safe_load` với `provider: openai`).
  - `deploy/02_dong_goi_va_day_len/docker/dung_ngu_canh.py`, `keo_bi_mat_ssm.sh`, `day_ecr.sh`.
- Kiểm thử & đường `/health`: `backend/api/health.py` (`QDRANT_PROBE_TTL_S = 10.0`, HTTP `200`/`503`).
- Đồng bộ `10/12/2026` (`main @ eb0122b1`, `0 USD`): cập nhật `75` mở / `10` tắt (`backend/core/settings_loader.py` + `backend/config/settings.yaml` với `ho_so_chu_de: false`, `slide_designer_cfg.use_llm: false`), `MAX_TURNS = 5` (`backend/api/conversations.py`), `26` điểm vào HTTP (`24` đường API gồm `POST /api/lich/doi_mua` + `/health` + `/`), và ghi chú phân biệt script đóng gói (`HUE_MO_SO_TAY_HO_SO:-1` trong `deploy/02_dong_goi_va_day_len/docker/dong_goi.sh`) với cấu hình sản phẩm hiện hành (`ho_so_chu_de: false`).

</details>
