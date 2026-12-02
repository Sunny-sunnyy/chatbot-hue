import { Suspense, lazy, useEffect, useRef, useState } from "react";
import { boMaTrichDan } from "./markdown.js";
import { toaDoHopLe } from "./toaDo.js";
import { SourceLine } from "./SourceLine.jsx";
import { dungIcs, dungIcsV2 } from "./lich_ics.js";
import { baiHref } from "./route.js";
import { anhCuaBai } from "./anhBai.js";

const BanDoLich = lazy(() => import("./BanDoLich.jsx"));

// Thẻ lịch "Lên kế hoạch" bản 2 + lưu lịch (tách từ chat.jsx, đợt 0 giao diện H1; hành vi giữ nguyên).
export const MAP_PREFIX = "https://www.google.com/maps/search/";  // D11: chỉ nhận link bản đồ đúng gốc này (kiểm cả phía trình duyệt)

// "Lên kế hoạch" bản 2 (spec 5c.5): thẻ lịch vẽ TỪ KHUNG do code dựng (tên, buổi, giờ, ghi chú); câu model đổ vào theo `id_muc`, chưa tới ⇒
// "đang viết…". Loại mục chưa biết (đợt sau: ăn uống…) ⇒ bỏ qua, không lỗi. Nút "Sửa" điền lại biểu mẫu bằng đúng giá trị đã gửi.
const NHAN_BUOI_V2 = { sang: "Sáng", trua: "Trưa", chieu: "Chiều", toi: "Tối" };
// User 15/11: buổi để trống không hiện trong lịch ⇒ mục "nghi" của server (tối nghỉ / để trống / tối tự do) bị bỏ qua như loại chưa biết;
// lý do "không xếp buổi tối" của nhóm có trẻ em / người lớn tuổi vẫn có một dòng ở "Ghi chú của lịch".
const LOAI_MUC_V2 = new Set(["tham_quan", "hoat_dong_toi"]);
const NHAN_MUC_V2 = { co_the_di_lai: "có thể đi lại", kiem_lich_dien: "kiểm lịch diễn trước khi đi" };  // cùng chữ với server (`NHAN_MUC`)
// Điểm nhấn 14/11 (User: Lên kế hoạch "đơn điệu"): nhãn + màu theo loại điểm (`loai_diem` của server, lấy từ bảng điểm) — màu luôn đi kèm chữ.
const NHAN_LOAI_DIEM = { di_tich: "Di tích", am_thuc: "Ẩm thực", thien_nhien: "Thiên nhiên", le_hoi_nghe_thuat: "Lễ hội, nghệ thuật", chup_anh: "Chụp ảnh" };

// Khoảnh khắc chính (mẫu 16, `c_nghien_cuu_wow.md`): mỗi ngày một dòng sông Hương đi QUA từng điểm theo thứ tự trong ngày, vẽ dần khi cuộn
// (lkh.css, chỉ dưới html.hieu-ung; giảm chuyển động ⇒ hiện sẵn cả đường). Toạ độ = tâm chấm buổi (màn rộng) hoặc tâm ảnh (màn hẹp), đo lại khi
// khung đổi cỡ (ảnh tải xong, đổi khổ). Trang trí: aria-hidden, không chặn bấm.
function SongNgay({ dongRef, khoa }) {
  const [d, setD] = useState("");
  useEffect(() => {  // useEffect (không layout): ref của <ul> anh em đứng SAU thành phần này mới chắc đã gắn
    const ul = dongRef.current;
    if (!ul || typeof ResizeObserver === "undefined") return undefined;
    const ve = () => {
      const goc = ul.getBoundingClientRect();
      const diem = [...ul.querySelectorAll(":scope > .lkh-muc")].map(li => [".lkh-cham-buoi", ".lich-anh img", ".lkh-khong-anh"]
        .map(c => li.querySelector(c)).find(e => e && e.offsetParent !== null)).filter(Boolean).map(e => {
          const b = e.getBoundingClientRect();
          return [Math.round(b.left + b.width / 2 - goc.left), Math.round(b.top + b.height / 2 - goc.top)];
        });
      if (diem.length < 2) { setD(""); return; }
      let p = `M${diem[0][0]} ${diem[0][1]}`;
      diem.slice(1).forEach(([x, y], i) => {
        const [px, py] = diem[i], w = (i % 2 ? -1 : 1) * 22, dy = y - py;  // uốn trái / phải xen kẽ như khúc sông
        p += ` C${px + w} ${py + dy / 3}, ${x + w} ${y - dy / 3}, ${x} ${y}`;
      });
      setD(p);
    };
    ve();
    const ro = new ResizeObserver(ve);
    ro.observe(ul);
    return () => ro.disconnect();
  }, [dongRef, khoa]);
  if (!d) return null;
  // Hướng "Dòng sông dẫn đường" (22/11/2026): hai lớp cùng một đường — dải nước (lớp cũ, vẫn vẽ dần khi cuộn) + nét đứt chạy giữa dòng như
  // nét sông dùng chung (`song/hinh.jsx`). Lớp nét đứt chỉ hiện trên màn hình (lkh.css `@media screen`) ⇒ bản in y như trước.
  return (
    <svg className="lkh-song-ngay" aria-hidden="true">
      <path className="lkh-song-nen" d={d} pathLength="1" />
      <path className="lkh-song-chay" d={d} />
    </svg>
  );
}

function NgayLich({ ng, turnKey, cau, xong, theoNgay, i, an }) {
  const dongRef = useRef(null);
  const muc = ng.muc.filter(m => LOAI_MUC_V2.has(m.loai));
  return (
    <section id={`ngay-${turnKey}-${ng.ngay}`} className="lich-ngay hien" style={{ "--n": i }} aria-label={`Ngày ${ng.ngay}`}>
      <h3>Ngày {ng.ngay}{ng.ngay_thang ? ` · ${THU_V2[ng.thu]} ${ng.ngay_thang.split("-").reverse().join("/")}` : ""}
        {ng.chang?.length > 0 && <span className="lkh-chang">{ng.chang.join(" → ")}</span>}</h3>
      <div className="lkh-dong-khung">
        <SongNgay dongRef={dongRef} khoa={muc.map(m => m.id_muc).join(",")} />
        <ul className="lkh-dong" ref={dongRef}>
          {muc.map((m, k) => {
            const loai = (m.loai_diem || []).filter(x => NHAN_LOAI_DIEM[x]);
            return [
              m.phut_di != null && <li key={`${m.id_muc}-di`} className="lkh-di">khoảng {m.phut_di} phút đi</li>,
              <li key={m.id_muc} className={`lkh-muc lkh-${MAU_BUOI[m.buoi] || "sang"} ${loai[0] ? `lkh-l-${loai[0]}` : ""}`}
                  style={{ "--k": k }}>
                <span className="lkh-cham-buoi" aria-hidden="true">
                  <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                    <path d={IC_BUOI[m.buoi] || IC_BUOI.sang} /></svg>
                </span>
                {anhHopLe(m.anh) ? <AnhLich anh={m.anh} ten={m.ten} /> : <span className="lkh-khong-anh" aria-hidden="true" />}
                <div className="lkh-than">
                  <span className="lich-buoi">{NHAN_BUOI_V2[m.buoi] || m.buoi}{m.gio ? ` · ${m.gio}` : ""}</span>
                  <span className="lich-ten">{typeof m.bai_id === "string" ? <a href={baiHref(m.bai_id)}>{m.ten}</a> : m.ten}{(m.nhan || []).filter(x => NHAN_MUC_V2[x]).map(x => <small key={x}>{NHAN_MUC_V2[x]}</small>)}</span>
                  {m.ghi_chu && <span className="lkh-ghi-toi">{m.ghi_chu}</span>}
                  {loai.length > 0 && <span className="lkh-loai">{loai.map(x => <small key={x} className={`lkh-loai-${x}`}>{NHAN_LOAI_DIEM[x]}</small>)}</span>}
                  <span className="lich-cau">{cau[m.id_muc] != null ? <span className="lkh-cau-moi">{boMaTrichDan(cau[m.id_muc])}</span>
                    : !xong && <><span className="sr-only">đang viết…</span><span className="lkh-xuong" aria-hidden="true" /><span className="lkh-xuong lkh-ngan" aria-hidden="true" /></>}
                  </span>
                </div>
              </li>,
            ];
          })}
        </ul>
      </div>
      {an?.length > 0 && <AnUong an={an} />}
      {theoNgay(ng.ngay).length > 0 && <ul className="lkh-du-bao">{theoNgay(ng.ngay).map((g, j) => <li key={j}>{g.cau}</li>)}</ul>}
    </section>
  );
}
const THU_V2 = ["Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy", "Chủ nhật"];  // `thu` của server: thứ Hai = 0

// Đợt 2 (B): ảnh tự host của điểm (cờ `anh_lich`) — chỉ vẽ khi `src` dưới /anh/lich/ (ảnh Commons hoặc ảnh web tự host — server kiểm nguồn; trình
// duyệt như link bản đồ); điểm không có ảnh ⇒ không vẽ gì (không ảnh thay). Không hiện dòng ghi công (User 14/11: nguồn chỉ còn trong bảng
// dữ liệu). `src` của server tính từ gốc `public/` ⇒ ghép `BASE_URL` (/static/) như ảnh cổng (`anh.js`).
const ANH_LICH = "/anh/lich/";
export function anhHopLe(a) {
  // chỉ file tự host dưới /anh/lich/ (server đã kiểm nguồn lúc khởi động; giao diện không hiện ghi công — User 14/11)
  return !!a && typeof a.src === "string" && a.src.startsWith(ANH_LICH) && !a.src.slice(ANH_LICH.length).includes("/");
}

function AnhLich({ anh, ten }) {
  return (
    <figure className="lich-anh">
      <img src={`${import.meta.env.BASE_URL}${anh.src.slice(1)}`} alt={anh.chu_thich ? `${ten} — ${anh.chu_thich}` : ten} loading="lazy" decoding="async" />
    </figure>
  );
}

const KIEU_V2 = { nhe_nhang: "nhẹ nhàng", can_bang: "cân bằng", kham_pha: "khám phá nhiều" };
const MAU_BUOI = { sang: "sang", trua: "sang", chieu: "chieu", toi: "toi" };
const IC_BUOI = { sang: "M12 3v2M12 19v2M4.2 4.2l1.4 1.4M18.4 18.4l1.4 1.4M3 12h2M19 12h2M4.2 19.8l1.4-1.4M18.4 5.6l1.4-1.4M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8z",
                  chieu: "M17 18a5 5 0 0 0-10 0M12 9V3M4.2 10.2l1.4 1.4M1 18h2M21 18h2M18.4 11.6l1.4-1.4M23 22H1",
                  toi: "M21 12.8A9 9 0 1 1 11.2 3 7 7 0 0 0 21 12.8z" };
IC_BUOI.trua = IC_BUOI.sang;

// H1 (14/11): thẻ lịch kiểu dòng thời gian (bản mẫu `data/ui_mau_2026-11-14/h1/len_ke_hoach.html`). Giữ lớp bộ đo bám: .lich-v2 .lich-hieu
// .lich-ngay (aria-label "Ngày N") .lich-ten .lich-cau .lich-anh .lich-ghi-chu .lich. Ghi chú dự báo có `ngay` ⇒ đặt dưới đúng ngày (B, trường mới).
// Phút đi `phut_di` (B) chỉ có giữa hai mục cùng buổi ⇒ chỉ vẽ khi có trường, không đoán.
// Khối "Đã đổi / Chưa làm" của lượt sửa bằng lời — câu do CODE viết; dòng "Chưa làm…" đã tự nói ⇒ không chồng thêm "Không đổi được:" (tự thử 16/11)
// Chủ dự án 21:48 23/11/2026: việc chưa làm được hiện như một TIN THƯỜNG của trợ lý — không khung đỏ, không ký tự « » — và các câu lệnh gợi ý là NÚT
// bấm (`d.nut` = [{nhan, gui}] do server dựng; bấm = gửi đúng câu `gui` như người dùng gõ). Nút chỉ vẽ khi có `onAsk`: lượt MỚI NHẤT ở khung trợ lý /
// trang Trợ lý, và khối đầu thẻ lịch ở cột Lên kế hoạch; các lượt cũ chỉ hiện chữ. Tiền tố là lời nói, không phải nhãn lỗi.
const TIEN_TO_CHUA_DOI = "Mình chưa đổi được: ";
// Ba loại nút của một dòng (server dựng): {nhan, gui} gửi đúng câu `gui` · thêm `chon` {cu, moi} ⇒ vẫn hiện `gui` làm câu của người dùng nhưng lượt mang
// `suaChon` (server áp thẳng lựa chọn, không gọi model — như thẻ chọn điểm thay) · {nhan, mo: "bieu_mau"} ⇒ không gửi gì, mở biểu mẫu Lên kế hoạch
// (điểm ở khu xa cần lịch dài hơn). Nút `mo` chỉ vẽ khi nơi gọi đưa `onMo`.
const NUT_HOP_LE = n => n && typeof n.nhan === "string" && (n.mo === "bieu_mau" || (typeof n.gui === "string" && n.gui.length > 0 && n.gui.length <= 200));
const CHON_HOP_LE = c => c && typeof c.cu === "string" && typeof c.moi === "string";
export function NutDoi({ d, onAsk = null, onMo = null }) {
  const nut = !d.duoc && Array.isArray(d.nut) ? d.nut.filter(NUT_HOP_LE).filter(n => (n.mo ? onMo : onAsk)).slice(0, 6) : [];
  if (nut.length === 0) return null;
  return (
    <span className="lkh-doi-nut">
      {nut.map(n => (n.mo
        ? <button key="mo-bieu-mau" type="button" className="chip chip-sm" onClick={() => onMo()}>{n.nhan}</button>
        : <button key={n.gui} type="button" className="chip chip-sm"
                  onClick={() => onAsk(n.gui, CHON_HOP_LE(n.chon) ? { suaChon: { cu: n.chon.cu, moi: n.chon.moi } } : undefined)}>{n.nhan}</button>))}
    </span>
  );
}
// BẢN THỬ nút "Hoàn tác lần sửa này" (công tắc server `sua_lich_hoan_tac`): lượt sửa ĐÃ ĐỔI được lịch mang `lich.hoan_tac` = {nhan, ma}; App đưa hàm
// gọi server qua `batHoanTac` (cùng kiểu `batXuatLich`, `batSoTay`). Nút chỉ vẽ ở lượt MỚI NHẤT (nơi có `onAsk`) — nút của lượt cũ hơn server từ chối.
// Được ⇒ lượt mới (lịch đã trở lại) thay chỗ lượt này làm lượt mới nhất nên nút tự mất; không được ⇒ câu của server cạnh nút, nút mờ.
let HOAN_TAC = null;
export function batHoanTac(goi) { HOAN_TAC = typeof goi === "function" ? goi : null; }
const HOAN_TAC_HOP_LE = h => h && typeof h.nhan === "string" && h.nhan.length > 0 && h.nhan.length <= 60 && typeof h.ma === "string" && /^[0-9a-f]{6,32}$/.test(h.ma);
function NutHoanTac({ hoanTac }) {
  const [tt, setTt] = useState({ dang: false, loi: "", hetHieuLuc: false });
  async function bam() {
    setTt({ dang: true, loi: "", hetHieuLuc: false });
    const kq = await HOAN_TAC(hoanTac.ma);
    if (!kq.ok) setTt({ dang: false, loi: kq.cau || "Chưa hoàn tác được.", hetHieuLuc: !!kq.hetHieuLuc });
  }
  return (
    <p className="lkh-hoan-tac">
      <button type="button" className="chip chip-sm" disabled={tt.dang || tt.hetHieuLuc} onClick={bam}>{tt.dang ? "Đang hoàn tác…" : hoanTac.nhan}</button>
      {tt.loi && <span role="status">{tt.loi}</span>}
    </p>
  );
}

function ThayDoi({ thayDoi, onAsk, onMo = null, hoanTac = null }) {
  return (
    <>
    <ul className="lkh-doi" aria-label="Thay đổi của lịch">
      {thayDoi.map((d, i) => {
        const cau = d.cau.replace(/^Không đổi được: /, "");
        // `hoi`: dòng là một câu trợ lý HỎI LẠI (bỏ hoạt động tối: đổi hay để trống) ⇒ không gắn tiền tố; dòng mở đầu "Chưa làm" đã tự nói
        return (
          <li key={i} className={d.duoc ? "lkh-doi-duoc" : d.hoi ? "lkh-doi-hoi" : "lkh-doi-chua"}>
            {d.duoc || d.hoi || /^Chưa làm/.test(cau) ? "" : TIEN_TO_CHUA_DOI}{cau}
            <NutDoi d={d} onAsk={onAsk} onMo={onMo} />
          </li>
        );
      })}
    </ul>
    {onAsk && HOAN_TAC && HOAN_TAC_HOP_LE(hoanTac) && <NutHoanTac key={hoanTac.ma} hoanTac={hoanTac} />}
    </>
  );
}

// `gon` (khung trợ lý nổi): lượt sửa bằng lời chỉ hiện khối thay đổi + nút mở cả lịch — khung nổi hẹp, vẽ lại cả lịch mỗi lượt đẩy khối
// "Đã đổi" xuống dưới mép (tự thử 16/11); trang Lên kế hoạch đã có cột lịch theo bản sửa.
export function LichV2({ turn, onEditPlan, gon = false, onAsk = null, onMo = null, laLichHienHanh = true, sauLichHienHanh = false }) {
  const [moRong, setMoRong] = useState(false);
  const lich = turn.lichV2;
  if (gon && !moRong && Array.isArray(lich.thay_doi) && lich.thay_doi.length > 0) {
    const coDuoc = lich.thay_doi.some(d => d.duoc);
    return (
      <div className="bubble lich-v2 lkh-gon">
        {turn.noticeAnToan && <p className="notice notice-an-toan" role="note">{turn.noticeAnToan}</p>}
        <ThayDoi thayDoi={lich.thay_doi} onAsk={onAsk} onMo={onMo} hoanTac={lich.hoan_tac} />
        {/* review C m-1: nút cùng dòng với câu dẫn — đặt riêng một dòng thì nút khuất dưới mép khung nổi */}
        <p className="lkh-gon-dan">{coDuoc ? "Lịch đã cập nhật theo các thay đổi trên. " : ""}
          <button type="button" className="lkh-gon-nut" onClick={() => setMoRong(true)}>Xem cả lịch</button></p>
      </div>
    );
  }
  const cau = turn.cauV2 || {};
  const xong = turn.phase === "done";
  const ts = lich.tham_so || {};
  const banDo = lich.ngay.some(ng => ng.muc.some(m => toaDoHopLe(m.toa_do)))
    ? lich.ngay.flatMap(ng => ng.muc.filter(m => m.loai === "tham_quan" || m.loai === "hoat_dong_toi")
        .filter(m => typeof m.map_url === "string" && m.map_url.startsWith(MAP_PREFIX))
        .map((m, i) => ({ ten: m.ten, map_url: m.map_url, ngay: ng.ngay, buoi: m.buoi, thu_tu: i + 1, toa_do: m.toa_do })))
    : [];
  const theoNgay = n => lich.ghi_chu.filter(g => g.ngay === n);
  const chung = lich.ghi_chu.filter(g => g.ngay == null);
  const ngayDau = lich.ngay[0];
  const diCung = [ts.nguoi_lon ? `${ts.nguoi_lon} người lớn` : null, ts.tre_em ? `${ts.tre_em} trẻ em` : null, ts.lon_tuoi ? "có người lớn tuổi" : null]
    .filter(Boolean).join(" · ");
  return (
    <div className="bubble lich-v2">
      {turn.noticeAnToan && <p className="notice notice-an-toan" role="note">{turn.noticeAnToan}</p>}
      <p className="lkh-chi-in lkh-in-tieu-de">Lịch trình Huế {lich.ngay.length} ngày</p>
      <div className="lkh-thanh">
        {ngayDau?.ngay_thang && <div><small>Bắt đầu</small><b>{THU_V2[ngayDau.thu]} {ngayDau.ngay_thang.split("-").reverse().join("/")}</b></div>}
        {diCung && <div><small>Đi cùng</small><b>{diCung}</b></div>}
        <div><small>Thời gian</small><b>{lich.ngay.length} ngày{KIEU_V2[ts.kieu_di] ? ` · ${KIEU_V2[ts.kieu_di]}` : ""}</b></div>
      </div>
      <p className="lich-hieu">{lich.minh_hieu.replaceAll("**", "")}</p>
      {/* Sửa lịch bằng lời (B, cờ `sua_lich_v2`): `lich.thay_doi` = [{cau, duoc}] — câu do CODE viết đã có sẵn động từ ("Đã bỏ…", "Chưa làm…")
          ⇒ vẽ nguyên câu, màu theo `duoc`; lượt không sửa ⇒ không có khối này */}
      {Array.isArray(lich.thay_doi) && lich.thay_doi.length > 0 && <ThayDoi thayDoi={lich.thay_doi} onAsk={onAsk} onMo={onMo} hoanTac={lich.hoan_tac} />}
      <section className="lkh-tong" aria-label="Tổng quan">
        <p className="lkh-tong-h">Tổng quan</p>
        <ol>{lich.ngay.map(ng => (
          <li key={ng.ngay}><a href={`#ngay-${turn.key}-${ng.ngay}`} onClick={e => { e.preventDefault();
            document.getElementById(`ngay-${turn.key}-${ng.ngay}`)?.scrollIntoView({ behavior: "smooth", block: "start" }); }}>Ngày {ng.ngay}</a>{" "}
            {ng.muc.filter(m => LOAI_MUC_V2.has(m.loai)).map(m => m.ten).join(" → ")}</li>
        ))}</ol>
      </section>
      <div className="lkh-ngay-ds">
        {lich.ngay.map((ng, i) => <NgayLich key={ng.ngay} ng={ng} turnKey={turn.key} cau={cau} xong={xong} theoNgay={theoNgay} i={i}
                                              an={(lich.an || []).filter(a => a.ngay === ng.ngay)} />)}
      </div>
      {banDo.length > 0 && <Suspense fallback={null}><BanDoLich items={banDo} turnKey={turn.key} /></Suspense>}
      {chung.length > 0 && (
        <div className="lich-ghi-chu">
          <p className="font-semibold">Ghi chú của lịch</p>
          <ul>{chung.map((g, i) => <li key={i} className={`lkh-gc-${g.ma || "khac"}`}>{g.cau}</li>)}</ul>
        </div>
      )}
      {/* User 15/11: khối nơi ở chỉ khi người dùng đã chọn / nói hạng chỗ ở; chưa hỏi ⇒ server gửi `cho_o_link` ⇒ một dòng link sang trang Chỗ ở */}
      {lich.o_dau ? <NoiO o={lich.o_dau} /> : lich.cho_o_link === true && (
        <p className="lkh-o-them"><a href="#/cho-o">Cần chỗ ở? Xem gợi ý theo khu</a>, hoặc nhắn trợ lý hạng sao bạn muốn (ví dụ “ở khách sạn 3 sao”).</p>
      )}
      {turn.sources?.length > 0 && <SourceLine turn={turn} />}
      {turn.notice && <p className="notice">{turn.notice}</p>}
      {/* chỉ hiện khi IN: dòng cuối — file rời khỏi trang thì không còn ghi chú nào của giao diện đi theo. Không in ghi công ảnh (User 14/11). */}
      <div className="lkh-chi-in">
        <p>{DONG_CUOI_LICH}</p>
      </div>
      {xong && (
        <div className="lich">
          <LuuLich getText={() => vanBanLich(turn, boMaTrichDan(turn.text || ""), [])} />
          {laLichHienHanh ? (
            <>
              <NutIcs lich={lich} cau={cau} anToan={turn.noticeAnToan} turnKey={turn.key} />
              {XUAT_LICH && turn.key !== "mau" && <XuatLich lichRev={lich.lich_rev} />}
            </>
          ) : (
            <>
              {XUAT_LICH && turn.key !== "mau" && <NutInLich />}
              <p className="text-sm text-muted lkh-lich-cu">
                {sauLichHienHanh ? "Lịch chưa thay đổi — dùng nút xuất ở lịch phía trên" : "Lịch cũ — xem lịch đang dùng ở cuối"}
              </p>
            </>
          )}
          {onEditPlan && <button type="button" className="retry" onClick={() => onEditPlan(null, turn.truong)}>Sửa — điền lại biểu mẫu</button>}
        </div>
      )}
    </div>
  );
}

// Gợi ý nơi ở (B, cờ `luu_tru_lich`): khối do CODE chọn (khu cả chuyến, ≤ 5 cơ sở, lý do, nhãn xác nhận trên trang đặt phòng). Link tìm phòng kiểm theo
// allowlist 3 sàn OTA qua `linkPhongHopLe(url)` (kiểm cả phía trình duyệt ở LichV2, ChoO, chat), mở tab mới khi bấm; không giá, không "còn phòng".
export const LINK_TIM_PHONG = "https://www.booking.com/searchresults.html?ss=";
export const LINK_TIM_PHONG_HOSTS = new Set(["www.booking.com", "www.agoda.com", "www.traveloka.com"]);
export function linkPhongHopLe(url) {
  if (typeof url !== "string" || !url || /[\r\n\0]/.test(url)) return false;
  try {
    const u = new URL(url);
    if (u.protocol !== "https:" || !LINK_TIM_PHONG_HOSTS.has(u.hostname.toLowerCase())) return false;
    let decodedSearch = "";
    try { decodedSearch = decodeURIComponent(u.search); } catch { return false; }
    if (u.pathname.includes("..") || u.search.includes("..") || decodedSearch.includes("..") || /%2e%2e/i.test(url)) return false;
    return true;
  } catch {
    return false;
  }
}

export function HoiPhongNut({ mau }) {
  const [bao, setBao] = useState("");
  if (typeof mau !== "string" || !mau) return null;
  async function chep() {
    try {
      await navigator.clipboard.writeText(mau);
      setBao("Đã chép mẫu hỏi phòng.");
    } catch {
      setBao("Trình duyệt không cho sao chép ở trang này.");
    }
  }
  return (
    <span className="lkh-hoi-phong">
      <button type="button" className="chip chip-sm" onClick={chep}>Chép mẫu hỏi phòng</button>
      {bao && <span className="text-sm text-muted" role="status">{bao}</span>}
    </span>
  );
}
// Ảnh cơ sở lưu trú (14/11): chỉ file tự host dưới /anh/khach_san/ (server kiểm lúc khởi động; ảnh "không chắc" không có trong bảng); 0 chữ ghi công.
const ANH_KS = "/anh/khach_san/";
const anhKsHopLe = a => typeof a === "string" && a.startsWith(ANH_KS) && a.endsWith(".jpg") && !a.includes("..");
// Quán ăn gợi ý (cờ `quan_lich`, code chọn ≤ 2 quán cùng cụm ≤ 2 km): quán kho ⇒ "Đọc bài"; nguồn mở ⇒ nhãn nguồn mở + link bản đồ.
// Link chỉ nhận đúng gốc bản đồ của lịch (như link điểm); không giờ / giá / điện thoại.
// Ảnh nhỏ cạnh tên quán (C 14/11 tối): quán kho ⇒ ảnh Khám phá của bài (`anhBai.js`, bỏ ảnh `kc`); quán ngoài kho ⇒ ảnh tự host `anh/quan/<mã>` do server gửi
// (chỉ nhận đúng mẫu tên đó). Không ảnh ⇒ không vẽ gì; không ghi công (User 14/11).
const ANH_QUAN = /^quan\/[a-z0-9_]{1,40}$/;
function anhQuan(q) {
  // ảnh cạnh tên quán = "đây là quán đó" ⇒ ảnh kho `kc` (người nhìn không chắc đúng quán) không hiện ở đây (review E m-1), như cạnh câu trả lời
  if (typeof q.bai_id === "string") { const a = anhCuaBai(q.bai_id); return a && !a.kc ? a.anh : null; }
  return typeof q.anh === "string" && ANH_QUAN.test(q.anh) ? q.anh : null;
}

function AnUong({ an }) {
  return (
    <ul className="lkh-an" aria-label="Ăn uống gợi ý">
      {an.map(a => (
        <li key={a.bua}>
          <span className="lkh-an-h">{a.bua === "trua" ? "Ăn trưa" : "Ăn tối"} gần {a.gan}</span>
          {typeof a.ghi_chu === "string" && <span className="lkh-an-gc">{a.ghi_chu}</span>}
          {a.quan.map(q => (
            <span key={q.ten} className="lkh-an-q">
              {anhQuan(q) && <img className="lkh-an-anh" src={`${import.meta.env.BASE_URL}anh/${anhQuan(q)}.jpg`} alt="" loading="lazy" decoding="async" />}
              {typeof q.bai_id === "string" ? <a href={baiHref(q.bai_id)}>{q.ten}</a>
                : typeof q.map_url === "string" && q.map_url.startsWith(MAP_PREFIX)
                  ? <a href={q.map_url} target="_blank" rel="noopener noreferrer">{q.ten}</a> : q.ten}
              <small>{q.loai}{q.nhan ? ` · ${q.nhan}` : ""}</small>
            </span>
          ))}
        </li>
      ))}
    </ul>
  );
}

function NoiO({ o }) {
  const ds = (o.co_so || []).filter(c => c.ten);
  if (!ds.length) return null;
  const nhanO = o.nhan || "Gợi ý theo vị trí và hạng sao. Hãy xem giá và phòng còn trống trên trang đặt phòng.";
  const nhacO = /trang đặt phòng/i.test(nhanO) ? nhanO : `${nhanO} Xem giá và phòng còn trống trên trang đặt phòng.`;
  return (
    <section className="lkh-o" aria-label="Nơi ở gợi ý">
      <p className="lkh-o-h">Nơi ở gợi ý: khu {o.ten_khu}</p>
      <p className="lkh-o-ly">{o.ly_do}</p>
      <ul>{ds.map(c => (
        <li key={c.ten} className={anhKsHopLe(c.anh) ? "lkh-o-co-anh" : undefined}>
          {anhKsHopLe(c.anh) &&
            <img className="lkh-o-anh" src={`${import.meta.env.BASE_URL}${c.anh.slice(1)}`} alt={c.ten} loading="lazy" decoding="async" />}
          <span className="lkh-o-ten">{c.ten}</span> <small>{c.xep_hang}</small>
          {c.dia_chi && <span className="lkh-o-dc">{c.dia_chi}</span>}
          <span className="lkh-o-link">
            {typeof c.map_url === "string" && c.map_url.startsWith(MAP_PREFIX) &&
              <a href={c.map_url} target="_blank" rel="noopener noreferrer">Bản đồ</a>}
            {XUAT_NANG_CAO && c.deep_links
              ? [["booking", "Booking"], ["agoda", "Agoda"], ["traveloka", "Traveloka"]].map(([k, nhan]) => (
                  linkPhongHopLe(c.deep_links[k]) &&
                  <a key={k} href={c.deep_links[k]} target="_blank" rel="noopener noreferrer">{nhan}</a>
                ))
              : linkPhongHopLe(c.link) && <a href={c.link} target="_blank" rel="noopener noreferrer">Tìm phòng</a>}
            {XUAT_NANG_CAO && <HoiPhongNut mau={c.mau_hoi_phong} />}
          </span>
        </li>
      ))}</ul>
      <p className="lkh-o-nhan">{nhacO} Nguồn: {o.nguon}.</p>
      {typeof o.khu === "string" && /^[a-z_]+$/.test(o.khu) && <p className="lkh-o-them"><a href={`#/cho-o/${o.khu}`}>Xem thêm chỗ ở khu này</a></p>}
    </section>
  );
}

// Việc agent (4) 14/11: thêm lịch vào lịch điện thoại / máy tính — tệp .ics do code dựng từ khung (lich_ics.js), tải về bằng Blob (không gửi đi).
// Lịch không có ngày đi ⇒ không đoán ngày: thay nút bằng dòng nhắc.
function NutIcs({ lich, cau, anToan, turnKey = null }) {
  const [bao, setBao] = useState("");
  const [dang, setDang] = useState(false);
  const coNgay = lich.ngay.every(ng => ng.ngay_thang);
  if (!coNgay) return <p className="lkh-ics-nhac">Chọn ngày đi ở biểu mẫu để thêm lịch vào lịch điện thoại.</p>;
  async function taiIcs() {
    if (dang) return;
    if (XUAT_NANG_CAO && turnKey !== "mau") {
      setDang(true);
      setBao("Đang tạo file .ics…");
      try {
        const icsUrl = lich?.lich_rev ? `/api/lich/ics?rev=${encodeURIComponent(lich.lich_rev)}` : "/api/lich/ics";
        const r = await fetch(icsUrl, { credentials: "same-origin" });
        if (!r.ok) {
          const loi = await r.json().catch(() => null);
          setBao(loi?.error?.message || (r.status === 409
            ? "Lịch này đã cũ do bạn vừa tạo hoặc sửa lịch mới. Hãy dùng nút xuất ở lịch đang hiện ở cuối."
            : "Chưa tạo được tệp .ics."));
          return;
        }
        const url = URL.createObjectURL(await r.blob());
        const a = document.createElement("a");
        a.href = url;
        a.download = "lich-trinh-hue.ics";
        a.click();
        setTimeout(() => URL.revokeObjectURL(url), 1000);
        setBao("Mở tệp vừa tải để thêm vào ứng dụng lịch.");
        return;
      } catch {
        // rơi về bản dựng tại trình duyệt nếu mạng lỗi (KHÔNG rơi khi server trả lỗi HTTP như 409)
      } finally {
        setDang(false);
      }
    }
    const sach = Object.fromEntries(Object.entries(cau || {}).map(([k, v]) => [k, boMaTrichDan(v)]));
    const kq = XUAT_NANG_CAO ? dungIcsV2(lich, sach, new Date(), anToan) : dungIcs(lich, sach, new Date(), anToan);
    if (!kq) return;
    const url = URL.createObjectURL(new Blob([kq.ics], { type: "text/calendar;charset=utf-8" }));
    const a = document.createElement("a");
    a.href = url;
    a.download = "lich-trinh-hue.ics";
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
    setBao("Mở tệp vừa tải để thêm vào ứng dụng lịch.");
  }
  return (
    <span className="lkh-ics">
      <button type="button" className="retry" disabled={dang} onClick={taiIcs}>Tải tệp lịch</button>
      <span className="text-sm text-muted" role="status">{bao}</span>
    </span>
  );
}

// Xuất lịch (19/11, cờ server `xuat_pptx` ⇒ khoá `xuat_pptx` của `/api/tinh_nang`; App gọi `batXuatLich` một lần khi cờ về):
// - "In / Lưu PDF": khung in của trình duyệt trên chính thẻ lịch này (CSS in ở `lkh.css`); không gửi gì đi đâu.
// - "Tải PowerPoint": `GET /api/lich/pptx` (hoặc `POST /api/lich/pptx` khi bật `slide_designer`).
let XUAT_LICH = false;
export function batXuatLich(co) { XUAT_LICH = co === true; }
let XUAT_NANG_CAO = false;
export function batXuatNangCao(co) { XUAT_NANG_CAO = co === true; }
let SLIDE_DESIGNER = false;
export function batSlideDesigner(co) { SLIDE_DESIGNER = co === true; }
let SLIDE_DESIGNER_AI = false;
export function batSlideDesignerAi(co) { SLIDE_DESIGNER_AI = co === true; }
// Bản thử "Sổ tay cho chuyến đi" (công tắc server `so_tay`, mặc định tắt): App đưa hàm mở trang sổ tay khi công tắc bật; không có hàm ⇒ không vẽ nút.
let MO_SO_TAY = null;
export function batSoTay(mo) { MO_SO_TAY = typeof mo === "function" ? mo : null; }

const THEME_OPTIONS = [
  ["di_san_tram", "Di sản trầm"],
  ["song_huong_xanh", "Sông Hương xanh"],
  ["co_do_hien_dai", "Cố đô hiện đại"],
];

function inTheLich(nutEl) {
  const the = nutEl?.closest(".lich-v2");
  if (!the) return;
  the.classList.add("lkh-dang-in");
  document.documentElement.classList.add("in-lich");
  const xong = () => { the.classList.remove("lkh-dang-in"); document.documentElement.classList.remove("in-lich"); window.removeEventListener("afterprint", xong); };
  window.addEventListener("afterprint", xong);
  // ảnh `loading="lazy"` dưới màn hình đầu chưa tải ⇒ bản in thiếu ảnh: tải hết ảnh của thẻ rồi mới mở khung in (chờ tối đa 4 giây)
  const anh = [...the.querySelectorAll("img")];
  anh.forEach(i => { i.loading = "eager"; });
  const cho = Promise.all(anh.map(i => (i.complete ? Promise.resolve() : i.decode().catch(() => {}))));
  Promise.race([cho, new Promise(r => setTimeout(r, 4000))]).then(() => window.print());
}

function NutInLich() {
  const ref = useRef(null);
  return <button ref={ref} type="button" className="retry lkh-nut-in" onClick={() => inTheLich(ref.current)}>In / Lưu PDF</button>;
}

function XuatLich({ lichRev = null }) {
  const [bao, setBao] = useState("");
  const [dang, setDang] = useState(null);  // null | "fast" | "ai"
  const [themeId, setThemeId] = useState("di_san_tram");
  const ref = useRef(null);
  async function taiPptx(useAi = false) {
    if (dang) return;
    setDang(useAi ? "ai" : "fast");
    setBao(useAi ? "Đang thiết kế slide AI…" : "Đang tạo file…");
    try {
      const params = new URLSearchParams();
      if (SLIDE_DESIGNER) params.set("theme", themeId);
      if (lichRev) params.set("rev", lichRev);
      const qs = params.toString();
      const getUrl = qs ? `/api/lich/pptx?${qs}` : "/api/lich/pptx";
      const r = useAi
        ? await fetch("/api/lich/pptx", {
            method: "POST",
            credentials: "same-origin",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ theme_id: themeId, ...(lichRev ? { rev: lichRev } : {}) }),
          })
        : await fetch(getUrl, { credentials: "same-origin" });
      if (!r.ok) {
        const loi = await r.json().catch(() => null);
        setBao(loi?.error?.message || (r.status === 409
          ? "Lịch này đã cũ do bạn vừa tạo hoặc sửa lịch mới. Hãy dùng nút xuất ở lịch đang hiện ở cuối."
          : "Chưa tải được file — thử lại sau."));
        return;
      }
      const slideSource = r.headers.get("X-Slide-Source");
      const url = URL.createObjectURL(await r.blob());
      const a = document.createElement("a");
      a.href = url;
      a.download = "lich-trinh-hue.pptx";
      a.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
      if (useAi && slideSource === "code") {
        setBao("Đã tải lich-trinh-hue.pptx (bản theo mẫu — thiết kế AI tạm chưa tạo được).");
      } else {
        setBao("Đã tải lich-trinh-hue.pptx.");
      }
    } catch {
      setBao("Chưa tải được file — kiểm tra mạng rồi thử lại.");
    } finally {
      setDang(null);
    }
  }
  return (
    <span className="lkh-xuat" ref={ref}>
      <button type="button" className="retry lkh-nut-in" onClick={() => inTheLich(ref.current)}>In / Lưu PDF</button>
      {SLIDE_DESIGNER && (
        <select className="lkh-theme-chon" aria-label="Phong cách slide" value={themeId} disabled={!!dang} onChange={e => setThemeId(e.target.value)}>
          {THEME_OPTIONS.map(([id, ten]) => <option key={id} value={id}>{ten}</option>)}
        </select>
      )}
      {SLIDE_DESIGNER_AI ? (
        <>
          <button type="button" className="retry" disabled={!!dang} onClick={() => taiPptx(false)}>Tải PowerPoint nhanh</button>
          <button type="button" className="retry" disabled={!!dang} onClick={() => taiPptx(true)}>Tải PowerPoint AI (~15–20s)</button>
        </>
      ) : (
        <button type="button" className="retry" disabled={!!dang} onClick={() => taiPptx(false)}>Tải PowerPoint</button>
      )}
      {MO_SO_TAY && <button type="button" className="retry lkh-nut-so-tay" disabled={!!dang} onClick={() => MO_SO_TAY(lichRev)}>Sổ tay cho chuyến đi</button>}
      <span className="text-sm text-muted" role="status">{bao}</span>
    </span>
  );
}

// Việc nhỏ (1) 08/11: lưu lịch ra chữ thường — chữ lấy từ phần đang hiện (không gọi server, không gửi đi đâu). Nút "Tải về (.txt)" đã BỎ
// (chủ dự án 21:10 23/11/2026: "chỉ cần tải về power point là được rồi"); còn "Sao chép lịch" ở đây, "Tải PowerPoint" + "In / Lưu PDF" ở `XuatLich`.
const DONG_CUOI_LICH = "Từ Trợ lý Huế — giờ mở cửa, giá vé có thể thay đổi theo thời điểm, hãy kiểm lại trước khi đi.";

export function vanBanLich(turn, answerText, items) {
  const links = items.filter(item => typeof item.map_url === "string" && item.map_url.startsWith(MAP_PREFIX));
  const diem = links.map(i => (i.ngay ? `Ngày ${i.ngay} · ${i.thu_tu}. ${i.ten}: ${i.map_url}` : `- ${i.ten}: ${i.map_url}`));
  // chữ thường (dán vào tin nhắn / ghi chú): bỏ dấu đậm Markdown "**" của câu trả lời ("**Ngày 1**", "bấm **Sửa**") — tự thử 16/11
  // soát khác hãng 18/11: câu an toàn (bản tin chính thức + 112) chỉ được VẼ trên màn hình ⇒ bản sao chép / tải về gửi cho người đi cùng bị mất câu đó.
  // Có `noticeAnToan` ⇒ đặt ngay dưới dòng đầu, trước lịch (như trên màn hình); không có ⇒ văn bản y như trước.
  const anToan = turn.noticeAnToan ? ["", turn.noticeAnToan] : [];
  // đuôi "— sai thì bấm Sửa." của dòng "Mình hiểu" chỉ có nghĩa trên màn hình (có nút Sửa) ⇒ bản sao chép / tải về bỏ đuôi đó
  return [turn.question + (turn.summary ? ` · ${turn.summary}` : ""), ...anToan, "", answerText.replaceAll("**", "").replace(/\s*—\s*sai thì bấm Sửa\.?/, ".").trim(),
          ...(diem.length ? ["", "Bản đồ từng điểm:", ...diem] : []), "", DONG_CUOI_LICH, ""].join("\n");
}

export function LuuLich({ getText }) {
  const [bao, setBao] = useState("");
  async function saoChep() {
    try {
      await navigator.clipboard.writeText(getText());  // chỉ có ở trang https / localhost
      setBao("Đã sao chép lịch.");
    } catch {
      setBao("Trình duyệt không cho sao chép lịch ở trang này.");
    }
  }
  return (
    <div className="luu-lich">
      <button type="button" className="retry" onClick={saoChep}>Sao chép lịch</button>
      <span className="text-sm text-muted" role="status">{bao}</span>
    </div>
  );
}
