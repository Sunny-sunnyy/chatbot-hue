import { lazy, Suspense, useCallback, useEffect, useRef, useState } from "react";
import { ChatView, laLuotLichHienHanh, TrangTroLy, useChat } from "./chat.jsx";
import { CAU_BIEU_MAU, GOI_Y } from "./chung.jsx";
import { giamChuyenDong } from "./hieuUng.js";
import { TrangChu } from "./TrangChu.jsx";
import { Bai, KhamPha, LinhVuc } from "./KhamPha.jsx";
import { LenKeHoach, LenKeHoachV2 } from "./LenKeHoach.jsx";
import { GioiThieu } from "./GioiThieu.jsx";
import { ChoO } from "./ChoO.jsx";
import { useRoute } from "./route.js";
import { datNguonBanDo } from "./nguonBanDo.js";
import { batHoanTac, batSlideDesigner, batSlideDesignerAi, batSoTay, batXuatLich, batXuatNangCao } from "./LichV2.jsx";
import { SoTay, useSoTay } from "./SoTay.jsx";
import { DaiChuDe, HoSoChuDe, LuoiChuDe, useHoSo } from "./HoSo.jsx";

const TrangBanDo = lazy(() => import("./TrangBanDo.jsx"));  // tải riêng ⇒ trang khác không tải Leaflet
const TheoDoi = lazy(() => import("./TheoDoi.jsx"));  // trang riêng của chủ dự án, không có trong menu

// Khung cổng du lịch đợt 1 (spec `docs/superpowers/specs/2026-11-06-giao-dien-cong-dot-1-design.md`; bản mẫu 2 "Sông Hương", User chọn 07/11):
// điều hướng bằng hash (D5), trợ lý nổi trên mọi trang + trang `#/tro-ly`, MỘT cuộc trò chuyện qua các trang (D8), điện thoại có thanh dưới.
// Cờ server (`/api/tinh_nang`) ⇒ mục tương ứng ẩn khi tắt.

const TINH_NANG_TAT = { lich_trinh_bieu_mau: false, thoi_tiet: false, anh: false, tra_web: false, ban_do_lich: false };
const TEN_DAY_DU = "Huế · Trải nghiệm văn hóa & du lịch";  // Q-U5 (User 07/11)
const TEN_NGAN = "Trải nghiệm Huế";
const TEN_TRO_LY = "Trợ lý Huế";

function getJson(url) {
  return fetch(url).then(r => (r.ok ? r.json() : Promise.reject(new Error(String(r.status)))));
}

export default function App() {
  const route = useRoute();
  const soTay = useSoTay();  // bản thử "Sổ tay cho chuyến đi" (công tắc server `so_tay`)
  const chat = useChat({ onNew: soTay.xoa });
  const hoSo = useHoSo();    // bản thử "Hồ sơ theo chủ đề" (công tắc server `ho_so_chu_de`)
  const [tinhNang, setTinhNang] = useState(TINH_NANG_TAT);
  const [daCoTinhNang, setDaCoTinhNang] = useState(false);  // H1: chưa biết cờ ⇒ trang Lên kế hoạch giữ chỗ (không vẽ biểu mẫu cũ rồi đổi — C đo CLS 0,22)
  const [bai, setBai] = useState(null);
  const [baiLoi, setBaiLoi] = useState("");
  const [thoiTiet, setThoiTiet] = useState(null);
  const [panelOpen, setPanelOpen] = useState(false);
  const [chatRong, setChatRong] = useState(false);
  const [planPrefill, setPlanPrefill] = useState(null);
  const panelRef = useRef(null);
  const noiRef = useRef(null);
  const openerRef = useRef(null);
  const daMoRef = useRef(false);
  const onTroLy = route.page === "tro-ly";

  const taiBai = useCallback(() => {
    setBaiLoi("");
    getJson("/api/kham_pha").then(data => setBai(data.bai)).catch(() => setBaiLoi("Chưa tải được danh sách bài."));
  }, []);

  useEffect(() => {
    getJson("/api/tinh_nang").then(t => {
      datNguonBanDo(t.ban_do); batXuatLich(t.xuat_pptx);
      batXuatNangCao(t.xuat_nang_cao); batSlideDesigner(t.slide_designer); batSlideDesignerAi(t.slide_designer_ai);
      // nút ở thẻ lịch: dựng lại sổ tay từ lịch MỚI NHẤT của cuộc rồi sang trang đọc (lịch có thể vừa được sửa bằng lời)
      batSoTay(t.so_tay === true ? (rev) => { soTay.tao(rev); window.location.hash = "#/so-tay"; } : null);
      setTinhNang(t);
    }).catch(() => setTinhNang(TINH_NANG_TAT)).finally(() => setDaCoTinhNang(true));  // lỗi ⇒ coi như mọi cờ tắt (ẩn mục)
    taiBai();
  }, [taiBai]);
  useEffect(() => {
    if (tinhNang.thoi_tiet) getJson("/api/thoi_tiet").then(setThoiTiet).catch(() => setThoiTiet(null));  // lỗi ⇒ ẩn ô, không số cũ
  }, [tinhNang.thoi_tiet]);
  useEffect(() => { if (onTroLy) setPanelOpen(false); }, [onTroLy]);
  useEffect(() => { batHoanTac(chat.hoanTac); });  // bản thử nút "Hoàn tác lần sửa này": thẻ lịch gọi hàm của cuộc trò chuyện hiện tại (mỗi lần vẽ lấy bản mới)
  useEffect(() => {
    if (!panelOpen) {
      if (daMoRef.current) {
        daMoRef.current = false;
        const opener = openerRef.current;
        openerRef.current = null;
        if (opener?.isConnected) opener.focus({ preventScroll: true });
        else if (noiRef.current?.isConnected) noiRef.current.focus({ preventScroll: true });
      }
      return undefined;
    }
    daMoRef.current = true;
    panelRef.current?.focus({ preventScroll: true });

    const mq = window.matchMedia("(max-width: 760px)");
    const prevOverflow = document.body.style.overflow;
    const syncOverflow = () => {
      document.body.style.overflow = mq.matches ? "hidden" : prevOverflow;
    };
    syncOverflow();
    mq.addEventListener("change", syncOverflow);

    const onKey = event => {
      if (event.key === "Escape") {
        setPanelOpen(false);
        return;
      }
      if (event.key === "Tab" && mq.matches && panelRef.current) {
        const focusables = [
          ...panelRef.current.querySelectorAll(
            'a[href], button:not([disabled]), textarea:not([disabled]), input:not([disabled]), select:not([disabled]), [tabindex]:not([tabindex="-1"])'
          ),
        ].filter(el => el.offsetParent !== null);
        if (focusables.length === 0) {
          event.preventDefault();
          panelRef.current.focus();
          return;
        }
        const first = focusables[0];
        const last = focusables[focusables.length - 1];
        if (event.shiftKey && (document.activeElement === first || document.activeElement === panelRef.current)) {
          event.preventDefault();
          last.focus();
        } else if (!event.shiftKey && document.activeElement === last) {
          event.preventDefault();
          first.focus();
        }
      }
    };
    window.addEventListener("keydown", onKey);
    return () => {
      window.removeEventListener("keydown", onKey);
      mq.removeEventListener("change", syncOverflow);
      document.body.style.overflow = prevOverflow;
    };
  }, [panelOpen]);

  function moKhungChat() {
    if (!panelOpen) {
      openerRef.current = document.activeElement instanceof HTMLElement ? document.activeElement : null;
      setPanelOpen(true);
    }
  }

  // Hỏi từ trang chủ / gợi ý ⇒ mở trợ lý (khung nổi; đang ở trang trợ lý thì hiện tại chỗ). Đang có lượt chạy ⇒ không gửi.
  function askAnywhere(question) {
    if (chat.pending || chat.resetting) return false;
    chat.ask(question);
    if (!onTroLy) moKhungChat();
    return true;
  }

  function askAbout(title) {
    chat.setDraft(`Cho mình biết thêm về ${title}.`);  // D11: câu điền sẵn — người dùng sửa / gửi
    if (!onTroLy) moKhungChat();
  }

  // H1 (14/11, A chốt): biểu mẫu bản 2 ⇒ lịch hiện ngay cột phải trang Lên kế hoạch (cùng lượt trong cuộc trò chuyện) — không chuyển trang;
  // biểu mẫu cũ (cờ bản 2 tắt) giữ đường cũ sang trang trợ lý
  function submitPlan(truong, summary) {
    chat.ask(CAU_BIEU_MAU, { truong, summary, bieuMau: true });
    if (!tinhNang.len_ke_hoach_v2) window.location.hash = "#/tro-ly";
  }
  // Cột lịch của trang = lịch MỚI NHẤT của cuộc (User 16/11): lượt biểu mẫu cuối, hoặc lượt sửa bằng lời ĐÃ XONG sau nó có ít nhất một thay đổi làm được
  // (`lichV2.thay_doi[].duoc`). Lượt sửa đang chạy / bị dừng / lỗi / ra thẻ chọn / không đổi được gì ⇒ không đủ điều kiện ⇒ cột giữ lịch tốt gần nhất.
  // `truong` lấy của lượt biểu mẫu: nút "Sửa — điền lại biểu mẫu" điền theo biểu mẫu gốc (không đồng bộ nút theo lời); khoá riêng để id trong cột
  // không trùng id của cùng lượt đang vẽ trong khung trợ lý.
  const viTriGocTot = chat.turns.findLastIndex(t => t.bieuMau && t.phase === "done" && t.lichV2);
  const viTriGocCuoi = chat.turns.findLastIndex(t => t.bieuMau);
  const bieuMauMoi = viTriGocCuoi > viTriGocTot ? chat.turns[viTriGocCuoi] : null;
  const gocTurn = viTriGocTot >= 0 ? chat.turns[viTriGocTot] : null;
  const sauGoc = gocTurn ? chat.turns.slice(viTriGocTot + 1) : [];
  const suaTurn = gocTurn && sauGoc.findLast(t => t.phase === "done" && t.lichV2 && (t.lichV2.thay_doi || []).some(d => d.duoc));
  // Lượt sửa XONG mới nhất mà KHÔNG áp được gì (mọi dòng là "Chưa làm…" / "Không đổi được…") đứng sau bản lịch đang hiện: lịch giữ nguyên nhưng cột
  // phải nói điều đó — khối báo của cột = các dòng "Đã…" của bản lịch đang hiện + dòng báo của lượt mới này (thay dòng "Chưa làm" đã cũ của lượt trước;
  // lượt đo trình duyệt 21/11: người chỉ nhìn trang không biết lệnh "thêm…" chưa được làm).
  const cuoiTurn = sauGoc.findLast(t => t.phase === "done" && t.lichV2 && (t.lichV2.thay_doi || []).length > 0);
  const baoMoi = cuoiTurn && cuoiTurn !== suaTurn ? cuoiTurn.lichV2.thay_doi : null;
  // Soát khác hãng 22/11 (G4): lượt mới đó có thể mang câu an toàn bão / lũ + 112 (`noticeAnToan`) ⇒ cột — và bản in, bản chép, .ics lấy từ cột —
  // phải có câu ấy như khung chat; trước đây chỉ các dòng báo được chép sang, câu an toàn thì mất.
  const voiBao = t => (baoMoi ? { ...t, noticeAnToan: cuoiTurn.noticeAnToan || t.noticeAnToan,
                                  lichV2: { ...t.lichV2, thay_doi: [...(t.lichV2.thay_doi || []).filter(d => d.duoc), ...baoMoi] } } : t);
  const dangXepMoi = bieuMauMoi && !["done", "error", "stopped"].includes(bieuMauMoi.phase);
  const viTriSua = suaTurn ? chat.turns.indexOf(suaTurn) : -1;
  const loiXepSau = Boolean(bieuMauMoi && !dangXepMoi && gocTurn && viTriSua < viTriGocCuoi);
  const lichTot = suaTurn
    ? voiBao({ ...suaTurn, key: `${suaTurn.key}-cot`, truong: gocTurn.truong, question: gocTurn.question, summary: gocTurn.summary, daSua: true })
    : gocTurn ? voiBao(gocTurn) : null;
  // `question` + `summary` cũng của lượt biểu mẫu: dòng đầu của "Sao chép lịch" là tóm tắt biểu mẫu, không phải câu chat của lượt sửa
  const lichTurn = dangXepMoi
    ? bieuMauMoi
    : lichTot
      ? (loiXepSau ? { ...lichTot, canhBaoMoi: "Chưa xếp được lịch mới. Lịch trước vẫn đang dùng." } : lichTot)
      : bieuMauMoi;
  const lichRevHienHanh = chat.turns.findLast(laLuotLichHienHanh)?.lichV2?.lich_rev || null;

  // `chon` = lựa chọn bộ xếp đã dùng (biểu mẫu cũ); `truong` = giá trị đã gửi — biểu mẫu bản 2 điền lại từ đây (server đổi giá trị mới về trường cũ)
  function editPlan(chon, truong) {
    setPlanPrefill({ ...(tinhNang.len_ke_hoach_v2 && truong ? truong : chon) });
    setPanelOpen(false);
    // đang ở chính trang Lên kế hoạch ⇒ hash không đổi, trang không tự cuộn: nút nằm cuối lịch, biểu mẫu ở trên ngoài màn hình ⇒ bấm mà "không thấy
    // gì" (User 15/11) ⇒ cuộn tới biểu mẫu. Từ trang khác: đổi hash đã đưa về đầu trang (có biểu mẫu).
    if (route.page === "len-ke-hoach") {
      const form = document.querySelector("form.lc");
      form?.scrollIntoView({ behavior: giamChuyenDong() ? "auto" : "smooth", block: "start" });
      form?.querySelector("button, input")?.focus({ preventScroll: true });  // bàn phím / trình đọc màn hình cũng về biểu mẫu
    }
    window.location.hash = "#/len-ke-hoach";
  }

  const nav = [
    { href: "#/", ten: "Trang chủ", on: route.page === "trang-chu" },
    { href: "#/kham-pha", ten: "Khám phá", on: ["kham-pha", "linh-vuc", "bai", "chu-de", "ho-so"].includes(route.page) },
    ...(tinhNang.ban_do_lich ? [{ href: "#/ban-do", ten: "Bản đồ", on: route.page === "ban-do" }] : []),
    ...(tinhNang.lich_trinh_bieu_mau ? [{ href: "#/len-ke-hoach", ten: "Lên kế hoạch", on: route.page === "len-ke-hoach" || route.page === "so-tay" }] : []),
    { href: "#/tro-ly", ten: TEN_TRO_LY, on: onTroLy },
    { href: "#/gioi-thieu", ten: "Giới thiệu", on: route.page === "gioi-thieu" },
  ];

  // Thanh dưới ở điện thoại: bốn mục + nút tròn "Trợ lý" ở GIỮA. Có "Bản đồ" ⇒ bỏ "Giới thiệu" khỏi thanh (sáu mục làm nút tròn lệch, chữ xuống hai
  // dòng — đo 390 px 20/11); "Giới thiệu" vẫn vào được từ chân trang và trang chủ.
  const navDuoi = nav.filter(item => item.href !== "#/tro-ly" && !(tinhNang.ban_do_lich && item.href === "#/gioi-thieu"));

  return (
    <div className={`cong ${panelOpen ? "chat-mo" : ""}`}>
      <header className="hd hd-cuon">
        <div className="hd-in">
          <a className="brand" href="#/">
            <svg width="32" height="32" viewBox="0 0 32 32" aria-hidden="true">
              <circle cx="16" cy="16" r="15" fill="#FFFFFF" />
              <path d="M5 19c4-3 7 3 11 0s7 3 11 0" fill="none" stroke="#0E6B66" strokeWidth="2" strokeLinecap="round" />
              <path d="M9 14l7-6 7 6" fill="none" stroke="#0A3D40" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
            </svg>
            <span className="brand-dai">{TEN_DAY_DU}</span>
            <span className="brand-ngan">{TEN_NGAN}</span>
          </a>
          <nav className="nav" aria-label="Chính">
            {nav.map(item => (
              <a key={item.href} href={item.href} className="nav-a" aria-current={item.on ? "page" : undefined}>{item.ten}</a>
            ))}
          </nav>
        </div>
      </header>

      <main className="noi-dung">
        {route.page === "trang-chu" && <TrangChu bai={bai} tinhNang={tinhNang} thoiTiet={thoiTiet} onAsk={askAnywhere} onAskAbout={askAbout}
                                                 /* bản thử: dải hồ sơ theo chủ đề ở Trang chủ — cần CẢ công tắc hồ sơ lẫn khoá riêng `chu_de_trang_chu` (server chưa gửi) */
                                                 dai={tinhNang.ho_so_chu_de === true && tinhNang.chu_de_trang_chu === true ? <DaiChuDe hoSo={hoSo} tieuDe="Hồ sơ theo chủ đề" /> : null} />}
        {route.page === "kham-pha" && <KhamPha bai={bai} loi={baiLoi} onTaiLai={taiBai} dai={tinhNang.ho_so_chu_de === true ? <DaiChuDe hoSo={hoSo} /> : null} />}
        {(route.page === "chu-de" || route.page === "ho-so") && daCoTinhNang && (tinhNang.ho_so_chu_de === true
          ? (route.page === "chu-de" ? <LuoiChuDe hoSo={hoSo} /> : <HoSoChuDe ma={route.ma} hoSo={hoSo} />)
          : <div className="khung"><p>Trang hồ sơ theo chủ đề chưa bật. <a href="#/kham-pha">Về trang Khám phá</a></p></div>)}
        {route.page === "linh-vuc" && <LinhVuc linhVuc={route.linhVuc} bai={bai} loi={baiLoi} onTaiLai={taiBai} />}
        {route.page === "bai" && <Bai baiId={route.baiId} bai={bai} onAskAbout={askAbout} />}
        {route.page === "len-ke-hoach" && !daCoTinhNang && <div className="lkh-cho" aria-busy="true" />}
        {route.page === "len-ke-hoach" && daCoTinhNang && (
          tinhNang.len_ke_hoach_v2
            ? <LenKeHoachV2 cauHinh={tinhNang.len_ke_hoach_v2} prefill={planPrefill} pending={chat.pending} onSubmit={submitPlan}
                            lichTurn={lichTurn} onEditPlan={editPlan} onAsk={chat.pending ? null : (q, opts) => chat.ask(q, opts)} />
            : <LenKeHoach bat={tinhNang.lich_trinh_bieu_mau} prefill={planPrefill} pending={chat.pending} onSubmit={submitPlan} />
        )}
        {route.page === "cho-o" && <ChoO khu={route.khu} />}
        {route.page === "so-tay" && daCoTinhNang && (tinhNang.so_tay === true
          ? <SoTay soTay={soTay} lichRevHienHanh={lichRevHienHanh} />
          : <div className="khung"><p>Trang sổ tay chưa bật. <a href="#/len-ke-hoach">Về trang Lên kế hoạch</a></p></div>)}
        {route.page === "theo-doi" && <Suspense fallback={<div className="khung co-cho" aria-busy="true" />}><TheoDoi /></Suspense>}
        {route.page === "ban-do" && daCoTinhNang && (tinhNang.ban_do_lich
          ? <Suspense fallback={<div className="khung co-cho" aria-busy="true" />}><TrangBanDo /></Suspense>
          : <div className="khung"><p>Trang bản đồ chưa bật. <a href="#/">Về trang chủ</a></p></div>)}
        {route.page === "gioi-thieu" && <GioiThieu tinhNang={tinhNang} daCo={daCoTinhNang} muc={route.muc} />}
        {onTroLy && <TrangTroLy chat={chat} onEditPlan={editPlan} tinhNang={tinhNang} hoiAnh={!!route.hoiAnh} />}
      </main>

      {!onTroLy && (
        <footer className="ft">
          <div className="khung ft-in">
            <span>{TEN_DAY_DU}</span>
            <nav className="ft-nav" aria-label="Liên kết chân trang">
              <a href="#/kham-pha">Khám phá</a>
              {tinhNang.ban_do_lich && <a href="#/ban-do">Bản đồ</a>}
              <a href="#/cho-o">Chỗ ở</a>
              <a href="#/gioi-thieu">Giới thiệu</a>
            </nav>
          </div>
        </footer>
      )}

      {!onTroLy && !panelOpen && (
        <button ref={noiRef} type="button" className="noi" aria-expanded="false" aria-controls="khung-tro-ly" onClick={moKhungChat}>
          <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"
               aria-hidden="true"><path d="M4 5h16v11H9l-5 4z" /></svg>
          {TEN_TRO_LY}
          {chat.pending && <span className="noi-cham" aria-label="đang trả lời" />}
        </button>
      )}
      {!onTroLy && panelOpen && (
        <section id="khung-tro-ly" ref={panelRef} tabIndex={-1} className={`chat${chatRong ? " chat-rong" : ""}`} role="dialog" aria-label={TEN_TRO_LY}>
          <div className="chat-dau">
            <span className="chat-ten">{TEN_TRO_LY}</span>
            <span className="flex items-center gap-1">
              <a className="chat-mo-trang" href="#/tro-ly">Mở trang đầy đủ</a>
              <button type="button" className="chat-phong" aria-pressed={chatRong}
                      aria-label={chatRong ? "Thu gọn khung trợ lý" : "Phóng to khung trợ lý"}
                      title={chatRong ? "Thu gọn" : "Phóng to"}
                      onClick={() => setChatRong(v => !v)}>
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                  {chatRong
                    ? <path d="M4 14h6v6M20 10h-6V4M14 10l7-7M10 14l-7 7" />
                    : <path d="M15 3h6v6M9 21H3v-6M21 3l-7 7M3 21l7-7" />}
                </svg>
              </button>
              <button type="button" className="chat-dong" aria-label="Đóng trợ lý" aria-expanded="true" aria-controls="khung-tro-ly"
                      onClick={() => setPanelOpen(false)}>
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden="true">
                  <path d="M6 6l12 12M18 6L6 18" />
                </svg>
              </button>
            </span>
          </div>
          <ChatView chat={chat} idPrefix="noi" suggestions={GOI_Y.slice(0, 3)} onEditPlan={editPlan} anh={tinhNang.anh} />
        </section>
      )}

      <nav className="td" aria-label="Điều hướng nhanh">
        {navDuoi.slice(0, 2).map(item => (
          <a key={item.href} href={item.href} className="td-a" aria-current={item.on ? "page" : undefined}>{item.ten}</a>
        ))}
        <a href="#/tro-ly" className="td-giua" aria-current={onTroLy ? "page" : undefined}>{TEN_TRO_LY}</a>
        {navDuoi.slice(2).map(item => (
          <a key={item.href} href={item.href} className="td-a" aria-current={item.on ? "page" : undefined}>{item.ten}</a>
        ))}
      </nav>
    </div>
  );
}
