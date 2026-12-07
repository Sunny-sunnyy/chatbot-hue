# Report 4B — Gói B.3 Vá Hạ tầng `deploy/01..05` & Guides (`$0,00 USD`, KHÔNG chạy `terraform apply`)

- **Thời gian:** `11:18 07/12/2026` (giờ `date`)
- **Nhánh:** `p36-nhip4-b3-deploy` (nền `main @ 52ee0cf0`)
- **Chi phí API trả phí / AWS:** `$0,00 USD` (`0` tài nguyên AWS tạo mới)

## 1. Hệ thống làm được gì ↔ chưa làm được gì

| Hạng mục | Trạng thái | Chi tiết |
|---|---|---|
| Cắt layer `chown` `497 MB` trùng lặp & bỏ nhị phân `uv` (`56,8 MB`) khỏi ảnh cuối (`Dockerfile`) | **Làm được** | Dựng thử từ commit `4A` (`b768eca8`): dung lượng ảnh giảm từ `3,50 GB` xuống **`2,63 GB`** (layer `mkdir/chown` cuối chỉ còn **`28,7 kB`**), `NO_UV_OK`, `269` bài kho khớp băm, `0` file cấm, smoke không mạng PASS. |
| Gắn volume `./state:/app/state` + `HUE_STATE_DB_PATH`, trần IP `200/1000`, `MALLOC_ARENA_MAX=2`, chờ Qdrant `status == "green"` & `points_count > 0`, `stop_grace_period: 35s` (`compose.yml`, `thu_o_may.sh`) | **Làm được** | Test `docker restart` container `app` giữ nguyên hội thoại & lịch trình trong `hue_state.sqlite3` (`RESTART_SQLITE_OK`). |
| Mở `/health` trước `auth.caddy` cho uptime monitor bên ngoài, giữ khóa `/` & `/api/*` (`Caddyfile`) | **Làm được** | Test thực trên Caddy `2.11.7` + `auth.caddy`: `/health` không mật khẩu đi thẳng vào FastAPI (trả `503` vì chưa bật Qdrant/key, không `401`), `/` không mật khẩu trả `401`, `/` có mật khẩu trả `200`. |
| Dời `hue-rag-scheduler-role` sang tầng `01` + quyền hẹp `s3:PutObject` `feedback-backups/*` · Mở máy Free Plan `c7i-flex.large`/`m7i-flex.large` (`dynamic credit_specification` chỉ cho `t*`) + cặp lịch `23:30`/`07:00` + `user_data.sh.tftpl` (AWS CLI v2 `.zip`, `journald 200M`, `zram-tools`, `/srv/hue/state 0700`, timer sao lưu `feedback_events.jsonl` `22:55`) | **Làm được** | `terraform fmt -check` + `terraform validate` PASS 100% trên cả 3 tầng `01`, `03`, `04`; regex `instance_type` chấp nhận `t3a.*`, `c7i-flex.large`, `m7i-flex.large` và từ chối `t4g.medium`/`c7g.large`. |
| Mở rộng tầng `04` CloudWatch (9 Metric Filters gồm `SoTayRequests`, `HoSoRequests`, `AnhRequests` + `status: loi`, Truy vấn 2 cộng đủ 5 nguồn OpenAI, biến `status_check_treat_missing_data`) & đồng bộ Guides `0, 3, 4, 5, 6, 7` | **Làm được** | `terraform validate` PASS; kiểm mẫu offline khớp đủ 5 nguồn OpenAI; Guide 7 có bước `aws s3 sync feedback-backups/` trước `aws s3 rm`. |
| Áp hạ tầng thật lên AWS (`terraform apply`) | **Chưa làm (chờ Hiếu duyệt riêng)** | Đúng ranh giới: không tự chạy `terraform apply`. |

## 2. Lệnh kiểm & đầu ra

- `ruff check backend deploy/02_dong_goi_va_day_len/docker/dung_ngu_canh.py` → `All checks passed!` (`0` lỗi).
- `bash -n` toàn bộ `deploy/**/*.sh` → `BASH_N_OK`.
- `terraform fmt -check -diff` & `terraform validate` trên `01`, `03`, `04` → **`Success! The configuration is valid.`** (cả 3 tầng).
- Kiểm regex `variables.tf` + 5 nguồn CloudWatch offline → `GATE3_REGEX_AND_GATE4_FILTERS_OK`.
- `dung_anh.sh b768eca8` → **`XONG: hue-rag-app:b768eca · 2.63GB · 269 bài kho · 0 file cấm · smoke không mạng OK`**.
- Cổng #5 (`docker history`, `NO_UV_OK`, Caddy `/health` vs `/`, `docker restart` SQLite WAL) → **`GATE5_ALL_PASS`**; đã dọn sạch `0` container, `/tmp/hr_4b_gate5.*` và xóa ảnh thử `hue-rag-app:b768eca`.

## 3. Tự hoãn & dòng kết

- **Tự hoãn:** Chưa chạy `thu_o_may.sh len` toàn bộ stack có Qdrant + OpenAI (Qdrant `:6335` đang tắt, tránh tiêu phí không cần thiết; thay bằng test trực tiếp Docker `dung_anh.sh` + Caddy `2.11.7` + `docker restart` SQLite WAL `$0 USD`).
- **Phép này KHÔNG cho biết gì:** Chưa chạy `terraform plan`/`apply` thật trên tài khoản AWS (chờ Hiếu gật đầu sau `4C`). **Hướng rộng hơn:** Đã chủ động thêm `dynamic "credit_specification"` cho họ `t*` tránh lỗi AWS `InvalidParameterCombination` khi chạy `c7i-flex.large`/`m7i-flex.large` trên Free Plan. **Đếm rẻ nhất:** Đã kiểm chứng toàn bộ cục bộ `$0 USD`.
