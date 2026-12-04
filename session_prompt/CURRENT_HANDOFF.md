# Bàn giao hiện tại — hue_rag (`10:58 04/12/2026`, Hoàn tất Gói Vá A1 + A2 lên `main @ 9121154e`)

## Phiên sau đọc trước (bắt buộc)
1. Đọc theo thứ tự `session_prompt/START_SESSION.md` → `HIEN_TRANG.md`, `VIEC_DANG_MO.md`, `data/bo_nho_agent/MEMORY.md`, `session_prompt/sessions/STATUS_A.md`.
2. **Mốc code hiện tại:** `main @ 9121154e` đã tích hợp trọn vẹn **Gói Vá A1 + A2** (`3 P0 · 25/26 P1 · tối ưu P2` + 3 minor Giỏ 3), kiểm chéo độc lập bởi `reviewer` ngữ cảnh trắng (`APPROVED`) và kiểm thử thực chiến bởi `live-tester` (`$0,0216 USD` OpenAI).
3. **Bước kế tiếp ngay:** giao worker `d` thực hiện **Gói Vá A3** cập nhật 1 lượt `bai_hoc/giao_trinh/` & `guides/RUNBOOK_BAN_GIAO.md` (`M-P1-26`) → đóng băng `tag` Git → chấm Bộ B niêm phong (`<= $1,00 USD`) + chạy bù 1 lượt sửa lịch mức 1 → kiểm Docker `02_*` → AWS `01 → 05`.

## 1. Tóm tắt Gói Vá A1 + A2 (`09:36 → 10:58 04/12/2026`)
- **Đội hình `/swarm`:** `fe-map`, `be-rag`, `sec-deploy` (`workspace: "share"`, 68 file không chồng lấn), `reviewer` ngữ cảnh trắng (`workspace: "inherit"`, soi cả bản ghép thử lẫn delta), `live-tester` (`workspace: "inherit"`), `monitor`.
- **Đã đóng toàn bộ `3 P0`:**
  1. `M-P0-01` (`co.css`): nâng specificity `.bd-khung` thắng `leaflet.css`, popup Dark Mode đạt tương phản `15,22:1`.
  2. `M-P0-02` (`HoiBangAnh.jsx:11`): đổi ảnh mẫu #1 sang Ngọ Môn (`dau_trang_ngo_mon_nho.jpg`), nhãn `"Ngọ Môn – Kinh thành Huế"` (`kinh_thanh`), câu hỏi mở trung tính — `2/2` lần VLM khớp `kinh_thanh`.
  3. `M-P0-03` (`hue-rag-deploy-policy.json`, `HUONG_DAN_AGENT_DEPLOY.md`): thêm `ssm:SendCommand` / `GetCommandInvocation` / `ListCommandInvocations` theo tag `Project=hue-rag`, đồng bộ marker `/var/log/hue-may-chu-san-sang`.
- **Đã đóng `25/26 P1` & cụm `P2` + giữ `M-P2-01`:** `166/176` chỗ ở (`40/40` homestay) và giờ mở cửa 14 quán cà phê mới đúng trên `#/ban-do`; Split-View `.lkh-cot-trai` & `.reading-paper` chuẩn; Booking regex 9 resort; `_PHU_DINH_PHONG` (`M-P1-07` `3/3` SSE PASS); Tầng 2 cặp đôi / `thieu_ngay` / `la_dat_luu_tru` / lọc vàng-xổ số ở Huế / homestay Thuận An / `schedule_edit` / `POST /api/chat` `sua_lich_v2`; F5 `#/so-tay` cache `0 USD`, lock `profiles.py` + bỏ trừ `weight=8`, `EXPORT_SEMAPHORE(2)` timeout `10s`, allowlist `withSafeAnswerLinks`, `HUE_MO_SO_TAY_HO_SO=1` (`M-P1-24`), giữ `attributionControl: false` (`M-P2-01`), đếm đủ 5 nguồn OpenAI trong `dem_chat_metrics.py`, chip đổi ngân sách `0 USD` (`159,8 ms`).
- **Tổng chi phí OpenAI Gói Vá A1 + A2:** **`$0,0216 USD`** (`$0,0144` đợt 1 + `$0,0072` đợt 2).
