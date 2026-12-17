// Tiện ích gọi API cho Partner & Knowledge Ops Studio (#/theo-doi).
// Khoá quản trị chỉ truyền qua header `X-Khoa-Theo-Doi`, không lưu xuống bộ nhớ bền của trình duyệt hay URL.

export const HEADER_KHOA = "X-Khoa-Theo-Doi";

export function thongDiepLoi(status, fallback) {
  if (status === 403) return "Sai khoá quản trị.";
  if (status === 404) return "Không tìm thấy mục hoặc trang theo dõi chưa bật.";
  if (status === 429) return "Nhập sai khoá quá nhiều lần. Chờ 15 phút rồi thử lại.";
  if (status === 503) return "Chức năng chưa được cấu hình hoặc cơ sở dữ liệu tạm thời chưa sẵn sàng.";
  return fallback || "Chưa tải được dữ liệu. Thử lại.";
}

export async function goiStudioJson(url, khoa, { method = "GET" } = {}) {
  const res = await fetch(url, {
    method,
    headers: { [HEADER_KHOA]: khoa },
  });
  let payload = null;
  try {
    payload = await res.json();
  } catch {
    payload = null;
  }
  if (!res.ok) {
    const detail = payload && typeof payload.detail === "string" ? payload.detail : "";
    const err = new Error(detail || thongDiepLoi(res.status));
    err.status = res.status;
    throw err;
  }
  return payload;
}

export async function taiDeXuatMarkdown(khoa) {
  const res = await fetch("/api/theo_doi/knowledge_gaps/de_xuat.md", {
    headers: { [HEADER_KHOA]: khoa },
  });
  if (!res.ok) {
    const err = new Error(thongDiepLoi(res.status, "Chưa tải được tệp DE_XUAT.md."));
    err.status = res.status;
    throw err;
  }
  const blob = await res.blob();
  const objectUrl = URL.createObjectURL(blob);
  try {
    const link = document.createElement("a");
    link.href = objectUrl;
    link.download = "DE_XUAT.md";
    document.body.appendChild(link);
    link.click();
    link.remove();
  } finally {
    URL.revokeObjectURL(objectUrl);
  }
}

export function dinhDangGiay(ms) {
  return typeof ms === "number" && Number.isFinite(ms) ? (ms / 1000).toFixed(1) : "–";
}

export function dinhDangNgayVn(iso) {
  if (typeof iso !== "string" || !iso) return "–";
  const parts = iso.slice(0, 10).split("-");
  return parts.length === 3 ? `${parts[2]}/${parts[1]}` : iso;
}

export function dinhDangNgayDayDu(iso) {
  if (typeof iso !== "string" || !iso) return "–";
  const parts = iso.slice(0, 10).split("-");
  return parts.length === 3 ? `${parts[2]}/${parts[1]}/${parts[0]}` : iso;
}

export function dinhDangUsd(val) {
  return typeof val === "number" && Number.isFinite(val) ? `$${val.toFixed(4)}` : "$0.0000";
}

export function dinhDangPhanTram(tu, mau) {
  if (!mau || typeof tu !== "number" || typeof mau !== "number") return "–";
  return `${((tu / mau) * 100).toFixed(1)}%`;
}

export function dinhDangSo(val) {
  return typeof val === "number" && Number.isFinite(val) ? val.toLocaleString("vi-VN") : "0";
}
