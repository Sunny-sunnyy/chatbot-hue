import { Suspense, lazy, useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Check, Copy, Info, RotateCcw, Send, Sparkles, Square } from "lucide-react";
import { displayNumbers, renderAnswerHtml, renderWebHtml } from "./markdown.js";
import { streamAnswer } from "./stream.js";
import { useHoiBangAnh } from "./HoiBangAnh.jsx";
import { toaDoHopLe } from "./toaDo.js";
import { SourceLine } from "./SourceLine.jsx";
import { linhVuc, trangTriTraLoi } from "./song/nhin.js";
import { LOAI_MOT_NOI, anhTraLoi, loaiCuaMa } from "./anhTraLoi.js";
import { phangCoSo, theKhachSan } from "./theKhachSan.js";
import { layChoO } from "./duLieuCache.js";
import { baiHref } from "./route.js";
import { Lightbox } from "./Lightbox.jsx";
import { TheKhachSan, MAP_PREFIX } from "./TheKhachSan.jsx";
import { LichV2, LuuLich, NutDoi, TinhChinhLich, vanBanLich } from "./LichV2.jsx";
import { GOI_Y } from "./chung.jsx";
import { ANH_DAI_DIEN_NHOM, ANH_SON_MAI } from "./anh.js";
import { AmbientVideo } from "./components/AmbientVideo.jsx";
import { CAU_TU_CHOI, moDauWeb } from "./moDauWeb.js";
import "./tl.css";

const BanDoLich = lazy(() => import("./BanDoLich.jsx"));
const UiCardRenderer = lazy(() => import("./components/ui_cards/UiCardRenderer.jsx"));

const STATUS_TEXT = {
  routing: "Đang hiểu câu hỏi…",
  searching: "Đang tìm trong tư liệu về Huế…",
  searched: "Đã tìm trong tư liệu, đang chuẩn bị câu trả lời…",
  generating: "Đang viết câu trả lời…",
  lich_trinh: "Đang xếp lịch…",
  tra_web: "Đang tổng hợp thông tin…",
  thoi_tiet: "Đang xem dự báo thời tiết…",
  khoang_cach: "Đang tra khoảng cách…",
  gan_diem: "Đang tìm điểm gần đây…",
  so_sanh_diem_den: "Đang so sánh điểm đến…",
  goi_y_mua_nang: "Đang xem gợi ý mưa/nắng…",
  tinh_ve: "Đang tính vé tham quan…",
  goi_y_luu_tru: "Đang tìm gợi ý chỗ ở…",
  ngay_lich: "Đang xem lịch âm – dương…",
  liet_ke_bai: "Đang xem danh sách bài viết…",
  sua_lich: "Đang hiểu yêu cầu sửa lịch…",
};
const WEB_LINK = /^https?:\/\//;
const LICH_BUOC = {
  xep_xong: d => `Đã xếp lịch (${d.n_diem} điểm)`,
  kiem_luat_ok: () => "Đã kiểm luật xếp ✓",
  kiem_luat_loi: d => `Kiểm luật xếp: ${d.n_loi} lỗi`,
  bo_diem: d => d.ly_do,
  lay_nguon: d => `Đã lấy tài liệu cho từng điểm (${d.n_doan} đoạn mới)`,
};
const PENDING = new Set(Object.keys(STATUS_TEXT));
const HIEN_BUOC_LUC_CHO = false;
const NEW_CONVERSATION_ERROR = "Chưa tạo được cuộc trò chuyện mới — bạn thử lại nhé.";
const OUT_OF_SCOPE_SUGGESTIONS = ["Vào Đại Nội nên mặc thế nào?", "Lễ hội Điện Huệ Nam diễn ra khi nào?", "Nhã nhạc cung đình diễn lúc nào?"];
const MAX_QUERY = 500;
const DEM_KY_TU_TU = 450;

function reducedMotion() {
  return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
}

function newTurn(key, question, truong, summary, bieuMau, hienThi = null) {
  return {
    key, question, phase: bieuMau ? "lich_trinh" : "routing", text: "", sources: null, numbers: null, nSources: null,
    notice: "", outcome: null, error: "", clarify: null, lapLichNhap: null, truong, summary, bieuMau, hienThi,
    progress: [], lich: null, luuTru: null, web: null, tuChoiKho: false, buoc: [], uiCards: [],
  };
}

const TEN_TRANG_LKH = "trang Lên kế hoạch";
function ghiChuCoLink(chu) {
  const i = chu.indexOf(TEN_TRANG_LKH);
  if (i < 0) return chu;
  return <>{chu.slice(0, i)}<a href="#/len-ke-hoach">{TEN_TRANG_LKH}</a>{chu.slice(i + TEN_TRANG_LKH.length)}</>;
}

const BAI_TONG_HOP_RE = /^(?:vé\s|giá vé|tổng quan|danh sách|lưu trú|di chuyển|kinh nghiệm|hướng dẫn|lịch trình|thời tiết|thông tin|cẩm nang|lịch sử|quần thể|các\s)/iu;
const TRUNG_DAI_NOI_RE = /đại nội|kinh thành huế|hoàng thành|tử cấm thành|ngọ môn/iu;

function laBaiCuThe(src) {
  if (!src || typeof src.title !== "string" || !src.title.trim()) return false;
  if (BAI_TONG_HOP_RE.test(src.title.trim())) return false;
  if (typeof src.bai_id !== "string" || !src.bai_id) return false;
  return LOAI_MOT_NOI.has(loaiCuaMa(src.bai_id));
}

function goiYHoiTiep(turn) {
  if (!turn || turn.phase !== "done" || turn.outcome !== "success" || turn.tuChoiKho || turn.lichV2 || turn.clarify || turn.lapLichNhap || turn.luuTru) {
    return [];
  }
  const src = Array.isArray(turn.sources) ? turn.sources.find(laBaiCuThe) : null;
  if (!src) return [];
  const ten = src.title.trim();
  const lv = linhVuc(src.bai_id);
  const qLower = (turn.question || "").toLowerCase();
  const cand = [];
  if (lv === "foods") {
    cand.push(`${ten} mở cửa mấy giờ?`, `Gần ${ten} có điểm tham quan nào?`, "Ở Huế còn món đặc sản nào nên thử?");
  } else if (lv === "festivals" || lv === "performing_arts") {
    cand.push(`${ten} diễn ra ở đâu và lúc nào?`, `Cần lưu ý gì khi xem ${ten}?`, "Gần khu vực này buổi tối đi đâu?");
  } else {
    cand.push(`Giờ mở cửa & giá vé ${ten}?`, `Gần ${ten} có quán ăn nào ngon?`);
    if (!TRUNG_DAI_NOI_RE.test(ten)) cand.push(`Từ Đại Nội qua ${ten} mất bao lâu?`);
  }
  return cand.filter(q => q.toLowerCase() !== qLower).slice(0, 3);
}

export function useChat({ onNew, giuPhienBanDau = false } = {}) {
  const [turns, setTurns] = useState([]);
  const [draft, setDraft] = useState("");
  const [resetError, setResetError] = useState("");
  const [resetting, setResetting] = useState(false);
  const needsResetRef = useRef(true);
  if (giuPhienBanDau && needsResetRef.current) needsResetRef.current = false;
  const keyRef = useRef(0);
  const bufferRef = useRef("");
  const lastSeqRef = useRef(0);
  const frameRef = useRef(0);
  const abortRef = useRef(null);
  const stoppedRef = useRef(null);
  // Giữ vòng đời blob: URL ảnh đã gửi theo cuộc trò chuyện (useChat sống ở App, không vỡ khi ChatView unmount).
  const blobUrlsRef = useRef(new Set());
  const pending = turns.length > 0 && PENDING.has(turns[turns.length - 1].phase);

  function thuHoiAnhLuot() {
    for (const u of blobUrlsRef.current) {
      try { URL.revokeObjectURL(u); } catch { /* ignore */ }
    }
    blobUrlsRef.current.clear();
  }

  useEffect(() => {
    const abort = () => abortRef.current?.abort();
    window.addEventListener("pagehide", abort);
    return () => {
      window.removeEventListener("pagehide", abort);
      abort();
      thuHoiAnhLuot();
    };
  }, []);

  function stopFrame() {
    cancelAnimationFrame(frameRef.current);
    frameRef.current = 0;
  }

  async function ask(value, { retryKey = null, truong = null, summary = "", bieuMau = false, suaChon = null, hienThi = null } = {}) {
    const query = value.trim();
    const anhBlob = typeof hienThi?.anh === "string" && hienThi.anh.startsWith("blob:") ? hienThi.anh : null;
    if (!query || pending || resetting) {
      if (anhBlob && !blobUrlsRef.current.has(anhBlob)) {
        try { URL.revokeObjectURL(anhBlob); } catch { /* ignore */ }
      }
      return false;
    }
    if (anhBlob) blobUrlsRef.current.add(anhBlob);
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;
    stopFrame();
    bufferRef.current = "";
    lastSeqRef.current = 0;
    const key = ++keyRef.current;
    const update = patch => setTurns(all => all.map(turn => (turn.key === key ? { ...turn, ...patch } : turn)));
    const progress = [];
    const buoc = [];
    const uiCards = [];
    const themBuoc = (stage, n) => {
      const cuoi = buoc[buoc.length - 1];
      if (cuoi && cuoi.stage === stage) { if (n != null) cuoi.n = n; } else buoc.push({ stage, n });
      return buoc.map(b => ({ ...b }));
    };
    const cauV2 = {};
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
            const text = LICH_BUOC[data.buoc]?.(data);
            if (text) progress.push(text);
            update({ phase: "lich_trinh", progress: [...progress], buoc: themBuoc("lich_trinh") });
          } else if (name === "status") {
            const stage = data.stage in STATUS_TEXT ? data.stage : "searched";
            const reset = stage === "routing" && buoc.length > 0;
            if (reset) { buoc.length = 0; progress.length = 0; uiCards.length = 0; }
            update({
              phase: stage,
              ...(reset && { daTim: [], nSources: null, progress: [], uiCards: [] }),
              ...(data.n_sources != null && { nSources: data.n_sources }),
              buoc: themBuoc(stage, data.n_sources),
              ...(Array.isArray(data.bai) && { daTim: data.bai }),
            });
          } else if (name === "delta") {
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
            stopFrame();
            bufferRef.current = data.text;
            if (!data.text) {
              buoc.length = 0;
              progress.length = 0;
              uiCards.length = 0;
              update({ text: "", daTim: [], nSources: null, buoc: [], progress: [], uiCards: [] });
            } else {
              update({ text: data.text });
            }
          } else if (name === "sources") {
            stopFrame();
            update({ text: bufferRef.current, sources: data, numbers: displayNumbers(bufferRef.current, data) });
          } else if (name === "notice") {
            update({ notice: data.text, noticeAnToan: data.an_toan || "" });
          } else if (name === "sua_the") {
            update({ suaThe: data });
          } else if (name === "clarify") {
            update({ clarify: data });
          } else if (name === "lap_lich_nhap") {
            update({ lapLichNhap: data });
          } else if (name === "lich_khung") {
            update({ lichV2: data, cauV2: {} });
          } else if (name === "lich_cau") {
            cauV2[data.id_muc] = data.cau;
            update({ cauV2: { ...cauV2 } });
          } else if (name === "lich_xong") {
            update({ soDuPhong: data.so_cau_du_phong });
          } else if (name === "lich_trinh") {
            update({ lich: data });
          } else if (name === "luu_tru") {
            update({ luuTru: data });
          } else if (name === "web") {
            update({ web: data });
          } else if (name === "ui_card" && data && typeof data === "object" && uiCards.length < 2) {
            uiCards.push(data);
            update({ uiCards: [...uiCards] });
          } else if (name === "done") {
            update({ outcome: data.outcome, tuChoiKho: data.tu_choi_kho === true });
          }
        },
      });
      update({ phase: "done" });
    } catch (failure) {
      if (failure.name === "AbortError") {
        if (stoppedRef.current === controller) {
          stopFrame();
          update({
            phase: "stopped", text: "", sources: null, numbers: null, notice: "", noticeAnToan: "",
            web: null, clarify: null, lapLichNhap: null, lich: null, luuTru: null, progress: [], lichV2: null, cauV2: null, uiCards: [],
          });
        }
        return true;
      }
      stopFrame();
      update({
        phase: "error", text: "", sources: null, numbers: null, notice: "", noticeAnToan: "",
        web: null, clarify: null, lapLichNhap: null, luuTru: null, error: failure.message, lichV2: null, cauV2: null, uiCards: [],
      });
    }
    return true;
  }

  function stop() {
    if (!pending) return;
    stoppedRef.current = abortRef.current;
    abortRef.current?.abort();
  }

  async function startNewConversation() {
    if (pending || resetting) return;
    setResetting(true);
    setResetError("");
    try {
      const response = await fetch("/api/conversation/new", { method: "POST" });
      if (!response.ok) throw new Error(String(response.status));
      needsResetRef.current = false;
      thuHoiAnhLuot();
      setTurns([]);
      setDraft("");
      onNew?.();
    } catch {
      setResetError(NEW_CONVERSATION_ERROR);
    } finally {
      setResetting(false);
    }
  }

  const giuPhien = useCallback(() => {
    needsResetRef.current = false;
  }, []);

  async function hoanTac(ma) {
    if (pending || resetting) return { ok: false, hetHieuLuc: false, cau: "Trợ lý đang trả lời — đợi xong rồi bấm lại." };
    try {
      const r = await fetch("/api/lich/hoan_tac", {
        method: "POST",
        credentials: "same-origin",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ ma }),
      });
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

  async function doiMua(ngay) {
    if (pending || resetting) return { ok: false, cau: "Trợ lý đang trả lời — đợi xong rồi bấm lại." };
    try {
      const r = await fetch("/api/lich/doi_mua", {
        method: "POST",
        credentials: "same-origin",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ ngay }),
      });
      const du = await r.json().catch(() => null);
      if (!r.ok) return { ok: false, cau: du?.error?.message || "Chưa đổi được buổi mưa — thử lại sau." };
      if (du?.trang_thai !== "da_doi" || !du.lich) return { ok: false, cau: du?.cau || "Ngày này đã có mái che." };
      const key = ++keyRef.current;
      const nguon = Array.isArray(du.nguon) ? du.nguon : [];
      setTurns(all => [...all, {
        ...newTurn(key, `Đổi buổi mưa ngày ${ngay} sang điểm có mái che`, null, "", false),
        phase: "done",
        text: du.van_ban || du.cau,
        notice: du.notice || "",
        sources: nguon,
        numbers: new Map(nguon.map(s => [String(s.id), s.id])),
        noticeAnToan: du.an_toan || "",
        lichV2: { ...du.lich, thay_doi: du.thay_doi || [{ cau: du.cau, duoc: true }], hoan_tac: du.hoan_tac || du.lich.hoan_tac || null },
        cauV2: du.cau_muc || {},
      }]);
      return { ok: true };
    } catch {
      return { ok: false, cau: "Chưa đổi được buổi mưa — kiểm tra mạng rồi thử lại." };
    }
  }

  function chonNgayNhap(turnKey, soNgay, nhan) {
    setTurns(all => {
      const coLichHienHanh = all.some(laLuotLichHienHanh);
      return all.map(t => {
        if (t.key !== turnKey || !t.lapLichNhap) return t;
        const nhap = t.lapLichNhap;
        const nextTruong = { ...(nhap.truong_mac_dinh || nhap.truong || {}), so_ngay: soNgay };
        const baseTomTat = nhap.tom_tat_khi_co_ngay || nhap.tom_tat;
        const tomTatMoi = baseTomTat ? `${nhan} · ${baseTomTat}` : nhan;
        if (nhap.can_bo_sung_khi_co_ngay) {
          const bs = nhap.bo_sung || {};
          const macDinhCu = bs.xep_nhanh?.truong_mac_dinh || {};
          return {
            ...t,
            lapLichNhap: {
              ...nhap,
              trang_thai: "can_bo_sung",
              cau_hoi: bs.ly_do || "Chọn nhanh vài chi tiết để lịch vừa với đoàn của bạn hơn:",
              truong: nextTruong,
              tom_tat: tomTatMoi,
              co_lich_cu: nhap.co_lich_cu === true || coLichHienHanh,
              bo_sung: {
                ...bs,
                xep_nhanh: {
                  ...(bs.xep_nhanh || {}),
                  nhan: bs.xep_nhanh?.nhan || "Xếp nhanh ngay",
                  truong_mac_dinh: { ...macDinhCu, so_ngay: soNgay },
                },
              },
            },
          };
        }
        return {
          ...t,
          lapLichNhap: {
            ...nhap,
            trang_thai: "san_sang",
            cau_hoi: "",
            truong: nextTruong,
            tom_tat: tomTatMoi,
            tinh_chinh: Array.isArray(nhap.tinh_chinh_khi_co_ngay) ? nhap.tinh_chinh_khi_co_ngay : (nhap.tinh_chinh || []),
            co_lich_cu: nhap.co_lich_cu === true || coLichHienHanh,
          },
        };
      });
    });
  }

  return { turns, draft, setDraft, pending, resetting, resetError, ask, stop, startNewConversation, hoanTac, doiMua, chonNgayNhap, giuPhien };
}

export function TrangTroLy({ chat, onEditPlan, tinhNang = {}, hoiAnh = false }) {
  const anh = !!tinhNang.anh;
  return (
    <div className="khung tro-ly-trang">
      <h1 className="sr-only">Trợ lý Huế</h1>
      <div className="tl-cot">
        <aside className="tl-ben" aria-label="Thông tin trợ lý">
          <section className="tl-hop">
            <h2>Trợ lý làm được gì</h2>
            <ul className="tl-lam">
              <li>Giải đáp về văn hoá, di tích, ẩm thực, lễ hội và đi lại ở Huế kèm nguồn tham khảo.</li>
              {(tinhNang.lich_trinh_bieu_mau || tinhNang.len_ke_hoach_v2) && <li><a href="#/len-ke-hoach">Xếp lịch</a> theo số ngày và sở thích.</li>}
              <li>Gợi ý khách sạn, homestay theo khu vực và ngân sách.</li>
              {tinhNang.thoi_tiet && <li>Xem dự báo thời tiết Huế 7 ngày tới.</li>}
            </ul>
          </section>
        </aside>

        <section className="tl-chat" aria-label="Khung trò chuyện">
          <div className="tl-chat-dau">
            <div className="tl-chat-dau-trai">
              <span className="tra-av" aria-hidden="true">
                <Sparkles size={19} />
              </span>
              <span>
                <b>Trợ lý Huế</b>
                <small>Hỏi đáp văn hoá, ẩm thực &amp; lên lịch trình Huế</small>
              </span>
            </div>
            {chat.turns.length > 0 && (
              <button
                type="button"
                onClick={chat.startNewConversation}
                disabled={chat.pending || chat.resetting}
                className="new-chat new-chat-dau"
              >
                <RotateCcw size={14} aria-hidden="true" />
                Cuộc trò chuyện mới
              </button>
            )}
          </div>
          <ChatView chat={chat} idPrefix="trang" suggestions={GOI_Y} onEditPlan={onEditPlan} anh={anh} nhacAnh={hoiAnh} anNutMoiTren />
        </section>
      </div>
    </div>
  );
}

export function laLuotLichHienHanh(t) {
  return t.phase === "done" && Boolean(t.lichV2) && !(Array.isArray(t.lichV2.thay_doi) && t.lichV2.thay_doi.length > 0 && !t.lichV2.thay_doi.some(d => d.duoc));
}

export function ChatView({ chat, idPrefix, suggestions = [], onEditPlan, anh = false, nhacAnh = false, anNutMoiTren = false }) {
  const { turns, draft, setDraft, pending, resetting, resetError, ask, stop, startNewConversation, chonNgayNhap } = chat;
  const lastTurnRef = useRef(null);
  const queryRef = useRef(null);
  const hoiAnhRef = useRef(null);
  const submittedAtRef = useRef(0);
  const [zoom, setZoom] = useState(null);
  const queryId = `${idPrefix}-query`;

  useEffect(() => {
    lastTurnRef.current?.scrollIntoView({ block: "start", behavior: reducedMotion() ? "auto" : "smooth" });
  }, [turns.length]);

  const cuoi = turns[turns.length - 1];
  const suaXong = cuoi?.phase === "done" && (cuoi.lichV2?.thay_doi || []).length > 0;
  useEffect(() => {
    if (suaXong) lastTurnRef.current?.scrollIntoView({ block: "start", behavior: reducedMotion() ? "auto" : "smooth" });
  }, [cuoi?.key, suaXong]);

  // Textarea tự giãn chiều cao theo nội dung
  useEffect(() => {
    const el = queryRef.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${Math.min(el.scrollHeight, 140)}px`;
  }, [draft]);

  function submit(event) {
    event.preventDefault();
    if (pending || resetting) return;
    if (hoiAnhRef.current.gui()) return;
    if (!draft.trim()) return;
    submittedAtRef.current = Date.now();
    ask(draft);
    setDraft("");
  }

  function onQueryKeyDown(event) {
    if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) submit(event);
  }

  const hoiAnh = useHoiBangAnh({
    bat: anh,
    draft,
    disabled: pending || resetting,
    onAsk: (query, hienThi) => { ask(query, { hienThi }); setDraft(""); },
    onGoTen: () => queryRef.current?.focus(),
    nhacChonAnh: nhacAnh && turns.length === 0,
  });
  hoiAnhRef.current = hoiAnh;

  const prevTurnsLenRef = useRef(turns.length);
  useEffect(() => {
    if (prevTurnsLenRef.current > 0 && turns.length === 0) hoiAnhRef.current?.xoa();
    prevTurnsLenRef.current = turns.length;
  }, [turns.length]);

  const viTriLichHienHanh = turns.findLastIndex(laLuotLichHienHanh);
  const coLichHienHanh = viTriLichHienHanh !== -1;

  return (
    <div
      className={`chat-view${hoiAnh.dragOver ? " drag-over" : ""}`}
      onDragOver={anh ? hoiAnh.onDragOver : e => e.preventDefault()}
      onDragLeave={anh ? hoiAnh.onDragLeave : undefined}
      onDrop={anh ? hoiAnh.onDrop : e => e.preventDefault()}
    >
      {!anNutMoiTren && turns.length > 0 && (
        <div className="chat-view-top">
          <button
            type="button"
            onClick={() => { hoiAnh.xoa(); startNewConversation(); }}
            disabled={pending || resetting}
            className="new-chat"
          >
            <RotateCcw size={13} aria-hidden="true" />
            Cuộc trò chuyện mới
          </button>
        </div>
      )}

      <div className="chat-turns">
        {resetError && <p className="loi" role="alert">{resetError}</p>}
        {turns.length === 0 && !hoiAnh.the && (
          <div className="chat-chao">
            {idPrefix !== "noi" && (
              <AmbientVideo
                webmSrc={ANH_SON_MAI.emptyStateVideo.webm}
                mp4Src={ANH_SON_MAI.emptyStateVideo.mp4}
                poster={ANH_SON_MAI.emptyStateVideo.poster}
                alt="Minh họa chén trà sứ xanh, hoa sen hồng và nón lá trên khay sơn mài"
                className="chat-chao-art"
              />
            )}
            <p>Hỏi về món ăn, di tích, lễ hội, chỗ ở hay lịch trình ở Huế. Mỗi câu trả lời đều kèm nguồn tham khảo.</p>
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
              <Turn
                key={turn.key}
                turn={turn}
                turnRef={index === turns.length - 1 ? lastTurnRef : null}
                laCuoi={index === turns.length - 1}
                laLichHienHanh={index === viTriLichHienHanh}
                sauLichHienHanh={viTriLichHienHanh !== -1 && index > viTriLichHienHanh}
                coLichHienHanh={coLichHienHanh}
                chatPending={pending}
                onRetry={() => ask(turn.question, { retryKey: turn.key, truong: turn.truong, summary: turn.summary, bieuMau: turn.bieuMau, hienThi: turn.hienThi })}
                onAsk={(q, opts) => ask(q, opts)}
                onEditPlan={onEditPlan}
                onChonNgay={(soNgay, nhan) => chonNgayNhap(turn.key, soNgay, nhan)}
                onZoom={(src, title) => setZoom({ src, title })}
                gon={idPrefix === "noi"}
                truongGoc={turns.findLast(t => t.bieuMau)?.truong}
              />
            ))}
          </section>
        )}
      </div>

      <form onSubmit={submit} className="chat-form">
        {hoiAnh.the}
        {hoiAnh.kemGoiY}
        <div className={hoiAnh.nut ? "composer composer-co-nut" : "composer"}>
          {hoiAnh.nut}
          {hoiAnh.kem}
          <label htmlFor={queryId} className="sr-only">Câu hỏi về Huế</label>
          <textarea
            ref={queryRef}
            id={queryId}
            rows={1}
            value={draft}
            disabled={pending}
            maxLength={MAX_QUERY}
            aria-describedby={draft.length >= DEM_KY_TU_TU ? `${queryId}-dem` : undefined}
            onChange={event => setDraft(event.target.value)}
            onKeyDown={onQueryKeyDown}
            onPaste={hoiAnh.onPaste}
            placeholder={turns.length > 0 ? "Hỏi tiếp về Huế…" : "Bạn muốn hỏi gì về Huế?"}
          />
          {pending ? (
            <button
              type="button"
              onClick={() => {
                if (Date.now() - submittedAtRef.current < 350) return;
                stop();
              }}
              className="send send-stop"
            >
              <Square size={14} aria-hidden="true" />
              Dừng
            </button>
          ) : (
            <button type="submit" disabled={resetting} className="send">
              <Send size={14} aria-hidden="true" />
              Hỏi
            </button>
          )}
        </div>
        {draft.length >= DEM_KY_TU_TU && (
          <p id={`${queryId}-dem`} className="dem-ky-tu" aria-live="polite">
            {draft.length >= MAX_QUERY ? `Đã đủ ${MAX_QUERY} ký tự — câu dài hơn sẽ không gõ thêm được.` : `${draft.length} / ${MAX_QUERY} ký tự`}
          </p>
        )}
      </form>

      <Lightbox
        open={!!zoom}
        src={zoom?.src || null}
        alt={zoom?.title || ""}
        caption={zoom?.title || ""}
        onClose={() => setZoom(null)}
      />
    </div>
  );
}

function CopyAnswerBtn({ getText }) {
  const [copied, setCopied] = useState(false);
  async function copy() {
    try {
      await navigator.clipboard.writeText(getText());
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch { /* ignore */ }
  }
  return (
    <button type="button" className="copy-ans-btn" onClick={copy} aria-label="Sao chép câu trả lời">
      {copied ? <><Check size={13} aria-hidden="true" /> Đã chép</> : <><Copy size={13} aria-hidden="true" /> Chép</>}
    </button>
  );
}

function TypingDots({ slowText = "Đang tổng hợp thông tin…" }) {
  const [lau, setLau] = useState(false);
  useEffect(() => {
    const id = window.setTimeout(() => setLau(true), 4000);
    return () => window.clearTimeout(id);
  }, []);
  return (
    <div className="searching typing-wrap" role="status" aria-label="Đang trả lời">
      <span className="go" aria-hidden="true"><i /><i /><i /></span>
      {lau && <span className="typing-slow">{slowText}</span>}
    </div>
  );
}

function Turn({
  turn, turnRef, onRetry, onAsk, onEditPlan, onChonNgay, onZoom, gon,
  laCuoi = false, laLichHienHanh = true, sauLichHienHanh = false, coLichHienHanh = false, chatPending = false, truongGoc = null,
}) {
  const chuHien = useMemo(() => moDauWeb(turn.text, turn.web), [turn.text, turn.web]);
  const pending = PENDING.has(turn.phase);
  const chuTrim = (chuHien || "").trim();
  const chuHienThanThien = useMemo(() => {
    if (pending || chuTrim !== CAU_TU_CHOI) return chuHien;
    if (turn.web?.outcome === "chua_xac_minh") {
      return "Thông tin này thay đổi theo thời điểm nên mình chưa thể xác minh chính xác ngay lúc này.";
    }
    if (turn.web?.outcome === "khong_tin_cay") {
      return "Hiện mình chưa tìm thấy thông tin đáng tin cậy về nội dung này trong cẩm nang Huế hay trên web.";
    }
    return "Hiện mình chưa tìm thấy đủ thông tin về nội dung này trong cẩm nang Huế.";
  }, [pending, chuTrim, chuHien, turn.web?.outcome]);
  const html = useMemo(() => renderAnswerHtml(chuHienThanThien), [chuHienThanThien]);
  const coTheKsDuLieu = !turn.lichV2 && !turn.suaThe && turn.phase === "done" && !turn.lich && !turn.clarify
    && Array.isArray(turn.luuTru?.co_so) && turn.luuTru.co_so.length > 0;
  const noticeHien = coTheKsDuLieu && turn.luuTru?.nhan && typeof turn.notice === "string"
    ? turn.notice.replace(turn.luuTru.nhan, "").replace(/\s{2,}/g, " ").trim()
    : turn.notice;
  const dangGiongTuChoiKho = Boolean(chuTrim) && (CAU_TU_CHOI.startsWith(chuTrim) || chuTrim === CAU_TU_CHOI);
  // Khi đang xử lý ngầm (chưa có chữ hoặc đang stream câu từ chối kho tạm), giữ 3 dấu chấm để không nhấp nháy/lộ 2 tầng mâu thuẫn
  const anBongBongTam = pending && (!chuTrim || dangGiongTuChoiKho);
  const coBongBong = !anBongBongTam && Boolean(chuHien || noticeHien || turn.noticeAnToan || (turn.sources?.length > 0) || (turn.luuTru?.co_so?.length > 0) || (turn.luuTru?.ung_vien?.length > 0));
  const answerRef = useRef(null);

  // Tối ưu: CHỈ chạy trangTriTraLoi khi streaming đã xong (!pending), tránh quét toàn DOM mỗi frame stream
  useEffect(() => {
    if (!pending && answerRef.current) trangTriTraLoi(answerRef.current);
  }, [html, pending]);

  const followUps = useMemo(() => (laCuoi ? goiYHoiTiep(turn) : []), [laCuoi, turn]);
  const uiCards = Array.isArray(turn.uiCards) ? turn.uiCards : [];
  const showUiCards = turn.phase === "done" && turn.outcome !== "out_of_scope" && !turn.tuChoiKho && uiCards.length > 0;
  const hasVisualTray = showUiCards && uiCards.some(c => c?.kind === "visual_evidence_tray");

  return (
    <article className="turn" ref={turnRef} data-turn={turn.key} data-phase={turn.phase}>
      <h2 className="ask">
        {turn.hienThi?.anh && (
          <button type="button" className="ask-anh-btn" onClick={() => onZoom?.(turn.hienThi.anh, "Ảnh bạn gửi")} aria-label="Phóng to ảnh đã gửi">
            <img src={turn.hienThi.anh} alt="Ảnh bạn gửi" className="ask-anh" />
          </button>
        )}
        <span>{turn.hienThi?.chu ?? turn.question}</span>
        {turn.summary && <span className="ask-chon"> · {turn.summary}</span>}
      </h2>

      <div className="tra">
        <span className="tra-av" aria-hidden="true">
          <Sparkles size={16} />
        </span>
        <div className="tra-noi">
          {anBongBongTam && (
            <TypingDots slowText={turn.bieuMau ? "Đang chuẩn bị lịch trình…" : "Đang tổng hợp thông tin…"} />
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
            <>
              <LichV2
                turn={turn}
                onEditPlan={turn.bieuMau ? onEditPlan : null}
                onAsk={laCuoi && turn.phase === "done" ? onAsk : null}
                onMo={laCuoi && turn.phase === "done" && onEditPlan ? () => onEditPlan(null, truongGoc ?? turn.truong) : null}
                gon={gon || ((turn.lichV2.thay_doi || []).length > 0 && !turn.lichV2.thay_doi.some(d => d.duoc))}
                laLichHienHanh={laLichHienHanh}
                sauLichHienHanh={sauLichHienHanh}
              />
              {laCuoi && <TinhChinhLich turn={turn} onAsk={onAsk} disabled={chatPending} />}
            </>
          )}

          {coBongBong && !turn.lichV2 && !turn.suaThe && turn.phase !== "error" && (
            <div className={`bubble${turn.outcome === "out_of_scope" || turn.tuChoiKho ? " bubble-tu-choi" : ""}`}>
              <div className={`answer${pending ? " is-streaming" : ""}`} ref={answerRef} dangerouslySetInnerHTML={{ __html: html }} />
              {!hasVisualTray && <AnhTraLoi turn={turn} />}
              <ChatKhachSan turn={turn} onZoom={onZoom} />
              {showUiCards && (
                <Suspense fallback={null}><UiCardRenderer cards={uiCards} /></Suspense>
              )}
              {turn.sources?.length > 0 && <SourceLine turn={turn} />}
              {turn.noticeAnToan && <p className="notice notice-an-toan" role="note"><Info size={15} aria-hidden="true" /><span>{turn.noticeAnToan}</span></p>}
              {noticeHien && (
                <p className="notice">
                  <Info size={15} aria-hidden="true" />
                  <span>{ghiChuCoLink(noticeHien)}</span>
                </p>
              )}
              {turn.phase === "done" && chuHienThanThien && (
                <div className="bubble-foot-bar">
                  <CopyAnswerBtn getText={() => answerRef.current?.innerText || chuHienThanThien} />
                </div>
              )}
              {followUps.length > 0 && (
                <div className="followup-row" role="group" aria-label="Gợi ý hỏi tiếp">
                  {followUps.map(q => (
                    <button key={q} type="button" className="chip chip-sm" disabled={chatPending} onClick={() => onAsk(q)}>{q}</button>
                  ))}
                </div>
              )}
            </div>
          )}

          {turn.web && turn.phase !== "error" && ["co_muc", "thien_tai"].includes(turn.web.outcome) && (
            <WebSection web={turn.web} turnKey={turn.key} />
          )}
          {HIEN_BUOC_LUC_CHO && pending && turn.progress.length > 0 && (
            <p className="progress" role="status">{turn.progress[turn.progress.length - 1]}</p>
          )}
          {turn.phase === "done" && turn.clarify && <ClarifyCard clarify={turn.clarify} onAsk={onAsk} />}
          {turn.phase === "done" && turn.lapLichNhap && (
            <LapLichTuDoCard
              key={turn.lapLichNhap.ma_nhap || turn.key}
              nhap={turn.lapLichNhap}
              onAsk={onAsk}
              onEditPlan={onEditPlan}
              onChonNgay={onChonNgay}
              pending={chatPending}
              laCuoi={laCuoi}
              coLichHienHanh={coLichHienHanh}
            />
          )}
          {turn.phase === "done" && turn.suaThe && <SuaTheCard the={turn.suaThe} onAsk={onAsk} nutMoi={laCuoi} />}
          {turn.phase === "done" && turn.suaThe && !turn.lichV2 && (
            <>{turn.noticeAnToan && <p className="notice notice-an-toan" role="note">{turn.noticeAnToan}</p>}{turn.notice && <p className="notice">{turn.notice}</p>}</>
          )}
          {turn.phase === "done" && turn.lich && !turn.lichV2 && (
            <LichExtras
              lich={turn.lich}
              truong={turn.truong}
              onAsk={onAsk}
              onEditPlan={turn.bieuMau ? onEditPlan : null}
              getText={() => vanBanLich(turn, answerRef.current?.innerText ?? "", turn.lich.ban_do || [])}
            />
          )}
          {turn.phase === "done" && turn.outcome === "out_of_scope" && (
            <div className="suggest" aria-label="Câu gợi ý">
              <p className="suggest-title">Bạn có thể hỏi, ví dụ:</p>
              {OUT_OF_SCOPE_SUGGESTIONS.map(question => <button key={question} type="button" onClick={() => onAsk(question)}>{question}</button>)}
            </div>
          )}
        </div>
      </div>
    </article>
  );
}

function WebSection({ web, turnKey }) {
  const sources = web.sources.filter(source => WEB_LINK.test(source.link));
  const html = useMemo(() => renderWebHtml(web.text), [web.text]);
  return (
    <section className="bubble web" aria-label="Thông tin bổ sung">
      <div className="answer" dangerouslySetInnerHTML={{ __html: html }} />
      {sources.length > 0 && (
        <ul className="web-src">
          {sources.map(source => (
            <li key={source.id} id={`web-${turnKey}-${source.id}`}>
              <a href={source.link} target="_blank" rel="noopener noreferrer nofollow">{source.title}</a>{" "}
              <span className="web-domain">({source.domain})</span>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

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
        <button type="button" className="retry" onClick={() => onEditPlan(lich.sua.chon, truong)}>Chỉnh lại yêu cầu</button>
      )}
      {lich.sua && !onEditPlan && !editing && <button type="button" className="retry" onClick={() => setEditing(true)}>Sửa</button>}
      {lich.sua && !onEditPlan && editing && <ClarifyCard clarify={lich.sua} initial={lich.sua.chon} onAsk={onAsk} />}
    </div>
  );
}

function MapLinks({ links }) {
  return (
    <div>
      <p className="bd-tieu-de">Bản đồ từng điểm</p>
      <ul className="map-links">
        {links.map(item => <li key={item.map_url}><a href={item.map_url} target="_blank" rel="noopener noreferrer">{item.ten}</a></li>)}
      </ul>
    </div>
  );
}

function SuaTheCard({ the, onAsk, nutMoi = false }) {
  const khong = (the.thay_doi || []).filter(d => !d.duoc);
  return (
    <div className="clarify bubble sua-the">
      {khong.length > 0 && (
        <ul className="lkh-doi">
          {khong.map((d, i) => (
            <li key={i} className={d.hoi ? "lkh-doi-hoi" : "lkh-doi-chua"}>
              {d.cau}
              {nutMoi && <NutDoi d={d} onAsk={onAsk} />}
            </li>
          ))}
        </ul>
      )}
      {Array.isArray(the.lua_chon) && the.lua_chon.length > 0 && (
        <>
          <p className="clarify-title">Bạn muốn thay <b>{the.ten_cu}</b> bằng điểm nào?</p>
          <div className="clarify-row">
            {the.lua_chon.map(c => (
              <button
                key={c.gia_tri}
                type="button"
                className={c.gia_tri === "bo" ? "retry" : "chip chip-sm"}
                onClick={() => onAsk(c.gia_tri === "bo" ? `Bỏ ${the.ten_cu}` : `Thay ${the.ten_cu} bằng ${c.nhan}`, { suaChon: { cu: the.cu, moi: c.gia_tri } })}
              >
                {c.nhan}
              </button>
            ))}
          </div>
        </>
      )}
    </div>
  );
}

function LapLichTuDoCard({ nhap, onAsk, onEditPlan, onChonNgay, pending = false, laCuoi = true, coLichHienHanh = false }) {
  const [daDung, setDaDung] = useState(false);
  const [boSung, setBoSung] = useState(() => ({
    tre_em: nhap.truong?.tre_em ?? 0,
    lon_tuoi: nhap.truong?.lon_tuoi ?? false,
    kieu_di: nhap.truong?.kieu_di || null,
    ngan_sach: nhap.truong?.ngan_sach || null,
  }));
  const khoa = pending || daDung || !laCuoi || !onAsk;
  const khoaNgay = pending || daDung || !laCuoi || !onChonNgay;
  const khoaSua = pending || daDung || !laCuoi;
  const luaChon = Array.isArray(nhap.lua_chon_ngay) ? nhap.lua_chon_ngay : [];

  if (nhap.trang_thai === "thieu_ngay") {
    return (
      <div className="clarify bubble lap-lich-nhap">
        {nhap.tom_tat && <p className="clarify-sub">Đã ghi nhận: {nhap.tom_tat}</p>}
        <p className="clarify-title">{nhap.cau_hoi || "Bạn muốn đi Huế mấy ngày? (từ 1 đến 5 ngày)"}</p>
        <div className="clarify-row">
          {luaChon.map(c => (
            <button key={c.so_ngay} type="button" className="chip chip-sm" disabled={khoaNgay}
                    onClick={() => { if (!khoaNgay) onChonNgay(c.so_ngay, c.nhan); }}>
              {c.nhan}
            </button>
          ))}
        </div>
      </div>
    );
  }

  if (nhap.trang_thai === "can_bo_sung") {
    const bs = nhap.bo_sung || {};
    const gy = bs.goi_y_nhanh || {};
    const treEmOpts = Array.isArray(gy.tre_em) ? gy.tre_em : [0, 1, 2];
    const kieuDiOpts = Array.isArray(gy.kieu_di) ? gy.kieu_di : [
      { gia_tri: "nhe_nhang", nhan: "Nhẹ nhàng" },
      { gia_tri: "can_bang", nhan: "Cân bằng" },
      { gia_tri: "kham_pha", nhan: "Khám phá nhiều" },
    ];
    const nganSachOpts = Array.isArray(gy.ngan_sach) ? gy.ngan_sach : [
      { gia_tri: "binh_dan", nhan: "1 sao / đạt chuẩn" },
      { gia_tri: "vua", nhan: "2–3 sao" },
      { gia_tri: "cao", nhan: "4–5 sao" },
      { gia_tri: "homestay", nhan: "Homestay" },
    ];

    function guiBoSung() {
      if (khoa) return;
      setDaDung(true);
      const merged = { ...(nhap.truong || {}) };
      if (boSung.tre_em != null) merged.tre_em = boSung.tre_em;
      if (boSung.lon_tuoi != null) merged.lon_tuoi = boSung.lon_tuoi;
      if (boSung.kieu_di) merged.kieu_di = boSung.kieu_di;
      if (boSung.ngan_sach) merged.ngan_sach = boSung.ngan_sach;
      if (!merged.nguoi_lon) merged.nguoi_lon = 2;
      onAsk("Lập lịch trình du lịch Huế", { truong: merged, summary: nhap.tom_tat || "", bieuMau: true });
    }

    function guiNhanh() {
      if (khoa) return;
      setDaDung(true);
      const macDinh = bs.xep_nhanh?.truong_mac_dinh || { nguoi_lon: 2, kieu_di: "can_bang", ...(nhap.truong || {}) };
      onAsk("Lập lịch trình du lịch Huế", { truong: macDinh, summary: nhap.tom_tat || "Xếp nhanh", bieuMau: true });
    }

    return (
      <div className="clarify bubble lap-lich-nhap">
        <p className="clarify-title">{bs.ly_do || "Chọn nhanh vài chi tiết để lịch vừa với đoàn của bạn hơn:"}</p>
        {nhap.tom_tat && <p className="clarify-sub">{nhap.tom_tat}</p>}
        <div className="clarify-box">
          <div className="clarify-row">
            <span>Trẻ em:</span>
            {treEmOpts.map(n => (
              <button key={n} type="button" className="chip chip-sm" disabled={khoa} aria-pressed={boSung.tre_em === n}
                      onClick={() => setBoSung(s => ({ ...s, tre_em: n }))}>
                {n === 0 ? "Không có" : `${n} trẻ em`}
              </button>
            ))}
            <button type="button" className="chip chip-sm" disabled={khoa} aria-pressed={boSung.lon_tuoi === true}
                    onClick={() => setBoSung(s => ({ ...s, lon_tuoi: !s.lon_tuoi }))}>
              Có người lớn tuổi
            </button>
          </div>
          <div className="clarify-row">
            <span>Nhịp đi:</span>
            {kieuDiOpts.map(k => (
              <button key={k.gia_tri} type="button" className="chip chip-sm" disabled={khoa} aria-pressed={boSung.kieu_di === k.gia_tri}
                      onClick={() => setBoSung(s => ({ ...s, kieu_di: s.kieu_di === k.gia_tri ? null : k.gia_tri }))}>
                {k.nhan}
              </button>
            ))}
          </div>
          <div className="clarify-row">
            <span>Chỗ ở:</span>
            {nganSachOpts.map(o => (
              <button key={o.gia_tri} type="button" className="chip chip-sm" disabled={khoa} aria-pressed={boSung.ngan_sach === o.gia_tri}
                      onClick={() => setBoSung(s => ({ ...s, ngan_sach: s.ngan_sach === o.gia_tri ? null : o.gia_tri }))}>
                {o.nhan}
              </button>
            ))}
          </div>
        </div>
        {(nhap.co_lich_cu === true || coLichHienHanh) && (
          <p className="clarify-sub">Dùng lịch mới này (sẽ thay lịch đang mở)</p>
        )}
        <div className="clarify-actions">
          <button type="button" className="btn-gold" disabled={khoa} onClick={guiBoSung}>Xếp lịch theo lựa chọn</button>
          <button type="button" className="btn-glass" disabled={khoa} onClick={guiNhanh}>{bs.xep_nhanh?.nhan || "Xếp nhanh ngay"}</button>
          {onEditPlan && (
            <button type="button" className="retry" disabled={khoaSua}
                    onClick={() => { if (!khoaSua) { setDaDung(true); onEditPlan(null, nhap.truong || {}); } }}>
              Sửa thông tin
            </button>
          )}
        </div>
      </div>
    );
  }

  const tinhChinh = Array.isArray(nhap.tinh_chinh) ? nhap.tinh_chinh : [];
  return (
    <div className="clarify bubble lap-lich-nhap">
      <p className="clarify-title">Xác nhận thông tin lịch trình</p>
      {nhap.tom_tat && <p className="clarify-sub">{nhap.tom_tat}</p>}
      {(nhap.co_lich_cu === true || coLichHienHanh) && (
        <p className="clarify-sub">Dùng lịch mới này (sẽ thay lịch đang mở)</p>
      )}
      <div className="clarify-actions">
        <button type="button" className="send" disabled={khoa}
                onClick={() => {
                  if (khoa) return;
                  setDaDung(true);
                  onAsk("Lập lịch trình du lịch Huế", { truong: nhap.truong || {}, summary: nhap.tom_tat || "", bieuMau: true });
                }}>
          Xếp lịch
        </button>
        {onEditPlan && (
          <button type="button" className="retry" disabled={khoaSua}
                  onClick={() => {
                    if (khoaSua) return;
                    setDaDung(true);
                    onEditPlan(null, nhap.truong || {});
                  }}>
            Sửa thông tin
          </button>
        )}
      </div>
      {tinhChinh.length > 0 && (
        <div className="followup-row" role="group" aria-label="Tinh chỉnh nhanh">
          {tinhChinh.map(c => (
            <button key={c.nhan} type="button" className="chip chip-sm" disabled={khoa}
                    onClick={() => {
                      if (khoa) return;
                      setDaDung(true);
                      onAsk(c.nhan, { truong: { ...(nhap.truong || {}), ...(c.truong_sua || {}) }, summary: c.nhan, bieuMau: true });
                    }}>
              {c.nhan}
            </button>
          ))}
        </div>
      )}
    </div>
  );
}

function ClarifyCard({ clarify, onAsk, initial = {} }) {
  const [chosen, setChosen] = useState(initial);
  const ready = clarify.bat_buoc.every(ten => chosen[ten]);
  const summary = clarify.truong.filter(t => chosen[t.ten]).map(t => t.lua_chon.find(c => c.gia_tri === chosen[t.ten])?.nhan).filter(Boolean).join(" · ");
  return (
    <div className="clarify bubble">
      <p className="clarify-title">Để gợi ý sát hơn, bạn chọn thêm:</p>
      {clarify.truong.map(t => (
        <fieldset key={t.ten} className="clarify-fs">
          <legend>{t.nhan}{clarify.bat_buoc.includes(t.ten) ? "" : " (không bắt buộc)"}</legend>
          <div className="clarify-row">
            {t.lua_chon.map(c => (
              <button key={c.gia_tri} type="button" className="chip chip-sm" aria-pressed={chosen[t.ten] === c.gia_tri}
                      onClick={() => setChosen(old => ({ ...old, [t.ten]: old[t.ten] === c.gia_tri ? undefined : c.gia_tri }))}>
                {c.nhan}
              </button>
            ))}
          </div>
        </fieldset>
      ))}
      <div className="clarify-actions">
        <button type="button" className="send" disabled={!ready}
                onClick={() => onAsk(clarify.cau_goc, { truong: Object.fromEntries(Object.entries(chosen).filter(([, v]) => v)), summary })}>Gửi</button>
        <button type="button" className="retry" onClick={() => onAsk(clarify.cau_goc, { truong: {}, summary: "trả lời luôn" })}>Trả lời luôn</button>
      </div>
    </div>
  );
}

function useCoSo(can) {
  const [ds, setDs] = useState(null);
  useEffect(() => {
    if (!can) return undefined;
    let con = true;
    layChoO().then(phangCoSo).catch(() => []).then(x => { if (con) setDs(x); });
    return () => { con = false; };
  }, [can]);
  return ds;
}

function khopNhomLuuTru(c, nhom) {
  if (!nhom || nhom === "tat_ca") return true;
  const hang = String(c.xep_hang || c.loai_hinh || c.nhom || "").toLowerCase();
  if (nhom === "homestay") return hang.includes("homestay") || String(c.ten || "").toLowerCase().includes("homestay");
  if (nhom === "cao") return /4|5/.test(hang);
  if (nhom === "vua") return /2|3/.test(hang);
  return true;
}

const BO_LOC_MAC_DINH = [
  { gia_tri: "tat_ca", nhan: "Tất cả" },
  { gia_tri: "cao", nhan: "4–5 sao" },
  { gia_tri: "vua", nhan: "2–3 sao" },
  { gia_tri: "homestay", nhan: "Homestay" },
];

function ChatKhachSan({ turn, onZoom }) {
  const [boLoc, setBoLoc] = useState("tat_ca");
  const ungVien = Array.isArray(turn.luuTru?.ung_vien) ? turn.luuTru.ung_vien : null;
  const tuDuLieu = Array.isArray(turn.luuTru?.co_so) && turn.luuTru.co_so.length > 0;
  const coLuuTru = !tuDuLieu && !ungVien && turn.phase === "done" && Array.isArray(turn.sources)
    && turn.sources.some(s => typeof s.bai_id === "string" && s.bai_id.startsWith("travel/services/"));
  const coSo = useCoSo(coLuuTru);

  const rawDs = ungVien
    ? ungVien
    : tuDuLieu
      ? theKhachSan(turn, [])
      : (coSo ? theKhachSan(turn, coSo) : []);

  const hasFilterPool = Boolean(ungVien && ungVien.length > 0) || Boolean(turn.luuTru?.bo_loc_nhom?.length);
  const filters = Array.isArray(turn.luuTru?.bo_loc_nhom) && turn.luuTru.bo_loc_nhom.length > 0
    ? turn.luuTru.bo_loc_nhom
    : BO_LOC_MAC_DINH;

  const filterPool = ungVien || (tuDuLieu ? turn.luuTru.co_so : rawDs);
  const dsRaw = hasFilterPool
    ? (boLoc === "tat_ca" && tuDuLieu ? (ungVien ? turn.luuTru.co_so : rawDs) : filterPool.filter(c => khopNhomLuuTru(c, boLoc))).slice(0, 5)
    : rawDs;
  const ds = [...dsRaw].sort((a, b) => Number(Boolean(b?.anh)) - Number(Boolean(a?.anh)));

  if (!rawDs.length) return null;

  const ghiChuNoiHang = tuDuLieu && turn.luuTru?.da_noi_hang ? turn.luuTru.ghi_chu_noi_hang : null;
  const nhanCu = (tuDuLieu && turn.luuTru?.nhan) || "Theo danh mục lưu trú. Xem giá và phòng còn trống trên trang đặt phòng.";

  return (
    <div className="the-ks-wrap">
      {hasFilterPool && (
        <div className="the-ks-loc" role="group" aria-label="Lọc nhanh chỗ ở">
          {filters.map(f => (
            <button key={f.gia_tri} type="button" className="chip chip-sm" aria-pressed={boLoc === f.gia_tri} onClick={() => setBoLoc(f.gia_tri)}>
              {f.nhan}
            </button>
          ))}
        </div>
      )}

      {ds.length === 0 ? (
        <p className="the-ks-nhan">Chưa có cơ sở thuộc nhóm này trong khu vực vừa chọn — bấm “Tất cả” để xem lại.</p>
      ) : (
        <div className="chat-hotels" aria-label="Chỗ ở gợi ý">
          {ds.map(c => (
            <TheKhachSan
              key={`${c.ten}|${c.dia_chi}`}
              coSo={c}
              compact
              anhMacDinh={khopNhomLuuTru(c, "homestay") ? ANH_DAI_DIEN_NHOM.homestay : ANH_DAI_DIEN_NHOM.khach_san}
              onZoomImage={onZoom}
            />
          ))}
        </div>
      )}

      {ghiChuNoiHang && <p className="the-ks-nhan">{ghiChuNoiHang}</p>}
      <p className="the-ks-nhan">{nhanCu}</p>
    </div>
  );
}

function AnhTraLoi({ turn }) {
  const ds = anhTraLoi(turn);
  if (!ds.length) return null;
  if (ds.length === 1) {
    const a = ds[0];
    return (
      <a className="anh-tra-loi" href={baiHref(a.baiId)} aria-label={`Đọc bài “${a.ten}”`}>
        <img src={`${import.meta.env.BASE_URL}anh/${a.anh}.jpg`} alt={a.ten} loading="lazy" decoding="async"
             onError={e => { e.currentTarget.closest(".anh-tra-loi").style.display = "none"; }} />
      </a>
    );
  }
  return (
    <div className="anh-tra-loi-hang">
      {ds.map(a => (
        <a key={a.baiId} className="anh-tra-loi-o" href={baiHref(a.baiId)} aria-label={`Đọc bài “${a.ten}”`}>
          <span className="anh-tra-loi-khung">
            <img src={`${import.meta.env.BASE_URL}anh/${a.anh}.jpg`} alt={a.ten} loading="lazy" decoding="async"
                 onError={e => { e.currentTarget.style.display = "none"; }} />
          </span>
          <span className="anh-tra-loi-ten">{a.ten}</span>
        </a>
      ))}
    </div>
  );
}
