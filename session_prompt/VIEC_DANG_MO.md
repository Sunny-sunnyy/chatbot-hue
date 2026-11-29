# Việc đang mở (sổ việc — cập nhật `21:43 29/11/2026`: ĐÃ GỘP `deploy/` `01 → 05` (`85866b19`) + XONG ĐỀ BÀI GPT 6.2 SOL TẠO BỘ TEST BÍ MẬT A/B · CHỜ KẾT QUẢ 6.2 SOL & TEST LOCAL)

> Sổ điều phối. Luật: `Session_Prompt.md`; cách làm: `WORKFLOW.md`. Hạn 120 dòng.

## A. Đợt Deploy AWS `01 → 05` & Bộ test bí mật — ĐÃ XONG PHẦN CHUẨN BỊ LOCAL (`main @ 85866b19`)

- **Deploy AWS `01 → 05` trên `main @ 85866b19`:** đã dựng trọn bộ cấu trúc mới (`deploy/README.md`, `00_KIEN_TRUC_VA_CHON_CONG_NGHE.md`, `01_nen_tang_va_bi_mat` IAM+Terraform, `02_dong_goi_va_day_len` Docker/ECR/Caddy HTTP/3 `zstd` + giữ SSE, `03_mang_va_may_chu` VPC/EC2/SSM/user_data, `04_giam_sat_va_quan_sat` CloudWatch Agent/6 Metric Filters `HueRag/LLMOps`/5 Alarms/Dashboard `hue-rag-overview`, `05_van_hanh_va_pha_sach` 2 guide + `kiem_tra_sach_tai_nguyen.sh`, gỡ sạch `deploy/{docker,guides,terraform}` cũ, cập nhật tương thích `ops/preflight.py`). Kiểm chứng thật (`0 USD`): `terraform fmt -check`, `terraform init -backend=false && terraform validate` (`01`/`03`/`04`), `bash -n`, `json.tool`, `test_dot9_preflight.py` (`6 passed`), `dung_ngu_canh.py --chi-kiem` (`thiếu 0`), review độc lập tại `report_agent/2026-11-29/v_review_deploy_01_05_va_bo_kin.md` (`READY 0/0/0`).
- **Đề bài & Công cụ bộ test bí mật (ngoài git):** `gửi chatgpt/2026-11-29/DE_BAI_6_2_SOL_TAO_BO_TEST_BI_MAT.md` + `data/bo_kin_moi_2026-11-29/tools/{kiem_tra_schema_bo_de.py, chay_bo_de.py}` đã qua kiểm độc lập (`0` từ `"cờ"`, `0` lộ nội dung câu ra stdout/stderr).

### A.2. Việc kế tiếp đang chờ
1. **Chạy kiểm & chấm Bộ A từ GPT 6.2 Sol:** ngay khi Hiếu gửi kết quả GPT 6.2 Sol về `data/bo_kin_moi_2026-11-29/`, kiểm schema bằng `kiem_tra_schema_bo_de.py` (`0 USD`), báo ước phí `--dry-run`, chấm Bộ A và vá ngay lỗi ẩn nếu phát sinh (giữ nguyên Bộ B `sealed/bo_b_final_sealed.jsonl` chưa mở).
2. **Hiếu tự test local & Chấm Bộ B niêm phong:** Hiếu chạy `/home/minhhieu/hue_rag/scripts/bat_he_thong.sh` khi rảnh → vá gọn nếu có → chạy đúng `1` lần Bộ B niêm phong trên bản đóng băng cuối.
3. **Thử đóng gói Docker local & Chạy triển khai AWS:** khi bật Docker Desktop, chạy `dung_anh.sh` + `thu_o_may.sh` ở local, rồi Hiếu thực thi tuần tự Guide `0 → 7` lên tài khoản AWS `$100`.
4. **Dọn nhánh & Cập nhật giáo trình cuối:** đồng bộ phần `deploy/` `01 → 05` & kết quả bộ câu kín vào `bai_hoc/giao_trinh/`, xoá nhánh cũ khi Hiếu duyệt.

### A.3. Hàng đợi các session
- **A (điều phối), `sol-brief`, `deploy-infra`, `deploy-docs`, `verifier`, `monitor`:** đã xong việc, đang ở trạng thái `waiting` trên `/swarm` sẵn sàng nhận tiếp kết quả GPT 6.2 Sol hoặc phản hồi test của Hiếu.

### A.4. Nhánh Git đang giữ (chờ Hiếu duyệt xoá)
- **Nhánh Đợt 9 + Đợt `deploy/` đã `--squash` vào `main`:** `p26-b-dot9-backend`, `p26-b-dot9-nhip2`, `p26-b-dot9-fix62`, `p26-c-dot9-frontend`, `p26-c-dot9-nhip2`, `p26-c-dot9-fix62`, `p26-d-giao-trinh-dot9`, `p26-d-giao-trinh-fix62`, `p26-dot9-full`, `p26-dot9-nhip1`, `p26-dot9-fix62` (local), `p27-deploy-infra` (local), `p27-deploy-docs` (local), `stash@{0}`, cùng 5 worktree/nhánh `swarm-*` (`7d433421...` và `67e5ac21...`).
- **9 nhánh hồ sơ / bản thử còn giữ đối chiếu:** `thu-b-mo-doc-tiep` · `thu-c-khung-truoc` · `thu-b-ba-duong-tim` · `thu-b-dem-loi-dan` · `p9-b-dem-y-go-tat-2` · `p9-c-ve-loi-nho` · `p9-c-sua-2-het-vong` · `p9-b-vong-cuoi-chu-2` · `p9-e-chi-sang-len-ke-hoach`.

## B. Chỉ số nền & Trần OpenAI của nhóm
- **Model viết mặc định:** `gpt-6-luna` (`full_corpus_generation.provider: openai`).
- **Tính năng (`backend/config/settings.yaml`):** **76 MỞ · 9 TẮT** (`75` công tắc `assistant:` + `anh.bat: true`, cộng `slide_designer_cfg.use_llm: true` local / `dong_goi.sh` ép `false`, `cong_cong_cu: linh_hoat`, `ho_so_muc_reasoning: low`, `anh.che_do_tu_choi: mac_dinh`).
- **Kho & Chỉ mục Qdrant (`hue_full_corpus_7a2_e5_small_384`):** **269 bài · 9.540 đoạn** (`269/269` ảnh Khám phá).
- **Kiểm chứng trên `main @ 73a69e14` (`0 USD`):** `260 passed` (`8` tệp hồi quy) trên Qdrant `:6335` (+ quét rộng 57 tệp `1.464 passed` ở mốc `e192cb78`).
- **Chi phí OpenAI phần test của nhóm:** **~$4,29 USD** + vài lượt live Playwright hậu 6.2 Sol trong trần `<= $0,05 USD`.
