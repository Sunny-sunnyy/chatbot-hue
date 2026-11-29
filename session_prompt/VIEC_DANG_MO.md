# Việc đang mở (sổ việc — cập nhật `18:16 29/11/2026`: ĐỢT 9 ĐÃ XONG & `--squash` VÀO `main` (`e192cb78` code + `151494a3` giáo trình) · ĐỢI 6.2 SOL KIỂM CỔNG ĐÓNG BĂNG DEPLOY AWS)

> Sổ điều phối. Luật: `Session_Prompt.md`; cách làm: `WORKFLOW.md`. Hạn 120 dòng.

## A. Đợt 9 (chặng cuối local) — ĐÃ HOÀN TẤT & `--squash` VÀO `main`

- **Code trên `main @ e192cb78` (`54` file):**
  1. **Nhịp 1:** Sửa `P0 lich_rev` + `409 lich_da_cu` + UI lịch cũ; `kiem_muc_web` soát từng `[w n]` theo đoạn + `_link_sach` chặn IP riêng tư; bỏ chữ `"chưa kiểm"` khỏi giao diện → **"Tham khảo thêm từ web"**; vá `409` (`so_tay`, `hoan_tac`) + 4 lỗi state UI; `17` test bẫy `test_dot9_bao_mat_harness.py` + `3/3` cặp live `#18–#20` (`$0,000635`); CLI `ops.preflight` kiểm `6` dịch vụ ngoài + Qdrant `7/7 OK`.
  2. **Nhịp 2b (`lap_lich_tu_do: true`):** `llm/lap_lich_tu_do.py` + SSE `lap_lich_nhap` + `LapLichTuDoCard` (`thieu_ngay` 5 chip + `san_sang` nút `"Xếp lịch"` / `"Sửa thông tin"`) nối vào `CanonicalItinerary` — `47 passed` `0 USD`, `25/25` chặn ca âm/bẫy, `16/16` live `gpt-6-luna` (`$0,003264`, `p50=1.409ms / p95=1.856ms`), Playwright `1536×695` & `390×844` sạch.
  3. **Gia cố từ `NousResearch/hermes-agent` (`0 USD`):** chuẩn hoá delimiter + strip ký tự ẩn/bidi/TAG `U+E0000–U+E007F` ở `dau_vao_model`, mở rộng `_link_sach` chặn `::ffff:` / CGNAT `100.64.0.0/10` / AWS IMDSv6 `fd00:ec2::254`, cập nhật `LichV2.jsx`.
  4. **Các phần ĐÃ BỎ qua cổng `0 USD`:** Mảnh `2a Alias` (`1/158`, `p95 +92,8%`) và Nhịp `2c` `I1`/`I2` (`0` lỗi thực tế).
  5. **Quét 57 file `load_settings`/`create_app` trên Qdrant `:6335` (`0 USD`):** `1.464 passed` (`test_dot6_local.py` đã vá `8 passed`, `test_ho_so_chu_de.py` chạy riêng `13 passed`).
- **Giáo trình trên `main @ 151494a3` (`38` file):** cập nhật 37 file `bai_hoc/giao_trinh/` theo trọn Đợt 9, nghiên cứu `hermes-agent` và đối chiếu giữ/bỏ; `0` từ `"cờ"`.

### A.2. Việc đang mở & Đợi Hiếu quyết định (`29/11/2026`)
1. **Cổng 6.2 Sol trước Deploy AWS:** gửi `gửi chatgpt/2026-11-29/DE_BAI_6_2_SOL_SAU_DOT9.md` cho **GPT 6.2 Sol** và nhận kết quả về `KET_QUA_6_2_SOL_SAU_DOT9.md`.
2. **Dọn nhánh Đợt 9 + `stash@{0}` (chờ Hiếu duyệt):** xoá 7 nhánh `p26-*` đã `--squash` vào `main` (liệt kê ở `A.4`) + `stash@{0}` (`70d88b31`).
3. **Phần lùi lại sau cổng 6.2 Sol / hoặc Deploy AWS:** sửa `P0` nếu 6.2 Sol phát hiện thêm · bổ sung mức 1 đổi điểm theo lượt nếu cần · quyết định có chạy 1 lượt bộ câu kín cuối trước khi đóng gói Deploy EC2 AWS hay không.

### A.3. Hàng đợi các session
- **A (điều phối), B, C, D, E:** **trống hàng đợi** — sẵn sàng bàn giao kết phiên hoặc mở đợt đóng băng / Deploy AWS sau khi có `KET_QUA_6_2_SOL_SAU_DOT9.md`.

### A.4. Nhánh Git đang giữ
- **7 nhánh Đợt 9 đã `--squash` vào `main` (chờ Hiếu duyệt xoá cả local lẫn `origin`, cùng `stash@{0}`):** `p26-b-dot9-backend`, `p26-b-dot9-nhip2`, `p26-c-dot9-frontend`, `p26-c-dot9-nhip2`, `p26-d-giao-trinh-dot9`, `p26-dot9-full`, `p26-dot9-nhip1`.
- **9 nhánh hồ sơ / bản thử còn giữ đối chiếu:** `thu-b-mo-doc-tiep` · `thu-c-khung-truoc` · `thu-b-ba-duong-tim` · `thu-b-dem-loi-dan` · `p9-b-dem-y-go-tat-2` · `p9-c-ve-loi-nho` · `p9-c-sua-2-het-vong` · `p9-b-vong-cuoi-chu-2` · `p9-e-chi-sang-len-ke-hoach`.

## B. Chỉ số nền & Trần OpenAI của nhóm
- **Model viết mặc định (từ 15:41 25/11):** `gpt-6-luna` (`full_corpus_generation.provider: openai`).
- **Tính năng (`backend/config/settings.yaml`):** **76 MỞ · 9 TẮT** (`75` công tắc `assistant:` + `anh.bat: true`, cộng `slide_designer_cfg.use_llm: true` local / `dong_goi.sh` ép `false`, `cong_cong_cu: linh_hoat`, `ho_so_muc_reasoning: low`, `anh.che_do_tu_choi: mac_dinh`).
- **Kho & Chỉ mục Qdrant (`hue_full_corpus_7a2_e5_small_384`):** **269 bài · 9.540 đoạn** (Khám phá **269/269** có ảnh).
- **Quét 57 file `load_settings`/`create_app` trên Qdrant `:6335` (`0 USD` sau Đợt 9):** `1.464 passed` (+ `test_dot6_local.py` `8 passed`, `test_ho_so_chu_de.py` chạy riêng `13 passed`).
- **Chi phí OpenAI phần test của nhóm:** **~$4,29 USD** lũy kế (`~4,28` tới Đợt 8 + **`$0,003899`** Đợt 9 ghi sổ trong script `KIEM_DINH_NHIP1.md` & `KIEM_DINH_NHIP2B.md` kèm lượt Playwright live).
