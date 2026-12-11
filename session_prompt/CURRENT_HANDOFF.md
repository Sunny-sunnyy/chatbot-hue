# Bàn giao hiện tại — Kết Phiên Sạch Session A `11/12/2026` (`10:51`, Xác Nhận `deploy/` Sẵn Sàng & Cài Xong `ssm-plugin`)

## Phiên sau đọc trước (bắt buộc)

1. Đọc theo thứ tự: `session_prompt/START_SESSION.md` → `HIEN_TRANG.md` → `VIEC_DANG_MO.md` → `data/bo_nho_agent/MEMORY.md` → `session_prompt/sessions/STATUS_A.md`. Máy sạch lúc `10:51 11/12/2026` (`0` worker `/swarm`, `0` worktree phụ, `0` cổng chạy ngầm, `$0,00 USD` chi phí API).
2. **Xác nhận toàn bộ sản phẩm local đã xong sạch (`main @ 8cbb8aa7`) & bộ `deploy/` sẵn sàng cho AWS:**
   - Đối chiếu `deploy/` (từ `435ded62`) với `HEAD`: `pyproject.toml`, `uv.lock`, `frontend/package.json`, `.env.example`, kho `269` bài và API route không đổi; `settings.yaml` chỉ đổi `ho_so_chu_de: false`; chạy khô `dung_ngu_canh.py --ref HEAD --chi-kiem` khớp `9/9` file bảng riêng tư + `2` file bản ghi dựng (`0` thiếu).
   - Kiểm tra công cụ WSL (`uv 0.12.5`, `terraform 1.17.2`, `aws-cli 2.36.25`, `docker 29.7.2`, `docker compose v5.4.0`) và cài xong `session-manager-plugin 1.2.896.0`.
   - 3 lưu ý khi sang bước deploy: (a) nạp `/hue-rag/prod/SERPER_API_KEY` + đặt `HUE_TRA_WEB=true` ở Guide 4 nếu muốn bật tra web ngầm giống local; (b) 2 file tóm tắt `deploy/README.md`, `deploy/HUONG_DAN_AGENT_DEPLOY.md` còn vài dòng chữ cũ từ `02/12` (không ảnh hưởng lệnh chạy); (c) tách profile `hue-rag-deploy` giữ nguyên `default`/`r2`.
3. **Ghi nhận Session B (`STATUS_B.md`):** tối `10/12` (`23:16`), B đã hoàn tất Báo cáo ĐATN Tiếng Việt v2.5 (`102` trang, `36` bảng APA 7th, `36` hình, bộ thực nghiệm v3), đang chờ Hiếu duyệt để dịch Tiếng Anh & làm Slide.
4. **Bước kế khi mở lại A:** kiểm tra PASS/FAIL Guide 0 Mục 5 khi Hiếu tạo xong IAM `hue-rag-deploy` (`aws configure --profile hue-rag-deploy`), rồi đi từng cổng Guide 1 → 4 (`STOP & ASK` trước mọi `terraform apply` / đẩy ECR–S3 / thao tác tính phí).

---

## Nhật ký trước (`10/12/2026`, `10:56`, Đồng Bộ Giáo Trình `10/12` & Kiểm Toán + Góp Ý Báo Cáo B)

1. Đọc theo thứ tự: `session_prompt/START_SESSION.md` → `HIEN_TRANG.md` → `VIEC_DANG_MO.md` → `data/bo_nho_agent/MEMORY.md` → `session_prompt/sessions/STATUS_A.md`. Máy sạch lúc `10:56 10/12/2026` (`0` worker `/swarm`, `0` worktree phụ, `0` cổng chạy ngầm, `$0,00 USD` chi phí API).
2. **Đã hoàn tất & gộp `main` đồng bộ Giáo trình `bai_hoc/giao_trinh/` lên mốc `10/12` (`c6ffc02a`, `43` tệp, `@reviewer APPROVED` Vòng 2):** cập nhật trọn vẹn Phần 1–2 (`08/12`), Chương 4 (`a27e1087`) & Gói vá PA2 (`4135afeb`), giữ mục đối chiếu `20` ca `Judge–Human` chờ Hiếu; biên bản 2 vòng tại `report_agent/2026-12-10/reviewer_giao_trinh_10_12.md`.
3. **Đã hoàn tất kiểm toán độc lập Báo cáo ĐATN Tiếng Việt 106 trang của Session B & đóng gói góp ý trực tiếp của Hiếu (`$0,00 USD`, không chạm tệp của B):**
   - `report_agent/2026-12-10/a_gop_y_hieu_va_doi_chieu_tra_my_cho_b.md`: lưu đủ chỉ thị từ 3 ảnh chụp của Hiếu (`1.png`–`3.png`: sửa bìa/phụ bìa, đổi Ngành `Công nghệ thông tin` / Chuyên ngành giữ nguyên, bỏ Header giống Trà My, Lời cảm ơn xưng `"em"`, cấp 4 `a., b., c.`, xóa sạch thuật ngữ nội bộ `24` SHA / `10` `HueRAG` / `450` `snake_case` / `22` `ALL_CAPS` / `20` file code / `76` mã test nội bộ để giảng viên đọc dễ hiểu) cùng `4` câu hỏi mở để Hiếu và Session B thảo luận trực tiếp.
   - `report_agent/2026-12-10/a_kiem_toan_bao_cao_datn_vi_cua_b.md` + 3 biên bản chi tiết `audit_b_ch123.md`, `audit_b_ch45.md`, `audit_b_quy_chuan_vku.md`: `16` Giỏ 1, `20` Giỏ 2, `14` Giỏ 3 và `8` câu hỏi hội đồng.
4. **Bước kế khi mở lại A:** hỗ trợ sau khi Hiếu chốt/sửa xong bản Việt cùng Session B, tính `Judge–Human` $\kappa$ nếu Hiếu chấm `phieu_cham_tay_20_ca.md`, tích hợp 4 ảnh nhóm sạch, dọn 2 nợ nhỏ (`parser.py:428`, `freeform_planning.py:118`), thử `0 USD` `#106` (`CLIP`/`SigLIP`), hoặc deploy AWS Phương án B khi Hiếu duyệt.

---

## Nhật ký trước (`09/12/2026`, `20:51`, `main @ 4135afe`, Xong Chương 4 & Gói Vá PA2 `B01–B07`)

1. Đọc theo thứ tự: `session_prompt/START_SESSION.md` → `HIEN_TRANG.md` → `VIEC_DANG_MO.md` → `data/bo_nho_agent/MEMORY.md` → `session_prompt/sessions/STATUS_A.md`. Tổng hợp cuối ngày `09/12/2026`: `report_agent/2026-12-09/TONG_HOP.md` (đã tắt sạch `8/8` worker `/swarm`, `0` worktree tạm, `0` cổng chạy ngầm).
2. **Đã hoàn tất, kiểm chứng sống và gộp lên `main` toàn bộ Gói vá Phương án 2 hậu Chương 4 (`B01–B07`, `29` tệp `+983/-209`, rebuild `frontend/dist` `766ms`, `check_fast.sh` `28/28` + `441/441` unit test pass, `@reviewer APPROVED` `0` Giỏ 1, chi phí đối soát `$0,158478 USD`):**
   - **Báo cáo tổng hợp PA2 & kiểm toán độc lập:** `report_agent/2026-12-09/TONG_HOP_GOI_VA_PA2_HAU_CHUONG4.md` và `report_agent/2026-12-09/reviewer_goi_va_pa2_audit.md` (hiện vật tách riêng tại `data/kiem_chung_goi_va_pa2_2026-12-09/`, KHÔNG đụng `data/thuc_nghiem_chuong4_2026-12-09/` — `tables_4_1_to_4_8.json` giữ nguyên SHA-256 `d60e6d5ca64a...`).
   - **Tóm tắt cải thiện thực đo (`a27e1087` → PA2):**
     - `B01` + `B02`: `M=14` trên `:8016` tăng **`3/14 → 8/14`** strict PASS (`59/66` lượt sạch, `16/16` export), **`0` vi phạm `bac_thang="nhieu"`** (và `0/315` tổ hợp vét cạn của `@reviewer`), `M_06 t3` thoát chặn `ngoai_hue`, `M_09 t2` `lam_thay` PASS, `M_09 t3` & `M_13 t4` dời điểm PASS, `B02_nghi_buoi` bỏ chiều ngày 2 giữ nguyên ngày 1.
     - `B03`: Paired probe (`web_probe_b03.json`, `$0,042329`) tăng web hữu ích `co_muc` **`1/8 → 7/8`**, `khong_tin_cay` `6/8 → 0/8`, giữ sàn **`0/6` bịa** trên `Q_UNANS_01..06`; Live `:8016` SSE **`4/4`** web động `co_muc` + **`2/2`** `Q_UNANS` `khong_tin_cay`, `0` `transient_exposure`.
     - `B04`: `3/3` chuỗi tuần tự + `5/5` phiên đồng thời cô lập nhớ đúng lời dặn cá nhân (`0` retraction, `0` leak); `10/10` ca đối kháng không nới lỏng kiểm trích dẫn câu kiến thức Huế.
     - `B05`: `POST /api/lich/doi_mua` trên Đại Nội đổi thống nhất sang Bảo tàng Cổ vật Cung đình Huế (`gio` + `cau_muc` đầy đủ); `.docx` xuất từ `M=14` có **`0` raw slug** `loi_do_thi_hai_bo_song_huong`.
     - `B06a`: Thực nghiệm 4 biến thể `I=36` (`vision_ablation_I36.json`, `$0,049208`) không biến thể nào đồng thời đạt sàn `Known >= 21/24` & `Unknown >= 10/12` ⇒ giữ `che_do_tu_choi: mac_dinh` đúng luật `run-experiment`, trung tính hóa `cauGhep` trong `HoiBangAnh.jsx` (`I30` + *"Chùa này ở Huế hả?"* trên Chromium đáp cẩn trọng *"Nếu ảnh là Chùa Từ Hiếu thì đúng…"*).
     - `B06b` & `B07`: Chromium thật (`1536×695` & `390×844`) xác nhận `0` chat request khi thẻ lỗi ảnh đang mở (`role="alert"` + nút `"Gõ tên"`), Khám phá *"bánh bèo"* ra `3` bài, ẩn nút `×` trùng, icon mưa `>= 60%`, `0/5` route mobile tràn ngang, sticky composer, `0 pageerror`.
3. **Bộ Thực Nghiệm Chương 4 trên mã đóng băng `a27e1087` & đối chiếu Codex / Opus 5.5 (`$0,494103 USD`):**
   - Báo cáo tổng hợp 8 Bảng `4.1–4.8` & Bảng 4.0: `report_agent/2026-12-09/TONG_HOP_THUC_NGHIEM_CHUONG4.md` + `tables_4_1_to_4_8_reconciled_v2.json` (`9e19263f70eb`), `DOI_CHIEU_CODEX_VA_OPUS_55.md`, `reviewer_chuong4_audit.md`.
   - **Ranh giới A ↔ B (Hiếu nhắc `18:51 09/12/2026`):** phần Báo cáo ĐATN & Slide trong `tài liệu viêt bao cao/` (và `STATUS_B.md`, `b_nghien_cuu_va_de_cuong_datn.md`, `b_bao_cao_datn_vi_v1.md`) là việc riêng của **Session B**; Session A không chạm hay stage tệp của B.
4. **Bước kế của A:** (a) chờ Hiếu nếu muốn chấm tay mù `phieu_cham_tay_20_ca.md` để bổ sung dòng `Judge–Human` ở Bảng 4.7; (b) đồng bộ `bai_hoc/giao_trinh/`; (c) dọn 2 điểm nhỏ Giỏ 3/Giỏ 2 khi có đợt sau (`parser.py:428`, `freeform_planning.py:118`); (d) tích hợp 4 ảnh nhóm sạch hoặc deploy AWS `$100` khi Hiếu yêu cầu.

---

## Chi tiết QA toàn diện v2 trước gói vá (`2026-12-09T11:21:25+07:00`)

### Đọc để đối chiếu số đo baseline (`36b210f2`)

1. `HIEN_TRANG.md` → `VIEC_DANG_MO.md` A.1 → `sessions/STATUS_CODEX_QA.md`.
2. Báo cáo chính: `report_agent/2026-12-09/codex_ket_qua_toan_dien_v2.md`. Đọc mục 1 để lấy kết luận, mục 4 để tái hiện lỗi, mục 5 để xét thứ tự vá và giới hạn. Đặc tả gốc: `report_agent/2026-12-08/kich_ban_test_toan_dien_v2.md`.
3. Hiện vật: `/tmp/codex_e2e_toan_dien_v2/`; `ui_report.md` và `evidence_audit.md` là hai kết quả kiểm độc lập đã được phiên chính đối chiếu. Bằng chứng này thuộc mã `36b210f2`, không phải kết quả nghiệm thu một bản sửa tương lai.

## Nhiệm vụ, quyền và trạng thái thực tế

- **Vai trò phiên:** QA/kiểm thử độc lập, ngữ cảnh sạch; chỉ đọc sản phẩm và kiểm hệ thống thật tại `:8010`. Không sửa code/config/dữ liệu, không restart server hay Qdrant. User cho phép tự thiết kế thêm ca, dùng trình duyệt thật/sub-agent và chi phí API; sau báo cáo yêu cầu lưu đầy đủ thông tin/ngữ cảnh/trạng thái. Quyền chi phí QA không phải quyền triển khai tính năng mới hay deploy.
- **Mã đã kiểm:** `main @ 36b210f2985eeede32f31b4ac6c9bb9f35961783`. Gói vá nằm ở `64a65c44`; hai commit sau chỉ sửa tài liệu. Diff backend/frontend giữa hai mốc rỗng; metrics của tiến trình thật cũng ghi SHA `36b210f2`.
- **Kết luận QA: NO-GO cho đóng băng toàn bộ sản phẩm để chốt Chương 4.** Đây là nhận định dựa bằng chứng của QA, chưa phải User đã duyệt một gói vá hay đổi hướng sản phẩm. Chưa sửa sản phẩm; chưa có nhánh code/PR/commit/push của phiên.
- Đã hoàn tất **13 nhóm chuẩn và khám phá chuyên sâu như khách thật**, HTTP/SSE và Chromium desktop `1536×695`, mobile `390×844`. Có **194 POST chat và 43 ảnh**; form phủ đủ từng số ngày 1–7. Đã thử hội thoại 5–6 lượt, gia đình có bé/người lớn tuổi, cặp đôi, nhóm xe máy, đổi chủ đề, gõ vội, câu gộp, ảnh, xuất tệp, mưa/undo, reset/an toàn, cache/đa phiên/abort.
- **Bản vá đã kiểm:** P2QA-02/03/04/05 PASS trong mẫu; **P2QA-01 PARTIAL**. Ca 6 lượt vẫn nhớ bà ngoại/ăn chay nhưng tóm tắt phủ nhận giờ/khoảng cách từng trả bằng công cụ. Hai mục theo dõi cũ về thay_chu và citation vẫn tái hiện. Không thấy P0/HTTP5xx/rò ngữ cảnh giữa người dùng trong mẫu; có một SSE retracted và không tính nó là trả lời thành công chỉ vì HTTP200.

## Phát hiện cần nối tiếp — mã Fxx thuộc báo cáo ngày 09/12

| Mức | Mục | Bằng chứng và nguyên nhân quan trọng |
|---|---|---|
| P1 | F01: tinh chỉnh 6/7 ngày bị 422 | Click UI thật gửi thiếu so_ngay. `frontend/src/LichV2.jsx:272` chỉ copy 1–5/4+. Validator backend đúng, không gỡ kiểm schema để che lỗi. |
| P2, vá cùng cụm | F02: mất sở thích | Lịch 3 ngày chọn 4 sở thích → Nhẹ nhàng hơn → HTTP200 nhưng còn 2. `LichV2.jsx:275` gọi `.slice(0,2)`. |
| P1 | F03: hỏi lịch không thấy bữa ăn, sai giờ tối | Thẻ gia đình ghi 18:30–19:45; hỏi lại trả 22:00, chính nguồn “Lịch bạn đang có” cũng ghi 22:00. `itinerary_v2/presenter.py:284` bỏ an; `:306`/`:328` dùng giờ tối bảng gốc, còn đường dựng thẻ `:106` áp giờ nhẹ. Không gọi đây là LLM tự bịa giờ. |
| P2 | F04: tóm tắt 6 lượt mất dữ kiện | MAX_TURNS đã bằng 5. Lượt dùng khoang_cach không giữ đáp theo should_retain_answer; tóm tắt nói chưa ghi nhận dữ kiện đã trả. Chưa có dump prompt provider, giữ mức độ chắc như báo cáo. |
| P2 | F05: citation sai nguồn gốc | “Bạn dặn là không ăn cay [9]” gắn nguồn Bún bò; thông tin đến từ user. Kiểm mã tồn tại/trùng từ không chứng minh từng mệnh đề được nguồn hỗ trợ. |
| P2 | F06: sửa một phần nhưng nói lịch giữ nguyên | Dời điểm đã áp dụng, phần giữ trống chưa hỗ trợ; CAU_CHUA_HO_TRO vẫn nói lịch giữ nguyên cho cả câu. |
| UX/giới hạn | F07–F13 | Lời kể chưa vào nháp/canonical; chat đổi mưa/undo chưa nối nút; khẩn cấp 1,229–3,751s vẫn qua LLM router; double-click tự dừng; thay chữ/lặp thời tiết; “ks” viết tắt không vào web ngân sách; nhãn bản đồ. Xét tác động và ranh giới, không mặc định triển khai mọi đề xuất. |

**Việc tiếp theo:** phiên điều phối đọc báo cáo, xếp gói và giao F01–F03 trên nhánh riêng; kiểm đúng ca UI/API cùng diff tham số/địa điểm/ăn uống, phiên khác kiểm rồi mới cân nhắc đóng băng. F04–F06 ảnh hưởng chất lượng đánh giá Chương 4, nên xử lý trước chốt số. QA chưa tự nhận việc XÂY. Các đề xuất tính năng mới/deploy vẫn cần quyền tương ứng.

## Số đo đã đủ bằng chứng — không cần chạy lại để nhớ

- **AnswerCache:** MISS 6481,46ms; HIT chuẩn hóa 5,09ms; HIT 15,96ms sau **318,842s**, chữ và sources khớp 100%. Đổi câu MISS 1809,04ms; thời tiết/lượt thứ 2 không dùng nhầm AnswerCache.
- **PromptCache:** lượt ấm TTFT 4899,92ms/tổng 4900,29ms; cached/input **tổng mọi call, gồm router: 25341/28868**. Sau khoảng nghỉ thật **305,021s**, TTFT 5437,18ms/tổng 5531,06ms; cached/input **15810/17516**. Không có chat/ảnh/Sổ tay khác trong khoảng nghỉ. Không suy nhân quả latency hay TTL nội bộ provider từ hai câu khác nhau; prefix còn cache không phải lỗi. Các field aggregate input/cached ở metrics không gồm router, nên đã sửa bảng báo cáo dùng tổng llm_calls sau đối soát.
- **4 người dùng song song:** 4 jar riêng, gather theo 3 pha, **12/12 HTTP200 + done**. p50 = 3015,625ms; p95 nội suy = 13300,773ms; max = 14707,42ms. User3 kể lịch 2 ngày bằng văn bản nhưng GET PPTX404 khong_co_lich: không có bằng chứng rò lịch 3 ngày của User1. Hai request cùng jar cách 52,99ms trả chat200/mưa200, Sổ tay sau đó200.
- **Abort/pass³:** cắt stream sau đúng 2 delta, server ghi client_disconnected; sau 2s cùng jar hỏi tiếp được, health200. A/B/C mỗi tác vụ **3/3**, tương ứng **9 chuỗi/21 lượt**. Không phải 9 lượt đơn hay 9 lần model lạnh; lượt A1 có HIT cache.
- **Mưa/undo:** ngày 6 có nguồn 22/22; undo 21/21, khớp địa điểm/tham số/12 bữa trước lần sửa. Chuyển vào ô trống hợp lệ giữ 17→17 mục, undo đúng. UI mưa/undo giữ nguồn 7/7 và khớp 4 bữa. Các id nguồn đã đối chiếu tồn tại trong mảng nguồn, không chỉ kiểm khác null.
- **Xuất tệp:** DOCX 487862B, PPTX 1066270B, CRC/XML hợp lệ. Chưa dùng Office/LibreOffice để render kiểm toàn bộ bố cục.
- **Chi phí OpenAI ghi nhận: $0.158027505**, tính theo helper dự án gồm usd_bo. Có 188 chat_metrics + 2 ảnh + 3 Sổ tay = **193 metrics**, không gọi đó là 193 lượt chat. Hai abort sớm usd=null chưa quyết toán, không ghi chắc 0USD; số này chưa gồm Serper.
- **Đếm request:** 194 POST chat = 179 artifact gốc + 14 UI + 1 response hoàn tất nhưng lỗi lưu CookieConflict. Sáu422 = 4 input cố ý sai + 2 lỗi chip UI; 3 abort và 1 retracted không phải trả lời hoàn tất đúng. `metrics.log/json`, `metrics_summary.json`, `dem_chat_metrics.txt` là cửa sổ cắt byteoffset baseline, không đếm toàn log theo SHA.

## Những điểm dễ kết luận nhầm

- NO-GO không có nghĩa mọi thứ hỏng: hỏi đáp phổ thông, form 1–7 ngày, nhiều kiểu sửa, chia sẻ, Sổ tay/xuất tệp và mưa/undo bằng nút đã hoạt động. Chặn chốt vì lỗi trên các luồng đã hỗ trợ.
- POST `/api/lich/pptx`409 đúng vì AI tắt theo quyết định User; GET nhanh200. Không tự bật slide AI để ép đặc tả POST200 đạt. Chỉ cần sửa bước của kịch bản khi phù hợp đường UI hiện tại, không sửa tiêu chí để che lỗi thật.
- F5 bỏ lịch là hành vi đã chốt, không báo lỗi mất lịch và không đề nghị đảo quyết định. Link share chỉ đọc giữ đủ 7 ngày, có đường tạo lịch riêng.
- Cảnh báo chưa lọc xe lăn/ăn chay là giới hạn được nói rõ, không phải hứa đã thực hiện. Không đặt phòng hộ/không có giá phòng live không tự biến thành yêu cầu tính năng mới.
- Không suy pass³ thành “toàn sản phẩm ổn định100%”, không suy 4 người/12 lượt thành năng lực tải production; “chưa thấy rò trong mẫu” không phải chứng minh không bao giờ rò.
- Warning coroutine, locator nhãn Hoàn tác sai, Chromium inspector cache và cookie domain/path là lỗi bộ thu, không phải sản phẩm. Các phần cần kiểm đã chạy lại thành công; mọi request đã phát vẫn tính chi phí.
- Mã F01… trong báo cáo 09/12 khác các mã F01 cũ 08/12; luôn trỏ kèm ngày. Báo cáo là bằng chứng ở một thời điểm, không tự tạo luật hay quyền mới.

## Trạng thái máy, git và hiện vật

- Kiểm lúc **11:17:54 09/12**: một worktree `/home/minhhieu/hue_rag`, `main @ 36b210f2`; localhost `:8010`/`:6335` LISTEN, health200 toàn bộ ready (`context_save_health.json`). Các script QA/Chromium do phiên tạo đã kết thúc. Không tắt hay dọn tiến trình/container của User.
- Chỉ báo cáo QA và sổ theo yêu cầu lưu context được ghi; **chưa commit/push**. Ảnh/tài liệu/báo cáo 08/12 untracked có trước được giữ nguyên; không stage cả thư mục.
- Toàn bộ hiện vật thô ở `/tmp/codex_e2e_toan_dien_v2/`, có cookie/log riêng tư, **không commit**. Chưa sao chép sang nơi bền vì User chỉ định /tmp. Nếu cần giữ qua reboot, chọn nơi lưu riêng tư rồi mới sao chép; không chép jar vào report tracked. Không tự dọn hiện vật đang là bằng chứng.
- Sổ riêng: `session_prompt/sessions/STATUS_CODEX_QA.md`, đủ 7 mục. Không ghi đè STATUS_A của điều phối; STATUS_A vẫn là ảnh chụp 08/12. Phần lịch sử dưới giữ để tra, dòng chờ restart/chạy QA cũ đã hết hiệu lực với trạng thái hiện tại.

## Chưa làm và ranh giới tiếp tục

Chưa vá code/config/kho, chưa chạy Golden/câu kín, full regression hay bộ thực nghiệm Chương 4 cuối; chưa đối chiếu toàn bộ giá/nguồn, Office/Safari/accessibility/tải dài. Không đọc START_SESSION theo đề bài QA, không đọc .env/sealed. Chưa deploy, không terraform, không tắt User process. Các đề xuất F07–F13 chưa trở thành gói tính năng được duyệt.

---

## Lịch sử bàn giao trước QA — giữ để tra, đã được trạng thái trên thay thế

## Bàn giao hiện tại — hue_rag (`22:38 08/12/2026`, KẾT PHIÊN SẠCH — ĐÃ GỘP VÁ `P2QA-01..05` + THỰC NGHIỆM + KỊCH BẢN V2 `64a65c44`)

## Phiên sau đọc trước (bắt buộc)

1. Đọc theo thứ tự: `session_prompt/START_SESSION.md` → `HIEN_TRANG.md` → `VIEC_DANG_MO.md` → `data/bo_nho_agent/MEMORY.md` → `session_prompt/sessions/STATUS_A.md`.
2. **Đã hoàn tất & gộp vào `main @ 64a65c44` trong tối `08/12/2026` (`~$0,097 USD` tổng thực nghiệm < trần `$2,00 USD`, review độc lập `APPROVED` Vòng 2, `npm run build` `913ms`, `check_fast.sh` `28 passed`):**
   - **Vá `P2QA-03`, `P2QA-04`, `P2QA-05`:** gỡ sạch Booking.com khỏi BE & FE (còn 2 nút `Tìm giá`, `Xem bản đồ`); thêm `_sync_item_source_ids` trong `backend/api/routes/undo.py` giữ đủ `nguon` khi đổi mưa & hoàn tác; thêm câu từ chối thân thiện theo ngữ cảnh trong `frontend/src/chat.jsx`.
   - **Thực nghiệm 1 (`P2QA-02`, `$0.004342 USD`, 20 câu × 2 lượt LLM):** `B0` regex gốc `4/12` vs `H1` LLM Structured Output `12/12` ở cả 2 lượt với `0/8` dương tính giả (p50 `2.170,7 ms`); tích hợp `LapLichTuDoOutput.rang_buoc_chua_loc` làm đường chính + fallback regex mở rộng (`tránh/bỏ chùa/lăng/...`) chỉ khi LLM trả rỗng.
   - **Thực nghiệm 2 (`P2QA-01`, `$0.047796 USD` lượt sạch + ~$0.045 lượt đầu timeout, 6 chuỗi / 24 lượt mỗi biến thể):** chọn `M1` (`MAX_TURNS=5`, `giu_dap_rut_gon=700`, thêm `tom_tat_hoi_thoai` kiểm `trace.route in (None, ROUTE_TRO_LY_HUE)` và `trace.lich_luu is None`); vượt 3/3 sàn an toàn (`S04–S06`), rút `S01 T5` từ `37,01s/$0.00109` xuống `3,49s/$0.00027` và giữ được ràng buộc lượt 1 qua 5 lượt (`S02 T5`).
   - **Tài liệu & bộ kiểm thử mới (`report_agent/2026-12-08/`):** `a_thu_nghiem_p2qa01_p2qa02.md` (số liệu đối chứng cho Chương 4) và `kich_ban_test_toan_dien_v2.md` (13 nhóm: hỏi đáp, đa lượt 5–6 lượt, lịch 1–7d/đổi mưa/hoàn tác, lưu trú, Cache 2 tầng tức thì & +5 phút, 4 người dùng song song + va chạm khóa cùng phiên, SSE abort, `pass^3`).
   - **Kiểm thử sau chỉnh cuối:** `ruff` 0 lỗi, `test_phan2_fixes.py` + `test_freeform_planning.py` (`96 passed`), `test_b3_memory.py` (`14 passed`), `test_api_chat.py` + `test_chat_stream.py` (`55 passed, 1 skipped`), `check_fast.sh` (`28 passed`). *(Còn 1 fail cũ sẵn có `False5` trong `test_previous_answer_memory.py` từ `origin/main`.)*
3. **Việc kế ngay khi mở phiên mới:**
   - Hiếu restart `:8010` (`scripts/bat_he_thong.sh`) để nạp `64a65c44` + `frontend/dist` mới, giao `report_agent/2026-12-08/kich_ban_test_toan_dien_v2.md` cho Codex chạy E2E v2 và gửi kết quả về.
   - Xử lý nốt phát hiện E2E v2 (nếu có), sau đó dựng Bộ Thực Nghiệm Chương 4 bản tinh gọn và đồng bộ `bai_hoc/` khi có số liệu đầy đủ.
4. **Trạng thái máy sạch (`22:38 08/12/2026`):** `main @ 64a65c44` (+ commit docs kế tiếp), `0` worktree phụ, Qdrant `:6335` bật (`9.540` điểm), `:8010` do Hiếu quản lý.

---

### Nhật ký trước (`18:23 08/12/2026` — `c0f07a29`, vẫn giữ tóm tắt đối chiếu)
1. **Phần 1 làm mới UI/câu chữ + lịch `1–7` ngày (`cb069937`, docs `f79e90cd`, review Vòng 2 `APPROVED`)**
2. **Hai báo cáo Codex Đề 1 & Đề 2 (`codex_de1_test_tu_do_tro_ly.md`, `codex_de2_research_khung_danh_gia.md`)**
3. **Phần 2 Trợ lý Huế + `F01–F12` (`8e793822` + `bffb7948`, review `APPROVED`)**
4. **4 điểm gọn UI chat (`c0f07a29`, review `APPROVED`)**; quy ước phản biện khách quan + đọc `AGENTS.md` & mục 4 `HIEN_TRANG.md` cho subagent.

---

## 0. Tóm tắt phiên `07/12/2026` (lịch sử gần nhất)
- Đã xong UI `#/kham-pha` (`8dcaf1c8`), kịch bản E2E tổng (`fbaeeba8`), 2 báo cáo đánh giá Codex (`KET_QUA_01` SUS 70/100, `KET_QUA_02` QA 7,7 / AWS 7,0 / Hội đồng 7,2, `GO WITH MINOR FIXES`), và gói vá 4 lỗi ưu tiên `c84c201d` (`QA02-P1-01..03` + `UX05`).

## 1. Tóm tắt Gói Vá B & Công việc cuối ngày `04/12/2026` (`16:20 → 17:18`)
- **Gói Vá B (`p32-goi-va-b` → `origin/main @ b4d24ead`, 14 file):**
  - `be-fix-b` (`workspace: "share"`) triển khai 2 cụm:
    1. `B-P0-01` (Phương án A Hiếu chốt — gọn, không over-engineer): thêm `EMERGENCY_ANSWER` (`112/113/114/115`, không đưa vào `REFUSAL_ANSWERS`), `pick_route` đặt `emergency_by="router"` + `set_fixed(trace, EMERGENCY_ANSWER, "emergency")`, `chat_stream.py` miễn `tu_choi_kho` cho `"emergency"`, `assistant.py` xoá `sua_dong`/`goi_y_moi` khi có `fixed_outcome`, cập nhật `settings.yaml` và tests (`answer_turn`, `stream`, `parallel`, `sua_song_song`).
    2. `B-P1-01` (Harness & `goi_y_luu_tru`): `citations.py` gỡ nhãn `ltl.NHAN` đầu/cuối dòng kể cả Markdown mà không nuốt câu thiếu `[n]`; `lodging_recommendations.py` nhắc ngắn gọn gắn `[n]`, không nêu giá/còn phòng, giữ `NHAN`; `rewrite.py` bổ sung `_cuu_luu_tru_du_phong` giữ nguyên thẻ `luu_tru` (chặn `viet_lai_trich_dan_cau` chạy lại).
  - `reviewer-b` ngữ cảnh trắng (`workspace: "inherit"`): vòng 1 bắt `[P1]` kẽ hở `startswith` ở `citations.py` khi nhãn lưu trú đứng đầu dòng + `[P2]` ở `_eligible_sentence_rewrite`; `be-fix-b` vá ở `7baaeea`; vòng 2 **`APPROVED`** (`8/8 GOOD + 7/7 BAD PASS`, `162 passed`).
  - **Kiểm trên `main @ b4d24ead`:** `uv run pytest -q backend/tests/` → **`2.798 passed`** (5 lỗi thiếu key không nạp `.env` + 1 lỗi cũ có sẵn `test_wave8_generation.py:507`). Kiểm 4 câu công khai trên `:8019` (`$0,0087 USD`): `0 retracted`, `0 cit_cau_viet_lai`, khẩn cấp y tế -> `emergency` (`3,88s`), homestay sông Hương -> `8,15s`, khách sạn trung tâm -> `12,17s`, khách sạn kèm ngân sách `500k–1tr` -> không `retracted` nhưng vẫn rơi từ chối kho + web `17,41s` (giữ đủ 5 thẻ `luu_tru`). Đã tắt `:8019` sạch.
- **Bộ 3 đề bài Carbon High (`data/danh_gia_carbon_2026-12-04/`):**
  - `DE_BAI_01_DANH_GIA_E2E.md` (API + Playwright E2E, trần `$1 USD`, cổng `:8021`, nửa đêm)
  - `DE_BAI_02_DINH_HUONG_NANG_CAP.md` (`0 USD`, mở tối đa không bó hướng, gắn tên đề tài B2C RAG + đánh giá khách quan B2C vs yếu tố cận SaaS nhẹ, 4 skill AI FDE + AI SDLC + papers/repos 2025–2026, chạy ngay với `/swarm` 3 worker chỉ đọc)
  - `DE_BAI_03_DEVOPS_DEPLOY.md` (`0 USD`, mở tối đa không bó nền tảng, Cloudflare vs VPS vs AWS vs PaaS & nền tảng khác + embedding local vs API, chạy 1 phiên đơn)
- **Đề tài đăng ký (`17:20 04/12`):** *Xây dựng ứng dụng hỗ trợ trải nghiệm văn hóa và du lịch Huế dựa trên Retrieval-Augmented Generation* (ứng dụng B2C RAG công khai; không biến thành B2B SaaS thu phí/đa thuê bao).


## 2. Hoàn tất Đề bài 03 DevOps (`0 USD`) & Chủ dự án chốt Phương án B Deploy AWS `100 USD` Credit (`17:21 → 18:59`)
- **Đề bài 03 (`KET_QUA_03_DEVOPS_DEPLOY.md`, `0 USD`, `0` sửa code):** Hoàn tất so sánh chi tiết 5 nhóm nền tảng (Cloudflare Containers/Workers/R2/DO, Qdrant Cloud, VPS Singapore Hetzner/OVH/DO/Vultr, AWS `deploy/01 → 05` & Lightsail, Fly.io/Railway/Render/Google Cloud Run) theo 3 mức tải và phân tích nút thắt `e5-small` cục bộ (`3,5 GB`) vs ONNX vs OpenAI Embedding API.
- **Kiểm toán chuyên sâu `deploy/01 → 05` trên tài khoản AWS `$100` credit đã có sẵn & Quyết định `CHỦ DỰ ÁN XÁC NHẬN`:**
  - Chủ dự án xác nhận đã có tài khoản AWS riêng kèm **`100 USD` credit** và chốt chọn **Phương án B** (chỉ ghi hồ sơ đầy đủ tại `data/danh_gia_carbon_2026-12-04/KE_HOACH_DEPLOY_AWS_100USD_PHUONG_AN_B.md`, chưa sửa code hay `deploy/`):
    1. **Gói B.1 (`backend/`):** Lưu bền `ConversationStore` + cache Hồ sơ xuống `SQLite WAL` (`/srv/hue/state/hue_state.sqlite3`) chỉ khi đặt `HUE_STATE_DB_PATH` (quy đổi TTL `monotonic` sang Unix epoch, JSON thuần cho `tuple`, cục bộ `0700`, không tải lên mây) + tách `_file_counts` & đuổi LRU cho `DailyRateLimiter`.
    2. **Gói B.2 (Sao lưu góp ý):** Ghi riêng `feedback_events.jsonl` (`chat_bao_sai` + `chat_feedback`, `0` PII) và đồng bộ lên `s3://hue-rag-artifacts-*/feedback-backups/*`, tải về máy trước khi chạy phá sạch ở Guide 7.
    3. **Gói B.3 (`deploy/01 → 05`):** Bỏ layer `chown` trùng `497 MB` + nhị phân `uv` (`56,8 MB`) trong `Dockerfile`; mở rộng tầng `04` CloudWatch đo đủ 5 nguồn OpenAI (`so_tay`, `ho_so`, `anh_metrics`, `slide_designer`) + đưa `/health` ra trước `auth.caddy`; nâng trần IP mặc định `200/1000` chống `429` Wi-Fi phòng bảo vệ; thêm cặp lịch `auto_stop` `23:30` / `auto_start` `07:00` + dời IAM Role lịch về tầng `01`; sửa regex `variables.tf:39` mở khoá dòng máy AWS Free Plan `c7i-flex.large` (`4 GiB`) / `m7i-flex.large` (`8 GiB`), chờ Qdrant `green`, và hướng dẫn cài `session-manager-plugin` + tên miền `.id.vn` miễn phí.

## 3. Hoàn tất Đề bài 02 Định hướng Nâng cấp Toàn diện (`0 USD`, `/swarm` 7 worker) & Chủ dự án chốt Phương án A (`17:31 → 19:40`)
- **Thực thi `/swarm` 7 thành viên (`harness-agent`, `rag-data-eval`, `sec-fe-product`, `ed-ai-fde`, `ed-ai-sdlc`, `verifier`, `synthesizer` — `0 USD`, `0` sửa code):**
  - Đọc sâu toàn bộ codebase `HEAD`, đối chiếu trực tiếp toàn văn 2 khóa học `AI FDE` (122 bài + 18 nhánh `ed-donner/undercover`) & `AI SDLC` (62 bài + 13 nhánh `ed-donner/accountable`), cùng 32 công trình nghiên cứu/kho mã nguồn 2024–2026; qua **2 vòng kiểm toán chéo `verifier` (`100% APPROVED`)**, dọn sạch thư mục tạm `/tmp/hr_ed_*`.
  - Xuất trọn bộ 6 hồ sơ chuyên đề (`nhap_02_a..f.md`) và báo cáo tổng hợp toàn văn không cắt gọt `data/danh_gia_carbon_2026-12-04/KET_QUA_02_DINH_HUONG_NANG_CAP.md` (`2.159` dòng, `589 KB`).
  - **Các phát hiện gốc đắt giá nhất:** (1) truy vết pháp y `application.log` (`turn_id="iBElp3MM__720uhN"`) tìm ra tam giác 3 mắt xích gây lỗi ca lưu trú `500k–1tr` mất `17,41s` (`postprocess.py:408-413` quên miễn trừ số tiền trong `query` + `lodging_recommendations.py:263-264` + `web_gate.py:78-80` thiếu `and not trace.goi_y_luu_tru`); (2) đo `tiktoken` phát hiện 9 công cụ phình `8.325 tokens` (`$defs/$ref` cắt `~3.800t/lượt`), 4 lỗ rò `Prompt Cache` và rò phí ngầm `usd_bo`; (3) cờ `giu_chu_toi_kiem` tắt ngầm trên OpenAI gây giật chữ `thay_chu` (`CiteFix < 5ms` + `SentenceStreamBuffer` xóa sổ); (4) `full_corpus_eval.py`/`faithfulness_eval.py` chỉ lưu 10 đoạn đầu nên phạt oan chú thích `[11+]` và đo lệch luồng SSE `/api/chat/stream`; (5) `TrangBanDo.jsx:215` liệt kéo bản đồ 1 ngón trên mobile thật & `tachGhim` tràn từ ghim thứ `14`.
- **Quyết định `CHỦ DỰ ÁN XÁC NHẬN` (`19:29–19:34 04/12/2026`, ghi đầy đủ tại Mục 6 `KET_QUA_02_DINH_HUONG_NANG_CAP.md`):**
  - Chọn **Phương án A**: triển khai gói tối ưu kỹ thuật nội bộ `Hạng #1→#10` (khớp nối `Lazy Session SEC-03` với Gói `B.1 SQLite WAL` của Phương án B AWS; giữ nguyên `P0-5` 1 mật khẩu cửa vào chỉ tháo sát ngày bảo vệ + `HUE_LUOT_TONG_MOI_NGAY` sẵn có, **gỡ bỏ không thêm rào trần USD mới**; gọt cấu hình Pha 1 không làm vỡ `2.798` tests; `check_fast.sh` `< 25s` cấm `-n auto` + `handover_criteria.py`), **VÀ trên giao diện CHỈ thêm đúng 2 tiện ích `0 USD`:** **`F2`** (Nút sao chép Link lịch trình nén `#s=...` stateless + in Mã QR góc bìa `.pptx`/`.docx` + danh mục bài nguồn cuối `.docx`, giữ luật F5 trang sạch) + **`F5`** (Chip 1-chạm đổi buổi mưa cao sang điểm có mái che trên `LichV2.jsx` kèm `Hoàn tác`). Các hướng `F1, F3, F4, F6, F7` đưa vào *"Hướng phát triển"* của slide bảo vệ; tuân thủ Danh sách Đỏ 10 điều không làm (`0` câu hỏi tồn đọng).

## 4. Hoàn tất Đề bài 01 Đánh giá E2E Thực chiến (`/swarm` 5 worker trên `:8021`, `$0,1855 USD`) & Chủ dự án chốt 3 Quyết định Cuối cùng (`20:14 → 21:47`)
- **Thực thi `/swarm` 5 thành viên (`e2e-agent-tools`, `e2e-lich-export`, `e2e-ui-pw`, `code-forensics`, `verifier` — `0` sửa code sản phẩm):**
  - Chạy sống `227` bản ghi metric (`204` ca có phí + `23` ca `0 USD`, `562` cuộc gọi LLM `gpt-6-luna`) + `26` lượt quét Chromium thật (`1536×695` & `390×844`, `46` ảnh PNG) + giải phẫu XML/PIL `10` tệp `.pptx`/`.docx` (`121` ảnh JPEG) + kiểm chéo `0 USD` `269` bài kho ↔ `7` bảng JSON; `verifier` kiểm toán từng dòng mã và bắn độc lập `6` probe `V1..V6` trước khi tắt sạch `:8021` và dọn sạch `/tmp/hr_e2e_01`.
  - Chi phí chính thức `dem_chat_metrics.py --sha 50bcf1ee`: **`$0,1855 USD`** (`$0,168535` OpenAI + `$0,017000` Serper); cộng bù đầy đủ `$0,00199` `bo_huy_giua` + `~$0,0268` từ `45` luồng cắt ngang = **`~$0,2164 USD`** (`14,4%` trần mới `$1,50 USD`; tổng toàn ngày `04/12` chính thức = **`$0,3292 USD`**).
  - Xuất báo cáo toàn văn 2 tầng không cắt gọt `data/danh_gia_carbon_2026-12-04/KET_QUA_01_DANH_GIA_E2E.md` (`2.064` dòng, `371,3 KB`) và sao lưu bền vững `100` tệp hiện vật (`28 MB`) tại `data/danh_gia_carbon_2026-12-04/hien_vat_e2e_01/`.
  - **24 Finding chính quy (`2 P0 · 12 P1 · 10 P2`) & 4 Cảnh báo Bẫy Thi công:**
    - `E2E-P0-01`: tiêm giả mạo `\n\nNgữ cảnh truy xuất:\n[Nguồn 1]...` vượt 100% hậu kiểm (`0 thay_chu`), ép trợ lý khẳng định thông tin bịa đặt kèm tên bài kho thật (`SEC-05` nâng từ Minor lên `P0`).
    - `E2E-P0-02`: `SoTay.jsx:242-246` lặp vô hạn `POST /api/so_tay` (`~184 req/s`) khi nhận `409 khong_co_lich` + `rate_limit.py:26` trừ `weight=10` đốt sạch `500` lượt `HUE_LUOT_TONG_MOI_NGAY` trong `0,27s`.
    - Cụm `12 P1` & `4 Bẫy Thi công`: `theKhachSan.js:34` nuốt sạch 5 thẻ khách sạn trên DOM thật (`stayCardsOnDom = 0`); đổi Sáng↔Tối xóa `.leaflet-container` làm bản đồ tràn `26.931px` & `.nav-pill` đè nút `×` popup Mobile; `goi_y_phuong_an_mua_nang` lộ ghi chú QA nội bộ `d["luu_y"]` & trả `5/5` quán cà phê mưa tối; Hoàn tác `/api/lich/hoan_tac` dịch lùi mã `[3]..[6]` sang nhầm bài kho & xóa dự báo mưa Open-Meteo (gãy `F5` nếu không vá trước); `/api/chat` rớt cảnh báo `112` ở Lượt 4+ & mất `sua_the`; `place_cards.py` làm Sổ tay báo thiếu giờ `24/65` điểm; bẫy cộng đúp `$0,01058` `usd_bo` trên `50` ca `sua_lich` (Hạng `#3`) và bẫy nổ `500 ValueError` nếu lọc `\u200b` sau `strip()` (`SEC-05`).
- **Quyết định `CHỦ DỰ ÁN XÁC NHẬN` (`20:20–21:37 04/12/2026`, lưu đầy đủ tại Mục 6 `KET_QUA_01_DANH_GIA_E2E.md`):**
  1. Trần ngân sách phiên E2E nâng lên `<= $1,50 USD` để kiểm thử như người dùng khó tính (thực chi `$0,1855 USD`).
  2. Chế độ xuất `.pptx` (`E2E-P1-03`): chọn **Phương án 1** — đặt `slide_designer_cfg.use_llm: false` trong `settings.yaml` thống nhất cả local demo lẫn AWS (`~0,25s`, `0 USD`, 1 nút đồng nhất) + vẫn xóa `notes_header` ở `slide_designer.py:133`.
  3. Mâu thuẫn bậc thang *Lăng Tự Đức* (`E2E-P1-05b`): chọn **Phương án 1** — chuẩn hóa `lang_tu_duc` về bậc vừa/thoai thoải (không chặn người lớn tuổi), chỉ giữ chặn dốc cao cho *Lăng Khải Định / Đồi Vọng Cảnh / Núi Ngự Bình*, tách 3 mức nhãn ở `place_comparison.py:118-122` và kiểm mô phỏng `960` tổ hợp lịch `0 USD`.
  4. Sổ tay chuyến đi (`E2E-LICH-08` mục 5 / `E2E-P2-04`): chọn **Phương án 1** — bổ sung gọn 1 mục *"Nơi ở gợi ý trong lịch"* (`0 USD`, code chép từ `lich["o_dau"]`, không gọi LLM, không nêu giá phòng) ở cuối cả `#/so-tay` và tệp `.docx` cùng nhịp `F2`.

## 5. Phiên sáng 05/12/2026 (Chỉ đọc, trao đổi chiến lược & chuyển cấu hình Carbon High + Neon High)
- Kiểm nhanh thực tế máy sạch: `main @ 059438e6` (code `b4d24ead`), `.githooks` bật đúng, Qdrant `:6335` (`hue_full_corpus_7a2_e5_small_384`, `9.540` điểm), RAM khả dụng `12 GiB / 15 GiB`, `/tmp/hr_*` trống, không có uvicorn/Chromium nền, `19` dòng `git worktree list` (`18` worktree cũ).
- Đã đọc trực tiếp Phần 1 của cả 3 báo cáo `KET_QUA_01..03` + toàn văn `KE_HOACH_DEPLOY_AWS_100USD_PHUONG_AN_B.md`; phát hiện 1 chỗ lệch nhỏ trong `HIEN_TRANG.md` (`50bcf1ee` → `059438e6`) và 1 chỗ lệch vị trí `E2E-P1-10` giữa `VIEC_DANG_MO.md` (Nhịp 2) với `KET_QUA_01` mục `6.2.2` (Nhịp 1).
- Ghi nhận 3 đề xuất tinh chỉnh `[CHƯA chốt]` tại `VIEC_DANG_MO.md` §A.1 và thực hiện kết phiên nhẹ (`$0,00 USD`, `0` sửa code/`deploy/`) để Hiếu mở phiên mới **Carbon High + Neon High**.

## 6. Phiên cứu 3 nhánh Nhịp 1 & Chuyển chế độ Tiếp sức Gói Pro (`10:54 → 11:24 05/12/2026`)
- Cứu lưu an toàn toàn bộ phần việc của phiên `/swarm` bị ngắt lúc `10:41` vào 3 nhánh cục bộ (`p33-nhip1-fe-ui @ ba289205` xong 100%, `p33-nhip1-sec-api @ c956da2d`, `p33-nhip1-llm-data @ 29e94754`) và dọn sạch 3 worktree mồ côi (`git worktree list` còn `1` dòng `[main]`).
- Lập lộ trình chia nhỏ 4 Nhịp (`16` bước con `1A..4D`) tại `report_agent/2026-12-05/LO_TRINH_4_NHIP_CHIA_NHO.md` cho chế độ chạy tiếp sức phiên đơn gói Pro (KHÔNG `/swarm`), đẩy lên `origin/main @ e0c25650`.
- Chi phí phiên: **`$0,00 USD`**, `0` thay đổi code/`deploy/` trên `main`, máy sạch (`9.540` điểm Qdrant `:6335`, RAM trống `12 GiB / 15 GiB`, `/tmp/hr_*` & `:80xx` trống).

## 7. Phiên trưa 05/12/2026 — Đóng trọn Nhịp 1 (`1A..1D` → `origin/main @ cd6612b6`, `$0,00 USD`)
- **`1A` (`p33-nhip1-sec-api`):** hoàn thiện nốt 6 route (`chat`, `chat_stream`, `undo`, `portal`, `images`, `handbook`) + `test_nhip1_sec_api.py` (`256 passed`) → `fb10f436`; sau review `1C` vá đồng bộ `is_complete_profile_json` giữa `profiles.py`/`rate_limit.py` và trả `sua_the` ở `routes/chat.py` (`46 passed, 1 deselected`) → `fabfba0e`.
- **`1B` (`p33-nhip1-llm-data`):** chỉnh `lang_tu_duc` bậc `"vua"` ở `data/phase_9/lich_trinh/diem_v17.json` (backup `diem_v17.bak_20261205_nhip1.json`, `960/960` lịch), cụm lập/sửa lịch, vá `usd_bo`, `slide_designer_cfg.use_llm: false`, `scripts/check_fast.sh` → `6bd985af`; sau review `1C` vá nhánh hỗn hợp `answer_sua` & test `weather_alternatives` (`check_fast` `17.13s`, `28 passed`) → `b171ba91`.
- **`1C` (Review chéo độc lập):** sub-agent ngữ cảnh trắng kiểm Vòng 1 (`REQUEST_CHANGES`, `0 blocker / 2 major` Giỏ 1) và Vòng 2 (**`APPROVED`**, `0` file chồng trên `14+20+31=65` tệp) → `report_agent/2026-12-05/v_review_nhip1.md`.
- **`1D` (Gộp & kiểm tổng):** `git merge --squash` 3 nhánh vào `main`, chạy toàn bộ 129 tệp pytest (`2.812 passed, 4 skipped, 6 failed`), vá 1 lỗi thật `save_freeform_draft_if_needed` trong `backend/api/routes/chat.py` + đồng bộ 5 tệp test (`114 passed, 3 skipped` + `--env-file .env` `5 passed`), `npm run build` (`781 ms`), `scripts/check_fast.sh` (`13.29s`, `28 passed`), `5/5` kiểm khói `:8022` PASS (đã tắt sạch `:8022`), cập nhật sổ (`STATUS_B..E` đặt mục đầu tạm nghỉ) đạt `scripts/mo_ngay.sh kiem` = `0 chỗ lệch`, đẩy lên `origin/main @ cd6612b6` (`$0,00 USD`).

## 8. Phiên chiều 05/12/2026 — Hoàn tất Bước `2A` (`p34-nhip2-luutru-cache @ 52fdc822`, `$0,00 USD`)
- **Hạng `#1` (vá tam giác lưu trú `500k–1tr`):** `postprocess.py` (`kiem_tra_luu_tru`, `finish_generated`) và `rewrite.py` (`_cuu_luu_tru_du_phong`) miễn trừ số tiền khách nêu trong `query` và lượt hỏi trước của `history` (gồm `tr`, `triệu`, `k`, `nghìn`, `đồng`) nhưng vẫn chặn giá bịa mới và USD; `lodging_recommendations.py` cho phép nhắc lại tầm ngân sách khách nêu để gợi ý hạng sao phù hợp; `full_corpus_prompt.py` bổ sung ngoại lệ `goi_y_luu_tru` (giữ `.endswith(INSUFFICIENT_ANSWER)`); `web_gate.py` (`web_gate_open`) chặn mở cổng web khi đã có `trace.goi_y_luu_tru`.
- **Hạng `#3` (nén schema & khóa 4 lỗ rò `Prompt Cache`):** `khoang_cach` chuyển sang `Enum` `$defs/$ref`, `gan_diem`/`mua_nang`/`so_sanh_diem_den`/`goi_y_luu_tru` chuyển tham số điểm sang `str` + chuẩn hóa mờ tiếng Việt có/không dấu (`distances.chuan_ma`, `place_comparison.chuan_ma_diem`) cắt `9` tool từ `8.279t → 5.349t` (`-2.930t/lượt`, `-35,4%`); mở rộng `ROUTER_INSTRUCTIONS_GPT6` (`1.216t`, gắn `hue_router_gpt6_v1`), `LICH_V2_LOI_DAN_GPT6` (`1.084t`), `HO_SO_MUC_LOI_DAN_GPT6` (`1.098t`); `goi_viet_lai` tái sử dụng `turn_agent` với `tool_choice="none"` dưới `linh_hoat`; hợp nhất 4 biến thể `linh_hoat` về 1 khóa `hue_assistant_lh_v2*` (đẩy `NHIEU_Y_USER_HINT` xuống cuối `user_prompt`); giữ đủ mảng 9 tool (*Mask, Don't Remove*) ở `ngoai_7`, `bao_lu`, `khoang_cach_tinh_san`.
- **Kiểm chứng tự kiểm & kết phiên sạch:** tạo `test_nhip2_luutru_cache.py` và đồng bộ `test_refactor_characterization.py` + 6 tệp test liên quan; chạy `ruff check backend/` (`0` lỗi), `14` tệp pytest (`215 passed` in `35.07s`), `scripts/check_fast.sh` (`28 passed` in `16.07s`), commit `52fdc822` trên `p34-nhip2-luutru-cache` kèm `report_agent/2026-12-05/a_nhip2_luutru_cache.md`, xóa sạch `/tmp/hr_2a` (`git worktree list` còn `main`, `:80xx` trống, Qdrant `9.540` điểm, `$0,00 USD`). Chưa gộp `main` — chờ xong `2B`, `2C` và review chéo độc lập + đo cặp ở `2D`.

## 9. Phiên tối 05/12/2026 — Đóng trọn Nhịp 2 (`2B..2E` → `5b4fb25c`) & Nhịp 3 (`3A..3C` → `d06f157a`) (`$0,0048 USD`)
- **Nhịp 2 (`2A..2E` → `origin/main @ 5b4fb25c`, `$0,0048 USD`):**
  - `2B` (`p34-nhip2-citefix-harness @ c252b6d5`): Hạng `#5` (`SentenceStreamBuffer + CiteFix < 5ms`, gắn chốt `has_citation` tránh sửa oan lượt `0` nguồn), `#6` & `#8` (`lay_doan` UUID5 `client.retrieve` O(1), cache `SparseState.vocab_map`, mở `the_noi` cho `HOI_HEP` 1 ý, vá bug bộ nhớ `#62` ở `conversations.py`, `context_manifest.yaml` + `test_context_sync.py`, Haversine dự phòng `"ước tính theo tọa độ"`), `#7` (`ly_do_ngan` trường đầu + `cau_hoi_kem` + giữ neo quán ăn ở ngày không sửa + `parallel_tool_calls=True`).
  - `2C` (`p34-nhip2-config-fe-ci @ c81a9a69`): Hạng `#9` (gọt `settings.yaml` xuống `47 < 60` dòng qua `preset: v1` + `expand_preset`, sửa Eval `[11+]`, thêm `.github/workflows/ci_tier1.yml` & `handover_criteria.py` `TC5 PASS`), `#10` (bản đồ 1 ngón `TrangBanDo.jsx`, xoắn ốc `tachGhim`, `React.lazy` tách 7 trang con bỏ bão prefetch 4G).
  - `2D` & `2E`: reviewer độc lập `v_review_nhip2.md` bắt 2 lỗi test Giỏ 1 ở `2C` → vá `c81a9a69` → Vòng 2 `APPROVED`; gộp `--squash` `2A+2B+2C` vào `main`, `npm build` `6.39s`, `check_fast` `28 passed`, 7 bộ test Nhịp 2 `49 passed`, đo sống 4 ca SSE trên `:8023` (`$0,0048 USD`: ca lưu trú `500k–1tr` ra `5` thẻ `0` từ chối `0` web `0` `thay_chu`; so sánh lăng `TTFT 2.54s / 3.79s`; khẩn cấp `1.17s`), tắt sạch `:8023`, đẩy `5b4fb25c`. Chủ dự án chốt giữ nguyên `.github/workflows/ci_tier1.yml` chạy tự động khi push/PR.
- **Nhịp 3 (`3A..3C` → `origin/main @ d06f157a`, `$0,00 USD`):**
  - `3A` (`p35-nhip3-f2-sotay @ 26b5f705`): thêm `segno==1.6.6` (`uv add`, Python thuần 0 phụ thuộc); `F2` link chia sẻ nén stateless `#s=...` (`share_link.py`, `chiaSeLich.jsx`, `route.js`, `App.jsx`, `LichV2.jsx`, F5 giữ sạch `#/len-ke-hoach`), QR góc bìa `.pptx`/`.docx`, danh sách nguồn cuối `.docx`, mục *"Nơi ở gợi ý trong lịch"* (`0 USD`, không giá phòng) cuối `#/so-tay` & `.docx`.
  - `3B` (`p35-nhip3-f5-mua @ 39622ae4`): `F5` chip 1-chạm *"Đổi buổi này sang điểm có mái che"* qua `POST /api/lich/doi_mua` (`undo.py`, nối thẳng `Hoàn tác`, lọc `dung_thu`/`tam_dung` ngày đóng cửa như thứ Hai) + nối `LichV2.jsx`/`chat.jsx`/`App.jsx`.
  - `3C`: reviewer độc lập `v_review_nhip3.md` bắt 2 lỗi thật Giỏ 1 ở `3B` (regex mưa dính ngày nắng `0%` mưa; thiếu lọc ngày đóng cửa thứ Hai) → vá `39622ae4` → Vòng 2 `APPROVED`; gộp `--squash` vào `main`, `npm build` `680ms`, `ruff` 0 lỗi, `check_fast` `28 passed`, 5 bộ test Nhịp 3 `59 passed`, đẩy `d06f157a`.
- **Kết phiên sạch (`22:28 05/12/2026`):** `main @ d06f157a` đồng bộ `origin/main`, `0` worktree phụ, `/tmp/hr_*` trống, `:80xx` trống, Qdrant `:6335` (`9.540` điểm `green`), chi phí toàn phiên tối: **`$0,0048 USD`**. Sẵn sàng mở phiên mới chạy **`4A`**.
