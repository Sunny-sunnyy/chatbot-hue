import { useEffect, useRef, useState } from "react";
import {
  ArrowLeft,
  BedDouble,
  BookOpen,
  CalendarRange,
  Check,
  Coffee,
  ExternalLink,
  Info,
  Landmark,
  Link2,
  MapPin,
  MessageCircle,
  Printer,
  QrCode,
  RotateCcw,
  Utensils,
  X,
} from "lucide-react";
import { ganPhienBanMedia } from "./anh.js";
import { ANH_DAI_DIEN_NHOM } from "./anh.js";
import { MAP_PREFIX, linkPhongHopLe } from "./TheKhachSan.jsx";
import { baiHref, banDoHref } from "./route.js";
import "./cam_nang.css";

const NHAN_LOAI_DIEM = {
  di_tich: "Di tích",
  thien_nhien: "Thiên nhiên",
  am_thuc: "Ẩm thực",
  le_hoi_nghe_thuat: "Lễ hội & nghệ thuật",
  chup_anh: "Điểm tham quan",
};
const THU_TU_LOAI_DIEM = ["di_tich", "thien_nhien", "am_thuc", "le_hoi_nghe_thuat", "chup_anh"];
const GHI_CHU_KHU_VUC_MAC_DINH = "Gợi ý theo khu vực (chưa có tọa độ chính xác)";
const HUONG_DAN_STANDEE =
  "Quét mã QR để xem quán ngon, điểm tham quan quanh đây và hỏi Trợ lý AI (không cần tải app, không cần đăng nhập)";

function anhNoiBo(src) {
  if (typeof src !== "string") return "";
  const s = src.trim();
  if (!s || s.includes("..") || !s.startsWith("/anh/") || !/\.(jpg|jpeg|png|webp|svg)$/i.test(s)) return "";
  return ganPhienBanMedia(`${import.meta.env.BASE_URL}${s.slice(1)}`);
}

function qrUrlHopLe(url, ma) {
  if (typeof url === "string" && url.startsWith("/api/cam_nang/") && !url.includes("..") && !/[\r\n\0]/.test(url)) {
    return url;
  }
  return `/api/cam_nang/${encodeURIComponent(ma)}/qr.png`;
}

function urlChiaSeHopLe(url, ma) {
  if (typeof url === "string" && url.trim() && !/[\r\n\0]/.test(url)) {
    try {
      const parsed = new URL(url.trim());
      if (parsed.protocol === "https:" || parsed.protocol === "http:") return parsed.toString();
    } catch {
      // Rơi về URL hiện tại khi backend không trả URL tuyệt đối hợp lệ.
    }
  }
  if (typeof window !== "undefined") {
    return `${window.location.origin}${window.location.pathname}?noi_o=${encodeURIComponent(ma)}&nguon=qr`;
  }
  return `/?noi_o=${encodeURIComponent(ma)}&nguon=qr`;
}

function dinhDangKm(km) {
  if (typeof km !== "number" || !Number.isFinite(km) || km < 0) return "Cùng khu vực";
  return `${km.toFixed(1).replace(".", ",")} km`;
}

function vietHoaDau(s) {
  const t = String(s || "").trim();
  return t ? t.charAt(0).toLocaleUpperCase("vi-VN") + t.slice(1) : "";
}

function nhanLoaiDiem(loai) {
  if (Array.isArray(loai)) {
    for (const key of THU_TU_LOAI_DIEM) {
      if (loai.includes(key)) return NHAN_LOAI_DIEM[key];
    }
    return null;
  }
  return typeof loai === "string" ? NHAN_LOAI_DIEM[loai] || null : null;
}

function AnhCoFallback({ src, fallback = "", alt = "", className = "", Icon = Landmark, eager = false }) {
  const [buoc, setBuoc] = useState(0);
  useEffect(() => setBuoc(0), [src, fallback]);

  const danhSach = [src, fallback].filter(Boolean);
  const hien = danhSach[buoc] || "";
  const laAnhNhom = Boolean(fallback && hien === fallback && hien !== src);

  if (hien) {
    return (
      <img
        src={hien}
        alt={laAnhNhom ? "" : alt}
        className={className}
        loading={eager ? "eager" : "lazy"}
        decoding="async"
        onError={() => setBuoc(prev => prev + 1)}
      />
    );
  }
  return (
    <div className={`cn-img-fb ${className}`.trim()} aria-hidden="true">
      <Icon size={28} strokeWidth={1.6} />
    </div>
  );
}

function HinhQr({ src, size = 176, className = "cn-qr-img" }) {
  const [loi, setLoi] = useState(false);
  useEffect(() => setLoi(false), [src]);
  if (loi) {
    return (
      <div className="cn-qr-fb" role="img" aria-label="Chưa tải được mã QR">
        <QrCode size={28} aria-hidden="true" />
        <span>Chưa tải được mã QR</span>
      </div>
    );
  }
  return (
    <img
      src={src}
      alt="Mã QR cẩm nang chỗ ở"
      width={size}
      height={size}
      className={className}
      decoding="async"
      onError={() => setLoi(true)}
    />
  );
}

function StandeeA5({ ten, phuDe, qrSrc, shareUrl }) {
  const tenDai = String(ten || "").length >= 34;
  return (
    <article className="cn-standee">
      <div className="cn-standee-inner">
        <p className="cn-standee-brand">Cố đô Huế · Cẩm nang du lịch</p>
        <span className="cn-standee-rule" aria-hidden="true" />
        <h2 className={`cn-standee-ten${tenDai ? " cn-standee-ten-dai" : ""}`}>{ten}</h2>
        {phuDe && <p className="cn-standee-sub">{phuDe}</p>}
        <div className="cn-standee-qr">
          <HinhQr src={qrSrc} size={220} />
        </div>
        <p className="cn-standee-hd">{HUONG_DAN_STANDEE}</p>
        <span className="cn-standee-rule cn-standee-rule-sm" aria-hidden="true" />
        <p className="cn-standee-url">{shareUrl}</p>
      </div>
    </article>
  );
}

function KhongTimThay({ laLoiMang = false, onThuLai = null }) {
  return (
    <div className="khung cn-trang">
      <p className="vet">
        <a href="#/">Trang chủ</a> / <a href="#/cho-o">Chỗ ở</a> / Cẩm nang
      </p>
      <section className="cn-empty" role={laLoiMang ? "alert" : "status"}>
        <span className="cn-empty-ic" aria-hidden="true">
          <QrCode size={26} />
        </span>
        <h1 className="cn-empty-h">Không tìm thấy cẩm nang chỗ ở này</h1>
        <p className="cn-empty-p">
          {laLoiMang
            ? "Chưa kết nối được tới máy chủ lúc này. Bạn có thể thử tải lại hoặc quay lại danh sách chỗ ở."
            : "Liên kết chưa khớp cơ sở lưu trú nào trong danh mục hiện tại."}
        </p>
        <div className="cn-empty-actions">
          <a className="btn-gold" href="#/cho-o">
            <ArrowLeft size={16} aria-hidden="true" />
            Quay lại danh sách chỗ ở
          </a>
          {laLoiMang && onThuLai && (
            <button type="button" className="btn-glass" onClick={onThuLai}>
              <RotateCcw size={15} aria-hidden="true" />
              Thử lại
            </button>
          )}
        </div>
      </section>
    </div>
  );
}

export function CamNangLuuTru({ ma = null, tuQr = false }) {
  const [duLieu, setDuLieu] = useState(null);
  const [trangThai, setTrangThai] = useState(() => (ma ? "dang" : "khong_thay"));
  const [lanThu, setLanThu] = useState(0);
  const [chepTt, setChepTt] = useState("idle");
  const [moStandee, setMoStandee] = useState(false);

  // Giữ promise đang chạy và tập mã đã gắn ?nguon=qr để React StrictMode không gọi đếm 2 lần.
  const taiRef = useRef(null);
  const daDemQrRef = useRef(new Set());
  const chepTimerRef = useRef(null);
  const modalRef = useRef(null);
  const openerRef = useRef(null);

  const sanSangIn = trangThai === "xong" && Boolean(duLieu?.co_so);
  useEffect(() => {
    if (!sanSangIn) return undefined;
    document.body.classList.add("cn-print-page");
    return () => {
      document.body.classList.remove("cn-print-page");
    };
  }, [sanSangIn]);

  useEffect(() => () => {
    if (chepTimerRef.current) window.clearTimeout(chepTimerRef.current);
  }, []);

  useEffect(() => {
    setMoStandee(false);
    setChepTt("idle");
  }, [ma]);

  useEffect(() => {
    if (!ma) {
      setDuLieu(null);
      setTrangThai("khong_thay");
      return undefined;
    }

    let huy = false;
    const daTaiCungMa = Boolean(taiRef.current && taiRef.current.ma === ma && taiRef.current.lanThu === lanThu);
    let promise;
    if (daTaiCungMa) {
      promise = taiRef.current.promise;
    } else {
      setDuLieu(null);
      setTrangThai("dang");
      const guiQr = Boolean(tuQr && !daDemQrRef.current.has(ma));
      if (guiQr) daDemQrRef.current.add(ma);
      const endpoint = `/api/cam_nang/${encodeURIComponent(ma)}${guiQr ? "?nguon=qr" : ""}`;
      promise = fetch(endpoint).then(res => {
        if (res.status === 404) {
          const err = new Error("not_found");
          err.status = 404;
          return Promise.reject(err);
        }
        if (!res.ok) {
          const err = new Error(`http_${res.status}`);
          err.status = res.status;
          return Promise.reject(err);
        }
        return res.json();
      });
      taiRef.current = { ma, lanThu, promise };
    }

    promise
      .then(json => {
        if (huy) return;
        if (!json || typeof json !== "object" || !json.co_so?.ten) {
          setDuLieu(null);
          setTrangThai("khong_thay");
          return;
        }
        setDuLieu(json);
        setTrangThai("xong");
      })
      .catch(err => {
        if (huy) return;
        if (taiRef.current?.promise === promise) taiRef.current = null;
        setDuLieu(null);
        setTrangThai(err?.status === 404 ? "khong_thay" : "loi");
      });

    return () => {
      huy = true;
    };
  }, [ma, tuQr, lanThu]);

  const tenCoSo = duLieu?.co_so?.ten || "";
  useEffect(() => {
    if (!tenCoSo) return undefined;
    const truoc = document.title;
    document.title = `${tenCoSo} · Cẩm nang Huế`;
    return () => {
      document.title = truoc;
    };
  }, [tenCoSo]);

  useEffect(() => {
    if (!moStandee) return undefined;
    modalRef.current?.focus({ preventScroll: true });
    const prevOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    const onKey = event => {
      if (event.key === "Escape") {
        setMoStandee(false);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => {
      window.removeEventListener("keydown", onKey);
      document.body.style.overflow = prevOverflow;
      const opener = openerRef.current;
      openerRef.current = null;
      if (opener?.isConnected) opener.focus({ preventScroll: true });
    };
  }, [moStandee]);

  if (!ma || trangThai === "khong_thay") {
    return <KhongTimThay />;
  }

  if (trangThai === "loi") {
    return <KhongTimThay laLoiMang onThuLai={() => setLanThu(n => n + 1)} />;
  }

  if (trangThai === "dang" || !duLieu?.co_so) {
    return (
      <div className="khung cn-trang cn-cho" aria-busy="true" role="status">
        <p className="vet">
          <a href="#/">Trang chủ</a> / <a href="#/cho-o">Chỗ ở</a> / Cẩm nang
        </p>
        <p className="cn-cho-nhan">Đang mở cẩm nang chỗ ở…</p>
      </div>
    );
  }

  const coSo = duLieu.co_so;
  const laHomestay = Boolean(coSo.la_homestay);
  const anhCoSo = anhNoiBo(coSo.anh);
  const anhCoSoFallback = laHomestay ? ANH_DAI_DIEN_NHOM.homestay : ANH_DAI_DIEN_NHOM.khach_san;
  const qrSrc = qrUrlHopLe(duLieu.qr_png_url, coSo.ma || ma);
  const shareUrl = urlChiaSeHopLe(duLieu.url_chia_se, coSo.ma || ma);
  const quanGan = Array.isArray(duLieu.quan_gan) ? duLieu.quan_gan.slice(0, 5) : [];
  const diemGan = Array.isArray(duLieu.diem_gan) ? duLieu.diem_gan.slice(0, 4) : [];
  const loiChaoDoiTac = typeof duLieu.loi_chao_doi_tac === "string" ? duLieu.loi_chao_doi_tac.trim() : "";

  const xepHang = typeof coSo.xep_hang === "string" ? coSo.xep_hang.trim() : "";
  const loaiHinh = typeof coSo.loai_hinh === "string" ? coSo.loai_hinh.trim() : "";
  const badges = [];
  if (xepHang) badges.push(xepHang);
  if (loaiHinh && loaiHinh.toLowerCase() !== xepHang.toLowerCase()) badges.push(loaiHinh);
  if (badges.length === 0 && laHomestay) badges.push("Homestay");

  const ghiChuViTri =
    duLieu.che_do_goi_y === "khu_vuc"
      ? (typeof duLieu.ghi_chu_vi_tri === "string" && duLieu.ghi_chu_vi_tri.trim()) || GHI_CHU_KHU_VUC_MAC_DINH
      : null;

  const banDoNoiBo = typeof coSo.ban_do_id === "string" && coSo.ban_do_id.trim() ? banDoHref(coSo.ban_do_id.trim()) : null;
  const banDoNgoai =
    !banDoNoiBo && typeof coSo.map_url === "string" && coSo.map_url.startsWith(MAP_PREFIX) && linkPhongHopLe(coSo.map_url)
      ? coSo.map_url
      : null;

  const phuDeStandee = [xepHang || loaiHinh, coSo.ten_khu || coSo.dia_chi].filter(Boolean).join(" · ");

  async function chepLinkQr() {
    if (chepTimerRef.current) window.clearTimeout(chepTimerRef.current);
    try {
      await navigator.clipboard.writeText(shareUrl);
      setChepTt("ok");
    } catch {
      setChepTt("err");
    }
    chepTimerRef.current = window.setTimeout(() => setChepTt("idle"), 2400);
  }

  function batStandee() {
    openerRef.current = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    setMoStandee(true);
  }

  return (
    <div className="cn-root">
      <div className="khung cn-trang cn-no-print">
        <p className="vet">
          <a href="#/">Trang chủ</a> / <a href="#/cho-o">Chỗ ở</a> / Cẩm nang
        </p>

        <section className="cn-hero-grid" aria-labelledby="cn-ten">
          <div className="cn-hero-main">
            <div className="cn-hero-media">
              <AnhCoFallback
                src={anhCoSo}
                fallback={anhCoSoFallback}
                alt={coSo.ten}
                Icon={BedDouble}
                eager
              />
            </div>

            <div className="cn-hero-info">
              <div className="cn-hero-eyebrow-row">
                <span className="cn-eyebrow">Chào mừng tới Huế</span>
                {badges.map(b => (
                  <span key={b} className="cn-badge">{b}</span>
                ))}
              </div>

              <h1 id="cn-ten" className="cn-h1">{coSo.ten}</h1>

              {(coSo.dia_chi || coSo.ten_khu) && (
                <div className="cn-meta-list">
                  {coSo.dia_chi && (
                    <p className="cn-meta-item">
                      <MapPin size={15} aria-hidden="true" />
                      <span>{coSo.dia_chi}</span>
                    </p>
                  )}
                  {coSo.ten_khu && (
                    <p className="cn-meta-khu">Khu vực: {vietHoaDau(coSo.ten_khu)}</p>
                  )}
                </div>
              )}

              {ghiChuViTri && (
                <p className="cn-vi-tri-note" role="note">
                  <Info size={15} aria-hidden="true" />
                  <span>{ghiChuViTri}</span>
                </p>
              )}

              <div className="cn-actions-main">
                <a className="btn-gold" href="#/tro-ly">
                  <MessageCircle size={16} aria-hidden="true" />
                  Hỏi Trợ lý AI
                </a>
                <a className="btn-coral cn-btn-plan" href="#/len-ke-hoach">
                  <CalendarRange size={16} aria-hidden="true" />
                  Lên kế hoạch
                </a>
              </div>

              <div className="cn-actions-sub">
                {banDoNoiBo && (
                  <a className="btn-glass cn-btn-sub" href={banDoNoiBo}>
                    <MapPin size={15} aria-hidden="true" />
                    Xem bản đồ
                  </a>
                )}
                {banDoNgoai && (
                  <a className="btn-glass cn-btn-sub" href={banDoNgoai} target="_blank" rel="noopener noreferrer">
                    <ExternalLink size={15} aria-hidden="true" />
                    Tìm trên Google Maps
                  </a>
                )}
                <button type="button" className="btn-glass cn-btn-sub" onClick={chepLinkQr}>
                  {chepTt === "ok" ? <Check size={15} aria-hidden="true" /> : <Link2 size={15} aria-hidden="true" />}
                  <span aria-live="polite">
                    {chepTt === "ok" ? "Đã chép" : chepTt === "err" ? "Chưa chép được" : "Chép link QR"}
                  </span>
                </button>
                <button type="button" className="btn-glass cn-btn-sub" onClick={batStandee}>
                  <Printer size={15} aria-hidden="true" />
                  In standee A5
                </button>
              </div>
            </div>
          </div>

          <aside className="cn-qr-card" aria-label="Mã QR cẩm nang chỗ ở">
            <div className="cn-qr-frame">
              <HinhQr src={qrSrc} size={172} />
            </div>
            <p className="cn-qr-cap">Quét để mở trên điện thoại — không cần tải app</p>
          </aside>
        </section>

        {loiChaoDoiTac && (
          <aside className="cn-loi-chao" aria-label="Lời nhắn từ cơ sở lưu trú">
            <p className="cn-loi-chao-nhan">
              <MessageCircle size={13} aria-hidden="true" />
              <span>Lời nhắn từ cơ sở lưu trú</span>
            </p>
            <p className="cn-loi-chao-chu">{loiChaoDoiTac}</p>
          </aside>
        )}

        <section className="cn-sec" aria-labelledby="cn-quan-h">
          <div className="cn-sec-head">
            <h2 id="cn-quan-h" className="cn-sec-h">Quán ngon &amp; cà phê gần đây</h2>
          </div>
          {quanGan.length === 0 ? (
            <p className="cn-sec-empty">Chưa có gợi ý quán ăn hay cà phê quanh đây.</p>
          ) : (
            <div className="cn-grid cn-grid-quan">
              {quanGan.map((q, idx) => {
                const laCaPhe = q.loai === "ca_phe";
                const baiLink = typeof q.bai_id === "string" && q.bai_id.trim() ? baiHref(q.bai_id.trim()) : null;
                const mapLink = typeof q.id === "string" && q.id.trim() ? banDoHref(q.id.trim()) : null;
                return (
                  <article key={q.id || `${q.ten}-${idx}`} className="cn-item">
                    <div className="cn-item-media">
                      <AnhCoFallback
                        src={anhNoiBo(q.anh)}
                        fallback={laCaPhe ? ANH_DAI_DIEN_NHOM.ca_phe : ANH_DAI_DIEN_NHOM.quan_an}
                        alt={q.ten}
                        Icon={laCaPhe ? Coffee : Utensils}
                      />
                      <span className="cn-item-km">{dinhDangKm(q.km)}</span>
                    </div>
                    <div className="cn-item-body">
                      <span className={`cn-item-tag${laCaPhe ? " is-cafe" : ""}`}>
                        {laCaPhe ? <Coffee size={12} aria-hidden="true" /> : <Utensils size={12} aria-hidden="true" />}
                        {laCaPhe ? "Cà phê" : "Quán ăn"}
                      </span>
                      <h3 className="cn-item-ten">{q.ten}</h3>
                      {q.dia_chi && <p className="cn-item-addr">{q.dia_chi}</p>}
                      {(baiLink || mapLink) && (
                        <div className="cn-item-links">
                          {baiLink && (
                            <a className="h-btn" href={baiLink}>
                              <BookOpen size={12} aria-hidden="true" />
                              Đọc bài
                            </a>
                          )}
                          {mapLink && (
                            <a className="h-btn" href={mapLink}>
                              <MapPin size={12} aria-hidden="true" />
                              Bản đồ
                            </a>
                          )}
                        </div>
                      )}
                    </div>
                  </article>
                );
              })}
            </div>
          )}
        </section>

        <section className="cn-sec" aria-labelledby="cn-diem-h">
          <div className="cn-sec-head">
            <h2 id="cn-diem-h" className="cn-sec-h">Điểm tham quan gần đây</h2>
          </div>
          {diemGan.length === 0 ? (
            <p className="cn-sec-empty">Chưa có gợi ý điểm tham quan quanh đây.</p>
          ) : (
            <div className="cn-grid cn-grid-diem">
              {diemGan.map((d, idx) => {
                const loaiText = nhanLoaiDiem(d.loai);
                const baiLink = typeof d.bai_id === "string" && d.bai_id.trim() ? baiHref(d.bai_id.trim()) : null;
                const mapLink = typeof d.id === "string" && d.id.trim() ? banDoHref(d.id.trim()) : null;
                return (
                  <article key={d.id || `${d.ten}-${idx}`} className="cn-item">
                    <div className="cn-item-media">
                      <AnhCoFallback
                        src={anhNoiBo(d.anh)}
                        alt={d.ten}
                        Icon={Landmark}
                      />
                      <span className="cn-item-km">{dinhDangKm(d.km)}</span>
                    </div>
                    <div className="cn-item-body">
                      {loaiText && (
                        <span className="cn-item-tag is-diem">
                          <Landmark size={12} aria-hidden="true" />
                          {loaiText}
                        </span>
                      )}
                      <h3 className="cn-item-ten">{d.ten}</h3>
                      {(baiLink || mapLink) && (
                        <div className="cn-item-links">
                          {baiLink && (
                            <a className="h-btn" href={baiLink}>
                              <BookOpen size={12} aria-hidden="true" />
                              Đọc bài
                            </a>
                          )}
                          {mapLink && (
                            <a className="h-btn" href={mapLink}>
                              <MapPin size={12} aria-hidden="true" />
                              Bản đồ
                            </a>
                          )}
                        </div>
                      )}
                    </div>
                  </article>
                );
              })}
            </div>
          )}
        </section>
      </div>

      {moStandee && (
        <div
          className="cn-modal-backdrop cn-no-print"
          role="dialog"
          aria-modal="true"
          aria-labelledby="cn-modal-title"
          onClick={() => setMoStandee(false)}
        >
          <div className="cn-modal" ref={modalRef} tabIndex={-1} onClick={e => e.stopPropagation()}>
            <div className="cn-modal-head">
              <h2 id="cn-modal-title" className="cn-modal-title">Xem trước standee A5</h2>
              <div className="cn-modal-actions">
                <button type="button" className="btn-gold cn-modal-print" onClick={() => window.print()}>
                  <Printer size={15} aria-hidden="true" />
                  In ngay (A5)
                </button>
                <button
                  type="button"
                  className="cn-modal-close"
                  aria-label="Đóng xem trước standee"
                  onClick={() => setMoStandee(false)}
                >
                  <X size={18} aria-hidden="true" />
                </button>
              </div>
            </div>
            <div className="cn-modal-body">
              <StandeeA5 ten={coSo.ten} phuDe={phuDeStandee} qrSrc={qrSrc} shareUrl={shareUrl} />
            </div>
          </div>
        </div>
      )}

      <div className="cn-print-host" aria-hidden="true">
        <StandeeA5 ten={coSo.ten} phuDe={phuDeStandee} qrSrc={qrSrc} shareUrl={shareUrl} />
      </div>
    </div>
  );
}

export default CamNangLuuTru;
