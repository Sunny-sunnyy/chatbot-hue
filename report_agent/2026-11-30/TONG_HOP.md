# Tổng hợp đợt `30/11/2026` — Vá 2 vòng `deploy/ 01–05` & `A-12` sau soát GPT 6.2 Sol

**Thời gian:** `08:12 – 10:56 30/11/2026` (giờ `date`)
**Điều phối:** Session A (`agy` CLI + `/swarm` gồm `deploy-infra`, `deploy-docs`, `backend`, `verifier`, `audit-data`, `audit-planner`, `audit-ai`, `monitor`)
**Phạm vi:** Chốt 2 câu còn treo từ tối `29/11`, vá trọn 2 vòng `deploy/ 01–05` và lỗi `A-12`/retry/`lap_lich_tu_do`/cache sau 2 vòng soát GPT 6.2 Sol, tạo `guides/KICH_BAN_TEST_E2E_TOAN_BO_DU_AN.md`, khảo sát E2E 4 mũi trang `https://huetripo.hue.gov.vn/`, soạn đề bài đối chiếu cho GPT 6.2 Sol, và kết phiên bàn giao sang phiên mới. Bộ B niêm phong (`35` ca / `60` lượt) vẫn giữ nguyên chưa mở.

---

## 1. Quyết định chủ dự án đã chốt sáng `30/11/2026`

1. **`P0-1` Gói tài khoản AWS `$100`:** Hiếu xác nhận trực tiếp trên AWS Console tài khoản mới là **gói trả phí (`Paid plan`)** → giữ nguyên cấu hình `t3a.medium` / `t3a.large`, đồng thời bổ sung `aws_account_id` + `allowed_account_ids` vào cả 3 tầng Terraform `01`, `03`, `04`.
2. **`P0-5` Chính sách mật khẩu cửa vào trang web AWS:** Hiếu chốt **mặc định bật 1 mật khẩu chung ở cửa vào bảo vệ toàn bộ trang web hue_rag** (lưu ngoài thư mục gói nâng cấp tại `/srv/hue/config/auth.caddy`), kèm sẵn **hướng dẫn thao tác ~1 phút gỡ mật khẩu mở cửa tự do sát ngày demo và bật khoá lại khi cần** (Guide 6 mục `3.6`).

---

## 2. Các mốc đã `--squash` lên `main` (`0 USD`)

1. **Vòng 1 — Vá trọn `P0-1..P0-5` + `P1` deploy (`9dd1c863`) & vá `A-12` (`9ad1c283`):**
   - `main @ 9dd1c863` (`34` file `deploy/`, gộp `--squash` từ `p27-fix-deploy-infra` @ `81e90a84` + `p27-fix-deploy-docs` @ `27409f6e`): tách `hue-rag-bootstrap-policy.json` khỏi `hue-rag-deploy-policy.json`, thêm `aws_account_id` & `allowed_account_ids`, sửa dấu `'` thành `ACME` tại `03/main.tf:105`, dùng `templatefile` render `cw_agent_config.json.tftpl` + thêm widget `EC2 CPUCreditBalance (Standard)`, thiết lập `/srv/hue/config/auth.caddy` + `Cache-Control: private` + keepalive `60s`/`75s`, sửa `dong_goi.sh` (`yaml.safe_load`), `dung_anh.sh` (smoke không mạng), `day_ecr.sh` (`describe-image-scan-findings` theo `imageDigest` + S3 manifest), `kiem_tra_sach_tai_nguyen.sh`, và đồng bộ Guide `0–7` (`aws ssm start-session`, `--base-url http://127.0.0.1:8000`, `aws logs test-metric-filter`, mục `3.6` tắt/bật mật khẩu 1 phút).
   - `main @ 9ad1c283` (`3` file `backend/`, gộp `--squash` từ `p27-fix-bo-a` @ `c457bde6`): thêm `trace.emergency_by is None` vào `_before_model`, `web_gate_open`, `set_notice`, và xử lý đường chạy song song `spec` trong `_merge_spec`, kèm unit test khoá cả 3 đường (`turn`, `stream`, `parallel`).
   - `main @ e01031e6`: cập nhật hiện trạng và sổ việc sau Vòng 1.

2. **Soát vòng 2 với GPT 6.2 Sol (`09:04 – 09:22 30/11/2026`):**
   - Đề bài: `gửi chatgpt/2026-11-30/DE_BAI_6_2_SOL_SOAT_VONG_2_DEPLOY.md`.
   - Kết quả: `gửi chatgpt/2026-11-30/KET_QUA_6_2_SOL_SOAT_VONG_2_DEPLOY.md` (**`GO sau khi vá P0`**) — xác nhận phần lõi đã sạch (`ACME`, `OpenDataChannel`, định dạng thời gian CWAgent, keepalive `60s/75s`, Frontend tương thích Basic Auth), đồng thời chỉ ra các lỗi thực tế mới để vá ở Vòng 2.

3. **Vòng 2 — Đóng các điểm thực tế sau soát 6.2 Sol (`24552ed8` & `1f59ab97`):**
   - `main @ 24552ed8` (`12` file `deploy/`, gộp `--squash` từ `p27-fix2-deploy-infra` @ `94cb9747` + `p27-fix2-deploy-docs` @ `f7f65057`):
     - `Caddyfile`: đưa `import /etc/caddy/auth.caddy` lên đầu khối `route { ... }` kèm `handle_errors 401` (`Cache-Control: no-store`) để phản hồi `401` không dính `immutable`.
     - `day_ecr.sh`: thêm tuỳ chọn `--chi-s3` (resume S3 bỏ qua `docker push` tránh vướng `IMMUTABLE`) và tách cột findings bằng `IFS=$'\t'`.
     - `kiem_tra_sach_tai_nguyen.sh`: hỗ trợ `EXPECTED_ACCOUNT_ID`, bọc lỗi `sts get-caller-identity`, ưu tiên thoát `2` (`UNKNOWN`) trước `1` (`CON_SOT`).
     - `hue-rag-deploy-policy.json`: bổ sung `ec2:DeleteVolume` (`ap-southeast-1`) cho lệnh dọn EBS sót.
     - Guide `0, 2, 4, 5, 6, 7`: bỏ `env | grep '^AWS_'` thay bằng `unset` + `compgen -v AWS_`, tạo `auth.caddy` fail-closed qua tệp tạm `chmod 600` + `curl -u "$AUTH_USER"`, sửa Guide 6 mục `3.6` chịu chạy mở demo 2 lần (`khoá → mở → mở lại → khoá` kiểm `401 → 200 → 200 → 401`) + bọc `( set -euo pipefail; ... )`, mở rộng cổng `aws logs test-metric-filter` Guide 5 đủ 3 mã lỗi thật + `exit 1` khi lệch + sửa Query 5 + `systemctl disable --now` khi dừng CW Agent + `describe-volumes` sau phá `03`.
   - `main @ 1f59ab97` (`6` file `backend/`, gộp `--squash` từ `p27-fix2-bo-a` @ `f9f2a2e2`):
     - `assistant.py`: giữ `emergency_by` qua `_co_the_thu_lap_lich` và nhánh chạy lại trong `answer_turn_stream_parallel` (lượt kế tiếp vẫn tạo `AnswerTrace()` mới sạch).
     - `lap_lich_tu_do.py`: bổ sung 7 cụm dấu hiệu cấp tính (`méo miệng`, `yếu nửa người`, `đau ngực`, `khó thở`, `ngất xỉu`, `co giật`, `bất tỉnh`).
     - `cache_tra_loi.py`: loại mọi trace có `trace.emergency_by is not None` khỏi cache trả lời.
   - `main @ 02305bf8`: cập nhật hiện trạng, sổ việc và đẩy `origin/main`.

---

## 3. Bằng chứng kiểm chứng trực tiếp trên `main` (`0 USD`)

- **Kiểm tra trực tiếp sau gộp Vòng 2 (`main @ 1f59ab97`):**
  - `find deploy -name '*.sh' -print0 | xargs -0 -n1 bash -n` → `BASH_N_OK`
  - `terraform fmt -check -recursive deploy/` → `TF_FMT_OK`
  - `cd /home/minhhieu/hue_rag/backend && uv run --offline --no-sync python -m pytest tests/test_len_lich_dan_trang.py tests/test_dot9_lap_lich_tu_do.py tests/test_dot9_preflight.py tests/test_so_vet.py tests/test_noi_dong_tam_ngung.py tests/test_luoi_cuoi_bao.py -q` → **`151 passed, 1 warning in 17.13s`**
- **Kiểm tra bổ sung của `@verifier` trên 3 nhánh Vòng 2 trước khi gộp (`v_review_deploy_vong1_vong2.md`):**
  - Mô phỏng Bash trích đúng khối lệnh Guide 6 mục `3.6`: `khoá → mở → mở lại → khoá` giữ nguyên hash trong `auth.caddy.khoa` (`GUIDE6_3_6_SEQUENCE_OK`, thiếu backup thoát `1`).
  - Mô phỏng cô lập `kiem_tra_sach_tai_nguyen.sh`: `sts-fail → 2`, `wrong-account → 1`, `mixed → 2`, `only-sot → 1`, `clean → 0` (5/5 PASS).
  - Mô phỏng `day_ecr.sh --chi-s3` với `description` nhiều từ & tệp ngoài `SHA256SUMS`: parse đúng, bỏ qua `docker`, upload đúng manifest với `--no-follow-symlinks`.
  - `test_cache_tra_loi.py` (offline `-k`, bỏ 5 ca Qdrant) → `21 passed, 5 deselected`; `test_b6_tra_web.py` (offline `-k`, bỏ 13 ca Qdrant) → `157 passed, 13 deselected`.
- **Chưa kiểm (ranh giới máy/sandbox):** `docker build`, `caddy validate` trên container thật, `terraform validate`/`plan`/`apply`/`destroy`, `aws logs test-metric-filter` trên AWS thật, và 18 ca pytest phụ thuộc Qdrant `:6335`.

---

## 4. Hướng dẫn test E2E, Khảo sát `huetripo.hue.gov.vn` & Bàn giao phiên mới

- **Đã hoàn tất & gộp `main @ be350e4b` (`p27-e2e-test-guide` @ `d91aafe6`):** `@deploy-docs` tạo `guides/KICH_BAN_TEST_E2E_TOAN_BO_DU_AN.md` (`331` dòng, `11` phần `0 → 10`, `36` ca tick gồm `20` ca `[Lõi]` chạy nhanh ~10–15 phút), qua `@verifier` đối chiếu 100% mã nguồn hiện tại (`0` từ `"cờ"`, `3/3` khối bash qua `bash -n`).
- **Khảo sát 4 mũi trang tham khảo `https://huetripo.hue.gov.vn/` (`10:20–10:46 30/11/2026`, `0 USD`):** lưu tại `data/tham_khao_huetripo_2026-11-30/` (ngoài git):
  - `01_UI_UX_VA_ANIMATION.md`: trang chủ dùng `GSAP 3.12.5 + ScrollTrigger` (`once: true` chạy mượt 1 lần, nhưng không check giảm chuyển động và `4/10` trang desktop tràn ngang); khung chat có nút phóng to `.is-expanded`.
  - `02_TRO_LY_AI_VA_HARNESS.md` & `03_TRIP_PLANNER_VA_BAN_DO.md`: lúc test cả `apihuetripo.hue.gov.vn` (`/tv_chat`, `/chat`, `/gets_tag`) trả `HTTP 502` thiếu CORS; đọc JS công khai cho thấy Harness của `hue_rag` vượt trội hơn hẳn; `/ban-do-du-lich` của họ (`3,15s`, `3.005` điểm) có ô tìm kiếm + popup ảnh/chi tiết đáng học cho `TrangBanDo.jsx`.
  - `04_DU_LIEU_VA_KE_HOACH_CAO.md`: `11` endpoint `/api/Public/*` (`3.894` thực thể, `pageSize=100`); `/dat-phong` `404` (chỉ là danh bạ tĩnh có nhiều giá/giờ seed, `910` sự kiện/lễ hội có `0` bản ghi 2026); nguồn dữ liệu sạch giá trị gồm `183` homestay + `44` phường/xã mới, `162` quán ăn giàu thông tin, `26` đặc sản kèm điểm bán, `155+12` phương tiện/thuê xe.
- **Đề bài gửi GPT 6.2 Sol & Kết phiên (`10:56 30/11/2026`):** Hiếu đồng ý các đề xuất nâng cấp UI/Animation/Khung chat/Bản đồ + cào dữ liệu công khai có chọn lọc (không cần đặt phòng thật), đã gửi đề bài `gửi chatgpt/2026-11-30/DE_BAI_6_2_SOL_KHAO_SAT_HUETRIPO_VA_NANG_CAP_HUE_RAG.md`. Kết phiên làm mới ngữ cảnh để phiên mới đón `KET_QUA_6_2_SOL...md`, chốt & triển khai đợt nâng cấp → Hiếu tự test E2E → chấm **Bộ B niêm phong** → Docker local (`02`) → AWS `01 → 05`.

---

## 5. Đợt trưa `30/11` (`11:13 – 12:09`) — Nâng cấp Giao diện/Bản đồ, Tích hợp 40 Homestay & Giáo trình (`0 USD`)

- **Đọc & đối chiếu kết quả GPT 6.2 Sol (`KET_QUA_6_2_SOL_KHAO_SAT_HUETRIPO_VA_NANG_CAP_HUE_RAG.md`):** xác nhận `apihuetripo.hue.gov.vn` tiếp tục lỗi `502` cả 2 lần kiểm; mã JS tab lưu trú không kiểm phòng trống theo ngày; nên nâng khung chat lên `512px`/`672px`, đổi câu Trang chủ, chuyển hiệu ứng cuộn mượt 1 lần, thêm tìm ghim bản đồ và giữ nguyên kho `269` bài Qdrant.
- **Nhánh Giao diện & Bản đồ (`main @ 3221956f`, `13` file):**
  - Mở rộng khung chat nổi (`512×595` / `512×660`) + nút Phóng to/Thu gọn (`672×602` / `672×760`) trên cùng `<ChatView />`, mobile khóa cuộn nền + giữ focus.
  - Đổi tiêu đề Trang chủ sang PA A `"Khám phá Huế"` + câu dẫn mới (bỏ blur lúc tải để ô hỏi dùng ngay).
  - Gỡ hết `@supports (animation-timeline: view())` ở cả 4 file CSS (`hieu_ung.css`, `gt.css`, `kp.css`, `lkh.css`), hợp nhất vào 1 `IntersectionObserver` (`once: true`) không đè `.nang:hover` và tôn trọng `giamChuyenDong()`.
  - Nâng cấp `cong.py` (`dung_ban_do`) + `TrangBanDo.jsx` + `co.css`: tìm kiếm không dấu (`timBai.js`), bay tới zoom `16` rồi mới mở popup (`autoPanPaddingTopLeft: [16, 20]`) kèm ảnh tự host (`45/45`) và nút **"Đọc bài chi tiết"** (`45/45` bài kho), không lộ tác giả/giấy phép ảnh và giữ `attributionControl: false`.
  - Bằng chứng: `verifier_review_p28_ui_bando.md` (`24 passed` cho `test_ban_do_lich.py` + `test_static_ui.py`; Playwright thật `1536×695`, `1440×900`, `390×844` và `prefers-reduced-motion: reduce`; `0 USD`).
- **Nhánh Homestay Phương án 2 (`main @ 03de6b1e`, `7` file):**
  - Script `data/cao_huetripo_homestay_2026-11-30/tools/cao_homestay_huetripo.py` tải `826/826` cơ sở từ `huetripo.hue.gov.vn` (`0` CAPTCHA), lọc `183` homestay → `155` đạt rào sạch (đạt cổng `>= 20`) → chọn `40` homestay (`28` trung tâm, `5` phía tây, `2` ven biển bắc, `5` phía nam; `0` giá phòng, `0` SĐT/email/review thô, `0` ảnh ngoài, `<= 25 km`) vào `bang_luu_tru_lich_v8_homestay.json` (`176` cơ sở, `md5 = 16e601bafe00`; giữ nguyên `v7` và `136` khách sạn cho Lên kế hoạch).
  - Mở lọc `"Homestay"` trên `#/cho-o` và tham số `hang_sao="homestay"` trong `goi_y_luu_tru.py`.
  - Bằng chứng: `verifier_review_p28_homestay.md` (`102 passed` trên 8 file pytest; `GET /api/cho_o` đủ `176` cơ sở; Playwright `#/cho-o` trên `1536×695` và `390×844`; `0 USD`) + `dung_ngu_canh.py --chi-kiem` trên `HEAD` (`9/9` file bảng riêng tư trong `data/` đều có, `thiếu 0`).
- **Giáo trình (`main @ ff5be449`, `14` file):** đồng bộ `bai_hoc/giao_trinh/` (`0` từ `"cờ"`, qua `@verifier` duyệt).
- **Kết phiên `13:15 30/11`:** Hiếu chốt dừng thêm tính năng mới và chưa tạo thêm đề bài 6.2 Sol, chuyển sang nhịp tự test E2E → chấm **Bộ B niêm phong** → Docker local (`02`) → AWS `01 → 05`.

---

## 6. Đợt tối `30/11` (`21:14 – 21:59`) — Tinh chỉnh UI, lời chào/công cụ, log pipeline terminal & Sơ đồ HTML (`0 USD`)

- **Bối cảnh:** Hiếu tự test E2E xong mục `0 → 2.3` và gửi 9 ảnh góp ý `report_agent/2026-11-30/nhận xét của hiếu/2.png..10.png`; `/swarm` (`ui-polish`, `backend-trace`, `diagram-builder`, `verifier`, `monitor`) xử lý song song và gộp `--squash` vào `main`.
- **Commit `main @ 153bd400` (`21` file từ `p29-ui-polish` & `p29-backend-trace`):**
  - Giao diện (`9` file `frontend/src/`, đã rebuild `frontend/dist/`): đổi placeholder `#hoi-lon` sang *"Bạn muốn hỏi gì về Huế?"*; thay bến *Hỏi bằng ảnh* thành **Chỗ ở Huế** (`#/cho-o`, giữ nút `+` trong khung chat); bỏ khối 3 bước *"Trợ lý trả lời thế nào"* & `.dai-bao`; dọn hết `"trong kho"`/`"kho tư liệu"`/`"đồ án tốt nghiệp"`/`"có thể sai"`; đổi footer kiểu sản phẩm (`Khám phá`, `Bản đồ`, `Chỗ ở`, `Giới thiệu`); bỏ chú thích dưới ô chat; `SourceLine.jsx` tách `Nguồn tham khảo (N bài)` ↔ `Công cụ đã dùng (N)`; `kp.css` thêm `.kp2-bai-than li { text-align: justify; }` (`>= 641 px`).
  - Backend & script khởi động (`12` file): cập nhật `CHAT_INSTRUCTIONS` lời chào tự nhiên Trợ lý Huế; bỏ `"code"`/`"kho tư liệu"` khỏi tên nguồn công cụ (*Lịch lễ hội & hoạt động theo ngày*, *Danh mục tổng hợp Huế*, *Lịch dương – âm (giờ Việt Nam)*); nâng cấp `core/so_vet.py` + `assistant.py` + `generator_openai_full_corpus.py` + `scripts/bat_he_thong.sh` (`HUE_SO_VET=true` khi chạy local) in khung pipeline chi tiết ra terminal (`settings.yaml` giữ `so_vet: false`, `chat_metrics` giữ nguyên).
- **Commit `main @ c7bed740` (`p29-pipeline-diagrams`):** dựng 1 file HTML tự chứa không CDN `guides/so_do_kien_truc/kien_truc_va_pipeline_hue_rag.html` (3 tab: Kiến trúc tổng thể · RAG & Agent drill-down + 5 nút path-tracing · Lập lịch & Xuất tài liệu, xuất SVG).
- **Bằng chứng kiểm chứng độc lập (`verifier`, `0 USD`):** `142 passed, 0 failed, 31 errors` trên 6 file pytest offline (`test_static_ui.py` 9/9, `test_so_vet.py` 11/11, `test_nguon_bao_lu.py` 2/2; 31 error đều do Qdrant `:6335` tắt) + Playwright `1536×695` & `390×844` (Trang chủ, chân trang, khung chat, `#/tro-ly`, `SourceLine` qua SSE giả lập, bài *Đại Nội Huế*, file sơ đồ HTML `0` console error).

---

## 7. Danh sách báo cáo trong `report_agent/2026-11-30/`

- `TONG_HOP.md` — Báo cáo tổng hợp ngày `30/11/2026`.
- `v_review_deploy_vong1_vong2.md` — Biên bản kiểm chéo độc lập của `@verifier` cho Vòng 1 & Vòng 2 deploy/backend.
- `verifier_review_p28_ui_bando.md` — Biên bản review diff, pytest (`24 passed`) & Playwright live 3 màn hình cho đợt nâng cấp UI & Bản đồ.
- `verifier_review_p28_homestay.md` — Biên bản review diff, kiểm dữ liệu `v8_homestay.json`, pytest (`102 passed`) & Playwright `#/cho-o` cho 40 Homestay.
- Ảnh chụp kiểm chứng đợt `p29` lưu trong brain của `verifier` (`99c6c3d0-b38c-4d00-832c-1230b095d51e/p29_*.png`).
