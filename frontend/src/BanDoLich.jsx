import { useEffect, useRef, useState } from "react";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import { ExternalLink } from "lucide-react";
import { toaDoHopLe } from "./toaDo.js";
import { chonLopTile, nguonBanDo } from "./nguonBanDo.js";
import { giamChuyenDong, useTheme } from "./hieuUng.js";
import { baiHref } from "./route.js";
import { ganPhienBanMedia } from "./anh.js";

// Bản đồ lịch trình: giữ cố định 1 instance L.map, chỉ cập nhật layerGroup khi đổi ngày hoặc theme.
// Giữ `attributionControl: false` theo quyết định 29/11/2026.
export const TUY_CHON_BAN_DO = { scrollWheelZoom: false, dragging: !L.Browser.mobile, attributionControl: false };
const NHAN_BUOI = { sang: "Sáng", chieu: "Chiều", toi: "Tối" };
const MAU_TUYEN_NGAY = ["#F2B84B", "#FB7185", "#2DD4BF", "#38BDF8", "#A3E635"];
const MAU_TUYEN_NGAY_SANG = ["#8A5A0B", "#A6264B", "#0D6E68", "#0369A1", "#4D7C0F"];

function oGhim(item) {
  const div = document.createElement("div");
  div.className = "bd-pop bd-pop-lich";
  if (typeof item.anh === "string" && (item.anh.startsWith("/anh/lich/") || item.anh.startsWith("/anh/kp/")) && item.anh.endsWith(".jpg") && !item.anh.includes("..")) {
    const img = document.createElement("img");
    img.className = "bd-pop-anh";
    img.src = ganPhienBanMedia(import.meta.env.BASE_URL + item.anh.slice(1));
    img.alt = item.ten;
    img.loading = "lazy";
    img.decoding = "async";
    img.onerror = () => img.remove();
    div.append(img);
  }
  const ten = document.createElement("strong");
  ten.className = "bd-pop-ten";
  ten.textContent = `${item.thu_tu}. ${item.ten}`;
  const buoi = document.createElement("div");
  buoi.className = "bd-pop-loai";
  buoi.textContent = [NHAN_BUOI[item.buoi], item.gio].filter(Boolean).join(" · ");
  const links = document.createElement("div");
  links.className = "bd-pop-links";
  if (typeof item.bai_id === "string" && item.bai_id.trim()) {
    const bai = document.createElement("a");
    bai.className = "bd-pop-bai";
    bai.href = baiHref(item.bai_id.trim());
    bai.textContent = "Đọc bài";
    links.append(bai);
  }
  if (item.map_url) {
    const link = document.createElement("a");
    link.href = item.map_url;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    link.textContent = "Mở Google Maps";
    links.append(link);
  }
  div.append(ten, buoi, links);
  return div;
}

export default function BanDoLich({ items, turnKey, activeItemKey = null, onSelectItem = null }) {
  const ngays = [...new Set(items.map(i => i.ngay))];
  const [ngay, setNgay] = useState(ngays[0]);
  const { isDark } = useTheme();
  const goc = useRef(null);
  const khung = useRef(null);
  const mapRef = useRef(null);
  const aliveRef = useRef(false);
  const tileGroupRef = useRef(null);
  const overlayGroupRef = useRef(null);
  const polylineRef = useRef(null);
  const markersRef = useRef(new Map());
  const pendingFocusRef = useRef(null);
  const bayXongRef = useRef(null);
  const onSelectRef = useRef(onSelectItem);
  onSelectRef.current = onSelectItem;

  useEffect(() => {
    if (!ngays.includes(ngay) && ngays.length > 0) setNgay(ngays[0]);
  }, [ngays.join(",")]); // eslint-disable-line react-hooks/exhaustive-deps

  const khoaNgay = ngays.join(",");
  useEffect(() => {
    if (turnKey == null || ngays.length < 2) return undefined;
    const dangDoc = () => {
      const moc = window.innerHeight * 0.4;
      let n = null;
      for (const x of ngays) {
        const khoi = document.getElementById(`ngay-${turnKey}-${x}`);
        if (khoi && khoi.getBoundingClientRect().top <= moc) n = x;
      }
      return n;
    };
    let truoc = dangDoc(), cho = 0, alive = true;
    const xet = () => {
      cho = 0;
      if (!alive || !goc.current || !goc.current.isConnected || getComputedStyle(goc.current).position !== "sticky") return;
      const n = dangDoc();
      if (n != null && n !== truoc) { truoc = n; setNgay(n); }
    };
    const nghe = () => { if (alive && !cho) cho = requestAnimationFrame(xet); };
    window.addEventListener("scroll", nghe, { passive: true });
    return () => { alive = false; window.removeEventListener("scroll", nghe); cancelAnimationFrame(cho); };
  }, [turnKey, khoaNgay]); // eslint-disable-line react-hooks/exhaustive-deps

  const cuaNgay = items.filter(i => i.ngay === ngay);
  const coToaDo = cuaNgay.filter(i => toaDoHopLe(i.toa_do) && Number.isInteger(i.thu_tu) && i.thu_tu > 0);
  const khoa = coToaDo.map(i => `${i.thu_tu}:${i.toa_do}`).join("|");
  const nguon = nguonBanDo();
  const coKhung = coToaDo.length > 0 && !!nguon;

  function mapGanVaoDom(map, alive = aliveRef.current) {
    return Boolean(alive && map && mapRef.current === map && map._mapPane && map.getContainer?.()?.isConnected);
  }

  function mapConSong(map, alive = aliveRef.current) {
    return Boolean(alive && map && mapRef.current === map && map._loaded && map._mapPane && map.getContainer?.()?.isConnected);
  }

  // Khởi tạo cố định 1 instance L.map (tắt zoom/fade animation để tránh timer 250 ms của Leaflet 1.9.4 sau unmount)
  useEffect(() => {
    if (!coKhung || !khung.current) return undefined;
    aliveRef.current = true;
    const map = L.map(khung.current, {
      ...TUY_CHON_BAN_DO,
      zoomAnimation: false,
      fadeAnimation: false,
      markerZoomAnimation: false,
    });
    mapRef.current = map;
    tileGroupRef.current = L.layerGroup().addTo(map);
    overlayGroupRef.current = L.layerGroup().addTo(map);
    return () => {
      aliveRef.current = false;
      bayXongRef.current?.();
      bayXongRef.current = null;
      markersRef.current.clear();
      tileGroupRef.current = null;
      overlayGroupRef.current = null;
      polylineRef.current = null;
      mapRef.current = null;
      try { map._animatingZoom = false; } catch { /* ignore */ }
      try { map.off(); } catch { /* ignore */ }
      try { map.stop(); } catch { /* ignore */ }
      try { map.closePopup(); } catch { /* ignore */ }
      try { if (map._container) map.remove(); } catch { /* ignore */ }
    };
  }, [Boolean(coKhung)]); // eslint-disable-line react-hooks/exhaustive-deps

  // Đổi lớp tile Esri Sáng/Tối theo theme mà không tạo lại L.map
  useEffect(() => {
    const map = mapRef.current;
    const group = tileGroupRef.current;
    if (!mapGanVaoDom(map) || !group || !nguon) return;
    group.clearLayers();
    for (const lop of chonLopTile(nguon, isDark)) {
      L.tileLayer(lop.url, { maxZoom: lop.maxZoom, maxNativeZoom: lop.maxNativeZoom }).addTo(group);
    }
  }, [isDark, Boolean(coKhung)]); // eslint-disable-line react-hooks/exhaustive-deps

  function focusMarker(item) {
    const map = mapRef.current;
    const key = `${item.ngay}-${item.thu_tu}`;
    const marker = markersRef.current.get(key);
    if (!mapConSong(map) || !marker) return false;
    bayXongRef.current?.();
    bayXongRef.current = null;
    try {
      const targetZoom = Math.max(map.getZoom(), 15);
      if (giamChuyenDong()) {
        map.setView(item.toa_do, targetZoom, { animate: false });
        marker.openPopup();
      } else if (map.getZoom() >= 15 && map.getCenter().distanceTo(L.latLng(item.toa_do)) < 5) {
        marker.openPopup();
      } else {
        const onMoveEnd = () => {
          if (bayXongRef.current === huy) bayXongRef.current = null;
          if (!mapConSong(map)) return;
          try { marker.openPopup(); } catch { /* ignore */ }
        };
        const huy = () => {
          try { map.off("moveend", onMoveEnd); } catch { /* ignore */ }
          try { if (map._mapPane) map.stop(); } catch { /* ignore */ }
        };
        bayXongRef.current = huy;
        map.once("moveend", onMoveEnd);
        try {
          map.flyTo(item.toa_do, targetZoom, { duration: 0.45 });
        } catch {
          huy();
          if (bayXongRef.current === huy) bayXongRef.current = null;
        }
      }
    } catch {
      return false;
    }
    return true;
  }

  // Cập nhật marker + polyline nét đứt khi đổi ngày hoặc danh sách điểm
  useEffect(() => {
    let alive = true;
    const map = mapRef.current;
    const group = overlayGroupRef.current;
    if (!mapGanVaoDom(map, alive) || !group || !coKhung) return undefined;
    group.clearLayers();
    markersRef.current.clear();
    polylineRef.current = null;

    const mauTuyen = (isDark ? MAU_TUYEN_NGAY : MAU_TUYEN_NGAY_SANG)[(ngay - 1) % 5];
    if (coToaDo.length >= 2) {
      polylineRef.current = L.polyline(coToaDo.map(i => i.toa_do), {
        color: mauTuyen,
        weight: 3,
        opacity: 0.82,
        dashArray: "6 6",
      }).addTo(group);
    }

    const bieuTuong = (item, lechX = 0, lechY = 0) => L.divIcon({
      className: `ghim ghim-ngay-${(item.ngay - 1) % 5}`,
      html: String(item.thu_tu),
      iconSize: [30, 30],
      iconAnchor: [15 - lechX, 15 - lechY],
    });

    const laManHep = typeof window !== "undefined" && window.innerWidth <= 820;
    const markers = coToaDo.map(item => {
      const m = L.marker(item.toa_do, {
        icon: bieuTuong(item),
        title: item.ten,
        alt: item.ten,
        keyboard: true,
      }).bindPopup(oGhim(item), {
        autoPanPaddingTopLeft: laManHep ? [16, 72] : [16, 20],
        autoPanPaddingBottomRight: [16, 20],
      });
      m.on("click", () => {
        if (!alive || !aliveRef.current) return;
        onSelectRef.current?.(item);
      });
      m.addTo(group);
      markersRef.current.set(`${item.ngay}-${item.thu_tu}`, m);
      return m;
    });

    function tachGhim() {
      if (!alive || !aliveRef.current || !map || mapRef.current !== map || !map._loaded || !map._mapPane || !map.getContainer()?.isConnected) return;
      const GOC_VANG = 2.399963229728653;
      const MAX_BUOC = 36;
      const daVe = [];
      try {
        for (let i = 0; i < coToaDo.length; i += 1) {
          if (!alive || !aliveRef.current || !map._mapPane || !map.getContainer()?.isConnected) return;
          const item = coToaDo[i];
          const p = map.latLngToContainerPoint(item.toa_do);
          let lechX = 0, lechY = 0;
          for (let buoc = 0; buoc < MAX_BUOC; buoc += 1) {
            const r = buoc === 0 ? 0 : 15 * Math.sqrt(buoc);
            const dx = Math.round(r * Math.cos(buoc * GOC_VANG));
            const dy = Math.round(r * Math.sin(buoc * GOC_VANG));
            if (!daVe.some(q => Math.abs(q.x - (p.x + dx)) < 24 && Math.abs(q.y - (p.y + dy)) < 24)) {
              lechX = dx;
              lechY = dy;
              break;
            }
          }
          daVe.push({ x: p.x + lechX, y: p.y + lechY });
          markers[i].setIcon(bieuTuong(item, lechX, lechY));
        }
      } catch {
        // Bỏ qua nếu bản đồ bị gỡ khỏi DOM giữa khung zoom/chuyển trang.
      }
    }

    map.on("zoomend", tachGhim);
    try {
      map.fitBounds(L.latLngBounds(coToaDo.map(i => i.toa_do)), { padding: [28, 28], maxZoom: 15, animate: false });
    } catch {
      return () => {
        alive = false;
        try { map.off("zoomend", tachGhim); } catch { /* ignore */ }
      };
    }
    tachGhim();

    if (pendingFocusRef.current) {
      const target = coToaDo.find(i => `${i.ngay}-${i.thu_tu}` === pendingFocusRef.current);
      pendingFocusRef.current = null;
      if (target && mapConSong(map, alive)) focusMarker(target);
    }

    return () => {
      alive = false;
      try { map.off("zoomend", tachGhim); } catch { /* ignore */ }
    };
  }, [ngay, khoa, Boolean(coKhung)]); // eslint-disable-line react-hooks/exhaustive-deps

  // Đổi màu đường nối khi đổi Sáng↔Tối mà giữ nguyên zoom, tâm bản đồ và popup đang mở
  useEffect(() => {
    if (!polylineRef.current || !mapGanVaoDom(mapRef.current)) return;
    const mauTuyen = (isDark ? MAU_TUYEN_NGAY : MAU_TUYEN_NGAY_SANG)[(ngay - 1) % 5];
    try { polylineRef.current.setStyle({ color: mauTuyen }); } catch { /* ignore */ }
  }, [isDark, Boolean(coKhung)]); // eslint-disable-line react-hooks/exhaustive-deps

  // Đồng bộ từ bên ngoài (`NgayLich` bấm điểm -> bay tới ghim và bật popup)
  useEffect(() => {
    if (!activeItemKey) return;
    const target = items.find(i => (i.id_muc && i.id_muc === activeItemKey) || `${i.ngay}-${i.thu_tu}` === activeItemKey);
    if (!target || !toaDoHopLe(target.toa_do)) return;
    const markerKey = `${target.ngay}-${target.thu_tu}`;
    if (target.ngay !== ngay) {
      pendingFocusRef.current = markerKey;
      setNgay(target.ngay);
    } else {
      focusMarker(target);
    }
  }, [activeItemKey]); // eslint-disable-line react-hooks/exhaustive-deps

  function chonDiemTrongDs(i) {
    onSelectItem?.(i);
    if (!toaDoHopLe(i.toa_do)) return;
    const markerKey = `${i.ngay}-${i.thu_tu}`;
    if (i.ngay !== ngay) {
      pendingFocusRef.current = markerKey;
      setNgay(i.ngay);
    } else {
      focusMarker(i);
    }
  }

  return (
    <div className="bd" ref={goc}>
      <div className="bd-dau">
        <p className="bd-tieu-de">Bản đồ lịch trình</p>
        {coToaDo.length >= 2 && <span className="bd-chu-giai">Đường nét đứt nối thứ tự tham quan</span>}
      </div>
      {ngays.length > 1 && (
        <div className="bd-ngay" role="group" aria-label="Chọn ngày">
          {ngays.map(n => (
            <button key={n} type="button" className="chip chip-sm" aria-pressed={n === ngay} onClick={() => setNgay(n)}>Ngày {n}</button>
          ))}
        </div>
      )}
      {coKhung
        ? <div ref={khung} className="bd-khung" role="region" aria-label={`Bản đồ các điểm ngày ${ngay}`} />
        : <p className="bd-trong">Các điểm ngày này chưa có vị trí trên bản đồ.</p>}
      <ol className="bd-ds">
        {cuaNgay.map(i => {
          const isActive = activeItemKey != null && ((i.id_muc && i.id_muc === activeItemKey) || `${i.ngay}-${i.thu_tu}` === activeItemKey);
          const coToa = toaDoHopLe(i.toa_do);
          return (
            <li key={`${i.ngay}-${i.thu_tu}`} className={isActive ? "is-active" : undefined}>
              <span className="bd-so" aria-hidden="true">{i.thu_tu}</span>
              {coToa ? (
                <button type="button" className="bd-ds-nut" onClick={() => chonDiemTrongDs(i)}>{i.ten}</button>
              ) : (
                <span className="bd-ds-ten">{i.ten} <small className="bd-ds-thieu">· chưa có trên bản đồ</small></span>
              )}
              {typeof i.map_url === "string" && i.map_url && (
                <a href={i.map_url} target="_blank" rel="noopener noreferrer" className="bd-ds-gmap" title="Mở Google Maps" aria-label={`Mở ${i.ten} trên Google Maps`}>
                  <ExternalLink size={14} aria-hidden="true" />
                </a>
              )}
            </li>
          );
        })}
      </ol>
    </div>
  );
}
