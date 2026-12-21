import { useState } from "react";
import { ChevronDown, Images } from "lucide-react";
import { ganPhienBanMedia } from "../../anh.js";

function isSafeImageSrc(src) {
  return typeof src === "string" && src.startsWith("/anh/") && src.endsWith(".jpg") && !src.includes("..");
}

export function VisualEvidenceTray({ card }) {
  const [expanded, setExpanded] = useState(false);
  const [failed, setFailed] = useState(() => new Set());
  const rawItems = Array.isArray(card?.items) ? card.items : [];
  const seenKeys = new Set();
  const seenTitles = new Set();
  const items = [];
  for (const item of rawItems) {
    if (
      !item
      || typeof item.ten !== "string"
      || !item.ten.trim()
      || !isSafeImageSrc(item.src)
      || typeof item.href !== "string"
      || !item.href.startsWith("#/")
    ) {
      continue;
    }
    const cleanTitle = item.ten.trim();
    const key = item.bai_id || item.src;
    const normTitle = cleanTitle.toLowerCase();
    if (seenKeys.has(key) || seenTitles.has(normTitle)) continue;
    seenKeys.add(key);
    seenTitles.add(normTitle);
    items.push({ ...item, ten: cleanTitle, _key: key });
    if (items.length >= 4) break;
  }

  if (items.length < 2) return null;

  const visible = items.filter(item => !failed.has(item._key));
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
    <section className={`uic-card uic-collapsible${expanded ? " is-open" : ""}`} aria-label={title}>
      <button
        type="button"
        className="uic-toggle"
        aria-expanded={expanded}
        onClick={() => setExpanded(prev => !prev)}
      >
        <span className="uic-title-wrap">
          <Images size={16} className="uic-icon" aria-hidden="true" />
          <span className="uic-toggle-title">{title}</span>
          <span className="uic-toggle-count">{visible.length}</span>
        </span>
        <ChevronDown size={15} className={expanded ? "uic-chev is-open" : "uic-chev"} aria-hidden="true" />
      </button>

      {expanded && (
        <div className="uic-body">
          <div className="uic-ev-grid">
            {visible.map(item => (
              <a key={item._key} className="uic-ev-item" href={item.href} aria-label={`Đọc bài “${item.ten}”`}>
                <span className="uic-ev-frame" aria-hidden="true">
                  <img
                    src={ganPhienBanMedia(`${import.meta.env.BASE_URL}${item.src.slice(1)}`)}
                    alt=""
                    loading="lazy"
                    decoding="async"
                    onError={() => markFailed(item._key)}
                  />
                </span>
                <span className="uic-ev-title">{item.ten}</span>
              </a>
            ))}
          </div>
        </div>
      )}
    </section>
  );
}
