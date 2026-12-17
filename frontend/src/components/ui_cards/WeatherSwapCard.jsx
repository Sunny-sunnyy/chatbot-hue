import { Calendar, CloudRain } from "lucide-react";

export function WeatherSwapCard({ card }) {
  const ngay = typeof card?.ngay === "string" ? card.ngay.trim() : "";
  const moTa = typeof card?.mo_ta === "string" ? card.mo_ta.trim() : "";
  if (!ngay && !moTa) return null;

  const title = typeof card.title === "string" && card.title.trim()
    ? card.title.trim()
    : (ngay ? `Gợi ý tránh mưa · ${ngay}` : "Gợi ý tránh mưa");
  const pct = typeof card.xac_suat_mua === "number" && Number.isFinite(card.xac_suat_mua)
    ? Math.max(0, Math.min(100, Math.round(card.xac_suat_mua)))
    : null;
  const suggestions = Array.isArray(card.goi_y_trong_nha)
    ? card.goi_y_trong_nha.filter(item => item && typeof item.ten === "string" && item.ten.trim()).slice(0, 3)
    : [];
  const actionHref = typeof card.action_href === "string" && card.action_href.startsWith("#/")
    ? card.action_href
    : "#/len-ke-hoach";

  return (
    <section className="uic-card uic-weather-card" aria-label={title}>
      <header className="uic-head">
        <div className="uic-title-wrap">
          <CloudRain size={17} className="uic-icon" aria-hidden="true" />
          <h3 className="uic-title">{title}</h3>
        </div>
        {pct !== null && <span className="uic-badge">Khả năng mưa {pct}%</span>}
      </header>

      {moTa && <p className="uic-weather-desc">{moTa}</p>}

      {suggestions.length > 0 && (
        <>
          <p className="uic-indoor-label">Điểm tham quan trong nhà gợi ý</p>
          <ul className="uic-indoor-list">
            {suggestions.map((item, idx) => {
              const safeHref = typeof item.href === "string" && item.href.startsWith("#/") ? item.href : null;
              const content = (
                <>
                  <strong>{item.ten.trim()}</strong>
                  {typeof item.khu_vuc === "string" && item.khu_vuc.trim() && (
                    <small>{item.khu_vuc.trim()}</small>
                  )}
                </>
              );
              return (
                <li key={`${item.id || item.ten}-${idx}`}>
                  {safeHref
                    ? <a className="uic-indoor-item" href={safeHref}>{content}</a>
                    : <span className="uic-indoor-item">{content}</span>}
                </li>
              );
            })}
          </ul>
        </>
      )}

      <div className="uic-actions">
        <a className="uic-btn" href={actionHref}>
          <Calendar size={14} aria-hidden="true" />
          Điều chỉnh lịch trình
        </a>
      </div>
    </section>
  );
}
