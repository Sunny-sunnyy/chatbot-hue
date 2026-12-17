import { useState } from "react";
import { Images } from "lucide-react";

function isSafeImageSrc(src) {
  return typeof src === "string" && src.startsWith("/anh/") && src.endsWith(".jpg") && !src.includes("..");
}

export function VisualEvidenceTray({ card }) {
  const [failed, setFailed] = useState(() => new Set());
  const rawItems = Array.isArray(card?.items) ? card.items : [];
  const items = rawItems
    .filter(
      item =>
        item
        && typeof item.ten === "string"
        && item.ten.trim()
        && isSafeImageSrc(item.src)
        && typeof item.href === "string"
        && item.href.startsWith("#/"),
    )
    .slice(0, 4);

  if (items.length < 2) return null;

  const visible = items.filter(item => !failed.has(item.bai_id || item.src));
  if (visible.length === 0) return null;

  const title = typeof card.title === "string" && card.title.trim()
    ? card.title.trim()
    : "Hình ảnh từ nguồn tham khảo";

  function markFailed(key) {
    setFailed(prev => {
      if (prev.has(key)) return prev;
      const next = new Set(prev);
      next.add(key);
      return next;
    });
  }

  return (
    <section className="uic-card" aria-label={title}>
      <header className="uic-head">
        <div className="uic-title-wrap">
          <Images size={17} className="uic-icon" aria-hidden="true" />
          <h3 className="uic-title">{title}</h3>
        </div>
      </header>
      <div className="uic-ev-grid">
        {visible.map((item, idx) => {
          const key = item.bai_id || item.src || String(idx);
          return (
            <a key={key} className="uic-ev-item" href={item.href} aria-label={`Đọc bài “${item.ten.trim()}”`}>
              <span className="uic-ev-frame">
                <img
                  src={`${import.meta.env.BASE_URL}${item.src.slice(1)}`}
                  alt={item.ten.trim()}
                  loading="lazy"
                  decoding="async"
                  onError={() => markFailed(key)}
                />
              </span>
              <span className="uic-ev-title">{item.ten.trim()}</span>
            </a>
          );
        })}
      </div>
    </section>
  );
}
