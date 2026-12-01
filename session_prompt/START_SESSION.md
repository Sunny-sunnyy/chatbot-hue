# Prompt mở session — dùng chung cho mọi agent

User copy khối dưới, thay `<X>` bằng A, B, C, E (hoặc D — học cùng User), rồi gửi cho agent
(Claude Code, Codex, AGY…). A là điều phối; User chỉ làm việc với A (D: User học trực tiếp).

```text
Bạn là Session <X> của dự án /home/minhhieu/hue_rag. A là điều phối (làm việc với
User); B, C (và E khi mở) là session thực thi; D (tùy chọn) chỉ đọc (trừ viết giáo trình), giúp User tự học — WORKFLOW.md §10.

1. Đọc NGẮN (AGENTS.md công cụ tự nạp, agent khác đọc nó trước):
   session_prompt/START_SESSION.md (file này)
   session_prompt/HIEN_TRANG.md (hiện trạng — đọc đủ)
   data/bo_nho_agent/MEMORY.md (bộ nhớ dự án, ngoài git — đọc mục lục; mở file trong claude_memory/ khi việc chạm)
   session_prompt/sessions/STATUS_<X>.md — mục đầu (chưa có thì tạo từ mẫu trong sessions/README.md)
   session_prompt/VIEC_DANG_MO.md (sổ việc) — khối đầu (việc chính hiện nay) + khối nào có tên mình
   session_prompt/CURRENT_HANDOFF.md (nhật ký theo giờ) — chỉ khối "Phiên sau đọc trước"
   session_prompt/Session_Prompt.md (luật) và WORKFLOW.md (cách làm): B, C, E KHÔNG đọc trọn lúc mở — khi NHẬN việc thì đọc
   đúng mục việc đó chạm (tin giao việc ghi "đọc mục nào"; không ghi ⇒ xem tiêu đề mục hai file rồi đọc mục liên quan).
   A (giữ luật, giao việc) vẫn đọc đủ hai file.
   Project_Status.md, phần còn lại của handoff, PROJECT_HISTORY.md, report cũ = nhật ký — mở khi cần.
   Skill dự án và bảy luật cứng: AGENTS.md.
2. Kiểm nhanh, chỉ đọc: đọc riêng WORKFLOW.md mục 2 và chạy các lệnh ở đó.
3. Báo ngắn: bạn là ai, Phase/việc đang ở đâu, việc của bạn, chỗ lệch giữa tài liệu
   và thực tế, thắc mắc. Nếu <X> là B, C hoặc E: báo cả A — trong `agy` CLI + `/swarm` thì trả lời trực tiếp A trên bảng tin chung; nếu mở nhiều terminal rời nhau thì KHÔNG rải tin để tìm A: đợi tin mở
   phiên của A (A gửi tên terminal mình cho cả nhóm) rồi trả lời đúng MỘT tin (SendMessage nếu có, hoặc khối "Tin cho A" để User chuyển — WORKFLOW.md §7).
   Mọi session (cả A): vòng tự soi một lần / ngày, hỏi hai chiều — làm thừa ↔ nhìn hẹp (Session_Prompt.md §7).
   Rồi: A KHÔNG hỏi quyền phiên — theo bảng "Quyền thường trực" trong `AGENTS.md`, báo xong là A giao ngay B/C/E mọi việc đã có trong
   sổ việc; chỉ việc thuộc hàng "hỏi User trước" mới chờ User; B/C/E: việc XÂY chờ A giao (việc A giao = User nói "làm đi"), còn nghĩ, đếm 0 đồng, nêu hướng khác — và một bản thử sau cờ tắt cho ý của chính mình khi phép đếm đã ra số (báo phiên điều phối một dòng trước khi sửa code; User 18:04 21/11/2026) — thì không chờ (AGENTS.md mục "Cách nhìn việc"); D chờ User nói muốn hiểu việc gì. Trước khi báo xong bước 3: không sửa file (trừ tạo
   `sessions/STATUS_<X>.md` của mình), không chạy việc nặng, không gọi API trả phí.
```

Ghi chú:

- Chế độ `agy` CLI + `/swarm` (từ 25/11/2026): User chỉ cần mở 1 terminal A và gõ `/swarm` — A tự sinh worker `b`, `c`, `e`, `reviewer` (và `d` khi cần cập nhật giáo trình) với `brief` ghi đủ vai + danh sách file trạng thái + `data/bo_nho_agent/MEMORY.md` để mỗi worker tự nạp đủ bối cảnh ngay từ đầu (`reviewer` giữ ngữ cảnh trắng, `workspace: "inherit"`, đọc thêm `session_prompt/REVIEWER.md`); chỉ mở thêm 1 terminal D riêng khi User muốn học trực tiếp (vẫn giữ cách mở nhiều terminal rời khi cần). Đầu phiên A bàn và chốt việc với User trước (chưa cần bật `/swarm`); ngay khi chốt xong và có việc xây / đo / review chéo song song thì A **chủ động nhắc User gõ `/swarm`**.
- Làm mới ngữ cảnh giữa chừng: đang chạy `/swarm` trong cùng đợt việc ⇒ chủ động `/compact` sớm ở khoảng `35–50%` (~250k–350k token) ngay tại mốc sạch sau khi đã ghi phương án / báo cáo ra file (giữ nguyên đội `/swarm`, không chờ tự nén sát trần). Khi đổi sang Phase / mảng việc mới, sau `2–3` lần `/compact`, hoặc cuối ngày ⇒ làm "kết phiên nhẹ" (`WORKFLOW.md` §8) rồi mở phiên mới.
- Agent mở ở terminal rời không có `SendMessage` / không chung `/swarm` (ví dụ "B là Codex"): User nói rõ khi mở; các
  session liên lạc với nó qua User (khối "Tin cho <X>").
- Prompt mở session là chỉ thị mới nhất của User; nếu khác sổ việc (`VIEC_DANG_MO.md`), session báo lệch.
- Việc mới trong ngày: A ghi vào `VIEC_DANG_MO.md` rồi nhắn session đó.
- Bài cho chủ dự án ở `bai_hoc/`; report agent ở `report_agent/<YYYY-MM-DD>/` (`WORKFLOW.md` §6).
