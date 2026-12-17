import { Suspense, lazy } from "react";
import { CompareMatrixCard } from "./CompareMatrixCard.jsx";
import { VisualEvidenceTray } from "./VisualEvidenceTray.jsx";
import { WeatherSwapCard } from "./WeatherSwapCard.jsx";
import "./ui_cards.css";

// Nạp lười bản đồ mini để chỉ tải Leaflet khi thật sự có thẻ `inline_mini_map`.
const InlineMiniMapCard = lazy(() => import("./InlineMiniMapCard.jsx"));

function renderCard(card, index) {
  if (!card || typeof card !== "object") return null;
  const key = `${card.kind || "unknown"}-${index}`;
  switch (card.kind) {
    case "compare_matrix":
      return <CompareMatrixCard key={key} card={card} />;
    case "inline_mini_map":
      return (
        <Suspense key={key} fallback={<div className="uic-map-loading">Đang tải bản đồ…</div>}>
          <InlineMiniMapCard card={card} />
        </Suspense>
      );
    case "weather_swap":
      return <WeatherSwapCard key={key} card={card} />;
    case "visual_evidence_tray":
      return <VisualEvidenceTray key={key} card={card} />;
    default:
      return null;
  }
}

export default function UiCardRenderer({ cards }) {
  if (!Array.isArray(cards) || cards.length === 0) return null;
  const rendered = cards.slice(0, 2).map(renderCard).filter(Boolean);
  if (rendered.length === 0) return null;
  return <div className="uic-stack">{rendered}</div>;
}
