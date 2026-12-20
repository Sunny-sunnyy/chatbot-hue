---
name: tao-anh-nano-banana-3-flow
description: Dùng khi cần tạo hoặc làm mới bộ ảnh mỹ thuật, ảnh Hero, banner, thẻ danh mục, ẩm thực, kiến trúc/di sản, ảnh nền Sáng↔Tối hoặc keyframe đầu vào cho video bằng Nano Banana 3 (0 credit, xuất 2K) qua MCP Google Flow. Cho quy trình Style Anchor 1 câu, văn xuôi tự nhiên 2–4 câu, tránh từ nhạy cảm/xám buồn/chữ rác, chừa túi chữ thoáng Light & Dark, cổng kiểm chứng ảnh thật địa lý–kiến trúc (reference_images), mẹo tải gốc qua flow_assets/flow_download và cổng kiểm mắt trước khi dựng HTML duyệt 3 cột (duyet_media.html). Tuyệt đối cấm built-in image-generator; tạo video lặp từ ảnh đã duyệt ⇒ tao-video-omni-flash-flow.
---

# Tạo ảnh bằng Nano Banana 3 qua MCP Google Flow

Skill thực chiến, dùng lại được cho mọi dự án web, slide hoặc sản phẩm cần bộ ảnh đồng nhất, sắc nét và tốn **`0` credit** qua MCP Google Flow.

## 1. Phạm vi, chi phí & phân quyền

- **Mô hình:** **Nano Banana 3 (`0` credit, bản gốc đã đạt 2K)** qua công cụ MCP Google Flow (`flow_generate`).
- **Luôn khóa chi phí:** truyền **`max_credits: 0`** trong mọi lượt gọi tạo ảnh tĩnh.
- **Tuyệt đối cấm:** không dùng built-in `image-generator`; không chuyển sang gọi API SDK khác khi dự án quy định đi qua MCP Google Flow.
- **Lưu ý phân quyền trong `/swarm`:** worker thường **không** có quyền gọi MCP `flow` trực tiếp — phiên điều phối gọi `flow_generate` / `flow_assets` trực tiếp, hoặc cấp quyền rõ trước khi giao việc.
- **Ranh giới kho public:** lưu toàn bộ ảnh nháp, `manifest.json` và trang duyệt HTML trong **thư mục duyệt riêng ngoài git**; không commit tệp nháp, đường dẫn máy cá nhân, email/tài khoản hay ID dự án Flow.

## 2. Đầu vào cần chốt trước khi sinh ảnh

1. **Bảng slot đầy đủ:** mã/tên tệp · nơi hiển thị (Hero, banner, thẻ, keyframe video) · `aspect_ratio` (truyền bằng tham số công cụ) · vùng thoáng cần chừa cho chữ đè trên cả Light mode và Dark mode · vùng an toàn nếu ảnh dùng chung ở nhiều khung cắt khác nhau.
2. **Một hướng thẩm mỹ duy nhất:** không trộn ảnh chụp tả thực với tranh vẽ tay trong cùng bộ ảnh giao diện (dễ bị lệch phong cách khi nâng cấp lên video).
3. **Danh sách lỗi cũ (nếu làm lại):** ghi rõ các ảnh bị xám buồn, sai tỷ lệ vật lý, có chữ rác hoặc biểu tượng sai để chặn ngay từ prompt.

## 3. Quy tắc viết prompt chuẩn

### 3.1. Style Anchor 1 câu (giữ cố định cho cả đợt)

Soạn **1 câu Style Anchor duy nhất** gồm: thể loại/chất ảnh + vật liệu đặc trưng + bảng màu + hướng sáng + khóa chất lượng sạch. Giữ nguyên câu này cho mọi slot trong đợt, chỉ thay phần chủ thể và thời điểm:

```text
[Style & genre] of [setting/subject domain] bathed in [lighting & color temperature], featuring [2–3 concrete materials & textures], [accent & shadow colors] — crisp natural lens texture, vibrant welcoming warmth, zero grey gloom, zero readable text or watermarks.
```

### 3.2. Văn xuôi tự nhiên 2–4 câu

- Viết theo mạch: **`[Chủ thể & hành động] + [Bối cảnh & vật liệu cụ thể] + [Bố cục, vị trí chủ thể & vùng thoáng] + [Ánh sáng & bề mặt sạch]`**.
- Ưu tiên tả **thứ bạn MUỐN có** thay vì liệt kê dài thứ không muốn (ví dụ: `"calm empty stone courtyard in crisp morning sunlight"` thay cho `"no cars, no crowds, no grey sky"`).
- Đặt thông số khung hình (`aspect_ratio`) vào **tham số công cụ**, không lặp `"16:9 widescreen image"` trong câu prompt.
- Ngôn ngữ: prompt tiếng Anh thường cho độ bám chỉ dẫn ổn định hơn; chỉ giữ chữ ngôn ngữ đích trong dấu ngoặc kép `"` khi thực sự bắt buộc phải hiển thị chữ trên ảnh.

### 3.3. Danh sách từ & bẫy phải tránh

| Nhóm bẫy | Không dùng | Thay bằng / cách xử lý |
| :--- | :--- | :--- |
| Nhồi từ khóa (*keyword soup*) | `4k, 8k, masterpiece, ultra realistic, trending...` | Mô tả ánh sáng, ống kính và chất liệu thật bằng câu tự nhiên |
| Kéo màu xám xịt, lạnh buồn | `moody`, `overcast`, `heavy fog`, `desaturated`, `somber`, `solitude`, `rainy grey` | `luminous golden light`, `warm amber lantern glow`, `sapphire twilight sky`, `clear crisp air` |
| Ô caro giả nền trong suốt | `"checkerboard"` (mô hình hay vẽ thẳng ô caro xám–trắng) | Bỏ hoàn toàn từ `"checkerboard"` |
| **Từ nhạy cảm gây vẽ biểu tượng sai** | `"yin-yang"` khi định tả *ngói âm dương* (dễ kích hoạt biểu tượng Thái Cực lên mái/cổng) | **`"curved ribbed terracotta roof tiles"`** hoặc **`"glazed ceramic roof tiles"`**; tự rà mọi từ đa nghĩa văn hóa/hình học trước khi chạy |
| Mưa/khói/tia nước đông cứng (nếu sẽ làm video) | Vẽ vạch mưa trắng cứng hoặc đốm khói đặc trong ảnh gốc | Giữ không khí trong, chỉ tả mặt đá ướt phản chiếu đèn hoặc độ bóng đồ nóng — để mô hình video tự tạo chuyển động thật |
| Chữ rác, biển hiệu lỗi | Cận bảng hiệu/băng rôn không khóa bề mặt | `"plain woodwork and ornamental banners with no readable lettering, no logos, no circular emblems, no watermarks"` |

### 3.4. Chừa túi chữ thoáng (Open Copy Pocket) cho Light & Dark

Với ảnh Hero, banner hoặc nền có tiêu đề/ô tìm kiếm đè lên:
- Đặt chủ thể chính lệch sang một phía (ví dụ nửa phải `55%–88%`), giữ **nửa trái và bầu trời phía trên thoáng, chân trời thấp** để lớp phủ scrim + chữ đọc rõ ở cả chế độ Sáng và Tối.
- Nếu khung hiển thị ngang rất dẹt hoặc dùng chung `4:3` ↔ `16:9` ↔ `1:1`, ghi rõ vị trí chủ thể nằm gọn trong vùng an toàn giữa khung.

### 3.5. Đổi sáng Sáng ↔ Tối giữ nguyên góc máy

Không sinh 2 ảnh độc lập từ văn bản cho cùng một cảnh Sáng/Tối. Sinh ảnh ban ngày trước, sau đó truyền ảnh đó làm **`ref`** và chỉ yêu cầu chỉnh ánh sáng:

```text
Use the attached image as the exact camera position, architecture, and framing. Keep every structure, horizon, and foreground element unchanged. Change only the lighting from crisp golden morning daylight to warm amber lantern-lit twilight under a deep sapphire sky. Vibrant inviting warmth, not pure black or murky, no text, no watermarks.
```

### 3.6. Nhân vật & đám đông

Đặt người ở cự ly trung–xa (*medium-to-far distance*), tư thế tự nhiên không tạo dáng cứng (*candid unposed posture*), hạn chế cận cảnh gương mặt đám đông sát ống kính để tránh méo chi tiết.

### 3.7. Cổng bắt buộc: kiểm chứng ảnh thật & tính đúng địa lý/kiến trúc (`reference_images`)

Với mọi công trình, di tích hoặc địa danh có thật, **tuyệt đối không để AI tự ghép bố cục giả tưởng từ text**:
- **Bắt buộc mở ảnh chụp thật** của công trình/địa danh đó để đối chiếu trước khi chốt prompt (và trước khi dựng HTML duyệt), đồng thời truyền ảnh thật vào **`reference_images: [abs_path]`** khi vẽ lại hoặc dựng từ đầu.
- **Ví dụ đặc trưng di tích Huế cần khóa bằng ảnh thật:**
  - **Ngọ Môn – Kỳ Đài – Phu Văn Lâu – sông Hương:** giữ đúng khoảng cách thực địa (đường phố, công viên, Hộ Thành Hà, quảng trường ở giữa — không dính sông sát chân Ngọ Môn).
  - **Điện Thái Hòa:** đúng **1 tầng mái kép (*trùng thiềm điệp ốc*)** kèm Sân Đại Triều Nghi phía trước (không vẽ thành nhà lầu 2 tầng có lan can).
  - **Cửu Đỉnh:** đúng **9 đỉnh đồng** trước Thế Tổ Miếu (không đặt 2 đỉnh đối xứng trước cổng Ngọ Môn giả tưởng).
  - **Cầu Trường Tiền:** đúng **6 vài 12 nhịp** thép khi lấy trọn hai bờ sông.
  - **Chùa Thiên Mụ:** tháp Phước Duyên **7 tầng** đặt cao trên **đồi Hà Khê**, phía dưới là cổng Tam Quan, **2 nhà bia lục giác** và trục đường ven sông.
- **Các lỗi thực tế đã bắt gặp ngày `20/12/2026` cần soi kỹ bằng mắt:** ghép sông sát Ngọ Môn, Điện Thái Hòa thành 2 tầng, Cầu Trường Tiền chỉ còn 3 vài, xích lô có khách và tài xế quay ngược chiều nhau, vật thể hiện đại/chi tiết thừa (điều hòa trắng trên tường cổ, dùi trống thừa), biểu tượng Thái Cực do từ `"yin-yang"`.

## 4. Quy trình thực chiến 5 bước

1. **Khóa khung chuẩn:** chốt 1 câu Style Anchor, bảng slot, tỷ lệ khung và kiểm tra tham số `max_credits: 0`.
2. **Soạn & rà prompt:** viết 2–4 câu tiếng Anh tự nhiên cho từng slot; rà nhanh danh sách từ cấm (`yin-yang`, `checkerboard`, từ kéo xám buồn, mưa/khói cứng).
3. **Sinh ảnh & tải an toàn (`3` nháp/slot, `0` credit):**
   - Gọi `flow_generate` với Nano Banana 3, `max_credits: 0`, đúng `aspect_ratio`; với địa danh/công trình có thật, luôn truyền **`reference_images: [abs_path]`** ảnh chụp thật.
   - **Mẹo thực chiến (đã kiểm chứng ngày `20/12`):** nếu `download_quality: "upscaled"` hay vướng lỗi giao diện `"Flow's tile menu did not open."`, ưu tiên **`download_quality: "original"`** (Nano Banana 3 vốn đã xuất `2K` ở bản gốc), hoặc dùng **`flow_assets` + `flow_download`** để tải trực tiếp tệp đã sinh mà **không cần vẽ lại**.
4. **Kiểm mắt 100% ảnh bằng `read_file`:** mở từng ảnh thật (không tin log thành công hay tên tệp), soát 6 điểm:
   - đúng bản sắc/kiến trúc và **đúng địa lý thực địa** khi đặt cạnh ảnh chụp thật (số tầng mái, số nhịp cầu, khoảng cách bờ sông/quảng trường, hướng ngồi người/xe);
   - không chữ rác, không ký tự/biểu tượng lạ (đặc biệt trên mái, cổng, bảng hiệu);
   - đúng tỷ lệ vật lý giữa các vật thể và không lọt chi tiết hiện đại/thừa (điều hòa, dùi trống thừa, vật trôi nổi);
   - không đường cắt/ghép thô, không ô caro, không vạch mưa/khói vẽ cứng;
   - đủ tương phản và vùng thoáng chữ ở cả Light mode lẫn Dark mode;
   - ghi nhận dấu ngôi sao mờ góc dưới phải (nếu có) để cắt nhẹ ~5% ở khâu hậu kỳ xuất ảnh/video.
5. **Dựng cổng duyệt HTML (`duyet_media.html`):** ghi `manifest.json` và trang duyệt bố cục **3 cột: Ảnh cũ → Ảnh thật đối chiếu → Ảnh mới** (đặt trong thư mục duyệt ngoài git), có: công tắc giả lập lớp phủ scrim + chữ tiêu đề Light/Dark cho Hero/banner, nút chọn phương án `v1/v2/v3`, chip ghi chú sửa nhanh và nút xuất Markdown/JSON. **Chỉ tích hợp hoặc chuyển sang dựng video khi chủ dự án đã chốt ảnh.**

## 5. Xử lý nhanh lỗi thường gặp

| Triệu chứng | Nguyên nhân thường gặp | Cách sửa 1 dòng |
| :--- | :--- | :--- |
| Lỗi `"Flow's tile menu did not open."` khi tải | Gọi `download_quality: "upscaled"` kẹt menu UI của Flow | Chuyển sang `download_quality: "original"` (vẫn đạt `2K`), hoặc dùng `flow_assets` + `flow_download` tải trực tiếp không cần vẽ lại |
| Sai địa lý/kiến trúc (số tầng mái, số nhịp cầu, ghép sát sông) | Sinh địa danh thật chỉ từ text | Mở ảnh chụp thật đối chiếu và truyền vào `reference_images: [abs_path]` |
| Mái/cổng xuất hiện biểu tượng Thái Cực lạ | Có từ `"yin-yang"` trong prompt | Đổi thành `"curved ribbed terracotta roof tiles"` |
| Ảnh xám xịt, lạnh lẽo, buồn | Prompt chứa `moody`, `overcast`, `heavy fog`, `desaturated`, `rainy grey` | Xóa từ buồn; thay bằng ánh nắng vàng ấm / đèn hổ phách + nền trời chàm sâu |
| Bản Sáng và Tối thành 2 địa điểm khác nhau | Sinh 2 ảnh độc lập từ text | Truyền bản Sáng làm `ref` và chỉ yêu cầu đổi ánh sáng |
| Chữ giao diện khó đọc trên ảnh nền | Quên chừa túi chữ thoáng | Thêm câu giữ nửa trái/bầu trời trên sáng thoáng, chân trời thấp |
| Có ô caro xám–trắng giả trong suốt | Prompt nhắc từ `"checkerboard"` | Bỏ hẳn từ `"checkerboard"` |

## 6. Checklist trước khi qua bước video / tích hợp

- [ ] Toàn bộ lượt gọi đều khóa `max_credits: 0` và dùng Nano Banana 3 (không dùng `image-generator`).
- [ ] Mọi công trình/địa danh có thật đã đối chiếu ảnh chụp thật và truyền `reference_images: [abs_path]` khi cần.
- [ ] Đã kiểm mắt 100% ảnh bằng `read_file` (không sót chữ rác, biểu tượng lạ, sai địa lý/hướng ngồi, chi tiết thừa hay sai tỷ lệ).
- [ ] Ảnh Hero/banner đã kiểm thử chữ đè trên cả Light mode và Dark mode.
- [ ] Ảnh làm `first_frame` video sạch vạch mưa/khói cứng và đúng tỷ lệ đích.
- [ ] Chủ dự án đã duyệt trên `duyet_media.html` (bố cục 3 cột: Ảnh cũ → Ảnh thật đối chiếu → Ảnh mới) trước khi chép vào thư mục public hoặc chạy `tao-video-omni-flash-flow`.
