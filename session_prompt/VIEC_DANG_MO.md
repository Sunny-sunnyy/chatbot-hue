# Việc đang mở — cập nhật `10:51 11/12/2026`: ĐÃ XONG LOCAL + GIÁO TRÌNH, ĐỐI CHIẾU `deploy/` SẴN SÀNG & CÀI XONG `ssm-plugin`, CHỜ HIẾU TẠO IAM DEPLOY AWS (`$0 USD`)

> Sổ điều phối; luật `Session_Prompt.md`, cách làm `WORKFLOW.md`. Hạn 60 dòng.

## A. Hiện trạng

- **Đã hoàn tất sáng `11/12/2026` (`$0 USD` API):**
  - **Xác nhận `deploy/` sẵn sàng với `main @ 8cbb8aa7` & cài `session-manager-plugin 1.2.896.0`:** chạy khô `dung_ngu_canh.py --ref HEAD --chi-kiem` khớp `9/9` file bảng riêng tư + `2` file bản ghi dựng (`0` thiếu); `pyproject.toml`, `uv.lock`, `frontend/package.json`, kho `269` bài và API route không đổi từ `435ded62` (`settings.yaml` chỉ đổi `ho_so_chu_de: false`); cài đủ bộ công cụ WSL (`uv`, `terraform`, `aws-cli`, `docker`, `ssm-plugin`).
- **Mốc trước (`09–10/12`):** Giáo trình `bai_hoc/giao_trinh/` (`c6ffc02a`, `43` tệp, `@reviewer APPROVED`), Gói vá PA2 (`4135afeb`, `B01–B07`), gốc Chương 4 (`a27e1087`), và kiểm toán Báo cáo B (`33314435`). `tài liệu viêt bao cao/` đã khóa `.gitignore` & `.githooks/pre-commit`.

### A.1. Khối Session A — Điều phối, Kỹ thuật, Deploy AWS & Cải thiện hệ thống

1. **Deploy AWS (Phương án B, `$100` credit — chờ Hiếu tạo IAM):** chờ Hiếu tạo user `hue-rag-deploy` + chạy `aws configure --profile hue-rag-deploy` theo Guide 0; mở phiên mới kiểm PASS/FAIL Guide 0 Mục 5 rồi đi từng cổng Guide 1 → 4 (`STOP & ASK` trước mỗi `terraform apply`/đẩy ECR–S3). Lưu ý: nạp `SERPER_API_KEY` + đặt `HUE_TRA_WEB=true` nếu muốn tra web ngầm giống local; dọn gọn vài dòng cũ ở `deploy/README.md` & `deploy/HUONG_DAN_AGENT_DEPLOY.md`.
2. **Chấm tay người thật 20 ca (tùy Hiếu):** điền `Judge–Human` $\kappa$ ở Bảng 4.7 khi Hiếu chấm `data/thuc_nghiem_chuong4_2026-12-09/tong_hop/phieu_cham_tay_20_ca.md`.
3. **Tồn đọng nhẹ & thử nghiệm `0 USD` (tùy chọn):** dọn 2 điểm nhỏ (`schedule_edit/parser.py:428`, `freeform_planning.py:118`), đếm `0 USD` `#106` (`CLIP`/`SigLIP`), hoặc tích hợp `4` ảnh nhóm sạch khi Hiếu cung cấp.

### A.2. Khối Session B — Báo cáo ĐATN & Slide bảo vệ (việc riêng của B, A không can thiệp)

- Session B phụ trách Báo cáo ĐATN (`.docx` Việt + Anh) & Slide bảo vệ tại `/home/minhhieu/hue_rag/tài liệu viêt bao cao/`, theo dõi riêng ở `session_prompt/sessions/STATUS_B.md` (**A ↔ B tự đọc ngữ cảnh chung, không bắt Hiếu chuyển tin**). Tối `10/12` (`23:16`), B đã hoàn tất **bản Word Tiếng Việt v2.5** (`102` trang, `36` bảng APA 7th, `36` hình, bộ thực nghiệm v3 `N_ret=100`/`N_qa=80`), đang chờ Hiếu duyệt để bật `/swarm` dịch Tiếng Anh & dựng Slide.

### A.3. Giới hạn theo dõi, vận hành & nhánh Git đang giữ

- **Giới hạn:** `F05` (theo dõi), `F07/F08/F12`, ảnh `unknown_giong_ma_khong_phai` giữ `mac_dinh` kèm cảnh giác `cauGhep`. **Vận hành:** `:8010`/`:6335` do Hiếu quản lý (hiện đều tắt, bật lại bằng `scripts/bat_he_thong.sh`).
- **Nhánh giữ:** `main` (`origin/main`), **9 nhánh hồ sơ** (`thu-b-mo-doc-tiep` · `thu-c-khung-truoc` · `thu-b-ba-duong-tim` · `thu-b-dem-loi-dan` · `p9-b-dem-y-go-tat-2` · `p9-c-ve-loi-nho` · `p9-c-sua-2-het-vong` · `p9-b-vong-cuoi-chu-2` · `p9-e-chi-sang-len-ke-hoach`), và nhánh local `tich-hop-spec-03-12`.
