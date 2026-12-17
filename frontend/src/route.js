import { useEffect, useLayoutEffect, useState } from "react";

// Điều hướng bằng hash: 0 gói router ngoài, server chỉ phục vụ `/` ⇒ tải lại / chia sẻ link vẫn đúng trang.
//   #/                       trang chủ
//   #/kham-pha               5 lĩnh vực
//   #/kham-pha/<linh_vuc>    danh sách bài một lĩnh vực
//   #/kham-pha/bai/<id>      một bài chi tiết
//   #/kham-pha/chu-de        lưới chủ đề của "Hồ sơ theo chủ đề"
//   #/kham-pha/chu-de/<mã>   trang đọc hồ sơ của một chủ đề
//   #/len-ke-hoach · #/tro-ly · #/tro-ly/anh · #/gioi-thieu
//   #/ban-do[/<id>]          trang Bản đồ (kèm điểm chọn sẵn khi có <id>)
//   #/theo-doi               trang theo dõi quản trị
//   #/gioi-thieu/<mục>       trang Giới thiệu, cuộn tới mục có id đó
//   #/cho-o[/<khu>]          trang Chỗ ở, lọc sẵn theo khu
//   #/cam-nang[/<ma>]        cẩm nang QR cho một cơ sở lưu trú (tùy chọn ?nguon=qr hoặc /?noi_o=<ma>&nguon=qr)
//   #/so-tay                 trang Sổ tay cho chuyến đi
// Hash lạ ⇒ trang chủ.
const MA_CAM_NANG_RE = /^[a-z0-9_-]{1,80}$/i;

export function maCamNangHopLe(raw) {
  if (typeof raw !== "string" || raw.length > 80) return null;
  return MA_CAM_NANG_RE.test(raw) ? raw.toLowerCase() : null;
}

export function parseCamNangQuery(search) {
  const raw = String(search || "");
  if (!raw) return null;
  const params = new URLSearchParams(raw.startsWith("?") ? raw.slice(1) : raw);
  const ma = maCamNangHopLe(params.get("noi_o"));
  if (!ma) return null;
  return { page: "cam-nang", ma, tuQr: params.get("nguon") === "qr" };
}

export function parseHash(hash, search = "") {
  const rawHash = String(hash || "");
  if (rawHash.startsWith("#s=") && rawHash.length > 3) {
    return { page: "chia-se", shareToken: rawHash.slice(3) };
  }
  const stripped = rawHash.replace(/^#\/?/, "");
  if (!stripped) {
    return parseCamNangQuery(search) || { page: "trang-chu" };
  }
  const qIdx = stripped.indexOf("?");
  const rawPath = qIdx >= 0 ? stripped.slice(0, qIdx) : stripped;
  const rawQuery = qIdx >= 0 ? stripped.slice(qIdx + 1) : "";
  let path;
  try {
    path = decodeURIComponent(rawPath);
  } catch {
    return { page: "trang-chu" };
  }
  const parts = path.split("/").filter(Boolean);
  if (parts[0] === "cam-nang") {
    const ma = parts.length === 2 ? maCamNangHopLe(parts[1]) : null;
    const tuQr = Boolean(ma) && new URLSearchParams(rawQuery).get("nguon") === "qr";
    return { page: "cam-nang", ma, tuQr };
  }
  if (parts[0] === "kham-pha") {
    if (parts[1] === "bai" && parts.length > 2) return { page: "bai", baiId: parts.slice(2).join("/") };
    if (parts[1] === "chu-de") return parts[2] ? { page: "ho-so", ma: parts[2] } : { page: "chu-de" };
    if (parts[1]) return { page: "linh-vuc", linhVuc: parts[1] };
    return { page: "kham-pha" };
  }
  if (parts[0] === "ho-so") return parts[1] ? { page: "ho-so", ma: parts[1] } : { page: "chu-de" };
  if (parts[0] === "gioi-thieu") return parts[1] ? { page: "gioi-thieu", muc: parts[1] } : { page: "gioi-thieu" };
  if (parts[0] === "cho-o") return parts[1] ? { page: "cho-o", khu: parts[1] } : { page: "cho-o" };
  if (parts[0] === "ban-do") return parts.length > 1 ? { page: "ban-do", diemId: parts.slice(1).join("/") } : { page: "ban-do" };
  if (parts[0] === "hoi-bang-anh" || parts[0] === "hoi-anh") return { page: "tro-ly", hoiAnh: true };
  if (parts[0] === "tro-ly") return parts[1] === "anh" ? { page: "tro-ly", hoiAnh: true } : { page: "tro-ly" };
  if (parts[0] === "ke-hoach") return { page: "len-ke-hoach" };
  if (["len-ke-hoach", "theo-doi", "so-tay"].includes(parts[0])) return { page: parts[0] };
  return { page: "trang-chu" };
}

export function baiHref(id) {
  return `#/kham-pha/bai/${String(id).split("/").map(encodeURIComponent).join("/")}`;
}

export function banDoHref(id) {
  if (!id) return "#/ban-do";
  return `#/ban-do/${String(id).split("/").map(encodeURIComponent).join("/")}`;
}

export function camNangHref(ma) {
  const clean = maCamNangHopLe(ma);
  if (!clean) return "#/cam-nang";
  return `#/cam-nang/${encodeURIComponent(clean)}`;
}

// Bỏ ?noi_o= / ?nguon=qr khỏi URL sau khi nhận route để tải lại hoặc bấm Back không đếm lặp lượt quét QR.
function urlCamNangSach(loc) {
  const params = new URLSearchParams(loc.search || "");
  const coNoiO = params.has("noi_o");
  const hashStr = String(loc.hash || "");
  const hashCoQuery = /^#\/?cam-nang(?:\/[^?#]*)?\?/.test(hashStr);
  if (!coNoiO && !hashCoQuery) return null;

  const parsed = parseHash(hashStr, loc.search);
  if (parsed.page !== "cam-nang" || !parsed.ma) return null;

  params.delete("noi_o");
  if (params.get("nguon") === "qr") params.delete("nguon");
  const nextSearch = params.toString() ? `?${params.toString()}` : "";
  const nextUrl = `${loc.pathname || "/"}${nextSearch}${camNangHref(parsed.ma)}`;
  const currentUrl = `${loc.pathname || "/"}${loc.search || ""}${hashStr}`;
  return nextUrl === currentUrl ? null : nextUrl;
}

/** Hook điều hướng hash đồng bộ tức thì và cuộn đầu trang ngay khi DOM trang mới vừa commit. */
export function useRoute() {
  const [route, setRoute] = useState(() => parseHash(window.location.hash, window.location.search));
  useEffect(() => {
    const onChange = () => setRoute(parseHash(window.location.hash));
    window.addEventListener("hashchange", onChange);
    return () => window.removeEventListener("hashchange", onChange);
  }, []);
  useEffect(() => {
    const sach = urlCamNangSach(window.location);
    if (!sach) return;
    try {
      window.history.replaceState(window.history.state, "", sach);
    } catch {
      // Bỏ qua khi môi trường chặn replaceState.
    }
  }, [route]);
  useLayoutEffect(() => {
    window.scrollTo(0, 0);
  }, [route]);
  return route;
}
