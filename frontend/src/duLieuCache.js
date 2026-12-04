import { toaDoHopLe } from "./toaDo.js";

// Cache bộ nhớ trong phiên cho các endpoint đọc dữ liệu tĩnh/bán tĩnh, giúp chuyển trang hiện ngay 0 ms.
let banDoData = null;
let banDoPromise = null;

let choOData = null;
let choOPromise = null;

const MAX_BAI_CACHE = 40;
const baiData = new Map();
const baiPromises = new Map();

function chuanHoaBanDo(d) {
  const mkUid = (lop, x) => {
    const raw = String(x.id ?? x.ten);
    return raw.startsWith(`${lop}:`) ? raw : `${lop}:${raw}`;
  };
  const diem = (d.diem || []).filter(x => toaDoHopLe(x.toa_do)).map(x => ({ ...x, lop: "diem", uid: mkUid("diem", x) }));
  const quan = (d.quan || []).filter(x => toaDoHopLe(x.toa_do)).map(x => ({ ...x, lop: "quan", uid: mkUid("quan", x) }));
  const choO = (d.cho_o || []).filter(x => toaDoHopLe(x.toa_do)).map(x => ({ ...x, lop: "cho_o", uid: mkUid("cho_o", x) }));
  return { diem, quan, choO, tatCa: [...diem, ...quan, ...choO] };
}

export function docBanDoCache() {
  return banDoData;
}

export function layBanDo() {
  if (banDoData) return Promise.resolve(banDoData);
  if (!banDoPromise) {
    banDoPromise = fetch("/api/ban_do")
      .then(r => (r.ok ? r.json() : Promise.reject(r.status)))
      .then(raw => {
        banDoData = chuanHoaBanDo(raw);
        return banDoData;
      })
      .catch(err => {
        banDoPromise = null;
        return Promise.reject(err);
      });
  }
  return banDoPromise;
}

export function docChoOCache() {
  return choOData;
}

export function layChoO() {
  if (choOData) return Promise.resolve(choOData);
  if (!choOPromise) {
    choOPromise = fetch("/api/cho_o")
      .then(r => (r.ok ? r.json() : Promise.reject(r.status)))
      .then(data => {
        choOData = data;
        return choOData;
      })
      .catch(err => {
        choOPromise = null;
        return Promise.reject(err);
      });
  }
  return choOPromise;
}

export function docBaiCache(baiId) {
  return baiData.get(baiId) || null;
}

export function layBai(baiId) {
  if (baiData.has(baiId)) return Promise.resolve(baiData.get(baiId));
  if (!baiPromises.has(baiId)) {
    const p = fetch(`/api/kham_pha/bai?id=${encodeURIComponent(baiId)}`)
      .then(r => (r.ok ? r.json() : Promise.reject(r.status)))
      .then(data => {
        if (baiData.size >= MAX_BAI_CACHE) {
          const oldest = baiData.keys().next().value;
          if (oldest !== undefined) baiData.delete(oldest);
        }
        baiData.set(baiId, data);
        baiPromises.delete(baiId);
        return data;
      })
      .catch(err => {
        baiPromises.delete(baiId);
        return Promise.reject(err);
      });
    baiPromises.set(baiId, p);
  }
  return baiPromises.get(baiId);
}
