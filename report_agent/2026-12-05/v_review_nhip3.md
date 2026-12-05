# Biên bản Review Chéo Độc Lập — Nhịp 3 (`3A` + `3B`)

- **Thời điểm:** Vòng 1 `22:16 05/12/2026` · Vòng 2 `22:21 05/12/2026` (giờ `date`)
- **Vai trò:** Reviewer ngữ cảnh trắng (chỉ đọc code & `git diff`, không sửa code, không gọi API trả phí, không bật server)
- **Nền đối chiếu:** `main @ 5b4fb25c`
- **Nhánh kiểm toán:**
  1. `p35-nhip3-f2-sotay` (`26b5f705`) — Bước `3A` (`F2` link nén `#s=...`, QR bìa `.pptx`/`.docx`, nguồn cuối `.docx`, mục *Nơi ở gợi ý trong lịch* `0 USD`)
  2. `p35-nhip3-f5-mua` (`762725d9` → vá Vòng 2 **`39622ae4`**) — Bước `3B` (`F5` chip 1-chạm đổi buổi mưa có mái che `POST /api/lich/doi_mua` trên `LichV2.jsx` kèm `Hoàn tác`)
- **Kết luận tổng (Vòng 2):** **`APPROVED`** (`3A @ 26b5f705`: **`APPROVED`**, `3B @ 39622ae4`: **`APPROVED`** — `0` Giỏ 1; sẵn sàng gộp `--squash` vào `main`, nhớ gộp 1 dòng import ở `frontend/src/LichV2.jsx:2`).

---

## 1. Bảng tóm tắt 2 nhánh & Ma trận chồng file

| Nhánh | SHA | Tệp chạm (`diff --stat`) | Giỏ 1 (Blocker/Major) | Giỏ 2 (Minor) | Giỏ 3 (Gợi ý) | Trạng thái |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `p35-nhip3-f2-sotay` (`3A`) | `26b5f705` | `14` tệp (`+522 / -3`) | `0` | `3` | `1` | **`APPROVED`** |
| `p35-nhip3-f5-mua` (`3B`) | `39622ae4` *(Vòng 2)* | `7` tệp (`+333 / -7`) | `0` *(đã đóng `2/2`)* | `2` | `1` | **`APPROVED`** |

### Ma trận chồng file giữa `3A` và `3B` (đã chạy `git merge-tree --write-tree --name-only p35-nhip3-f2-sotay p35-nhip3-f5-mua`)

| Tệp chồng | Chạm ở `3A` | Chạm ở `3B` | Kết quả thử gộp (`git merge-tree`) |
| :--- | :--- | :--- | :--- |
| `frontend/src/App.jsx` | Thêm `import { TrangChiaSeLich }` (dòng 20) + nhánh `route.page === "chia-se"` (dòng 364) | Thêm `batDoiMua` vào import `LichV2.jsx` (dòng 22) + gọi `batDoiMua(chat.doiMua)` trong `useEffect` (dòng 96) | **Auto-merge sạch** (không xung đột) |
| `frontend/src/LichV2.jsx` | Dòng 2: thêm `Link2` vào import `lucide-react` + `import { nenLinkLich }`; thêm `NutChepLink` (dòng 273, 386) | Dòng 2: thêm `CloudRain` vào import `lucide-react`; sửa `NgayLich`, thêm `batDoiMua`, truyền `coTheDoiMua` | **`CONFLICT (content)` đúng 1 chỗ ở dòng 2** (chỉ cần gộp cả `CloudRain` lẫn `Link2` và giữ dòng `import { nenLinkLich }`) |

---

## 2. Đối chiếu `HIEN_TRANG.md` mục 4 & Bảo mật `POST /api/lich/doi_mua`

| Hạng mục đối chiếu | Trạng thái | Bằng chứng `[file:dòng]` / lệnh đã chạy |
| :--- | :---: | :--- |
| F5 `#/len-ke-hoach` (không có `#s=`) vẫn trang sạch, không lưu/mở lại lịch qua reload | **ĐẠT** | `[chỉ đọc + git grep]` `frontend/src/chiaSeLich.jsx:1-138` không dùng `localStorage`/`sessionStorage`/cookie; `frontend/src/route.js:18-21` chỉ vào `chia-se` khi `startsWith("#s=") && rawHash.length > 3`; `git grep` toàn `frontend/src/` chỉ thấy `localStorage` ở `hieuUng.js` (theme Sáng/Tối). |
| Không bịa giá phòng (mục *Nơi ở gợi ý trong lịch* `0 USD`) | **ĐẠT** | `[chỉ đọc]` `backend/llm/trip_handbook.py:248-276` (`muc_luu_tru`) chỉ chép `khu`, `ly_do`, `ten`, `sao`/`hang`, `dia_chi` từ `lich["o_dau"]`, không gọi LLM, kèm dòng nhắc xem giá trên trang đặt phòng. |
| Không ghi công ảnh kể cả `.pptx` / `.docx` | **ĐẠT** | `[chỉ đọc]` `backend/api/pptx_v2.py:27-30` chỉ gắn nhãn `"Quét xem lịch"`; `backend/api/docx_export.py:344-358` chỉ gắn `"Quét mã QR để mở lại lịch trình chia sẻ trên web"`. |
| Giữ `attributionControl: false`, `.reading-paper`, không `pytest -n auto` | **ĐẠT** | `[đã chạy git grep]` `frontend/src/BanDoLich.jsx:12` giữ nguyên `attributionControl: false`; `frontend/src/chiaSeLich.jsx:112` và `frontend/src/SoTay.jsx:327` giữ `.reading-paper`; không nhánh nào thêm `-n auto`. |
| Bảo vệ CSRF / cross-site & rate limit cho `POST /api/lich/doi_mua` | **ĐẠT** | `[chỉ đọc]` `backend/api/app.py:69-92` (`CrossSitePostGuardMiddleware`) tự động phủ mọi `POST` có `path.startswith("/api/")` (trả `403 cross_site` khi `Sec-Fetch-Site: cross-site`); `backend/api/app.py:296-298` gắn trước router. `backend/api/rate_limit.py:27-34` chỉ tính quota cho route gọi LLM, nên không đưa `/api/lich/doi_mua` (`0 USD`, giống `/api/lich/hoan_tac`) vào `ROUTE_WEIGHTS` là nhất quán. |

---

## 3. Tóm tắt kiểm 10 nhóm cấu trúc (`REVIEWER.md`)

1. **Import & ranh giới:** `0` import vòng ở cả BE và FE; `share_link.py` là module lá sạch trong `api/`. (Ghi nhận nhỏ: `doi_buoi_mua_khung` đặt trong `api/routes/undo.py` thay vì `llm/schedule_edit/` — xem Giỏ 2).
2. **Một việc một cửa:** wire format `#s=...` (`v:1, n, g, kd, nd`, `zlib` ↔ `CompressionStream("deflate")` RFC 1950) khớp hai chiều Python ↔ JS.
3. **Cơ chế gốc framework vs tự chế:** `RainSwapRequest` dùng `ConfigDict(extra="forbid")` + `Field(ge=1, le=5)` đúng chuẩn; tuy nhiên `doi_buoi_mua_khung` bỏ sót helper sẵn có `lt2.dung_thu` / `lt2.tam_dung` (**xem Giỏ 1 #2**).
4. **Biên tin cậy LLM ↔ Code:** cả `3A` và `3B` đều `0 USD` tất định, không thêm tool LLM.
5. **Lời dặn prompt:** không đổi prompt.
6. **Tính nguyên tử & race condition:** `POST /api/lich/doi_mua` khóa đúng `async with store.get_lock(cid):` và đọc lại `saved` trong khóa trước khi `save_itinerary(..., truoc=saved)` + `append`.
7. **Timeout / import I/O:** `segno` thuần Python nhẹ, sinh PNG trong `io.BytesIO`, chạy dưới semaphore sẵn có của export.
8. **An toàn log / xác thực / bí mật:** không lộ PII/bí mật; `CrossSitePostGuardMiddleware` phủ `/api/lich/doi_mua`.
9. **Kích thước & độ phức tạp:** gọn, đúng phạm vi (`share_link.py` 69 dòng, `chiaSeLich.jsx` 138 dòng, `undo.py` +121 dòng).
10. **Độ thật kiểm thử & khớp giao diện:** thiếu kiểm chứng âm tính (ngày nắng `0%` mưa) nên lọt lỗi kích hoạt sai chip `F5` (**xem Giỏ 1 #1**).

---

## 4. Danh sách Finding theo 3 Giỏ

### Giỏ 1 — Bắt buộc sửa ngay (`blocker` / `major`) — `2` mục (đều ở nhánh `3B`)

1. **[Major — `3B`] Điều kiện `coMua` hiện chip đổi buổi mưa trên CẢ ngày nắng `0%` mưa và ngày đã toàn điểm trong nhà** — `[frontend/src/LichV2.jsx:99-100]` (diff `3B` dòng 309–310; đối chiếu `[backend/llm/weather_forecast.py:339-340]` & `[backend/llm/planning_service.py:84-86, 114-123]`)
   - **Bằng chứng `[chỉ đọc code]`:** `NgayLich` kiểm `const coMua = duBaoNgay.some(g => /\b(mưa|dông|giông)\b/i.test(g?.cau || ""));`. Tuy nhiên, ở backend, `tt.dong_ngay(d)` (`weather_forecast.py:339-340`) **luôn** sinh chuỗi `"khả năng mưa cao nhất trong ngày X %, lượng mưa Y mm"` cho **mọi ngày có dự báo**, kể cả ngày nắng `0%` / `0,0 mm`. Ngoài ra, sau khi đã đổi hết sang điểm trong nhà, `dong_neu_mua` (`planning_service.py:121`) vẫn chứa chữ `"Nếu mưa ngày ...: các điểm trong ngày đều trong nhà..."`.
   - **Tác động:** Chip *"Đổi buổi này sang điểm có mái che"* bị hiện sai trên mọi ngày có dự báo thời tiết (kể cả trời nắng ráo), và vẫn tiếp tục hiện ngay trên thẻ lịch mới sau khi người dùng vừa bấm đổi xong (bấm lại sẽ báo lỗi `"Ngày này đã toàn điểm trong nhà..."`).
   - **Tiêu chí đóng kiểm chứng được:** Chỉ hiện chip khi ngày đó có dòng cảnh báo mưa ngưỡng cao (`/^Nếu mưa\b/i.test(g?.cau || "")`) **và** chưa phải trạng thái đã toàn trong nhà (`!/đều trong nhà/i.test(g?.cau || "")`), hoặc tốt hơn là chỉ hiện thêm khi ngày đó thực sự còn ít nhất 1 điểm ngoài trời (hoặc backend gắn cờ rõ trong `ghi_chu`). Bổ sung test xác nhận ngày nắng `10%` / `0,0 mm` không kích hoạt điều kiện hiện chip.

2. **[Major — `3B`] `doi_buoi_mua_khung` không lọc ngày đóng cửa (`dong_cua_thu`) và tạm dừng theo mùa (`tam_dung`)** — `[backend/api/routes/undo.py:45-54]` (diff `3B`; đối chiếu `[backend/llm/itinerary_v2/catalog.py:376-388]`)
   - **Bằng chứng `[đã chạy lệnh python đọc diem_v17.json]`:** Trong `12` điểm ban ngày `trong_nha` / `ca_hai` của `diem_v17.json`, có `1` điểm đóng cửa theo thứ là `kg_le_ba_dang` (*Không gian lưu niệm Lê Bá Đảng*, `dong_cua_thu: [0]` — đóng cửa Thứ 2). Hàm `doi_buoi_mua_khung` không lấy `ngay_thang` của ngày `ngay` trong `khung` và không gọi `lt2.dung_thu(d, ngay_thuc)` / `not lt2.tam_dung(d, ngay_thuc)`.
   - **Tác động:** Khi người dùng bấm chip đổi buổi mưa cho một ngày rơi vào **Thứ 2**, hệ thống có thể xếp *Không gian lưu niệm Lê Bá Đảng* vào lịch đúng ngày điểm này đóng cửa.
   - **Tiêu chí đóng kiểm chứng được:** Trong `doi_buoi_mua_khung`, parse `ngay_thuc` từ `khung.get("ngay_thang")` (nếu có) theo chỉ số `ngay - 1` và thêm điều kiện `lt2.dung_thu(d, ngay_thuc) and not lt2.tam_dung(d, ngay_thuc)` vào `ung_vien`. Bổ sung unit test ở `backend/tests/test_nhip3_f5_mua.py` cho một ngày Thứ 2 (ví dụ `2026-12-21`) khẳng định không chọn `kg_le_ba_dang`.

---

### Giỏ 2 — Minor / Nợ cấu trúc nhỏ (không chặn gộp, nên dọn nếu tiện) — `5` mục

1. **[Minor — `3A`] Guard cấu trúc phần tử trong `TrangChiaSeLich` khi token `#s=...` bị chế tay** — `[frontend/src/chiaSeLich.jsx:122-132]` (diff `3A` dòng 647–659): `giaiLinkLich` mới kiểm `Array.isArray(data.g)` nhưng chưa kiểm từng phần tử `ng` là object và từng `item` trong `ng.m` là mảng 3 phần tử. Nếu ai đó chế token nén chứa `{"v":1,"g":[null]}`, `ng.n` sẽ ném `TypeError` làm sập trang chia sẻ.
2. **[Minor — `3A`] `NutChepLink` nuốt lỗi im lặng khi `navigator.clipboard` không khả dụng** — `[frontend/src/LichV2.jsx:271-291]` (diff `3A` dòng 490–509): nếu mở qua HTTP không phải `localhost` (ví dụ IP LAN) hoặc bị chặn quyền clipboard, `writeText` ném lỗi và bị `catch` im lặng không báo người dùng. Ngoài ra `setTimeout` chưa dọn khi unmount.
3. **[Minor — `3A`] Vị trí QR trên bìa `.pptx` có thể chạm nhẹ mép dưới danh sách `diem_chinh`** — `[backend/api/pptx_v2.py:19-30]` (diff `3A` dòng 70–81): khối `diem_chinh` nằm `y=4.25..5.85` (`h=1.6`), còn QR đặt tại `y=5.78` (`0,07 in` giao nếu 4 dòng highlight xuống đủ cao). Thu `h` của `diem_chinh` về `1.45` khi `has_qr` sẽ sạch hoàn toàn.
4. **[Minor — `3B`] Bấm nhanh 2 chip đổi mưa của 2 ngày khác nhau đồng thời trên FE** — `[frontend/src/chat.jsx:318-347]` & `[frontend/src/LichV2.jsx:98-107]` (diff `3B`): `doiMuaTt` cục bộ theo từng `NgayLich` và `doiMua` không bật trạng thái đang xử lý chung (`pending`), nên bấm liền 2 ngày sẽ gửi 2 request song song (backend có `store.get_lock(cid)` nên không hỏng dữ liệu, chỉ nối 2 lượt liên tiếp).
5. **[Minor — `3B`] Ranh giới module của `doi_buoi_mua_khung`** — `[backend/api/routes/undo.py:37-90]` (diff `3B`): nghiệp vụ đổi điểm theo bảng `lt2.BangV2` đang đặt trong tầng route API (`api/routes/undo.py`) thay vì tầng domain (`llm/schedule_edit/`). Có thể chuyển sau ở đợt dọn nếu mở rộng thêm.

---

### Giỏ 3 — Gợi ý luật / rào máy cho code mới — `2` mục

1. **[Gợi ý — `3A`] Chuyển inline `style={{ ... }}` ở `TrangChiaSeLich` sang class CSS** — `[frontend/src/chiaSeLich.jsx:112-135]`: dù CSSOM của React không bị `style-src 'self'` chặn trực tiếp, gom vào class trong CSS giúp đồng bộ Mẫu 3 (Sáng/Tối + `.reading-paper`) và tránh inline style lan rộng.
2. **[Gợi ý — `3B`] Thêm test tích hợp middleware `CrossSitePostGuardMiddleware` cho `/api/lich/doi_mua`** — `[backend/tests/test_nhip3_f5_mua.py:209-210]`: hiện test gắn trực tiếp `undo_router` lên `FastAPI()` trống nên không đi qua middleware của `app.py`; thêm 1 case gửi `Sec-Fetch-Site: cross-site` qua `create_app` (hoặc bọc `CrossSitePostGuardMiddleware`) để khóa hồi quy bảo mật.

---

## 5. Kết luận & Đối chiếu Vòng 2 (`git diff 762725d9..39622ae4`)

- **Kiểm toán Vòng 2 (`22:21 05/12/2026`, `[đã đọc git diff 762725d9..39622ae4]` + `git merge-tree`):**
  1. **Giỏ 1 #1 (`[frontend/src/LichV2.jsx:101-102]`):** **ĐÃ ĐÓNG.** `coMua` đã thu hẹp đúng về `/^Nếu mưa\b/i.test((g?.cau || "").trim()) && !/đều trong nhà/i.test(g?.cau || "")` — không còn khớp nhầm dòng dự báo ngày nắng `0%` (`"khả năng mưa..."`) và không hiện lại trên ngày đã toàn điểm trong nhà.
  2. **Giỏ 1 #2 (`[backend/api/routes/undo.py:52-56, 73]` & `[backend/tests/test_nhip3_f5_mua.py:95-114]`):** **ĐÃ ĐÓNG.** `doi_buoi_mua_khung` đã parse an toàn `ngay_thuc` từ `khung.get("ngay_thang")` (`contextlib.suppress(ValueError)`), lọc `lt2.dung_thu(d, ngay_thuc) and not lt2.tam_dung(d, ngay_thuc)`, và có test Thứ Hai `2026-12-21` kiểm chứng trực tiếp.
  3. **Ma trận chồng file sau Vòng 2:** không đổi — `App.jsx` auto-merge sạch, `LichV2.jsx` chỉ xung đột 1 dòng import (`CloudRain` + `Link2` + `nenLinkLich`).
- **Nhánh `p35-nhip3-f2-sotay` (`26b5f705` — Bước `3A`):** **`APPROVED`** (`0` Giỏ 1).
- **Nhánh `p35-nhip3-f5-mua` (`39622ae4` — Bước `3B`):** **`APPROVED`** (`0` Giỏ 1).
- **Nhịp 3 tổng thể (Vòng 2):** **`APPROVED`** — đủ điều kiện gộp `--squash` `3A` + `3B` vào `main`, xử lý 1 dòng import ở `frontend/src/LichV2.jsx:2`, `npm run build`, `check_fast.sh` và chạy kiểm trình duyệt `1536×695` & `390×844` ở `3C`.

---

## 6. ĐÃ MỞ / CHƯA MỞ / CHƯA LÀM

- **ĐÃ MỞ:** `session_prompt/REVIEWER.md`, `report_agent/2026-12-05/LO_TRINH_4_NHIP_CHIA_NHO.md`, `session_prompt/HIEN_TRANG.md`, `session_prompt/VIEC_DANG_MO.md`, `data/bo_nho_agent/MEMORY.md`, trọn bộ `git diff main..p35-nhip3-f2-sotay` (`14` tệp) và `git diff main..p35-nhip3-f5-mua` (`7` tệp), cùng các tệp nền đối chiếu: `backend/api/app.py`, `backend/api/rate_limit.py`, `backend/api/routes/undo.py`, `backend/api/routes/export.py`, `backend/api/routes/handbook.py`, `backend/api/docx_export.py`, `backend/api/pptx_v2.py`, `backend/api/route_deps.py`, `backend/llm/trip_handbook.py`, `backend/llm/planning_service.py`, `backend/llm/weather_forecast.py`, `backend/llm/itinerary_v2/catalog.py`, `frontend/src/SoTay.jsx`, `frontend/src/LichV2.jsx`, `frontend/src/chat.jsx`.
- **ĐÃ CHẠY (chỉ đọc, `$0 USD`):** `git diff --stat`, `git diff`, `git merge-tree --write-tree --name-only p35-nhip3-f2-sotay p35-nhip3-f5-mua`, `git grep` kiểm `dong_du_bao` / `dong_cua_thu` / `attributionControl` / `reading-paper` / `localStorage`, và 1 lệnh `uv run python -c` đếm điểm `trong_nha`/`ca_hai` có `dong_cua_thu` trong `data/phase_9/lich_trinh/diem_v17.json` (`1/12` điểm: `kg_le_ba_dang` đóng Thứ 2).
- **CHƯA MỞ:** `.env`, mọi tệp `*sealed*`, thư mục `knowledge-base-hue/`.
- **CHƯA LÀM (ngoài ranh giới chỉ đọc):** chưa chạy `pytest` trên worktree từng nhánh, chưa `npm run build`, chưa bật server hay chạy Playwright kiểm trực quan `1536×695` & `390×844` (thuộc bước vá và `3C`).
