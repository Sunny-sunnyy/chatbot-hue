import { useEffect, useMemo, useRef, useState } from "react";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import { toaDoHopLe } from "./toaDo.js";
import { nguonBanDo } from "./nguonBanDo.js";
import { TUY_CHON_BAN_DO } from "./BanDoLich.jsx";
import { BIEU_MAU } from "./chung.jsx";
import { boDau } from "./timBai.js";
import { baiHref } from "./route.js";
import { giamChuyenDong } from "./hieuUng.js";
import "./co.css";

// Trang "Bản đồ" (menu cổng mức 2 — chủ dự án 06/11; plan `report_agent/2026-11-20/e_trang_ban_do_plan.md`): ghim của mọi điểm tham quan trong bảng điểm
// lịch có toạ độ (`/api/ban_do`, server dựng từ bảng — model không tạo toạ độ), lọc theo loại, tìm theo tên không dấu bay tới ghim và popup có ảnh + link bài.
// File tải riêng (`lazy` ở `App.jsx`) ⇒ trang khác không tải Leaflet. Không quán / chỗ ở, không vị trí người dùng, không đường đi.
const LOAI = BIEU_MAU.find(t => t.ten === "so_thich").chon;  // [mã, nhãn] — cùng nhãn với ô "Thích gì" của trang Lên kế hoạch
const coDau = s => s.normalize("NFC").toLowerCase();
const nhanLoai = ds => LOAI.filter(([ma]) => (ds || []).includes(ma)).map(([, nhan]) => nhan).join(" · ");
const anhHopLe = anh => typeof anh === "string" && anh.startsWith("/anh/lich/") && anh.endsWith(".jpg") && !anh.includes("..");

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

function oGhim(d) {
  // dựng hoàn toàn bằng DOM + textContent (tên điểm không đi qua HTML)
  const div = document.createElement("div");
  div.className = "bd-pop";
  if (anhHopLe(d.anh)) {
    const img = document.createElement("img");
    img.className = "bd-pop-anh";
    img.src = import.meta.env.BASE_URL + d.anh.slice(1);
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
  loai.textContent = nhanLoai(d.loai);
  const links = document.createElement("div");
  links.className = "bd-pop-links";
  if (typeof d.bai_id === "string" && d.bai_id.trim()) {
    const bai = document.createElement("a");
    bai.className = "bd-pop-bai";
    bai.href = baiHref(d.bai_id.trim());
    bai.textContent = "Đọc bài chi tiết";
    links.append(bai);
  }
  const link = document.createElement("a");
  link.href = d.map_url;
  link.target = "_blank";
  link.rel = "noopener noreferrer";
  link.textContent = "Mở Google Maps";
  links.append(link);
  div.append(ten, loai, links);
  return div;
}

export default function TrangBanDo() {
  const [diem, setDiem] = useState(null);
  const [loi, setLoi] = useState(false);
  const [loai, setLoai] = useState(null);
  const [tuKhoa, setTuKhoa] = useState("");
  const [moGoiY, setMoGoiY] = useState(false);
  const [chonIdx, setChonIdx] = useState(-1);
  const khung = useRef(null);
  const mapRef = useRef(null);
  const markersRef = useRef(new Map());
  const bayXongRef = useRef(null);
  const nguon = nguonBanDo();  // chưa có (tải cờ lỗi) ⇒ chỉ danh sách, không khung xám
  useEffect(() => {
    fetch("/api/ban_do").then(r => (r.ok ? r.json() : Promise.reject(r.status)))
      .then(d => setDiem(d.diem.filter(x => toaDoHopLe(x.toa_do)))).catch(() => setLoi(true));
  }, []);
  const hien = useMemo(() => (diem || []).filter(d => !loai || d.loai.includes(loai)), [diem, loai]);
  const khoa = hien.map(d => d.id ?? d.ten).join("|");
  const qTrim = tuKhoa.trim();
  const goiY = useMemo(() => timDiem(hien, tuKhoa), [hien, tuKhoa]);
  const khopKhac = useMemo(() => (loai && qTrim && goiY.length === 0 ? timDiem(diem || [], tuKhoa) : []), [loai, qTrim, goiY.length, diem, tuKhoa]);
  const hienGoiY = moGoiY && Boolean(qTrim) && goiY.length > 0;

  useEffect(() => {
    if (!nguon || !khung.current || hien.length === 0) return undefined;
    // Điện thoại: một ngón vuốt qua khung là cuộn trang, như bản đồ lịch (đo 16/11 khổ 390); phóng to / thu nhỏ bằng nút hoặc hai ngón
    const map = L.map(khung.current, TUY_CHON_BAN_DO);
    mapRef.current = map;
    const markers = new Map();
    markersRef.current = markers;
    L.tileLayer(nguon.tile, { maxZoom: 18 }).addTo(map);
    const bieuTuong = L.divIcon({ className: "ghim ghim-diem", html: "", iconSize: [18, 18], iconAnchor: [9, 9] });
    const uuTienGhim = dsLoai => {
      if (Array.isArray(dsLoai)) {
        if (dsLoai.includes("di_tich")) return 300;
        if (dsLoai.includes("thien_nhien")) return 200;
        if (dsLoai.includes("am_thuc")) return 0;
      }
      return 100;
    };
    hien.forEach(d => {
      const marker = L.marker(d.toa_do, { icon: bieuTuong, title: d.ten, alt: d.ten, keyboard: true, zIndexOffset: uuTienGhim(d.loai) })
        .bindPopup(oGhim(d), { autoPanPaddingTopLeft: [16, 20], autoPanPaddingBottomRight: [16, 20] })
        .addTo(map);
      markers.set(d.id ?? d.ten, marker);
    });
    map.fitBounds(L.latLngBounds(hien.map(d => d.toa_do)), { paddingTopLeft: [28, 28], paddingBottomRight: [28, 60], maxZoom: 15 });
    return () => {
      bayXongRef.current?.();
      bayXongRef.current = null;
      markers.clear();
      markersRef.current = new Map();
      mapRef.current = null;
      map.remove();
    };
  }, [khoa, !!nguon]);  // eslint-disable-line react-hooks/exhaustive-deps

  function toiDiem(d) {
    setMoGoiY(false);
    setChonIdx(-1);
    bayXongRef.current?.();
    bayXongRef.current = null;
    const map = mapRef.current;
    const marker = markersRef.current.get(d.id ?? d.ten);
    if (!map || !marker) return;
    if (giamChuyenDong()) {
      map.setView(d.toa_do, 16, { animate: false });
      marker.openPopup();
    } else if (map.getZoom() === 16 && map.getCenter().distanceTo(L.latLng(d.toa_do)) < 5) {
      marker.openPopup();
    } else {
      const onMoveEnd = () => {
        if (bayXongRef.current === huy) bayXongRef.current = null;
        if (mapRef.current === map) marker.openPopup();
      };
      const huy = () => map.off("moveend", onMoveEnd);
      bayXongRef.current = huy;
      map.once("moveend", onMoveEnd);
      map.flyTo(d.toa_do, 16, { duration: 0.55 });
    }
    khung.current?.scrollIntoView?.({ behavior: giamChuyenDong() ? "auto" : "smooth", block: "nearest" });
  }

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

  if (loi) return <div className="khung co-than"><p>Chưa tải được bản đồ. Thử tải lại trang.</p></div>;
  if (!diem) return <div className="khung co-than co-cho" aria-busy="true" />;
  return (
    <div className="khung co-than bd-trang">
      <h1 className="co-h">Bản đồ điểm tham quan</h1>
      <p className="co-p">{diem.length} điểm tham quan ở Huế mà trang Lên kế hoạch dùng để xếp lịch. Tìm theo tên hoặc bấm dấu tròn để xem ảnh, đọc bài chi tiết và mở Google Maps.</p>
      <div className="co-loc" role="group" aria-label="Loại điểm">
        <button type="button" aria-pressed={!loai} onClick={() => { setLoai(null); setChonIdx(-1); }}>Tất cả ({diem.length})</button>
        {LOAI.map(([ma, nhan]) => {
          const n = diem.filter(d => d.loai.includes(ma)).length;
          return n > 0 && <button key={ma} type="button" aria-pressed={loai === ma} onClick={() => { setLoai(ma); setChonIdx(-1); }}>{nhan} ({n})</button>;
        })}
      </div>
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
          <span className="sr-only">Tìm điểm tham quan trên bản đồ</span>
          <input
            type="search"
            value={tuKhoa}
            role="combobox"
            aria-expanded={hienGoiY}
            aria-controls="bd-goi-y"
            aria-autocomplete="list"
            aria-activedescendant={hienGoiY && chonIdx >= 0 && goiY[chonIdx] ? `bd-gy-${goiY[chonIdx].id ?? chonIdx}` : undefined}
            placeholder="Tìm điểm trên bản đồ (vd: dai noi, thien mu)…"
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
            <button type="button" className="bd-tim-xoa" aria-label="Xoá từ khoá tìm kiếm" onClick={() => { setTuKhoa(""); setMoGoiY(false); setChonIdx(-1); }}>
              Xoá
            </button>
          )}
        </label>
        {hienGoiY && (
          <ul id="bd-goi-y" className="bd-goi-y" role="listbox" aria-label="Gợi ý địa điểm">
            {goiY.map((d, i) => (
              <li key={d.id ?? d.ten} role="presentation">
                <button
                  type="button"
                  id={`bd-gy-${d.id ?? i}`}
                  className="bd-goi-y-item"
                  role="option"
                  aria-selected={i === chonIdx}
                  onMouseDown={e => e.preventDefault()}
                  onClick={() => toiDiem(d)}
                >
                  <span className="bd-goi-y-ten">{d.ten}</span>
                  <span className="bd-goi-y-loai">{nhanLoai(d.loai)}</span>
                </button>
              </li>
            ))}
          </ul>
        )}
      </div>
      {qTrim && goiY.length === 0 && (
        <p className="bd-tim-trong" role="status">
          <span>Không thấy điểm nào khớp “{qTrim}”{loai ? " trong loại đang chọn" : ""}.</span>
          {khopKhac.length > 0 && (
            <button type="button" className="bd-tim-tat-ca" onClick={() => { setLoai(null); setMoGoiY(true); setChonIdx(-1); }}>
              Bấm “Tất cả” ({khopKhac.length} điểm ở loại khác)
            </button>
          )}
        </p>
      )}
      {nguon
        ? <div ref={khung} className="bd-khung" role="region" aria-label={`Bản đồ ${hien.length} điểm tham quan`} />
        : <p className="co-p">Chưa tải được ô bản đồ — danh sách các điểm ở dưới vẫn dùng được.</p>}
      <ol className="bd-ds bd-trang-ds">
        {hien.map(d => (
          <li key={d.id ?? d.ten}>
            {nguon
              ? <button type="button" className="bd-ds-nut" onClick={() => toiDiem(d)}>{d.ten}</button>
              : <a href={d.map_url} target="_blank" rel="noopener noreferrer">{d.ten}</a>}
          </li>
        ))}
      </ol>
    </div>
  );
}
