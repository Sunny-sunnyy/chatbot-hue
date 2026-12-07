# Việc đang mở (sổ việc — cập nhật `15:55 07/12/2026`: HOÀN TẤT 16/16 LỘ TRÌNH 4 NHỊP + DỌN GIT + PIPELINE 20P + TINH CHỈNH UI `#/kham-pha`)

> Sổ điều phối. Luật: `Session_Prompt.md`; cách làm: `WORKFLOW.md`. Hạn 60 dòng.

## A. Hiện trạng tại `origin/main` & Trạng thái Tiếp sức (`22:24 05/12/2026`)

- **Đã hoàn tất & đang giữ sẵn:**
  - **Nhịp 1 (`cd6612b6`), Nhịp 2 (`5b4fb25c`) & Nhịp 3 (`3A..3C`) ĐÃ XONG & VÀO `main`:** gộp `--squash` `2` nhánh Nhịp 3 (`3A @ 26b5f705`, `3B @ 39622ae4` — `v_review_nhip3.md` `APPROVED` Vòng 2); `npm run build` (`680ms`), `ruff` 0 lỗi, `check_fast.sh` (`14.15s`, `28 passed`), `59 passed` bộ hợp nhất Nhịp 3 (`$0,00 USD`). Chủ dự án đã xác nhận giữ nguyên `.github/workflows/ci_tier1.yml` chạy tự động khi push/PR (`22:10 05/12`).
  - Dọn sạch worktree tạm (`git worktree list` còn `main`); chạy tiếp sức phiên đơn gói Pro (KHÔNG `/swarm`).

### A.1. Việc đang mở / kế tiếp *(Chủ dự án đã duyệt `"làm đi"` cho lộ trình chia nhỏ — phiên mới mở bằng `START_SESSION.md` tự làm thẳng bước `[KẾ TIẾP]`)*
- **Bảng điều phối duy nhất:** `report_agent/2026-12-05/LO_TRINH_4_NHIP_CHIA_NHO.md` (**16/16 bước `1A..4D` ĐÃ XONG & VÀO `origin/main`**, CI GitHub `3f1ca1a` **XANH** cả `backend-fast` & `frontend-build`).
- **Việc chờ làm / chờ Hiếu duyệt:**
  - *(Đã xong `15:55 07/12`, `8dcaf1c8`, review độc lập `APPROVED`, `$0 USD`)* **Tinh chỉnh giao diện `#/kham-pha` & câu từ:** bỏ 4 số đếm kho nội bộ (`KhamPha.jsx:52,150`, `TrangBanDo.jsx:437`, `HoSo.jsx:144,164`) + thêm cross-fade ảnh nền chậm `7,5s` (`opacity 1,5s`, tôn trọng `prefers-reduced-motion`, đổi và giữ yên theo lĩnh vực) ở banner `#/kham-pha`.
  - *(Chờ Hiếu duyệt khi test local xong)* Triển khai thật lên tài khoản AWS `$100` (Guide 0 → Guide 5: `terraform apply` tầng `01`, `03`, `04`).
  - *(Đã xong `12:55 07/12`)* File thuyết trình riêng biệt `bai_hoc/PIPELINE_THUYET_TRINH_20P.md` (17 slide + 4 phụ lục Q&A + bản đồ mở code).
- *(Chỉ dừng hỏi Hiếu trước khi chạy `terraform apply` tạo tài nguyên AWS thật ở Nhịp 4, trước khi xóa nhánh Git cũ mục `A.2`, hoặc khi việc đo vượt `$1,00 USD`.)*
1. **Thi công Hợp nhất `Phương án A` (Đề bài 02) + `24 Finding & 3 Quyết định Đề bài 01` *(đọc `KET_QUA_01` Mục 5a & 6.2.2 + `KET_QUA_02` Mục 5.3–6.2)*:**
   - **4 BẪY THI CÔNG BẮT BUỘC NHỚ TRƯỚC KHI SỬA CODE (`KET_QUA_01` Mục 5a):**
     1. *Hạng #3 (`usd_bo`):* Ở `50` ca `sua_lich`, `streaming_parallel.py:264-265` & `assistant.py:284-285` **đã cộng `phu.llm_calls` vào `usd`** → cấm cộng mù `usd + usd_bo` ở `dem_chat_metrics.py`; phải chuẩn hóa nguồn phát `trace.usd_bo` chỉ giữ chi phí chưa nằm trong `llm_calls` trước.
     2. *Hạng #2 (`SEC-05` `\u200b`):* Cấm lọc `_INVISIBLE_UNICODE` sau `body.query.strip()` vì `"\u200b"` biến thành `""` sẽ nổ `500 ValueError` ở `generator_openai_full_corpus.py:368` → phải lọc ngay trong `@field_validator("query", mode="before")` của `ChatRequest` (`route_deps.py:61`).
     3. *Hạng #1 (`theKhachSan.js:34`):* Vá Backend lưu trú chưa đủ — phải đưa nhánh đọc `turn.luuTru?.co_so` lên trước `turn.tuChoiKho || turn.web` ở `frontend/src/theKhachSan.js:34-37` để không mất trắng 5 thẻ khách sạn trên DOM thật.
     4. *Trước khi dựng `F5` & Bản đồ:* Phải sửa `_undo_sources` (`undo.py:62`) giữ khớp mã `[n]` + gắn lại `dong_du_bao` & `tinh_chinh` trong `build_saved_itinerary` (`route_deps.py:217-229`), xóa nối `d['luu_y']` nội bộ ở `weather_alternatives.py:221` + trần `<= 2` quán cà phê `la_quan` buổi tối, và bỏ JSX động xóa `.leaflet-container` ở `TrangBanDo.jsx:556` & `BanDoLich.jsx:275`.
   - **Chặng 1 / Nhịp 1 (Khóa `2 P0`, an toàn, bảo mật `SEC-01..06`, độ đúng dữ liệu & CI nhanh):**
     - `E2E-P0-01` (`SEC-05` nâng lên `P0`): bọc `<cau_hoi_nguoi_dung>` + bóc nhãn mạo danh `[Nguồn n]`/`Ngữ cảnh truy xuất:` ở `prompt_messages.py:19-20` + lọc `\u200b` tại `ChatRequest`.
     - `E2E-P0-02` + `SEC-03..06`: chốt `useRef` thử tối đa 1 lần/rev ở `SoTay.jsx:242-246`, miễn trừ quota `409`/`AnswerCache`/`slide_cache`/`topic_code` ở `rate_limit.py` (`AuthMiddleware` bọc ngoài), `Lazy Session`, chặn `Sec-Fetch-Site: cross-site` trên mọi `POST /api/*` (`conversation/new`, `bao_sai`...), chuẩn hóa header/JSON lỗi `images.py`, kiểm `pathname` ở `markdown.js`.
     - An toàn & quyết định `Phương án 1`: gọi `apply_safety_to_notice(trace)` ở `routes/chat.py:250` (`E2E-P1-01`); đặt `slide_designer_cfg.use_llm: false` ở `settings.yaml` cho cả local & AWS + xóa `notes_header` ở `slide_designer.py:133` (`E2E-P1-03`); mở rộng `place_cards.py` (`nghe_thuat` + chi nhánh cà phê) & chuẩn hóa `lang_tu_duc` bậc vừa + tách 3 mức nhãn `place_comparison.py:118-122` + kiểm `960` tổ hợp `0 USD` (`E2E-P1-05`); mở rộng `_CAU_PHU_DINH_THUC_THE` (`web_fallback.py:428`, `E2E-P1-08`), thoát sớm `< 5ms` cho `dat_cho` lưu trú đơn ý (`E2E-P1-09`), sửa `theKhachSan.js:34`, `undo.py` + `route_deps.py:217, 508` + `postprocess.py:489`, `weather_alternatives.py:125, 221`, `portal.py:290` (`toa_do_lich`), `sua_the` Sync + lưu `goi_y_moi`, `dan_y.lich_rev` Sổ tay & XML `.docx`, điền mặc định `chon_so_ngay`, xóa file chết `.ics`/`v1`, sửa `test_wave8_generation.py:507`, `conftest.py` offline, `mo_ngay.sh kiem` `0` lỗi & dựng `scripts/check_fast.sh` (`< 25s`, cấm `-n auto`).
   - **Chặng 2 / Nhịp 2 (Cache `76%→~90%`, `CiteFix`, Harness Pha 1 & Bản đồ Mobile — qua cổng `run-experiment`):**
     - Cố định mảng tool `assistant_agent` (giữ cả `goi_y_luu_tru`, đóng `E2E-P1-07a`) + nén `$defs/$ref` (`-3.800t/lượt`) + nâng tiền tố tĩnh `router` & `ho_so_muc` `>= 1.060t` trước `history` + chuẩn hóa & cộng đúng `usd_bo`; vá tam giác lưu trú ngân sách `500k–1tr`; `SentenceStreamBuffer + CiteFix (< 5ms)` xóa `11` ca `thay_chu`; `UUID5 retrieve O(1)` + `context_manifest.yaml` `65/65` điểm + vá lỗi nhớ `#62` + nối mạch `freeform_planning.py`/`so_y_gpt6` + `ly_do_ngan` đầu `SuaLich` + neo quán ăn + gọt `settings.yaml < 60` dòng Pha 1 + sửa phạt oan `[11+]` Eval; vá vỡ `.leaflet-container` Sáng↔Tối & đệm popup dưới `.nav-pill` (`E2E-P1-10`), bật kéo 1 ngón `TrangBanDo.jsx:215`, xoắn ốc vàng `tachGhim`, cắt nửa bundle 4G.
   - **Chặng 3 / Nhịp 3 (2 nâng cấp UI `0 USD` đã duyệt + Mục Nơi ở Sổ tay):**
     - `F2`: Nút sao chép Link lịch trình nén `#s=...` stateless + Mã QR góc bìa `.pptx`/`.docx` + danh mục bài nguồn cuối `.docx` + **mục *"Nơi ở gợi ý trong lịch"* (`0 USD`, chép từ `lich["o_dau"]`, không LLM, không giá phòng) ở cuối cả `#/so-tay` và `.docx`** (`Phương án 1` Đề bài 01).
     - `F5`: Chip 1-chạm đổi buổi dự báo mưa cao sang điểm có mái che trên `LichV2.jsx` kèm `Hoàn tác`.
2. **Nhịp 4 — Thi công `Phương án B` Deploy AWS `$100` Credit *(đặc tả `data/danh_gia_carbon_2026-12-04/KE_HOACH_DEPLOY_AWS_100USD_PHUONG_AN_B.md`: `B.1` SQLite WAL + `B.2` S3 feedback + `B.3` vá 5 điểm `deploy/` tầng 01..05, vượt 6 cổng nghiệm thu; cập nhật 1 lượt `bai_hoc/giao_trinh/`)*.**
3. **Dọn dẹp Git (mục A.2)** → chờ Hiếu duyệt xoá các nhánh/worktree cũ.

### A.2. Nhánh Git đang giữ *(Đã dọn `11:55 07/12`: xoá 82 nhánh local `p26..p36`, `refactor-2a-*`, `swarm-*` + `stash@{0}` + 11 nhánh remote cũ; `check_fast.sh` 28 passed)*
- **Đang giữ:** `main` (`origin/main`), **9 nhánh hồ sơ đối chiếu** (`thu-b-mo-doc-tiep` · `thu-c-khung-truoc` · `thu-b-ba-duong-tim` · `thu-b-dem-loi-dan` · `p9-b-dem-y-go-tat-2` · `p9-c-ve-loi-nho` · `p9-c-sua-2-het-vong` · `p9-b-vong-cuoi-chu-2` · `p9-e-chi-sang-len-ke-hoach`), và tạm giữ 1 nhánh local `tich-hop-spec-03-12`.
