---
name: tao-video-omni-flash-flow
description: Dùng khi biến ảnh keyframe đã duyệt thành video lặp nền web (ambient loop / hover card), video chuyển cảnh Sáng↔Tối hoặc phim ngắn trailer đa cảnh bằng Gemini Omni 1.2 Flash qua MCP Google Flow. Gồm bảng giá tránh bẫy 11–15s gấp đôi credit, bí kíp lặp mượt first_frame = last_frame bằng câu tự nhiên, khóa 1 cảnh liền mạch, kiểm khung đầu/giữa/cuối và hậu kỳ ffmpeg xuất cặp .mp4 (H.264) + .webm (VP9) kèm poster 0% giật khung. Tạo ảnh keyframe trước đó ⇒ tao-anh-nano-banana-3-flow.
---

# Tạo video lặp & trailer bằng Gemini Omni 1.2 Flash qua MCP Google Flow

Skill thực chiến, dùng lại được cho mọi dự án web, sản phẩm hoặc bản demo cần video nền lặp mượt, nhẹ trình duyệt và tối ưu credit qua MCP Google Flow.

## 1. Phạm vi, chi phí & phân quyền

- **Mô hình:** **Gemini Omni 1.2 Flash** qua MCP Google Flow (`flow_generate`).
- **Không dùng:** API SDK trực tiếp khi dự án đi qua MCP Flow; không dùng thẻ cũ đã ngừng hỗ trợ (`<FIRST_FRAME>`, `<LAST_FRAME>`, `<IMAGE_REF_N>`, `<VIDEO_REF_N>`, `[# Sources ...]`).
- **Lưu ý phân quyền trong `/swarm`:** worker thường **không** có quyền gọi MCP `flow` trực tiếp — phiên điều phối gọi `flow_generate` / `flow_assets` trực tiếp, hoặc cấp quyền rõ trước khi giao.
- **Ranh giới kho public:** video nháp, `manifest.json` và `duyet_media.html` để trong **thư mục duyệt riêng ngoài git**; không commit tệp nháp, đường dẫn cá nhân, email/tài khoản hay ID dự án Flow.

### Bảng giá & quy tắc chi phí cứng

| Cấu hình | Đơn giá | Quy tắc sử dụng |
| :--- | :---: | :--- |
| **`360p`** | **`1` credit/giây** | Chỉ dùng **chọn lọc** làm bản nháp kiểm chuyển động cho cảnh khó (mưa, lễ hội đông người, nhạc công, Hero chính) |
| **`720p`, `<= 10s`** (`1280×720` hoặc `720×1280`) | **`3` credit/giây** | Mức chuẩn sản xuất: loop nền **`5–8s`** (`15–24` credit/clip); cảnh trailer **`5–6s`** (`15–18` credit/clip) |
| **`720p`, `11–15s`** | **`6` credit/giây** | **CẤM sinh 1 clip dài `11–15s`** (đắt gấp đôi mà vẫn chỉ 1 góc máy). Cần video `15–30s` ⇒ chia nhiều cảnh `5–6s` rồi ghép bằng **`ffmpeg xfade`** |

- **Giới hạn kỹ thuật:** dùng đồng thời `first_frame` + `last_frame` hỗ trợ **`3s–10s`** (tối đa `6` ảnh tham chiếu).
- **Khóa ngân sách từng lượt:** luôn đặt `max_credits` đúng bằng chi phí dự kiến của clip đó (ví dụ `5s` ở `720p` → `max_credits: 15`; `8s` ở `720p` → `max_credits: 24`).

## 2. Quy tắc viết prompt video chuẩn

### 2.1. Bí kíp tạo video lặp mượt (Seamless Ambient Loop)

1. Truyền **cùng 1 ảnh keyframe đã duyệt vào cả `first_frame` và `last_frame`**.
2. Dùng câu liên kết tự nhiên (cấm thẻ `<FIRST_FRAME>`):
   ```text
   Use this image as both the starting frame and the final frame.
   ```
3. Khóa **1 cảnh liền mạch, không tự cắt góc quay**:
   ```text
   In a single continuous unbroken shot with a locked camera, ...
   ```
4. Chỉ mô tả **chuyển động tuần hoàn tại chỗ** quay về gần trạng thái đầu: gợn nước lăn tăn, ánh nắng/đèn lồng lấp lánh nhẹ, lá cây hoặc cờ lay theo gió, hơi nóng/khói mảnh bốc đều, mây trôi khẽ. **Không** cho vật thể lớn (thuyền, xe, người) băng ngang hẳn qua khung rồi biến mất vì sẽ giật khi lặp.
5. Chốt phủ định ngắn gọn ở cuối (kể cả khi web phát tắt tiếng `muted`, vẫn chặn `dialogue` để tránh nhân vật mấp máy môi):
   ```text
   No scene cuts, no camera jumps, no on-screen text, no subtitles, no logos, no dialogue.
   ```

### 2.2. Chuyển cảnh Sáng ↔ Tối (2 ảnh cùng góc máy)

Khi có 2 ảnh `ref` cùng góc máy (`first_frame` = bản Sáng, `last_frame` = bản Tối, `6–10s`):

```text
Use the first image as the starting frame and the second image as the final frame. In a single continuous unbroken shot with a locked camera, smoothly transition the lighting from [start lighting] to [end lighting]. Keep all structures, horizon, and framing completely steady while subtle water ripples and clouds move gently. No scene cuts, no camera jumps, no on-screen text, no subtitles, no logos, no dialogue.
```

### 2.3. Cảnh trailer đa nhịp (`5–6s`, không cần lặp)

- Chỉ truyền `first_frame` (mỗi cảnh `5–6s` = `15–18` credit ở `720p`).
- Chọn **một** chuyển động máy quay rất nhẹ cho mỗi cảnh: *ultra-slow steady forward glide*, *subtle lateral dolly slide*, hoặc *slow graceful pull-back* (không nhồi vừa zoom vừa xoay vừa nghiêng).
- Ghép các cảnh bằng `ffmpeg xfade` để kể mạch trọn vẹn `15–30s` rẻ hơn và sinh động hơn một clip `15s` duy nhất.

### 2.4. Sửa video có sẵn (khi cần chỉnh nhẹ)

Viết cực ngắn + `"Keep everything else the same."` để tránh mô hình vẽ lại toàn bộ khung hình.

## 3. Quy trình thực chiến 5 bước

1. **Cổng đầu vào:** chỉ chạy từ ảnh keyframe đã qua `tao-anh-nano-banana-3-flow` và đã được chủ dự án duyệt (sạch chữ rác, sạch biểu tượng lạ, không vẽ vạch mưa/khói cứng). Với cảnh khó, thử nháp `360p` (`1 cr/s`) trước khi chốt `720p`.
2. **Gọi `flow_generate`:** khóa `max_credits`, gắn đúng `first_frame` (+ `last_frame` = cùng ảnh nếu là loop). Nếu thao tác tải chất lượng cao trên giao diện Flow bị kẹt menu, ưu tiên tải bản gốc và kiểm tra lại tệp qua **`flow_assets`**.
3. **Kiểm mắt khung đầu / giữa / cuối:** dùng `read_file` kèm `VideoOptions` xem trực tiếp video thật (khung đầu, giữa, cuối và chuyển tiếp), soát 4 điểm:
   - không giật khung khi quay từ cuối về đầu;
   - không tự cắt sang góc quay khác;
   - không biến dạng kiến trúc, vật thể hoặc gương mặt;
   - không phát sinh chữ rác, logo, hiệu ứng khói/lửa lạ hay người mấp máy môi.
4. **Hậu kỳ `ffmpeg` chuẩn web (0% giật khung khi tải/hover):**
   - **Cắt nhẹ ~5% ngôi sao Gemini mờ góc dưới phải (nếu ảnh/video gốc còn dấu mờ):** áp dụng bộ lọc `crop=iw*0.95:ih*0.95:0:0,scale=1280:720` (giữ đúng tỷ lệ khung gốc; thay `1280:720` bằng kích thước đích nếu dùng tỷ lệ khác, hoặc crop đều 4 cạnh nếu muốn giữ tâm khung hình). **Luôn kiểm mắt khung sau crop** để chắc chắn không cắt mất chi tiết chính (mái tháp, mũi thuyền, mép đĩa đồ ăn).
   - Dùng **đúng ảnh keyframe gốc đã nén** làm `poster` (nếu đã crop video 5% thì crop ảnh `poster` theo **cùng hệ số `0.95`** để khớp từng pixel, không nháy hình khi tải/hover).
   - Xuất song song cặp `.mp4` + `.webm` không âm thanh (`-an`) cho video nền:

   ```bash
   # MP4 tương thích rộng (Safari, iOS, Chrome, phát ngay nhờ faststart; ví dụ kèm crop ~5% dấu góc dưới phải)
   ffmpeg -y -i raw_clip.mp4 -vf "crop=iw*0.95:ih*0.95:0:0,scale=1280:720" \
     -c:v libx264 -pix_fmt yuv420p -movflags +faststart -an out_loop.mp4

   # WebM nhẹ dung lượng (VP9)
   ffmpeg -y -i raw_clip.mp4 -vf "crop=iw*0.95:ih*0.95:0:0,scale=1280:720" \
     -c:v libvpx-vp9 -crf 33 -b:v 0 -an out_loop.webm
   ```

   - Với **trailer đa cảnh**, chuẩn hóa cùng kích thước (`1280x720`), cùng `fps`, `yuv420p` trước khi nối chuyển mờ `xfade` (ví dụ `duration=0.5`, mỗi `offset` = tổng thời lượng các cảnh trước trừ `0.5 × số mối nối`):

   ```bash
   ffmpeg -y -i s1.mp4 -i s2.mp4 \
     -filter_complex "[0:v][1:v]xfade=transition=fade:duration=0.5:offset=5.5,format=yuv420p[v]" \
     -map "[v]" -c:v libx264 -movflags +faststart -an trailer.mp4
   ```
5. **Cập nhật cổng duyệt HTML (`duyet_media.html`):** cho chủ dự án xem song song Video Cũ ↔ Video Mới và thử chế độ `poster → hover phát video` thật trước khi chép vào thư mục public của frontend và build kiểm tra.

## 4. Xử lý nhanh lỗi thường gặp

| Triệu chứng | Nguyên nhân | Cách sửa 1 dòng |
| :--- | :--- | :--- |
| Clip tốn gấp đôi dự toán (`6 cr/s`) | Chọn thời lượng `11–15s` ở `720p` | Cắt xuống `5–8s` (`3 cr/s`); video dài hơn ghép bằng `ffmpeg xfade` |
| Video tự cắt cảnh sau vài giây | Omni mặc định dựng đa cú máy | Ghi rõ `"In a single continuous unbroken shot with a locked camera"` và `"no scene cuts"` |
| Lặp bị giật mạnh lúc về đầu | Thiếu `last_frame` trùng `first_frame` hoặc có vật băng ngang khung | Truyền cùng ảnh vào cả `first_frame` + `last_frame` (`≤ 10s`), chỉ giữ chuyển động tại chỗ |
| Vạch mưa/khói đứng đơ như vẽ | Ảnh `first_frame` vẽ sẵn vạch mưa/khói đặc | Quay lại sửa ảnh gốc cho trong trẻo (mặt đất ướt phản chiếu), để Omni sinh chuyển động |
| Người trong cảnh tự mấp máy môi | Không khóa phủ định hội thoại | Thêm `"no dialogue"` ở cuối prompt và xuất `-an` |
| Nháy hình khi mới tải hoặc hover | `poster` khác khung hình đầu tiên hoặc lệch tỷ lệ crop | Dùng chính ảnh keyframe gốc (`first_frame`) làm `poster` và crop cùng hệ số `0.95` nếu video có crop dấu mờ |

## 5. Checklist trước khi bấm `flow_generate` video

- [ ] Ảnh `first_frame` đã được chủ dự án duyệt và sạch lỗi (không chữ rác, không biểu tượng sai, không mưa/khói cứng).
- [ ] Thời lượng `<= 10s` (loop `5–8s`, trailer `5–6s/cảnh`); tuyệt đối không gọi clip `11–15s`.
- [ ] Đã khóa `max_credits` đúng bảng giá; cảnh khó đã cân nhắc nháp `360p` (`1 cr/s`).
- [ ] Loop đã gắn **cùng 1 ảnh** vào cả `first_frame` và `last_frame` bằng câu tự nhiên (không dùng `<FIRST_FRAME>`).
- [ ] Prompt có đủ `"In a single continuous unbroken shot with a locked camera"` và `"No scene cuts, no camera jumps, no on-screen text, no subtitles, no logos, no dialogue."`.
- [ ] Đã lên kế hoạch kiểm khung đầu/giữa/cuối bằng `read_file`, hậu kỳ cặp `.mp4` + `.webm` + `poster` gốc (cắt nhẹ ~5% dấu mờ góc dưới phải đồng bộ nếu có và kiểm lại khung sau crop).
