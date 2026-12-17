// Chia sẻ lịch trình không trạng thái qua URL nén `#s=...` (`CompressionStream("deflate")` — 0 DB, F5 trang thường vẫn sạch).
import { useEffect, useState } from "react";

const NHAN_BUOI = { sang: "Buổi sáng", chieu: "Buổi chiều", toi: "Buổi tối" };
const KIEU_DI = { nhe_nhang: "Nhẹ nhàng", can_bang: "Cân bằng", kham_pha: "Khám phá nhiều" };
const MAX_DECOMPRESSED_BYTES = 65536;
const ERR_PAYLOAD_TOO_LARGE = "payload_too_large";

export function dinhDangNgayChiaSe(nd) {
  if (typeof nd !== "string") return "";
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(nd.trim());
  return m ? `${m[3]}/${m[2]}/${m[1]}` : nd;
}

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

async function readStreamBytes(stream, maxBytes = MAX_DECOMPRESSED_BYTES) {
  const reader = stream.getReader();
  const chunks = [];
  let total = 0;
  try {
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      total += value.byteLength;
      if (total > maxBytes) {
        await reader.cancel(ERR_PAYLOAD_TOO_LARGE).catch(() => {});
        throw new Error(ERR_PAYLOAD_TOO_LARGE);
      }
      chunks.push(value);
    }
  } finally {
    reader.releaseLock();
  }
  const merged = new Uint8Array(total);
  let offset = 0;
  for (const c of chunks) {
    merged.set(c, offset);
    offset += c.byteLength;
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
    writer.write(jsonBytes).catch(() => {});
    writer.close().catch(() => {});
    const compressed = await readStreamBytes(cs.readable, MAX_DECOMPRESSED_BYTES);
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
        writer.write(bytes).catch(() => {});
        writer.close().catch(() => {});
        rawBytes = await readStreamBytes(ds.readable, MAX_DECOMPRESSED_BYTES);
      } catch (err) {
        if (err?.message === ERR_PAYLOAD_TOO_LARGE) return null;
        rawBytes = bytes;
      }
    }
    if (rawBytes.byteLength > MAX_DECOMPRESSED_BYTES) return null;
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
    setDuLieu(undefined);
    giaiLinkLich(token)
      .then(res => { if (!huy) setDuLieu(res); })
      .catch(() => { if (!huy) setDuLieu(null); });
    return () => { huy = true; };
  }, [token]);

  if (duLieu === undefined) {
    return (
      <div className="khung cs-trang">
        <section className="reading-paper cs-the" aria-busy="true" role="status">
          <p className="cs-meta">Đang mở lịch trình được chia sẻ…</p>
        </section>
      </div>
    );
  }
  if (!duLieu) {
    return (
      <div className="khung cs-trang">
        <section className="reading-paper cs-the" role="alert">
          <p className="cs-nhan">Lịch trình Huế được chia sẻ</p>
          <h1>Liên kết lịch trình không hợp lệ</h1>
          <p className="cs-meta">
            Đường dẫn chia sẻ có thể đã bị cắt thiếu ký tự, sai định dạng hoặc vượt quá dung lượng cho phép.
          </p>
          <p className="cs-actions">
            <a className="btn-glass" href="#/len-ke-hoach">Tạo lịch trình Huế mới</a>
          </p>
        </section>
      </div>
    );
  }
  const ngayHien = dinhDangNgayChiaSe(duLieu.nd);
  const meta = [
    ngayHien ? `Ngày đi dự kiến: ${ngayHien}` : "",
    duLieu.kd ? `Nhịp đi: ${KIEU_DI[duLieu.kd] || duLieu.kd}` : "",
  ].filter(Boolean).join(" · ");
  return (
    <div className="khung cs-trang">
      <section className="reading-paper cs-the">
        <p className="cs-nhan">Lịch trình Huế được chia sẻ (chỉ đọc)</p>
        <h1>Lịch trình {duLieu.n} ngày tại Huế</h1>
        {meta && <p className="cs-meta">{meta}</p>}
        {duLieu.g.filter(ng => ng && typeof ng === "object").map((ng, ngIdx) => (
          <div key={ng.n ?? ngIdx} className="cs-ngay">
            <h2>Ngày {ng.n ?? ngIdx + 1}</h2>
            <ul>
              {(Array.isArray(ng.m) ? ng.m : []).filter(Array.isArray).map((item, idx) => (
                <li key={idx}>
                  <strong>{NHAN_BUOI[item[0]] || item[0]}</strong>
                  {item[1] ? ` (${item[1]})` : ""}: {item[2]}
                </li>
              ))}
            </ul>
          </div>
        ))}
        <p className="cs-actions">
          <a className="btn-glass" href="#/len-ke-hoach">Tạo hoặc tùy chỉnh lịch trình riêng của bạn</a>
        </p>
      </section>
    </div>
  );
}
