# Báo cáo Bước `2C` (`p34-nhip2-config-fe-ci`) — `21:30 05/12/2026`

- **Phạm vi:** Nhịp 2 Bước `2C` (Hạng `#9` gọt `settings.yaml < 60` dòng Pha 1, sửa phạt oan `[11+]` ở Eval, `.github/workflows/ci_tier1.yml`, `evaluation/handover_criteria.py` + Hạng `#10` kéo 1 ngón `TrangBanDo.jsx`, xoắn ốc vàng `tachGhim`, `React.lazy` & bỏ bão prefetch 4G).
- **Chi phí API:** **`$0,00 USD`** (chỉ chạy kiểm chứng offline trên `/tmp/hr_2c`).

## 1. Bảng kết quả (người dùng làm được / chưa làm được)

| Mục | Trạng thái | Chi tiết thực thi (`file`) |
|---|---|---|
| Hạng `#9`: `settings.yaml < 60` dòng (Preset v1) | **Đã làm** | `backend/config/settings.yaml` rút từ `191` dòng (`62,2 KB`) xuống **`46` dòng** (`preset: v1`), giữ nguyên mọi khóa `dong_goi.sh` & `9` đường dẫn `../data/...` của `dung_ngu_canh.py`; `backend/core/settings_loader.py` mở rộng `_PRESET_V1` bảo toàn 100% tương thích ngược. |
| Hạng `#9`: Sửa phạt oan `[11+]` ở Eval | **Đã làm** | `backend/evaluation/full_corpus_eval.py` xuất đầy đủ sổ nguồn `trace.so_nguon` vào `row["sources"]` & `context_sources = len(trace.so_nguon)` để `faithfulness_eval.resolve_row_sources` chấm đúng cả trích dẫn `[11+]`. |
| Hạng `#9`: CI Tầng 1 & `handover_criteria.py` | **Đã làm** | `.github/workflows/ci_tier1.yml` (gọn, không dùng `-n auto`, chạy `ruff`, pytest nhanh, `npm run build`); `backend/evaluation/handover_criteria.py` xuất bảng `TC1..TC5` trong `< 0,5s` (`TC5 PASS`). |
| Hạng `#10`: Bản đồ Mobile 1 ngón & Xoắn ốc vàng | **Đã làm** | `frontend/src/TrangBanDo.jsx` bật `dragging: true, scrollWheelZoom: true` (giữ `attributionControl: false`); nâng cấp `tachGhim()` sang xoắn ốc góc vàng (`GOC_VANG = 2.39996`, tối đa `60` bước ở `TrangBanDo.jsx` & `36` bước ở `BanDoLich.jsx`). |
| Hạng `#10`: `React.lazy` & dẹp bão prefetch 4G | **Đã làm** | `frontend/src/App.jsx` tách lazy `ChoO`, `GioiThieu`, `KhamPha`/`LinhVuc`/`Bai`, `LenKeHoach`/`LenKeHoachV2` cùng `TrangBanDo`/`TheoDoi`, đồng thời gỡ vòng prefetch tự động `layChoO`/`taiTrangBanDo`/`layBanDo` lúc mới mở trang. |
| Tự hoãn (đúng phạm vi `LO_TRINH`) | — | Không tách `chat.jsx` thành 5 file, không dựng mới Vitest (giữ đúng quyết định `LO_TRINH_4_NHIP_CHIA_NHO.md`). |

## 2. Lệnh kiểm & đầu ra thật (trên `/tmp/hr_2c`)

| Lệnh kiểm | Đầu ra thật |
|---|---|
| `cd /tmp/hr_2c/frontend && npm run build` | `✓ built in 641ms` (`0` cảnh báo; tách riêng `BanDoLich 155.55 kB`, `TrangBanDo 15.22 kB`, `LenKeHoach 14.85 kB`, `KhamPha 13.27 kB`, `GioiThieu 10.85 kB`, `ChoO 4.97 kB`, `TheoDoi 3.80 kB`) |
| `VIRTUAL_ENV=/home/minhhieu/hue_rag/.venv uv run --active ruff check backend/` | `All checks passed!` (`0` lỗi) |
| `PYTHONPATH=backend ... python -m evaluation.handover_criteria` | Bảng `TC1..TC5` (`TC5 PASS: settings.yaml=46 dòng (<60), check_fast=có`) |
| `VIRTUAL_ENV=/home/minhhieu/hue_rag/.venv uv run --active pytest -q` (`5` tệp chạm đường đổi) | `46 passed in 10.22s` |
| `VIRTUAL_ENV=/home/minhhieu/hue_rag/.venv bash scripts/check_fast.sh` | `All checks passed!` + `28 passed, 10 warnings in 14.52s` (`< 25s`) |

- **Lưu ý gộp ở `2E`:** Nhánh `2C` và nhánh `2B` (`c252b6d5`) cùng sửa `backend/config/settings.yaml` (nhánh `2C` đã gỡ sẵn 2 tokenizer cũ trong `_PRESET_V1` của `settings_loader.py` nên gộp chọn bản `2C` của `settings.yaml` là đủ cả hai).
- **Một dòng cuối:** Phép kiểm offline này KHÔNG chạy trình duyệt mobile cảm ứng thật trên `390×844` (sẽ xác minh khi gộp/smoke); hướng rộng hơn thấy được: `LichV2.jsx` vẫn được nạp tĩnh qua `App.jsx`/`chat.jsx` nên `index-*.js` còn `~449 kB` (`141 kB` gzip) trong khi `BanDoLich` (Leaflet `155 kB`) và 7 trang phụ đã tách rời; đếm rẻ nhất bằng `npm run build` (`641ms`, `0 USD`).
