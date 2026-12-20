import { useEffect, useMemo, useState } from "react";
import { MapPin, Search, X } from "lucide-react";
import { ANH_DAI_DIEN_NHOM, ANH_DAU_TRANG, ANH_SON_MAI } from "./anh.js";
import { Lightbox } from "./Lightbox.jsx";
import { TheKhachSan } from "./TheKhachSan.jsx";
import { camNangHref } from "./route.js";
import { boDau } from "./timBai.js";
import { docChoOCache, layChoO } from "./duLieuCache.js";
import "./co.css";

// Trang "Chỗ ở": mọi cơ sở lưu trú (khách sạn, homestay) theo khu & hạng sao / loại hình (`/api/cho_o`).
// Thẻ lưu trú thống nhất dùng `<TheKhachSan>` 3 nút + `<Lightbox>` (0 ghi công ảnh).
const coDau = s => String(s || "").normalize("NFC").toLowerCase();
const TRANG_CHO_O = 18;

export function ChoO({ khu }) {
  const [du, setDu] = useState(() => docChoOCache());
  const [loi, setLoi] = useState(false);
  const [chon, setChon] = useState(khu || null);
  const [muc, setMuc] = useState(null);
  const [tuKhoa, setTuKhoa] = useState("");
  const [soHien, setSoHien] = useState(TRANG_CHO_O);
  const [zoom, setZoom] = useState(null);

  useEffect(() => {
    if (du) return undefined;
    let huy = false;
    layChoO()
      .then(d => { if (!huy) setDu(d); })
      .catch(() => { if (!huy) setLoi(true); });
    return () => { huy = true; };
  }, [du]);
  useEffect(() => { setChon(khu || null); setSoHien(TRANG_CHO_O); }, [khu]);

  const khopKhu = n => !!chon && (n.khu === chon || n.khu.startsWith(chon + ":"));
  const coKhop = du ? du.nhom.some(khopKhu) : false;
  const qTrim = tuKhoa.trim();
  const qBo = boDau(qTrim);
  const qDau = coDau(qTrim);

  const ketQua = useMemo(() => {
    if (!du) return { nhom: [], tong: 0, tenMuc: [] };
    const tenMuc = [...new Set(du.nhom.flatMap(n => n.muc.map(m => m.ten)))];
    const nhomGoc = coKhop ? du.nhom.filter(khopKhu) : du.nhom;
    let tong = 0;
    const nhom = nhomGoc.map(n => {
      const mucLoc = n.muc
        .filter(m => !muc || m.ten === muc)
        .map(m => {
          const coSo = m.co_so
            .filter(c => {
              if (!qTrim) return true;
              const hay = `${c.ten || ""} ${c.dia_chi || ""}`;
              return coDau(hay).includes(qDau) || boDau(hay).includes(qBo);
            })
            .sort((a, b) => Number(Boolean(b.anh)) - Number(Boolean(a.anh)));
          tong += coSo.length;
          return { ...m, co_so: coSo };
        })
        .filter(m => m.co_so.length > 0);
      return { ...n, muc: mucLoc };
    }).filter(n => n.muc.length > 0);
    return { nhom, tong, tenMuc };
  }, [du, coKhop, chon, muc, qTrim, qBo, qDau]); // eslint-disable-line react-hooks/exhaustive-deps

  const nhomHien = useMemo(() => {
    let conLai = soHien;
    const out = [];
    for (const n of ketQua.nhom) {
      if (conLai <= 0) break;
      const mucOut = [];
      for (const m of n.muc) {
        if (conLai <= 0) break;
        const cat = m.co_so.slice(0, conLai);
        if (cat.length > 0) {
          mucOut.push({ ...m, co_so: cat });
          conLai -= cat.length;
        }
      }
      if (mucOut.length > 0) out.push({ ...n, muc: mucOut });
    }
    return out;
  }, [ketQua.nhom, soHien]);
  const daHien = Math.min(soHien, ketQua.tong);

  if (loi) return <div className="khung co-than"><p className="loi">Chưa tải được danh sách chỗ ở. Thử tải lại trang.</p></div>;
  if (!du) {
    return (
      <div className="khung co-than co-cho" aria-busy="true" role="status">
        <header className="co-dau-ngan">
          <p className="vet"><a href="#/">Trang chủ</a> / Chỗ ở</p>
          <h1 className="co-h">Chỗ ở tại Huế</h1>
          <p className="co-cho-nhan">Đang tải danh sách khách sạn, khu nghỉ dưỡng và homestay…</p>
        </header>
      </div>
    );
  }

  return (
    <div className="khung co-than">
      <section className="co-hero" aria-labelledby="co-h">
        <div className="co-banner" aria-hidden="true">
          <img
            src={ANH_SON_MAI.bannerChoO}
            alt=""
            decoding="async"
            onError={e => {
              if (e.currentTarget.dataset.fb) {
                e.currentTarget.closest(".co-banner").style.display = "none";
              } else {
                e.currentTarget.dataset.fb = "1";
                e.currentTarget.src = ANH_DAU_TRANG.song.src;
              }
            }}
          />
        </div>
        <header className="co-dau-ngan">
          <p className="vet"><a href="#/">Trang chủ</a> / Chỗ ở</p>
          <div className="bd-dau-hang">
            <div>
              <h1 id="co-h" className="co-h">Chỗ ở tại Huế</h1>
              <p className="co-p">Khách sạn ven sông tiện đi lại và homestay yên tĩnh trong những con hẻm nhỏ quanh Huế.</p>
            </div>
            <a href="#/ban-do" className="btn-glass bd-reset-nut">
              <MapPin size={15} aria-hidden="true" />
              Xem trên Bản đồ
            </a>
          </div>
        </header>
      </section>

      <div className="co-bo-loc">
        <div className="co-loc" role="group" aria-label="Khu">
          <button type="button" className="chip chip-sm" aria-pressed={!coKhop} onClick={() => { setChon(null); setSoHien(TRANG_CHO_O); }}>Mọi khu</button>
          {du.nhom.map(n => (
            <button key={n.khu} type="button" className="chip chip-sm" aria-pressed={khopKhu(n)} onClick={() => { setChon(n.khu); setSoHien(TRANG_CHO_O); }}>{n.ten}</button>
          ))}
        </div>
        <div className="co-loc" role="group" aria-label="Hạng sao hoặc loại hình">
          <button type="button" className="chip chip-sm" aria-pressed={!muc} onClick={() => { setMuc(null); setSoHien(TRANG_CHO_O); }}>Mọi hạng</button>
          {ketQua.tenMuc.map(t => (
            <button key={t} type="button" className="chip chip-sm" aria-pressed={muc === t} onClick={() => { setMuc(t); setSoHien(TRANG_CHO_O); }}>{t}</button>
          ))}
        </div>
        <div className="co-tim-hang">
          <label className="bd-tim co-tim">
            <Search size={17} className="bd-tim-ic" aria-hidden="true" />
            <span className="sr-only">Tìm theo tên khách sạn, homestay hoặc tên đường</span>
            <input
              type="search"
              value={tuKhoa}
              onChange={e => { setTuKhoa(e.target.value); setSoHien(TRANG_CHO_O); }}
              placeholder="Tìm tên chỗ ở hoặc tên đường…"
            />
            {tuKhoa && (
              <button type="button" className="bd-tim-xoa" aria-label="Xoá nội dung tìm kiếm" onClick={() => { setTuKhoa(""); setSoHien(TRANG_CHO_O); }}>
                <X size={15} aria-hidden="true" />
              </button>
            )}
          </label>
          <span className="co-dem" role="status">
            {qTrim ? <>Tìm thấy <b>{ketQua.tong}</b> kết quả</> : <>Đang hiện <b>{daHien}</b> / {ketQua.tong} chỗ ở</>}
          </span>
        </div>
      </div>

      {ketQua.nhom.length === 0 ? (
        <div className="co-rong" role="status">
          <p>Chưa thấy chỗ ở nào khớp bộ lọc hiện tại.</p>
          <button type="button" className="chip chip-sm" onClick={() => { setChon(null); setMuc(null); setTuKhoa(""); setSoHien(TRANG_CHO_O); }}>
            Xem tất cả chỗ ở
          </button>
        </div>
      ) : (
        nhomHien.map(n => (
          <section key={n.khu} className="co-nhom" aria-label={n.ten}>
            <h2>{n.ten}</h2>
            {n.muc.map(m => (
              <div key={m.ten} className="co-muc">
                <h3>{m.ten}</h3>
                <div className="co-luoi">
                  {m.co_so.map(c => (
                    <TheKhachSan
                      key={c.ma || `${c.ten}|${c.dia_chi}`}
                      coSo={c}
                      anhMacDinh={/homestay/i.test(`${m.ten} ${c.xep_hang || ""} ${c.ten || ""}`) ? ANH_DAI_DIEN_NHOM.homestay : ANH_DAI_DIEN_NHOM.khach_san}
                      camNangHref={c.ma ? camNangHref(c.ma) : null}
                      onZoomImage={(src, title) => setZoom({ src, title })}
                    />
                  ))}
                </div>
              </div>
            ))}
          </section>
        ))
      )}

      {ketQua.tong > soHien && (
        <p className="ds-them">
          <button type="button" className="btn-glass nhan-nut" onClick={() => setSoHien(n => n + TRANG_CHO_O)}>
            Xem thêm chỗ ở (còn {ketQua.tong - soHien})
          </button>
        </p>
      )}

      <p className="co-nguon">Nguồn tham khảo: {du.nguon}.</p>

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
