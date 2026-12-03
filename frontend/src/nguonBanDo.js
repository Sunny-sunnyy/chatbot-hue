// Nguồn ô bản đồ do server gửi trong `/api/tinh_nang` (khoá `ban_do`, cấu hình tại `backend/api/routes/portal.py` `MAP_CONFIG`,
// cùng host Esri với `FRONTEND_CSP_BAN_DO` ở `backend/api/app.py`). App ghi một lần lúc tải trang; `BanDoLich.jsx` và `TrangBanDo.jsx` đọc lúc vẽ.
let nguon = null;
export const datNguonBanDo = v => { nguon = v ?? null; };
export const nguonBanDo = () => nguon;

export function chonLopTile(cfg, isDark) {
  if (!cfg) return [];
  const maxZoom = Number.isFinite(cfg.max_zoom) ? cfg.max_zoom : 18;
  if (isDark && cfg.tile_toi) {
    const layers = [{ url: cfg.tile_toi, maxZoom, maxNativeZoom: 16 }];
    if (cfg.tile_toi_nhan) layers.push({ url: cfg.tile_toi_nhan, maxZoom, maxNativeZoom: 16 });
    return layers;
  }
  return cfg.tile ? [{ url: cfg.tile, maxZoom, maxNativeZoom: 18 }] : [];
}
