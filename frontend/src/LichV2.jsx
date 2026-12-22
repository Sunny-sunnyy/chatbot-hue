import { Suspense, lazy, useEffect, useLayoutEffect, useRef, useState, useSyncExternalStore } from "react";
import { BookOpen, Check, CloudRain, Copy, Download, ExternalLink, Link2, MapPin, Moon, Pencil, Sun, Sunset, ZoomIn } from "lucide-react";
import { nenLinkLich } from "./chiaSeLich.jsx";
import { boMaTrichDan } from "./markdown.js";
import { toaDoHopLe } from "./toaDo.js";
import { SourceLine } from "./SourceLine.jsx";
import { baiHref } from "./route.js";
import { anhCuaBai } from "./anhBai.js";
import { ganPhienBanMedia } from "./anh.js";
import { Lightbox } from "./Lightbox.jsx";
import { MAP_PREFIX, TheKhachSan, linkPhongHopLe } from "./TheKhachSan.jsx";

export { MAP_PREFIX, linkPhongHopLe };

const BanDoLich = lazy(() => import("./BanDoLich.jsx"));

const NHAN_BUOI_V2 = { sang: "Sáng", trua: "Trưa", chieu: "Chiều", toi: "Tối" };
const LOAI_MUC_V2 = new Set(["tham_quan", "hoat_dong_toi"]);
const NHAN_MUC_V2 = { co_the_di_lai: "có thể đi lại", kiem_lich_dien: "kiểm lịch diễn trước khi đi" };
const NHAN_LOAI_DIEM = {
  di_tich: "Di tích",
  am_thuc: "Ẩm thực",
  thien_nhien: "Thiên nhiên",
  le_hoi_nghe_thuat: "Lễ hội, nghệ thuật",
  chup_anh: "Chụp ảnh",
};
const THU_V2 = ["Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy", "Chủ nhật"];
const ANH_LICH = "/anh/lich/";
const KIEU_V2 = { nhe_nhang: "nhẹ nhàng", can_bang: "cân bằng", kham_pha: "khám phá nhiều" };
const MAU_BUOI = { sang: "sang", trua: "sang", chieu: "chieu", toi: "toi" };
const ICON_BUOI = { sang: Sun, trua: Sun, chieu: Sunset, toi: Moon };

export function anhHopLe(a) {
  return !!a && typeof a.src === "string" && a.src.startsWith(ANH_LICH) && !a.src.slice(ANH_LICH.length).includes("/");
}

function anhMucLich(m) {
  if (anhHopLe(m?.anh)) return m.anh;
  if (typeof m?.bai_id === "string") {
    const a = anhCuaBai(m.bai_id);
    if (a && !a.kc && typeof a.anh === "string") return { src: `/anh/${a.anh}.jpg` };
  }
  return null;
}

function SongNgay({ dongRef, khoa }) {
  const [d, setD] = useState("");
  useEffect(() => {
    const ul = dongRef.current;
    if (!ul || typeof ResizeObserver === "undefined") return undefined;
    const ve = () => {
      const goc = ul.getBoundingClientRect();
      const diem = [...ul.querySelectorAll(":scope > .lkh-muc")].map(li => [".lkh-cham-buoi", ".lich-anh img", ".lkh-khong-anh"]
        .map(c => li.querySelector(c)).find(e => e && e.offsetParent !== null)).filter(Boolean).map(e => {
          const b = e.getBoundingClientRect();
          return [Math.round(b.left + b.width / 2 - goc.left), Math.round(b.top + b.height / 2 - goc.top)];
        });
      if (diem.length < 2) { setD(""); return; }
      let p = `M${diem[0][0]} ${diem[0][1]}`;
      diem.slice(1).forEach(([x, y], i) => {
        const [px, py] = diem[i], w = (i % 2 ? -1 : 1) * 20, dy = y - py;
        p += ` C${px + w} ${py + dy / 3}, ${x + w} ${y - dy / 3}, ${x} ${y}`;
      });
      setD(p);
    };
    ve();
    const ro = new ResizeObserver(ve);
    ro.observe(ul);
    return () => ro.disconnect();
  }, [dongRef, khoa]);
  if (!d) return null;
  return (
    <svg className="lkh-song-ngay" aria-hidden="true">
      <path className="lkh-song-nen" d={d} pathLength="1" />
      <path className="lkh-song-chay" d={d} />
    </svg>
  );
}

function AnhLich({ anh, ten, onZoom }) {
  const [loi, setLoi] = useState(false);
  if (loi) return <span className="lkh-khong-anh" aria-hidden="true" />;
  const src = ganPhienBanMedia(`${import.meta.env.BASE_URL}${anh.src.slice(1)}`);
  const alt = anh.chu_thich ? `${ten} — ${anh.chu_thich}` : ten;
  return (
    <figure className="lich-anh">
      {onZoom ? (
        <button type="button" className="lkh-anh-zoom" onClick={() => onZoom({ src, title: ten })} aria-label={`Phóng to ảnh ${ten}`}>
          <img src={src} alt={alt} loading="lazy" decoding="async" onError={() => setLoi(true)} />
          <span className="lkh-zoom-ic" aria-hidden="true"><ZoomIn size={13} /></span>
        </button>
      ) : (
        <img src={src} alt={alt} loading="lazy" decoding="async" onError={() => setLoi(true)} />
      )}
    </figure>
  );
}

function NgayLich({ ng, turnKey, cau, xong, theoNgay, i, an, activeStopKey, onFocusStop, onZoom, coTheDoiMua = false }) {
  const dongRef = useRef(null);
  const [doiMuaTt, setDoiMuaTt] = useState({ dang: false, bao: "" });
  const duBaoNgay = theoNgay(ng.ngay);
  // Chỉ hiện chip đổi buổi mưa khi dự báo thật sự báo dòng gợi ý "Nếu mưa..." và ngày đó chưa toàn điểm trong nhà
  const coMua = duBaoNgay.some(g => /^Nếu mưa\b/i.test((g?.cau || "").trim()) && !/đều trong nhà/i.test(g?.cau || ""));

  async function bamDoiMua() {
    if (!DOI_MUA || doiMuaTt.dang) return;
    setDoiMuaTt({ dang: true, bao: "" });
    const kq = await DOI_MUA(ng.ngay);
    if (!kq.ok) setDoiMuaTt({ dang: false, bao: kq.cau || "Chưa đổi được buổi mưa." });
    else setDoiMuaTt({ dang: false, bao: "" });
  }
  const muc = ng.muc.filter(m => LOAI_MUC_V2.has(m.loai));
  return (
    <section id={`ngay-${turnKey}-${ng.ngay}`} className="lich-ngay hien" style={{ "--n": i }} aria-label={`Ngày ${ng.ngay}`}>
      <h3>
        Ngày {ng.ngay}{ng.ngay_thang ? ` · ${THU_V2[ng.thu]} ${ng.ngay_thang.split("-").reverse().join("/")}` : ""}
        {ng.chang?.length > 0 && <span className="lkh-chang">{ng.chang.join(" → ")}</span>}
      </h3>
      <div className="lkh-dong-khung">
        <SongNgay dongRef={dongRef} khoa={muc.map(m => m.id_muc).join(",")} />
        <ul className="lkh-dong" ref={dongRef}>
          {muc.map((m, k) => {
            const loai = (m.loai_diem || []).filter(x => NHAN_LOAI_DIEM[x]);
            const BuoiIcon = ICON_BUOI[m.buoi] || Sun;
            const coToaDo = toaDoHopLe(m.toa_do);
            const stopKey = m.id_muc;
            const isActive = activeStopKey === stopKey;
            const hasGmap = typeof m.map_url === "string" && m.map_url.startsWith(MAP_PREFIX);
            const anhMuc = anhMucLich(m);
            return [
              m.phut_di != null && <li key={`${m.id_muc}-di`} className="lkh-di">khoảng {m.phut_di} phút đi</li>,
              <li key={m.id_muc} data-stop-key={stopKey} className={`lkh-muc lkh-${MAU_BUOI[m.buoi] || "sang"} ${loai[0] ? `lkh-l-${loai[0]}` : ""}${isActive ? " is-active" : ""}`}
                  style={{ "--k": k }}>
                <span className="lkh-cham-buoi" aria-hidden="true">
                  <BuoiIcon size={17} />
                </span>
                {anhMuc ? <AnhLich anh={anhMuc} ten={m.ten} onZoom={onZoom} /> : <span className="lkh-khong-anh" aria-hidden="true" />}
                <div className="lkh-than">
                  <div className="lkh-buoi-hang">
                    <span className="lich-buoi">{NHAN_BUOI_V2[m.buoi] || m.buoi}{m.gio ? ` · ${m.gio}` : ""}</span>
                    {coToaDo && onFocusStop && (
                      <button type="button" className="lkh-ghim-btn" onClick={() => onFocusStop(m, ng.ngay)} title="Xem ghim trên bản đồ lịch">
                        <MapPin size={13} aria-hidden="true" />
                        <span>Bản đồ</span>
                      </button>
                    )}
                    {hasGmap && (
                      <a href={m.map_url} target="_blank" rel="noopener noreferrer" className="lkh-gmap-ic" title="Mở Google Maps" aria-label={`Mở ${m.ten} trên Google Maps`}>
                        <ExternalLink size={13} aria-hidden="true" />
                      </a>
                    )}
                  </div>
                  <span className="lich-ten">
                    {typeof m.bai_id === "string"
                      ? <a href={baiHref(m.bai_id)}>{m.ten}</a>
                      : coToaDo && onFocusStop
                        ? <button type="button" className="lkh-ten-btn" onClick={() => onFocusStop(m, ng.ngay)}>{m.ten}</button>
                        : m.ten}
                    {(m.nhan || []).filter(x => NHAN_MUC_V2[x]).map(x => <small key={x}>{NHAN_MUC_V2[x]}</small>)}
                  </span>
                  {m.ghi_chu && <span className="lkh-ghi-toi">{m.ghi_chu}</span>}
                  {loai.length > 0 && <span className="lkh-loai">{loai.map(x => <small key={x} className={`lkh-loai-${x}`}>{NHAN_LOAI_DIEM[x]}</small>)}</span>}
                  <span className="lich-cau">
                    {cau[m.id_muc] != null
                      ? <span className="lkh-cau-moi">{boMaTrichDan(cau[m.id_muc])}</span>
                      : !xong && <><span className="sr-only">đang viết…</span><span className="lkh-xuong" aria-hidden="true" /><span className="lkh-xuong lkh-ngan" aria-hidden="true" /></>}
                  </span>
                </div>
              </li>,
            ];
          })}
        </ul>
      </div>
      {an?.length > 0 && <AnUong an={an} />}
      {duBaoNgay.length > 0 && (
        <ul className="lkh-du-bao">
          {duBaoNgay.map((g, j) => <li key={j}>{g.cau}</li>)}
          {coMua && coTheDoiMua && DOI_MUA && (
            <li className="lkh-doi-mua-dong">
              <button type="button" className="chip chip-sm" disabled={doiMuaTt.dang} onClick={bamDoiMua}>
                <CloudRain size={13} aria-hidden="true" />{" "}
                {doiMuaTt.dang ? "Đang đổi sang điểm có mái che…" : "Đổi buổi này sang điểm có mái che"}
              </button>
              {doiMuaTt.bao && <span role="status"> {doiMuaTt.bao}</span>}
            </li>
          )}
        </ul>
      )}
    </section>
  );
}

const TIEN_TO_CHUA_DOI = "Mình chưa đổi được: ";
const NUT_HOP_LE = n => n && typeof n.nhan === "string" && (n.mo === "bieu_mau" || (typeof n.gui === "string" && n.gui.length > 0 && n.gui.length <= 200));
const CHON_HOP_LE = c => c && typeof c.cu === "string" && typeof c.moi === "string";

export function NutDoi({ d, onAsk = null, onMo = null }) {
  const nut = !d.duoc && Array.isArray(d.nut) ? d.nut.filter(NUT_HOP_LE).filter(n => (n.mo ? onMo : onAsk)).slice(0, 6) : [];
  if (nut.length === 0) return null;
  return (
    <span className="lkh-doi-nut">
      {nut.map(n => (n.mo
        ? <button key="mo-bieu-mau" type="button" className="chip chip-sm" onClick={() => onMo()}>{n.nhan}</button>
        : <button key={n.gui} type="button" className="chip chip-sm"
                  onClick={() => onAsk(
                    n.gui,
                    CHON_HOP_LE(n.chon)
                      ? { suaChon: { cu: n.chon.cu, moi: n.chon.moi, ...(n.chon.van_thay === true ? { van_thay: true } : {}) } }
                      : undefined
                  )}>{n.nhan}</button>))}
    </span>
  );
}

let HOAN_TAC = null;
export function batHoanTac(goi) { HOAN_TAC = typeof goi === "function" ? goi : null; }
let DOI_MUA = null;
export function batDoiMua(goi) { DOI_MUA = typeof goi === "function" ? goi : null; }
const HOAN_TAC_HOP_LE = h => h && typeof h.nhan === "string" && h.nhan.length > 0 && h.nhan.length <= 60 && typeof h.ma === "string" && /^[0-9a-f]{6,32}$/.test(h.ma);

// Đồng bộ mã hoàn tác mới nhất từ useChat và tránh lặp 2 nút giữa CotLich (#/len-ke-hoach) và ngăn chat nổi.
let MA_HOAN_TAC_HIEN_HANH = undefined;
let MA_HOAN_TAC_COT_LICH = null;
const LANG_NGHE_HOAN_TAC = new Set();
function baoHoanTacDoi() {
  for (const fn of LANG_NGHE_HOAN_TAC) fn();
}
function dangKyLangNgheHoanTac(fn) {
  LANG_NGHE_HOAN_TAC.add(fn);
  return () => LANG_NGHE_HOAN_TAC.delete(fn);
}
export function datMaHoanTacHienHanh(ma) {
  const chuan = ma === undefined ? undefined : (typeof ma === "string" && ma ? ma : null);
  if (MA_HOAN_TAC_HIEN_HANH === chuan) return;
  MA_HOAN_TAC_HIEN_HANH = chuan;
  baoHoanTacDoi();
}
function datMaHoanTacCotLich(ma) {
  const chuan = typeof ma === "string" && ma ? ma : null;
  if (MA_HOAN_TAC_COT_LICH === chuan) return;
  MA_HOAN_TAC_COT_LICH = chuan;
  baoHoanTacDoi();
}

function NutHoanTac({ hoanTac, soThayDoiDuoc = 1 }) {
  const [tt, setTt] = useState({ dang: false, loi: "", hetHieuLuc: false });
  const ariaLabel = soThayDoiDuoc > 1
    ? `Hoàn tác cả ${soThayDoiDuoc} thay đổi vừa rồi`
    : (hoanTac.nhan || "Hoàn tác lần sửa lịch vừa rồi");
  async function bam() {
    setTt({ dang: true, loi: "", hetHieuLuc: false });
    const kq = await HOAN_TAC(hoanTac.ma);
    if (!kq.ok) setTt({ dang: false, loi: kq.cau || "Chưa hoàn tác được.", hetHieuLuc: !!kq.hetHieuLuc });
  }
  return (
    <p className="lkh-hoan-tac">
      <button
        type="button"
        className="chip chip-sm"
        disabled={tt.dang || tt.hetHieuLuc}
        aria-label={ariaLabel}
        title={ariaLabel}
        onClick={bam}
      >
        {tt.dang ? "Đang hoàn tác…" : "Hoàn tác"}
      </button>
      {tt.loi && <span role="status">{tt.loi}</span>}
    </p>
  );
}

function ThayDoi({ thayDoi, onAsk, onMo = null, hoanTac = null, hienHoanTac = false }) {
  const soThayDoiDuoc = Array.isArray(thayDoi) ? thayDoi.filter(d => d.duoc).length : 0;
  return (
    <>
      <ul className="lkh-doi" aria-label="Thay đổi của lịch">
        {thayDoi.map((d, i) => {
          const cau = d.cau.replace(/^Không đổi được: /, "");
          return (
            <li key={i} className={d.duoc ? "lkh-doi-duoc" : d.hoi ? "lkh-doi-hoi" : "lkh-doi-chua"}>
              {d.duoc || d.hoi || /^Chưa làm/.test(cau) ? "" : TIEN_TO_CHUA_DOI}{cau}
              <NutDoi d={d} onAsk={onAsk} onMo={onMo} />
            </li>
          );
        })}
      </ul>
      {hienHoanTac && soThayDoiDuoc > 0 && onAsk && HOAN_TAC && HOAN_TAC_HOP_LE(hoanTac) && (
        <NutHoanTac key={hoanTac.ma} hoanTac={hoanTac} soThayDoiDuoc={soThayDoiDuoc} />
      )}
    </>
  );
}

function tinhNgayTra(ngayDi, soNgay) {
  if (!ngayDi || !Number.isFinite(soNgay) || soNgay < 1) return "";
  const d = new Date(`${ngayDi}T00:00:00`);
  if (Number.isNaN(d.getTime())) return "";
  d.setDate(d.getDate() + Math.max(1, soNgay - 1));
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}

export function TinhChinhLich({ turn, onAsk, disabled = false }) {
  const chips = turn?.phase === "done" && Array.isArray(turn?.lichV2?.tinh_chinh) ? turn.lichV2.tinh_chinh : [];
  if (!chips.length || !onAsk) return null;
  const ts = turn.lichV2?.tham_so;
  const raw = ts && typeof ts === "object" ? ts : (turn.truong || {});
  const baseTruong = {};
  const soNgayRaw = raw.so_ngay ?? turn.lichV2?.ngay?.length;
  if (soNgayRaw != null) {
    const s = String(soNgayRaw);
    if (["1", "2", "3", "4", "5", "6", "7", "4+"].includes(s)) baseTruong.so_ngay = s;
  }
  if (["thong_tha", "day_lich", "nhe_nhang", "can_bang", "kham_pha"].includes(raw.kieu_di)) baseTruong.kieu_di = raw.kieu_di;
  if (Array.isArray(raw.so_thich)) baseTruong.so_thich = [...raw.so_thich];
  else if (typeof raw.so_thich === "string" && raw.so_thich) baseTruong.so_thich = raw.so_thich;
  if (Number.isInteger(raw.nguoi_lon) && raw.nguoi_lon >= 1 && raw.nguoi_lon <= 10) baseTruong.nguoi_lon = raw.nguoi_lon;
  if (Number.isInteger(raw.tre_em) && raw.tre_em >= 0 && raw.tre_em <= 6) baseTruong.tre_em = raw.tre_em;
  if (typeof raw.lon_tuoi === "boolean") baseTruong.lon_tuoi = raw.lon_tuoi;
  if (typeof raw.ngay_di === "string" && /^\d{4}-\d{2}-\d{2}$/.test(raw.ngay_di)) baseTruong.ngay_di = raw.ngay_di;
  if (["binh_dan", "vua", "cao", "homestay"].includes(raw.ngan_sach)) baseTruong.ngan_sach = raw.ngan_sach;
  if (baseTruong.nguoi_lon == null && baseTruong.tre_em == null && baseTruong.lon_tuoi == null && raw.di_cung) baseTruong.di_cung = raw.di_cung;
  return (
    <div className="followup-row" role="group" aria-label="Tinh chỉnh nhanh lịch trình">
      <span className="followup-label">Tinh chỉnh nhanh:</span>
      {chips.map(c => (
        <button
          key={c.nhan}
          type="button"
          className="chip chip-sm"
          disabled={disabled}
          onClick={() => onAsk(c.nhan, { truong: { ...baseTruong, ...(c.truong_sua || {}) }, summary: c.nhan, bieuMau: true })}
        >
          {c.nhan}
        </button>
      ))}
    </div>
  );
}

function NutChepLink({ lich }) {
  const [daChep, setDaChep] = useState(false);
  async function chep() {
    try {
      const token = await nenLinkLich(lich);
      const url = `${window.location.origin}${window.location.pathname}#s=${token}`;
      await navigator.clipboard.writeText(url);
      setDaChep(true);
      window.setTimeout(() => setDaChep(false), 2000);
    } catch {
      setDaChep(false);
    }
  }
  return (
    <button type="button" className="btn-glass lkh-nut-xuat" onClick={chep} title="Sao chép đường dẫn chia sẻ lịch trình này">
      {daChep ? <Check size={14} aria-hidden="true" /> : <Link2 size={14} aria-hidden="true" />}
      {daChep ? "Đã chép link" : "Chép link"}
    </button>
  );
}

export function LichV2({ turn, onEditPlan, gon = false, onAsk = null, onMo = null, laLichHienHanh = true, sauLichHienHanh = false, laCotLich = false }) {
  const [moRong, setMoRong] = useState(false);
  const [activeStopKey, setActiveStopKey] = useState(null);
  const [zoom, setZoom] = useState(null);
  const lichRootRef = useRef(null);
  const lich = turn.lichV2;
  const maHoanTacHienHanh = useSyncExternalStore(dangKyLangNgheHoanTac, () => MA_HOAN_TAC_HIEN_HANH);
  const maHoanTacCotLich = useSyncExternalStore(dangKyLangNgheHoanTac, () => MA_HOAN_TAC_COT_LICH);
  const coDuoc = Array.isArray(lich.thay_doi) && lich.thay_doi.some(d => d.duoc);
  const coHoanTacHopLe = laLichHienHanh && coDuoc && Boolean(onAsk) && Boolean(HOAN_TAC) && HOAN_TAC_HOP_LE(lich.hoan_tac);
  const conMoi = maHoanTacHienHanh === undefined || maHoanTacHienHanh === lich.hoan_tac?.ma;
  const duDieuKienHoanTac = coHoanTacHopLe && conMoi;
  const hienHoanTac = duDieuKienHoanTac && (laCotLich || maHoanTacCotLich !== lich.hoan_tac?.ma);
  const maDangKyCotLich = laCotLich && duDieuKienHoanTac ? lich.hoan_tac.ma : null;

  useLayoutEffect(() => {
    if (!maDangKyCotLich) return undefined;
    datMaHoanTacCotLich(maDangKyCotLich);
    return () => {
      if (MA_HOAN_TAC_COT_LICH === maDangKyCotLich) datMaHoanTacCotLich(null);
    };
  }, [maDangKyCotLich]);

  if (gon && !moRong && Array.isArray(lich.thay_doi) && lich.thay_doi.length > 0) {
    return (
      <div className="bubble lich-v2 lkh-gon">
        {turn.noticeAnToan && <p className="notice notice-an-toan" role="note">{turn.noticeAnToan}</p>}
        <ThayDoi thayDoi={lich.thay_doi} onAsk={onAsk} onMo={onMo} hoanTac={lich.hoan_tac} hienHoanTac={hienHoanTac} />
        <p className="lkh-gon-dan">{coDuoc ? "Lịch đã cập nhật theo các thay đổi trên. " : ""}
          <button type="button" className="lkh-gon-nut" onClick={() => setMoRong(true)}>Xem cả lịch</button></p>
      </div>
    );
  }

  const cau = turn.cauV2 || {};
  const xong = turn.phase === "done";
  const ts = lich.tham_so || {};
  const banDo = lich.ngay.some(ng => ng.muc.some(m => toaDoHopLe(m.toa_do)))
    ? lich.ngay.flatMap(ng => ng.muc.filter(m => m.loai === "tham_quan" || m.loai === "hoat_dong_toi")
        .filter(m => typeof m.map_url === "string" && m.map_url.startsWith(MAP_PREFIX))
        .map((m, i) => ({
          id_muc: m.id_muc,
          ten: m.ten,
          map_url: m.map_url,
          ngay: ng.ngay,
          buoi: m.buoi,
          gio: m.gio,
          bai_id: m.bai_id,
          anh: anhMucLich(m)?.src || null,
          thu_tu: i + 1,
          toa_do: m.toa_do,
        })))
    : [];

  const theoNgay = n => lich.ghi_chu.filter(g => g.ngay === n);
  const chung = lich.ghi_chu.filter(g => g.ngay == null);
  const ngayDau = lich.ngay[0];
  const diCung = [ts.nguoi_lon ? `${ts.nguoi_lon} người lớn` : null, ts.tre_em ? `${ts.tre_em} trẻ em` : null, ts.lon_tuoi ? "có người lớn tuổi" : null]
    .filter(Boolean).join(" · ");
  const boHieu = new RegExp("^M\\u00ecnh hi\\u1ec3u:\\s*", "i");
  const hieuSach = String(lich.minh_hieu || "")
    .replaceAll("**", "")
    .replace(boHieu, "")
    .replace(/\s*—\s*sai thì bấm Sửa\.?$/, ".");
  const ngayNhan = ts.ngay_di || "";
  const ngayTra = tinhNgayTra(ngayNhan, lich.ngay.length);
  const soNguoi = (ts.nguoi_lon || 0) + (ts.tre_em || 0);

  function chonDiemTuLich(m) {
    setActiveStopKey(m.id_muc);
    const bdEl = lichRootRef.current?.querySelector(".bd");
    if (!bdEl) return;
    const isSticky = typeof getComputedStyle === "function" && getComputedStyle(bdEl).position === "sticky";
    const rect = bdEl.getBoundingClientRect();
    if (!isSticky || rect.top < 0 || rect.top > window.innerHeight * 0.6) {
      bdEl.scrollIntoView({ behavior: "smooth", block: "center" });
    }
  }

  function chonDiemTuBanDo(item) {
    const key = item.id_muc || `${item.ngay}-${item.thu_tu}`;
    setActiveStopKey(key);
    const stops = lichRootRef.current?.querySelectorAll("[data-stop-key]") || [];
    for (const el of stops) {
      if (el.getAttribute("data-stop-key") === key) {
        el.scrollIntoView({ behavior: "smooth", block: "center" });
        break;
      }
    }
  }

  return (
    <div className="bubble lich-v2" ref={lichRootRef}>
      {turn.noticeAnToan && <p className="notice notice-an-toan" role="note">{turn.noticeAnToan}</p>}

      {(onEditPlan || xong) && (
        <div className="lkh-topbar">
          {onEditPlan ? (
            <button type="button" className="btn-glass lkh-nut-sua-dau" onClick={() => onEditPlan(null, turn.truong)}>
              <Pencil size={14} aria-hidden="true" />
              Chỉnh lại yêu cầu
            </button>
          ) : <span />}
          {xong && (
            <div className="lkh-topbar-actions">
              <LuuLich getText={() => vanBanLich(turn, boMaTrichDan(turn.text || ""), banDo)} />
              <NutChepLink lich={lich} />
              {laLichHienHanh ? (
                XUAT_LICH && turn.key !== "mau" && <XuatLich lichRev={lich.lich_rev} />
              ) : (
                <p className="lkh-lich-cu">
                  {sauLichHienHanh ? "Lịch chưa thay đổi — dùng nút xuất ở lịch phía trên" : "Lịch cũ — xem lịch đang dùng ở cuối"}
                </p>
              )}
            </div>
          )}
        </div>
      )}

      <div className="lkh-cot-trai">
        {/* Gộp gọn thông tin tóm tắt đầu thẻ lịch thành 1 khối mạch lạc */}
        <div className="lkh-thanh">
          <div className="lkh-thanh-grid">
            {ngayDau?.ngay_thang && <div><small>Bắt đầu</small><b>{THU_V2[ngayDau.thu]} {ngayDau.ngay_thang.split("-").reverse().join("/")}</b></div>}
            {diCung && <div><small>Đi cùng</small><b>{diCung}</b></div>}
            <div><small>Thời gian</small><b>{lich.ngay.length} ngày{KIEU_V2[ts.kieu_di] ? ` · ${KIEU_V2[ts.kieu_di]}` : ""}</b></div>
          </div>
          {hieuSach && <p className="lich-hieu">{hieuSach}</p>}
        </div>

        {Array.isArray(lich.thay_doi) && lich.thay_doi.length > 0 && (
          <ThayDoi thayDoi={lich.thay_doi} onAsk={onAsk} onMo={onMo} hoanTac={lich.hoan_tac} hienHoanTac={hienHoanTac} />
        )}

        <section className="lkh-tong" aria-label="Tổng quan">
          <p className="lkh-tong-h">Tổng quan lộ trình</p>
          <ol>{lich.ngay.map(ng => (
            <li key={ng.ngay}>
              <a href={`#ngay-${turn.key}-${ng.ngay}`} onClick={e => {
                e.preventDefault();
                document.getElementById(`ngay-${turn.key}-${ng.ngay}`)?.scrollIntoView({ behavior: "smooth", block: "start" });
              }}>Ngày {ng.ngay}</a>{" "}
              {ng.muc.filter(m => LOAI_MUC_V2.has(m.loai)).map(m => m.ten).join(" → ")}
            </li>
          ))}</ol>
        </section>

        <div className="lkh-ngay-ds">
          {lich.ngay.map((ng, i) => (
            <NgayLich
              key={ng.ngay}
              ng={ng}
              turnKey={turn.key}
              cau={cau}
              xong={xong}
              theoNgay={theoNgay}
              i={i}
              an={(lich.an || []).filter(a => a.ngay === ng.ngay)}
              activeStopKey={activeStopKey}
              onFocusStop={chonDiemTuLich}
              onZoom={setZoom}
              coTheDoiMua={laLichHienHanh && xong && turn.key !== "mau"}
            />
          ))}
        </div>

        {chung.length > 0 && (
          <div className="lich-ghi-chu">
            <p className="font-semibold">Ghi chú của lịch</p>
            <ul>{chung.map((g, i) => <li key={i} className={`lkh-gc-${g.ma || "khac"}`}>{g.cau}</li>)}</ul>
          </div>
        )}

        {lich.o_dau ? (
          <NoiO o={lich.o_dau} ngayNhan={ngayNhan} ngayTra={ngayTra} soNguoi={soNguoi} onZoom={setZoom} />
        ) : lich.cho_o_link === true && (
          <p className="lkh-o-them"><a href="#/cho-o">Cần chỗ ở? Xem gợi ý theo khu</a>, hoặc nhắn trợ lý hạng sao / homestay bạn muốn.</p>
        )}

        {turn.sources?.length > 0 && <SourceLine turn={turn} />}
        {turn.notice && <p className="notice">{turn.notice}</p>}
      </div>

      {banDo.length > 0 && (
        <Suspense fallback={null}>
          <BanDoLich
            items={banDo}
            turnKey={turn.key}
            activeItemKey={activeStopKey}
            onSelectItem={chonDiemTuBanDo}
          />
        </Suspense>
      )}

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

const ANH_QUAN = /^quan\/[a-z0-9_]{1,40}$/;
function anhQuan(q) {
  if (typeof q.bai_id === "string") { const a = anhCuaBai(q.bai_id); return a && !a.kc ? a.anh : null; }
  return typeof q.anh === "string" && ANH_QUAN.test(q.anh) ? q.anh : null;
}

function AnUong({ an }) {
  return (
    <ul className="lkh-an" aria-label="Ăn uống gợi ý">
      {an.map(a => (
        <li key={a.bua}>
          <span className="lkh-an-h">{a.bua === "trua" ? "Ăn trưa" : "Ăn tối"} gần {a.gan}</span>
          {typeof a.ghi_chu === "string" && <span className="lkh-an-gc">{a.ghi_chu}</span>}
          {a.quan.map(q => (
            <span key={q.ten} className="lkh-an-q">
              {anhQuan(q) && (
                <img className="lkh-an-anh" src={ganPhienBanMedia(`${import.meta.env.BASE_URL}anh/${anhQuan(q)}.jpg`)} alt="" loading="lazy" decoding="async"
                     onError={e => { e.currentTarget.style.display = "none"; }} />
              )}
              {typeof q.bai_id === "string" ? <a href={baiHref(q.bai_id)}>{q.ten}</a>
                : typeof q.map_url === "string" && q.map_url.startsWith(MAP_PREFIX)
                  ? <a href={q.map_url} target="_blank" rel="noopener noreferrer">{q.ten}</a> : q.ten}
              <small>{q.loai}{q.nhan ? ` · ${q.nhan}` : ""}</small>
            </span>
          ))}
        </li>
      ))}
    </ul>
  );
}

function NoiO({ o, ngayNhan = "", ngayTra = "", soNguoi = 0, onZoom = null }) {
  const ds = (o.co_so || []).filter(c => c.ten);
  if (!ds.length) return null;
  const nhanO = o.nhan || "Gợi ý theo vị trí và hạng sao. Bấm Tìm giá để kiểm tra giá phòng thực tế.";
  const nhacO = nhanO.replace(/\s*trên trang đặt phòng/giu, "");
  return (
    <section className="lkh-o" aria-label="Nơi ở gợi ý">
      <div className="lkh-o-dau">
        <div>
          <p className="lkh-o-h">Nơi ở gợi ý: khu {o.ten_khu}</p>
          {o.ly_do && <p className="lkh-o-ly">{o.ly_do}</p>}
        </div>
        {typeof o.khu === "string" && /^[a-z_]+$/.test(o.khu) && (
          <a className="btn-glass lkh-o-xem-them" href={`#/cho-o/${o.khu}`}>Xem thêm khu này →</a>
        )}
      </div>
      <div className="lkh-o-luoi">
        {ds.map(c => (
          <TheKhachSan
            key={c.ten}
            coSo={c}
            ngayNhan={ngayNhan}
            ngayTra={ngayTra}
            soNguoi={soNguoi}
            compact
            onZoomImage={onZoom ? (src, title) => onZoom({ src, title }) : null}
          />
        ))}
      </div>
      <p className="lkh-o-nhan">{nhacO}{o.nguon ? ` Nguồn: ${o.nguon}.` : ""}</p>
    </section>
  );
}

let XUAT_LICH = false;
export function batXuatLich(co) { XUAT_LICH = co === true; }
let XUAT_NANG_CAO = false;
export function batXuatNangCao(co) { XUAT_NANG_CAO = co === true; }
let SLIDE_DESIGNER = false;
export function batSlideDesigner(co) { SLIDE_DESIGNER = co === true; }
let SLIDE_DESIGNER_AI = false;
export function batSlideDesignerAi(co) { SLIDE_DESIGNER_AI = co === true; }
let MO_SO_TAY = null;
export function batSoTay(mo) { MO_SO_TAY = typeof mo === "function" ? mo : null; }

const THEME_OPTIONS = [
  ["di_san_tram", "Di sản trầm"],
  ["song_huong_xanh", "Sông Hương xanh"],
  ["co_do_hien_dai", "Cố đô hiện đại"],
];

function XuatLich({ lichRev = null }) {
  const [bao, setBao] = useState("");
  const [dang, setDang] = useState(null);
  const [themeId, setThemeId] = useState("di_san_tram");

  async function taiPptx(useAi = false) {
    if (dang) return;
    setDang(useAi ? "ai" : "fast");
    setBao(useAi ? "Đang thiết kế slide…" : "Đang tạo file PowerPoint…");
    try {
      const params = new URLSearchParams();
      if (SLIDE_DESIGNER) params.set("theme", themeId);
      if (lichRev) params.set("rev", lichRev);
      const qs = params.toString();
      const getUrl = qs ? `/api/lich/pptx?${qs}` : "/api/lich/pptx";
      const r = useAi
        ? await fetch("/api/lich/pptx", {
            method: "POST",
            credentials: "same-origin",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ theme_id: themeId, ...(lichRev ? { rev: lichRev } : {}) }),
          })
        : await fetch(getUrl, { credentials: "same-origin" });
      if (!r.ok) {
        const loi = await r.json().catch(() => null);
        setBao(loi?.error?.message || (r.status === 409
          ? "Lịch này đã cũ do bạn vừa tạo hoặc sửa lịch mới. Hãy dùng nút xuất ở lịch đang hiện ở cuối."
          : "Chưa tải được file — thử lại sau."));
        return;
      }
      const slideSource = r.headers.get("X-Slide-Source");
      const url = URL.createObjectURL(await r.blob());
      const a = document.createElement("a");
      a.href = url;
      a.download = "lich-trinh-hue.pptx";
      a.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
      if (useAi && slideSource === "code") {
        setBao("Đã tải lich-trinh-hue.pptx (bản theo mẫu).");
      } else {
        setBao("Đã tải lich-trinh-hue.pptx.");
      }
    } catch {
      setBao("Chưa tải được file — kiểm tra mạng rồi thử lại.");
    } finally {
      setDang(null);
    }
  }

  return (
    <span className="lkh-xuat">
      {SLIDE_DESIGNER && (
        <select className="lkh-theme-chon" aria-label="Phong cách slide" value={themeId} disabled={!!dang} onChange={e => setThemeId(e.target.value)}>
          {THEME_OPTIONS.map(([id, ten]) => <option key={id} value={id}>{ten}</option>)}
        </select>
      )}
      {SLIDE_DESIGNER_AI ? (
        <>
          <button type="button" className="btn-glass" disabled={!!dang} onClick={() => taiPptx(false)}>
            <Download size={14} aria-hidden="true" />
            Tải PowerPoint nhanh
          </button>
          <button type="button" className="btn-gold" disabled={!!dang} onClick={() => taiPptx(true)}>
            <Download size={14} aria-hidden="true" />
            Tải PowerPoint (.pptx)
          </button>
        </>
      ) : (
        <button type="button" className="btn-gold" disabled={!!dang} onClick={() => taiPptx(false)}>
          <Download size={14} aria-hidden="true" />
          Tải PowerPoint (.pptx)
        </button>
      )}
      {MO_SO_TAY && (
        <button type="button" className="btn-coral lkh-nut-so-tay" disabled={!!dang} onClick={() => MO_SO_TAY(lichRev)}>
          <BookOpen size={14} aria-hidden="true" />
          Mở Sổ tay (.docx)
        </button>
      )}
      {bao && <span className="lkh-xuat-bao" role="status">{bao}</span>}
    </span>
  );
}

const DONG_CUOI_LICH = "Từ Trợ lý AI — giờ mở cửa, giá vé có thể thay đổi theo thời điểm, hãy kiểm lại trước khi đi.";

export function vanBanLich(turn, answerText, items) {
  const links = items.filter(item => typeof item.map_url === "string" && item.map_url.startsWith(MAP_PREFIX));
  const diem = links.map(i => (i.ngay ? `Ngày ${i.ngay} · ${i.thu_tu}. ${i.ten}: ${i.map_url}` : `- ${i.ten}: ${i.map_url}`));
  const anToan = turn.noticeAnToan ? ["", turn.noticeAnToan] : [];
  return [
    turn.question + (turn.summary ? ` · ${turn.summary}` : ""),
    ...anToan,
    "",
    answerText.replaceAll("**", "").replace(new RegExp("^M\\u00ecnh hi\\u1ec3u:\\s*", "i"), "").replace(/\s*—\s*sai thì bấm Sửa\.?/, ".").trim(),
    ...(diem.length ? ["", "Bản đồ từng điểm:", ...diem] : []),
    "",
    DONG_CUOI_LICH,
    "",
  ].join("\n");
}

export function LuuLich({ getText }) {
  const [bao, setBao] = useState("");
  const [copied, setCopied] = useState(false);
  async function saoChep() {
    try {
      await navigator.clipboard.writeText(getText());
      setCopied(true);
      setBao("Đã sao chép");
      setTimeout(() => { setCopied(false); setBao(""); }, 2200);
    } catch {
      setBao("Không sao chép được ở trang này.");
    }
  }
  return (
    <div className="luu-lich">
      <button type="button" className="btn-glass" onClick={saoChep}>
        {copied ? <Check size={14} aria-hidden="true" /> : <Copy size={14} aria-hidden="true" />}
        {bao || "Sao chép lịch"}
      </button>
    </div>
  );
}
