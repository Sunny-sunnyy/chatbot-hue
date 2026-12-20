// Tiện ích gọi API cho Trang Theo dõi hệ thống (#/theo-doi).
// Khoá quản trị (nếu máy chủ yêu cầu) chỉ gửi qua header `X-Khoa-Theo-Doi` và giữ trong RAM của tab hiện tại.

export const HEADER_KHOA = "X-Khoa-Theo-Doi";

function taoHeadersKhoa(khoa) {
  return khoa ? { [HEADER_KHOA]: khoa } : {};
}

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
    headers: taoHeadersKhoa(khoa),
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
    headers: taoHeadersKhoa(khoa),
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
  return typeof ms === "number" && Number.isFinite(ms) ? (ms / 1000).toFixed(1).replace(".", ",") : "–";
}

export function dinhDangGiayGon(ms) {
  return typeof ms === "number" && Number.isFinite(ms) ? `${(ms / 1000).toFixed(1).replace(".", ",")} s` : "–";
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
  const n = typeof val === "number" && Number.isFinite(val) ? val : 0;
  return `$${n.toFixed(4).replace(".", ",")}`;
}

export function dinhDangUsdNgan(val) {
  const n = typeof val === "number" && Number.isFinite(val) ? val : 0;
  if (n >= 1) return `$${n.toFixed(2).replace(".", ",")}`;
  if (n >= 0.01) return `$${n.toFixed(3).replace(".", ",")}`;
  return `$${n.toFixed(4).replace(".", ",")}`;
}

export function dinhDangPhanTram(tu, mau) {
  if (!mau || typeof tu !== "number" || typeof mau !== "number") return "–";
  return `${((tu / mau) * 100).toFixed(1).replace(".", ",")}%`;
}

export function dinhDangSo(val) {
  return typeof val === "number" && Number.isFinite(val) ? val.toLocaleString("vi-VN") : "0";
}

export function dinhDangMs(ms) {
  if (typeof ms !== "number" || !Number.isFinite(ms)) return "–";
  if (ms >= 1000) return `${(ms / 1000).toFixed(2).replace(".", ",")} s`;
  return `${Math.round(ms)} ms`;
}

export function dinhDangTiLe(rate) {
  if (typeof rate !== "number" || !Number.isFinite(rate)) return "–";
  return `${(rate * 100).toFixed(1).replace(".", ",")}%`;
}

export function dinhDangGioVn(iso) {
  if (typeof iso !== "string" || !iso) return "–";
  try {
    const d = new Date(iso);
    if (Number.isNaN(d.getTime())) return iso.slice(11, 19) || iso;
    return new Intl.DateTimeFormat("vi-VN", {
      hour: "2-digit",
      minute: "2-digit",
      second: "2-digit",
      hour12: false,
      timeZone: "Asia/Ho_Chi_Minh",
    }).format(d);
  } catch {
    return iso.slice(11, 19) || iso;
  }
}

export function dinhDangGioPhutVn(iso) {
  if (typeof iso !== "string" || !iso) return "–";
  try {
    const d = new Date(iso);
    if (Number.isNaN(d.getTime())) return iso.slice(11, 16) || iso;
    return new Intl.DateTimeFormat("vi-VN", {
      hour: "2-digit",
      minute: "2-digit",
      hour12: false,
      timeZone: "Asia/Ho_Chi_Minh",
    }).format(d);
  } catch {
    return iso.slice(11, 16) || iso;
  }
}

export function taiJsonTep(tenTep, data) {
  const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json;charset=utf-8" });
  const objectUrl = URL.createObjectURL(blob);
  try {
    const link = document.createElement("a");
    link.href = objectUrl;
    link.download = tenTep;
    document.body.appendChild(link);
    link.click();
    link.remove();
  } finally {
    URL.revokeObjectURL(objectUrl);
  }
}

const ROUTE_LABELS = {
  tro_ly_hue: "Hỏi đáp Huế",
  lap_lich_v2: "Lập lịch trình",
  sua_lich_v2: "Chỉnh sửa lịch trình",
  anh_vision: "Nhận diện ảnh",
  anh_ung_vien: "Nhận diện ảnh",
  tro_chuyen: "Trò chuyện",
  ngoai_pham_vi: "Ngoài phạm vi",
  khan_cap: "Tình huống khẩn cấp",
  khong_ro: "Chưa phân loại",
};

export function nhanNhanh(route) {
  if (!route) return "Chưa phân loại";
  if (ROUTE_LABELS[route]) return ROUTE_LABELS[route];
  if (String(route).startsWith("anh")) return "Nhận diện ảnh";
  if (String(route).includes("lich")) return "Lịch trình";
  return String(route);
}

const ERROR_OUTCOMES = new Set([
  "error",
  "failed",
  "timeout",
  "generation_failed",
  "stream_error_after_text",
  "retracted",
  "loi_model",
  "internal_error",
  "generator_unavailable",
  "qua_tai",
]);

const REFUSAL_OUTCOMES = new Set([
  "refusal",
  "refusal_no_sources",
  "max_turns",
  "out_of_scope",
  "insufficient",
  "tu_choi",
  "ngoai_pham_vi",
  "khong_nhan_ra",
]);

const DISCONNECT_OUTCOMES = new Set(["client_disconnect", "client_disconnected", "cancelled", "stopped"]);
const CONFIRM_OUTCOMES = new Set(["cho_xac_nhan", "pending_confirm", "needs_confirm", "clarify", "nhap"]);

export function isErrorTrace(t) {
  if (!t) return false;
  if (typeof t.status_code === "number" && t.status_code >= 400) return true;
  const o = String(t.outcome || "").toLowerCase();
  return ERROR_OUTCOMES.has(o) || o.startsWith("loi_");
}

export function isDisconnectTrace(t) {
  if (!t) return false;
  return DISCONNECT_OUTCOMES.has(String(t.outcome || "").toLowerCase());
}

export function isRefusalTrace(t) {
  if (!t) return false;
  if (t.refusal === true) return true;
  const o = String(t.outcome || "").toLowerCase();
  return REFUSAL_OUTCOMES.has(o) || o.startsWith("tu_choi_");
}

export function isPendingConfirmTrace(t) {
  if (!t) return false;
  const o = String(t.outcome || "").toLowerCase();
  return CONFIRM_OUTCOMES.has(o) || o.includes("xac_nhan") || o.includes("confirm");
}

export function isUnchangedItineraryTrace(t) {
  if (!t) return false;
  const nActions = t.sua_lich_n_hanh_dong ?? t.sua_lich?.n_hanh_dong;
  if (typeof nActions === "number" && nActions === 0) return true;
  const route = String(t.route || "");
  if (route.includes("sua_lich") && t.planner?.ok === false) return true;
  if (t.lich_khung && t.lich_khung.thay_doi === false) return true;
  return false;
}

/**
 * Phân loại trung thực kết quả dành cho người dùng cuối.
 * Không gắn nhầm "Đã giải quyết" / "OK" khi `refusal === true` hoặc lịch không đổi.
 */
export function phanLoaiKetQuaTrace(t) {
  if (!t) return { key: "unknown", label: "Chưa rõ", tone: "neutral" };
  if (isErrorTrace(t)) return { key: "error", label: "Lỗi xử lý", tone: "err" };
  if (isDisconnectTrace(t)) return { key: "disconnect", label: "Đã ngắt", tone: "warn" };
  if (isPendingConfirmTrace(t)) return { key: "confirm", label: "Chờ xác nhận", tone: "warn" };
  if (isRefusalTrace(t)) {
    const webOut = t.web_outcome || t.web?.outcome;
    if (webOut === "khong_tin_cay") {
      return { key: "refusal", label: "Chưa đủ thông tin", tone: "warn" };
    }
    return { key: "refusal", label: "Chưa đủ thông tin", tone: "warn" };
  }
  if (isUnchangedItineraryTrace(t)) {
    return { key: "unchanged", label: "Không đổi lịch", tone: "warn" };
  }
  if (t.failover_used) {
    return { key: "failover", label: "Đã trả lời (dự phòng)", tone: "warn" };
  }
  if (t.kind === "anh" && Number(t.usd || 0) === 0) {
    return { key: "answered", label: "Đã nhận diện ($0)", tone: "ok" };
  }
  return { key: "answered", label: "Đã trả lời", tone: "ok" };
}

export function effectiveSessionId(t) {
  if (!t) return "";
  if (t.session_id) return String(t.session_id);
  return t.client_ip ? `ip:${t.client_ip}` : "";
}

export function shortId(id, len = 10) {
  if (typeof id !== "string" || !id) return "–";
  return id.length > len ? `${id.slice(0, len)}…` : id;
}

export function nhanLuuTru(storage) {
  const s = String(storage || "").toLowerCase();
  if (s === "sqlite" || s === "wal") return "SQLite WAL";
  if (s === "ram") return "RAM tạm thời";
  return storage ? String(storage).toUpperCase() : "Chưa rõ";
}
