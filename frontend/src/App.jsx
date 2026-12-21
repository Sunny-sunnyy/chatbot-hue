import { lazy, Suspense, useCallback, useEffect, useRef, useState } from "react";
import {
  BedDouble,
  CalendarRange,
  Compass,
  Home,
  Info,
  Map,
  Maximize2,
  MessageCircle,
  Minimize2,
  Moon,
  Sun,
  X,
} from "lucide-react";
import { ChatView, laLuotLichHienHanh, TrangTroLy, useChat } from "./chat.jsx";
import { CAU_BIEU_MAU, GOI_Y } from "./chung.jsx";
import { giamChuyenDong, useTheme } from "./hieuUng.js";
import { TrangChu } from "./TrangChu.jsx";
import { SpotlightLayer } from "./components/MotionEffects.jsx";
import { TrangChiaSeLich } from "./chiaSeLich.jsx";
import { useRoute } from "./route.js";
import { datNguonBanDo } from "./nguonBanDo.js";
import { batDoiMua, batHoanTac, batSlideDesigner, batSlideDesignerAi, batSoTay, batXuatLich, batXuatNangCao } from "./LichV2.jsx";
import { SoTay, useSoTay } from "./SoTay.jsx";
import { DaiChuDe, HoSoChuDe, LuoiChuDe, useHoSo } from "./HoSo.jsx";
import { layBanDo, layChoO } from "./duLieuCache.js";

const taiTrangBanDo = () => import("./TrangBanDo.jsx");
const TrangBanDo = lazy(taiTrangBanDo);
const TheoDoi = lazy(() => import("./TheoDoi.jsx"));
const ChoO = lazy(() => import("./ChoO.jsx").then(m => ({ default: m.ChoO })));
const CamNangLuuTru = lazy(() => import("./CamNangLuuTru.jsx"));
const GioiThieu = lazy(() => import("./GioiThieu.jsx").then(m => ({ default: m.GioiThieu })));
const KhamPha = lazy(() => import("./KhamPha.jsx").then(m => ({ default: m.KhamPha })));
const LinhVuc = lazy(() => import("./KhamPha.jsx").then(m => ({ default: m.LinhVuc })));
const Bai = lazy(() => import("./KhamPha.jsx").then(m => ({ default: m.Bai })));
const LenKeHoach = lazy(() => import("./LenKeHoach.jsx").then(m => ({ default: m.LenKeHoach })));
const LenKeHoachV2 = lazy(() => import("./LenKeHoach.jsx").then(m => ({ default: m.LenKeHoachV2 })));

const TINH_NANG_TAT = { lich_trinh_bieu_mau: false, thoi_tiet: false, anh: false, tra_web: false, ban_do_lich: false };
const TEN_DAY_DU = "Huế · Trải nghiệm văn hóa & du lịch";
const TEN_THUONG_HIEU = "Cố đô Huế";
const TEN_PHU = "Văn hóa & Du lịch";
const TEN_TRO_LY = "Trợ lý AI";

function getJson(url) {
  return fetch(url).then(r => (r.ok ? r.json() : Promise.reject(new Error(String(r.status)))));
}

function hopNhatTruongTuLich(gocTruong, lichV2) {
  const base = gocTruong && typeof gocTruong === "object" ? { ...gocTruong } : {};
  const ts = lichV2?.tham_so;
  if (!ts || typeof ts !== "object") return Object.keys(base).length ? base : null;
  delete base.di_cung;
  const out = { ...base };
  const soNgayRaw = ts.so_ngay ?? lichV2?.ngay?.length;
  if (soNgayRaw != null) {
    const s = String(soNgayRaw);
    if (["1", "2", "3", "4", "5", "6", "7", "4+"].includes(s)) out.so_ngay = s;
  }
  if (Number.isInteger(ts.nguoi_lon) && ts.nguoi_lon >= 1 && ts.nguoi_lon <= 10) out.nguoi_lon = ts.nguoi_lon;
  if (Number.isInteger(ts.tre_em) && ts.tre_em >= 0 && ts.tre_em <= 6) out.tre_em = ts.tre_em;
  if (typeof ts.lon_tuoi === "boolean") out.lon_tuoi = ts.lon_tuoi;
  if (["nhe_nhang", "can_bang", "kham_pha"].includes(ts.kieu_di)) out.kieu_di = ts.kieu_di;
  if (Array.isArray(ts.so_thich)) out.so_thich = [...ts.so_thich];
  else if (typeof ts.so_thich === "string" && ts.so_thich) out.so_thich = [ts.so_thich];
  const ngayDi = typeof ts.ngay_di === "string" && /^\d{4}-\d{2}-\d{2}$/.test(ts.ngay_di)
    ? ts.ngay_di
    : (typeof lichV2?.ngay?.[0]?.ngay_thang === "string" && /^\d{4}-\d{2}-\d{2}$/.test(lichV2.ngay[0].ngay_thang)
      ? lichV2.ngay[0].ngay_thang
      : "");
  if (ngayDi) out.ngay_di = ngayDi;
  else delete out.ngay_di;
  if (["binh_dan", "vua", "cao", "homestay"].includes(ts.ngan_sach)) out.ngan_sach = ts.ngan_sach;
  else delete out.ngan_sach;
  if (Array.isArray(ts.loai_tru) && ts.loai_tru.length) out.loai_tru = [...ts.loai_tru];
  else delete out.loai_tru;
  return out;
}

export default function App() {
  const route = useRoute();
  const { isLight, toggleTheme } = useTheme();
  const soTay = useSoTay();
  const chat = useChat({ onNew: soTay.xoa, giuPhienBanDau: route.page === "so-tay" });
  const hoSo = useHoSo();

  useEffect(() => {
    if (soTay.danY && (soTay.pha === "dang" || soTay.pha === "xong")) {
      chat.giuPhien();
    }
  }, [soTay.danY, soTay.pha, chat.giuPhien]);
  const [tinhNang, setTinhNang] = useState(TINH_NANG_TAT);
  const [daCoTinhNang, setDaCoTinhNang] = useState(false);
  const [bai, setBai] = useState(null);
  const [baiLoi, setBaiLoi] = useState("");
  const [thoiTiet, setThoiTiet] = useState(null);
  const [panelOpen, setPanelOpen] = useState(false);
  const [chatRong, setChatRong] = useState(false);
  const [planPrefill, setPlanPrefill] = useState(null);
  const xoaPlanPrefill = useCallback(() => setPlanPrefill(null), []);
  const panelRef = useRef(null);
  const noiRef = useRef(null);
  const openerRef = useRef(null);
  const daMoRef = useRef(false);
  const onTroLy = route.page === "tro-ly";
  const onTheoDoi = route.page === "theo-doi";
  const anChatNoi = onTroLy || onTheoDoi;

  const taiBai = useCallback(() => {
    setBaiLoi("");
    getJson("/api/kham_pha").then(data => setBai(data.bai)).catch(() => setBaiLoi("Chưa tải được danh sách bài."));
  }, []);

  useEffect(() => {
    getJson("/api/tinh_nang").then(t => {
      datNguonBanDo(t.ban_do); batXuatLich(t.xuat_pptx);
      batXuatNangCao(t.xuat_nang_cao); batSlideDesigner(t.slide_designer); batSlideDesignerAi(t.slide_designer_ai);
      batSoTay(t.so_tay === true ? rev => { soTay.tao(rev); window.location.hash = "#/so-tay"; } : null);
      setTinhNang(t);
    }).catch(() => setTinhNang(TINH_NANG_TAT)).finally(() => setDaCoTinhNang(true));
    taiBai();
  }, [taiBai]);

  useEffect(() => {
    if (tinhNang.thoi_tiet) getJson("/api/thoi_tiet").then(setThoiTiet).catch(() => setThoiTiet(null));
  }, [tinhNang.thoi_tiet]);

  // Hạng #10 (tối ưu 4G di động): bỏ bão prefetch bản đồ / chỗ ở lúc mới mở trang; chỉ tải theo trang hoặc khi rê chuột (`preTaiTrang`).

  useEffect(() => { if (anChatNoi) setPanelOpen(false); }, [anChatNoi]);
  useEffect(() => { batHoanTac(chat.hoanTac); batDoiMua(chat.doiMua); }, [chat.hoanTac, chat.doiMua]);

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

    const mq = window.matchMedia("(max-width: 820px)");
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

  function askAnywhere(question) {
    if (chat.pending || chat.resetting) {
      if (!onTroLy) moKhungChat();
      return false;
    }
    chat.ask(question);
    if (!onTroLy) moKhungChat();
    return true;
  }

  function askAbout(title) {
    chat.setDraft(`Cho mình biết thêm về ${title}.`);
    if (!onTroLy) moKhungChat();
  }

  function submitPlan(truong, summary) {
    setPlanPrefill(null);
    chat.ask(CAU_BIEU_MAU, { truong, summary, bieuMau: true });
    if (!tinhNang.len_ke_hoach_v2) window.location.hash = "#/tro-ly";
  }

  const viTriGocTot = chat.turns.findLastIndex(t => t.bieuMau && t.phase === "done" && t.lichV2);
  const viTriGocCuoi = chat.turns.findLastIndex(t => t.bieuMau);
  const bieuMauMoi = viTriGocCuoi > viTriGocTot ? chat.turns[viTriGocCuoi] : null;
  const gocTurn = viTriGocTot >= 0 ? chat.turns[viTriGocTot] : null;
  const sauGoc = gocTurn ? chat.turns.slice(viTriGocTot + 1) : [];
  const suaTurn = gocTurn && sauGoc.findLast(t => t.phase === "done" && t.lichV2 && (t.lichV2.thay_doi || []).some(d => d.duoc));
  const cuoiTurn = sauGoc.findLast(t => t.phase === "done" && t.lichV2 && (t.lichV2.thay_doi || []).length > 0);
  const baoMoi = cuoiTurn && cuoiTurn !== suaTurn ? cuoiTurn.lichV2.thay_doi : null;
  const voiBao = t => (baoMoi ? {
    ...t,
    noticeAnToan: cuoiTurn.noticeAnToan || t.noticeAnToan,
    lichV2: { ...t.lichV2, thay_doi: [...(t.lichV2.thay_doi || []).filter(d => d.duoc), ...baoMoi] },
  } : t);
  const dangXepMoi = bieuMauMoi && !["done", "error", "stopped"].includes(bieuMauMoi.phase);
  const viTriSua = suaTurn ? chat.turns.indexOf(suaTurn) : -1;
  const loiXepSau = Boolean(bieuMauMoi && !dangXepMoi && gocTurn && viTriSua < viTriGocCuoi);
  const lichTot = suaTurn
    ? voiBao({
      ...suaTurn,
      key: `${suaTurn.key}-cot`,
      truong: hopNhatTruongTuLich(gocTurn.truong, suaTurn.lichV2),
      question: gocTurn.question,
      summary: gocTurn.summary,
      daSua: true,
    })
    : gocTurn
      ? voiBao({ ...gocTurn, truong: hopNhatTruongTuLich(gocTurn.truong, gocTurn.lichV2) })
      : null;
  const lichTurn = dangXepMoi
    ? bieuMauMoi
    : lichTot
      ? (loiXepSau ? { ...lichTot, canhBaoMoi: "Chưa xếp được lịch mới. Lịch trước vẫn đang dùng." } : lichTot)
      : bieuMauMoi;
  const lichRevHienHanh = chat.turns.findLast(laLuotLichHienHanh)?.lichV2?.lich_rev || null;

  function editPlan(chon, truong) {
    setPlanPrefill({ ...(tinhNang.len_ke_hoach_v2 && truong ? truong : chon) });
    setPanelOpen(false);
    if (route.page === "len-ke-hoach") {
      const form = document.querySelector("form.lc, form.form-board");
      form?.scrollIntoView({ behavior: giamChuyenDong() ? "auto" : "smooth", block: "start" });
      form?.querySelector("button, input")?.focus({ preventScroll: true });
    }
    window.location.hash = "#/len-ke-hoach";
  }

  const nav = [
    { href: "#/", ten: "Trang chủ", ngan: "Trang chủ", on: route.page === "trang-chu", Icon: Home },
    { href: "#/kham-pha", ten: "Khám phá", ngan: "Khám phá", on: ["kham-pha", "linh-vuc", "bai", "chu-de", "ho-so"].includes(route.page), Icon: Compass },
    ...(tinhNang.ban_do_lich ? [{ href: "#/ban-do", ten: "Bản đồ", ngan: "Bản đồ", on: route.page === "ban-do", Icon: Map }] : []),
    ...(tinhNang.lich_trinh_bieu_mau ? [{ href: "#/len-ke-hoach", ten: "Lên kế hoạch", ngan: "Kế hoạch", on: route.page === "len-ke-hoach" || route.page === "so-tay", Icon: CalendarRange }] : []),
    { href: "#/cho-o", ten: "Chỗ ở", ngan: "Chỗ ở", on: route.page === "cho-o" || route.page === "cam-nang", Icon: BedDouble },
    { href: "#/tro-ly", ten: TEN_TRO_LY, ngan: "Trợ lý", on: onTroLy, Icon: MessageCircle },
    { href: "#/gioi-thieu", ten: "Giới thiệu", ngan: "Giới thiệu", on: route.page === "gioi-thieu", Icon: Info },
  ];

  const preTaiTrang = useCallback(href => {
    if (href === "#/ban-do" && tinhNang.ban_do_lich) {
      taiTrangBanDo().catch(() => {});
      layBanDo().catch(() => {});
    } else if (href === "#/cho-o") {
      layChoO().catch(() => {});
    }
  }, [tinhNang.ban_do_lich]);

  // Thanh đáy điện thoại giữ Trang chủ, Khám phá, Bản đồ, Trợ lý (giữa), Kế hoạch, Chỗ ở; Giới thiệu nằm ngay thanh trên cạnh nút Sáng/Tối.
  const navDuoiTruoc = nav.filter(x => ["#/", "#/kham-pha", "#/ban-do"].includes(x.href));
  const navDuoiSau = nav.filter(x => ["#/len-ke-hoach", "#/cho-o"].includes(x.href));

  return (
    <div className={`cong ${panelOpen ? "chat-mo" : ""}`}>
      <SpotlightLayer />
      <header className="nav-wrap">
        <nav className="nav-pill" aria-label="Điều hướng chính">
          <a className="brand" href="#/">
            <span className="brand-mark" aria-hidden="true">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
                <path d="M2 16c3-2 6 2 9 0s6 2 11 0" />
                <path d="M6 12l6-5 6 5" />
              </svg>
            </span>
            <span className="brand-title">{TEN_THUONG_HIEU}</span>
            <span className="brand-sub">{TEN_PHU}</span>
          </a>

          <div className="nav-links">
            {nav.map(item => {
              const NavIcon = item.Icon;
              return (
                <a
                  key={item.href}
                  href={item.href}
                  className="nav-btn"
                  aria-current={item.on ? "page" : undefined}
                  onMouseEnter={() => preTaiTrang(item.href)}
                  onFocus={() => preTaiTrang(item.href)}
                >
                  <NavIcon size={15} aria-hidden="true" />
                  <span>{item.ten}</span>
                </a>
              );
            })}
          </div>

          <div className="nav-right">
            <a
              href="#/gioi-thieu"
              className="nav-about-mobile"
              aria-current={route.page === "gioi-thieu" ? "page" : undefined}
            >
              <Info size={14} aria-hidden="true" />
              <span>Giới thiệu</span>
            </a>
            <button
              type="button"
              className="theme-toggle"
              aria-pressed={isLight}
              aria-label={isLight ? "Đang ở chế độ sáng — bấm để chuyển sang chế độ tối" : "Đang ở chế độ tối — bấm để chuyển sang chế độ sáng"}
              title="Chuyển chế độ Sáng / Tối"
              onClick={toggleTheme}
            >
              {isLight ? <Sun size={15} aria-hidden="true" /> : <Moon size={15} aria-hidden="true" />}
              <span>{isLight ? "Sáng" : "Tối"}</span>
            </button>
          </div>
        </nav>
      </header>

      <main className="noi-dung">
        <Suspense fallback={<div className="lkh-cho" aria-busy="true" />}>
          {route.page === "trang-chu" && (
            <TrangChu
              bai={bai}
              tinhNang={tinhNang}
              thoiTiet={thoiTiet}
              isLight={isLight}
              onAsk={askAnywhere}
              onAskAbout={askAbout}
              dai={tinhNang.ho_so_chu_de === true && tinhNang.chu_de_trang_chu === true ? <DaiChuDe hoSo={hoSo} tieuDe="Hồ sơ theo chủ đề" /> : null}
            />
          )}
          {route.page === "kham-pha" && (
            <KhamPha
              bai={bai}
              loi={baiLoi}
              onTaiLai={taiBai}
              dai={tinhNang.ho_so_chu_de === true ? <DaiChuDe hoSo={hoSo} /> : null}
            />
          )}
          {(route.page === "chu-de" || route.page === "ho-so") && daCoTinhNang && (
            tinhNang.ho_so_chu_de === true
              ? (route.page === "chu-de" ? <LuoiChuDe hoSo={hoSo} /> : <HoSoChuDe ma={route.ma} hoSo={hoSo} />)
              : <div className="khung khoi-trang"><p>Nội dung này đã được gộp gọn vào trang Khám phá. <a href="#/kham-pha">Mở trang Khám phá →</a></p></div>
          )}
          {route.page === "linh-vuc" && <LinhVuc linhVuc={route.linhVuc} bai={bai} loi={baiLoi} onTaiLai={taiBai} />}
          {route.page === "bai" && <Bai baiId={route.baiId} bai={bai} onAskAbout={askAbout} />}
          {route.page === "len-ke-hoach" && !daCoTinhNang && <div className="lkh-cho" aria-busy="true" />}
          {route.page === "len-ke-hoach" && daCoTinhNang && (
            tinhNang.len_ke_hoach_v2
              ? (
                <LenKeHoachV2
                  cauHinh={tinhNang.len_ke_hoach_v2}
                  prefill={planPrefill}
                  onPrefillConsumed={xoaPlanPrefill}
                  pending={chat.pending}
                  onSubmit={submitPlan}
                  lichTurn={lichTurn}
                  onEditPlan={editPlan}
                  onAsk={chat.pending ? null : (q, opts) => chat.ask(q, opts)}
                />
              )
              : <LenKeHoach bat={tinhNang.lich_trinh_bieu_mau} prefill={planPrefill} pending={chat.pending} onSubmit={submitPlan} />
          )}
          {route.page === "cho-o" && <ChoO khu={route.khu} />}
          {route.page === "cam-nang" && <CamNangLuuTru ma={route.ma} tuQr={Boolean(route.tuQr)} />}
          {route.page === "so-tay" && daCoTinhNang && (
            tinhNang.so_tay === true
              ? <SoTay soTay={soTay} lichRevHienHanh={lichRevHienHanh} />
              : <div className="khung"><p>Trang sổ tay chưa bật. <a href="#/len-ke-hoach">Về trang Lên kế hoạch</a></p></div>
          )}
          {route.page === "theo-doi" && (
            <Suspense fallback={<div className="khung co-than co-cho" aria-busy="true" role="status"><p className="co-cho-nhan">Đang tải trang theo dõi…</p></div>}>
              <TheoDoi />
            </Suspense>
          )}
          {route.page === "ban-do" && daCoTinhNang && (
            tinhNang.ban_do_lich
              ? (
                <Suspense fallback={<div className="khung co-than co-cho" aria-busy="true" role="status"><h1 className="co-h">Bản đồ du lịch Huế</h1><p className="co-cho-nhan">Đang mở bản đồ…</p></div>}>
                  <TrangBanDo diemId={route.diemId} onAskAbout={askAbout} />
                </Suspense>
              )
              : <div className="khung"><p>Trang bản đồ chưa bật. <a href="#/">Về trang chủ</a></p></div>
          )}
          {route.page === "chia-se" && <TrangChiaSeLich token={route.shareToken} />}
          {route.page === "gioi-thieu" && <GioiThieu tinhNang={tinhNang} daCo={daCoTinhNang} muc={route.muc} onAskAbout={askAbout} />}
          {onTroLy && <TrangTroLy chat={chat} onEditPlan={editPlan} tinhNang={tinhNang} hoiAnh={!!route.hoiAnh} />}
        </Suspense>
        </main>

      {!onTroLy && (
        <footer className="ft">
          <div className="khung ft-in">
            <span>{TEN_DAY_DU}</span>
            <nav className="ft-nav" aria-label="Liên kết chân trang">
              <a href="#/kham-pha">Khám phá</a>
              {tinhNang.ban_do_lich && <a href="#/ban-do">Bản đồ</a>}
              {tinhNang.lich_trinh_bieu_mau && <a href="#/len-ke-hoach">Lên kế hoạch</a>}
              <a href="#/cho-o">Chỗ ở</a>
              <a href="#/gioi-thieu">Giới thiệu</a>
            </nav>
          </div>
        </footer>
      )}

      {!anChatNoi && !panelOpen && (
        <button
          ref={noiRef}
          type="button"
          className="noi"
          aria-label={chat.pending ? `${TEN_TRO_LY} — đang trả lời` : TEN_TRO_LY}
          title={TEN_TRO_LY}
          aria-expanded="false"
          aria-controls="khung-tro-ly"
          onClick={moKhungChat}
        >
          <MessageCircle size={22} aria-hidden="true" />
          <span className="noi-nhan" aria-hidden="true">{TEN_TRO_LY}</span>
          {chat.pending && <span className="noi-cham" aria-hidden="true" />}
        </button>
      )}

      {!anChatNoi && panelOpen && (
        <section id="khung-tro-ly" ref={panelRef} tabIndex={-1} className={`chat${chatRong ? " chat-rong" : ""}`} role="dialog" aria-label={TEN_TRO_LY}>
          <div className="chat-dau">
            <span className="chat-ten">{TEN_TRO_LY}</span>
            <span className="flex items-center gap-1">
              <a className="chat-mo-trang" href="#/tro-ly">Mở trang đầy đủ</a>
              <button
                type="button"
                className="chat-phong"
                aria-pressed={chatRong}
                aria-label={chatRong ? "Thu gọn khung trợ lý" : "Phóng to khung trợ lý"}
                title={chatRong ? "Thu gọn" : "Phóng to"}
                onClick={() => setChatRong(v => !v)}
              >
                {chatRong ? <Minimize2 size={17} aria-hidden="true" /> : <Maximize2 size={17} aria-hidden="true" />}
              </button>
              <button
                type="button"
                className="chat-dong"
                aria-label="Đóng trợ lý"
                aria-expanded="true"
                aria-controls="khung-tro-ly"
                onClick={() => setPanelOpen(false)}
              >
                <X size={18} aria-hidden="true" />
              </button>
            </span>
          </div>
          <ChatView chat={chat} idPrefix="noi" suggestions={GOI_Y.slice(0, 3)} onEditPlan={editPlan} anh={tinhNang.anh} />
        </section>
      )}

      <nav className="td" aria-label="Điều hướng nhanh">
        {navDuoiTruoc.map(item => {
          const NavIcon = item.Icon;
          return (
            <a
              key={item.href}
              href={item.href}
              className="td-a"
              aria-current={item.on ? "page" : undefined}
              onMouseEnter={() => preTaiTrang(item.href)}
              onFocus={() => preTaiTrang(item.href)}
            >
              <NavIcon size={18} aria-hidden="true" />
              <span>{item.ngan}</span>
            </a>
          );
        })}
        <a href="#/tro-ly" className="td-giua" aria-current={onTroLy ? "page" : undefined}>
          <MessageCircle size={18} aria-hidden="true" />
          <span>Trợ lý</span>
        </a>
        {navDuoiSau.map(item => {
          const NavIcon = item.Icon;
          return (
            <a
              key={item.href}
              href={item.href}
              className="td-a"
              aria-current={item.on ? "page" : undefined}
              onMouseEnter={() => preTaiTrang(item.href)}
              onFocus={() => preTaiTrang(item.href)}
            >
              <NavIcon size={18} aria-hidden="true" />
              <span>{item.ngan}</span>
            </a>
          );
        })}
      </nav>
    </div>
  );
}
