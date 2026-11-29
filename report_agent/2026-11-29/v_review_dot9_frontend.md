# Review: Đợt 9 Nhịp 1 — Frontend (`p26-c-dot9-frontend`)

Decision: ready_for_user_confirmation
Người kiểm: verifier (Review chéo độc lập Đợt 9)
Date: 16:31 29/11/2026
Canonical guide: `/home/minhhieu/hue_rag/data/dot9_chuan_bi_2026-11-29/KE_HOACH_DOT9.md` (`sha256: 3766922397f0`)
Implementation report: `report_agent/2026-11-29/c_dot9_nhip1.md` (`p26-c-dot9-frontend @ e7d0f1030cfc825451761e19990dccfb77cdae2e`)

## 1. Phạm vi đã review

- Kiểm tra trạng thái Git và đối chiếu diff đầy đủ `git diff 741eb370..e7d0f103` (17 file, `+416 / -117`): `backend/tests/test_static_ui.py`, `frontend/src/App.jsx`, `GioiThieu.jsx`, `HoSo.jsx`, `HoiBangAnh.jsx`, `KhamPha.jsx`, `LenKeHoach.jsx`, `LichV2.jsx`, `SoTay.jsx`, `TrangChu.jsx`, `chat.jsx`, `lich_ics.js`, `markdown.js`, `moDauWeb.js`, `route.js`, `song/song.css`, `report_agent/2026-11-29/c_dot9_nhip1.md`. Không có file ngoài phạm vi (`backend/api/**`, `backend/llm/**`, `backend/ops/**`, `backend/config/**`, `bai_hoc/**`, `session_prompt/**` đều nguyên vẹn).
- Đọc trực tiếp phần mã đã sửa trong các file trọng yếu (`App.jsx`, `LichV2.jsx`, `chat.jsx`, `HoiBangAnh.jsx`, `SoTay.jsx`, `lich_ics.js`, `GioiThieu.jsx`, `ChoO.jsx`) trong thư mục kiểm tách riêng `/tmp/hr_v_dot9_frontend` (đã xoá sạch sau khi kiểm).
- Tự build lại `frontend/dist` (`npm --prefix frontend run build`), tự chạy lại các test tĩnh/UI và probe Node độc lập.

## 2. Findings

**Không có `blocker` và không có `major`.**

- `minor-1` (`frontend/src/LichV2.jsx:512-516`, `taiPptx`): khi `!r.ok` mà response `409` không có JSON `error.message`, `taiPptx` rơi về `"Chưa tải được file — thử lại sau."` thay vì có fallback riêng cho `r.status === 409` như `NutIcs` (`LichV2.jsx:409`). Không chặn vì backend trả `409` kèm JSON `error.message`.
- `minor-2` (`frontend/src/LichV2.jsx:551`, `XuatLich`): nút `"Sổ tay cho chuyến đi"` không `disabled={!!dang}` trong lúc đang tải PPTX (khi bấm sẽ điều hướng sang `#/so-tay`). Không chặn chức năng.

## 3. Cách người kiểm chạy lại thật

Tách mã commit `e7d0f103` ra `/tmp/hr_v_dot9_frontend` (nối `data`, `.venv`, `frontend/node_modules`, `git init -q` cục bộ trong `/tmp` để `git check-ignore` trong `test_static_ui.py` chạy được mà không chạm repo chính), rồi chạy:

1. `git diff --check 741eb370..e7d0f103`
2. `cd /tmp/hr_v_dot9_frontend && npm --prefix frontend run build`
3. `cd /tmp/hr_v_dot9_frontend && uv run --no-sync python -m pytest backend/tests/test_static_ui.py backend/tests/test_mo_dau_web.py backend/tests/test_anh_tra_loi.py backend/tests/test_the_khach_san.py backend/tests/test_tim_bai.py -q`
4. `grep -rni "chưa kiểm" frontend/src/ frontend/dist/`
5. Probe Node độc lập kiểm tra `parseHash('#/hoi-bang-anh')`, `parseHash('#/tro-ly/anh')`, `parseHash('#/tro-ly')` và `dungIcsV2` với `o_dau.nhan` mới (`"Gợi ý theo vị trí và hạng sao. Hãy xem giá và phòng còn trống trên trang đặt phòng."`).

## 4. Kết quả quan sát

- `git diff --check 741eb370..e7d0f103`: thoát `0`, không lỗi whitespace/conflict.
- `npm --prefix frontend run build`: thoát `0`, `72 modules transformed`, build `dist/` xong trong `568ms`.
- `pytest` 5 file (`test_static_ui.py` gồm 3 ca mới `test_dot9_*`, cùng `test_mo_dau_web.py`, `test_anh_tra_loi.py`, `test_the_khach_san.py`, `test_tim_bai.py`): **`13 passed, 1 warning in 11.12s`** (lưu ý: `test_static_ui.py` có 1 lần fail trước đó khi thư mục `/tmp/hr_v_dot9_frontend` chưa có `.git` cho `git check-ignore`; sau `git init -q` chạy lại đạt đủ `13 passed`).
- `grep -rni "chưa kiểm" frontend/src/ frontend/dist/`: thoát `1` (`0` dòng khớp ở cả mã nguồn lẫn bản build `dist/`).
- Probe Node độc lập: `NODE_PROBE_OK 2`, xác nhận `parseHash('#/hoi-bang-anh')` trả `{page: "tro-ly", hoiAnh: true}` và `dungIcsV2` sinh sự kiện `"Gợi ý giờ nhận phòng"` / `"Gợi ý giờ trả phòng"` kèm `"Đây là giờ gợi ý..."` và `0` chữ `"chưa kiểm"`.
- Bất biến đã kiểm: thẻ cũ giữ nút cục bộ (`Sao chép lịch`, `In / Lưu PDF`, `Sửa — điền lại biểu mẫu`) nhưng ẩn nút xuất server/Sổ tay; `/api/lich/ics` khi HTTP lỗi (`409`) không rơi về `dungIcsV2` client; `hoanTac` chỉ khoá nút khi `r.status === 409`.

## 5. Giới hạn hoặc phần chưa chạy

- Chưa chạy trình duyệt thật (Playwright E2E) và chưa kiểm hợp đồng tích hợp end-to-end với nhánh backend `p26-b-dot9-backend` (chưa nhận bàn giao backend lúc review frontend). Việc test tương tác trình duyệt thật và đối chiếu `lich_rev`/`409` với backend đang chạy sẽ làm ở bước kiểm backend & `eval` Playwright.

## 6. Decision và bước tiếp theo

- **READY** cho nhánh `p26-c-dot9-frontend @ e7d0f1030cfc825451761e19990dccfb77cdae2e`.
- Lượt review này KHÔNG cho biết gì: hành vi trình duyệt thật khi backend `409 lich_da_cu` / `hoan_tac` / unmount ảnh đang bay và đối chiếu `lich_rev` với backend. Hướng rộng hơn: chạy đối chiếu hợp đồng với `backend` ngay khi nhánh backend xong, rồi giao `eval` chạy Playwright E2E trên bản ghép.
