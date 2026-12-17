import { useEffect, useMemo, useRef, useState } from "react";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import { ArrowUpRight, MapPin } from "lucide-react";
import { useTheme } from "../../hieuUng.js";
import { chonLopTile, nguonBanDo } from "../../nguonBanDo.js";
import { banDoHref } from "../../route.js";
import { toaDoHopLe } from "../../toaDo.js";

function buildPopup(point) {
  const wrap = document.createElement("div");
  wrap.className = "uic-pop";
  const name = document.createElement("strong");
  name.className = "uic-pop-ten";
  name.textContent = point.ten;
  wrap.append(name);
  if (typeof point.id === "string" && point.id.trim()) {
    const link = document.createElement("a");
    link.className = "uic-pop-link";
    link.href = banDoHref(point.id.trim());
    link.textContent = "Xem trên bản đồ";
    wrap.append(link);
  }
  return wrap;
}

export default function InlineMiniMapCard({ card }) {
  const { isDark } = useTheme();
  const hostRef = useRef(null);
  const boxRef = useRef(null);
  const mapRef = useRef(null);
  const tileGroupRef = useRef(null);
  const aliveRef = useRef(false);
  const [visible, setVisible] = useState(typeof IntersectionObserver === "undefined");

  const points = useMemo(() => {
    if (!Array.isArray(card?.points)) return [];
    return card.points
      .filter(p => p && typeof p.ten === "string" && p.ten.trim() && toaDoHopLe([p.lat, p.lon]))
      .slice(0, 8)
      .map(p => ({ id: String(p.id || ""), ten: p.ten.trim(), lat: p.lat, lon: p.lon }));
  }, [card?.points]);

  const pointsKey = points.map(p => `${p.id}:${p.lat},${p.lon}`).join("|");
  const nguon = nguonBanDo();
  const canRenderMap = visible && points.length >= 2 && Boolean(nguon);

  useEffect(() => {
    if (visible || !hostRef.current || typeof IntersectionObserver === "undefined") return undefined;
    const observer = new IntersectionObserver(
      entries => {
        if (entries.some(entry => entry.isIntersecting)) {
          setVisible(true);
          observer.disconnect();
        }
      },
      { rootMargin: "120px" },
    );
    observer.observe(hostRef.current);
    return () => observer.disconnect();
  }, [visible]);

  useEffect(() => {
    if (!canRenderMap || !boxRef.current) return undefined;
    let alive = true;
    aliveRef.current = true;
    const map = L.map(boxRef.current, {
      scrollWheelZoom: false,
      dragging: !L.Browser.mobile,
      zoomAnimation: false,
      fadeAnimation: false,
      markerZoomAnimation: false,
      attributionControl: false,
    });
    mapRef.current = map;
    const tileGroup = L.layerGroup().addTo(map);
    tileGroupRef.current = tileGroup;
    const pinGroup = L.layerGroup().addTo(map);

    points.forEach((point, idx) => {
      if (!alive || !map._mapPane) return;
      const icon = L.divIcon({
        className: "uic-pin",
        html: String(idx + 1),
        iconSize: [24, 24],
        iconAnchor: [12, 12],
      });
      L.marker([point.lat, point.lon], { icon, title: point.ten, alt: point.ten })
        .bindPopup(buildPopup(point))
        .addTo(pinGroup);
    });

    try {
      if (alive && map._mapPane && map.getContainer()?.isConnected) {
        map.fitBounds(L.latLngBounds(points.map(p => [p.lat, p.lon])), {
          padding: [22, 22],
          maxZoom: 15,
          animate: false,
        });
      }
    } catch {
      // Bỏ qua nếu khung bản đồ bị gỡ khỏi DOM trong lúc chuyển trang.
    }

    return () => {
      alive = false;
      aliveRef.current = false;
      tileGroupRef.current = null;
      mapRef.current = null;
      try { map._animatingZoom = false; } catch { /* ignore */ }
      try { map.off(); } catch { /* ignore */ }
      try { map.stop(); } catch { /* ignore */ }
      try { map.closePopup(); } catch { /* ignore */ }
      try { if (map._container) map.remove(); } catch { /* ignore */ }
    };
  }, [canRenderMap, pointsKey]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    const map = mapRef.current;
    const group = tileGroupRef.current;
    if (!aliveRef.current || !map || !group || !nguon || !map._mapPane || !map.getContainer()?.isConnected) return;
    group.clearLayers();
    for (const lop of chonLopTile(nguon, isDark)) {
      L.tileLayer(lop.url, { maxZoom: lop.maxZoom, maxNativeZoom: lop.maxNativeZoom }).addTo(group);
    }
  }, [isDark, canRenderMap, nguon, pointsKey]);

  if (points.length < 2) return null;

  const title = typeof card.title === "string" && card.title.trim() ? card.title.trim() : "Vị trí các địa điểm";
  const mapHref = typeof card.map_href === "string" && card.map_href.startsWith("#/ban-do")
    ? card.map_href
    : "#/ban-do";

  return (
    <section ref={hostRef} className="uic-card" aria-label={title}>
      <header className="uic-head">
        <div className="uic-title-wrap">
          <MapPin size={17} className="uic-icon" aria-hidden="true" />
          <h3 className="uic-title">{title}</h3>
        </div>
        <a className="uic-link" href={mapHref}>
          Mở bản đồ đầy đủ
          <ArrowUpRight size={14} aria-hidden="true" />
        </a>
      </header>

      {nguon ? (
        visible
          ? <div ref={boxRef} className="uic-map-box" role="region" aria-label={title} />
          : <div className="uic-map-loading">Đang chuẩn bị bản đồ…</div>
      ) : null}

      <ul className="uic-pin-list">
        {points.map((point, idx) => (
          <li key={`${point.id}-${idx}`}>
            <a className="uic-pin-chip" href={banDoHref(point.id || undefined)}>
              <span>{idx + 1}.</span>
              <span>{point.ten}</span>
            </a>
          </li>
        ))}
      </ul>
    </section>
  );
}
