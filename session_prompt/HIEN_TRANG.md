# HIỆN TRẠNG hue_rag — trang agent đọc khi mở phiên

Cập nhật: `20:51 09/12/2026` (`date`) — **ĐÃ KẾT PHIÊN SẠCH (`main @ 4135afe`), XONG TRỌN CHƯƠNG 4 (`a27e1087`) & GÓI VÁ PHƯƠNG ÁN 2 (`B01–B07`, `@reviewer APPROVED`, `$0,158478 USD`).**
- Tổng hợp ngày: `report_agent/2026-12-09/TONG_HOP.md` · PA2: `TONG_HOP_GOI_VA_PA2_HAU_CHUONG4.md`, `reviewer_goi_va_pa2_audit.md` (`M=14` `3/14→8/14`, `0` bậc thang nhiều, `B03` `1/8→7/8`, `B04` `0` retraction, `B06a` giữ `mac_dinh`+trung tính `cauGhep`); gốc Ch.4 `a27e1087` (`d60e6d5ca64a`) bất biến. `tài liệu viêt bao cao/` đã khóa `.gitignore` & `pre-commit`.

**Trang này là gì.** Ảnh chụp hiện tại cho agent mới mở phiên (**viết lại tại chỗ**). Mở phiên: `START_SESSION.md`; bộ nhớ: `data/bo_nho_agent/MEMORY.md`; việc mở: `VIEC_DANG_MO.md`. `AGENTS.md` và code thắng trang này.

Từ dùng: **A** = điều phối, kỹ thuật/tối ưu & kiểm chứng hệ thống · **B** = phiên riêng phụ trách Báo cáo ĐATN & Slide (`tài liệu viêt bao cao/`, tự do đọc code) · **C, E** = thực thi/đo · **D** = giáo trình (`bai_hoc/giao_trinh/`) · **User** = chủ dự án (**Hiếu**) · **kho** = 269 bài · **công tắc** = `settings.yaml` · **Golden** = 176 câu · **câu kín (`*sealed*`)** = cấm mở · **model** = **`gpt-6-luna` (OpenAI)** · **bảng** = `diem_v17` (`65`), `diem_toa_do_v12` (`63`), `bang_quan_lich_v5` (`467` dòng/`41` quán), `bang_luu_tru_lich_v8_homestay` (`176` = `136` KS + `40` homestay) · **`.reading-paper`** = `#FAF8F4`.

## 1. Hệ thống đang chạy

- **Là gì:** trợ lý hỏi đáp + lập lịch `1–7` ngày (biểu mẫu & câu tự do nối `CanonicalItinerary`, đổi lịch mưa, hoàn tác giữ cả ăn uống) + bản đồ đa lớp Esri + xuất `.pptx`, `.docx` (`0 USD` cho dựng file), trả lời từ kho có nguồn; ngoài kho hoặc câu lưu trú có ngân sách chạy **tra web ngầm** (Serper `num=8`, tối đa 2 truy vấn song song xen kẽ `zip_longest`, `WebSectionOutput.du_thong_tin`, không lộ 2 tầng mâu thuẫn). Web: FastAPI (`backend/`) + React 19.3 dựng sẵn (`frontend/dist`, Mẫu 3 Tối ↔ Sáng). Chạy local; **chưa deploy**.
- **Kho & chỉ mục:** **269 bài ⇒ 9.540 đoạn** (`hue_full_corpus_7a2_e5_small_384`), Qdrant cổng **6335**. Công cụ sửa kho: `ops.de_xuat_sua_kho` → `ops.duyet_sua_kho` → `ingestion.cap_nhat_rieng`.
- **Tìm & Model:** `gpt-6-luna` (OpenAI), `dense_bm25_rrf` (e5-small Top30 + BM25 RRF k60, đã đo ablation E1/E2 Ch.4), 10 đoạn/vòng, tối đa 6 vòng, không rerank. Server `:8010` do Hiếu quản lý; không tự tắt/restart.
- **Tính năng (`backend/config/settings.yaml`):** `slide_designer_cfg.use_llm: false` (Code thuần `~0,25s`, `0 USD`), `cong_cong_cu: linh_hoat`, `ho_so_chu_de: false`, `lap_lich_tu_do: true`, `ban_do_lich: true`. Đang tắt ở `assistant:`: `lich_trinh`, `today_line`, `so_vet`, `vong_cuoi_chi_viet`, `khoang_cach_trang_thai`, `bo_toi_de_trong`, `siet_tro_chuyen`, `kiem_du_bang_chung`, `tinh_ve_tham_quan`. Nhánh giữ: `VIEC_DANG_MO.md` mục `A.3`.
- **Mốc đã vào main:** Nhịp 1..4 (`435ded6`), CI (`3f1ca1a`), giáo trình (`8fe2f6c9`), UI Khám phá (`8dcaf1c8`), Phần 1 (`cb069937`), Phần 2 (`8e793822`+`c0f07a29`), `P2QA` (`64a65c44`), E2E v2 (`a27e1087`), **PA2 `B01–B07` (`09/12`)**.
- **Mức kiểm & bẫy máy:** Demo `1536×695`; tab 2 không đè cookie tab 1; khoá sai `/health` vẫn xanh; **RAM:** `< 4 GB` không chạy nặng, tối đa `2` tiến trình lõi.

## 2. Mốc và hướng (bước kế ở `VIEC_DANG_MO.md`)

| Bước | Việc | Trạng thái |
|---|---|---|
| 1–21 | Phase 9–12, Đợt 1–9, AWS `01–05`, Master Spec, Nhịp `1A..4D`, Codex `07/12` & vá `c84c201d` | **ĐÃ XONG & VÀO `main`**; OAuth, Cloud Vision, GPU VLM, MCP ngoài **ĐÃ ĐÓNG HẲN** |
| **22** | **Phần 1 làm mới UI/câu chữ + lịch `1–7` ngày (`cb069937`)** | **ĐÃ GỘP `main`** (review Vòng 2 `APPROVED`, `213 passed`) |
| **23** | **2 báo cáo Codex `08/12` (Đề 1 QA + Đề 2 Khung đánh giá Ch.4)** | **ĐÃ XONG** (`report_agent/2026-12-08/codex_de1_*.md`, `codex_de2_*.md`) |
| **24** | **Phần 2 (`8e793822`+`c0f07a29`), vá `P2QA-01..05` (`64a65c44`) & vá Codex E2E v2 + UI PA1 (`a27e1087`)** | **ĐÃ XONG & QUA HỒI QUY `GO`** (`a_kiem_hoi_quy_p37.md`) |
| **25** | **Bộ Thực Nghiệm Chương 4 (`a27e1087`, 8 Bảng `4.1–4.8`) + UX Chromium 18 ca + 2 Kiểm toán Codex/Opus 5.5** | **ĐÃ XONG & CỔNG PHA 1–2–3 `APPROVED`** (`TONG_HOP_THUC_NGHIEM_CHUONG4.md`, `DOI_CHIEU_CODEX_VA_OPUS_55.md`, `$0,494103 USD`) |
| **26** | **Gói vá Phương án 2 hậu Chương 4 (`B01–B07`, 29 tệp + thực nghiệm cặp `B03`/`B06a` + live `:8016`/Chromium)** | **ĐÃ GỘP `main` & `@reviewer APPROVED`** (`TONG_HOP_GOI_VA_PA2_HAU_CHUONG4.md`, `441` unit + `28` fast pass, `$0,158478 USD`) |
| song song | Giáo trình `bai_hoc/giao_trinh/` (đường đọc duy nhất) | Đã đồng bộ Nhịp `1..4` (`07/12`); cập nhật Ch.4 sau khi chốt Bảng 4.7 |

Số nhiễu đo: Golden `176` câu (`dev=120`: `fact_cov ±3,70 pp` / `±4 PASS`); 41 câu khó lệch `≤ 3` mục / `≤ 3s` (`run-experiment` §4).

## 3. Đang chờ User & ranh giới

- **Bước kế:** (1) Hiếu chấm tay `phieu_cham_tay_20_ca.md` (nếu muốn điền thêm `Judge–Human` $\kappa$ ở Bảng 4.7); (2) đồng bộ `bai_hoc/giao_trinh/` (bổ sung Ch.4 + PA2); (3) tích hợp 4 ảnh nhóm sạch khi User cung cấp; (4) dọn 2 nợ nhỏ Giỏ 3/Giỏ 2 (`parser.py:428`, `freeform_planning.py:118`) hoặc đếm `0 USD` ý `#106` (`CLIP`/`SigLIP` trên `I=36`). *(Báo cáo ĐATN & Slide là việc riêng của Session B.)*
- **Chỉ hỏi lại trước khi:** `terraform apply` tạo tài nguyên AWS thật (`$100` credit, Phương án B), xóa nhánh cũ ở `VIEC_DANG_MO.md` mục `A.3`, hoặc một việc đo `> $1,00 USD`.
- **Gác (không nhắc):** ngày 5/12, quyền/tiền Bedrock, buổi tự test, bảo vệ/trình bày, giọng nói, 10 quán `v5`/ngoài kho, ngắt dòng PPTX, "có thể đã thay đổi", mất ví/cướp giật. **ĐÓNG HẲN:** thuê GPU ảnh, 5B OAuth, Cloud Vision, MCP Server ngoài.

## 4. Quyết định còn hiệu lực — không hỏi lại, không trình lại như lỗi

- **Đích & cách làm (`21–28/11` + `08/12` CHỦ DỰ ÁN XÁC NHẬN):** Đồ án tốt nghiệp — User TỰ demo & giải thích; không dùng "sếp"/"công ty". Chủ động **phản biện kỹ thuật khách quan** (chỉ rõ trade-off chi phí/độ trễ/chất lượng, không gật đầu mặc định). Subagent review/test luôn đọc thêm `AGENTS.md` và mục 4 `HIEN_TRANG.md` (KHÔNG đọc `START_SESSION.md`). Danh sách dấu phẩy/`...` ⇒ tự nghĩ thêm & tách rõ ý User ↔ ý thêm; việc đổi thứ người dùng thấy có nhiều cách hiểu ⇒ nhắc lại 2–5 dòng trước khi XÂY. Test chạm đường đổi (`check_fast.sh` `< 25s`, cấm `-n auto`); gộp `main` sạch qua review độc lập.
- **Model, Tiền & Harness:** dùng `gpt-6-luna` (OpenAI), giữ đường 1 dòng `provider`; không nêu tiền Bedrock với User; `reasoning_effort` giữ `medium`/`low`; không đặt trần bóp output; giữ SDK, đo cặp `run-experiment`.
- **Deploy AWS (`04/12` CHỦ DỰ ÁN XÁC NHẬN — Phương án B, `$100` credit):** Terraform 3 tầng + vá `deploy/` (`Dockerfile`, CloudWatch đủ 5 nguồn + `/health` trước `auth.caddy`, `auto_stop 23:30`/`auto_start 07:00`, `c7i-flex`/`m7i-flex`) + `SQLite WAL` (`/srv/hue/state/`) + sao lưu `feedback_events.jsonl` lên S3; giữ `auth.caddy` & `attributionControl: false`.
- **Kho & Ảnh:** giá tương đối; chỉ sửa kho khi mâu thuẫn/thiếu có nguồn + ngày + phiên khác đọc + `cap_nhat_rieng`; **KHÔNG in ghi công/tác giả/giấy phép ảnh** kể cả `.pptx`/`.docx`; Hỏi ảnh kiểu ChatGPT (`55` tên, bỏ dòng đoán).
- **Hỏi đáp, Lịch & Xuất tệp:** **KHÔNG `[n]` chen trong chữ**; căn đều `>= 641 px`; **KHÔNG lưu/mở lại lịch qua reload**; khẩn cấp `112/113/114/115` trả `EMERGENCY_ANSWER` `< 1s`; Mẫu 3 Tối/Sáng + Esri + `attributionControl: false`; `.pptx` Code thuần bản 2 (`use_llm: false`, `0 USD`) + `.docx` + link chia sẻ `#s=...` + QR + chip 1-chạm đổi buổi mưa + Hoàn tác; `lang_tu_duc` bậc `"vua"`.
- **Phần 1 UI/Copy (`08/12/2026` CHỦ DỰ ÁN XÁC NHẬN, `cb069937`):** giọng Cẩm nang du lịch tinh tế; gỡ hẳn Hồ sơ theo chủ đề (`ho_so_chu_de: false`); *Mùa này ở Huế* (4 mùa); Bản đồ & Chỗ ở đẩy mục có ảnh thật lên đầu + cơ chế ảnh đại diện nhóm; Lên kế hoạch còn `Người lớn` + `Trẻ em`, `1–7` ngày, chọn trải nghiệm thoải mái.
- **Phần 2 Trợ lý, Tra web ngầm, Lưu trú & Gọn UI Chat (`08/12/2026` CHỦ DỰ ÁN XÁC NHẬN, `8e793822` + `c0f07a29`):**
  1. **Tra web ngầm & không lộ 2 tầng mâu thuẫn:** khi kho không có thông tin, ẩn bong bóng từ chối kho tạm thời và chỉ hiện 3 dấu chấm động (quá 4s mới hiện dòng nhẹ `"Đang tổng hợp thông tin…"` — bỏ `"Tư liệu chưa có — đang tra web"`). Bỏ tiêu đề `"Tham khảo thêm từ web"` và khối `"Bạn có thể thử:"`. Dùng 1 lượt Structured Output có `du_thong_tin: bool` (không tách thêm LLM Judge thứ 2); cấm giọng kỹ thuật `"Các đoạn trích không xác nhận…"`.
  2. **Lưu trú có ngân sách & Serper:** không nhồi ngày hôm nay vào query; dùng `gl=vn`, `hl=vi`, `location="Hue, Thua Thien Hue, Vietnam"`, `num=8` và tối đa 2 truy vấn song song xen kẽ (`zip_longest`) khi hỏi cả khách sạn + homestay; giá web luôn ghi rõ là giá tham khảo. Thẻ lưu trú & Bản đồ chỉ còn 2 nút **`Tìm giá`** và **`Xem bản đồ`** (bỏ `Booking.com`, bỏ `"& đặt phòng"`); không tự gắn `"2 người lớn"` khi người dùng không nêu số khách.
  3. **Gọn giao diện Trợ lý (`c0f07a29`):** bỏ số đếm `(2 bài)`/`(1)` → `"Nguồn tham khảo"`, `"Công cụ đã dùng"`; bỏ nút `"Đính kèm ảnh"` ở hero Trang chủ và khay `"Thử nhanh hỏi bằng ảnh"` ở chat; đổi placeholder thành `"Bạn muốn hỏi gì về Huế?"`; tiêu đề `"Hỏi đáp văn hoá, ẩm thực & lên lịch trình Huế"`; bỏ khoảng trắng đầu bong bóng (chuyển nút **Chép** xuống chân bong bóng `.bubble-foot-bar`); cột trái bỏ `"Hỏi gì cũng được về Huế"` và hộp lưu ý PII, đẩy `"Trợ lý làm được gì"` (4 dòng: hỏi đáp, xếp lịch, gợi ý chỗ ở, thời tiết 7 ngày) lên đầu và hiện chip gợi ý gọn trong khung chat lúc chưa có tin nhắn.
- **Bộ nhớ đa lượt & Ràng buộc tự do (`08/12/2026`, `64a65c44`):** `ConversationStore` giữ `MAX_TURNS = 5` và `giu_dap_rut_gon = 700` ký tự kèm `NHAN_LOI_TRUOC`; nhánh `tom_tat_hoi_thoai` chỉ chạy khi `trace.route in (None, ROUTE_TRO_LY_HUE)`, `trace.lich_luu is None` và không chứa yêu cầu dữ kiện/công cụ mới; `rang_buoc_chua_loc` trích chính từ LLM Structured Output (`LapLichTuDoOutput`), chỉ dùng regex mở rộng khi LLM trả rỗng.
- **Đồng bộ UI Phương án 1 (`09/12/2026` CHỦ DỰ ÁN XÁC NHẬN):** banner Khám phá dùng chiều cao & căn đáy Trang chủ (`min(100vh, 760px)`), ô tìm Khám phá theo `var(--bg-glass-strong)`, Khám phá & Giới thiệu dùng đáy mờ `--hero-scrim` (Giới thiệu giữ tối sau `.gt-dan` tới `91%`), đầu trang Bài viết & Sổ tay nền sáng ở Light mode.
- **QA 09/12 & giới hạn:** giữ `F05` (citation lời dặn cá nhân — đo Ch.4), `F07/F08/F12` làm giới hạn; theo dõi `F09`, `F11`.
- **Báo cáo ĐATN & Slide (`09/12/2026` CHỦ DỰ ÁN XÁC NHẬN):** Khoa KHMT (VKU), **Định hướng KN & ĐMST**; đề tài *"Xây dựng ứng dụng hỗ trợ trải nghiệm văn hóa và du lịch Huế dựa trên Retrieval-Augmented Generation"* (*"Developing a Retrieval-Augmented Generation-Based Application for Cultural and Tourism Experiences in Hue"*); mẫu tại `tài liệu viêt bao cao/` — phần này là việc riêng của **Session B** (tự do đọc/khám phá code), Session A tập trung kỹ thuật, kiểm toán & tối ưu sản phẩm.
- **Nhóm & Công cụ (`09/12/2026` CHỦ DỰ ÁN XÁC NHẬN):** A được tự phân bổ model worker `/swarm` linh hoạt theo vai trò & quota (`hydrogen-high`/`neon-high` cho tác giả, `neon-high` cho `reviewer`); `data/bo_nho_agent/`, Playwright MCP (`8011–8099`), **KHÔNG ghi `/mnt/c`**, không gọi `agy`; đường dẫn cho Hiếu dạng text thuần `/home/minhhieu/hue_rag/...` (không link markdown, không backtick); repo public giữ sạch `data/`/`*sealed*`/`.env`/`tài liệu viêt bao cao/`.

## 5. Bật hệ thống và kiểm

`scripts/bat_he_thong.sh` (Qdrant `:6335` `9.540` điểm, nạp `.env`, uvicorn `:8010`, `SẴN SÀNG`). Kiểm: `bash scripts/check_fast.sh` (`< 25s`), `bash scripts/mo_ngay.sh kiem`. Python luôn `uv run …`; hook git: `git config core.hooksPath .githooks`.

## 6–7. Nhật ký & Cách giữ trang này

Nhật ký: `session_prompt/CURRENT_HANDOFF.md`; QA mới: `report_agent/2026-12-09/`. **Giữ trang này `<= 13.800 B`**, cập nhật mục 4 ngay khi có quyết định mới (giờ `date`).
