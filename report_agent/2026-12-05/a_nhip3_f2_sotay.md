# Báo cáo Bước `3A` (`p35-nhip3-f2-sotay`) — `21:51 05/12/2026`

- **Phạm vi:** Nhịp 3 Bước `3A` (`F2` nút chép link nén `#s=...` stateless + Mã QR góc bìa `.pptx`/`.docx` + danh mục nguồn cuối `.docx` + mục *"Nơi ở gợi ý trong lịch"* `0 USD` cuối cả `#/so-tay` và `.docx`).
- **Dependency thêm mới (A tự duyệt theo `Session_Prompt.md` §4):** `segno==1.6.6` (pure Python, `0` transitive deps, ~70 KB, tạo QR PNG trong RAM không tạo tệp tạm).
- **Chi phí API:** **`$0,00 USD`**.

## 1. Bảng kết quả
| Hạng mục | Trạng thái | Tệp chạm |
|---|---|---|
| Link nén `#s=...` stateless + nút **Chép link** | **Đã làm** | `backend/api/share_link.py`, `frontend/src/chiaSeLich.jsx`, `frontend/src/route.js`, `frontend/src/App.jsx`, `frontend/src/LichV2.jsx` (F5 trên `#/len-ke-hoach` không có `#s=` vẫn về trang sạch, `0` DB tài khoản) |
| Mã QR góc bìa `.pptx` & `.docx` + nguồn cuối `.docx` | **Đã làm** | `backend/api/pptx_v2.py`, `backend/api/routes/export.py`, `backend/api/docx_export.py`, `backend/api/routes/handbook.py` (`0` ghi công ảnh, ảnh QR PNG thật trong `ppt/media/` và `word/media/`) |
| Mục *"Nơi ở gợi ý trong lịch"* (`0 USD`, không LLM, không giá phòng) | **Đã làm** | `backend/llm/trip_handbook.py` (`dan_y` + `muc_luu_tru`), `backend/api/routes/handbook.py` (tự render ở cả `#/so-tay` lẫn `.docx`) |

## 2. Lệnh kiểm & đầu ra thật (trên `/tmp/hr_3a`)
- `cd frontend && npm run build`: `✓ built in 652ms` (`0` cảnh báo)
- `uv run ruff check backend/`: `All checks passed!` (`0` lỗi)
- `uv run pytest -q backend/tests/test_nhip3_f2_sotay.py backend/tests/test_trip_handbook.py backend/tests/test_slide_designer.py`: **`51 passed in 7.52s`**
- `bash scripts/check_fast.sh`: **`28 passed in 18.39s`** (`< 25s`)
- **Một dòng cuối:** Phép kiểm offline này đã xác minh XML/PNG thật của `.pptx`/`.docx` và round-trip nén `#s=...`; chưa mở trình duyệt bấm thử nút `Chép link` trên `1536×695` & `390×844` (sẽ kiểm cùng `F5` ở Bước `3B`/`3C`); đếm rẻ nhất bằng `test_nhip3_f2_sotay.py` (`< 1s`, `0 USD`).
