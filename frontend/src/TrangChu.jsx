import { useEffect, useMemo, useState } from "react";
import {
  BedDouble,
  CalendarRange,
  Camera,
  Compass,
  ImageOff,
  Map,
  MapPin,
  Search,
  Sun,
  ZoomIn,
} from "lucide-react";
import { ANH_DAU_TRANG, ANH_LINH_VUC, MAN_NHO } from "./anh.js";
import { GOI_Y, LINH_VUC, LOAI_CON, soBai } from "./chung.jsx";
import { giamChuyenDong } from "./hieuUng.js";
import { baiHomNay } from "./homNay.js";
import Lightbox from "./Lightbox.jsx";
import { baiHref, banDoHref } from "./route.js";
import "./tc.css";

const ANH_LICH = `${import.meta.env.BASE_URL}anh/lich/`;
const ANH_GOC = `${import.meta.env.BASE_URL}anh/`;

const DIEM = [
  {
    id: "dai_noi",
    anh: "dai_noi",
    bai: "Đại Nội Huế.md",
    ten: "Đại Nội Huế",
    tag: "Di tích · Kinh thành",
    mo: "Quần thể cung điện, điện Thái Hòa và Ngọ Môn giữa lòng Kinh thành Huế.",
  },
  {
    id: "chua_thien_mu",
    anh: "chua_thien_mu",
    bai: "Chùa Thiên Mụ.md",
    ten: "Chùa Thiên Mụ",
    tag: "Di tích · Kim Long",
    mo: "Tháp Phước Duyên bảy tầng soi bóng bên bờ bắc sông Hương.",
  },
  {
    id: "lang_khai_dinh",
    anh: "lang_khai_dinh",
    bai: "Lăng Khải Định.md",
    ten: "Lăng Khải Định",
    tag: "Di tích · Thủy Xuân",
    mo: "Kiến trúc giao thoa Đông – Tây tinh xảo với nghệ thuật khảm sành sứ.",
  },
  {
    id: "cau_truong_tien",
    anh: "cau_truong_tien",
    bai: "Cầu Trường Tiền.md",
    ten: "Cầu Trường Tiền",
    tag: "Biểu tượng · Trung tâm",
    mo: "Sáu vài mười hai nhịp nối hai bờ sông Hương rực sáng về đêm.",
  },
  {
    id: "doi_thien_an",
    anh: "doi_thien_an",
    bai: "Đồi Thiên An.md",
    ten: "Đồi Thiên An",
    tag: "Thiên nhiên · Thủy Xuân",
    mo: "Đồi thông lộng gió, thích hợp dạo mát và chụp ảnh buổi chiều.",
  },
  {
    id: "pha_tam_giang",
    anh: "pha_tam_giang",
    bai: "Phá Tam Giang.md",
    ten: "Phá Tam Giang",
    tag: "Thiên nhiên · Đầm phá",
    mo: "Mặt nước mênh mông và sắc hoàng hôn rực rỡ trên hệ đầm phá.",
  },
];

function SpotImage({ src, alt, tag, onZoom }) {
  const [err, setErr] = useState(false);
  if (err || !src) {
    return (
      <div className="spot-img">
        <div className="spot-fallback" aria-hidden="true">
          <ImageOff size={28} />
        </div>
        {tag && <span className="spot-tag">{tag}</span>}
      </div>
    );
  }
  return (
    <div className="spot-img">
      <button
        type="button"
        className="spot-img-btn"
        aria-label={`Phóng to ảnh ${alt}`}
        onClick={() => onZoom(src, alt)}
      >
        <img src={src} alt={alt} loading="lazy" decoding="async" onError={() => setErr(true)} />
        <span className="spot-zoom" aria-hidden="true">
          <ZoomIn size={14} />
        </span>
      </button>
      {tag && <span className="spot-tag">{tag}</span>}
    </div>
  );
}

export function TrangChu({ bai, tinhNang, thoiTiet, onAsk, onAskAbout, dai = null }) {
  const [cau, setCau] = useState("");
  const [heroIdx, setHeroIdx] = useState(0);
  const [lightbox, setLightbox] = useState(null);
  const [hnErr, setHnErr] = useState(false);
  const [lvErrs, setLvErrs] = useState({});

  useEffect(() => {
    if (giamChuyenDong()) return undefined;
    const t = window.setInterval(() => setHeroIdx(i => (i + 1) % 2), 6500);
    return () => window.clearInterval(t);
  }, []);

  function submit(event) {
    event.preventDefault();
    if (cau.trim() && onAsk(cau)) setCau("");
  }

  const maBai = duoi => (bai || []).find(b => b.id.endsWith(duoi))?.id;
  const homNay = useMemo(() => baiHomNay(bai), [bai]);
  const coBanDo = Boolean(tinhNang?.ban_do_lich);
  const coLich = Boolean(tinhNang?.lich_trinh_bieu_mau);
  const coAnh = Boolean(tinhNang?.anh);

  return (
    <>
      <section className="hero-wrap" aria-labelledby="hero-h">
        <div className="hero-bg" aria-hidden="true">
          <picture>
            <source media={MAN_NHO} srcSet={ANH_DAU_TRANG.ngoMon.srcNho} />
            <img
              className={heroIdx === 0 ? "show" : ""}
              src={ANH_DAU_TRANG.ngoMon.src}
              alt="Ngọ Môn Đại Nội Huế"
              decoding="async"
              fetchPriority="high"
            />
          </picture>
          <picture>
            <source media={MAN_NHO} srcSet={ANH_DAU_TRANG.song.srcNho} />
            <img
              className={heroIdx === 1 ? "show" : ""}
              src={ANH_DAU_TRANG.song.src}
              alt="Sông Hương Huế lúc hoàng hôn"
              decoding="async"
            />
          </picture>
        </div>
        <div className="hero-scrim" aria-hidden="true" />

        <div className="hero-inner">
          <div>
            <span className="hero-eyebrow vao" style={{ "--n": 0 }}>Huế · Trải nghiệm Cố đô</span>
            <h1 id="hero-h" className="hero-h1 vao" style={{ "--n": 1 }}>
              Khám phá <em>Huế</em> theo nhịp của riêng bạn
            </h1>
            <p className="hero-lead vao" style={{ "--n": 2 }}>
              Hỏi đáp di sản, ẩm thực, xếp lịch trình gắn bản đồ trực quan và chuẩn bị sổ tay hành trình chỉ trong vài chạm.
            </p>

            <form className="hero-ask vao" style={{ "--n": 3 }} onSubmit={submit}>
              <label className="sr-only" htmlFor="hero-ask-input">Câu hỏi cho Trợ lý Huế</label>
              <input
                id="hero-ask-input"
                type="text"
                value={cau}
                onChange={e => setCau(e.target.value)}
                placeholder="Bạn muốn hỏi gì về Huế?"
                autoComplete="off"
                maxLength={500}
              />
              {coAnh && (
                <a href="#/tro-ly/anh" className="hero-img-btn" title="Gửi ảnh để nhận diện địa điểm hoặc món ăn Huế">
                  <Camera size={16} aria-hidden="true" />
                  Đính kèm ảnh
                </a>
              )}
              <button type="submit" className="btn-gold">
                <Search size={15} aria-hidden="true" />
                Hỏi trợ lý
              </button>
            </form>

            <div className="hero-chips vao" style={{ "--n": 4 }} aria-label="Câu hỏi gợi ý">
              {GOI_Y.slice(0, 4).map(q => (
                <button key={q} type="button" className="chip nhan-nut" onClick={() => onAsk(q)}>
                  {q}
                </button>
              ))}
            </div>
          </div>

          <aside className="hero-side vao" style={{ "--n": 3 }}>
            {tinhNang?.thoi_tiet && thoiTiet?.trang_thai === "ok" && <ThoiTiet tt={thoiTiet} />}

            <div className="quick-doors">
              {coLich && (
                <a className="door-card" href="#/len-ke-hoach">
                  <strong>
                    <CalendarRange size={16} className="door-ic-gold" aria-hidden="true" />
                    Xếp lịch trình
                  </strong>
                  <span>Chia buổi &amp; bản đồ</span>
                </a>
              )}
              <a className="door-card" href="#/cho-o">
                <strong>
                  <BedDouble size={16} className="door-ic-coral" aria-hidden="true" />
                  Chỗ ở Huế
                </strong>
                <span>Khách sạn &amp; homestay</span>
              </a>
              {coBanDo && (
                <a className="door-card" href="#/ban-do">
                  <strong>
                    <Map size={16} className="door-ic-jade" aria-hidden="true" />
                    Bản đồ Huế
                  </strong>
                  <span>Điểm đến, quán &amp; chỗ ở</span>
                </a>
              )}
              <a className="door-card" href="#/kham-pha">
                <strong>
                  <Compass size={16} className="door-ic-gold" aria-hidden="true" />
                  Khám phá Huế
                </strong>
                <span>Di tích, ẩm thực, lễ hội</span>
              </a>
            </div>
          </aside>
        </div>
      </section>

      <div className="khung">
        {homNay && (
          <section className="tc-hn" aria-labelledby="hn-h">
            <a className="tc-hn-the nang hien" href={baiHref(homNay.bai.id)}>
              <figure className="tc-hn-anh">
                {!hnErr ? (
                  <img
                    src={`${ANH_GOC}${homNay.anh}.jpg`}
                    alt={homNay.bai.tieu_de}
                    decoding="async"
                    onError={() => setHnErr(true)}
                  />
                ) : (
                  <div className="spot-fallback" aria-hidden="true">
                    <ImageOff size={28} />
                  </div>
                )}
              </figure>
              <div className="tc-hn-than">
                <h2 id="hn-h" className="tc-hn-nhan">Hôm nay ở Huế</h2>
                <p className="tc-hn-ten">{homNay.bai.tieu_de}</p>
                {homNay.bai.tom_tat && <p className="tc-hn-tt">{homNay.bai.tom_tat}</p>}
                <div className="tc-hn-meta">
                  <span className="tc-hn-loai">
                    {LOAI_CON[homNay.bai.loai_con] ?? LINH_VUC.find(lv => lv.id === homNay.bai.linh_vuc)?.ten ?? "Tổng quan"}
                  </span>
                  <span className="btn-glass spot-act-btn">Đọc bài chi tiết</span>
                </div>
              </div>
            </a>
          </section>
        )}

        <section className="sec" aria-labelledby="dn-h">
          <div className="sec-head">
            <div>
              <h2 id="dn-h" className="sec-title chu-hien">Điểm dừng chân nổi bật ở Cố đô</h2>
              <p className="sec-sub">Từ quần thể cung đình bên bờ Bắc sông Hương đến đồi thông Thủy Xuân và phá Tam Giang lúc hoàng hôn.</p>
            </div>
            <a className="btn-glass" href="#/kham-pha">Xem tất cả điểm đến →</a>
          </div>

          <div className="featured-grid">
            {DIEM.map((d, i) => {
              const baiId = maBai(d.bai);
              const imgSrc = `${ANH_LICH}${d.anh}.jpg`;
              return (
                <article key={d.id} className="spot-card hien" style={{ "--n": i % 3 }}>
                  <SpotImage
                    src={imgSrc}
                    alt={d.ten}
                    tag={d.tag}
                    onZoom={(s, cap) => setLightbox({ src: s, caption: cap, alt: cap })}
                  />
                  <div className="spot-body">
                    <h3>{d.ten}</h3>
                    <p>{d.mo}</p>
                    <div className="spot-actions">
                      {baiId && (
                        <a className="btn-glass spot-act-btn" href={baiHref(baiId)}>Đọc bài</a>
                      )}
                      {coBanDo && (
                        <a className="btn-glass spot-act-btn" href={banDoHref(d.id)}>
                          <MapPin size={13} aria-hidden="true" />
                          Bản đồ
                        </a>
                      )}
                      <button
                        type="button"
                        className="btn-coral spot-act-btn"
                        onClick={() => onAskAbout(d.ten)}
                      >
                        Hỏi trợ lý
                      </button>
                    </div>
                  </div>
                </article>
              );
            })}
          </div>
        </section>

        <section className="khoi" aria-labelledby="kp-h">
          <h2 id="kp-h" className="sec-title chu-hien">Khám phá theo lĩnh vực</h2>
          <p className="sec-sub">Ẩm thực, di tích, lễ hội, nghệ thuật biểu diễn và kinh nghiệm đi lại ở Huế.</p>
          <div className="tc-kham">
            {LINH_VUC.map((lv, i) => {
              const n = soBai(bai, lv.id);
              return (
                <a key={lv.id} className="tc-o nang hien" style={{ "--n": i % 3 }} href={`#/kham-pha/${lv.id}`}>
                  {!lvErrs[lv.id] && (
                    <picture>
                      <source media={MAN_NHO} srcSet={ANH_LINH_VUC[lv.id].srcNho} />
                      <img
                        src={ANH_LINH_VUC[lv.id].src}
                        alt=""
                        loading="lazy"
                        onError={() => setLvErrs(prev => ({ ...prev, [lv.id]: true }))}
                      />
                    </picture>
                  )}
                  <div className="nhan">
                    <h3>{lv.ten}</h3>
                    <p>{lv.mo}</p>
                    {n != null && <span className="tc-dem">{n} bài</span>}
                  </div>
                </a>
              );
            })}
          </div>
          {dai}
        </section>

        {coLich && (
          <section className="tc-ke hien" aria-labelledby="lc-h">
            <div>
              <h2 id="lc-h" className="sec-title">Lên kế hoạch đi Huế</h2>
              <p className="sec-sub">Chọn số ngày, người đi cùng và sở thích để xếp lịch theo từng buổi gắn trực tiếp lên bản đồ.</p>
            </div>
            <a className="btn-gold" href="#/len-ke-hoach">Bắt đầu lên kế hoạch</a>
          </section>
        )}
      </div>

      <Lightbox
        open={Boolean(lightbox)}
        src={lightbox?.src}
        alt={lightbox?.alt}
        caption={lightbox?.caption}
        onClose={() => setLightbox(null)}
      />
    </>
  );
}

function ThoiTiet({ tt }) {
  const { tmin, tmax, xs_mua } = tt.hom_nay;
  return (
    <aside className="weather-glass" aria-label="Thời tiết Huế hôm nay">
      <div className="weather-top">
        <div>
          <p className="weather-kicker">Huế hôm nay</p>
          <div className="weather-temp">{tmin}–{tmax} °C</div>
        </div>
        <Sun size={30} className="weather-sun" aria-hidden="true" />
      </div>
      <p className="weather-meta">
        {xs_mua != null ? `Khả năng mưa cao nhất ${xs_mua}% · ` : ""}Cập nhật lúc {tt.cap_nhat}
      </p>
    </aside>
  );
}
