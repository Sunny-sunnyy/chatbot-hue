// Chia sẻ lịch trình không trạng thái qua URL nén `#s=...` (`CompressionStream("deflate")` — 0 DB, F5 trang thường vẫn sạch).
import { useEffect, useState } from "react";

const NHAN_BUOI = { sang: "Buổi sáng", chieu: "Buổi chiều", toi: "Buổi tối" };
const KIEU_DI = { nhe_nhang: "Nhẹ nhàng", can_bang: "Cân bằng", kham_pha: "Khám phá nhiều" };

function bytesToBase64Url(bytes) {
  let bin = "";
  for (let i = 0; i < bytes.length; i += 1) bin += String.fromCharCode(bytes[i]);
  return btoa(bin).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

function base64UrlToBytes(token) {
  const clean = String(token || "").trim().replace(/-/g, "+").replace(/_/g, "/");
  const pad = "=".repeat((4 - (clean.length % 4)) % 4);
  const bin = atob(clean + pad);
  const out = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i += 1) out[i] = bin.charCodeAt(i);
  return out;
}

async function readStreamBytes(stream) {
  const reader = stream.getReader();
  const chunks = [];
  let total = 0;
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    chunks.push(value);
    total += value.length;
  }
  const merged = new Uint8Array(total);
  let offset = 0;
  for (const c of chunks) {
    merged.set(c, offset);
    offset += c.length;
  }
  return merged;
}

export function rutGonLich(lich) {
  const ts = lich?.tham_so || {};
  const g = (lich?.ngay || []).map(ng => ({
    n: ng.ngay,
    m: (ng.muc || [])
      .filter(m => (m.loai === "tham_quan" || m.loai === "hoat_dong_toi") && m.ten)
      .map(m => [m.buoi || "", m.gio || "", m.ten]),
  }));
  const out = { v: 1, n: g.length, g };
  if (ts.kieu_di) out.kd = ts.kieu_di;
  if (ts.ngay_di) out.nd = ts.ngay_di;
  return out;
}

export async function nenLinkLich(lich) {
  const jsonBytes = new TextEncoder().encode(JSON.stringify(rutGonLich(lich)));
  if (typeof CompressionStream === "function") {
    const cs = new CompressionStream("deflate");
    const writer = cs.writable.getWriter();
    writer.write(jsonBytes);
    writer.close();
    const compressed = await readStreamBytes(cs.readable);
    return bytesToBase64Url(compressed);
  }
  return bytesToBase64Url(jsonBytes);
}

export async function giaiLinkLich(token) {
  if (!token || token.length > 4096) return null;
  try {
    const bytes = base64UrlToBytes(token);
    let rawBytes = bytes;
    if (typeof DecompressionStream === "function") {
      try {
        const ds = new DecompressionStream("deflate");
        const writer = ds.writable.getWriter();
        writer.write(bytes);
        writer.close();
        rawBytes = await readStreamBytes(ds.readable);
      } catch {
        rawBytes = bytes;
      }
    }
    const data = JSON.parse(new TextDecoder().decode(rawBytes));
    if (!data || data.v !== 1 || !Array.isArray(data.g)) return null;
    return data;
  } catch {
    return null;
  }
}

export function TrangChiaSeLich({ token }) {
  const [duLieu, setDuLieu] = useState(undefined);
  useEffect(() => {
    let huy = false;
    giaiLinkLich(token).then(res => { if (!huy) setDuLieu(res); });
    return () => { huy = true; };
  }, [token]);

  if (duLieu === undefined) {
    return <div className="khung"><p>Đang mở lịch trình được chia sẻ…</p></div>;
  }
  if (!duLieu) {
    return (
      <div className="khung">
        <h1>Liên kết lịch trình không hợp lệ</h1>
        <p>Đường dẫn chia sẻ có thể đã bị cắt thiếu ký tự. Bạn có thể <a href="#/len-ke-hoach">tạo lịch trình Huế mới tại đây</a>.</p>
      </div>
    );
  }
  return (
    <section className="khung reading-paper" style={{ padding: "2rem", borderRadius: "16px", marginTop: "1.5rem" }}>
      <p style={{ fontSize: "0.85rem", opacity: 0.75, marginBottom: "0.25rem" }}>Lịch trình Huế được chia sẻ (chỉ đọc)</p>
      <h1 style={{ marginTop: 0 }}>Lịch trình {duLieu.n} ngày tại Huế</h1>
      <p style={{ opacity: 0.85 }}>
        {duLieu.nd ? `Ngày đi dự kiến: ${duLieu.nd}` : ""}
        {duLieu.nd && duLieu.kd ? " · " : ""}
        {duLieu.kd ? `Nhịp đi: ${KIEU_DI[duLieu.kd] || duLieu.kd}` : ""}
      </p>
      {duLieu.g.map(ng => (
        <div key={ng.n} style={{ marginTop: "1.25rem" }}>
          <h2>Ngày {ng.n}</h2>
          <ul>
            {(ng.m || []).map((item, idx) => (
              <li key={idx}>
                <strong>{NHAN_BUOI[item[0]] || item[0]}</strong>
                {item[1] ? ` (${item[1]})` : ""}: {item[2]}
              </li>
            ))}
          </ul>
        </div>
      ))}
      <p style={{ marginTop: "1.5rem" }}>
        <a className="btn-glass" href="#/len-ke-hoach">Tạo hoặc tùy chỉnh lịch trình riêng của bạn</a>
      </p>
    </section>
  );
}
