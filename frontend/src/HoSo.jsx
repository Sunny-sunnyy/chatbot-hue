import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Download, RotateCcw } from "lucide-react";
import { anhCuaBai } from "./anhBai.js";
import { ganPhienBanMedia } from "./anh.js";
import { IC, KhungXuong, Net, NoiDungMuc, SongMucLuc, TienDo, useBenDangDoc } from "./SoTay.jsx";
import { baiHref } from "./route.js";
import { createSseParser } from "./stream.js";
import { linhVuc } from "./song/nhin.js";
import "./ho_so.css";

const ANH_GOC = import.meta.env.BASE_URL + "anh/";
const RONG = [];
const BAN_DAU = { pha: "chua", ma: null, chuDe: null, danY: null, muc: {}, xong: null, loi: null };
const KHONG_CO_CHU_DE = "khong_co_chu_de";

const NHOM_LV = [
  ["heritages", "Di tích"],
  ["foods", "Ẩm thực"],
  ["festivals", "Lễ hội"],
  ["performing_arts", "Nghệ thuật"],
  ["travel", "Tham quan & Lưu trú"],
];

export function useHoSo() {
  const [ds, setDs] = useState(null);
  const [dsLoi, setDsLoi] = useState(false);
  const [dsDangTai, setDsDangTai] = useState(false);
  const [st, setSt] = useState(BAN_DAU);
  const huy = useRef(null), trangThaiRef = useRef("chua");

  const taiDs = useCallback((ep = false) => {
    if (trangThaiRef.current === "dang") return;
    if (!ep && trangThaiRef.current === "xong") return;
    trangThaiRef.current = "dang";
    setDsDangTai(true);
    setDsLoi(false);
    fetch("/api/ho_so/chu_de")
      .then(r => (r.ok ? r.json() : Promise.reject(new Error(String(r.status)))))
      .then(d => {
        trangThaiRef.current = "xong";
        setDs(Array.isArray(d.chu_de) ? d.chu_de : []);
      })
      .catch(() => {
        trangThaiRef.current = "loi";
        setDsLoi(true);
      })
      .finally(() => setDsDangTai(false));
  }, []);

  const tao = useCallback(async ma => {
    huy.current?.abort();
    const dk = new AbortController();
    huy.current = dk;
    setSt({ ...BAN_DAU, pha: "dang", ma });
    const loi = (code, cau) => setSt(s => ({ ...s, pha: "loi", loi: { ma: code, cau } }));
    try {
      const r = await fetch("/api/ho_so", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ ma }), signal: dk.signal });
      if (!r.ok) {
        const than = await r.json().catch(() => null);
        return loi(than?.error?.code || String(r.status), than?.error?.message || null);
      }
      let ket = false;
      const doc = createSseParser((ten, du) => {
        if (ten === "chu_de") setSt(s => ({ ...s, chuDe: du }));
        else if (ten === "dan_y") setSt(s => ({ ...s, danY: du }));
        else if (ten === "muc") setSt(s => ({ ...s, muc: { ...s.muc, [du.id]: du } }));
        else if (ten === "xong") { ket = true; setSt(s => ({ ...s, pha: "xong", xong: du })); }
        else if (ten === "error") { ket = true; loi(du?.code || "loi", du?.message || null); }
      });
      const luong = r.body.getReader(), giai = new TextDecoder();
      for (;;) {
        const { done, value } = await luong.read();
        if (done) break;
        doc(giai.decode(value, { stream: true }));
      }
      if (!ket) loi("dut", null);
    } catch (e) {
      if (e.name !== "AbortError") loi("mang", null);
    }
  }, []);

  return { ds, dsLoi, dsDangTai, taiDs, ...st, tao };
}

const hrefChuDe = ma => `#/kham-pha/chu-de/${encodeURIComponent(ma)}`;
const anhCua = baiId => { const a = typeof baiId === "string" ? anhCuaBai(baiId) : null; return a ? ganPhienBanMedia(`${ANH_GOC}${a.anh}.jpg`) : null; };
const anhChuDe = (c, n) => [...new Set((c.bai || []).map(b => anhCua(b.bai_id)).filter(Boolean))].slice(0, n);
const lvChuDe = c => linhVuc((c.bai || [])[0]?.bai_id) || "travel";

function TheChuDe({ c, n }) {
  const anh = anhChuDe(c, 3);
  const tieuBieu = (Array.isArray(c.tieu_bieu) ? c.tieu_bieu : (c.bai || []).map(b => b.ten)).slice(0, 3);
  return (
    <a className="hs-the nang hien" style={{ "--n": n }} href={hrefChuDe(c.ma)} data-lv={lvChuDe(c)}>
      <div className={`hs-the-anh hs-the-anh-${anh.length}`}>
        {anh.map(src => <img key={src} src={src} alt="" loading="lazy" decoding="async" onError={e => { e.currentTarget.style.display = "none"; }} />)}
        <span className="hs-the-so">{c.so_bai} bài</span>
      </div>
      <div className="hs-the-than">
        <h3 className="hs-the-ten">{c.ten}</h3>
        {tieuBieu.length > 0 && <p className="hs-the-bai">{tieuBieu.join(" · ")}{c.so_bai > tieuBieu.length ? " …" : ""}</p>}
        <span className="hs-the-doc">Đọc hồ sơ</span>
      </div>
    </a>
  );
}

function OChuDe({ c }) {
  const anh = anhChuDe(c, 1)[0];
  return (
    <a className="hs-o" href={hrefChuDe(c.ma)} data-lv={lvChuDe(c)}>
      {anh ? <img src={anh} alt="" loading="lazy" decoding="async" onError={e => { e.currentTarget.style.display = "none"; }} /> : <i aria-hidden="true" />}
      <span><b>{c.ten}</b><small>{c.so_bai} bài</small></span>
    </a>
  );
}

export function DaiChuDe({ hoSo, tieuDe = "Đọc theo chủ đề" }) {
  useEffect(() => { hoSo.taiDs(); }, [hoSo.taiDs]);
  const ds = hoSo.ds || [];
  const chon = useMemo(() => {
    const dau = [], thay = new Set();
    for (const c of ds) if (!thay.has(lvChuDe(c)) && anhChuDe(c, 1).length) { thay.add(lvChuDe(c)); dau.push(c); }
    return [...dau, ...ds.filter(c => !dau.includes(c))].slice(0, 4);
  }, [ds]);
  if (hoSo.dsLoi && !chon.length) {
    return (
      <section className="hs-dai" aria-labelledby="hs-dai-h">
        <div className="hs-dai-dau">
          <h2 id="hs-dai-h" className="hs-dai-h">{tieuDe}</h2>
          <p className="hs-dai-p">Chưa tải được danh sách chủ đề.</p>
          <button type="button" className="chip chip-sm mt-2" disabled={hoSo.dsDangTai} onClick={() => hoSo.taiDs(true)}>
            {hoSo.dsDangTai ? "Đang tải…" : "Tải lại danh sách"}
          </button>
        </div>
      </section>
    );
  }
  if (!chon.length) return null;
  return (
    <section className="hs-dai" aria-labelledby="hs-dai-h">
      <div className="hs-dai-dau">
        <h2 id="hs-dai-h" className="hs-dai-h">{tieuDe}</h2>
        <p className="hs-dai-p">Tổng hợp nhanh các bài viết theo từng chủ đề nổi bật ở Huế, kèm nguồn tham khảo.</p>
        <a className="hs-dai-het" href="#/kham-pha/chu-de">Xem tất cả chủ đề</a>
      </div>
      <div className="hs-dai-o">{chon.map(c => <OChuDe key={c.ma} c={c} />)}</div>
    </section>
  );
}

export function LuoiChuDe({ hoSo }) {
  useEffect(() => { hoSo.taiDs(); }, [hoSo.taiDs]);
  const [lv, setLv] = useState(null);
  const ds = hoSo.ds;
  const dsLoc = useMemo(() => (ds || []).filter(c => !lv || lvChuDe(c) === lv), [ds, lv]);

  return (
    <>
      <section className="kp2-dau hs-dau" aria-labelledby="hs-h">
        <div className="khung">
          <p className="vet vao" style={{ "--n": 0 }}><a href="#/">Trang chủ</a> / <a href="#/kham-pha">Khám phá</a> / Hồ sơ theo chủ đề</p>
          <h1 id="hs-h" className="kp2-h vao" style={{ "--n": 1 }}>Hồ sơ theo chủ đề</h1>
          <p className="kp2-p vao" style={{ "--n": 2 }}>
            Các chủ đề nổi bật về Huế — chọn một chủ đề để đọc bản tổng hợp theo từng mục kèm nguồn tham khảo và tải file Word (.docx).
          </p>
        </div>
      </section>
      <div className="khung hs-than">
        {ds && ds.length > 0 && (
          <div className="hs-loc" role="group" aria-label="Lọc theo nhóm chủ đề">
            <button type="button" className="chip chip-sm" aria-pressed={!lv} onClick={() => setLv(null)}>
              Tất cả ({ds.length})
            </button>
            {NHOM_LV.map(([id, ten]) => {
              const count = ds.filter(c => lvChuDe(c) === id).length;
              return count > 0 && (
                <button key={id} type="button" className="chip chip-sm" aria-pressed={lv === id} onClick={() => setLv(id)}>
                  {ten} ({count})
                </button>
              );
            })}
          </div>
        )}

        <div className="hs-luoi" aria-busy={hoSo.dsDangTai || (ds === null && !hoSo.dsLoi)}>
          {hoSo.dsLoi && !ds?.length ? null
            : ds === null
            ? Array.from({ length: 8 }, (_, i) => <div key={i} className="hs-the hs-the-cho" aria-hidden="true" />)
            : dsLoc.map((c, i) => <TheChuDe key={c.ma} c={c} n={i % 4} />)}
        </div>
        {hoSo.dsLoi && !ds?.length && (
          <div className="kp2-rong" role="alert">
            <p>Chưa tải được danh sách chủ đề.</p>
            <button type="button" className="btn-glass mt-3" disabled={hoSo.dsDangTai} onClick={() => hoSo.taiDs(true)}>
              {hoSo.dsDangTai ? "Đang tải…" : "Tải lại danh sách"}
            </button>
          </div>
        )}
        {!hoSo.dsLoi && ds && ds.length === 0 && <p className="kp2-rong" role="status">Hiện chưa có chủ đề nào.</p>}
        <p className="ds-ghi">Mỗi chủ đề tổng hợp các bài viết liên quan về văn hoá, di tích và ẩm thực Huế.</p>
      </div>
    </>
  );
}

function duoiY(d, j, nguon) {
  if (d.nhan) return null;
  if (new Set(nguon.map(s => s.bai_id || s.title)).size < 2) return null;
  const so = Array.isArray(d.gach_so?.[j]) ? d.gach_so[j] : [];
  const y = String(d.gach?.[j] ?? "").toLowerCase();
  const bai = [...new Map(so.map(n => nguon.find(s => s.id === n)).filter(s => s && typeof s.title === "string" && !y.includes(s.title.toLowerCase()))
    .map(s => [s.bai_id || s.title, s])).values()];
  if (!bai.length) return null;
  return (
    <small className="hs-y-bai">Theo bài{" "}
      {bai.map((s, k) => <span key={s.bai_id || s.title}>{k > 0 && " · "}{typeof s.bai_id === "string" ? <a href={baiHref(s.bai_id)}>{s.title}</a> : s.title}</span>)}</small>
  );
}

function MucHoSo({ d, muc, dang, i }) {
  const bai = Array.isArray(d.bai) ? d.bai : [];
  const theoTen = new Map(bai.map(b => [b.ten, b.bai_id]));
  const oThieu = (thieu, doan) => {
    const maBai = t => doan.find(x => x.nhan === t)?.bai_id ?? theoTen.get(t);
    return (
      <p className="st-thieu"><Net d={IC.sach} /><span><b>Mục chưa ghi được:</b>{" "}
        {thieu.map((t, k) => <span key={t}>{k > 0 && " · "}{typeof maBai(t) === "string" ? <a href={baiHref(maBai(t))}>{t}</a> : t}</span>)} — mở bài để xem thêm.</span></p>
    );
  };
  return (
    <article id={`st-${d.id}`} className="st-muc st-muc-chu_de hien" style={{ "--n": i % 4 }} data-muc={d.id} aria-busy={!muc && dang ? "true" : undefined}>
      <div className="st-muc-than">
        <p className="st-buoi hs-so-muc">Mục {i + 1}</p>
        <h3 className="st-ten">{d.ten}</h3>
        {bai.length > 0 && (
          <ul className="hs-bai" aria-label="Các bài viết của mục này">
            {bai.map(b => (
              <li key={b.bai_id || b.ten}>
                {typeof b.bai_id === "string"
                  ? <a href={baiHref(b.bai_id)} data-lv={linhVuc(b.bai_id)}>{anhCua(b.bai_id) ? <img src={anhCua(b.bai_id)} alt="" loading="lazy" decoding="async" onError={e => { e.currentTarget.style.display = "none"; }} /> : <i aria-hidden="true" />}{b.ten}</a>
                  : <span><i aria-hidden="true" />{b.ten}</span>}
              </li>
            ))}
          </ul>
        )}
        {muc ? <NoiDungMuc muc={muc} khoa={`hs-${d.id}`} oThieu={oThieu} duoiY={duoiY} />
          : dang ? <><KhungXuong /><span className="sr-only">đang viết…</span></>
          : <p className="st-muc-loi">Mục này chưa có nội dung — bấm “Thử lại” để tải lại.</p>}
        {muc?.muc_do === "mong" && <p className="hs-mong">Mục này mới tổng hợp được một số ý chính — mở các bài liên quan để đọc thêm.</p>}
      </div>
    </article>
  );
}

const DONG_CUOI = "Từ Trợ lý AI — giờ mở cửa, giá vé có thể thay đổi theo thời điểm, hãy kiểm lại trước khi đi.";
const IT_BAI = 6;

export function HoSoChuDe({ ma, hoSo }) {
  const { pha, chuDe, danY, muc, xong, loi, tao } = hoSo;
  const [docxDang, setDocxDang] = useState(false);
  const [docxBao, setDocxBao] = useState("");

  useEffect(() => { if (hoSo.ma !== ma) tao(ma); }, [ma, hoSo.ma, tao]);

  const dung = hoSo.ma === ma;
  const ds = (dung && danY?.muc) || RONG;
  const dangDoc = useBenDangDoc(ds);
  const nhom = useMemo(() => (ds.length ? [{ khoa: "muc", ngay: null, ten: "Mục", muc: ds.map(d => ({ ...d, loai: "muc" })) }] : []), [ds]);
  const dang = dung && pha === "dang";
  const cd = dung ? chuDe : null;
  const soXong = ds.filter(d => muc[d.id]).length;
  const benAnh = useMemo(() => (cd ? anhChuDe(cd, 4) : []), [cd]);
  const baiDung = useMemo(() => {
    const thay = new Map();
    for (const d of ds) for (const s of muc[d.id]?.nguon || []) if (typeof s.bai_id === "string" && !thay.has(s.bai_id)) thay.set(s.bai_id, s.title);
    return [...thay].map(([bai_id, title]) => ({ bai_id, title }));
  }, [ds, muc]);

  async function taiWord() {
    if (docxDang) return;
    setDocxDang(true);
    setDocxBao("");
    try {
      const r = await fetch(`/api/ho_so/docx?ma=${encodeURIComponent(ma)}`, { credentials: "same-origin" });
      if (!r.ok) {
        const err = await r.json().catch(() => null);
        setDocxBao(err?.error?.message || "Chưa tải được file Word — thử lại sau.");
        return;
      }
      const blobUrl = URL.createObjectURL(await r.blob());
      const a = document.createElement("a");
      a.href = blobUrl;
      a.download = `ho-so-${ma}.docx`;
      a.click();
      setTimeout(() => URL.revokeObjectURL(blobUrl), 1000);
      setDocxBao(`Đã tải ho-so-${ma}.docx.`);
    } catch {
      setDocxBao("Chưa tải được file Word — kiểm tra mạng rồi thử lại.");
    } finally {
      setDocxDang(false);
    }
  }

  return (
    <div className="st hs reading-paper">
      <header className="st-dau">
        <div className="st-song-dau" aria-hidden="true">
          <svg viewBox="0 0 720 260" fill="none" strokeLinecap="round">
            <path d="M-20 210C120 120 220 250 360 170S560 40 740 110" stroke="#CFE7E2" strokeOpacity=".22" strokeWidth="46" />
            <path d="M-20 210C120 120 220 250 360 170S560 40 740 110" stroke="#F2B84B" strokeOpacity=".55" strokeWidth="3" strokeDasharray="2 14" />
          </svg>
          {benAnh.map((src, i) => (
            <img key={src} className={`st-ben-anh st-ben-anh-${i}`} src={src} alt="" decoding="async" onError={e => { e.currentTarget.style.display = "none"; }} />
          ))}
        </div>
        <div className="khung">
          <p className="vet"><a href="#/kham-pha">Khám phá</a> › <a href="#/kham-pha/chu-de">Hồ sơ theo chủ đề</a></p>
          <h1 className="st-h">{danY?.tieu_de && dung ? danY.tieu_de : cd?.ten || "Hồ sơ theo chủ đề"}</h1>
          <p className="st-p">Tổng hợp {cd ? `${cd.so_bai} bài viết` : "các bài viết"} về chủ đề này theo từng mục, kèm nguồn tham khảo để bạn đọc đối chiếu.</p>
          {dung && pha === "xong" && xong?.ban_ngan
            ? <p className="hs-it">Bản tóm tắt ngắn: các mục chính được trình bày cô đọng.</p>
            : cd && cd.so_bai <= IT_BAI && <p className="hs-it">Chủ đề này hiện có {cd.so_bai} bài viết tổng hợp kèm nguồn.</p>}
          {dang && <TienDo xong={soXong} tong={ds.length} choDau={cd ? `Đang tổng hợp ${cd.so_bai} bài…` : "Đang mở chủ đề…"} />}
          {dung && pha === "xong" && (
            <ul className="st-tom" aria-label="Tóm tắt hồ sơ">
              {cd && <li><b>{cd.so_bai}</b> bài viết của chủ đề</li>}
              <li><b>{ds.length}</b> mục</li>
              <li><b>{baiDung.length}</b> bài tham khảo</li>
            </ul>
          )}
          <div className="st-nut">
            {dung && pha === "xong" && ds.length > 0 && (
              <button type="button" className="nut st-nut-sang" disabled={docxDang} onClick={taiWord}>
                <Download size={16} aria-hidden="true" />
                {docxDang ? "Đang tạo Word…" : "Tải Word (.docx)"}
              </button>
            )}
            <a className="nut st-nut-vien" href="#/kham-pha/chu-de">Chủ đề khác</a>
            {dung && ((pha === "loi" && loi?.ma !== KHONG_CO_CHU_DE && loi?.ma !== "404") || (pha === "xong" && (xong?.so_muc_loi || 0) >= 1)) && (
              <button type="button" className="nut st-nut-vien" onClick={() => tao(ma)}>
                <RotateCcw size={15} aria-hidden="true" />
                Thử lại
              </button>
            )}
          </div>
          {docxBao && <p className="st-docx-bao" role="status">{docxBao}</p>}
        </div>
      </header>

      {dung && pha === "loi" && (
        <div className="khung">
          <div className="st-bao" role="alert">
            {loi.ma === KHONG_CO_CHU_DE || loi.ma === "404"
              ? <><p><b>Không có chủ đề này.</b> Vui lòng chọn một chủ đề trong danh sách.</p><a className="nut nut-chinh" href="#/kham-pha/chu-de">Xem danh sách chủ đề</a></>
              : <p><b>Hồ sơ chưa viết xong.</b> {loi.cau || "Kết nối bị gián đoạn hoặc hệ thống đang bận."} {ds.length > 0 ? "Các mục đã viết vẫn ở bên dưới." : ""} Bấm “Thử lại” để tải lại.</p>}
          </div>
        </div>
      )}

      {ds.length > 0 && (
        <div className="khung st-hai-cot">
          <SongMucLuc nhom={nhom} muc={muc} dangDoc={dangDoc} />
          <div className="st-than">
            {ds.map((d, i) => <MucHoSo key={d.id} d={d} muc={muc[d.id]} dang={dang} i={i} />)}
            {baiDung.length > 0 && !dang && (
              <section className="st-bai" aria-label="Các bài viết đã dùng">
                <h2 className="st-bai-h">Các bài viết đã dùng <small>{baiDung.length} bài</small></h2>
                <ul>{baiDung.map(b => <li key={b.bai_id}><a href={baiHref(b.bai_id)} data-lv={linhVuc(b.bai_id)}><i aria-hidden="true" />{b.title}</a></li>)}</ul>
              </section>
            )}
            {!dang && <p className="st-cuoi">{DONG_CUOI}</p>}
          </div>
        </div>
      )}

      {dang && ds.length === 0 && (
        <div className="khung st-cho-dau" aria-busy="true">
          {cd?.bai?.length > 0 && <p className="hs-dang-doc">Đang tổng hợp: {cd.bai.map(b => b.ten).join(" · ")}</p>}
          <KhungXuong />
        </div>
      )}
    </div>
  );
}
