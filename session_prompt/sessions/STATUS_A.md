# Trạng thái Session A (`Điều phối`, `08:38 30/11/2026` — Đã gộp vá `P0/P1 deploy 01–05` và `A-12`)

## 1. Đang ở đâu
- Đã chốt với Hiếu `P0-5` (mật khẩu chung mặc định + hướng dẫn 1 phút tắt/bật sát ngày demo) và `P0-1` (gói `Paid plan`).
- Đã điều phối `/swarm` vá xong và kiểm chéo độc lập đạt cả 3 nhánh (`p27-fix-deploy-infra` @ `81e90a84`, `p27-fix-deploy-docs` @ `27409f6e`, `p27-fix-bo-a` @ `c457bde6`), gộp `--squash` lên `main`: `9dd1c863` (deploy `01–05`) và `9ad1c283` (`assistant.py` `A-12`).
- Đã chạy kiểm trực tiếp trên `main` (`0 USD`): `BASH_N_OK`, `TF_FMT_OK`, `144 passed, 1 warning in 13.47s`.

## 2. Thứ đang chạy & Vệ sinh máy (`WORKFLOW.md §8`)
- Qdrant `:6335` sáng `30/11` kiểm tra lúc mở phiên thấy **đang tắt** (chưa bật lại vì đợt này chỉ chạy test 0 USD không cần Qdrant); mọi cổng `80xx`/`888x` trống.
- Worktree đang giữ tới khi Hiếu duyệt dọn sau đợt: 5 worktree ngày `29/11` + 3 worktree ngày `30/11` (`swarm-deploy-infra-58cc7876`, `swarm-deploy-docs-20e9e01f`, `swarm-backend-828cf228`).

## 3. Việc giao / trạng thái worker `/swarm`
- Toàn bộ 5 worker (`deploy-infra`, `deploy-docs`, `backend`, `verifier`, `monitor`) đã hoàn thành nhiệm vụ và đang ở trạng thái `waiting` (giữ sẵn trường hợp cần sửa thêm sau soát vòng 2).

## 4. Thay đổi cấu hình & chi phí
- `settings.yaml`: không đổi (`76 MỞ / 9 TẮT`, `gpt-6-luna`, `anh.che_do_tu_choi: mac_dinh`).
- Phí đợt vá sáng `30/11`: **`0 USD`** (chỉ chạy kiểm tĩnh và pytest offline).

## 5. Bẫy ghi nhận (cho `SO_CAI_TIEN_CACH_LAM.md`)
- `backend` phát hiện thêm chỗ lọt trên đường chạy song song `spec` (`_answer_core` / `set_notice` / `_merge_spec`): ngoài 2 dòng `assistant.py:2090,2578` từ Bộ A, đường stream song song cũng sẽ gắn `CAU_DAN_TRANG` nếu không gác thêm ở `set_notice` và `_merge_spec`.
- Trong sandbox chuẩn của công cụ, ghi khoá `.git/*.lock` báo `Read-only file system` nên lệnh `git merge --squash` / `git commit` / `git push` trên cây chính cần chạy `BypassSandbox: true`.

## 6. Việc dở / Tồn đọng
- Chờ Hiếu chốt có gửi GPT 6.2 Sol soát nhanh vòng 2 (phần IAM mới tách & `auth.caddy`) hay chuyển thẳng sang Hiếu test local (`scripts/bat_he_thong.sh`) → chấm Bộ B niêm phong → thử Docker local (`02`) → chạy AWS `01 → 05`.

## 7. Ghi chú mở phiên tiếp
- Tiếp tục trực tiếp trên phiên `/swarm` hiện tại nếu Hiếu yêu cầu soạn đề bài soát vòng 2 hoặc chỉnh sửa thêm.
