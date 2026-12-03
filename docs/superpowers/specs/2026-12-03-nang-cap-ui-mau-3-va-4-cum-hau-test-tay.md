# Thiết kế Tổng thể: Nâng cấp Giao diện Đồng bộ (Mẫu 3 Sáng/Tối) & 4 Cụm Sửa Hậu Test Tay

- **Ngày lập:** 17:44 03/12/2026
- **Mốc mã nguồn tham chiếu:** `main @ 6119266d`
- **Trạng thái:** Đặc tả tổng thể đã được chủ dự án chốt 5 nhóm quyết định sản phẩm và mẫu giao diện ngày `03/12/2026`, làm đầu vào thi công cho phiên làm việc tiếp theo.
- **Tài liệu kỹ thuật & mẫu đối chiếu:**
  - Thiết kế thị giác đối chứng: `mau_3_dien_anh_co_do.html` (bản mẫu điện ảnh Cố Đô Đêm & Ban Ngày kèm nút chuyển chế độ Sáng ↔ Tối đã được chủ dự án chọn ngày `03/12/2026`).
  - Kiến trúc frontend hiện hành: `frontend/package.json` (`react@19.3.1`, `vite@8.3.4`, `@tailwindcss/vite@4.3.3`, `leaflet@1.9.4`).
  - Cấu hình CSP & đóng gói: `backend/api/app.py` (`FRONTEND_CSP`, `FRONTEND_CSP_BAN_DO`), `backend/core/constants.py` (`TILE_TEMPLATE`), `deploy/02_dong_goi_va_day_len/docker/Dockerfile`.

---

## 1. Mục tiêu & 5 Quyết định Chủ dự án Đã Xác nhận (03/12/2026)

Đợt nâng cấp này giải quyết đồng thời hai mục tiêu: (1) lột xác toàn bộ trải nghiệm người dùng theo chuẩn sản phẩm du lịch AI hiện đại trên nền bản sắc Huế (Hướng 1 — nâng cấp đồng bộ toàn hệ thống theo Mẫu 3 hỗ trợ chuyển Sáng ↔ Tối), và (2) xử lý dứt điểm toàn bộ 4 cụm lỗi/cải tiến phát hiện qua buổi test tay ngày `02/12/2026` cùng 4 nâng cấp UX `0 USD` tận dụng dữ liệu sẵn có.

### 1.1 Quyết định 1 — Sổ tay, Hồ sơ theo chủ đề & Xuất tệp hành trang

| Màn hình / Luồng | Hành vi cũ cần bỏ | Thiết kế mới (đã chốt `03/12/2026`) |
|---|---|---|
| **Sổ tay chuyến đi (`#/so-tay`)** | Nút `Dựng lại` hiện ngay cả khi vừa dựng xong; nút `In / Lưu PDF` gọi `window.print()`; badge `"viết trong 5 giây"` | **Bỏ `Dựng lại` khi thành công** (chỉ giữ *Cập nhật theo lịch mới* khi `itinerary_rev` đổi và *Thử lại* khi lỗi). **Thay `In / Lưu PDF` bằng nút `Tải Word (.docx)`** dựng từ server. Bỏ thông số thời gian xử lý nội bộ. |
| **Hồ sơ theo chủ đề (`#/kham-pha/chu-de/<mã>`)** | Nút `Dựng lại` hiện lúc `pha === "xong"`; nút `In / Lưu PDF`; câu chữ `"Kho hiện có..."`, `"viết trong N giây"` | **Bỏ `Dựng lại` khi `pha === "xong"`**, chỉ giữ nút **Thử lại** khi `pha === "loi"` (`HoSo.jsx:233,291-293,303`). **Thay `In / Lưu PDF` bằng nút `Tải Word (.docx)`** từ server. |
| **Lên kế hoạch (`#/len-ke-hoach`)** | Thanh xuất cuối lịch nhồi 7–8 nút/chữ kèm `.ics` ẩn/hiện phụ thuộc ngày đi (`LichV2.jsx:401-402`) | **Giữ `Tải PowerPoint (.pptx)`**, **bỏ hẳn `.ics`** trên giao diện (`LichV2.jsx`, `GioiThieu.jsx:46`) và tối giản thanh nút hành động. |

**Kiến trúc xuất Word (`.docx`) `0 USD` trên server:**
- **Thư viện:** Bổ sung `python-docx` vào `backend/pyproject.toml` và khoá lại bằng `uv.lock` (cùng nhóm với `python-pptx`).
- **Cache dữ liệu JSON cấu trúc (không gọi lại LLM khi bấm tải Word):**
  - *Sổ tay (`backend/api/routes/handbook.py`):* Hiện `POST /api/so_tay` chưa lưu kết quả sau khi stream xong. Bổ sung lưu bản JSON cấu trúc (`muc`, `nguon`, `itinerary_rev`, tiêu đề chuyến đi) vào `ConversationStore` theo cặp khoá `(conversation_id, itinerary_rev)`. Endpoint mới `GET /api/so_tay/docx?rev=<rev>` đọc trực tiếp cache này (kiểm tra `verify_itinerary_rev` tương tự `export.py:45-58`).
  - *Hồ sơ (`backend/api/routes/profiles.py:340-348`):* Hiện `state.ho_so_dem[topic.ma]` chỉ lưu danh sách byte SSE để phát lại. Lưu song song dữ liệu JSON cấu trúc `(chu_de, dan_y, muc_by_id, nguon)` vào `state.ho_so_dem_json[topic.ma]` ngay khi stream hoàn tất. Endpoint mới `GET /api/ho_so/docx?ma=<ma>` dựng file `.docx` từ cache này với chi phí `0 USD`.
- **Quy chuẩn nội dung `.docx` (`backend/api/docx_export.py`):**
  - Chạy bộ làm sạch mã trích dẫn (`tach_ma`) để **không bao giờ lọt `[n]`** vào văn bản Word.
  - Nhúng ảnh tự host từ `frontend/public/anh/` (nén/resize vừa khổ trang để file gọn); **tuyệt đối không in dòng ghi công, tên tác giả hay giấy phép ảnh**.
  - Giữ nguyên các khối cảnh báo an toàn (khi có) và danh sách `Nguồn tham khảo` (tên bài viết) ở cuối mỗi mục.

### 1.2 Quyết định 2 — Thẻ lưu trú thống nhất (`176` cơ sở)

Áp dụng đồng bộ tại 3 nơi: `#/cho-o` (`ChoO.jsx`), khối *Nơi ở* trong `LichV2.jsx`, và thẻ `TheKhachSan` trong `chat.jsx`.

- **Bỏ hoàn toàn:** Liên kết `Agoda` (`_agoda_url`), `Traveloka` (`_traveloka_url` ở `backend/llm/itinerary_lodging.py:88-128`), và nút `Chép mẫu hỏi phòng` (`ChoO.jsx:61`, `LichV2.jsx:321,386`).
- **Giữ đúng 3 nút hành động rõ phân cấp:**
  1. **Tìm giá & đặt phòng** (nút chính): mở Google Search theo `tên cơ sở + địa chỉ + Huế` (nối thêm ngày nhận/trả phòng và số người nếu đang ở luồng lịch trình có đủ tham số).
  2. **Booking.com** (nút phụ): sửa `_booking_url` (`itinerary_lodging.py:76-85`) để **làm sạch tiền tố `"Khách sạn "` tiếng Việt** trước khi ghép query `ss`, tránh lệch kết quả với các cơ sở tên tiếng Anh.
  3. **Xem bản đồ** (nút phụ): mở Google Maps theo `tên cơ sở + địa chỉ + Huế` (hoặc toạ độ ước khi có).

### 1.3 Quyết định 3 — Giao diện Toàn hệ thống theo Mẫu 3 (Cố Đô Đêm ↔ Ban Ngày)

Nâng cấp đồng bộ toàn bộ ứng dụng theo thẩm mỹ **Điện ảnh Cố Đô Đêm (`data-theme="dark"`, mặc định)** kết hợp nút chuyển mượt sang **Cố Đô Ban Ngày (`data-theme="light"`)**, lưu tuỳ chọn vào `localStorage`.

#### Bảng token màu & chuẩn tương phản WCAG (`>= 4,5:1` mọi cặp chữ/nền)

| Vai trò Token | Chế độ Tối mặc định (`data-theme="dark"`) | Chế độ Sáng (`data-theme="light"`) | Ghi chú tương phản & áp dụng |
|---|---|---|---|
| Nền chính (`--bg-page`) | `#0E1113` (Đá Bazan Đêm) | `#FAF8F4` (Giấy ngà ấm) | Đọc bài chi tiết / Sổ tay trên cả 2 chế độ dùng **tờ giấy đọc sáng `#FAF8F4`** (`#18181B` trên `#FAF8F4`: `16,7:1`) |
| Nền thẻ (`--bg-surface` / `--bg-alt`) | `#171C20` / `#1E252B` | `#FFFFFF` / `#F3EFE6` | Viền mảnh `rgba(255,255,255,0.11)` (tối) ↔ `#E6DFD3` (sáng) |
| Thanh điều hướng nổi kính mờ | `rgba(20, 25, 29, 0.74)` | `rgba(250, 248, 244, 0.86)` | `backdrop-filter: blur(16px)` |
| Chữ chính (`--ink`) / Chữ phụ (`--muted`) | `#F4F1EA` (`16,8:1`) / `#B2ABA0` (`8,3:1`) | `#18181B` (`16,7:1`) / `#52525B` (`7,29:1`) | Luôn vượt chuẩn WCAG AA |
| Nhấn chính (`--accent`) & chữ trên nó | `#F2B84B` (Vàng Hoàng Thành) / `#161106` (`10,5:1`) | `#8A5A0B` (Vàng Đồng đậm, hover `#6E4708`) / `#FFFFFF` (`5,7:1+`) | Không dùng vàng sáng làm chữ trên nền trắng |
| Nhấn phụ (`--jade` / `--coral`) | `#2DD4BF` (chữ `#042420`) / `#FB7185` (chữ `#1F070D`) | `#0D6E68` (chữ `#FFFFFF`) / `#A6264B` (chữ `#FFFFFF`) | Phân biệt trạng thái live, ghim bản đồ và nút trợ lý |

#### Ngăn xếp công nghệ, CSP & dọn nợ CSS/UX cốt lõi
- **Phông chữ tiếng Việt tự host (offline & sạch CSP):** Cài `@fontsource/cormorant-garamond` (500, 600, 700, italic) làm chữ tiêu đề Display + giữ `@fontsource/be-vietnam-pro` (bổ sung đủ trọng số `400, 500, 600, 700` để trình duyệt không phải tự tổng hợp nét đậm).
- **Biểu tượng:** Cài `lucide-react` và chỉ dùng **named imports** để tree-shake (~5–8 KB gzip), thay thế toàn bộ SVG icon vẽ tay rời rạc giữa các file (`KhamPha.jsx`, `LichV2.jsx`, `SoTay.jsx`, `GioiThieu.jsx`, `HoiBangAnh.jsx`).
- **Animation & Chuyển trang:** Dùng **CSS Scroll-Driven (`animation-timeline`) + React 19.3 `<ViewTransition>` + `startTransition`** (`0 KB` JS thêm, sạch `100%` dưới chính sách `FRONTEND_CSP` `style-src 'self'`, bỏ hack `flushSync` ở `route.js:50`, bỏ override nặng ở `hieuUng.js`). Không cài `motion/react` để tránh xung đột `<style>` động với CSP `style-src 'self'`. Toàn bộ hiệu ứng tuân thủ `@media (prefers-reduced-motion: reduce)`.
- **Lightbox phóng to ảnh:** Dùng phần tử `<dialog>` gốc của trình duyệt kết hợp `<ViewTransition>` (đóng bằng `×`, `Esc`, hoặc bấm nền; có `onError` fallback toàn cục khi ảnh thiếu; không hiện dòng ghi công).
- **Bản đồ & Nguồn tile:**
  - Giữ `attributionControl: false` trên cả `BanDoLich.jsx` và `TrangBanDo.jsx` theo quyết định `29/11/2026`.
  - Đổi `TILE_TEMPLATE` ở `backend/core/constants.py:5` từ `https://tile.openstreetmap.de/{z}/{x}/{y}.png` sang **Esri** (`https://services.arcgisonline.com/ArcGIS/rest/services/World_Topo_Map/MapServer/tile/{z}/{y}/{x}` hoặc `https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}` hoặc `Canvas/World_Light_Gray_Base` với `maxZoom: 16`) — không cần API key và tự động đồng bộ `FRONTEND_CSP_BAN_DO` (`backend/api/app.py:58-59`). **Không dùng CARTO (`basemaps.cartocdn.com`)** vì từ 2025–2026 yêu cầu API key hoặc hiển thị watermark. Ở chế độ Tối (`data-theme="dark"`), áp bộ lọc CSS tông tối trên `.leaflet-tile-pane` để ghim vàng/san hô nổi bật hài hoà.
  - Cập nhật chú thích lỗi thời ở `frontend/src/nguonBanDo.js:2` và `MAP_CONFIG` ở `backend/api/routes/portal.py:21-26` khớp nguồn Esri mới.
- **Dọn nợ CSS & Lỗi giao diện đã kiểm toán:**
  - Gỡ bỏ cơ chế CSS 3 tầng ghi đè (`song/song.css:1-166` dùng `html ...`) và các selector chết (`index.css:109-225`, `tc.css:62-68`), thống nhất token tại `index.css`.
  - **Bỏ `url("data:image/svg+xml,...")` ở `so_tay.css:67-68`**, thay bằng CSS gradient/border thuần để không vi phạm `img-src 'self' blob:` khi `ban_do_lich` tắt (`backend/api/app.py:55`).
  - Sửa bố cục Trang chủ khít khung `1536×695` (Hero điện ảnh + ô hỏi AI có nút ảnh + gợi ý nhanh + thời tiết + điểm nổi bật; nếu giữ bến sông ở bản phụ, sửa `T_RONG[4]` ở `Song.jsx:44,75-76` và không ẩn `<small>` ở `1536×695`).
  - Sửa `<textarea rows={1}>` (`chat.jsx:463`) thành tự giãn chiều cao theo nội dung (`max-height` hợp lý); đưa nút `Cuộc trò chuyện mới` lên thanh đầu khung chat (`chat.jsx:477-481`); chuyển `trangTriTraLoi` (`chat.jsx:505`) sang chỉ chạy khi khối câu hoàn tất hoặc trên đoạn mới thay vì quét lại toàn DOM mỗi frame stream; thêm nút **Copy câu trả lời**.
  - Sửa bố cục trang Lên kế hoạch (`LenKeHoach.jsx`, `LichV2.jsx`): chuyển biểu mẫu sang **khung ngang gọn ở trên** (câu hỏi giọng văn thân thiện, thêm chip nhóm đi nhanh *Một mình / Cặp đôi / Gia đình / Nhóm bạn* và lựa chọn **Homestay**); đưa nút **Chỉnh lại yêu cầu** lên đầu thẻ lịch (`LichV2.jsx:283` cũ bị đẩy xuống đáy); gộp gọn 4 hộp chồng ở đầu thẻ lịch; đồng bộ thanh điều hướng desktop & mobile (mobile không bỏ mất `Giới thiệu`, tab `Chỗ ở` có trạng thái active rõ).
  - **Gọt sạch 100% câu chữ lộ nội bộ:** xoá bỏ hoàn toàn các chữ `"kho"`, `"269 bài viết... mà trợ lý dùng"`, `"viết trong 5 giây"`, `"Mình hiểu: ... — sai thì bấm Sửa"`, `"Thẻ chỉ hiện điều kho có..."`, `"Dựng lại"`, `"In / Lưu PDF"`, `".ics"`, và tên nhà cung cấp AI ở `GioiThieu.jsx:86` trên các file: `KhamPha.jsx:56,105`, `HoSo.jsx:143,162,182,211,274,280,287,291,293`, `SoTay.jsx:145,313,317,320`, `TrangBanDo.jsx:183`, `LichV2.jsx:234`, `chat.jsx:585`, `GioiThieu.jsx:46,50,86`.

### 1.4 Quyết định 4 — Mở lại Hỏi lại khi thiếu thông tin (Phương án A)

1. **Lập lịch tự do (`backend/llm/freeform_planning.py:325-360` + `frontend/src/chat.jsx:672-728`):**
   - Khi người dùng gửi câu lập lịch tự do thiếu tiêu chí quan trọng (như *"Lên lịch Huế 3 ngày cho gia đình"* hoặc *"cho nhóm bạn"* chưa rõ số người lớn/trẻ em/người lớn tuổi, nhịp đi, sở thích, hạng chỗ ở): **không tự điền ngầm** `nguoi_lon = 2`, `kieu_di = "can_bang"` để ép xếp ngay.
   - Trả về cấu trúc hỏi bổ sung gọn để `LapLichTuDoCard` (`chat.jsx`) hiển thị **thẻ chọn nhanh** (chip chọn số người/đoàn nhẹ, nhịp độ, sở thích, hạng chỗ ở gồm Homestay) kèm **nút `Xếp nhanh ngay`** cho phép bỏ qua bước hỏi nếu người dùng muốn hệ thống tự chọn mặc định hợp lý.
2. **Câu nhờ đặt phòng / gợi ý chỗ ở (`backend/llm/delegated_action_guard.py:46-59` + luồng chat):**
   - Với câu nhờ đặt phòng (*"Đặt giúp mình 2 phòng khách sạn gần sông Hương tối mai"*), bỏ kiểu cắt thẳng sang câu từ chối khô trỏ `#/cho-o`.
   - Trả lời thẳng thắn là trợ lý không đặt phòng thay trực tiếp được, **gợi ý ngay 3–5 cơ sở thật** phù hợp khu vực được nhắc tới (kèm đúng 3 nút *Tìm giá & đặt phòng · Booking.com · Xem bản đồ*), đồng thời kèm **thẻ hỏi lọc nhẹ** (số người, ưu tiên khách sạn hay homestay, phân khúc hạng sao) để thu hẹp gợi ý tiếp theo.

### 1.5 Quyết định 5 — 4 Nâng cấp UX `0 USD` từ dữ liệu sẵn có (Phương án A)

1. **(5a) Bản đồ đa lớp & Đồng bộ 2 chiều Lịch trình ↔ Bản đồ (`TrangBanDo.jsx`, `BanDoLich.jsx`, `LichV2.jsx`, `portal.py`):**
   - Trên `#/ban-do`: mở rộng từ `45` điểm tham quan lên **3 lớp bật/tắt** gồm: **Điểm tham quan (`45` điểm)**, **Quán ăn & Cà phê (`41` quán có bài riêng trong `bang_quan_lich_v5`)**, và **Chỗ ở (`115` khách sạn có toạ độ ước trong `bang_luu_tru_lich_v8_homestay`)** — nhãn bộ lọc chỗ ở ghi rõ **`"Chỗ ở (115 cơ sở có vị trí)"`** để minh bạch việc `61` cơ sở (gồm `40` homestay) chưa có toạ độ ước.
   - Bổ sung `tachGhim()` vào `TrangBanDo.jsx:112-117` (giải quyết lỗi trùng khít `0,0 m` giữa *Phố đi bộ Nguyễn Đình Chiểu* & *Công viên ven sông Hương*, cùng cặp `19,8 m` và `79,2 m`), tô màu/icon ghim theo phân loại, thêm nút **"Xem toàn Huế"** (reset zoom) và liên kết `Đọc bài` / `Hỏi trợ lý` / `Lên lịch` trong popup.
   - Trên `#/len-ke-hoach` (`BanDoLich.jsx:71-98` & `LichV2.jsx`): giữ cố định **1 instance `L.map`** và chỉ cập nhật `L.layerGroup()` khi đổi ngày (hết chớp nháy khi cuộn qua ranh giới ngày); vẽ đường nét đứt `L.polyline(..., { dashArray: "6 6" })` nối thứ tự `1 → 2 → 3` trong ngày; **đồng bộ 2 chiều** khi bấm điểm trong `NgayLich` hoặc danh sách `.bd-ds` (`BanDoLich.jsx:113-121`) thì bản đồ bay tới ghim và bật popup (link Google Maps chuyển vào trong popup và icon nhỏ cuối dòng); bỏ `paddingBottomRight` dư `60 px`.
2. **(5b) Hỏi bằng ảnh 1-chạm (`HoiBangAnh.jsx`, `chat.jsx`):**
   - Bổ sung **Drag & Drop** kéo thả ảnh trên toàn khung chat (ngăn trình duyệt mở đè file ảnh).
   - Hiện **3–4 chip gợi ý câu hỏi nhanh** ngay khi vừa đính kèm ảnh (`phase === "kem"`).
   - Khi khung chat trống (`turns.length === 0`), hiện **3 ảnh mẫu Huế** bấm 1 chạm để thử ngay luồng nhận diện thật qua `/api/anh/ung_vien`.
   - Đổi icon `+` (`HoiBangAnh.jsx:174`) sang biểu tượng máy ảnh/ảnh rõ nghĩa; khi `phase === "dang"` có hiệu ứng quét nhẹ trên preview (tôn trọng `prefers-reduced-motion`); **giữ `file` trong `state`** khi lỗi mạng/503/timeout (`HoiBangAnh.jsx:150-155`) để hiện nút **Thử lại** cạnh **Gõ tên** và thêm nút **`×` Đóng** trên thẻ lỗi; thu hồi `URL.createObjectURL` (`HoiBangAnh.jsx:158`) khi xoá lượt hoặc bấm *Cuộc trò chuyện mới*; nhắc rõ hơn trường hợp file `.heic`.
3. **(5c) Trục liên hoàn Bài viết (`KhamPha.jsx`) & `HueQuaCacThoiKy.jsx` → Điểm gần `< 15 phút` → Bản đồ:**
   - Trong trang chi tiết bài (`KhamPha.jsx`), với các điểm có trong bản đồ (`45/47`), hiện nút **Xem trên Bản đồ** trỏ `#/ban-do/<id>` (mở tới đúng ghim và bật popup) và khối **Gần đây (< 15 phút đi)** lấy tối đa 3 điểm gần nhất từ ma trận đường đi `khoang_cach_v1` (ẩn khối này với `7` điểm chưa có trong ma trận).
   - Trong `HueQuaCacThoiKy.jsx`, cho phép bấm trực tiếp các mốc để nhảy tới mốc lịch sử, gắn link `Đọc bài chi tiết` / `Xem trên Bản đồ` / `Hỏi trợ lý` ở từng mốc và đặt thẻ dẫn gọn từ `#/kham-pha`.
4. **(5d) Chip gợi ý hỏi tiếp theo nguồn trích (`0 USD`) ở `chat.jsx`:**
   - Dưới các câu trả lời bình thường (`outcome === "success"`, không phải từ chối), sinh deterministically `2–3` chip gợi ý hỏi tiếp bám theo `sources[0]` (`bai_id`, `linh_vuc`) như giờ mở cửa, quán ăn gần đó hoặc đường đi.

---

## 2. Chi tiết 4 Cụm Sửa Hậu Test Tay `02/12/2026`

| Cụm | Vấn đề tái hiện & nguyên nhân gốc (`file:dòng`) | Phương án sửa & kiểm chứng |
|---|---|---|
| **Cụm 1: UI, Lưu trú, Câu chữ & Xuất Word** | Bến `Chỗ ở Huế` lệch (`Song.jsx:44`), textarea chat không giãn (`chat.jsx:463`), form Lên kế hoạch dọc dài `1.900 px` & thiếu Homestay (`LenKeHoach.jsx:52`), link Agoda/Traveloka hỏng (`itinerary_lodging.py:88-128`), `Chép mẫu hỏi phòng` thừa (`ChoO.jsx:61`), `.ics` không cần (`LichV2.jsx:401`), câu chữ nội bộ & `Dựng lại`/`In PDF` (`HoSo.jsx`, `SoTay.jsx`, `KhamPha.jsx`). | Áp trọn bộ **Quyết định 1, 2, 3, 5** tại Mục 1 trên giao diện Mẫu 3 Sáng/Tối và `api/docx_export.py`. |
| **Cụm 2: Harness RAG & Cổng tra web** | (a) Câu hỏi tổng hợp nhiều đối tượng (như *"7 lăng tẩm triều Nguyễn"*) chạm trần 3 lượt `tim_kho` (`TOOL_LIMIT_TEXT` ở `full_corpus_prompt.py:200`) rồi bị luật từ chối đơn làm mất toàn bộ >40 đoạn bằng chứng đã tìm được.<br>(b) Web fallback (`web_fallback.py:427-452` `kiem_muc_web`) vẫn trả `outcome="co_muc"` dù câu tóm tắt web khẳng định không xác nhận đúng đối tượng hỏi (ca quán giả định ở đường Lê Lợi).<br>(c) Câu *"giá vàng hôm nay bao nhiêu"* không nêu Huế bị `ROUTER_INSTRUCTIONS` (`full_corpus_prompt.py:124-128`) kéo vào `tro_ly_hue` thay vì `ngoai_pham_vi`. | (a) Cập nhật `TOOL_LIMIT_TEXT` & hướng dẫn xử lý hết lượt để khi đã có Bằng chứng cho một phần câu hỏi nhiều đối tượng thì **tổng hợp phần đã có + ghi rõ phần còn thiếu**, không từ chối trắng.<br>(b) Bổ sung kiểm tra phủ định trong `web_fallback.py`: khi tóm tắt web nêu rõ không tìm thấy/không xác nhận đúng đối tượng được hỏi thì ẩn khối `Tham khảo thêm từ web`.<br>(c) Siết rõ ngoại lệ *giá vàng, tỷ giá, chứng khoán, xổ số* không gắn Huế vào `ngoai_pham_vi` trong `ROUTER_INSTRUCTIONS`. Đo lại trên các ca đại diện + kiểm không tụt ngưỡng an toàn. |
| **Cụm 3: Bảng điểm lịch & Sửa lịch liên mạch** | (a) Kho có `24` bài quán cà phê nhưng `diem_v16` chỉ có `4` quán; thiếu `CỦI Coffee`, `Đề-Pô Cafe`...<br>(b) `planning_service.py:385-392` gọi `sua_lich` không truyền lịch sử 1–2 lượt trước nên câu nối mạch (*"vậy đổi đi"*) trả hành động rỗng.<br>(c) `schedule_edit/apply.py:478-484` chặn cứng `thay_bi_chan` khi quá giờ/kín thay vì hỏi chọn hướng.<br>(d) Câu thêm địa danh ngoài Huế (*"Thêm một ngày đi Nha Trang"*) rơi vào thông báo `chua_ho_tro` chung (`planning_service.py:431-432`) dù `freeform_planning.py:144-154` đã có `co_dia_danh_ngoai_hue`. | (a) Nâng cấp bảng điểm lên `diem_v17` + `diem_toa_do_v12`: bổ sung các quán cà phê đang hoạt động thật (`BY..cafe`, `Trốn Studio`, `Midori`, `The Lab`, `CỦI Coffee`, `Đề-Pô Cafe`, `DeChill`, `Giao Cafe`, `Quán Cà Phê Muối`...) đủ toạ độ, `ten_khac`, `buoi: ["toi"]`, `la_quan: true`, ảnh tự host; **tuyệt đối loại** `Nhà Cũ Bistro` (đã đóng cửa vĩnh viễn) và `Ki-ốt Trà Huế` (take-away không điểm ngồi cố định). Kiểm tra `apply.py` an toàn với điểm mới chưa nằm trong `khoang_cach_v1`.<br>(b) Truyền `1–2` lượt hội thoại gần nhất vào `sl.tin_nhan_hieu` khi nhận lệnh sửa lịch nối tiếp.<br>(c) Chuyển nhánh `thay_bi_chan` / chặn mềm `"quá kín / quá giờ / khác khu"` sang trả thẻ chọn phương án cho người dùng (*vẫn thay / bỏ bớt điểm cùng buổi / dời buổi khác*).<br>(d) Dùng bộ nhận diện địa danh ngoài Huế ở `planning_service.py` để từ chối rõ lý do ngoài phạm vi Huế. |
| **Cụm 4: Hỏi lại khi thiếu thông tin** | `freeform_planning.py:332-348` tự ép mặc định khi thiếu chi tiết; `delegated_action_guard.py:46-59` từ chối đơn câu nhờ đặt phòng. | Thực thi đầy đủ **Quyết định 4** (Mục 1.4). |

---

## 3. Kiến trúc Chia luồng Thi công `/swarm` (Phiên sau) & Ranh giới File

Để nhiều worker sửa song song mà **không đụng nhau trên cùng một file**, chia thành 4 luồng thi công + 2 luồng kiểm/cập nhật tài liệu (mỗi worker sửa code dùng worktree/share tách biệt theo quy trình nhóm):

| Worker | Phạm vi sở hữu file (tuyệt đối không sửa chéo) | Đầu việc chính |
|---|---|---|
| **`be-rag`** | `backend/llm/full_corpus_prompt.py`, `backend/llm/web_fallback.py`, `backend/llm/planning_service.py`, `backend/llm/freeform_planning.py`, `backend/llm/delegated_action_guard.py`, `backend/llm/schedule_edit/*`, bảng điểm `diem_v17` / `diem_toa_do_v12` + các file `backend/tests/` tương ứng | Toàn bộ Cụm 2, Cụm 3, Cụm 4 phần backend RAG, định tuyến, bảng cà phê & sửa lịch liên mạch. |
| **`be-docx-plan`** | `backend/pyproject.toml`, `uv.lock`, `backend/api/docx_export.py` (mới), `backend/api/routes/handbook.py`, `backend/api/routes/profiles.py`, `backend/api/routes/export.py`, `backend/api/routes/portal.py`, `backend/api/conversations.py`, `backend/core/constants.py`, `backend/llm/itinerary_lodging.py` + các file `backend/tests/` tương ứng | Cài `python-docx`, cache JSON Sổ tay & Hồ sơ, endpoint `.docx`, bỏ `.ics`, sửa `_booking_url` + bỏ Agoda/Traveloka, đổi `TILE_TEMPLATE` sang Esri, mở rộng `/api/ban_do` đa lớp + điểm gần `khoang_cach_v1`. |
| **`fe-design-system`** | `frontend/package.json`, `frontend/package-lock.json`, `frontend/src/main.jsx`, `frontend/src/index.css`, `frontend/src/route.js`, `frontend/src/App.jsx`, `frontend/src/TrangChu.jsx`, `frontend/src/song/*`, các component dùng chung mới (`Lightbox.jsx`, `TheKhachSan.jsx`) | Cài `Cormorant Garamond` + `lucide-react`; dựng hệ token Mẫu 3 Tối/Sáng (`localStorage`), dọn 3 tầng CSS & `data:image/svg+xml`, chuyển `<ViewTransition>` React 19.3 + CSS Scroll-Driven, Lightbox `<dialog>`, đảo điều hướng Sáng/Tối + mobile nav, Trang chủ 1536×695 & thẻ lưu trú 3 nút. |
| **`fe-pages`** | `frontend/src/LenKeHoach.jsx`, `LichV2.jsx`, `BanDoLich.jsx`, `TrangBanDo.jsx`, `nguonBanDo.js`, `chat.jsx`, `HoiBangAnh.jsx`, `KhamPha.jsx`, `HoSo.jsx`, `SoTay.jsx`, `ChoO.jsx`, `HueQuaCacThoiKy.jsx`, `GioiThieu.jsx` và các CSS trang còn lại | Thi công toàn bộ 4 màn hình & trang phụ khớp hệ token Mẫu 3, form ngang + Split-View đồng bộ 2 chiều, Bản đồ đa lớp + `tachGhim`, Chat textarea tự giãn + thẻ hỏi lại + chip hỏi tiếp, Hỏi ảnh Drag-Drop + 3 ảnh mẫu + nút Thử lại, Sổ tay/Hồ sơ `.docx`, gọt sạch 100% câu chữ nội bộ. |
| **`reviewer`** | Chỉ đọc diff & chạy kiểm chứng | Rà từng cụm theo tiêu chí nghiệm thu, kiểm `0` từ cấm, `0` ghi công ảnh, `0` lỗi CSP/Console, tương phản 2 chế độ Sáng/Tối. |
| **`d`** | `bai_hoc/giao_trinh/*` | Cập nhật giáo trình sau khi thi công & nghiệm thu xong. |

> **Lưu ý thứ tự tích hợp:** `fe-design-system` chốt sớm tên CSS token và component dùng chung (`Lightbox`, `TheKhachSan`) để `fe-pages` bám chuẩn; `be-docx-plan` khoá sớm schema JSON cho `.docx`, `/api/ban_do` đa lớp và `diem_gan` để `fe-pages` nối đúng hợp đồng API.

---

## 4. Tiêu chí Nghiệm thu Bắt buộc

Một bản hợp nhất chỉ đạt khi pass **đồng thời** cả 4 lớp kiểm tra dưới đây (chạy trên hệ thống thật, không mock):

1. **Backend & Dữ liệu (`uv run pytest`):**
   - Toàn bộ unit/integration test cho các module sửa ở Cụm 1–4 (bao gồm test `.docx` xác nhận file mở được bằng `python-docx`, chứa ảnh nhúng, không chứa `[n]` và không chứa chữ ghi công ảnh; test `diem_v17` không chứa `Nhà Cũ Bistro` và `Ki-ốt Trà Huế`; test `web_fallback` phủ định; test `sua_lich` giữ lịch sử & chuyển câu hỏi chọn hướng).
   - Quét toàn bộ suite liên quan tới `settings` / Qdrant `:6335` khi cập nhật bảng điểm hoặc hằng số.
2. **Frontend Build & CSP:**
   - `npm run build` trong `frontend/` thành công (`0` lỗi), `vite build` giữ sạch `assetsInlineLimit: 0`.
   - Kiểm tra header `FRONTEND_CSP` & `FRONTEND_CSP_BAN_DO` ở cả hai trạng thái bật/tắt bản đồ: `0` lỗi CSP trong Console (đặc biệt xác nhận không còn `data:image/svg+xml` ở CSS và không có `<style>` động vi phạm `style-src 'self'`).
3. **Kiểm tra Trình duyệt Thật (Playwright MCP) trên cả 2 chế độ `dark` (mặc định) & `light`:**
   - Khung nhìn **`1536×695` (desktop demo)** và **`390×844` (mobile)**: `0` lỗi Console, `0` tràn ngang (`scrollWidth <= innerWidth`), nút chuyển Sáng ↔ Tối giữ trạng thái qua reload (`localStorage`).
   - Chạy đủ kịch bản: Trang chủ hỏi nhanh + Hỏi bằng ảnh (Drag-Drop + 3 ảnh mẫu + Thử lại khi lỗi) · Lên kế hoạch form ngang có Homestay → Split-View đồng bộ 2 chiều Lịch ↔ Bản đồ + sửa lịch nối mạch + tải `.pptx` & `.docx` · Bản đồ đa lớp có `tachGhim` & reset zoom · Trợ lý Huế thẻ chọn nhanh lập lịch + 3 cơ sở đặt phòng + chip hỏi tiếp · Khám phá/Hồ sơ/Chỗ ở có Lightbox (`Esc`/`×`) & xuất `.docx`.
4. **Kiểm tra Tuân thủ Sản phẩm & Tài liệu:**
   - `0` chuỗi nội bộ lọt ra giao diện người dùng (`kho`, `269 bài`, `viết trong 5 giây`, `Mình hiểu`, `Dựng lại`, `In / Lưu PDF`, `.ics`).
   - Thẻ lưu trú ở cả 3 vị trí hiển thị **đúng 3 nút** đã chốt; không còn `Agoda`, `Traveloka`, `Chép mẫu hỏi phòng`.
   - `0` dòng ghi công / tác giả / giấy phép ảnh trên toàn bộ giao diện và file xuất `.pptx` / `.docx`.

---

## 5. Lộ trình Sau khi Xây xong tới Deploy

1. **Đánh giá độc lập toàn hệ thống:** Mở phiên **Carbon** đọc và đánh giá độc lập toàn bộ mã nguồn, hợp đồng API và giao diện sau khi đã gộp xong đợt nâng cấp.
2. **Đối chiếu & Vá lỗi:** Tổng hợp kết quả soát của Carbon, vá sạch mọi lỗi nghiêm trọng/trung bình (`P0/P1`) nếu phát hiện.
3. **Khoá bản đóng băng:** Gắn tag Git mốc ổn định trước khi đánh giá cuối.
4. **Chấm Bộ đánh giá niêm phong (Bộ B):** Ước tính chi phí trước khi chạy và chấm Bộ B dưới trần OpenAI `$1,00 USD` (kèm chạy bù các kiểm chứng còn nợ trước deploy).
5. **Đóng gói & Triển khai AWS:** Kiểm tra Docker build (`deploy/02_dong_goi_va_day_len/` gồm `python-docx` và `frontend/dist` mới) → áp dụng tuần tự các bước `01 → 05` lên hạ tầng AWS khi sẵn sàng.
