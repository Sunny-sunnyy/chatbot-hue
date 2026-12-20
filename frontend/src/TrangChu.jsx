import { useMemo, useState } from "react";
import {
  BedDouble,
  CalendarRange,
  CloudRain,
  Compass,
  ImageOff,
  Map,
  MapPin,
  Play,
  Search,
  Sun,
  ZoomIn,
} from "lucide-react";
import { ANH_DAU_TRANG, ANH_SON_MAI, MAN_NHO } from "./anh.js";
import { LINH_VUC } from "./chung.jsx";
import { HoverVideoCard } from "./components/HoverVideoCard.jsx";
import { HueTrailerModal } from "./components/HueTrailerModal.jsx";
import { TiltCard } from "./components/MotionEffects.jsx";
import { muaNayOHue } from "./homNay.js";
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
    tag: "Kinh thành",
    mo: "Quần thể cung điện, điện Thái Hòa và Ngọ Môn giữa lòng Kinh thành Huế.",
  },
  {
    id: "chua_thien_mu",
    anh: "chua_thien_mu",
    bai: "Chùa Thiên Mụ.md",
    ten: "Chùa Thiên Mụ",
    tag: "Kim Long",
    mo: "Tháp Phước Duyên bảy tầng soi bóng bên bờ bắc sông Hương.",
  },
  {
    id: "lang_khai_dinh",
    anh: "lang_khai_dinh",
    bai: "Lăng Khải Định.md",
    ten: "Lăng Khải Định",
    tag: "Thủy Xuân",
    mo: "Kiến trúc giao thoa Đông – Tây tinh xảo với nghệ thuật khảm sành sứ.",
  },
  {
    id: "cau_truong_tien",
    anh: "cau_truong_tien",
    bai: "Cầu Trường Tiền.md",
    ten: "Cầu Trường Tiền",
    tag: "Trung tâm",
    mo: "Sáu vài mười hai nhịp nối hai bờ sông Hương rực sáng về đêm.",
  },
  {
    id: "doi_thien_an",
    anh: "doi_thien_an",
    bai: "Đồi Thiên An.md",
    ten: "Đồi Thiên An",
    tag: "Thủy Xuân",
    mo: "Đồi thông xanh và công trình rồng độc đáo bên hồ Thủy Tiên.",
  },
  {
    id: "pha_tam_giang",
    anh: "pha_tam_giang",
    bai: "Phá Tam Giang.md",
    ten: "Phá Tam Giang",
    tag: "Đầm phá",
    mo: "Mặt nước mênh mông, bình yên giữa ráng chiều trên vùng đầm phá.",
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

function formatNgayViet(date = new Date()) {
  const s = new Intl.DateTimeFormat("vi-VN", {
    weekday: "long",
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
    timeZone: "Asia/Ho_Chi_Minh",
  }).format(date);
  return s.charAt(0).toUpperCase() + s.slice(1);
}

export function TrangChu({ bai, tinhNang, thoiTiet, isLight = false, onAsk, onAskAbout, dai = null }) {
  const [cau, setCau] = useState("");
  const [lightbox, setLightbox] = useState(null);
  const [trailerOpen, setTrailerOpen] = useState(false);
  const [hnHover, setHnHover] = useState(false);
  const [lvHoverId, setLvHoverId] = useState(null);
  const ngayHomNay = useMemo(() => formatNgayViet(), []);

  function submit(event) {
    event.preventDefault();
    if (cau.trim() && onAsk(cau)) setCau("");
  }

  const maBai = duoi => (bai || []).find(b => b.id.endsWith(duoi))?.id;
  const muaNay = useMemo(() => muaNayOHue(bai), [bai]);
  const coBanDo = Boolean(tinhNang?.ban_do_lich);
  const coLich = Boolean(tinhNang?.lich_trinh_bieu_mau);
  const heroAnh = ANH_DAU_TRANG.song;

  return (
    <>
      <section className="hero-wrap" aria-labelledby="hero-h">
        <div className="hero-bg" aria-hidden="true">
          <picture>
            <source media={MAN_NHO} srcSet={heroAnh.srcNho} />
            <img
              className="show hero-ken-burns"
              src={heroAnh.src}
              alt="Cầu Trường Tiền soi bóng trên dòng sông Hương, Huế"
              fetchPriority="high"
              decoding="async"
            />
          </picture>
        </div>
        <div className="hero-scrim" aria-hidden="true" />

        <div className="hero-inner">
          <div>
            <span className="hero-eyebrow vao" style={{ "--n": 0 }}>Cẩm nang Cố đô Huế</span>
            <h1 id="hero-h" className="hero-h1 vao" style={{ "--n": 1 }}>
              Khám phá <em>Huế</em> theo nhịp của riêng bạn
            </h1>
            <p className="hero-lead vao" style={{ "--n": 2 }}>
              Di sản trăm năm, hương vị phố cổ và nhịp sống chậm rãi bên dòng sông Hương.
            </p>

            <form className="hero-ask-stack vao" style={{ "--n": 3 }} onSubmit={submit}>
              <label className="sr-only" htmlFor="hero-ask-input">Câu hỏi cho Trợ lý AI</label>
              <div className="hero-ask-box shimmer-border">
                <div className="hero-ask-inner">
                  <Search size={16} className="hero-ask-ic" aria-hidden="true" />
                  <input
                    id="hero-ask-input"
                    type="text"
                    value={cau}
                    onChange={e => setCau(e.target.value)}
                    placeholder="Bạn muốn hỏi gì về Huế?"
                    autoComplete="off"
                    maxLength={500}
                  />
                </div>
              </div>
              <div className="hero-ask-actions">
                <button type="submit" className="btn-gold nhan-nut">
                  <Search size={15} aria-hidden="true" />
                  Hỏi Trợ lý
                </button>
                {coLich && (
                  <a className="btn-glass nhan-nut" href="#/len-ke-hoach">
                    <CalendarRange size={15} aria-hidden="true" />
                    Xếp lịch
                  </a>
                )}
                <button type="button" className="btn-glass btn-trailer nhan-nut" onClick={() => setTrailerOpen(true)}>
                  <span className="btn-trailer-ic" aria-hidden="true">
                    <Play size={12} fill="currentColor" />
                  </span>
                  Xem phim ngắn về Huế (20s)
                </button>
              </div>
            </form>
          </div>

          <aside className="hero-side vao" style={{ "--n": 3 }}>
            <ThoiTiet tt={tinhNang?.thoi_tiet && thoiTiet?.trang_thai === "ok" ? thoiTiet : null} ngay={ngayHomNay} />

            <div className="quick-doors">
              {coLich && (
                <a className="door-card" href="#/len-ke-hoach">
                  <strong>
                    <CalendarRange size={16} className="door-ic-gold" aria-hidden="true" />
                    Lịch trình
                  </strong>
                  <span>Chia buổi &amp; bản đồ</span>
                </a>
              )}
              <a className="door-card" href="#/cho-o">
                <strong>
                  <BedDouble size={16} className="door-ic-coral" aria-hidden="true" />
                  Chỗ ở
                </strong>
                <span>Khách sạn &amp; homestay</span>
              </a>
              {coBanDo && (
                <a className="door-card" href="#/ban-do">
                  <strong>
                    <Map size={16} className="door-ic-jade" aria-hidden="true" />
                    Bản đồ
                  </strong>
                  <span>Điểm đến, quán &amp; chỗ ở</span>
                </a>
              )}
              <a className="door-card" href="#/kham-pha">
                <strong>
                  <Compass size={16} className="door-ic-gold" aria-hidden="true" />
                  Khám phá
                </strong>
                <span>Di tích, ẩm thực, lễ hội</span>
              </a>
            </div>
          </aside>
        </div>
      </section>

      <div className="khung">
        {muaNay && (
          <section className="tc-hn" aria-labelledby="hn-h">
            <TiltCard
              as="a"
              className="tc-hn-the nang hien"
              href={muaNay.baiId ? baiHref(muaNay.baiId) : `#/kham-pha/${muaNay.linh_vuc}`}
              onMouseEnter={() => setHnHover(true)}
              onMouseLeave={() => setHnHover(false)}
            >
              <figure className="tc-hn-anh">
                <HoverVideoCard
                  imgSrc={ANH_SON_MAI.mua[muaNay.id]?.src || ANH_SON_MAI.mua.thu.src}
                  fallbackImgSrc={ANH_SON_MAI.mua[muaNay.id]?.fallback || ANH_SON_MAI.mua.thu.src}
                  alt={muaNay.tieu_de}
                  webmSrc={ANH_SON_MAI.mua[muaNay.id]?.webm}
                  mp4Src={ANH_SON_MAI.mua[muaNay.id]?.mp4}
                  hovered={hnHover}
                />
              </figure>
              <div className="tc-hn-than">
                <h2 id="hn-h" className="tc-hn-nhan">{muaNay.nhan}</h2>
                <p className="tc-hn-ten">{muaNay.tieu_de}</p>
                <p className="tc-hn-tt">{muaNay.mo_ta}</p>
                <div className="tc-hn-meta">
                  <span className="tc-hn-loai">Gợi ý theo mùa</span>
                  <span className="btn-glass spot-act-btn">Khám phá gợi ý</span>
                </div>
              </div>
            </TiltCard>
          </section>
        )}

        <section className="sec" aria-labelledby="dn-h">
          <div className="sec-head">
            <div>
              <h2 id="dn-h" className="sec-title chu-hien">Những điểm hẹn mang hồn Cố đô</h2>
              <p className="sec-sub">Từ hoàng thành uy nghi, mái chùa soi bóng nước đến sắc chiều buông chậm trên đầm phá.</p>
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
                        className="btn-soft-accent spot-act-btn"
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
          <h2 id="kp-h" className="sec-title chu-hien">Khám phá theo sở thích</h2>
          <p className="sec-sub">Chọn một chủ đề bạn thích để bắt đầu — từ di tích cổ kính, quán ngon quen thuộc đến lễ hội và nghệ thuật.</p>
          <div className="tc-kham">
            {LINH_VUC.map((lv, i) => {
              const sm = ANH_SON_MAI.linhVuc[lv.id];
              return (
                <TiltCard
                  as="a"
                  key={lv.id}
                  className="tc-o nang hien"
                  style={{ "--n": i % 3 }}
                  href={`#/kham-pha/${lv.id}`}
                  onMouseEnter={() => setLvHoverId(lv.id)}
                  onMouseLeave={() => setLvHoverId(curr => (curr === lv.id ? null : curr))}
                >
                  {sm?.src && (
                    <HoverVideoCard
                      imgSrc={sm.src}
                      fallbackImgSrc={sm.fallback}
                      alt=""
                      webmSrc={sm.webm}
                      mp4Src={sm.mp4}
                      hovered={lvHoverId === lv.id}
                    />
                  )}
                  <div className="nhan">
                    <h3>{lv.ten}</h3>
                    <p>{lv.mo}</p>
                  </div>
                </TiltCard>
              );
            })}
          </div>
          {dai}
        </section>

        {coLich && (
          <section className="tc-ke hien" aria-labelledby="lc-h">
            <div>
              <h2 id="lc-h" className="sec-title">Lên lịch trình cho chuyến đi</h2>
              <p className="sec-sub">Chọn số ngày lưu lại và sở thích, lịch đi từng buổi kèm bản đồ lộ trình sẽ được sắp sẵn cho bạn.</p>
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

      <HueTrailerModal open={trailerOpen} onClose={() => setTrailerOpen(false)} />
    </>
  );
}

const NGUONG_MUA = 60;

function ThoiTiet({ tt, ngay }) {
  const coDuLieu = Boolean(tt?.hom_nay);
  const { tmin, tmax, xs_mua } = tt?.hom_nay || {};
  const coMua = xs_mua != null && xs_mua >= NGUONG_MUA;
  return (
    <aside className="weather-glass" aria-label="Thời tiết Huế hôm nay">
      <div className="weather-top">
        <div>
          <p className="weather-kicker">Huế hôm nay · {ngay}</p>
          <div className="weather-temp">{coDuLieu ? `${tmin}–${tmax} °C` : "Cố đô dịu mát"}</div>
        </div>
        {coMua
          ? <CloudRain size={30} className="weather-rain" aria-hidden="true" />
          : <Sun size={30} className="weather-sun" aria-hidden="true" />}
      </div>
      <p className="weather-meta">
        {coDuLieu
          ? (
            <>
              {xs_mua != null ? `Khả năng mưa ${xs_mua}% · ` : ""}
              <span className="weather-updated">Cập nhật {tt.cap_nhat}</span>
            </>
          )
          : "Gợi ý điểm đến và lịch trình phù hợp thời tiết từng ngày"}
      </p>
    </aside>
  );
}
