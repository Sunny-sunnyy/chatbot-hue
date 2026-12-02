import { Suspense, lazy, useEffect, useMemo, useRef, useState } from "react";
import { displayNumbers, renderAnswerHtml, renderWebHtml } from "./markdown.js";
import { streamAnswer } from "./stream.js";
import { useHoiBangAnh } from "./HoiBangAnh.jsx";  // Phase 10: hỏi bằng ảnh (gợi ý có xác nhận) — chỉ hiện khi server bật cờ `anh.bat`
// Bản đồ lịch trình (plan 2026-11-08): chunk riêng — chỉ tải khi lịch có ≥ 1 toạ độ hợp lệ (server chỉ gửi `toa_do` khi cờ `ban_do_lich` bật)
const BanDoLich = lazy(() => import("./BanDoLich.jsx"));
import { toaDoHopLe } from "./toaDo.js";
import { SourceLine } from "./SourceLine.jsx";
import { ChoSong } from "./song/Song.jsx";
import { trangTriTraLoi } from "./song/nhin.js";
import { anhTraLoi } from "./anhTraLoi.js";
import { phangCoSo, theKhachSan } from "./theKhachSan.js";
import { baiHref } from "./route.js";
import "./tl.css";
import { GOI_Y } from "./chung.jsx";
import { moDauWeb } from "./moDauWeb.js";
import { linkPhongHopLe, LichV2, LuuLich, MAP_PREFIX, NutDoi, vanBanLich } from "./LichV2.jsx";

// Trợ lý Huế: một cuộc trò chuyện dùng chung cho khung nổi và trang `#/tro-ly` (cổng D8). Server giữ lịch sử (cookie HttpOnly `conversation_id`)
// — trang chỉ vẽ lại các lượt đã hỏi, không gửi lại lịch sử (plan B3 D1). State nằm ở `useChat` (gọi một lần ở App) ⇒ chuyển trang không ngắt lượt.

const STATUS_TEXT = {
  routing: "Đang hiểu câu hỏi…",  // Phase 9 B1: lần gọi định tuyến
  searching: "Đang tìm trong tư liệu về Huế…",
  searched: "Đã tìm trong tư liệu, đang chuẩn bị câu trả lời…",
  generating: "Đang viết câu trả lời…",
  lich_trinh: "Đang xếp lịch…",  // Phase 9 B5 D14: code đang xếp lịch
  tra_web: "Tư liệu chưa có — đang tra web…",  // Phase 9 B6 D6: cổng web mở sau câu từ chối của kho
  thoi_tiet: "Đang xem dự báo thời tiết…",  // Phase 9 B5b: công cụ thời tiết đang chạy
  khoang_cach: "Đang tra khoảng cách…",  // Đợt 6 (6.4a): trạng thái từng công cụ
  gan_diem: "Đang tìm điểm gần đây…",
  so_sanh_diem_den: "Đang so sánh điểm đến…",
  goi_y_mua_nang: "Đang xem gợi ý mưa/nắng…",
  tinh_ve: "Đang tính vé tham quan…",
  goi_y_luu_tru: "Đang tìm gợi ý chỗ ở…",
  ngay_lich: "Đang xem lịch âm – dương…",
  liet_ke_bai: "Đang xem danh sách bài viết…",
  sua_lich: "Đang hiểu yêu cầu sửa lịch…",  // sửa lịch bản 2: cuộc có lịch ⇒ một lần hiểu ý trước khi trả lời
};
const WEB_LINK = /^https?:\/\//;  // B6: link nguồn web do server dựng từ sổ — trình duyệt kiểm lại gốc trước khi vẽ
// B5 D14 (c): nhãn cố định của từng bước code đã làm (sự kiện `status` stage `lich_trinh`); tên điểm + lý do lấy từ dữ liệu sự kiện, không chữ model.
const LICH_BUOC = {
  xep_xong: d => `Đã xếp lịch (${d.n_diem} điểm)`,
  kiem_luat_ok: () => "Đã kiểm luật xếp ✓",
  kiem_luat_loi: d => `Kiểm luật xếp: ${d.n_loi} lỗi`,
  bo_diem: d => d.ly_do,
  lay_nguon: d => `Đã lấy tài liệu cho từng điểm (${d.n_doan} đoạn mới)`,
};
const PENDING = new Set(Object.keys(STATUS_TEXT));
// User 15/11: trong lúc chờ chỉ hiện MỘT dòng — bước đang chạy (sự kiện `status` thật của server); có chữ trả lời ⇒ dòng biến mất, không để lại
// danh sách "Các bước". Đổi thành false ⇒ lúc chờ chỉ còn ba chấm "đang gõ" (nhãn trạng thái vẫn có cho trình đọc màn hình).
const HIEN_BUOC_LUC_CHO = true;
const NEW_CONVERSATION_ERROR = "Chưa bắt đầu được cuộc trò chuyện mới. Vui lòng thử lại.";
// B142: câu ngoài phạm vi kèm 3 câu gợi ý cố định (đã kiểm có trong kho bằng `scripts/grep_kb.sh`) — bấm là hỏi luôn.
const OUT_OF_SCOPE_SUGGESTIONS = ["Vào Đại Nội nên mặc thế nào?", "Lễ hội Điện Huệ Nam diễn ra khi nào?", "Nhã nhạc cung đình diễn lúc nào?"];
const MAX_QUERY = 500;  // khớp `ChatRequest.query` max_length (server: quá ⇒ 422 "Yêu cầu không hợp lệ")
const DEM_KY_TU_TU = 450;  // từ đây hiện bộ đếm ký tự
// Việc nhỏ (5) 08/11: dưới câu từ chối của kho — gợi ý cách hỏi cố định do code viết (không gọi model). Mục cuối là link sang Khám phá.
const REFUSAL_TIPS = ["Gõ đúng tên nơi, món hay lễ hội bạn muốn hỏi (tên riêng giúp tìm đúng tài liệu).",
                      "Câu có nhiều ý thì tách thành từng câu ngắn, mỗi câu một ý."];

function reducedMotion() {
  return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
}

// Một lượt: { key, question, phase (routing / searching / searched / generating / done / error), text, sources (null = chưa có sự kiện
// `sources`; [] = không nguồn), numbers (thứ tự nguồn ở dòng Nguồn), nSources, notice, outcome (từ `done`), error, … }.
function newTurn(key, question, truong, summary, bieuMau, hienThi = null) {
  // lượt thường bắt đầu ở "đang hiểu câu hỏi" (định tuyến — B1); lượt biểu mẫu không định tuyến ⇒ "đang xếp lịch"
  return { key, question, phase: bieuMau ? "lich_trinh" : "routing", text: "", sources: null, numbers: null, nSources: null, notice: "", outcome: null,
           error: "", clarify: null, lapLichNhap: null, truong, summary, bieuMau, hienThi, progress: [], lich: null, luuTru: null, web: null, tuChoiKho: false, buoc: [] };
}

// Dòng ghi chú do server viết là chữ thường; riêng cụm "trang Lên kế hoạch" (cờ `len_lich_dan_trang`, `backend/llm/len_lich.py` `TEN_TRANG`) thành link
// trong ứng dụng. Không có cụm đó ⇒ trả nguyên chuỗi như trước.
const TEN_TRANG_LKH = "trang Lên kế hoạch";
function ghiChuCoLink(chu) {
  const i = chu.indexOf(TEN_TRANG_LKH);
  if (i < 0) return chu;
  return <>{chu.slice(0, i)}<a href="#/len-ke-hoach">{TEN_TRANG_LKH}</a>{chu.slice(i + TEN_TRANG_LKH.length)}</>;
}

export function useChat({ onNew } = {}) {
  const [turns, setTurns] = useState([]);
  const [draft, setDraft] = useState("");
  const [resetError, setResetError] = useState("");
  // Chờ người dùng gửi lượt ĐẦU TIÊN mới đặt lại phiên ở server (mở tab 2 xem trang khác hoặc F5 không xoá phiên tab 1 dùng chung cookie).
  const [resetting, setResetting] = useState(false);
  const needsResetRef = useRef(true);
  const keyRef = useRef(0);
  const bufferRef = useRef("");
  const lastSeqRef = useRef(0);
  const frameRef = useRef(0);
  const abortRef = useRef(null);
  const stoppedRef = useRef(null);  // controller của lượt người dùng bấm "Dừng" (phân biệt với huỷ khi rời trang)
  const pending = turns.length > 0 && PENDING.has(turns[turns.length - 1].phase);

  // Rời trang / đóng tab ⇒ huỷ `fetch` để server dừng model (yêu cầu 17). Chuyển trang hash KHÔNG huỷ (cùng một trang).
  useEffect(() => {
    const abort = () => abortRef.current?.abort();
    window.addEventListener("pagehide", abort);
    return () => {
      window.removeEventListener("pagehide", abort);
      abort();
    };
  }, []);

  function stopFrame() {
    cancelAnimationFrame(frameRef.current);
    frameRef.current = 0;
  }

  // `truong` (B4 / biểu mẫu) + `summary` (tóm tắt lựa chọn hiện cạnh câu hỏi) + `bieuMau` (cổng D3). Trả false khi đang bận (không gửi).
  // `hienThi` = {chu, anh}: lượt hỏi bằng ảnh — bong bóng câu hỏi hiện ảnh + chữ người dùng gõ; câu gửi đi (`value`) vẫn là câu ghép có tên
  async function ask(value, { retryKey = null, truong = null, summary = "", bieuMau = false, suaChon = null, hienThi = null } = {}) {
    const query = value.trim();
    if (!query || pending || resetting) return false;
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;
    stopFrame();
    bufferRef.current = "";
    lastSeqRef.current = 0;
    const key = ++keyRef.current;
    const update = patch => setTurns(all => all.map(turn => (turn.key === key ? { ...turn, ...patch } : turn)));
    const progress = [];  // B5 D14: các bước lịch đã nhận của lượt này, đúng thứ tự server gửi
    const buoc = [];  // H1: bước công cụ thật (`status`), gộp bước lặp liền nhau
    const themBuoc = (stage, n) => {
      const cuoi = buoc[buoc.length - 1];
      if (cuoi && cuoi.stage === stage) { if (n != null) cuoi.n = n; } else buoc.push({ stage, n });
      return buoc.map(b => ({ ...b }));
    };
    const cauV2 = {};  // "Lên kế hoạch" bản 2: câu theo id_muc của lượt này
    // "Thử lại" thay lượt lỗi (server không nhớ lượt lỗi — plan B3 D2) bằng lượt mới cùng câu hỏi.
    setTurns(all => [...all.filter(turn => turn.key !== retryKey), newTurn(key, query, truong, summary, bieuMau, hienThi)]);
    setResetError("");
    try {
      if (needsResetRef.current) {
        await fetch("/api/conversation/new", { method: "POST" }).catch(() => {});
        needsResetRef.current = false;
      }
      await streamAnswer(query, {
        signal: controller.signal,
        truong,
        bieuMau,
        suaChon,
        onEvent(name, data) {
          if (name === "status" && data.stage === "lich_trinh") {
            const text = LICH_BUOC[data.buoc]?.(data);  // "dang_xep" chỉ là nhãn trạng thái, không vào danh sách bước (C191 m-1)
            if (text) progress.push(text);
            update({ phase: "lich_trinh", progress: [...progress], buoc: themBuoc("lich_trinh") });
          } else if (name === "status") {
            // chỉ các nhãn đã biết; trạng thái lạ giữ nhãn "đã tìm" (B1 review C129 m-3); `n_sources` có ở `searched`
            const stage = data.stage in STATUS_TEXT ? data.stage : "searched";
            const reset = stage === "routing" && buoc.length > 0;
            if (reset) { buoc.length = 0; progress.length = 0; }
            update({
              phase: stage,
              ...(reset && { daTim: [], nSources: null, progress: [] }),
              ...(data.n_sources != null && { nSources: data.n_sources }),
              buoc: themBuoc(stage, data.n_sources),
              ...(Array.isArray(data.bai) && { daTim: data.bai }),
            });  // tên các bài đã tìm thấy, cộng dồn — hiện trong lúc chờ (`song/Song.jsx`)
          } else if (name === "delta") {
            // Chữ hiện dần: gom mảnh vào buffer, vẽ lại CẢ buffer tối đa một lần mỗi khung hình (yêu cầu 8); chỉ nối mảnh có `seq` mới (yêu cầu 4).
            if (data.seq <= lastSeqRef.current) return;
            lastSeqRef.current = data.seq;
            bufferRef.current += data.text;
            if (!frameRef.current) {
              frameRef.current = requestAnimationFrame(() => {
                frameRef.current = 0;
                update({ text: bufferRef.current });
              });
            }
          } else if (name === "thay_chu") {
            // Sau khi kiểm, code đã gỡ một câu khỏi chữ model (ví dụ câu có con số không có nguồn) ⇒ thay CẢ ô chữ bằng bản cuối, không nối thêm.
            stopFrame();
            bufferRef.current = data.text;
            if (!data.text) {
              buoc.length = 0;
              progress.length = 0;
              update({ text: "", daTim: [], nSources: null, buoc: [], progress: [] });
            } else {
              update({ text: data.text });
            }
          } else if (name === "sources") {
            // Chữ đã qua bộ kiểm trích dẫn: vẽ bản cuối rồi mới hiện dòng Nguồn (yêu cầu 9; cổng D1).
            stopFrame();
            update({ text: bufferRef.current, sources: data, numbers: displayNumbers(bufferRef.current, data) });
          } else if (name === "notice") {
            update({ notice: data.text, noticeAnToan: data.an_toan || "" });  // an_toan: câu bản tin chính thức + 112, tách riêng ⇒ vẽ đậm, lượt có lịch thì ở đầu khung
          } else if (name === "sua_the") {
            update({ suaThe: data });  // sửa lịch: thẻ chọn điểm thay — nút chỉ chứa id code đưa
          } else if (name === "clarify") {
            update({ clarify: data });  // B4 D8: thẻ hỏi lại — code dựng nút từ danh sách trường
          } else if (name === "lap_lich_nhap") {
            update({ lapLichNhap: data });  // Đợt 9 (2b): thẻ nháp/xác nhận lập lịch từ câu tự do
          } else if (name === "lich_khung") {
            update({ lichV2: data, cauV2: {} });  // "Lên kế hoạch" bản 2: khung do code dựng hiện ngay, trước lần gọi model
          } else if (name === "lich_cau") {
            cauV2[data.id_muc] = data.cau;  // câu đã qua kiểm (hoặc câu dự phòng) của đúng một mục — đổ vào theo id
            update({ cauV2: { ...cauV2 } });
          } else if (name === "lich_xong") {
            update({ soDuPhong: data.so_cau_du_phong });
          } else if (name === "lich_trinh") {
            update({ lich: data });  // B5 D11 / D12: link bản đồ từng điểm + thẻ "Sửa" chọn sẵn (dữ liệu code)
          } else if (name === "luu_tru") {
            update({ luuTru: data });  // P11: dữ liệu lưu trú có kiểu + 3 link OTA + nhãn cứng do code dựng
          } else if (name === "web") {
            update({ web: data });  // B6 D6: chữ đã kiểm cuối + nguồn web (link do server dựng)
          } else if (name === "done") {
            // B142: mã lượt chỉ có ở lượt có câu trả lời cuối; (5) `tu_choi_kho`: kho không đủ ⇒ gợi ý cách hỏi
            update({ outcome: data.outcome, tuChoiKho: data.tu_choi_kho === true });
          }
        },
      });
      update({ phase: "done" });
    } catch (failure) {
      if (failure.name === "AbortError") {
        // (7) người dùng bấm "Dừng": chữ đã hiện CHƯA qua kiểm trích dẫn ⇒ xoá như luật D3 (rút lại khi kiểm cuối hỏng), báo "đã dừng" + "Hỏi lại".
        // Server thấy ngắt ⇒ huỷ lần gọi model, không nhớ lượt này (`client_disconnected` ∉ REMEMBERED_OUTCOMES). Rời trang ⇒ không còn ai xem.
        if (stoppedRef.current === controller) {
          stopFrame();
          update({ phase: "stopped", text: "", sources: null, numbers: null, notice: "", noticeAnToan: "", web: null, clarify: null, lapLichNhap: null, lich: null, luuTru: null, progress: [],
                   lichV2: null, cauV2: null });
        }
        return true;
      }
      // D3: kiểm cuối hỏng (rút lại) hoặc lỗi / đứt giữa chừng (xoá hết) — xoá chữ + nguồn đã hiện, hiện lời báo + "Thử lại" (yêu cầu 10, 11).
      stopFrame();
      update({ phase: "error", text: "", sources: null, numbers: null, notice: "", noticeAnToan: "", web: null, clarify: null, lapLichNhap: null, luuTru: null, error: failure.message, lichV2: null, cauV2: null });
    }
    return true;
  }

  function stop() {
    if (!pending) return;
    stoppedRef.current = abortRef.current;
    abortRef.current?.abort();
  }

  // "Cuộc trò chuyện mới": server xoá lịch sử trước rồi trang mới xoá màn hình — lỗi ⇒ giữ nguyên màn hình, để thứ người dùng thấy khớp thứ
  // trợ lý còn nhớ.
  async function startNewConversation() {
    if (pending || resetting) return;
    setResetting(true);
    setResetError("");
    try {
      const response = await fetch("/api/conversation/new", { method: "POST" });
      if (!response.ok) throw new Error(String(response.status));
      needsResetRef.current = false;
      setTurns([]);
      setDraft("");
      onNew?.();
    } catch {
      setResetError(NEW_CONVERSATION_ERROR);
    } finally {
      setResetting(false);
    }
  }

  // BẢN THỬ "Hoàn tác lần sửa lịch vừa rồi" (nhánh `thu-c-hoan-tac`; công tắc server `sua_lich_hoan_tac`, mặc định tắt — tắt thì server không gửi nút nên
  // hàm này không bao giờ được gọi). Bấm nút ⇒ `POST /api/lich/hoan_tac` {ma}: KHÔNG qua luồng chat, không gọi model, trả JSON ngay. Được ⇒ thêm MỘT lượt
  // đã xong mang lịch server trả về; lượt đó mang một dòng "đã làm" (câu của server) trong `thay_doi` để mọi chỗ đang đọc "lượt sửa mới nhất có dòng
  // được" (cột lịch trang Lên kế hoạch, khung trợ lý gọn) tự lấy đúng lịch đã trở lại — không thêm đường đọc thứ hai. Không được ⇒ trả câu của server.
  async function hoanTac(ma) {
    if (pending || resetting) return { ok: false, hetHieuLuc: false, cau: "Trợ lý đang trả lời — đợi xong rồi bấm lại." };
    try {
      const r = await fetch("/api/lich/hoan_tac", { method: "POST", credentials: "same-origin", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ ma }) });
      const du = await r.json().catch(() => null);
      if (!r.ok || du?.trang_thai !== "da_hoan_tac" || !du.lich) {
        return { ok: false, hetHieuLuc: r.status === 409, cau: du?.error?.message || "Chưa hoàn tác được — thử lại sau." };
      }
      const key = ++keyRef.current;
      const nguon = Array.isArray(du.nguon) ? du.nguon : [];
      setTurns(all => [...all, {
        ...newTurn(key, "Hoàn tác lần sửa lịch vừa rồi", null, "", false),
        phase: "done",
        text: du.van_ban || du.cau,
        notice: du.notice || "",
        sources: nguon,
        numbers: new Map(nguon.map(s => [String(s.id), s.id])),
        noticeAnToan: du.an_toan || "",
        lichV2: { ...du.lich, thay_doi: [{ cau: du.cau, duoc: true }] },
        cauV2: du.cau_muc || {},
      }]);
      return { ok: true };
    } catch {
      return { ok: false, hetHieuLuc: false, cau: "Chưa hoàn tác được — kiểm tra mạng rồi thử lại." };
    }
  }

  function chonNgayNhap(turnKey, soNgay, nhan) {
    setTurns(all => {
      const coLichHienHanh = all.some(laLuotLichHienHanh);
      return all.map(t => {
        if (t.key !== turnKey || !t.lapLichNhap) return t;
        const nhap = t.lapLichNhap;
        return {
          ...t,
          lapLichNhap: {
            ...nhap,
            trang_thai: "san_sang",
            cau_hoi: "",
            truong: { ...(nhap.truong || {}), so_ngay: soNgay },
            tom_tat: nhap.tom_tat ? `${nhan} · ${nhap.tom_tat}` : nhan,
            co_lich_cu: nhap.co_lich_cu === true || coLichHienHanh,
          },
        };
      });
    });
  }

  return { turns, draft, setDraft, pending, resetting, resetError, ask, stop, startNewConversation, hoanTac, chonNgayNhap };
}

// Trang `#/tro-ly` (H1, đợt 1): cột trái = câu gợi ý theo chủ đề + trợ lý làm được gì + lưu ý; phải = khung chat (cùng `ChatView` với khung nổi).
// Câu gợi ý = `GOI_Y` (chung.jsx) — mỗi câu một biểu tượng / màu theo chủ đề; điện thoại ẩn cột trái (lời chào trong khung vẫn có gợi ý).
const CHU_DE = [
  { mau: ["#FBE7DC", "#9A3412"], d: "M3 11h18M5 11a7 7 0 0 0 14 0M12 4v3" },        // ăn uống
  { mau: ["#E3F0ED", "#0A4E4A"], d: "M3 21h18M5 21V10l7-5 7 5v11" },                 // di tích
  { mau: ["#F6E3EA", "#7E1F3E"], d: "M8 2v4M16 2v4M3 9h18M5 5h14v16H5z" },           // lễ hội
  { mau: ["#E9E6F7", "#3B2F7A"], d: "M9 18V5l12-2v13M9 18a3 3 0 1 1-6 0 3 3 0 0 1 6 0M21 16a3 3 0 1 1-6 0 3 3 0 0 1 6 0" },  // ca Huế
  { mau: ["#E1ECF7", "#1E4E8C"], d: "M5 17h14M7 17l1-6h8l1 6M9 11V7h6v4" },          // đi lại
];

export function TrangTroLy({ chat, onEditPlan, tinhNang = {}, hoiAnh = false }) {
  const anh = !!tinhNang.anh;
  return (
    <div className="khung tro-ly-trang">
      <h1 className="sr-only">Trợ lý Huế</h1>
      <div className="tl-cot">
        <aside className="tl-ben" aria-label="Gợi ý">
          <section className="tl-hop">
            <h2>Hỏi gì cũng được về Huế</h2>
            <div className="tl-chu-de" aria-label="Câu gợi ý">
              {GOI_Y.map((cau, i) => (
                <button key={cau} type="button" className="nhan-nut" disabled={chat.pending || chat.resetting} onClick={() => chat.ask(cau)}>
                  <span className="bt" style={{ background: CHU_DE[i % CHU_DE.length].mau[0], color: CHU_DE[i % CHU_DE.length].mau[1] }}>
                    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round"
                         strokeLinejoin="round" aria-hidden="true"><path d={CHU_DE[i % CHU_DE.length].d} /></svg>
                  </span>
                  {cau}
                </button>
              ))}
            </div>
          </section>
          <section className="tl-hop">
            <h2>Trợ lý làm được gì</h2>
            <ul className="tl-lam">
              {/* review E M-1: mỗi dòng theo đúng cờ server (`/api/tinh_nang`) — tính năng tắt thì không hứa */}
              <li>Giải đáp về văn hoá, di tích, ẩm thực, lễ hội và đi lại ở Huế kèm nguồn tham khảo.</li>
              {(tinhNang.lich_trinh_bieu_mau || tinhNang.len_ke_hoach_v2) && <li><a href="#/len-ke-hoach">Xếp lịch</a> theo số ngày và sở thích.</li>}
              {tinhNang.thoi_tiet && <li>Xem dự báo thời tiết Huế 7 ngày tới.</li>}
              {anh && <li>Gửi ảnh kèm câu hỏi — trợ lý nhận diện địa điểm / món ăn ở Huế rồi trả lời ngay.</li>}
              {tinhNang.tra_web && <li>Khi tư liệu về Huế chưa có câu trả lời, trợ lý có thể tìm thêm trên web.</li>}
            </ul>
          </section>
          <p className="tl-hop" style={{ fontSize: 14, color: "var(--color-muted)" }}>
            Đừng gõ thông tin cá nhân (số điện thoại, địa chỉ nhà).
          </p>
        </aside>
        <section className="tl-chat" aria-label="Khung trò chuyện">
          <div className="tl-chat-dau">
            <span className="tra-av" aria-hidden="true">
              <svg width="22" height="22" viewBox="0 0 34 34"><path d="M6 19c3-3 6-3 9 0s6 3 9 0 4-2 4-2M6 24c3-3 6-3 9 0s6 3 9 0" fill="none" stroke="currentColor" strokeWidth="2.6" strokeLinecap="round" /></svg>
            </span>
            <span><b>Trợ lý Huế</b><small>Hỏi đáp văn hoá, ẩm thực & lên lịch trình du lịch Huế</small></span>
          </div>
          <ChatView chat={chat} idPrefix="trang" suggestions={GOI_Y} onEditPlan={onEditPlan} anh={anh} nhacAnh={hoiAnh} />
        </section>
      </div>
    </div>
  );
}

export function laLuotLichHienHanh(t) {
  return t.phase === "done" && Boolean(t.lichV2) && !(Array.isArray(t.lichV2.thay_doi) && t.lichV2.thay_doi.length > 0 && !t.lichV2.thay_doi.some(d => d.duoc));
}

// Khung trò chuyện (dùng ở khung nổi và trang trợ lý). `onEditPlan(chon)`: "Sửa" của lịch từ biểu mẫu ⇒ quay lại biểu mẫu (D3: sửa lịch bằng chat
// chưa có).
export function ChatView({ chat, idPrefix, suggestions = [], onEditPlan, anh = false, nhacAnh = false }) {
  const { turns, draft, setDraft, pending, resetting, resetError, ask, stop, startNewConversation, chonNgayNhap } = chat;
  const lastTurnRef = useRef(null);
  const queryRef = useRef(null);
  const hoiAnhRef = useRef(null);
  const queryId = `${idPrefix}-query`;

  // Lượt mới ⇒ cuộn tới câu vừa hỏi (trong khung chứa).
  useEffect(() => {
    lastTurnRef.current?.scrollIntoView({ block: "start", behavior: reducedMotion() ? "auto" : "smooth" });
  }, [turns.length]);
  // Lượt SỬA LỊCH vừa xong ⇒ cuộn lại tới đầu lượt đó. Lúc gửi, lượt còn ngắn nên câu hỏi chỉ lên được lưng chừng khung; khối "Đã đổi / Chưa làm"
  // về sau một nhịp (không chạy chữ dần) và rơi xuống dưới mép — lượt nhìn trình duyệt 22/11: câu gợi ý "thay Y bằng X" bị cắt ở khung nổi.
  // Chỉ lượt sửa lịch: lượt trả lời thường có thể đang chạy chữ dần, cuộn lại sẽ giật khỏi chỗ người dùng đang đọc.
  const cuoi = turns[turns.length - 1];
  const suaXong = cuoi?.phase === "done" && (cuoi.lichV2?.thay_doi || []).length > 0;
  useEffect(() => {
    if (suaXong) lastTurnRef.current?.scrollIntoView({ block: "start", behavior: reducedMotion() ? "auto" : "smooth" });
  }, [cuoi?.key, suaXong]);

  function submit(event) {
    event.preventDefault();
    if (pending || resetting) return;
    if (hoiAnhRef.current.gui()) return;  // có ảnh đính kèm ⇒ bấm Hỏi mới gửi ảnh đi nhận diện; có tên thì hook tự hỏi (câu đang gõ + tên số 1)
    if (!draft.trim()) return;
    ask(draft);
    setDraft("");  // câu đã in lại trong khung trò chuyện; "Thử lại" gửi lại đúng câu đó
  }

  function onQueryKeyDown(event) {
    // Enter gửi, Shift + Enter xuống dòng; bỏ qua Enter khi bộ gõ đang ghép chữ (bộ gõ tiếng Việt kiểu ghép)
    if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) submit(event);
  }

  const hoiAnh = useHoiBangAnh({ bat: anh, draft, disabled: pending || resetting, onAsk: (query, hienThi) => { ask(query, { hienThi }); setDraft(""); },
                                 onGoTen: () => queryRef.current?.focus(), nhacChonAnh: nhacAnh && turns.length === 0 });
  hoiAnhRef.current = hoiAnh;  // `submit` khai báo phía trên dùng bản mới nhất của hook
  const viTriLichHienHanh = turns.findLastIndex(laLuotLichHienHanh);
  const coLichHienHanh = viTriLichHienHanh !== -1;

  return (
    <div className="chat-view">
      <div className="chat-turns">
        {resetError && <p className="mb-4 rounded-md bg-error-soft p-3 text-error" role="alert">{resetError}</p>}
        {turns.length === 0 && !hoiAnh.the && (  /* đang có thẻ "Trong ảnh là…" thì thu lời chào + câu gợi ý: ở điện thoại chúng đẩy ô nhập xuống dưới thanh đáy */
          <div className="chat-chao">
            <p>Hỏi về món ăn, di tích, lễ hội, nghệ thuật hay chuyến đi ở Huế. Mỗi câu trả lời ghi tên tài liệu đã dùng để bạn tự xem lại.</p>
            {suggestions.length > 0 && (
              <div className="suggest" aria-label="Câu gợi ý">
                {suggestions.map(question => <button key={question} type="button" onClick={() => ask(question)}>{question}</button>)}
              </div>
            )}
          </div>
        )}
        {turns.length > 0 && (
          <section aria-label="Cuộc trò chuyện">
            {turns.map((turn, index) => (
              <Turn key={turn.key} turn={turn} turnRef={index === turns.length - 1 ? lastTurnRef : null} laCuoi={index === turns.length - 1}
                    laLichHienHanh={index === viTriLichHienHanh} sauLichHienHanh={viTriLichHienHanh !== -1 && index > viTriLichHienHanh}
                    coLichHienHanh={coLichHienHanh} chatPending={pending}
                    onRetry={() => ask(turn.question, { retryKey: turn.key, truong: turn.truong, summary: turn.summary, bieuMau: turn.bieuMau, hienThi: turn.hienThi })}
                    onAsk={(q, opts) => ask(q, opts)} onEditPlan={onEditPlan}
                    onChonNgay={(soNgay, nhan) => chonNgayNhap(turn.key, soNgay, nhan)}
                    gon={idPrefix === "noi"} truongGoc={turns.findLast(t => t.bieuMau)?.truong} />
            ))}
          </section>
        )}
      </div>

      <form onSubmit={submit} className="chat-form">
        {hoiAnh.the}
        {anh && nhacAnh && !hoiAnh.the && !hoiAnh.kem && turns.length === 0 && (
          <p className="text-sm text-muted mb-2" role="status">
            Bấm nút <b>+</b> bên trái ô nhập (hoặc dán ảnh vào ô) để chọn ảnh, rồi bấm <b>Hỏi</b>.
          </p>
        )}
        <div className={hoiAnh.nut ? "composer composer-co-nut" : "composer"}>
          {hoiAnh.nut}
          {hoiAnh.kem}
          <label htmlFor={queryId} className="sr-only">Câu hỏi về Huế</label>
          <textarea ref={queryRef} id={queryId} rows={1} value={draft} disabled={pending} maxLength={MAX_QUERY}
                    aria-describedby={draft.length >= DEM_KY_TU_TU ? `${queryId}-dem` : undefined}
                    onChange={event => setDraft(event.target.value)} onKeyDown={onQueryKeyDown} onPaste={hoiAnh.onPaste}
                    placeholder={turns.length > 0 ? "Hỏi tiếp…" : "Hỏi gì về Huế…"}
                    className="min-h-11 flex-1 resize-none bg-transparent py-2 text-[16px] leading-[1.5] outline-none disabled:opacity-60" />
          {pending
            ? <button type="button" onClick={stop} className="send">Dừng</button>
            : <button type="submit" disabled={resetting} className="send">Hỏi</button>}
        </div>
        {draft.length >= DEM_KY_TU_TU && (
          <p id={`${queryId}-dem`} className="dem-ky-tu" aria-live="polite">
            {draft.length >= MAX_QUERY ? `Đã đủ ${MAX_QUERY} ký tự — câu dài hơn sẽ không gõ thêm được.` : `${draft.length} / ${MAX_QUERY} ký tự`}
          </p>
        )}
        {turns.length > 0 && (
          <div className="chat-chan">
            <button type="button" onClick={() => { hoiAnh.xoa(); startNewConversation(); }} disabled={pending || resetting} className="new-chat">Cuộc trò chuyện mới</button>
          </div>
        )}
      </form>
    </div>
  );
}

const ICON_GHI_CHU = (  // chữ "i" trong vòng tròn, đứng trước ghi chú trong bong bóng trả lời
  <svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true">
    <circle cx="8" cy="8" r="7" fill="none" stroke="currentColor" strokeWidth="1.5" />
    <path d="M8 4v5M8 11v1" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" />
  </svg>
);

function Turn({ turn, turnRef, onRetry, onAsk, onEditPlan, onChonNgay, gon, laCuoi = false, laLichHienHanh = true, sauLichHienHanh = false, coLichHienHanh = false, chatPending = false, truongGoc = null }) {
  const chuHien = useMemo(() => moDauWeb(turn.text, turn.web), [turn.text, turn.web]);
  const html = useMemo(() => renderAnswerHtml(chuHien), [chuHien]);
  const coTheKsDuLieu = !turn.lichV2 && !turn.suaThe && turn.phase === "done" && turn.outcome === "success" && !turn.tuChoiKho && !turn.web && !turn.lich && !turn.clarify
    && Array.isArray(turn.luuTru?.co_so) && turn.luuTru.co_so.length > 0;
  const noticeHien = coTheKsDuLieu && turn.luuTru?.nhan && typeof turn.notice === "string"
    ? turn.notice.replace(turn.luuTru.nhan, "").replace(/\s{2,}/g, " ").trim()
    : turn.notice;
  const coBongBong = Boolean(chuHien || noticeHien || turn.noticeAnToan || (turn.sources?.length > 0) || (turn.luuTru?.co_so?.length > 0));
  const pending = PENDING.has(turn.phase);
  const answerRef = useRef(null);  // việc nhỏ (1): chữ lịch đúng như đang hiện (đã qua DOMPurify) cho nút sao chép / tải
  useEffect(() => { trangTriTraLoi(answerRef.current); }, [html]);  // chỉ lớp nhìn: khối "chưa có" + con số giá / giờ (chữ không đổi)
  return (
    <article className="turn" ref={turnRef} data-turn={turn.key} data-phase={turn.phase}>
      <h2 className="ask">{turn.hienThi?.anh && <img src={turn.hienThi.anh} alt="Ảnh bạn gửi" className="ask-anh" />}{turn.hienThi?.chu ?? turn.question}{turn.summary && <span className="ask-chon"> · {turn.summary}</span>}</h2>
      <div className="tra">
      <span className="tra-av" aria-hidden="true">
        <svg width="20" height="20" viewBox="0 0 34 34"><path d="M6 19c3-3 6-3 9 0s6 3 9 0 4-2 4-2M6 24c3-3 6-3 9 0s6 3 9 0" fill="none" stroke="currentColor" strokeWidth="2.6" strokeLinecap="round" /></svg>
      </span>
      <div className="tra-noi">
      {pending && !turn.text && (
        <div className="searching" role="status">
          <ChoSong daTim={turn.daTim} dongBuoc={STATUS_TEXT[turn.buoc.length ? turn.buoc[turn.buoc.length - 1].stage : turn.phase]} />
          <span className="sr-only">{STATUS_TEXT[turn.phase]}</span>
        </div>
      )}
      {turn.phase === "error" && (
        <div className="bubble bubble-error" role="alert">
          <p className="text-error whitespace-pre-line">{turn.error}</p>
          <button type="button" onClick={onRetry} className="retry">Thử lại</button>
        </div>
      )}
      {turn.phase === "stopped" && (
        <div className="bubble" role="status">
          <p className="text-muted">Đã dừng trả lời.</p>
          <button type="button" onClick={onRetry} className="retry">Hỏi lại</button>
        </div>
      )}
      {turn.lichV2 && turn.phase !== "error" && (
        /* lượt sửa không áp được gì (không dòng nào `duoc`): lịch y như lượt trước ⇒ chỉ khối báo + nút "Xem cả lịch", ở CẢ trang trợ lý — vẽ lại cả
           tấm lịch đẩy dòng "Chưa làm" ra khỏi màn hình (lượt đo trình duyệt 21/11) */
        <LichV2 turn={turn} onEditPlan={turn.bieuMau ? onEditPlan : null} onAsk={laCuoi && turn.phase === "done" ? onAsk : null}
                /* nút "mở biểu mẫu" của một dòng chưa làm được (điểm khu xa): về biểu mẫu với đúng giá trị của lượt biểu mẫu gần nhất */
                onMo={laCuoi && turn.phase === "done" && onEditPlan ? () => onEditPlan(null, truongGoc ?? turn.truong) : null}
                gon={gon || ((turn.lichV2.thay_doi || []).length > 0 && !turn.lichV2.thay_doi.some(d => d.duoc))}
                laLichHienHanh={laLichHienHanh} sauLichHienHanh={sauLichHienHanh} />
      )}
      {coBongBong && !turn.lichV2 && !turn.suaThe && turn.phase !== "error" && (  /* thẻ chọn đã hỏi đúng câu đó — không vẽ lần hai */
        <div className={`bubble${turn.outcome === "out_of_scope" || turn.tuChoiKho ? " bubble-tu-choi" : ""}`}>
          {pending && <p className="mb-2 text-sm text-muted" aria-live="polite">{STATUS_TEXT[turn.phase]}</p>}
          <div className="answer" ref={answerRef} dangerouslySetInnerHTML={{ __html: html }} />
          <AnhTraLoi turn={turn} />
          <TheKhachSan turn={turn} />
          {turn.sources?.length > 0 && <SourceLine turn={turn} />}
          {turn.noticeAnToan && <p className="notice notice-an-toan" role="note">{ICON_GHI_CHU}{turn.noticeAnToan}</p>}
          {noticeHien && (
            <p className="notice">
              {ICON_GHI_CHU}
              {/* `.notice` xếp ngang (flex): chữ trước link, link và phần sau link từng là BA cột ⇒ link bị ép thành cột hẹp, xuống 3–4 dòng (phiên đo 22/11).
                  Gói cả câu vào một khối để link nằm liền trong câu. */}
              <span>{ghiChuCoLink(noticeHien)}</span>
            </p>
          )}
        </div>
      )}
      {turn.web && turn.phase !== "error" && <WebSection web={turn.web} turnKey={turn.key} />}
      {HIEN_BUOC_LUC_CHO && pending && turn.progress.length > 0 && (
        <p className="progress" role="status">{turn.progress[turn.progress.length - 1]}</p>
      )}
      {turn.phase === "done" && turn.clarify && <ClarifyCard clarify={turn.clarify} onAsk={onAsk} />}
      {turn.phase === "done" && turn.lapLichNhap && (
        <LapLichTuDoCard key={turn.lapLichNhap.ma_nhap || turn.key} nhap={turn.lapLichNhap} onAsk={onAsk} onEditPlan={onEditPlan} onChonNgay={onChonNgay} pending={chatPending} laCuoi={laCuoi} coLichHienHanh={coLichHienHanh} />
      )}
      {turn.phase === "done" && turn.suaThe && <SuaTheCard the={turn.suaThe} onAsk={onAsk} nutMoi={laCuoi} />}
      {turn.phase === "done" && turn.suaThe && !turn.lichV2 && <>{turn.noticeAnToan && <p className="notice notice-an-toan" role="note">{turn.noticeAnToan}</p>}{turn.notice && <p className="notice">{turn.notice}</p>}</>}
      {turn.phase === "done" && turn.lich && !turn.lichV2 && (
        <LichExtras lich={turn.lich} truong={turn.truong} onAsk={onAsk} onEditPlan={turn.bieuMau ? onEditPlan : null}
                    getText={() => vanBanLich(turn, answerRef.current?.innerText ?? "", turn.lich.ban_do || [])} />
      )}
      {turn.phase === "done" && turn.outcome === "out_of_scope" && (
        <div className="suggest" aria-label="Câu gợi ý">
          <p className="text-sm text-muted">Bạn có thể hỏi, ví dụ:</p>
          {OUT_OF_SCOPE_SUGGESTIONS.map(question => <button key={question} type="button" onClick={() => onAsk(question)}>{question}</button>)}
        </div>
      )}
      {/* review B m-2: lượt biểu mẫu không có câu gõ ⇒ gợi ý "cách hỏi" không hợp */}
      {turn.phase === "done" && turn.tuChoiKho && !turn.bieuMau && turn.web?.outcome !== "co_muc" && (
        <div className="goi-y-hoi" aria-label="Gợi ý cách hỏi">
          <p className="text-sm text-muted">Bạn có thể thử:</p>
          <ul>
            {REFUSAL_TIPS.map(tip => <li key={tip}>{tip}</li>)}
            <li>Xem <a href="#/kham-pha">mục Khám phá</a> để biết kho có những bài nào.</li>
          </ul>
        </div>
      )}
      </div>
      </div>
    </article>
  );
}

// Bước đang chạy của lượt (bước cuối trong các sự kiện `status` thật; chưa có sự kiện nào ⇒ nhãn của pha hiện tại).
// B6 D6: khối riêng sau câu từ chối của kho. Chữ + nguồn từ sự kiện `web` (server đã kiểm mã, link, số tiền).
const TIEU_DE_WEB = "Tham khảo thêm từ web";
function WebSection({ web, turnKey }) {
  const sources = web.sources.filter(source => WEB_LINK.test(source.link));
  const html = useMemo(() => renderWebHtml(web.text), [web.text]);
  return (
    <section className="bubble web" aria-label={TIEU_DE_WEB}>
      <h3 className="mb-2 font-semibold text-accent-deep">{TIEU_DE_WEB}</h3>
      <div className="answer" dangerouslySetInnerHTML={{ __html: html }} />
      {sources.length > 0 && (
        <ul className="mt-2 text-sm">
          {sources.map(source => (
            <li key={source.id} id={`web-${turnKey}-${source.id}`}>
              <a href={source.link} target="_blank" rel="noopener noreferrer nofollow">{source.title}</a>{" "}
              <span className="text-muted">({source.domain})</span>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

// B5 D11 + D12 (a): link "mở bản đồ" từng điểm (code dựng, chỉ đúng gốc Google Maps) + nút "Sửa": lịch từ câu gõ ⇒ mở lại thẻ hỏi lại; lịch từ
// biểu mẫu ⇒ quay lại biểu mẫu với lựa chọn đang dùng (cổng D3).
function LichExtras({ lich, truong, onAsk, onEditPlan, getText }) {
  const [editing, setEditing] = useState(false);
  const links = (lich.ban_do || []).filter(item => typeof item.map_url === "string" && item.map_url.startsWith(MAP_PREFIX));
  return (
    <div className="lich">
      {links.some(item => toaDoHopLe(item.toa_do)) ? (
        <Suspense fallback={<MapLinks links={links} />}><BanDoLich items={links} /></Suspense>
      ) : links.length > 0 && <MapLinks links={links} />}
      <LuuLich getText={getText} />
      {lich.sua && onEditPlan && (
        <button type="button" className="retry" onClick={() => onEditPlan(lich.sua.chon, truong)}>Sửa — điền lại biểu mẫu</button>
      )}
      {lich.sua && !onEditPlan && !editing && <button type="button" className="retry" onClick={() => setEditing(true)}>Sửa</button>}
      {lich.sua && !onEditPlan && editing && <ClarifyCard clarify={lich.sua} initial={lich.sua.chon} onAsk={onAsk} />}
    </div>
  );
}

function MapLinks({ links }) {
  return (
    <div>
      <p className="text-sm font-semibold text-accent-deep">Bản đồ từng điểm</p>
      <ul className="map-links">
        {links.map(item => <li key={item.map_url}><a href={item.map_url} target="_blank" rel="noopener noreferrer">{item.ten}</a></li>)}
      </ul>
    </div>
  );
}

// B4 D10: thẻ hỏi lại — mỗi trường một nhóm nút (chọn một), "Gửi" bật khi đủ trường bắt buộc, "Trả lời luôn" gửi `truong: {}`.
// Sửa lịch bằng lời: "thay X" mà không nói thay bằng gì ⇒ thẻ 2–3 điểm đặt được vào đúng chỗ cũ (code chọn, đúng luật) + "Bỏ điểm này".
// Bấm nút ⇒ lượt mới mang `sua_chon` {cu, moi} — server áp đúng lựa chọn, không hỏi lại lần hai.
// `nutMoi`: dòng chưa làm được đi kèm thẻ (tin hai ý: "thay A" + "thêm X") cũng mang nút gợi ý như khối thay đổi của lịch — chỉ ở lượt mới nhất.
function SuaTheCard({ the, onAsk, nutMoi = false }) {
  const khong = (the.thay_doi || []).filter(d => !d.duoc);
  return (
    <div className="clarify bubble sua-the">
      {khong.length > 0 && <ul className="lkh-doi">{khong.map((d, i) => <li key={i} className={d.hoi ? "lkh-doi-hoi" : "lkh-doi-chua"}>{d.cau}{nutMoi && <NutDoi d={d} onAsk={onAsk} />}</li>)}</ul>}
      <p className="mb-2">Bạn muốn thay <b>{the.ten_cu}</b> bằng điểm nào?</p>
      <div className="flex flex-wrap gap-2">
        {the.lua_chon.map(c => (
          <button key={c.gia_tri} type="button" className={c.gia_tri === "bo" ? "retry" : "send"}
                  onClick={() => onAsk(c.gia_tri === "bo" ? `Bỏ ${the.ten_cu}` : `Thay ${the.ten_cu} bằng ${c.nhan}`, { suaChon: { cu: the.cu, moi: c.gia_tri } })}>
            {c.nhan}
          </button>
        ))}
      </div>
    </div>
  );
}

function LapLichTuDoCard({ nhap, onAsk, onEditPlan, onChonNgay, pending = false, laCuoi = true, coLichHienHanh = false }) {
  const [daDung, setDaDung] = useState(false);
  const khoa = pending || daDung || !laCuoi || !onAsk;
  const khoaNgay = pending || daDung || !laCuoi || !onChonNgay;
  const khoaSua = pending || daDung || !laCuoi;
  const luaChon = Array.isArray(nhap.lua_chon_ngay) ? nhap.lua_chon_ngay : [];

  if (nhap.trang_thai === "thieu_ngay") {
    return (
      <div className="clarify bubble lap-lich-nhap">
        {nhap.tom_tat && <p className="mb-1 text-sm text-muted">Đã hiểu: {nhap.tom_tat}</p>}
        <p className="mb-2 font-semibold text-accent-deep">{nhap.cau_hoi || "Bạn muốn đi Huế mấy ngày? (từ 1 đến 5 ngày)"}</p>
        <div className="flex flex-wrap gap-2 pt-1">
          {luaChon.map(c => (
            <button key={c.so_ngay} type="button" className="chip chip-sm" disabled={khoaNgay}
                    onClick={() => {
                      if (khoaNgay) return;
                      onChonNgay(c.so_ngay, c.nhan);
                    }}>
              {c.nhan}
            </button>
          ))}
        </div>
      </div>
    );
  }

  return (
    <div className="clarify bubble lap-lich-nhap">
      <p className="mb-1 font-semibold text-accent-deep">Xác nhận thông tin lịch trình</p>
      {nhap.tom_tat && <p className="mb-2">{nhap.tom_tat}</p>}
      {(nhap.co_lich_cu === true || coLichHienHanh) && (
        <p className="mb-2 text-sm text-muted">Dùng lịch mới này (sẽ thay lịch đang mở)</p>
      )}
      <div className="flex flex-wrap items-center gap-2 pt-1">
        <button type="button" className="send" disabled={khoa}
                onClick={() => {
                  if (khoa) return;
                  setDaDung(true);
                  onAsk("Lập lịch trình du lịch Huế", { truong: nhap.truong || {}, summary: nhap.tom_tat || "", bieuMau: true });
                }}>
          Xếp lịch
        </button>
        {onEditPlan && (
          <button type="button" className="retry mt-0" disabled={khoaSua}
                  onClick={() => {
                    if (khoaSua) return;
                    setDaDung(true);
                    onEditPlan(null, nhap.truong || {});
                  }}>
            Sửa thông tin
          </button>
        )}
      </div>
    </div>
  );
}

function ClarifyCard({ clarify, onAsk, initial = {} }) {
  const [chosen, setChosen] = useState(initial);
  const ready = clarify.bat_buoc.every(ten => chosen[ten]);
  const summary = clarify.truong.filter(t => chosen[t.ten]).map(t => t.lua_chon.find(c => c.gia_tri === chosen[t.ten]).nhan).join(" · ");
  return (
    <div className="clarify bubble">
      <p className="mb-2">Để gợi ý sát hơn, bạn chọn thêm:</p>
      {clarify.truong.map(t => (
        <fieldset key={t.ten} className="mb-2">
          <legend className="text-sm font-semibold text-accent-deep">{t.nhan}{clarify.bat_buoc.includes(t.ten) ? "" : " (không bắt buộc)"}</legend>
          <div className="flex flex-wrap gap-2 pt-1">
            {t.lua_chon.map(c => (
              <button key={c.gia_tri} type="button" aria-pressed={chosen[t.ten] === c.gia_tri}
                      onClick={() => setChosen(old => ({ ...old, [t.ten]: old[t.ten] === c.gia_tri ? undefined : c.gia_tri }))}>
                {c.nhan}
              </button>
            ))}
          </div>
        </fieldset>
      ))}
      <div className="flex flex-wrap gap-2 pt-2">
        <button type="button" className="send" disabled={!ready}
                onClick={() => onAsk(clarify.cau_goc, { truong: Object.fromEntries(Object.entries(chosen).filter(([, v]) => v)), summary })}>Gửi</button>
        <button type="button" className="retry" onClick={() => onAsk(clarify.cau_goc, { truong: {}, summary: "trả lời luôn" })}>Trả lời luôn</button>
      </div>
    </div>
  );
}

// Thẻ khách sạn dưới câu trả lời (luật ở `theKhachSan.js`, code quyết). Bảng cơ sở tải MỘT lần từ `/api/cho_o` (cờ `luu_tru_lich` tắt ⇒ 404 ⇒ không thẻ).
// Ảnh chỉ gốc tự host, link chỉ 2 gốc như ô Nơi ở; không giá, không "còn phòng".
let coSoHua = null;
function useCoSo(can) {
  const [ds, setDs] = useState(null);
  useEffect(() => {
    if (!can) return;
    coSoHua ??= fetch("/api/cho_o").then(r => (r.ok ? r.json() : null)).then(phangCoSo).catch(() => []);
    let con = true;
    coSoHua.then(x => con && setDs(x));
    return () => { con = false; };
  }, [can]);
  return ds;
}
const ANH_KS = "/anh/khach_san/";
const anhKsHopLe = a => typeof a === "string" && a.startsWith(ANH_KS) && a.endsWith(".jpg") && !a.includes("..");
function TheKhachSan({ turn }) {
  const tuDuLieu = Array.isArray(turn.luuTru?.co_so) && turn.luuTru.co_so.length > 0;
  const coLuuTru = !tuDuLieu && turn.phase === "done" && Array.isArray(turn.sources) && turn.sources.some(s => typeof s.bai_id === "string" && s.bai_id.startsWith("travel/services/"));
  const coSo = useCoSo(coLuuTru);
  const ds = tuDuLieu ? theKhachSan(turn, []) : (coSo ? theKhachSan(turn, coSo) : []);
  if (!ds.length) return null;
  const ghiChuNoiHang = tuDuLieu && turn.luuTru?.da_noi_hang ? turn.luuTru.ghi_chu_noi_hang : null;
  const nhanCu = (tuDuLieu && turn.luuTru?.nhan) || "Theo danh mục lưu trú. Xem giá và phòng còn trống trên trang đặt phòng.";
  return (
    <div className="the-ks-hang" aria-label="Chỗ ở được nhắc">
      {ds.map(c => {
        const ota = c.links || c.deep_links;
        return (
          <div key={`${c.ten}|${c.dia_chi}`} className="the-ks">
            {anhKsHopLe(c.anh) ? <img src={`${import.meta.env.BASE_URL}${c.anh.slice(1)}`} alt={c.ten} loading="lazy" decoding="async" />
              : <span className="the-ks-khong-anh" aria-hidden="true" />}
            <span className="the-ks-ten">{c.ten}</span> <small>{c.xep_hang}</small>
            {(c.dia_chi || c.vi_tri) && <span className="text-sm text-muted basis-full">{[c.dia_chi, c.vi_tri].filter(Boolean).join(" · ")}</span>}
            <span className="the-ks-link">
              {typeof c.map_url === "string" && c.map_url.startsWith(MAP_PREFIX) && <a href={c.map_url} target="_blank" rel="noopener noreferrer">Bản đồ</a>}
              {ota
                ? [["booking", "Booking"], ["agoda", "Agoda"], ["traveloka", "Traveloka"]].map(([k, nhan]) => (
                    linkPhongHopLe(ota[k]) && <a key={k} href={ota[k]} target="_blank" rel="noopener noreferrer">{nhan}</a>
                  ))
                : linkPhongHopLe(c.link) && <a href={c.link} target="_blank" rel="noopener noreferrer">Tìm phòng</a>}
            </span>
          </div>
        );
      })}
      {ghiChuNoiHang && <p className="the-ks-nhan">{ghiChuNoiHang}</p>}
      <p className="the-ks-nhan">{nhanCu}</p>
    </div>
  );
}

// Ảnh dưới câu trả lời (luật ở `anhTraLoi.js`, code quyết): ảnh của bài nguồn, bấm mở bài; khung tỉ lệ cố định ⇒ không xô lệch khi ảnh tải.
// 2–3 ảnh ⇒ một hàng ảnh nhỏ, tên nơi dưới mỗi ảnh (review E: câu so sánh 2 nơi không thành ảnh nơi A cạnh chữ nơi B); không chữ ghi công.
function AnhTraLoi({ turn }) {
  const ds = anhTraLoi(turn);
  if (!ds.length) return null;
  if (ds.length === 1) {
    const a = ds[0];
    return (
      <a className="anh-tra-loi" href={baiHref(a.baiId)} aria-label={`Đọc bài “${a.ten}”`}>
        <img src={`${import.meta.env.BASE_URL}anh/${a.anh}.jpg`} alt={a.ten} loading="lazy" decoding="async" />
      </a>
    );
  }
  return (
    <div className="anh-tra-loi-hang">
      {ds.map(a => (
        <a key={a.baiId} className="anh-tra-loi-o" href={baiHref(a.baiId)} aria-label={`Đọc bài “${a.ten}”`}>
          <span className="anh-tra-loi-khung"><img src={`${import.meta.env.BASE_URL}anh/${a.anh}.jpg`} alt={a.ten} loading="lazy" decoding="async" /></span>
          <span className="anh-tra-loi-ten">{a.ten}</span>
        </a>
      ))}
    </div>
  );
}
