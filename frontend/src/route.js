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
//   #/so-tay                 trang Sổ tay cho chuyến đi
// Hash lạ ⇒ trang chủ.
export function parseHash(hash) {
  const rawHash = String(hash || "");
  if (rawHash.startsWith("#s=") && rawHash.length > 3) {
    return { page: "chia-se", shareToken: rawHash.slice(3) };
  }
  let path;
  try {
    path = decodeURIComponent(String(hash || "").replace(/^#\/?/, ""));
  } catch {
    return { page: "trang-chu" };
  }
  const parts = path.split("/").filter(Boolean);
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

/** Hook điều hướng hash đồng bộ tức thì và cuộn đầu trang ngay khi DOM trang mới vừa commit. */
export function useRoute() {
  const [route, setRoute] = useState(() => parseHash(window.location.hash));
  useEffect(() => {
    const onChange = () => setRoute(parseHash(window.location.hash));
    window.addEventListener("hashchange", onChange);
    return () => window.removeEventListener("hashchange", onChange);
  }, []);
  useLayoutEffect(() => {
    window.scrollTo(0, 0);
  }, [route]);
  return route;
}
