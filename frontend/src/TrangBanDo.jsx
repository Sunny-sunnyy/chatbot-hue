import { useEffect, useMemo, useRef, useState } from "react";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import { BedDouble, Coffee, Compass, RotateCcw, Search, Utensils, X } from "lucide-react";
import { toaDoHopLe } from "./toaDo.js";
import { chonLopTile, nguonBanDo } from "./nguonBanDo.js";
import { TUY_CHON_BAN_DO } from "./BanDoLich.jsx";
import { BIEU_MAU } from "./chung.jsx";
import { boDau } from "./timBai.js";
import { baiHref, banDoHref } from "./route.js";
import { ANH_DAI_DIEN_NHOM, ganPhienBanMedia } from "./anh.js";
import { anhCuaBai } from "./anhBai.js";
import { giamChuyenDong, useTheme } from "./hieuUng.js";
import { docBanDoCache, layBanDo } from "./duLieuCache.js";
import "./co.css";

const LOAI = BIEU_MAU.find(t => t.ten === "so_thich").chon.filter(([ma]) => ma !== "chup_anh");  // [mã, nhãn]
const LOAI_UU_TIEN = ["di_tich", "thien_nhien", "am_thuc", "le_hoi_nghe_thuat"];
const NHAN_THEO_MA = Object.fromEntries(LOAI);
const coDau = s => String(s || "").normalize("NFC").toLowerCase();
function maLoaiChinh(ds) {
  if (Array.isArray(ds)) {
    for (const k of LOAI_UU_TIEN) {
      if (ds.includes(k)) return k;
    }
  }
  return "di_tich";  // điểm chỉ gắn `chup_anh` (Cầu Trường Tiền, Làng nón Tây Hồ, Nhà vườn An Hiên) quy về Di tích
}
const nhanLoai = ds => NHAN_THEO_MA[maLoaiChinh(ds)] || "Di tích";

const BIEU_TUONG_LOP = {
  di_tich: '<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 20h18M5 20V10l7-5 7 5v10"/></svg>',
  thien_nhien: '<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3l6 9h-4l4 6H6l4-6H6l6-9z"/></svg>',
  am_thuc: '<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 11h16a8 8 0 0 1-16 0z"/></svg>',
  le_hoi_nghe_thuat: '<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 18V6l10-2v12"/><circle cx="7" cy="18" r="2"/></svg>',
  chup_anh: '<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="6" width="18" height="13" rx="2"/><circle cx="12" cy="12" r="3"/></svg>',
  quan_an: '<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 2v7c0 1.1.9 2 2 2h4a2 2 0 0 0 2-2V2M7 2v20M21 15V2a5 5 0 0 0-5 5v6c0 1.1.9 2 2 2h3Zm0 0v7"/></svg>',
  ca_phe: '<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M17 8h1a4 4 0 1 1 0 8h-1M3 8h14v9a4 4 0 0 1-4 4H7a4 4 0 0 1-4-4Z"/></svg>',
  cho_o: '<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M2 20v-8a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v8M4 10V6a2 2 0 0 1 2-2h12a2 2 0 0 1 2 2v4"/></svg>',
};

function phanLoaiGhim(d) {
  if (d.lop === "cho_o") return "cho_o";
  if (d.lop === "quan") return d.loai === "ca_phe" ? "ca_phe" : "quan_an";
  return maLoaiChinh(d.loai);
}

function anhGhim(d) {
  if (typeof d.anh === "string" && (d.anh.startsWith("/anh/lich/") || d.anh.startsWith("/anh/khach_san/")) && d.anh.endsWith(".jpg") && !d.anh.includes("..")) {
    return ganPhienBanMedia(import.meta.env.BASE_URL + d.anh.slice(1));
  }
  if (d.lop === "quan" && typeof d.bai_id === "string") {
    const a = anhCuaBai(d.bai_id);
    if (a && !a.kc) return ganPhienBanMedia(`${import.meta.env.BASE_URL}anh/${a.anh}.jpg`);
  }
  return null;
}

function anhMacDinhGhim(d) {
  if (d.lop === "cho_o") {
    return /homestay/i.test(`${d.xep_hang || ""} ${d.ten || ""}`) ? ANH_DAI_DIEN_NHOM.homestay : ANH_DAI_DIEN_NHOM.khach_san;
  }
  if (d.lop === "quan") {
    return d.loai === "ca_phe" ? ANH_DAI_DIEN_NHOM.ca_phe : ANH_DAI_DIEN_NHOM.quan_an;
  }
  return null;
}

function timDiem(ds, tuKhoa) {
  const q = tuKhoa.trim();
  if (!q) return [];
  const qBo = boDau(q), qDau = coDau(q);
  const dung = [], gan = [];
  for (const d of ds) {
    if (coDau(d.ten).includes(qDau)) dung.push(d);
    else if (boDau(d.ten).includes(qBo)) gan.push(d);
  }
  return [...dung, ...gan];
}

function uuTienGhim(d) {
  if (d.lop === "cho_o") return 20;
  if (d.lop === "quan") return 50;
  const dsLoai = d.loai;
  if (Array.isArray(dsLoai)) {
    if (dsLoai.includes("di_tich")) return 300;
    if (dsLoai.includes("thien_nhien")) return 200;
    if (dsLoai.includes("am_thuc")) return 100;
  }
  return 120;
}

function phuDeGhim(d) {
  if (d.lop === "cho_o") return d.xep_hang || "Lưu trú";
  if (d.lop === "quan") return d.loai === "ca_phe" ? "Quán cà phê" : "Quán ăn";
  return nhanLoai(d.loai);
}

function oGhim(d, onAsk) {
  const div = document.createElement("div");
  div.className = "bd-pop";
  const imgSrc = anhGhim(d);
  if (imgSrc) {
    const img = document.createElement("img");
    img.className = "bd-pop-anh";
    img.src = imgSrc;
    img.alt = d.ten;
    img.loading = "lazy";
    img.decoding = "async";
    img.onerror = () => img.remove();
    div.append(img);
  }
  const ten = document.createElement("strong");
  ten.className = "bd-pop-ten";
  ten.textContent = d.ten;
  const loai = document.createElement("div");
  loai.className = "bd-pop-loai";
  loai.textContent = phuDeGhim(d);

  const links = document.createElement("div");
  links.className = "bd-pop-links";
  if (typeof d.bai_id === "string" && d.bai_id.trim()) {
    const bai = document.createElement("a");
    bai.className = "bd-pop-bai";
    bai.href = baiHref(d.bai_id.trim());
    bai.textContent = "Đọc bài";
    links.append(bai);
  }
  const hoiBtn = document.createElement("button");
  hoiBtn.type = "button";
  hoiBtn.className = "bd-pop-btn";
  hoiBtn.textContent = "Hỏi trợ lý";
  hoiBtn.onclick = () => onAsk(d);
  links.append(hoiBtn);

  if (d.lop !== "cho_o") {
    const lich = document.createElement("a");
    lich.href = "#/len-ke-hoach";
    lich.textContent = "Lên lịch";
    links.append(lich);
  }

  if (d.lop === "cho_o" && d.deep_links) {
    if (d.deep_links.tim_gia) {
      const a = document.createElement("a");
      a.href = d.deep_links.tim_gia;
      a.target = "_blank";
      a.rel = "noopener noreferrer";
      a.textContent = "Tìm giá";
      links.append(a);
    }
  }

  const gmapUrl = d.deep_links?.ban_do || d.map_url;
  if (gmapUrl) {
    const link = document.createElement("a");
    link.href = gmapUrl;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    link.textContent = "Xem bản đồ";
    links.append(link);
  }
  div.append(ten, loai, links);
  return div;
}

export default function TrangBanDo({ diemId = null, onAskAbout = null }) {
  const [duLieu, setDuLieu] = useState(() => docBanDoCache());
  const [loi, setLoi] = useState(false);
  const [lopBat, setLopBat] = useState({ diem: true, quan: true, cho_o: false });
  const [loai, setLoai] = useState(null);
  const [tuKhoa, setTuKhoa] = useState("");
  const [moGoiY, setMoGoiY] = useState(false);
  const [chonIdx, setChonIdx] = useState(-1);
  const [activeUid, setActiveUid] = useState(null);

  const { isDark } = useTheme();
  const khung = useRef(null);
  const mapRef = useRef(null);
  const aliveRef = useRef(false);
  const tileGroupRef = useRef(null);
  const markerGroupRef = useRef(null);
  const markersRef = useRef(new Map());
  const bayXongRef = useRef(null);
  const pendingTargetRef = useRef(null);
  const onAskRef = useRef(null);

  function mapGanVaoDom(map, alive = aliveRef.current) {
    return Boolean(alive && map && mapRef.current === map && map._mapPane && map.getContainer?.()?.isConnected);
  }

  function mapConSong(map, alive = aliveRef.current) {
    return Boolean(alive && map && mapRef.current === map && map._loaded && map._mapPane && map.getContainer?.()?.isConnected);
  }

  onAskRef.current = d => {
    if (onAskAbout) onAskAbout(d.ten);
    else window.location.hash = "#/tro-ly";
  };

  const nguon = nguonBanDo();

  useEffect(() => {
    if (duLieu) return undefined;
    let huy = false;
    layBanDo()
      .then(d => { if (!huy) setDuLieu(d); })
      .catch(() => { if (!huy) setLoi(true); });
    return () => { huy = true; };
  }, [duLieu]);

  const hien = useMemo(() => {
    if (!duLieu) return [];
    const uuTienAnh = ds => [...ds].sort((a, b) => Number(Boolean(anhGhim(b))) - Number(Boolean(anhGhim(a))));
    const list = [];
    if (lopBat.diem) list.push(...uuTienAnh(duLieu.diem.filter(d => !loai || maLoaiChinh(d.loai) === loai)));
    if (lopBat.quan) list.push(...uuTienAnh(duLieu.quan));
    if (lopBat.cho_o) list.push(...uuTienAnh(duLieu.choO));
    return list;
  }, [duLieu, lopBat, loai]);

  const khoa = hien.map(d => d.uid).join("|");
  const qTrim = tuKhoa.trim();
  const goiY = useMemo(() => timDiem(duLieu?.tatCa || [], tuKhoa), [duLieu, tuKhoa]);
  const hienGoiY = moGoiY && Boolean(qTrim) && goiY.length > 0;

  // Khởi tạo cố định 1 L.map instance (tắt zoom/fade animation để tránh timer 250 ms của Leaflet 1.9.4 sau unmount)
  useEffect(() => {
    if (!nguon || !khung.current || !duLieu) return undefined;
    aliveRef.current = true;
    const map = L.map(khung.current, {
      ...TUY_CHON_BAN_DO,
      dragging: true,
      scrollWheelZoom: true,
      zoomAnimation: false,
      fadeAnimation: false,
      markerZoomAnimation: false,
    });
    mapRef.current = map;
    tileGroupRef.current = L.layerGroup().addTo(map);
    markerGroupRef.current = L.layerGroup().addTo(map);
    return () => {
      aliveRef.current = false;
      bayXongRef.current?.();
      bayXongRef.current = null;
      markersRef.current.clear();
      tileGroupRef.current = null;
      markerGroupRef.current = null;
      mapRef.current = null;
      try { map._animatingZoom = false; } catch { /* ignore */ }
      try { map.off(); } catch { /* ignore */ }
      try { map.stop(); } catch { /* ignore */ }
      try { map.closePopup(); } catch { /* ignore */ }
      try { if (map._container) map.remove(); } catch { /* ignore */ }
    };
  }, [Boolean(nguon), Boolean(duLieu)]); // eslint-disable-line react-hooks/exhaustive-deps

  // Đổi lớp tile Esri Sáng/Tối theo theme
  useEffect(() => {
    const map = mapRef.current;
    const group = tileGroupRef.current;
    if (!mapGanVaoDom(map) || !group || !nguon) return;
    group.clearLayers();
    for (const lop of chonLopTile(nguon, isDark)) {
      L.tileLayer(lop.url, { maxZoom: lop.maxZoom, maxNativeZoom: lop.maxNativeZoom }).addTo(group);
    }
  }, [isDark, Boolean(nguon), Boolean(duLieu)]); // eslint-disable-line react-hooks/exhaustive-deps

  // Vẽ marker + tách ghim chồng nhau
  useEffect(() => {
    let alive = true;
    const map = mapRef.current;
    const group = markerGroupRef.current;
    if (!mapGanVaoDom(map, alive) || !group || !nguon) return undefined;
    group.clearLayers();
    markersRef.current.clear();

    if (hien.length === 0) return undefined;

    const bieuTuong = (d, lechX = 0, lechY = 0) => {
      const nhom = phanLoaiGhim(d);
      return L.divIcon({
        className: `ghim ghim-bd ghim-bd-${nhom}`,
        html: BIEU_TUONG_LOP[nhom] || BIEU_TUONG_LOP.di_tich,
        iconSize: [28, 28],
        iconAnchor: [14 - lechX, 14 - lechY],
      });
    };

    const laManHep = typeof window !== "undefined" && window.innerWidth <= 820;
    const markers = hien.map(d => {
      const m = L.marker(d.toa_do, {
        icon: bieuTuong(d),
        title: d.ten,
        alt: d.ten,
        keyboard: true,
        zIndexOffset: uuTienGhim(d),
      }).bindPopup(oGhim(d, item => onAskRef.current?.(item)), {
        autoPanPaddingTopLeft: laManHep ? [16, 72] : [16, 20],
        autoPanPaddingBottomRight: [16, 20],
      });
      m.on("click", () => {
        if (!alive || !aliveRef.current) return;
        setActiveUid(d.uid);
      });
      m.addTo(group);
      markersRef.current.set(d.uid, m);
      return m;
    });

    function tachGhim() {
      if (!alive || !aliveRef.current || !map || mapRef.current !== map || !map._loaded || !map._mapPane || !map.getContainer()?.isConnected) return;
      // Xoắn ốc góc vàng (Golden Angle ~137,5°): tách đều tới 60 ghim chồng nhau ở trung tâm Huế
      const GOC_VANG = 2.399963229728653;
      const MAX_BUOC = 60;
      const daVe = [];
      try {
        for (let i = 0; i < hien.length; i += 1) {
          if (!alive || !aliveRef.current || !map._mapPane || !map.getContainer()?.isConnected) return;
          const d = hien[i];
          const p = map.latLngToContainerPoint(d.toa_do);
          let lechX = 0, lechY = 0;
          for (let buoc = 0; buoc < MAX_BUOC; buoc += 1) {
            const r = buoc === 0 ? 0 : 15 * Math.sqrt(buoc);
            const dx = Math.round(r * Math.cos(buoc * GOC_VANG));
            const dy = Math.round(r * Math.sin(buoc * GOC_VANG));
            if (!daVe.some(q => Math.abs(q.x - (p.x + dx)) < 22 && Math.abs(q.y - (p.y + dy)) < 22)) {
              lechX = dx;
              lechY = dy;
              break;
            }
          }
          daVe.push({ x: p.x + lechX, y: p.y + lechY });
          markers[i].setIcon(bieuTuong(d, lechX, lechY));
        }
      } catch {
        // Bỏ qua nếu bản đồ bị gỡ khỏi DOM giữa khung zoom/chuyển trang.
      }
    }

    map.on("zoomend", tachGhim);
    if (!pendingTargetRef.current) {
      try {
        map.fitBounds(L.latLngBounds(hien.map(d => d.toa_do)), { padding: [28, 28], maxZoom: 15, animate: false });
      } catch {
        return () => {
          alive = false;
          try { map.off("zoomend", tachGhim); } catch { /* ignore */ }
        };
      }
    }
    tachGhim();

    if (pendingTargetRef.current) {
      const target = hien.find(x => x.uid === pendingTargetRef.current);
      pendingTargetRef.current = null;
      if (target && mapConSong(map, alive)) toiDiem(target);
    }

    return () => {
      alive = false;
      try { map.off("zoomend", tachGhim); } catch { /* ignore */ }
    };
  }, [khoa, Boolean(nguon), Boolean(duLieu)]); // eslint-disable-line react-hooks/exhaustive-deps

  function toiDiem(d) {
    setMoGoiY(false);
    setChonIdx(-1);
    setActiveUid(d.uid);
    if (!lopBat[d.lop] || (d.lop === "diem" && loai && maLoaiChinh(d.loai) !== loai)) {
      pendingTargetRef.current = d.uid;
      setLopBat(old => ({ ...old, [d.lop]: true }));
      if (d.lop === "diem") setLoai(null);
      return;
    }
    bayXongRef.current?.();
    bayXongRef.current = null;
    const map = mapRef.current;
    const marker = markersRef.current.get(d.uid);
    if (!mapConSong(map) || !marker) return;
    try {
      if (giamChuyenDong()) {
        map.setView(d.toa_do, 16, { animate: false });
        marker.openPopup();
      } else if (map.getZoom() === 16 && map.getCenter().distanceTo(L.latLng(d.toa_do)) < 5) {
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
          map.flyTo(d.toa_do, 16, { duration: 0.55 });
        } catch {
          huy();
          if (bayXongRef.current === huy) bayXongRef.current = null;
        }
      }
    } catch {
      return;
    }
    khung.current?.scrollIntoView?.({ behavior: giamChuyenDong() ? "auto" : "smooth", block: "nearest" });
  }

  function resetZoom() {
    const map = mapRef.current;
    if (!mapConSong(map) || hien.length === 0) return;
    bayXongRef.current?.();
    bayXongRef.current = null;
    setActiveUid(null);
    try {
      map.closePopup();
      const bounds = L.latLngBounds(hien.map(d => d.toa_do));
      map.fitBounds(bounds, { padding: [28, 28], maxZoom: 15, animate: false });
    } catch { /* ignore */ }
  }

  // Hỗ trợ route `#/ban-do/<id>`
  useEffect(() => {
    if (!diemId || !duLieu) return;
    const target = duLieu.tatCa.find(d => d.id === diemId || d.bai_id === diemId);
    if (target) toiDiem(target);
  }, [diemId, duLieu]); // eslint-disable-line react-hooks/exhaustive-deps

  function onTimKeyDown(e) {
    if (e.key === "ArrowDown") {
      if (goiY.length === 0) return;
      e.preventDefault();
      setMoGoiY(true);
      setChonIdx(i => (i + 1) % goiY.length);
    } else if (e.key === "ArrowUp") {
      if (goiY.length === 0) return;
      e.preventDefault();
      setMoGoiY(true);
      setChonIdx(i => (i <= 0 ? goiY.length - 1 : i - 1));
    } else if (e.key === "Enter") {
      if (!qTrim || goiY.length === 0) return;
      e.preventDefault();
      toiDiem(goiY[chonIdx >= 0 && chonIdx < goiY.length ? chonIdx : 0]);
    } else if (e.key === "Escape") {
      if (!moGoiY && chonIdx < 0) return;
      e.preventDefault();
      setMoGoiY(false);
      setChonIdx(-1);
    }
  }

  if (loi) return <div className="khung co-than"><p className="loi">Chưa tải được bản đồ. Thử tải lại trang.</p></div>;
  if (!duLieu) {
    return (
      <div className="khung co-than bd-trang co-cho" aria-busy="true" role="status">
        <header className="co-dau-ngan">
          <p className="vet"><a href="#/">Trang chủ</a> / Bản đồ</p>
          <h1 className="co-h">Bản đồ du lịch Huế</h1>
          <p className="co-cho-nhan">Đang tải điểm tham quan, quán ăn, cà phê và chỗ ở tại Huế…</p>
        </header>
      </div>
    );
  }

  return (
    <div className="khung co-than bd-trang">
      <header className="co-dau-ngan">
        <p className="vet"><a href="#/">Trang chủ</a> / Bản đồ</p>
        <div className="bd-dau-hang">
          <div>
            <h1 className="co-h">Bản đồ du lịch Huế</h1>
            <p className="co-p">Vị trí các điểm tham quan, quán ngon, cà phê và chỗ ở quanh Huế.</p>
          </div>
          {nguon && hien.length > 0 && (
            <button type="button" className="btn-glass bd-reset-nut" onClick={resetZoom}>
              <RotateCcw size={15} aria-hidden="true" />
              Xem toàn Huế
            </button>
          )}
        </div>
      </header>

      <div className="bd-lop-hang" role="group" aria-label="Các lớp bản đồ">
        <button type="button" className="chip chip-sm" aria-pressed={lopBat.diem}
                onClick={() => setLopBat(o => ({ ...o, diem: !o.diem }))}>
          <Compass size={15} aria-hidden="true" />
          Điểm tham quan
        </button>
        <button type="button" className="chip chip-sm" aria-pressed={lopBat.quan}
                onClick={() => setLopBat(o => ({ ...o, quan: !o.quan }))}>
          <Utensils size={15} aria-hidden="true" />
          Quán ăn &amp; Cà phê
        </button>
        <button type="button" className="chip chip-sm" aria-pressed={lopBat.cho_o}
                onClick={() => setLopBat(o => ({ ...o, cho_o: !o.cho_o }))}>
          <BedDouble size={15} aria-hidden="true" />
          Chỗ ở
        </button>
      </div>

      {lopBat.diem && (
        <div className="co-loc bd-loc-loai" role="group" aria-label="Loại điểm tham quan">
          <button type="button" className="chip chip-sm" aria-pressed={!loai} onClick={() => { setLoai(null); setChonIdx(-1); }}>
            Tất cả điểm
          </button>
          {LOAI.map(([ma, nhan]) => {
            const n = duLieu.diem.filter(d => maLoaiChinh(d.loai) === ma).length;
            return n > 0 && (
              <button key={ma} type="button" className="chip chip-sm" aria-pressed={loai === ma} onClick={() => { setLoai(ma); setChonIdx(-1); }}>
                {nhan}
              </button>
            );
          })}
        </div>
      )}

      <div
        className="bd-tim-khung"
        onBlur={e => {
          if (!e.currentTarget.contains(e.relatedTarget)) {
            setMoGoiY(false);
            setChonIdx(-1);
          }
        }}
      >
        <label className="bd-tim">
          <Search size={17} className="bd-tim-ic" aria-hidden="true" />
          <span className="sr-only">Tìm địa điểm, quán ăn hoặc chỗ ở trên bản đồ</span>
          <input
            type="search"
            value={tuKhoa}
            role="combobox"
            aria-expanded={hienGoiY}
            aria-controls="bd-goi-y"
            aria-autocomplete="list"
            aria-activedescendant={hienGoiY && chonIdx >= 0 && goiY[chonIdx] ? `bd-gy-${chonIdx}` : undefined}
            placeholder="Tìm điểm đến, quán ngon hoặc chỗ ở..."
            onFocus={() => { if (qTrim) setMoGoiY(true); }}
            onChange={e => {
              const v = e.target.value;
              setTuKhoa(v);
              setMoGoiY(Boolean(v.trim()));
              setChonIdx(-1);
            }}
            onKeyDown={onTimKeyDown}
          />
          {tuKhoa && (
            <button type="button" className="bd-tim-xoa" aria-label="Xoá nội dung tìm kiếm" onClick={() => { setTuKhoa(""); setMoGoiY(false); setChonIdx(-1); }}>
              <X size={15} aria-hidden="true" />
            </button>
          )}
        </label>
        {hienGoiY && (
          <ul id="bd-goi-y" className="bd-goi-y" role="listbox" aria-label="Gợi ý địa điểm">
            {goiY.slice(0, 12).map((d, i) => (
              <li key={d.uid} role="presentation">
                <button
                  type="button"
                  id={`bd-gy-${i}`}
                  className="bd-goi-y-item"
                  role="option"
                  aria-selected={i === chonIdx}
                  onMouseDown={e => e.preventDefault()}
                  onClick={() => toiDiem(d)}
                >
                  <span className="bd-goi-y-ten">{d.ten}</span>
                  <span className="bd-goi-y-loai">{phuDeGhim(d)}</span>
                </button>
              </li>
            ))}
          </ul>
        )}
      </div>

      {qTrim && goiY.length === 0 && (
        <p className="bd-tim-trong" role="status">
          <span>Không thấy điểm nào khớp “{qTrim}”.</span>
        </p>
      )}

      <div className="bd-split">
        <div className="bd-ds-panel" aria-label={`Danh sách ${hien.length} địa điểm đang bật`}>
          {hien.length === 0 ? (
            <p className="bd-trong">Bật ít nhất một mục ở trên để xem địa điểm trên bản đồ.</p>
          ) : (
            <ol className="bd-ds bd-trang-ds">
              {hien.map(d => {
                const imgSrc = anhGhim(d) || anhMacDinhGhim(d);
                const isActive = d.uid === activeUid;
                return (
                  <li key={d.uid} className={`bd-ds-card${isActive ? " is-active" : ""}`}>
                    {imgSrc ? (
                      <img className="bd-ds-anh" src={imgSrc} alt="" loading="lazy" decoding="async" onError={e => {
                        e.currentTarget.style.display = "none";
                        if (e.currentTarget.nextElementSibling?.classList.contains("bd-ds-icon")) {
                          e.currentTarget.nextElementSibling.style.display = "inline-flex";
                        }
                      }} />
                    ) : null}
                    <span
                      className={`bd-ds-icon bd-ds-icon-${phanLoaiGhim(d)}`}
                      style={imgSrc ? { display: "none" } : undefined}
                      aria-hidden="true"
                    >
                      {d.lop === "cho_o" ? <BedDouble size={18} /> : d.loai === "ca_phe" ? <Coffee size={18} /> : d.lop === "quan" ? <Utensils size={18} /> : <Compass size={18} />}
                    </span>
                    <div className="bd-ds-than">
                      {nguon ? (
                        <button type="button" className="bd-ds-nut" onClick={() => toiDiem(d)}>{d.ten}</button>
                      ) : (
                        <a href={d.map_url} target="_blank" rel="noopener noreferrer">{d.ten}</a>
                      )}
                      <small>{phuDeGhim(d)}</small>
                    </div>
                  </li>
                );
              })}
            </ol>
          )}
        </div>

        <div className="bd-map-panel">
          {nguon
            ? <div ref={khung} className="bd-khung" role="region" aria-label={`Bản đồ ${hien.length} địa điểm tại Huế`} />
            : <p className="co-p">Chưa tải được bản đồ — bạn vẫn có thể xem danh sách điểm bên cạnh.</p>}
        </div>
      </div>
    </div>
  );
}
