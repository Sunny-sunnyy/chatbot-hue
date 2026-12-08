import { useEffect, useState } from "react";
import { ExternalLink, MapPin, Search, ZoomIn } from "lucide-react";

export const MAP_PREFIX = "https://www.google.com/maps/search/";

const ALLOWED_BOOKING_HOSTS = new Set(["www.booking.com", "www.google.com"]);
const TIEN_TO_KHACH_SAN = /^(?:khách\s+sạn(?:\s+ngh[ỉĩ]\s+dưỡng)?|khu\s+ngh[ỉĩ]\s+dưỡng(?:\s+và\s+spa|\s+sinh\s+thái)?)\s+/iu;

/** Kiểm tra link đặt phòng / tìm giá hợp lệ (chỉ nhận HTTPS sạch từ Booking.com hoặc Google). */
export function linkPhongHopLe(url) {
  if (typeof url !== "string" || !url || /[\r\n\0]/.test(url)) return false;
  try {
    const u = new URL(url);
    if (u.protocol !== "https:" || !ALLOWED_BOOKING_HOSTS.has(u.hostname.toLowerCase())) return false;
    let decodedSearch = "";
    try {
      decodedSearch = decodeURIComponent(u.search);
    } catch {
      return false;
    }
    if (u.pathname.includes("..") || u.search.includes("..") || decodedSearch.includes("..") || /%2e%2e/i.test(url)) {
      return false;
    }
    return true;
  } catch {
    return false;
  }
}

function isBookingHost(url) {
  if (!linkPhongHopLe(url)) return false;
  try {
    return new URL(url).hostname.toLowerCase() === "www.booking.com";
  } catch {
    return false;
  }
}

function isGoogleSearchUrl(url) {
  if (!linkPhongHopLe(url)) return false;
  try {
    const u = new URL(url);
    return u.hostname.toLowerCase() === "www.google.com" && u.pathname.startsWith("/search");
  } catch {
    return false;
  }
}

export function lamSachTenKhachSan(ten) {
  const goc = String(ten || "").normalize("NFC").trim();
  const sach = goc.replace(TIEN_TO_KHACH_SAN, "").trim();
  if (!sach || (sach[0] === sach[0].toLowerCase() && sach[0] !== sach[0].toUpperCase())) return goc;
  return sach;
}

function anhKsHopLe(anh) {
  if (typeof anh !== "string") return "";
  const s = anh.trim();
  if (!s || s.includes("..") || !s.startsWith("/anh/") || !/\.(jpg|jpeg|png|webp)$/i.test(s)) return "";
  return `${import.meta.env.BASE_URL}${s.slice(1)}`;
}

function buildGoogleSearchUrl(coSo, { ngayNhan, ngayTra, soNguoi } = {}) {
  const existing = coSo?.deep_links?.tim_gia || coSo?.links?.tim_gia || coSo?.link;
  if (isGoogleSearchUrl(existing)) return existing;
  const parts = [coSo?.ten, coSo?.dia_chi, "Huế"].filter(Boolean);
  if (ngayNhan && ngayTra) parts.push(`${ngayNhan} đến ${ngayTra}`);
  if (Number.isFinite(soNguoi) && soNguoi > 0) parts.push(`${soNguoi} khách`);
  return `https://www.google.com/search?q=${encodeURIComponent(parts.join(" "))}`;
}

function buildBookingUrl(coSo, { ngayNhan, ngayTra, soNguoi } = {}) {
  const existing = coSo?.deep_links?.booking || coSo?.links?.booking || coSo?.link;
  if (isBookingHost(existing)) return existing;
  const cleaned = lamSachTenKhachSan(coSo?.ten) || String(coSo?.ten || "").trim();
  const params = new URLSearchParams({ ss: `${cleaned}, Huế`, lang: "vi" });
  if (ngayNhan && ngayTra) {
    params.set("checkin", ngayNhan);
    params.set("checkout", ngayTra);
  }
  if (Number.isFinite(soNguoi) && soNguoi > 0) {
    params.set("group_adults", String(soNguoi));
  }
  return `https://www.booking.com/searchresults.html?${params.toString()}`;
}

function buildMapUrl(coSo) {
  const existing = coSo?.deep_links?.ban_do || coSo?.links?.ban_do || coSo?.map_url;
  if (typeof existing === "string" && existing.startsWith(MAP_PREFIX)) {
    return existing;
  }
  const query = [coSo?.ten, coSo?.dia_chi, "Huế"].filter(Boolean).join(", ");
  return `${MAP_PREFIX}?api=1&query=${encodeURIComponent(query)}`;
}

/**
 * Thẻ lưu trú dùng chung cho #/cho-o, LichV2 và chat.jsx.
 * Hiển thị đúng 3 nút: Tìm giá & đặt phòng · Booking.com · Xem bản đồ.
 */
export function TheKhachSan({
  coSo,
  ngayNhan = "",
  ngayTra = "",
  soNguoi = 0,
  compact = false,
  anhMacDinh = "",
  onZoomImage = null,
}) {
  const [imgErr, setImgErr] = useState(false);
  const [fallbackErr, setFallbackErr] = useState(false);
  const imgSrc = anhKsHopLe(coSo?.anh);
  const dungAnhThat = Boolean(imgSrc && !imgErr);
  const dungAnhNhom = Boolean(!dungAnhThat && anhMacDinh && !fallbackErr);

  useEffect(() => {
    setImgErr(false);
    setFallbackErr(false);
  }, [imgSrc, anhMacDinh]);

  if (!coSo?.ten) return null;

  const googleUrl = buildGoogleSearchUrl(coSo, { ngayNhan, ngayTra, soNguoi });
  const bookingUrl = buildBookingUrl(coSo, { ngayNhan, ngayTra, soNguoi });
  const mapUrl = buildMapUrl(coSo);
  const meta = [coSo.dia_chi, coSo.vi_tri].filter(Boolean).join(" · ");
  const badge = coSo.xep_hang || coSo.loai_hinh || "";
  const canZoom = Boolean(dungAnhThat && onZoomImage);

  return (
    <article className={`stay-card${compact ? " stay-card-compact" : ""}${!dungAnhThat && !dungAnhNhom ? " stay-card-no-media" : ""}`}>
      {canZoom ? (
        <button
          type="button"
          className="stay-media stay-media-btn"
          aria-label={`Phóng to ảnh ${coSo.ten}`}
          onClick={() => onZoomImage(imgSrc, coSo.ten)}
        >
          <img src={imgSrc} alt={coSo.ten} loading="lazy" decoding="async" onError={() => setImgErr(true)} />
          <span className="stay-zoom-hint" aria-hidden="true">
            <ZoomIn size={14} />
          </span>
        </button>
      ) : dungAnhThat ? (
        <div className="stay-media">
          <img src={imgSrc} alt={coSo.ten} loading="lazy" decoding="async" onError={() => setImgErr(true)} />
        </div>
      ) : dungAnhNhom ? (
        <div className="stay-media">
          <img src={anhMacDinh} alt="" loading="lazy" decoding="async" onError={() => setFallbackErr(true)} />
        </div>
      ) : null}

      <div className="stay-body">
        <div className="stay-top">
          <h3>{coSo.ten}</h3>
          {badge && <span className="stay-badge">{badge}</span>}
        </div>
        {meta && <p className="stay-addr">{meta}</p>}

        <div className="hotel-3btns">
          <a className="h-btn h-btn-main" href={googleUrl} target="_blank" rel="noopener noreferrer">
            <Search size={12} aria-hidden="true" />
            Tìm giá &amp; đặt phòng
          </a>
          <a className="h-btn" href={bookingUrl} target="_blank" rel="noopener noreferrer">
            <ExternalLink size={12} aria-hidden="true" />
            Booking.com
          </a>
          <a className="h-btn" href={mapUrl} target="_blank" rel="noopener noreferrer">
            <MapPin size={12} aria-hidden="true" />
            Xem bản đồ
          </a>
        </div>
      </div>
    </article>
  );
}

export default TheKhachSan;
