import { useEffect, useMemo, useRef, useState } from "react";
import { Calendar, Clock, Compass, History, Landmark, MapPin, MessageCircle, Music, Search, Utensils, X, ZoomIn } from "lucide-react";
import { renderArticleHtml, tachHtmlGiuaBai } from "./markdown.js";
import { baiHref, banDoHref } from "./route.js";
import { ANH_DAU_TRANG, ANH_LINH_VUC, ANH_SON_MAI, ganPhienBanMedia } from "./anh.js";
import { AmbientVideo } from "./components/AmbientVideo.jsx";
import { anhCuaBai } from "./anhBai.js";
import { docBaiCache, layBai } from "./duLieuCache.js";
import { giamChuyenDong } from "./hieuUng.js";
import { timBai } from "./timBai.js";
import { Anh, LINH_VUC, LOAI_CON, TRANG, loaiCua } from "./chung.jsx";
import { Lightbox } from "./Lightbox.jsx";
import "./kp.css";

const ANH_GOC = import.meta.env.BASE_URL + "anh/";
const BANNER_ANH = [
  { key: "ngoMon", a: ANH_DAU_TRANG.ngoMon },
  { key: "song", a: ANH_DAU_TRANG.song },
  { key: "heritages", a: ANH_LINH_VUC.heritages },
  { key: "foods", a: ANH_LINH_VUC.foods },
  { key: "festivals", a: ANH_LINH_VUC.festivals },
  { key: "performing_arts", a: ANH_LINH_VUC.performing_arts },
  { key: "travel", a: ANH_LINH_VUC.travel },
];
const ICON_LV = {
  foods: Utensils,
  heritages: Landmark,
  festivals: Calendar,
  performing_arts: Music,
  travel: Compass,
};
// Thứ tự bài tiêu biểu cho tab "Tất cả" để du khách thấy ngay các biểu tượng Huế trước khi xen kẽ đều 5 lĩnh vực.
const BAI_TIEU_BIEU = [
  "Đại Nội Huế.md",
  "bun bo hue.md",
  "Chùa Thiên Mụ.md",
  "Cầu Trường Tiền.md",
  "Lăng Khải Định.md",
  "com hen.md",
  "Ca Huế trên sông Hương.md",
  "Phá Tam Giang.md",
  "ca phe muoi.md",
  "Lăng Tự Đức.md",
  "Chợ Đông Ba.md",
  "Festival Huế.md",
  "Vịnh Lăng Cô.md",
  "Lăng Minh Mạng.md",
  "Nhã nhạc cung đình Huế.md",
];
const THU_TU_LV = ["heritages", "foods", "travel", "performing_arts", "festivals"];

function sapXepMacDinhKhamPha(ds) {
  if (!ds.length) return ds;
  const daChon = new Set();
  const dau = [];
  for (const duoi of BAI_TIEU_BIEU) {
    const found = ds.find(b => b.id.endsWith(duoi) && !daChon.has(b.id));
    if (found) {
      daChon.add(found.id);
      dau.push(found);
    }
  }
  const theoNhom = new Map(THU_TU_LV.map(k => [k, []]));
  const khac = [];
  for (const b of ds) {
    if (daChon.has(b.id)) continue;
    if (theoNhom.has(b.linh_vuc)) theoNhom.get(b.linh_vuc).push(b);
    else khac.push(b);
  }
  for (const list of theoNhom.values()) {
    list.sort((a, b) => Number(Boolean(anhCuaBai(b.id))) - Number(Boolean(anhCuaBai(a.id))));
  }
  const conLai = [];
  let con = true;
  for (let i = 0; con; i++) {
    con = false;
    for (const k of THU_TU_LV) {
      const list = theoNhom.get(k);
      if (i < list.length) {
        conLai.push(list[i]);
        con = true;
      }
    }
  }
  return [...dau, ...conLai, ...khac];
}
const MO_TA_LV = {
  _all: "Tổng hợp điểm đến, di tích, món ngon, lễ hội và kinh nghiệm đi lại quanh Huế.",
  foods: "Từ bữa cơm cung đình cầu kỳ đến gánh chè hẻm, tô bún bò sáng sớm và ly cà phê muối đậm vị.",
  heritages: "Kinh thành, lăng tẩm, chùa cổ và những dấu tích còn lại của kinh đô triều Nguyễn.",
  festivals: "Nghi lễ cung đình, hội làng truyền thống và các mùa Festival diễn ra quanh năm.",
  performing_arts: "Nhã nhạc cung đình, ca Huế trên sông Hương và nghệ thuật tuồng cổ.",
  travel: "Thông tin đường đi, giá vé tham quan và kinh nghiệm di chuyển tại Huế.",
};

function IconLv({ lv, lon = false }) {
  const Icon = ICON_LV[lv] || Compass;
  return <Icon className={lon ? "kp-ic-lon" : "kp-ic"} size={lon ? 56 : 16} aria-hidden="true" />;
}

function DanhSach({ bai, loi, onTaiLai = null, linhVuc, dai = null }) {
  const [lv, setLv] = useState(linhVuc ?? null);
  const [loai, setLoai] = useState(null);
  const [tim, setTim] = useState("");
  const [soHien, setSoHien] = useState(TRANG);
  const [anhIdx, setAnhIdx] = useState(0);

  useEffect(() => { setLv(linhVuc ?? null); setLoai(null); setSoHien(TRANG); }, [linhVuc]);
  useEffect(() => {
    if (lv || giamChuyenDong()) return undefined;
    const t = window.setInterval(() => setAnhIdx(i => (i + 1) % BANNER_ANH.length), 7500);
    return () => window.clearInterval(t);
  }, [lv]);

  const theoLv = useMemo(() => (bai || []).filter(b => !lv || b.linh_vuc === lv), [bai, lv]);
  const cacLoai = useMemo(() => (lv ? [...new Set(theoLv.map(loaiCua))] : []), [theoLv, lv]);
  const qTrim = tim.trim();
  const locTho = timBai(theoLv.filter(b => loai === null || loaiCua(b) === loai), tim);
  const loc = useMemo(() => (!lv && !qTrim ? sapXepMacDinhKhamPha(locTho) : locTho), [lv, qTrim, locTho]);
  const chonLv = id => { setLv(id); setLoai(null); setSoHien(TRANG); };
  const thongTin = LINH_VUC.find(x => x.id === lv);
  const anhHien = lv && ANH_LINH_VUC[lv] ? lv : BANNER_ANH[anhIdx].key;
  const lvSonMai = lv ? ANH_SON_MAI.linhVuc[lv]?.src : null;

  return (
    <>
      <section className="kp2-dau" aria-labelledby="kp2-h">
        <div className="kp2-nen troi-cuon" aria-hidden="true">
          {!lv ? (
            <AmbientVideo
              className="show"
              webmSrc={ANH_SON_MAI.khamPhaVideo.webm}
              mp4Src={ANH_SON_MAI.khamPhaVideo.mp4}
              poster={ANH_SON_MAI.khamPhaVideo.poster}
              alt=""
              fetchPriority="high"
            />
          ) : lvSonMai ? (
            <img
              className="show"
              src={lvSonMai}
              alt=""
              decoding="async"
              fetchPriority="high"
            />
          ) : (
            BANNER_ANH.map((item, idx) => (
              <Anh
                key={item.key}
                a={item.a}
                className={anhHien === item.key ? "show" : ""}
                decoding="async"
                loading={idx === 0 || anhHien === item.key ? "eager" : "lazy"}
                fetchPriority={idx === 0 ? "high" : undefined}
              />
            ))
          )}
        </div>
        <div className="khung kp2-dau-in">
          <p className="vet vao" style={{ "--n": 0 }}>
            <a href="#/">Trang chủ</a> / {thongTin ? <><a href="#/kham-pha">Khám phá</a> / {thongTin.ten}</> : "Khám phá"}
          </p>
          <h1 id="kp2-h" className="kp2-h vao" style={{ "--n": 1 }}>{thongTin ? thongTin.ten : "Khám phá Huế"}</h1>
          <p className="kp2-p vao" style={{ "--n": 2 }}>
            {MO_TA_LV[lv || "_all"] || MO_TA_LV._all}
          </p>
          <label className="kp2-tim vao" style={{ "--n": 3 }}>
            <Search size={18} className="kp2-tim-ic" aria-hidden="true" />
            <span className="sr-only">Tìm điểm đến, món ăn hoặc chủ đề</span>
            <input
              type="search"
              value={tim}
              onChange={e => { setTim(e.target.value); setSoHien(TRANG); }}
              placeholder="Bạn muốn tìm hiểu gì ở Huế?"
            />
            {tim && (
              <button type="button" className="kp2-tim-xoa" aria-label="Xoá nội dung tìm kiếm" onClick={() => { setTim(""); setSoHien(TRANG); }}>
                <X size={16} aria-hidden="true" />
              </button>
            )}
          </label>
        </div>
      </section>

      <div className="khung kp2-than">
        {loi && (
          <div className="loi flex flex-wrap items-center gap-3" role="alert">
            <span>{loi}</span>
            {onTaiLai && <button type="button" className="chip chip-sm" onClick={onTaiLai}>Tải lại danh sách</button>}
          </div>
        )}

        {dai}

        {!linhVuc && (
          <a className="kp2-thoi-ky" href="#/gioi-thieu/hue-qua-cac-thoi-ky">
            <span className="kp2-thoi-ky-ic"><History size={20} aria-hidden="true" /></span>
            <span>
              <strong>Huế qua các thời kỳ</strong>
              <small>Dòng thời gian 6 mốc lịch sử từ Thuận Hóa 1306 tới thành phố di sản hôm nay</small>
            </span>
            <span className="kp2-thoi-ky-link">Xem dòng thời gian →</span>
          </a>
        )}

        <div className="kp2-loc" role="group" aria-label="Lọc theo lĩnh vực">
          <button type="button" className="chip chip-sm nhan-nut" aria-pressed={!lv} onClick={() => chonLv(null)}>
            Tất cả
          </button>
          {LINH_VUC.map(x => (
            <button key={x.id} type="button" className="chip chip-sm nhan-nut" aria-pressed={lv === x.id} onClick={() => chonLv(x.id)}>
              <IconLv lv={x.id} />{x.ten}
            </button>
          ))}
        </div>

        {cacLoai.length > 1 && (
          <div className="kp2-loc kp2-loc-con" role="group" aria-label="Lọc theo loại">
            <button type="button" className="chip chip-sm nhan-nut" aria-pressed={loai === null} onClick={() => { setLoai(null); setSoHien(TRANG); }}>Mọi loại</button>
            {cacLoai.map(l => (
              <button key={l} type="button" className="chip chip-sm nhan-nut" aria-pressed={loai === l}
                      onClick={() => { setLoai(l); setSoHien(TRANG); }}>{LOAI_CON[l] ?? "Tổng quan"}</button>
            ))}
          </div>
        )}

        {bai && qTrim && (
          <p className="kp2-dem" role="status">
            Tìm thấy <b>{loc.length}</b> kết quả cho “{qTrim}”
          </p>
        )}

        <div className="kp2-luoi" aria-busy={bai === null}>
          {bai === null
            ? Array.from({ length: 8 }, (_, i) => <div key={i} className="kp2-the kp2-cho" aria-hidden="true" />)
            : loc.slice(0, soHien).map((b, i) => <TheBai key={b.id} b={b} n={i % 4} />)}
        </div>

        {bai && loc.length === 0 && <p className="kp2-rong" role="status">Chưa thấy nội dung nào khớp “{qTrim}” — thử tìm bằng từ khoá ngắn hơn.</p>}

        {loc.length > soHien && (
          <p className="ds-them">
            <button className="btn-glass nhan-nut" type="button" onClick={() => setSoHien(n => n + TRANG)}>
              Xem thêm
            </button>
          </p>
        )}
      </div>
    </>
  );
}

export function KhamPha({ bai, loi, onTaiLai = null, dai = null }) {
  return <DanhSach bai={bai} loi={loi} onTaiLai={onTaiLai} linhVuc={null} dai={dai} />;
}

export function LinhVuc({ linhVuc, bai, loi, onTaiLai = null }) {
  if (!LINH_VUC.some(x => x.id === linhVuc)) {
    return (
      <div className="khung khoi-trang">
        <h1 className="trang-h">Không có chủ đề này</h1>
        <p className="khoi-p"><a href="#/kham-pha">Xem các chủ đề khám phá Huế</a></p>
      </div>
    );
  }
  return <DanhSach bai={bai} loi={loi} onTaiLai={onTaiLai} linhVuc={linhVuc} />;
}

function TheBai({ b, n }) {
  const a = anhCuaBai(b.id);
  const [anhLoi, setAnhLoi] = useState(false);
  const lv = LINH_VUC.find(x => x.id === b.linh_vuc);
  return (
    <a className="kp2-the nang hien" style={{ "--n": n }} href={baiHref(b.id)}>
      <div className={`kp2-the-anh lop-mau kp2-o-${b.linh_vuc}`}>
        {a && !anhLoi ? (
          <img
            src={ganPhienBanMedia(`${ANH_GOC}${a.anh}.jpg`)}
            alt=""
            loading="lazy"
            decoding="async"
            onError={() => setAnhLoi(true)}
          />
        ) : (
          <IconLv lv={b.linh_vuc} lon />
        )}
        <span className="nhan kp2-nhan"><IconLv lv={b.linh_vuc} />{LOAI_CON[b.loai_con] ?? lv?.ten ?? "Tổng quan"}</span>
      </div>
      <div className="kp2-the-than">
        <h3 className="kp2-the-ten">{b.tieu_de}</h3>
        <p className="kp2-the-trong">{b.tom_tat}</p>
        <span className="kp2-doc">Đọc bài</span>
      </div>
    </a>
  );
}

function tachThongTin(md) {
  const dong = md.split("\n");
  const dau = dong.findIndex(l => /^#{2,3}\s+Thông tin chung/i.test(l));
  if (dau < 0) return { nhanh: [], md };
  let cuoi = dau + 1;
  while (cuoi < dong.length && !/^#{1,3}\s/.test(dong[cuoi])) cuoi++;
  const muc = dong.slice(dau + 1, cuoi).filter(l => l.trim());
  const nhanh = muc.map(l => l.match(/^-\s+\*\*([^*]+?):\*\*\s*(\S.*)$/));
  if (nhanh.length < 2 || nhanh.length > 7 || nhanh.some(m => !m)) return { nhanh: [], md };
  return { nhanh: nhanh.map(m => [m[1], m[2]]), md: [...dong.slice(0, dau), ...dong.slice(cuoi)].join("\n") };
}

export function Bai({ baiId, bai, onAskAbout }) {
  const [trang, setTrang] = useState(() => {
    const cached = docBaiCache(baiId);
    return cached ? { id: baiId, data: cached, loi: "" } : { id: null, data: null, loi: "" };
  });
  const [zoom, setZoom] = useState(null);
  const [anhLoi, setAnhLoi] = useState(false);
  const [anhMeta, setAnhMeta] = useState(null);
  const articleRef = useRef(null);
  const coTrongDs = bai === null ? null : bai.some(b => b.id === baiId);

  useEffect(() => {
    setAnhLoi(false);
    setAnhMeta(null);
    let huy = false;
    const cached = docBaiCache(baiId);
    if (cached) {
      setTrang({ id: baiId, data: cached, loi: "" });
      return undefined;
    }
    setTrang({ id: baiId, data: null, loi: "" });
    if (coTrongDs === null) return undefined;
    if (!coTrongDs) {
      setTrang({ id: baiId, data: null, loi: "Không tìm thấy bài này." });
      return undefined;
    }
    layBai(baiId)
      .then(data => !huy && setTrang({ id: baiId, data, loi: "" }))
      .catch(status => !huy && setTrang({ id: baiId, data: null, loi: status === 404 ? "Không tìm thấy bài này." : "Chưa tải được bài — thử lại sau." }));
    return () => { huy = true; };
  }, [baiId, coTrongDs]);

  const data = trang.id === baiId ? trang.data : docBaiCache(baiId);
  const loi = trang.id === baiId ? trang.loi : "";
  const tach = useMemo(() => (data ? tachThongTin(data.markdown) : { nhanh: [], md: "" }), [data]);
  const html = useMemo(() => (data ? renderArticleHtml(tach.md) : ""), [data, tach]);
  const { truocHtml, sauHtml } = useMemo(() => tachHtmlGiuaBai(html), [html]);
  useEffect(() => {
    const root = articleRef.current;
    if (!root) return;
    for (const tbl of root.querySelectorAll("table")) {
      if (tbl.parentElement?.classList.contains("kp2-bang-cuon")) continue;
      const wrap = document.createElement("div");
      wrap.className = "kp2-bang-cuon";
      tbl.parentNode.insertBefore(wrap, tbl);
      wrap.appendChild(tbl);
    }
  }, [html]);
  const lv = data && LINH_VUC.find(x => x.id === data.linh_vuc);
  const khac = data && bai ? bai.filter(b => b.linh_vuc === data.linh_vuc && b.loai_con === data.loai_con && b.id !== data.id) : [];
  const lienQuan = [...khac.filter(b => anhCuaBai(b.id)), ...khac.filter(b => !anhCuaBai(b.id))].slice(0, 3);
  const a = data ? anhCuaBai(data.id) : null;
  const diaDiem = tach.nhanh.find(([k]) => /^(Địa điểm|Địa chỉ)/i.test(k))?.[1];
  const diemGan = Array.isArray(data?.diem_gan) ? data.diem_gan.slice(0, 3) : [];

  if (loi) {
    return (
      <div className="khung khoi-trang kp2-tai">
        <h1 className="trang-h">Không mở được bài</h1>
        <p className="loi" role="alert">{loi} <a href="#/kham-pha">Về Khám phá</a></p>
      </div>
    );
  }
  if (!data) {
    const meta = bai?.find(b => b.id === baiId);
    return (
      <div className="reading-paper kp2-bai-trang" aria-busy="true">
        <section className="kp2-bai-dau"><div className="khung kp2-mot-cot">
          <p className="vet">&nbsp;</p>
          <h1 className="kp2-bai-h">{meta ? meta.tieu_de : "Đang tải bài…"}</h1>
          <p className="kp2-dia">&nbsp;</p>
        </div></section>
        <div className="khung kp2-mot-cot kp2-bai-noi">
          <div className="kp2-bai-than kp2-cho-bai" role="status">Đang tải bài…</div>
        </div>
      </div>
    );
  }

  const heroSrc = a ? ganPhienBanMedia(`${ANH_GOC}${a.anh}.jpg`) : null;
  const laAnhNho = Boolean(anhMeta && anhMeta.w > 0 && anhMeta.w < 680);

  return (
    <div className="reading-paper kp2-bai-trang">
      <section className="kp2-bai-dau">
        <div className="khung kp2-mot-cot">
          <p className="vet vao" style={{ "--n": 0 }}>
            <a href="#/">Trang chủ</a> / <a href="#/kham-pha">Khám phá</a> / {lv ? <a href={`#/kham-pha/${lv.id}`}>{lv.ten}</a> : data.linh_vuc}
          </p>
          <h1 className="kp2-bai-h vao" style={{ "--n": 1 }}>{data.tieu_de}</h1>
          {diaDiem && <p className="kp2-dia vao" style={{ "--n": 2 }}><MapPin size={18} aria-hidden="true" /><span>{diaDiem}</span></p>}
        </div>
      </section>

      <div className="khung kp2-mot-cot kp2-bai-noi">
        <div className="kp2-hanh-dong-ngang">
          <button type="button" className="btn-coral ct-hoi" onClick={() => onAskAbout(data.tieu_de)}>
            <MessageCircle size={16} aria-hidden="true" />
            Hỏi trợ lý về điểm này
          </button>
          {data.ban_do_id && (
            <a className="btn-glass ct-ban-do" href={banDoHref(data.ban_do_id)}>
              <MapPin size={16} aria-hidden="true" />
              Xem trên Bản đồ
            </a>
          )}
          <BaoSai key={data.id} baiId={data.id} />
        </div>

        {tach.nhanh.length > 0 && (
          <div className="kp2-nhanh kp2-nhanh-ngang">
            <h2 className="kp2-nhanh-h">Thông tin nhanh</h2>
            <dl className="kp2-nhanh-luoi">
              {tach.nhanh.map(([k, v]) => <div key={k}><dt>{k}</dt><dd>{v.replace(/\*\*/g, "")}</dd></div>)}
            </dl>
            <p className="kp2-luu">Giờ mở cửa và giá vé có thể thay đổi theo mùa — bạn nên kiểm tra lại trước khi đi.</p>
          </div>
        )}

        <article ref={articleRef} className="ct-bai answer kp2-bai-than">
          {truocHtml && <div className="kp2-bai-nua" dangerouslySetInnerHTML={{ __html: truocHtml }} />}
          {heroSrc && !anhLoi && (
            <figure
              className={`kp2-dau-anh kp2-giua-anh${laAnhNho ? " kp2-anh-nho" : ""}`}
              style={laAnhNho ? { maxWidth: `${anhMeta.w}px` } : undefined}
            >
              <button
                type="button"
                className="kp2-zoom-btn"
                style={laAnhNho ? { aspectRatio: `${anhMeta.w} / ${anhMeta.h}` } : undefined}
                onClick={() => setZoom({ src: heroSrc, title: data.tieu_de })}
                aria-label={`Phóng to ảnh ${data.tieu_de}`}
              >
                <img
                  src={heroSrc}
                  alt={data.tieu_de}
                  decoding="async"
                  onLoad={e => {
                    const { naturalWidth: w, naturalHeight: h } = e.currentTarget;
                    if (w > 0 && h > 0) setAnhMeta({ w, h });
                  }}
                  onError={() => setAnhLoi(true)}
                />
                <span className="kp2-zoom-hint" aria-hidden="true"><ZoomIn size={16} /></span>
              </button>
            </figure>
          )}
          {sauHtml && <div className="kp2-bai-nua" dangerouslySetInnerHTML={{ __html: sauHtml }} />}
        </article>

        {diemGan.length > 0 && (
          <section className="kp2-gan" aria-label="Điểm gần đây">
            <h2 className="kp2-nhanh-h">Gần đây (&lt; 15 phút đi)</h2>
            <ul className="kp2-gan-ds kp2-gan-luoi">
              {diemGan.map(g => {
                const anhSrc = typeof g.anh === "string" && g.anh.startsWith("/anh/") ? ganPhienBanMedia(`${import.meta.env.BASE_URL}${g.anh.slice(1)}`) : null;
                const href = typeof g.bai_id === "string" && g.bai_id ? baiHref(g.bai_id) : banDoHref(g.id);
                return (
                  <li key={g.id}>
                    <a href={href} className="kp2-gan-item">
                      {anhSrc && (
                        <img src={anhSrc} alt="" loading="lazy" decoding="async" onError={e => { e.currentTarget.style.display = "none"; }} />
                      )}
                      <span className="kp2-gan-than">
                        <strong>{g.ten}</strong>
                        <small><Clock size={12} aria-hidden="true" /> {g.phut} phút{g.km != null ? ` · ${g.km} km` : ""}</small>
                      </span>
                    </a>
                  </li>
                );
              })}
            </ul>
          </section>
        )}
      </div>

      {lienQuan.length > 0 && (
        <section className="khung kp2-lien" aria-labelledby="kp2-lien-h">
          <h2 id="kp2-lien-h" className="khoi-h">Bài cùng loại</h2>
          <div className="kp2-luoi kp2-luoi-3">{lienQuan.map((b, i) => <TheBai key={b.id} b={b} n={i} />)}</div>
        </section>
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

function BaoSai({ baiId }) {
  const [trangThai, setTrangThai] = useState("chua");
  async function gui() {
    setTrangThai("dang");
    try {
      const r = await fetch("/api/bao_sai", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ bai_id: baiId }) });
      setTrangThai(r.ok ? "xong" : "loi");
    } catch {
      setTrangThai("loi");
    }
  }
  return (
    <p className="ct-bao" role="status">
      {trangThai === "xong" ? "Cảm ơn bạn — bài này sẽ được kiểm lại."
        : <>Thấy thông tin chưa đúng? <button type="button" onClick={gui} disabled={trangThai === "dang"}>Báo thông tin chưa đúng</button>
            {trangThai === "loi" && " Chưa gửi được — thử lại sau."}</>}
    </p>
  );
}
