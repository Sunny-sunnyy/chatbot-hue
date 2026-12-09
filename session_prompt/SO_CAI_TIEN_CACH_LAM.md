# Sổ cải tiến cách làm — harness của các session

Cập nhật lần cuối: `20:51 09/12/2026` (A — vòng kết phiên cuối ngày `09/12` sau Bộ Thực nghiệm Chương 4, đối chiếu Codex/Opus 5.5 & Gói vá PA2 `4135afe`: `0` luật chữ mới; đã lưu trữ khối `29/11` `15:23` sang `archive/` giữ tổng byte giảm, ghi `3` bẫy lần đầu).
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

## VÒNG CẢI TIẾN 09/12/2026 (`20:51`, kết phiên sau Thực nghiệm Ch.4, Codex/Opus 5.5 & Gói vá PA2 `4135afe`, `0 USD`)

- **Bốn con số ngày `09/12/2026` (nguồn: `TONG_HOP.md`, `reviewer_chuong4_audit.md`, `DOI_CHIEU_CODEX_VA_OPUS_55.md`, `reviewer_goi_va_pa2_audit.md`):**
  - Báo "xong" bị lật lại trên `main`: **`0`** trên nhánh PA2 (`4135afe` qua `reviewer APPROVED 0 Giỏ 1`); đối chiếu 2 hãng trên bản đóng băng `a27e1087` bổ sung rõ phương pháp luận Ch.4 (`T_total`, `M=14` phân rã, chi phí 2 cơ sở) và lộ `B01–B07` đã được vá đo lại trong PA2.
  - User phải nhắc lại: **`1`** — Hiếu nhắc tách rõ việc Báo cáo ĐATN & Slide cho Session B (không để A ôm sang phần viết báo cáo).
  - User phải tự gợi hướng: **`1`** — giao quyền linh hoạt cho A tự phân bổ model worker `/swarm` theo vai trò & hạn mức quota (`hydrogen-high` / `neon-high`).
  - User nhắc test quá đà / chi tiêu dư: **`0`** (Ch.4 `$0,494103` + PA2 `$0,158478` = `$0,652581 USD`, đối soát 100%).
- **Đối chiếu hai chiều (`0` luật chữ mới; dời khối `29/11 15:23` sang `archive/` + gọt `MEMORY.md < 12 KB`):**
  - *Làm thừa:* gán tạm worker sang model bên thứ 3 dính cửa sổ hạn mức 5 giờ (`429`); nhầm endpoint `/api/anh/nhan-dien` và dùng regex bắt `usd` trên `anh_metrics` dính ký hiệu khoa học `6.17e-05` trước khi tự kiểm và đổi sang `json.loads`.
  - *Nhìn hẹp:* để `B06a` thử 4 biến thể chặt nhưng không đạt đồng thời sàn `Known >= 21/24` và `Unknown >= 10/12` — hướng căn cơ hơn là tầng vector ảnh cục bộ `CLIP`/`SigLIP` `0 USD` (đã ghi ý `#106` ở `Y_CHUA_THU.md`).
- **3 bẫy mới ghi nhận (lần đầu, chưa biến thành luật chữ):**
  1. *Hạn mức model theo hãng trong `/swarm`:* tránh ép worker sang model bên thứ 3 đang chạm cửa sổ 5 giờ (`429`); phân bổ linh hoạt `hydrogen-high` / `neon-high` theo vai trò (`reviewer` giữ `neon-high`).
  2. *Đối soát log JSON (`anh_metrics`, `chat_metrics`):* luôn parse bằng `json.loads` thay vì regex số thực (regex dễ đọc nhầm ký hiệu khoa học như `6.17e-05` thành `6.17`).
  3. *Đo A/A & kiểm endpoint thật:* luôn restart sạch server tạm trước từng trial A/A để tránh RAM `AnswerCache` làm đẹp giả độ ổn định; đọc đúng route/schema (`POST /api/anh/ung_vien` nhận raw bytes, `POST /api/lich/doi_mua` chỉ nhận `{"ngay": int}`) trước khi chạy script kiểm chứng.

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
*(Các vòng `29/11 15:23` và `28/11` đã dời sang `session_prompt/archive/SO_CAI_TIEN_LICH_SU_2026-11-28.md` lúc `20:51 09/12/2026`.)*
