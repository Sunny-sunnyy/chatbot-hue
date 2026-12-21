import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { AlertTriangle, BookOpen, Bus, ChevronRight, Clock, Download, Eye, MapPin, Moon, RotateCcw, Sun, Sunset, Ticket, Utensils } from "lucide-react";
import { anhHopLe } from "./LichV2.jsx";
import { anhCuaBai } from "./anhBai.js";
import { ganPhienBanMedia } from "./anh.js";
import { Lightbox } from "./Lightbox.jsx";
import { SourceLine } from "./SourceLine.jsx";
import { boMaTrichDan } from "./markdown.js";
import { baiHref } from "./route.js";
import { createSseParser } from "./stream.js";
import { linhVuc } from "./song/nhin.js";
import "./so_tay.css";

const KHONG_CO_LICH = "khong_co_lich";
const BAN_DAU = { pha: "chua", danY: null, muc: {}, xong: null, loi: null, revDaTao: null };

export function useSoTay() {
  const [st, setSt] = useState(BAN_DAU);
  const huy = useRef(null);
  const tao = useCallback(async (rev = null) => {
    huy.current?.abort();
    const dk = new AbortController();
    huy.current = dk;
    const revDung = typeof rev === "string" && rev ? rev : null;
    setSt({ ...BAN_DAU, pha: "dang" });
    const loi = (ma, cau) => setSt(s => ({ ...s, pha: "loi", loi: { ma, cau, rev: revDung } }));
    try {
      const url = revDung ? `/api/so_tay?rev=${encodeURIComponent(revDung)}` : "/api/so_tay";
      const r = await fetch(url, { method: "POST", credentials: "same-origin", signal: dk.signal });
      if (!r.ok) {
        const than = await r.json().catch(() => null);
        return loi(than?.error?.code || String(r.status), than?.error?.message || null);
      }
      let ket = false;
      let revThuc = revDung;
      const doc = createSseParser((ten, du) => {
        if (ten === "dan_y") {
          if (typeof du?.lich_rev === "string" && du.lich_rev) revThuc = du.lich_rev;
          setSt(s => ({ ...s, danY: du, revDaTao: revThuc }));
        } else if (ten === "muc") {
          setSt(s => ({ ...s, muc: { ...s.muc, [du.id]: du } }));
        } else if (ten === "xong") {
          ket = true;
          if (typeof du?.lich_rev === "string" && du.lich_rev) revThuc = du.lich_rev;
          setSt(s => ({ ...s, pha: "xong", xong: du, revDaTao: revThuc }));
        } else if (ten === "error") {
          ket = true;
          loi(du?.code || "loi", du?.message || null);
        }
      });
      const luong = r.body.getReader();
      const giai = new TextDecoder();
      for (;;) {
        const { done, value } = await luong.read();
        if (done) break;
        doc(giai.decode(value, { stream: true }));
      }
      if (!ket) loi("dut", null);
    } catch (e) {
      if (e.name !== "AbortError") loi("mang", null);
    }
  }, []);
  const xoa = useCallback(() => {
    huy.current?.abort();
    huy.current = null;
    setSt(BAN_DAU);
  }, []);
  return { ...st, tao, xoa };
}

const NHAN_BUOI = { sang: "Sáng", chieu: "Chiều", toi: "Tối" };
export const IC = {
  sang: Sun,
  chieu: Sunset,
  toi: Moon,
  dia_chi: MapPin,
  gio: Clock,
  ve: Ticket,
  xem: Eye,
  luu_y: AlertTriangle,
  an: Utensils,
  di_lai: Bus,
  khac: ChevronRight,
  sach: BookOpen,
};

function icNhan(nhan) {
  const n = (nhan || "").toLowerCase();
  if (n.startsWith("địa chỉ") || n.startsWith("vị trí")) return IC.dia_chi;
  if (n.startsWith("giờ") || n.startsWith("thời")) return IC.gio;
  if (n.startsWith("giá vé") || n.startsWith("vé")) return IC.ve;
  if (n.startsWith("nên xem") || n.startsWith("hoạt động")) return IC.xem;
  if (n.startsWith("lưu ý") || n.startsWith("mùa")) return IC.luu_y;
  if (n.startsWith("bữa") || n.startsWith("trưa") || n.startsWith("tối")) return IC.an;
  if (n.startsWith("đi lại") || n.startsWith("di chuyển")) return IC.di_lai;
  return IC.khac;
}

export function Net({ d, co = 18 }) {
  const Icon = d || ChevronRight;
  return <Icon size={co} aria-hidden="true" />;
}

const chuSach = chu => boMaTrichDan(String(chu ?? "")).trim();

export function NoiDungMuc({ muc, khoa, baiId, oThieu = null, duoiY = null }) {
  const nguon = (Array.isArray(muc.nguon) ? muc.nguon : []).map(s => ({ ...s, heading_path: s.heading_path || [], excerpts: s.excerpts || [] }));
  const doan = Array.isArray(muc.doan) ? muc.doan : [];
  const thieu = doan.filter(d => d.kieu === "thieu").map(d => d.nhan).filter(Boolean);
  const turnNguon = { key: khoa, sources: nguon, numbers: new Map(nguon.map(s => [String(s.id), s.id])) };
  const khoi = [];
  for (const d of doan) {
    if (d.kieu === "an_toan") khoi.push(d);
    else if (d.kieu !== "thieu") {
      const cuoi = khoi[khoi.length - 1];
      if (Array.isArray(cuoi)) cuoi.push(d); else khoi.push([d]);
    }
  }
  return (
    <>
      {khoi.map((k, n) => (Array.isArray(k)
        ? <dl key={n} className="st-dl">
            {k.map((d, i) => (
              <div key={i} className={d.nhan ? "st-d" : "st-d st-d-tron"}>
                {d.nhan && <dt><Net d={icNhan(d.nhan)} /> {d.nhan}</dt>}
                <dd>{Array.isArray(d.gach)
                  ? <ul>{d.gach.map((g, j) => <li key={j}>{chuSach(g)}{duoiY ? duoiY(d, j, nguon) : null}</li>)}</ul>
                  : chuSach(d.chu)}</dd>
              </div>
            ))}
          </dl>
        : <p key={n} className="notice notice-an-toan" role="note"><span>
            {k.nhan && !(khoi[n - 1]?.kieu === "an_toan" && khoi[n - 1].nhan === k.nhan) && <b>{k.nhan}: </b>}{chuSach(k.chu)}
            {typeof nguon.find(s => s.id === k.so?.[0])?.bai_id === "string" && <> <a href={baiHref(nguon.find(s => s.id === k.so[0]).bai_id)}>Mở bài</a></>}
          </span></p>))}
      {thieu.length > 0 && (oThieu ? oThieu(thieu, doan.filter(d => d.kieu === "thieu")) : (
        <p className="st-thieu"><Net d={IC.sach} /><span><b>Mục chưa ghi được:</b> {thieu.map(t => t[0].toLowerCase() + t.slice(1)).join(" · ")} —{" "}
          {typeof baiId === "string" ? <>xem ở <a href={baiHref(baiId)}>bài về nơi này</a>, hoặc hỏi Trợ lý.</> : "hỏi Trợ lý để biết thêm."}</span></p>
      ))}
      {muc.trang_thai === "loi" && <p className="st-muc-loi">Phần mô tả của mục này chưa viết được — bấm “Thử lại” để tải lại.</p>}
      {nguon.length > 0 && <SourceLine turn={turnNguon} />}
    </>
  );
}

export function KhungXuong() {
  return (
    <div className="st-xuong" aria-hidden="true">
      <span /><span /><span className="st-xuong-ngan" /><span /><span className="st-xuong-ngan" />
    </div>
  );
}

function anhMucSoTay(d) {
  if (anhHopLe(d?.anh)) return ganPhienBanMedia(`${import.meta.env.BASE_URL}${d.anh.src.slice(1)}`);
  if (typeof d?.bai_id === "string") {
    const a = anhCuaBai(d.bai_id);
    if (a && !a.kc && typeof a.anh === "string") return ganPhienBanMedia(`${import.meta.env.BASE_URL}anh/${a.anh}.jpg`);
  }
  return null;
}

function Muc({ d, muc, dang, onZoom }) {
  const [anhLoi, setAnhLoi] = useState(false);
  const anhSrc = anhMucSoTay(d);
  const anh = !anhLoi && anhSrc ? anhSrc : null;
  return (
    <article id={`st-${d.id}`} className={`st-muc st-muc-${d.loai}${anh ? " st-co-anh" : ""}`} data-muc={d.id}
             aria-busy={!muc && dang ? "true" : undefined}>
      {anh && (
        <figure className="st-anh">
          <button type="button" className="st-anh-zoom" onClick={() => onZoom?.({ src: anh, title: d.ten })} aria-label={`Phóng to ảnh ${d.ten}`}>
            <img src={anh} alt={d.ten} loading="lazy" decoding="async" onError={() => setAnhLoi(true)} />
          </button>
          {typeof d.bai_id === "string" && <figcaption><a href={baiHref(d.bai_id)}>Đọc cả bài về nơi này</a></figcaption>}
        </figure>
      )}
      <div className="st-muc-than">
        {d.loai === "diem" && d.buoi && (
          <p className={`st-buoi st-buoi-${d.buoi}`}><Net d={IC[d.buoi]} co={15} /> {NHAN_BUOI[d.buoi]}{d.gio ? ` · ${d.gio}` : ""}</p>
        )}
        {d.loai === "an_uong" && <p className="st-buoi st-buoi-an"><Net d={IC.an} co={15} /> Ngày {d.ngay}</p>}
        <h3 className="st-ten">{typeof d.bai_id === "string" ? <a href={baiHref(d.bai_id)}>{d.ten}</a> : d.ten}</h3>
        {muc ? <NoiDungMuc muc={muc} khoa={`st-${d.id}`} baiId={d.bai_id} />
          : dang ? <><KhungXuong /><span className="sr-only">đang viết…</span></>
          : <p className="st-muc-loi">Mục này chưa có nội dung — bấm “Thử lại” để tải lại.</p>}
      </div>
    </article>
  );
}

export function SongMucLuc({ nhom, muc, dangDoc }) {
  const khung = useRef(null);
  useEffect(() => {
    const k = khung.current, ben = k?.querySelector('[aria-current="true"]');
    if (!ben || k.scrollHeight <= k.clientHeight) return;
    k.scrollTo({ top: ben.getBoundingClientRect().top - k.getBoundingClientRect().top + k.scrollTop - k.clientHeight / 2 });
  }, [dangDoc]);
  return (
    <nav className="st-song" aria-label="Mục lục sổ tay" ref={khung}>
      {nhom.map(g => (
        <div key={g.khoa} className="st-song-nhom">
          {g.ngay != null && <p className="st-song-ngay">{g.ten}</p>}
          <ol>{g.muc.map(d => (
            <li key={d.id}>
              <a href={`#st-${d.id}`} className="st-ben" data-tt={muc[d.id] ? "xong" : "cho"} aria-current={dangDoc === d.id ? "true" : undefined}
                 onClick={e => { e.preventDefault(); document.getElementById(`st-${d.id}`)?.scrollIntoView({ behavior: "smooth", block: "start" }); }}>
                <i aria-hidden="true" />
                <span>{d.loai === "an_uong" ? "Ăn uống" : d.ten}{d.buoi && <small>{NHAN_BUOI[d.buoi]}{d.gio ? ` · ${d.gio.split("–")[0].trim()}` : ""}</small>}</span>
              </a>
            </li>
          ))}</ol>
        </div>
      ))}
    </nav>
  );
}

export function TienDo({ xong, tong, choDau = "Đang đọc lịch của bạn…" }) {
  const phan = tong ? Math.round((xong / tong) * 100) : 0;
  return (
    <div className="st-tien" role="progressbar" aria-valuemin={0} aria-valuemax={tong} aria-valuenow={xong} aria-label="Tiến độ viết">
      <div className="st-tien-song"><i style={{ width: `${phan}%` }} /><b style={{ left: `${phan}%` }} aria-hidden="true">
        <svg width="34" height="20" viewBox="0 0 34 20" aria-hidden="true"><path d="M2 9h30l-5 8H7z" fill="currentColor" /><path d="M17 9V2l8 7" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinejoin="round" /></svg>
      </b></div>
      <p className="st-tien-chu" aria-live="polite">{tong ? `Đang viết — xong ${xong} / ${tong} mục` : choDau}</p>
    </div>
  );
}

export function useBenDangDoc(ds) {
  const [dangDoc, setDangDoc] = useState(null);
  useEffect(() => {
    if (!ds.length || typeof IntersectionObserver === "undefined") return undefined;
    const qs = new IntersectionObserver(vao => {
      const thay = vao.filter(v => v.isIntersecting).sort((a, b) => a.boundingClientRect.top - b.boundingClientRect.top)[0];
      if (thay) setDangDoc(thay.target.dataset.muc);
    }, { rootMargin: "-20% 0px -60% 0px" });
    document.querySelectorAll(".st-muc").forEach(e => qs.observe(e));
    return () => qs.disconnect();
  }, [ds]);
  return dangDoc;
}

const DONG_CUOI = "Từ Trợ lý AI — giờ mở cửa, giá vé có thể thay đổi theo thời điểm, hãy kiểm lại trước khi đi.";

export function SoTay({ soTay, lichRevHienHanh = null }) {
  const { pha, danY, muc, loi, revDaTao, tao } = soTay;
  const [docxDang, setDocxDang] = useState(false);
  const [docxBao, setDocxBao] = useState("");
  const [zoom, setZoom] = useState(null);
  const revThuLoiRef = useRef(null);

  useEffect(() => {
    if (pha === "loi" && loi?.ma === KHONG_CO_LICH && loi?.rev) {
      revThuLoiRef.current = loi.rev;
    }
    if (pha === "chua") {
      revThuLoiRef.current = lichRevHienHanh;
      tao(lichRevHienHanh);
    } else if (
      pha === "loi" &&
      loi?.ma === KHONG_CO_LICH &&
      lichRevHienHanh &&
      revThuLoiRef.current !== lichRevHienHanh
    ) {
      revThuLoiRef.current = lichRevHienHanh;
      tao(lichRevHienHanh);
    }
  }, [pha, loi?.ma, loi?.rev, tao, lichRevHienHanh]);

  const ds = danY?.muc || [];
  const dangDoc = useBenDangDoc(ds);
  const nhom = useMemo(() => {
    const ra = [];
    for (const d of ds) {
      const khoa = d.ngay != null ? `n${d.ngay}` : "truoc";
      let g = ra.find(x => x.khoa === khoa);
      if (!g) ra.push(g = { khoa, ngay: d.ngay, ten: d.ngay != null ? `Ngày ${d.ngay}` : "Trước khi đi", muc: [] });
      g.muc.push(d);
    }
    return ra;
  }, [ds]);

  const soXong = ds.filter(d => muc[d.id]).length;
  const soDiem = ds.filter(d => d.loai === "diem").length;
  const baiDung = useMemo(() => {
    const thay = new Map();
    for (const d of ds) for (const s of muc[d.id]?.nguon || []) if (typeof s.bai_id === "string" && !thay.has(s.bai_id)) thay.set(s.bai_id, s.title);
    return [...thay].map(([bai_id, title]) => ({ bai_id, title }));
  }, [ds, muc]);
  const dang = pha === "dang";
  const benAnh = useMemo(() => {
    const co = ds.filter(d => d.loai === "diem").map(anhMucSoTay).filter(Boolean);
    const so = Math.min(4, co.length);
    return [...new Set(Array.from({ length: so }, (_, i) => co[Math.round((i * (co.length - 1)) / Math.max(1, so - 1))]))];
  }, [ds]);

  async function taiWord() {
    if (docxDang) return;
    setDocxDang(true);
    setDocxBao("");
    try {
      const revDanY = typeof danY?.lich_rev === "string" && danY.lich_rev ? danY.lich_rev : null;
      const rev = revDaTao || revDanY || lichRevHienHanh;
      const url = rev ? `/api/so_tay/docx?rev=${encodeURIComponent(rev)}` : "/api/so_tay/docx";
      const r = await fetch(url, { credentials: "same-origin" });
      if (!r.ok) {
        const err = await r.json().catch(() => null);
        setDocxBao(err?.error?.message || "Chưa tải được file Word — thử lại sau.");
        return;
      }
      const blobUrl = URL.createObjectURL(await r.blob());
      const a = document.createElement("a");
      a.href = blobUrl;
      a.download = "so-tay-hue.docx";
      a.click();
      setTimeout(() => URL.revokeObjectURL(blobUrl), 1000);
      setDocxBao("Đã tải so-tay-hue.docx.");
    } catch {
      setDocxBao("Chưa tải được file Word — kiểm tra mạng rồi thử lại.");
    } finally {
      setDocxDang(false);
    }
  }

  return (
    <div className="st reading-paper">
      <header className="st-dau">
        <div className="st-song-dau" aria-hidden="true">
          <svg viewBox="0 0 720 260" fill="none" strokeLinecap="round">
            <path d="M-20 210C120 120 220 250 360 170S560 40 740 110" stroke="#CFE7E2" strokeOpacity=".22" strokeWidth="46" />
            <path d="M-20 210C120 120 220 250 360 170S560 40 740 110" stroke="#F2B84B" strokeOpacity=".55" strokeWidth="3" strokeDasharray="2 14" />
          </svg>
          {benAnh.map((src, i) => (
            <img key={src} className={`st-ben-anh st-ben-anh-${i}`} src={src} alt="" decoding="async" onError={e => { e.currentTarget.style.display = "none"; }} />
          ))}
        </div>
        <div className="khung">
          <p className="vet"><a href="#/len-ke-hoach">Lên kế hoạch</a> › Sổ tay</p>
          <h1 className="st-h">{danY?.tieu_de || "Sổ tay cho chuyến đi"}</h1>
          <p className="st-p">Mỗi điểm trong lịch: nên xem gì, giờ mở cửa, giá vé, điều cần lưu ý — tổng hợp từ cẩm nang Huế, có dẫn nguồn để bạn kiểm lại.</p>
          {dang && <TienDo xong={soXong} tong={ds.length} />}
          {pha === "xong" && (
            <ul className="st-tom" aria-label="Tóm tắt sổ tay">
              {danY?.so_ngay != null && <li><b>{danY.so_ngay}</b> ngày</li>}
              <li><b>{soDiem}</b> điểm trong lịch</li>
              <li><b>{baiDung.length}</b> bài viết tham khảo</li>
            </ul>
          )}
          <div className="st-nut">
            {pha === "xong" && (
              <button type="button" className="nut st-nut-sang" disabled={docxDang} onClick={taiWord}>
                <Download size={16} aria-hidden="true" />
                {docxDang ? "Đang tạo Word…" : "Tải Word (.docx)"}
              </button>
            )}
            {!(pha === "loi" && loi?.ma === KHONG_CO_LICH) && <a className="nut st-nut-vien" href="#/len-ke-hoach">Về lịch</a>}
            {pha === "loi" && loi?.ma !== KHONG_CO_LICH && loi?.ma !== "lich_da_cu" && (
              <button type="button" className="nut st-nut-vien" onClick={() => tao(lichRevHienHanh)}>
                <RotateCcw size={15} aria-hidden="true" />
                Thử lại
              </button>
            )}
          </div>
          {docxBao && <p className="st-docx-bao" role="status">{docxBao}</p>}
        </div>
      </header>

      {pha === "xong" && lichRevHienHanh && revDaTao !== lichRevHienHanh && (
        <div className="khung">
          <div className="st-bao st-bao-lich-moi" role="status">
            <p>Lịch trình của bạn đã thay đổi sau khi dựng sổ tay này.</p>
            <button type="button" className="nut nut-chinh" onClick={() => tao(lichRevHienHanh)}>Cập nhật theo lịch mới</button>
          </div>
        </div>
      )}

      {pha === "loi" && (
        <div className="khung">
          <div className="st-bao" role="alert">
            {loi.ma === KHONG_CO_LICH
              ? <><p><b>Bạn cần một lịch để tạo sổ tay.</b> Sổ tay viết từ lịch đang có trong cuộc trò chuyện; lịch chỉ được giữ một lúc và mất khi trang được mở lại.</p>
                  <a className="nut nut-chinh" href="#/len-ke-hoach">Tạo lịch mới</a></>
              : loi.ma === "lich_da_cu"
              ? <p><b>Lịch này đã cũ.</b> Bạn vừa tạo hoặc sửa lịch mới. Hãy mở sổ tay từ lịch đang hiện ở cuối.</p>
              : <p><b>Sổ tay chưa viết xong.</b> {loi.cau || "Kết nối bị gián đoạn hoặc hệ thống đang bận."} {ds.length > 0 ? "Các mục đã viết vẫn ở bên dưới." : ""} Bấm “Thử lại” để tải lại.</p>}
          </div>
        </div>
      )}

      {ds.length > 0 && (
        <div className="khung st-hai-cot">
          <SongMucLuc nhom={nhom} muc={muc} dangDoc={dangDoc} />
          <div className="st-than">
            <nav className="st-chip-ngay" aria-label="Tới ngày">
              {nhom.map(g => (
                <a key={g.khoa} className="chip chip-sm" href={`#st-nhom-${g.khoa}`}
                   onClick={e => { e.preventDefault(); document.getElementById(`st-nhom-${g.khoa}`)?.scrollIntoView({ behavior: "smooth", block: "start" }); }}>
                  {g.ten}
                </a>
              ))}
            </nav>
            {nhom.map(g => (
              <section key={g.khoa} id={`st-nhom-${g.khoa}`} className="st-nhom" aria-label={g.ten}>
                {g.ngay != null && (
                  <h2 className="st-ngay-h">
                    <span>Ngày {g.ngay}</span>
                    <small>{g.muc.filter(d => d.loai === "diem").map(d => d.ten).join(" → ")}</small>
                  </h2>
                )}
                {g.muc.map(d => <Muc key={d.id} d={d} muc={muc[d.id]} dang={dang} onZoom={setZoom} />)}
              </section>
            ))}
            {baiDung.length > 0 && !dang && (
              <section className="st-bai" aria-label="Các bài viết đã dùng">
                <h2 className="st-bai-h">Các bài viết đã dùng <small>{baiDung.length} bài</small></h2>
                <ul>{baiDung.map(b => <li key={b.bai_id}><a href={baiHref(b.bai_id)} data-lv={linhVuc(b.bai_id)}><i aria-hidden="true" />{b.title}</a></li>)}</ul>
              </section>
            )}
            {!dang && <p className="st-cuoi">{DONG_CUOI}</p>}
          </div>
        </div>
      )}
      {dang && ds.length === 0 && <div className="khung st-cho-dau" aria-busy="true"><KhungXuong /></div>}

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
