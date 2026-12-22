import { useEffect, useRef, useState } from "react";
import { ArrowRight, Calendar, ChevronDown, ChevronUp, Compass, Users } from "lucide-react";
import { BIEU_MAU } from "./chung.jsx";
import { ganPhienBanMedia } from "./anh.js";
import { LichV2, TinhChinhLich } from "./LichV2.jsx";
import "./lkh.css";

export function LenKeHoach({ bat, prefill, pending, onSubmit }) {
  const [chon, setChon] = useState(prefill || {});
  useEffect(() => { if (prefill) setChon(prefill); }, [prefill]);
  const du = BIEU_MAU.filter(t => t.bat_buoc).every(t => chon[t.ten]);
  const tomTat = BIEU_MAU.filter(t => chon[t.ten]).map(t => t.chon.find(([v]) => v === chon[t.ten])[1]).join(" · ");
  if (!bat) {
    return (
      <div className="khung khoi-trang">
        <h1 className="trang-h">Lên kế hoạch</h1>
        <p className="khoi-p">Tính năng này chưa bật. Bạn vẫn có thể hỏi <a href="#/tro-ly">Trợ lý AI</a> về các điểm muốn đi.</p>
      </div>
    );
  }
  return (
    <div className="khung khoi-trang">
      <p className="vet"><a href="#/">Trang chủ</a> / Lên kế hoạch</p>
      <h1 className="trang-h">Lên kế hoạch đi Huế</h1>
      <p className="khoi-p">Trợ lý xếp lịch theo buổi từ các điểm nổi bật ở Huế. Muốn đổi lịch thì quay lại đây điền lại.</p>
      <form className="lc" onSubmit={e => { e.preventDefault(); if (du && !pending) onSubmit(Object.fromEntries(Object.entries(chon).filter(([, v]) => v)), tomTat); }}>
        {BIEU_MAU.map(t => (
          <fieldset key={t.ten} className="lc-nhom">
            <legend className="lc-ten">{t.nhan}{t.bat_buoc ? "" : " (không bắt buộc)"}</legend>
            <div className="lc-chip">
              {t.chon.map(([gia_tri, nhan]) => (
                <button key={gia_tri} type="button" className="chip chip-sm" aria-pressed={chon[t.ten] === gia_tri}
                        onClick={() => setChon(old => ({ ...old, [t.ten]: old[t.ten] === gia_tri ? undefined : gia_tri }))}>{nhan}</button>
              ))}
            </div>
          </fieldset>
        ))}
        <button className="btn-gold lc-nut" type="submit" disabled={!du || pending}>
          {pending ? "Đang xếp lịch…" : du ? `Xếp lịch ${tomTat.split(" · ")[0]}` : "Chọn số ngày để xếp lịch"}
        </button>
      </form>
    </div>
  );
}

const KIEU_DI = [
  ["nhe_nhang", "Nhẹ nhàng", "khoảng 2 điểm một ngày"],
  ["can_bang", "Cân bằng", "khoảng 3 điểm một ngày"],
  ["kham_pha", "Khám phá nhiều", "tới 4 điểm một ngày"],
];
const SO_THICH = BIEU_MAU.find(t => t.ten === "so_thich").chon;
const MAC_DINH_V2 = { so_ngay: 2, nguoi_lon: 2, tre_em: 0, lon_tuoi: false, kieu_di: null, so_thich: [], ngay_di: "", ngan_sach: null, loai_tru: [] };
const NGAN_SACH = [
  ["binh_dan", "1 sao / đạt chuẩn"],
  ["vua", "2–3 sao"],
  ["cao", "4–5 sao"],
  ["homestay", "Homestay"],
];

function ngayIso(d) {
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}

function tuTruong(truong) {
  if (!truong) return MAC_DINH_V2;
  const st = truong.so_thich;
  return {
    ...MAC_DINH_V2,
    ...truong,
    so_ngay: Number(truong.so_ngay === "4+" ? 4 : truong.so_ngay || 2),
    so_thich: Array.isArray(st) ? st : st ? [st] : [],
    ngay_di: truong.ngay_di || "",
    ngan_sach: truong.ngan_sach || null,
    loai_tru: Array.isArray(truong.loai_tru) ? [...truong.loai_tru] : [],
  };
}

function SoDem({ id, nhan, giaTri, min, max, onDoi }) {
  return (
    <div className="lc-dem">
      <span id={id}>{nhan}</span>
      <button type="button" aria-label={`Bớt ${nhan.toLowerCase()}`} disabled={giaTri <= min} onClick={() => onDoi(giaTri - 1)}>−</button>
      <output aria-labelledby={id} aria-live="polite">{giaTri}</output>
      <button type="button" aria-label={`Thêm ${nhan.toLowerCase()}`} disabled={giaTri >= max} onClick={() => onDoi(giaTri + 1)}>+</button>
    </div>
  );
}

const ANH_THICH = { di_tich: "dai_noi", am_thuc: "cho_dong_ba", thien_nhien: "bach_ma", le_hoi_nghe_thuat: "duyet_thi_duong", chup_anh: "pha_tam_giang" };
const ANH_LICH = `${import.meta.env.BASE_URL}anh/lich/`;
const SO_CHAM = { nhe_nhang: 2, can_bang: 3, kham_pha: 4 };

let taiMau = null;
function LichMau({ onXep, pending }) {
  const [mau, setMau] = useState(null);
  useEffect(() => {
    let song = true;
    taiMau ??= fetch("/api/lich_mau").then(r => (r.ok ? r.json() : null)).catch(() => null);
    taiMau.then(kq => { if (song) setMau(kq); });
    return () => { song = false; };
  }, []);
  if (!mau?.lich) {
    return (
      <div className="lkh-trong">
        <p className="lkh-trong-h">Lịch trình gợi ý sẽ hiện ở đây</p>
        <ul>
          <li>Mỗi ngày chia sáng · chiều · tối kèm khung giờ hợp lý</li>
          <li>Mỗi điểm có mô tả ngắn và nguồn tham khảo</li>
          <li>Kèm bản đồ lộ trình cho từng ngày</li>
        </ul>
      </div>
    );
  }
  const lichSach = {
    ...mau.lich,
    minh_hieu: String(mau.lich.minh_hieu || "")
      .replace(new RegExp("^M\\u00ecnh hi\\u1ec3u:\\s*", "i"), "")
      .replace(/\s*—\s*sai thì bấm \*{0,2}Sửa\*{0,2}\.?$/, "."),
  };
  return (
    <div className="lkh-mau" id="lich-mau" aria-label="Lịch ví dụ">
      <div className="lkh-mau-dau">
        <p><span className="lkh-mau-nhan">Ví dụ</span> Lịch 2 ngày · 2 người lớn · thích di tích. Bạn có thể bấm thử ngay hoặc chỉnh yêu cầu ở trên.</p>
        {mau.truong && onXep && (
          <button type="button" className="btn-glass lkh-mau-nut" disabled={pending}
                  onClick={() => onXep(mau.truong, "2 ngày · 2 người lớn · cân bằng · thích di tích · chỗ ở 2–3 sao")}>
            Xếp lịch như ví dụ
          </button>
        )}
      </div>
      <LichV2 turn={{ key: "mau", lichV2: lichSach, cauV2: mau.cau, phase: "mau" }} />
    </div>
  );
}

function CotLich({ lichTurn, onEditPlan, onXep, pending, onAsk }) {
  const khungRef = useRef(null), khoaTruoc = useRef(undefined);
  const khoa = lichTurn && !lichTurn.daSua && lichTurn.lichV2 ? lichTurn.key : null;
  useEffect(() => {
    const truoc = khoaTruoc.current;
    khoaTruoc.current = khoa;
    if (truoc === undefined || khoa == null || khoa === truoc) return;
    const giam = typeof matchMedia === "function" && matchMedia("(prefers-reduced-motion: reduce)").matches;
    khungRef.current?.scrollIntoView({ block: "start", behavior: giam ? "auto" : "smooth" });
  }, [khoa]);

  if (!lichTurn) return <LichMau onXep={onXep} pending={pending} />;
  const t = lichTurn;
  const dangChay = !["done", "error", "stopped"].includes(t.phase);
  return (
    <div className="lkh-lich" data-phase={t.phase} ref={khungRef}>
      {!t.lichV2 && dangChay && t.progress?.length > 0 && <p className="progress" role="status">{t.progress[t.progress.length - 1]}</p>}
      {!t.lichV2 && dangChay && <span className="lkh-go" role="status" aria-label="đang xếp lịch"><i /><i /><i /></span>}
      {t.canhBaoMoi && <p className="loi" role="alert">{t.canhBaoMoi}</p>}
      {t.error && <p className="loi" role="alert">{t.error}</p>}
      {t.lichV2 && t.phase !== "error" && (
        <>
          <LichV2
            turn={t}
            onEditPlan={onEditPlan}
            onAsk={t.phase === "done" ? onAsk : null}
            onMo={t.phase === "done" && onEditPlan ? () => onEditPlan(null, t.truong) : null}
            laCotLich
          />
          <TinhChinhLich turn={t} onAsk={onAsk} disabled={pending} />
        </>
      )}
      {t.lichV2 && t.phase === "done" && (
        <p className="lkh-chi-dan">Muốn chỉnh nhanh bằng lời (ví dụ “bỏ điểm đầu ngày 2” hoặc “đổi sang CỦI Coffee”): mở <b>Trợ lý AI</b> để nhắn — lịch ở đây tự cập nhật.</p>
      )}
    </div>
  );
}

export function LenKeHoachV2({ cauHinh, prefill, onPrefillConsumed = null, pending, onSubmit, lichTurn, onEditPlan, onAsk = null }) {
  const [chon, setChon] = useState(() => tuTruong(prefill ?? lichTurn?.truong));
  const [moBieuMau, setMoBieuMau] = useState(!lichTurn);
  const dirtyFieldsRef = useRef(new Set());
  const lichSyncKey = lichTurn?.phase === "done" && lichTurn?.truong
    ? `${lichTurn.key ?? ""}|${lichTurn.lichV2?.lich_rev ?? ""}`
    : "";
  const prevSyncKeyRef = useRef(lichSyncKey);

  function hopNhatTuLich(old, truongMoi) {
    const tuLich = tuTruong(truongMoi);
    const dirty = dirtyFieldsRef.current;
    if (!dirty.size) return tuLich;
    const next = { ...old };
    for (const [k, v] of Object.entries(tuLich)) {
      if (!dirty.has(k)) next[k] = v;
    }
    return next;
  }

  useEffect(() => {
    if (prefill) {
      setChon(tuTruong(prefill));
      dirtyFieldsRef.current.clear();
      setMoBieuMau(true);
      onPrefillConsumed?.();
    }
  }, [prefill, onPrefillConsumed]);

  useEffect(() => {
    if (!lichSyncKey || lichSyncKey === prevSyncKeyRef.current) return;
    prevSyncKeyRef.current = lichSyncKey;
    setChon(old => hopNhatTuLich(old, lichTurn.truong));
  }, [lichSyncKey, lichTurn]);

  const hien = new Set(cauHinh.o_hien);
  const doi = (ten, giaTri) => {
    dirtyFieldsRef.current.add(ten);
    setChon(old => ({ ...old, [ten]: giaTri }));
  };
  const homNay = new Date();
  const toiDa = new Date(homNay.getFullYear(), homNay.getMonth(), homNay.getDate() + 180);
  const soNgay = Math.min(chon.so_ngay, cauHinh.so_ngay_toi_da);

  const truong = { so_ngay: String(soNgay) };
  if (hien.has("nguoi_lon")) truong.nguoi_lon = chon.nguoi_lon;
  if (hien.has("tre_em")) truong.tre_em = chon.tre_em;
  if (hien.has("lon_tuoi")) truong.lon_tuoi = chon.lon_tuoi;
  if (hien.has("kieu_di") && chon.kieu_di) truong.kieu_di = chon.kieu_di;
  if (hien.has("so_thich") && chon.so_thich.length) truong.so_thich = chon.so_thich.slice(0, cauHinh.so_thich_toi_da);
  if (hien.has("ngay_di") && chon.ngay_di) truong.ngay_di = chon.ngay_di;
  if (hien.has("ngan_sach") && chon.ngan_sach) truong.ngan_sach = chon.ngan_sach;
  if (Array.isArray(chon.loai_tru) && chon.loai_tru.length) truong.loai_tru = [...chon.loai_tru];

  const tomTat = [
    `${soNgay} ngày`,
    hien.has("nguoi_lon") && `${chon.nguoi_lon} người lớn`,
    hien.has("tre_em") && chon.tre_em > 0 && `${chon.tre_em} trẻ em`,
    hien.has("lon_tuoi") && chon.lon_tuoi && "có người lớn tuổi",
    truong.kieu_di && KIEU_DI.find(([v]) => v === truong.kieu_di)?.[1].toLowerCase(),
    truong.so_thich && `thích ${truong.so_thich.map(v => SO_THICH.find(([k]) => k === v)?.[1].toLowerCase()).filter(Boolean).join(", ")}`,
    truong.ngay_di && `đi ngày ${truong.ngay_di.split("-").reverse().join("/")}`,
    truong.ngan_sach && `chỗ ở ${NGAN_SACH.find(([v]) => v === truong.ngan_sach)?.[1] || truong.ngan_sach}`,
  ].filter(Boolean).join(" · ");

  function bamSoThich(v) {
    dirtyFieldsRef.current.add("so_thich");
    setChon(old => {
      if (old.so_thich.includes(v)) return { ...old, so_thich: old.so_thich.filter(x => x !== v) };
      const moi = [...old.so_thich, v];
      return { ...old, so_thich: moi.slice(Math.max(0, moi.length - cauHinh.so_thich_toi_da)) };
    });
  }

  function handleMoEdit(chonCu, truongCu) {
    dirtyFieldsRef.current.clear();
    setMoBieuMau(true);
    onEditPlan?.(chonCu, truongCu);
  }

  function toggleBieuMau() {
    const seMo = !moBieuMau;
    if (seMo && lichTurn?.phase === "done" && lichTurn?.truong) {
      setChon(old => hopNhatTuLich(old, lichTurn.truong));
    }
    setMoBieuMau(seMo);
  }

  return (
    <>
      <section className="lkh-dau">
        <div className="khung">
          <p className="vet vao" style={{ "--n": 0 }}><a href="#/">Trang chủ</a> / Lên kế hoạch</p>
          <div className="lkh-dau-hang">
            <div>
              <h1 className="trang-h vao" style={{ "--n": 1 }}>Lên kế hoạch chuyến đi</h1>
              <p className="khoi-p vao" style={{ "--n": 2 }}>
                Chọn số ngày, thành phần đoàn và sở thích để nhận lịch trình từng buổi kèm bản đồ đường đi.
              </p>
            </div>
            {lichTurn && (
              <button type="button" className="btn-glass" onClick={toggleBieuMau}>
                {moBieuMau ? <><ChevronUp size={16} aria-hidden="true" /> Thu gọn biểu mẫu</> : <><ChevronDown size={16} aria-hidden="true" /> Mở biểu mẫu</>}
              </button>
            )}
          </div>
        </div>
      </section>

      <div className="khung lkh-than">
        {!lichTurn && (
          <button type="button" className="lkh-toi-mau" onClick={() => document.getElementById("lich-mau")?.scrollIntoView({ behavior: "smooth", block: "start" })}>
            <span>Xem lịch ví dụ 2 ngày bên dưới</span><span aria-hidden="true">↓</span>
          </button>
        )}

        <form
          className={`lc form-board${!moBieuMau && lichTurn ? " lc-thu-gon" : ""}`}
          onSubmit={e => {
            e.preventDefault();
            if (!pending) {
              dirtyFieldsRef.current.clear();
              setMoBieuMau(false);
              onSubmit(truong, tomTat);
            }
          }}
        >
          {(hien.has("nguoi_lon") || hien.has("tre_em")) && (
            <fieldset className="lc-nhom f-group f-col-6">
              <legend className="lc-ten"><Users size={15} aria-hidden="true" /> Đồng hành cùng bạn</legend>
              <div className="lc-chip">
                {hien.has("nguoi_lon") && <SoDem id="lc-nguoi-lon" nhan="Người lớn" giaTri={chon.nguoi_lon} min={1} max={10} onDoi={v => doi("nguoi_lon", v)} />}
                {hien.has("tre_em") && <SoDem id="lc-tre-em" nhan="Trẻ em" giaTri={chon.tre_em} min={0} max={6} onDoi={v => doi("tre_em", v)} />}
              </div>
            </fieldset>
          )}

          <fieldset className="lc-nhom f-group f-col-6">
            <legend className="lc-ten"><Calendar size={15} aria-hidden="true" /> Thời gian chuyến đi</legend>
            <div className="lc-chip">
              <div className="lc-ngay-nhanh" role="group" aria-label="Chọn nhanh số ngày">
                {[1, 2, 3, 4, 5, 6, 7].filter(n => n <= cauHinh.so_ngay_toi_da).map(n => (
                  <button key={n} type="button" className="chip chip-sm" aria-pressed={soNgay === n} onClick={() => doi("so_ngay", n)}>
                    {n} ngày
                  </button>
                ))}
              </div>
              {hien.has("ngay_di") && (
                <label className="lc-hop">
                  <span>Ngày khởi hành (tuỳ chọn)</span>
                  <input type="date" className="date-in" value={chon.ngay_di} min={ngayIso(homNay)} max={ngayIso(toiDa)} onChange={e => doi("ngay_di", e.target.value)} />
                </label>
              )}
            </div>
          </fieldset>

          {hien.has("kieu_di") && (
            <fieldset className="lc-nhom f-group f-col-4">
              <legend className="lc-ten">Nhịp độ mong muốn <small>(tuỳ chọn)</small></legend>
              <div className="lc-chip">
                {KIEU_DI.map(([v, nhan, giai]) => (
                  <button key={v} type="button" className="chip chip-sm lkh-kieu" aria-pressed={chon.kieu_di === v}
                          onClick={() => doi("kieu_di", chon.kieu_di === v ? null : v)}>
                    <span className="lkh-cham" aria-hidden="true">{Array.from({ length: SO_CHAM[v] }, (_, i) => <i key={i} />)}</span>
                    <b>{nhan}</b> <span>{giai}</span>
                  </button>
                ))}
              </div>
              {chon.kieu_di && chon.kieu_di !== "nhe_nhang" && chon.tre_em > 0 && (
                <p className="lc-tom">Đi cùng trẻ em: lịch giữ mức nhẹ nhàng, mỗi buổi một điểm.</p>
              )}
            </fieldset>
          )}

          {hien.has("so_thich") && (
            <fieldset className="lc-nhom f-group f-col-8">
              <legend className="lc-ten"><Compass size={15} aria-hidden="true" /> Sở thích chuyến đi <small>{cauHinh.so_thich_toi_da >= cauHinh.so_thich_hien.length ? "(chọn tuỳ thích)" : cauHinh.so_thich_toi_da > 1 ? `(chọn tối đa ${cauHinh.so_thich_toi_da})` : "(chọn một)"}</small></legend>
              <div className="lc-chip lc-thich-row">
                {SO_THICH.filter(([v]) => cauHinh.so_thich_hien.includes(v)).map(([v, nhan]) => (
                  <button key={v} type="button" className="interest-chip" aria-pressed={chon.so_thich.includes(v)} onClick={() => bamSoThich(v)}>
                    {ANH_THICH[v] && <img src={ganPhienBanMedia(`${ANH_LICH}${ANH_THICH[v]}.jpg`)} alt="" loading="lazy" onError={e => { e.currentTarget.style.display = "none"; }} />}
                    <span>{nhan}</span>
                  </button>
                ))}
              </div>
            </fieldset>
          )}

          {hien.has("ngan_sach") && (
            <fieldset className="lc-nhom f-group f-col-12">
              <legend className="lc-ten">Hạng chỗ ở <small>(tuỳ chọn)</small></legend>
              <div className="lc-chip">
                {NGAN_SACH.map(([v, nhan]) => (
                  <button key={v} type="button" className="chip chip-sm" aria-pressed={chon.ngan_sach === v}
                          onClick={() => doi("ngan_sach", chon.ngan_sach === v ? null : v)}>{nhan}</button>
                ))}
              </div>
            </fieldset>
          )}

          <div className="form-footer">
            <p className="lc-tom form-summary" aria-live="polite">{tomTat}</p>
            <button className="btn-gold lc-nut" type="submit" disabled={pending}>
              {pending ? "Đang xếp lịch…" : `Xếp lịch ${soNgay} ngày`}
              <ArrowRight size={16} aria-hidden="true" />
            </button>
          </div>
        </form>

        <CotLich lichTurn={lichTurn} onEditPlan={handleMoEdit} onXep={onSubmit} pending={pending} onAsk={onAsk} />
      </div>
    </>
  );
}
