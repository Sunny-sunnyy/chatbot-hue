import { useEffect, useRef, useState } from "react";
import { BookOpen, MapPin, MessageCircle } from "lucide-react";
import { ANH_SON_MAI, ganPhienBanMedia } from "./anh.js";
import { HoverVideoCard } from "./components/HoverVideoCard.jsx";
import { baiHref, banDoHref } from "./route.js";
import { giamChuyenDong } from "./hieuUng.js";
import "./hue_thoi_ky.css";

const ANH = `${import.meta.env.BASE_URL}anh/lich/`;

export const MOC = [
  {
    id: "thuan_hoa",
    nam: "1306",
    ten: "Vùng đất Thuận Hóa",
    anh: "pha_tam_giang",
    alt: "Phá Tam Giang lúc bình minh",
    baiId: "travel/places/Phá Tam Giang.md",
    banDoId: "pha_tam_giang",
    tenLink: "Phá Tam Giang",
    chu: "Trong hai năm 1306–1307, hai châu Ô và Lý nhập vào Đại Việt, rồi đổi tên thành châu Thuận và châu Hóa.",
  },
  {
    id: "chua_nguyen",
    nam: "1601 – 1774",
    ten: "Đất của các chúa Nguyễn",
    anh: "chua_thien_mu",
    alt: "Chùa Thiên Mụ bên sông Hương",
    baiId: "heritages/heritage/Chùa Thiên Mụ.md",
    banDoId: "chua_thien_mu",
    tenLink: "Chùa Thiên Mụ",
    chu: "Năm 1601, chúa Tiên Nguyễn Hoàng cho dựng chùa Thiên Mụ. Năm 1636, các chúa Nguyễn đặt thủ phủ ở Kim Long. Năm 1687, thủ phủ chuyển đến Phú Xuân, năm 1712 chuyển sang Bác Vọng rồi năm 1738 trở lại Phú Xuân.",
  },
  {
    id: "tay_son",
    nam: "1788",
    ten: "Quang Trung lên ngôi",
    anh: "dan_nam_giao",
    alt: "Minh họa đoàn chiến thuyền Tây Sơn năm 1788 tại Huế",
    ghiChuAnh: "Minh họa thủy quân Tây Sơn",
    baiId: null,
    banDoId: null,
    tenLink: "Quang Trung lên ngôi ở núi Bân",
    chu: "Cuối năm 1788, Nguyễn Huệ cho dựng đàn tế trên núi Bân, gần núi Ngự Bình, và lên ngôi hoàng đế, lấy niên hiệu Quang Trung, rồi tiến quân ra Bắc đánh quân Thanh. Phú Xuân trở thành kinh đô của nhà Tây Sơn.",
  },
  {
    id: "kinh_do_nguyen",
    nam: "1802 – 1945",
    ten: "Kinh đô của nhà Nguyễn",
    anh: "kinh_thanh",
    alt: "Kinh thành Huế",
    baiId: "heritages/heritage/Kinh thành Huế.md",
    banDoId: "kinh_thanh",
    tenLink: "Kinh thành Huế",
    chu: "Năm 1802, vua Gia Long chọn Phú Xuân làm kinh đô, và Huế giữ vai trò này trong 143 năm. Kinh thành được khởi công năm 1805. Tới năm 1832, dưới thời vua Minh Mạng, công trình cơ bản hoàn thành, tường đất được ốp gạch vồ và đá.",
  },
  {
    id: "dong_tay",
    nam: "1884 – 1945",
    ten: "Gặp gỡ Đông – Tây",
    anh: "lang_khai_dinh",
    alt: "Minh họa cầu Trường Tiền và áo dài giai đoạn 1937–1945 tại Huế",
    ghiChuAnh: "Minh họa giai đoạn 1937–1945",
    baiId: "heritages/heritage/Lăng Khải Định.md",
    banDoId: "lang_khai_dinh",
    tenLink: "Lăng Khải Định",
    chu: "Thời Pháp thuộc, công trình cung đình bắt đầu dùng vật liệu và kiểu dáng phương Tây, tiêu biểu là lăng Khải Định, xây từ 1920 tới 1931. Ngày 30/08/1945, vua Bảo Đại, vị vua cuối cùng của nhà Nguyễn, làm lễ thoái vị tại Ngọ Môn.",
  },
  {
    id: "di_san",
    nam: "1993 – nay",
    ten: "Di sản của thế giới",
    anh: "dai_noi",
    alt: "Đại Nội Huế",
    baiId: "heritages/heritage/Đại Nội Huế.md",
    banDoId: "dai_noi",
    tenLink: "Đại Nội Huế",
    chu: "Chiến tranh để lại nhiều cung điện đổ nát. Ngày 11/12/1993, UNESCO ghi danh các di tích của Cố đô vào danh mục di sản thế giới, lần đầu Việt Nam có một di sản như vậy. Năm 2003 tới lượt Nhã nhạc cung đình. Điện Thái Hòa trùng tu xong năm 2024, và từ 01/01/2025 Huế là thành phố trực thuộc Trung ương.",
  },
];

export function HueQuaCacThoiKy({ onAskAbout = null }) {
  const [dang, setDang] = useState(0);
  const buoc = useRef([]);

  useEffect(() => {
    const io = new IntersectionObserver(
      es => es.forEach(e => { if (e.isIntersecting) setDang(Number(e.target.dataset.i)); }),
      { rootMargin: "-42% 0px -42% 0px" }
    );
    buoc.current.forEach(el => el && io.observe(el));
    return () => io.disconnect();
  }, []);

  function nhayToi(i) {
    setDang(i);
    buoc.current[i]?.scrollIntoView({ behavior: giamChuyenDong() ? "auto" : "smooth", block: "center" });
  }

  return (
    <section id="hue-qua-cac-thoi-ky" className="tk" aria-labelledby="tk-h">
      <div>
        <h2 id="tk-h" className="khoi-h">Huế qua các thời kỳ</h2>
        <p className="tk-phu">Sáu mốc lịch sử, từ vùng đất Thuận Hóa tới thành phố di sản hôm nay — bấm vào từng mốc để chuyển nhanh.</p>

        <div className="tk-nav" role="group" aria-label="Chọn mốc thời kỳ">
          {MOC.map((m, i) => (
            <button key={m.id} type="button" className="chip chip-sm" aria-pressed={i === dang} onClick={() => nhayToi(i)}>
              {m.nam}
            </button>
          ))}
        </div>

        <div className="tk-cot">
          <div className="tk-ghim" aria-hidden="true">
            <div className="tk-khung-anh">
              {MOC.map((m, i) => {
                const vid = ANH_SON_MAI.thoiKyVideo[m.id];
                const posterSrc = vid?.poster || ganPhienBanMedia(`${ANH}${m.anh}.jpg`);
                return (
                  <HoverVideoCard
                    key={m.id}
                    mode="active"
                    active={i === dang}
                    imgSrc={posterSrc}
                    alt=""
                    webmSrc={vid?.webm}
                    mp4Src={vid?.mp4}
                    className={`tk-moc-media${i === dang ? " tk-anh-dang" : ""}`}
                  />
                );
              })}
              <div className="tk-khung-meta">
                <span className="tk-buoc-so">{String(dang + 1).padStart(2, "0")} / {String(MOC.length).padStart(2, "0")}</span>
                <span className="tk-nam-lon">{MOC[dang].nam}</span>
                <span className="tk-ten-lon">{MOC[dang].ten}</span>
                {MOC[dang].ghiChuAnh && <span className="tk-ghi-chu-anh">{MOC[dang].ghiChuAnh}</span>}
              </div>
            </div>
            <div className="tk-tien"><i style={{ transform: `scaleX(${(dang + 1) / MOC.length})` }} /></div>
          </div>

          <ol className="tk-moc">
            {MOC.map((m, i) => {
              const vid = ANH_SON_MAI.thoiKyVideo[m.id];
              const posterSrc = vid?.poster || ganPhienBanMedia(`${ANH}${m.anh}.jpg`);
              return (
                <li
                  key={m.id}
                  ref={el => { buoc.current[i] = el; }}
                  data-i={i}
                  className={`tk-buoc${i === dang ? " tk-dang" : ""}`}
                >
                  <button
                    type="button"
                    className={`tk-nut-cham${i === dang ? " timeline-glow" : ""}`}
                    aria-label={`Nhảy tới mốc ${m.nam}`}
                    onClick={() => nhayToi(i)}
                  />
                  <img
                    className="tk-anh-nho"
                    src={posterSrc}
                    alt={m.alt}
                    loading="lazy"
                    decoding="async"
                    onError={e => { e.currentTarget.style.display = "none"; }}
                  />
                  {m.ghiChuAnh && <p className="tk-chu-thich-nho">{m.ghiChuAnh}</p>}
                  <p className="tk-nam">{m.nam}</p>
                  <h3>{m.ten}</h3>
                  <p className="tk-chu">{m.chu}</p>
                  <div className="tk-links">
                    {m.baiId && (
                      <a className="chip chip-sm" href={baiHref(m.baiId)}>
                        <BookOpen size={14} aria-hidden="true" />
                        Đọc bài chi tiết
                      </a>
                    )}
                    {m.banDoId && (
                      <a className="chip chip-sm" href={banDoHref(m.banDoId)}>
                        <MapPin size={14} aria-hidden="true" />
                        Xem trên Bản đồ
                      </a>
                    )}
                    {onAskAbout ? (
                      <button type="button" className="chip chip-sm" onClick={() => onAskAbout(m.tenLink)}>
                        <MessageCircle size={14} aria-hidden="true" />
                        Hỏi trợ lý
                      </button>
                    ) : (
                      <a className="chip chip-sm" href="#/tro-ly">
                        <MessageCircle size={14} aria-hidden="true" />
                        Hỏi trợ lý
                      </a>
                    )}
                  </div>
                </li>
              );
            })}
          </ol>
        </div>
      </div>
    </section>
  );
}
