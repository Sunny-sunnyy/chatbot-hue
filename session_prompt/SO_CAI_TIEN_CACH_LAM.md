# Sổ cải tiến cách làm — harness của các session

Cập nhật lần cuối: `22:18 29/11/2026` (A — vòng kết phiên khuya 29/11 sau Deploy `01 → 05`, chấm Bộ A & soát 6.2 Sol: `0` luật chữ mới; ghi nhận `2` bài học + bẫy thực tế).
Lịch sử đầy đủ trước 28/11 (W1–W68, S1–S130b, các vòng 25/10–25/11): `session_prompt/archive/SO_CAI_TIEN_LICH_SU_2026-11-28.md`.

**Kỷ luật vận hành từ tối 23/11/2026 (chủ dự án chọn để nhóm tự giữ):**
- Vòng cải tiến chỉ **GỠ / GỌT** hoặc ghi bẫy; thêm câu luật chữ mới phải đợi **lần lặp thứ 3** (trừ rào máy cho hậu quả không đảo được: lộ / mất dữ liệu / khoá tài khoản).
- Thước theo dõi: báo "xong" bị lật lại · User phải nhắc lại · User phải tự gợi hướng · User nhắc test quá đà · con số sản phẩm (`HIEN_TRANG.md` §2).

## Các thay đổi / rào đang giữ hiệu lực (tóm tắt)

| Nhóm | Mục đang giữ | Ở đâu | Ghi chú / xem lại |
|---|---|---|---|
| Cốt lõi quy trình | `W1`, `W3`, `W11`, `W13`, `W32`, `W38` | `improve-workflow`, `run-experiment`, `WORKFLOW.md`, `risk-gated-agent-review` | Tiêu chí ghi trước, không tự kiểm, ca dò khác cách, chỉ gỡ/gọt trước khi thêm |
| Git & `main` sạch | `W16`, kỷ luật 26/11 + 28/11 | `.githooks/pre-commit`, `WORKFLOW.md` §9.6 | Chặn secret/`data/`/`*sealed*`; nhánh riêng tự do, vào `main` bắt buộc `git merge --squash` theo mốc (1–2 commit/đợt) |
| An toàn & bí mật | `W5`, `W12`, `W26`, `W27`, `W34` | `.githooks/pre-commit`, `scripts/grep_kb.sh`, `AGENTS.md` | Không `data/`/`*sealed*`/tên dự án khác; `git grep -- ':!knowledge-base-hue'`; cấm `agy` CLI |
| Thời gian & máy | `W30`, `W31`, `W37`, `pkill -f` | `.githooks/pre-commit`, `AGENTS.md` | Giờ trong file luôn lấy từ `date`; 1 việc nặng/lúc; tắt server bằng `pkill -f "[u]vicorn ..."` |
| Đọc hiểu & số liệu | `W6`, `W14`, `W18`, `W21`, `W28`, `W36`, `W40`, `W65–W67` | `AGENTS.md`, `WORKFLOW.md`, `propose-options` | Nhắc lại cách hiểu trước khi xây; probe thật trước khi khẳng định; nhãn `[máy kiểm]`/`[chưa kiểm]` |
| Gọn hồ sơ | `I7`, `I9`, đợt gọt 23/11, 28/11 & 29/11 | `session_prompt/archive/`, `HIEN_TRANG.md` | Dời nhật ký/sự cố cũ sang `archive/`, giữ `HIEN_TRANG.md < 24 KB` để mở phiên nhanh |

## VÒNG CẢI TIẾN 29/11/2026 (Lượt khuya `22:18` — sau Deploy `01 → 05`, Bộ A & soát 6.2 Sol, `0 USD`)

- **Bốn con số lượt khuya (`20:50 → 22:18`, nguồn: `v_review_deploy_01_05_va_bo_kin.md`, `KET_QUA_CHAM_BO_A.md`, `KET_QUA_6_2_SOL_SOAT_DEPLOY_01_05.md`):**
  - Báo "xong" bị lật lại trên `main`: **`1` đợt cần vá trước `apply` thật** — dù `deploy/` `01 → 05` (`85866b19`) qua đủ `terraform validate` và review cùng hãng `READY 0/0/0`, vòng soát **GPT 6.2 Sol** chỉ ra `P0-3` dấu nháy đơn `'` tại `03/main.tf:105` sẽ bị EC2 API từ chối khi `apply`, kèm `P0-1/P0-2/P0-4/P0-5` và `4` lệnh `<placeholder>` gãy `bash -n` trong guide. Bộ A mù (`35` ca) đạt `30 PASS / 4 PARTIAL / 0 FAIL / 1 HARD_FAIL` (`A-12`: bắt thêm `2` dòng thiếu `trace.emergency_by is None` ở `assistant.py:2090,2578`).
  - User phải nhắc lại / báo khó hiểu: **`1`** — Hiếu trả lời *"tôi không hiểu câu này"* khi câu hỏi về `P0-5` nhồi thuật ngữ (`basic_auth` Caddy, `Cache-Control: private`, `sslip.io`).
  - User phải tự gợi hướng: **`2`** — (1) nhắc nghiên cứu thêm DevOps/MLOps/AIOps mốc `29/11/2026` cho tài liệu deploy; (2) nhắc gửi 6.2 Sol soát luôn bộ `deploy/` `01 → 05` trước khi chạy thật.
  - User nhắc test quá đà / chi tiêu dư: **`0`** (đợt deploy `0 USD`; chạy Bộ A thật tốn `$0,037017` OpenAI+Serper).
- **Đối chiếu hai chiều (`0` luật chữ mới):**
  - *Làm thừa:* dồn thuật ngữ kỹ thuật (`basic_auth`, `Cache-Control`) vào câu hỏi quyết định của User — phần kỹ thuật tự giữ bên trong, chỉ hỏi User hệ quả đời thường ("đặt 1 mật khẩu cửa vào hay mở link cho ai cũng vào được").
  - *Nhìn hẹp:* kiểm `bash -n` trên file `.sh` mà quên chạy `bash -n` trên từng khối lệnh mẫu trong các file `guide/*.md`; không kiểm quy tắc ký tự EC2 API (`IpRange.Description`) ngoài `terraform validate`.
- **Bẫy mới ghi nhận (lần đầu):**
  1. Câu hỏi gửi User không nhồi tên công nghệ/chỉ thị cấu hình (`basic_auth`, `Cache-Control`, tên biến) — chỉ nói hệ quả bằng ví dụ đời thường.
  2. Mỗi khối lệnh copy-paste trong guide deploy phải chạy được độc lập (không để `<placeholder>` trần gây lỗi `syntax error` nếu người dùng dán nguyên khối) và đối chiếu quy tắc API thật của AWS (như EC2 `IpRange.Description` cấm dấu nháy đơn `'`, `keepalive` proxy < timeout Uvicorn).

## VÒNG CẢI TIẾN 29/11/2026 (Lượt tối — kết phiên sau Đợt 9 & vá 6.2 Sol, `0 USD`)

- **Bốn con số lượt chiều–tối 29/11 (`15:23 → 20:41`, nguồn: `KIEM_DINH_*.md`, `KET_QUA_6_2_SOL_SAU_DOT9.md`, board `/swarm` #1–#62):**
  - Báo "xong" bị lật lại trên `main`: **`1`** — lỗi `P0` bấm chip ngày `LapLichTuDoCard` (`chat.jsx:652-660`) ghi đè lịch 2 ngày đang mở trước bước `"Xếp lịch"` (được **GPT 6.2 Sol** phát hiện qua Playwright; đã vá ở `73a69e14` và tái kiểm đạt `5/5`). Ngoài ra ở tầng nhánh, `@verifier` chặn kịp `1 major` `PerLoopSemaphore` cấp module & `2 major` giáo trình trước khi gộp `main`.
  - User phải nhắc lại: **`0`**.
  - User phải tự gợi hướng: **`2`** — (1) đề xuất clone/đọc `NousResearch/hermes-agent` (`0 USD`, đem lại 2 lớp gia cố SSRF/delimiter thực tế); (2) hỏi mở rộng lựa chọn công nghệ AWS (gồm `Amazon S3 Vectors`) thay vì giữ bó hẹp bộ `deploy/` cũ.
  - User nhắc test quá đà / chi tiêu dư: **`0`** (phần Đợt 9 + vá 6.2 Sol chỉ tốn `$0,003899` ghi sổ script + vài lượt Playwright `<= $0,05 USD`; tự bỏ đúng `Alias` và `I1/I2` ở cổng `0 USD`).
- **Đối chiếu hai chiều (làm thừa ↔ nhìn hẹp):**
  - *Làm thừa:* không đáng kể (các worker sửa nhanh theo review; không chạy live bừa).
  - *Nhìn hẹp:* (1) Cổng Nhịp 2b chỉ kiểm thao tác bấm chip khi *chưa có lịch cũ* và chỉ kiểm trạng thái *đã có lịch cũ* qua gõ chữ `3 ngày`, bỏ sót tổ hợp *bấm chip khi đã có lịch cũ*; (2) `ops/preflight.py` dùng `bang_anh.get("diem")` thay vì `"anh"` mà bộ test chỉ kiểm ca đạt giả lập nên để lọt qua review; (3) `anh._SEM_ANH` / `xuat._SEM_PPTX` khởi tạo `asyncio.Semaphore` cấp module nên test monkeypatch từng hàm không phát hiện lỗi qua 2 vòng `asyncio.run(...)`; (4) chưa chủ động đề xuất nghiên cứu `hermes-agent` và chưa sớm trình bày so sánh công nghệ AWS (nhất là `Amazon S3 Vectors`) khi bàn bước `deploy/`.
- **Gỡ / gọt trước khi thêm (`0` luật chữ mới):**
  - Dời các gạch nhật ký `25–29/11` từ `data/bo_nho_agent/MEMORY.md` sang `claude_memory/lich_su_memory_25_29_11_2026.md` → giảm `MEMORY.md` từ **`23.760` B → `11.576` B** (`-12.184` B, tránh sát ngưỡng cắt `24.000` B).
- **3 bẫy mới ghi nhận (lần đầu, chưa biến thành luật chữ):**
  1. *Nhiều đường thao tác UI cùng mục đích:* khi cùng một thẻ có cả nút/chip lẫn gõ chữ (`LapLichTuDoCard`), phải kiểm cả hai đường trên đúng trạng thái biên có lịch cũ.
  2. *Checker đọc manifest/JSON (`ops.preflight`):* mọi hàm kiểm cấu trúc file trong `backend/` phải có ít nhất 1 unit test dùng đúng cấu trúc khoá của file JSON thật và 1 ca âm thiếu file bên trong.
  3. *Đồng bộ async theo event loop:* trong API FastAPI/pytest, không tạo `asyncio.Semaphore` / `asyncio.Lock` làm biến module — luôn quản lý qua `WeakKeyDictionary[AbstractEventLoop, ...]` (`backend/api/concurrency.py`).
- **Kích thước file bắt đọc lúc mở phiên (`wc -c` cuối ngày `29/11`, tổng `59.347` B; mọi file `< 20.000` B):**
  - `AGENTS.md`: `13.115` B · `START_SESSION.md`: `4.818` B · `HIEN_TRANG.md`: `19.377` B · `VIEC_DANG_MO.md`: `4.822` B · `CURRENT_HANDOFF.md`: `2.418` B · `STATUS_A.md`: `3.221` B · `MEMORY.md`: `11.576` B.

## VÒNG CẢI TIẾN 29/11/2026 — chạy 15:23 29/11/2026 (`0 USD`, sau trọn Đợt 8)

- **Bốn con số ngày 29/11 (nguồn: board `/swarm` #1–#98, `report_agent/2026-11-29/`, hội thoại 29/11):**
  - Báo "xong" bị lật lại trên `main`: **`0`** (nhờ review chéo chặt: bắt kịp `B1 + M1–M6` ở giáo trình Đợt 7, `[M1]/[M2]` ở code Đợt 8, và `[B1–B3, M1–M5]` ở giáo trình Đợt 8 *trước* khi `--squash` lên `main`; tuy nhiên ở tầng nhánh, bản giao lần đầu phải sửa lại `2` lượt mới đạt `ready`).
  - User phải nhắc lại: **`0`**.
  - User phải tự gợi hướng: **`2`** — (1) góc nhìn UX bỏ hẳn chữ `"chưa kiểm"` khỏi giao diện sang `"Tham khảo thêm từ web"` giữ link web; (2) nhắc chạy vòng tự cải tiến cách làm trước khi kết phiên (~14:26, đồng thời nhắc nhóm đã chạy ~5 tiếng liên tục).
  - User nhắc test quá đà / chi tiêu dư: **`0`** (tổng Đợt 8 hợp lệ `$1,456176` trong dự toán `$1,04–$1,46` và `~$1,492` nếu tính cả `~$0,036` lỗi harness ban đầu).
  - Sản phẩm: `72 → 75 MỞ / 9 TẮT` (`a766a188`), giáo trình Đợt 7 (`bffc76e0`) & Đợt 8 (`c82f5b1c`) đồng bộ, Qdrant `9.540` điểm, `2,498` + `5` ca test (`112/116` file) xanh `0` lỗi.
- **Đối chiếu hai chiều (làm thừa ↔ nhìn hẹp):**
  - *Làm thừa:* (1) mất `~$0,036` do chạy live trước khi kiểm `--dry-run` `CallLog` / chữ ký generator ở harness `8.2/8.3`; (2) sửa prompt `LUAT_THIEU_DU_KIEN_CU_THE` khi xử lý `K19/K20` mà không chạy phép đếm `0 USD` `so_y(query)` trên `41 câu khó` trước, làm `case 160` trượt lại ở `341d7dd9` và kéo dài Mũi `8.4` qua 4 vòng kiểm; (3) worker lỡ gõ `@tên_worker` trong báo cáo gửi `@coordinator`, đánh thức nhầm đồng đội; (4) `@docs` nhớ nhầm số liệu/code khi cập nhật `31` file giáo trình một lượt nên phát sinh 3 vòng review.
  - *Nhìn hẹp:* (1) bật công tắc mặc định ở `settings.yaml` mà chỉ chạy danh sách file test chạm thay vì quét toàn bộ file đọc `load_settings`/`create_app` trên Qdrant `:6335`, làm sót `[M1]` (4 test cũ) và `[M2]` (tương tác `nho_cau_tra_loi`); (2) nhìn hệ thống thuần kỹ thuật nên chưa nhận ra nhãn `"Từ web (chưa kiểm)"` tạo cảm giác thiếu tin cậy cho người dùng cuối cho tới khi Hiếu chỉ ra (nảy sinh nhu cầu cho GPT 6.2 Sol trải nghiệm Playwright UX ở Đợt 9).
- **Thay đổi quy trình:** **`0` luật chữ tự thêm mới** (giữ kỷ luật tối đa, chỉ ghi bẫy bên dưới).
- **Bẫy mới ghi nhận (29/11/2026):**
  1. *Bật công tắc mặc định ở `settings.yaml` cuối đợt:* luôn chạy toàn bộ các file test có gọi `load_settings` / `create_app` / Qdrant `:6335` (chế độ `OPENAI_API_KEY=""`, `0 USD`) trước khi báo `ready` — bắt được cả regression ở test cũ (`[M1]`) lẫn lỗi tương tác tính năng bật mặc định khác (`[M2]`).
  2. *Sửa prompt câu đơn để cứu câu nhiều ý (`Mũi 8.4`):* luôn chạy phép đếm `0 USD` trên `Golden 176 + 41 câu khó` trước khi đụng hằng prompt câu đơn; `so_y` phải giữ rạch ròi theo công tắc.
  3. *Viết lại 31 file giáo trình một lượt dễ nhớ nhầm số (`[B1–B3]`):* ép đối chiếu từng số trực tiếp từ `KET_QUA_MUI*.md` + code `main` (với `docs` lẫn `verifier`) là rào sống còn giữ trung thực tài liệu.
  4. *Gõ `@mention` trong báo cáo `/swarm`:* không gõ `@` trước tên worker khác trong nội dung báo gửi `@coordinator` để tránh đánh thức sớm ngoài lượt.
- **Kích thước file mở phiên (`wc -c` đo lại sau Wave 4C ở bước chốt sổ):** mọi file bắt đọc (`AGENTS.md`, `START_SESSION.md`, `HIEN_TRANG.md`, `VIEC_DANG_MO.md`, `CURRENT_HANDOFF.md`, `SO_CAI_TIEN_CACH_LAM.md`, `MEMORY.md`) đều giữ **`< 24.000` byte**.

## Tóm tắt vòng liền trước (28/11/2026)
- Chạy `12:35 28/11/2026`: `0` luật chữ mới; cụ thể hoá `WORKFLOW.md` §9.6 (`git merge --squash` lên `main`); gọt `HIEN_TRANG.md` (`156 KB → 21,5 KB`) & `SO_CAI_TIEN_CACH_LAM.md` (`198 KB → 7,0 KB`); ghi bẫy đường dẫn text thuần `/home/minhhieu/hue_rag/...`.
