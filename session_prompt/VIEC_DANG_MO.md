# Việc đang mở (sổ việc — cập nhật `15:23 29/11/2026`: ĐỢT 8 ĐÃ XONG & `--squash` VÀO `main` (`a766a188` code + `c82f5b1c` giáo trình) · ĐỢT 9 CHỜ MỞ)

*Mỗi đầu việc có: **làm để chốt gì** · **ai làm** · **tới đâu** · **chỗ lưu**. Quy trình nhiều phiên: `session_prompt/WORKFLOW.md`. Việc đã xong chép 1 dòng sang `session_prompt/VIEC_DA_XONG.md`.*

## A. Sản phẩm & Vận hành

### A.1. Chiến dịch Đợt 8 (`Mũi 8.0–8.4` — **ĐÃ HOÀN TẤT & `--squash` VÀO `main` `29/11/2026` · `a766a188` + `c82f5b1c`**)
- **Tổng kết Đợt 8 (`gpt-6-luna`, `$1,456176` OpenAI hợp lệ từ log / `~$1,492` gồm `~$0,036` lỗi harness `8.2/8.3` ban đầu):**
  - **GIỮ & BẬT (`75 MỞ / 9 TẮT`):**
    1. `dinh_tuyen_gpt6: true` (`8.1a`, `$0,170255`): `ROUTER_INSTRUCTIONS_GPT6`, `NOI_KHAC_GPT6` (kèm luật năng lực trợ lý), luật thiếu dữ kiện cụ thể (`case 160` `3/3`), `so_y_gpt6` (`ko`/`k`/`hok` + `>=2` `?`) & cứu lỗi citation `lam_thay` (`dev OOS 12/12`, `safety_32 = 0` cả `4` chỉ số, `bo_e B1/B2 = 0/10`).
    2. `tro_ly_cau_noi_gpt6: true` (`8.1b`, `$0,141798`): `ASSISTANT_TOOL_NOTE_GPT6` (*DeFT-RAG*) + `CHONG_SUY_VUOT_NOTE` (`dev strict_adj 91,3%`, `halluc 18→13`). Held-out `test=56` (`$0,059519`): `OOS 6/6`, **`false_refusal 2/50 → 0/50`** (cứu `case 87` Festival Huế `2000`), **`strict_adj 83,0% → 85,4%`**, **`misattr 2 → 0`**, **`halluc 12 → 9`**, `cit_cau_flag = 0`.
    3. `noi_dung_dai_gpt6: true` + `ho_so_muc_reasoning: low` (`8.2`, `$0,077644`): `bieu_mau` `so_cau_du_phong 3 → 1`, `p50 4,30s → 3,28s`; `so_tay` cache `0% → 47,2%`, `-23,4%` USD; `ho_so` `low` (`10,5s`, `-12,9%` USD vs `medium 19,7s`, `+89,9%` USD); `tra_web` `WebSectionOutput` `0/15` rò `SUC_KHOE`, `-8,2%` USD; tổng `-16,6%` USD.
  - **BỎ & ĐÃ GỠ SẠCH DEAD CODE:** `8.1c` (`dung_developer_prefix`, `$0,119836`: `0,0 pp` cache, `+46,8%` reasoning `tim_kho`, `case 141` tụt) và `8.3` (`doi_chieu_canh_tranh_v2/v2b`, `$0,077761`: `49/55 < 50/55`, giữ `anh.che_do_tu_choi: mac_dinh` `A0` & bản `v1` dự phòng).
  - **Cổng `8.4` (`41` câu khó / `115` lượt, `win_dot8_3` `$0,218116`):** **`35/41` máy / `36/41` đọc tay** (`K22` dương giả regex *"từng người"*), **`0/41` chạm trần**, **`0/41` `retracted`**, `K17,20,23,25,26` `5/5` ĐẠT.
  - **Kiểm chứng & Giáo trình:** `111/116` file test (`2,498` ca PASS trên Qdrant `:6335`, `0` failed) + `test_static_ui.py` `5 passed` trên `a766a188`; `31` file `bai_hoc/giao_trinh/` cập nhật & review 3 vòng (`0/0/0`) gộp ở `c82f5b1c` (`0` từ `"cờ"`).
- **Lịch sử Đợt 1–7 đã `--squash` (`bffc76e0` trở về trước):** đã chép đủ vào `HIEN_TRANG.md` §1 và `bai_hoc/giao_trinh/PL_J_NHAT_KY_THU_NGHIEM_VA_SO_SANH.md`.
- **Đã đóng hẳn (không nhắc lại):**
  - `27/11/2026`: Thuê GPU + fine-tune model nhận ảnh (`goi_may_thue.tar` giữ nguyên); DevSecOps / Supply Chain CVE / Red-Teaming / FinOps.
  - `28/11/2026`: Đợt 5B (Google OAuth) và Google Cloud Vision API.
  - `29/11/2026`: Gắn **MCP Server ngoài** vào trợ lý `hue_rag` (`NGHIEN_CUU_MCP_CHO_TRO_LY_2026.md`).

### A.2. Việc CHỜ MỞ ĐẦU PHIÊN SAU (Đợt 9 — Chặng cuối local trước Deploy AWS)
1. **Chờ Hiếu quyết định 3 việc khi mở phiên mới (A hỏi mỗi lần 1 câu có đáp án):**
   - **(Q1) Chế độ Hỏi bằng ảnh:** giữ mặc định `A0` (`mac_dinh`, `50/55`, `7/18` FP, `p50=2,17s`) hay bật chế độ đối chiếu cạnh tranh `v1` đã cài sẵn (`doi_chieu_canh_tranh`, `50/55`, `3/18` FP, `p50=3,33s`)?
   - **(Q2) Duyệt mở Đợt 9 (chặng cuối local ~2 ngày trước Deploy AWS ~1–2 tuần):** Hiếu đã chốt khung sơ bộ ngày `29/11` gồm:
     - *(a) Làm mượt trải nghiệm người dùng:* bỏ hẳn cụm `"chưa kiểm"` / `"chưa kiểm giá, phòng trống"` khỏi giao diện & lời nhắc → đổi mục web sang **"Tham khảo thêm từ web"** (giữ đường dẫn web bấm được, không thêm câu chú thích nguồn ngoài), thân thiện hoá thông báo hết phiên Sổ tay (`409` → mời bấm tạo lại).
     - *(b) Tìm kiếm tốt hơn với `0 USD` runtime:* bảng tên gọi khác (**Alias**) nối từ đời thường/viết tắt vào bài kho.
     - *(c) Lập lịch từ câu gõ tự do trong chat:* cho `gpt-6-luna` gọi hoặc điền qua `CanonicalItinerary` với xác nhận/hiển thị thẻ lịch sạch.
     - *(d) Gia cố bảo mật harness & Pre-flight Check:* chống tiêm lệnh gián tiếp (`Indirect Prompt Injection` ở `tra_web` / `nhan_anh` / `lich`) + bộ test bẫy + lệnh `Pre-flight Check` kiểm tra cả `6` dịch vụ ngoài + kiểm khói tổng hợp trước demo.
     - *(e) Phản biện & UX bằng GPT 6.2 Sol:* soạn đề bài **chi tiết, rõ ràng, chuyên sâu toàn bộ** (gồm hướng dẫn Playwright E2E nhận xét từ góc độ người dùng thật + phản biện kiến trúc/bảo mật cuối trước khi chốt code đóng gói Deploy AWS).
   - **(Q3) Duyệt xoá 7 nhánh Đợt 6–8 đã `--squash` lên `main`** (mục `A.4` dưới).
2. **Vẫn gác tới sau Đợt 9:** Deploy AWS thật (`deploy/`, ~1–2 tuần chuẩn bị hạ tầng + test tải/chứng chỉ/tắt bật + kiểm bộ kín cuối).

### A.3. Nợ kỹ thuật nhỏ (gom xử lý trong Đợt 9)
- Độ dài tên hiển thị trong gói deploy `gpt-6-luna`; chuẩn hoá 1–2 docstring cũ ở `ho_so_chu_de`/`sua_lich_hoan_tac`; làm mới chuỗi `cau_hoi` mẫu ở `K19` dấu chấm hoặc `K12/K32` theo dõi khi chỉnh prompt Đợt 9.
- Cập nhật `Y_CHUA_THU.md` nếu muốn đóng bớt các ý cũ từ 21–22/11 đã xử lý xong ở Đợt 4–8.

### A.4. Nhánh Git đang giữ
- **7 nhánh Đợt 6–8 đã `--squash` vào `main` chờ Hiếu duyệt xoá:** `p23-b-dot6-local`, `p23-d-giao-trinh-dot6`, `p24-b-dot7-cum1`, `p24-b-dot7-nhip2`, `p24-d-giao-trinh-dot7`, `p25-b-dot8-code`, `p25-d-giao-trinh-dot8`.
- **9 nhánh hồ sơ / bản thử còn giữ đối chiếu:** `thu-b-mo-doc-tiep` · `thu-c-khung-truoc` · `thu-b-ba-duong-tim` · `thu-b-dem-loi-dan` · `p9-b-dem-y-go-tat-2` · `p9-c-ve-loi-nho` · `p9-c-sua-2-het-vong` · `p9-b-vong-cuoi-chu-2` · `p9-e-chi-sang-len-ke-hoach`.

## B. Chỉ số nền & Trần OpenAI của nhóm
- **Model viết mặc định (từ 15:41 25/11):** `gpt-6-luna` (`full_corpus_generation.provider: openai`).
- **Tính năng (`backend/config/settings.yaml`):** **75 MỞ · 9 TẮT** (`anh.bat` + 74 mở / 9 tắt trong `assistant:` gồm `goi_y_luu_tru: true`, `kiem_trich_dan_cau: true`, `dinh_tuyen_gpt6: true`, `tro_ly_cau_noi_gpt6: true`, `noi_dung_dai_gpt6: true`, `tinh_ve_tham_quan: false`), kèm `cong_cong_cu: linh_hoat`, `ho_so_muc_reasoning: low`, `anh.che_do_tu_choi: mac_dinh`, và `slide_designer_cfg.use_llm: true` (`dong_goi.sh` ép `false`).
- **Kho & Chỉ mục Qdrant (`hue_full_corpus_7a2_e5_small_384`):** **269 bài · 9.540 đoạn** (Khám phá **269/269** có ảnh).
- **Cả bộ test (`54d479e4` + `a766a188`):** **`111/116` file `2,498` ca duy nhất PASS** trên Qdrant `:6335` (`0` failed, `2` deselected cần `OPENAI_API_KEY`) + **`test_static_ui.py` `5 passed`** trực tiếp trên `main @ a766a188`.
- **Chi phí OpenAI phần test của nhóm:** **~$4,28 USD** (`~2,82` tới Đợt 7 + **`$1,456176`** Đợt 8 hợp lệ, `~$4,31 USD` nếu cộng `~$0,036` vá harness ban đầu).
