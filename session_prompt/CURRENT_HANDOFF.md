# Bàn giao hiện tại — hue_rag (`08:38 30/11/2026`, Đã vá trọn gói `P0/P1 deploy 01–05` + `A-12`, kiểm chéo đạt & gộp `--squash` lên `main`)

## Phiên sau đọc trước
- **Đã hoàn tất & gộp `--squash` lên `main` sáng `30/11/2026`:**
  1. **`main @ 9dd1c863` (`deploy/` `01 → 05` + 8 Guide):** Hiếu đã chốt `P0-1` (tài khoản AWS `$100` là **gói trả phí `Paid plan`**) và `P0-5` (**mặc định bật 1 mật khẩu chung ở cửa vào `/srv/hue/config/auth.caddy`** bảo vệ toàn bộ trang web + hướng dẫn ~1 phút tắt/bật sát ngày demo tại Guide 6 mục `3.6`). Nhóm `/swarm` (`deploy-infra`, `deploy-docs`, `verifier`) đã vá trọn cụm `P0-1..P0-5` + `P1` theo báo cáo `KET_QUA_6_2_SOL_SOAT_DEPLOY_01_05.md` và đối chiếu khớp 100% hợp đồng `infra ↔ docs` (`ALL_SH_BASH_N_OK`, `TF_FMT_OK`).
  2. **`main @ 9ad1c283` (`backend/llm/assistant.py` — sửa `A-12` Bộ A):** thêm `trace.emergency_by is None` ở `_before_model`, `web_gate_open`, `set_notice` và xử lý đường chạy song song `spec` ở `_merge_spec` + unit test khoá cả 3 đường (`144 passed`, `0 USD`).
  3. **Bộ B (`data/bo_kin_moi_2026-11-29/sealed/bo_b_final_sealed.jsonl`, `35` ca / `60` lượt):** **CHƯA TỪNG MỞ**, giữ niêm phong chờ chấm đúng `1` lần trên bản đóng băng cuối.
- **Việc kế tiếp:**
  - Chờ Hiếu quyết định có soạn đề bài gửi **GPT 6.2 Sol soát nhanh vòng 2** (chủ yếu cho 2 phần mới: tách quyền IAM `hue-rag-bootstrap-policy.json` / `hue-rag-deploy-policy.json` + cơ chế `/srv/hue/config/auth.caddy`) hay bỏ qua để chuyển sang bước Hiếu tự test local (`scripts/bat_he_thong.sh`) → chấm Bộ B niêm phong.
  - Các worker `/swarm` (`deploy-infra`, `deploy-docs`, `backend`, `verifier`, `monitor`) giữ ở trạng thái `waiting` để dùng tiếp nếu có lượt sửa sau soát vòng 2.
