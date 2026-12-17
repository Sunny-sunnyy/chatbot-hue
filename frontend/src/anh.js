// Ảnh của cổng (User chốt 07/11): đóng vào bản build (`public/anh/`), không link ảnh ngoài — CSP `img-src 'self'` giữ nguyên.
// Chỉ đường ảnh: giao diện không hiện ghi công (User 14/11). Nguồn + giấy phép từng ảnh giữ ở bảng dữ liệu
// `data/nghien_cuu_giao_dien_2026-11-06/anh/viwiki/bay_anh_dot1.json` (ảnh Commons) — không vào bản build.
/* global __CO_ANH_LE_HOI_RIENG__ */

const GOC = `${import.meta.env.BASE_URL}anh/`;

// `srcNho`: bản cho màn ≤ 760 px (`data/phase_11/anh_cong/tools/anh_nho.py`; việc nhỏ 10 — điện thoại tải ít byte hơn).
function anh(file) {
  return { src: GOC + file, srcNho: GOC + file.replace(/\.jpg$/, "_nho.jpg") };
}

export const MAN_NHO = "(max-width: 760px)";  // cùng mốc khổ điện thoại của `index.css`

// Ảnh lễ hội: ảnh thật chỉ có khi máy build có file `public/anh/rieng/` (xem `vite.config.js`); không thì ảnh Commons.
const LE_HOI = __CO_ANH_LE_HOI_RIENG__ ? anh("rieng/lv_festivals.jpg") : anh("lv_festivals.jpg");

export const ANH_DAU_TRANG = { song: anh("dau_trang_song.jpg"), ngoMon: anh("dau_trang_ngo_mon.jpg") };

// Khoá = mã lĩnh vực (`LINH_VUC` ở `chung.jsx`).
export const ANH_LINH_VUC = {
  foods: anh("lv_foods.jpg"),
  heritages: anh("lv_heritages.jpg"),
  festivals: LE_HOI,
  performing_arts: anh("lv_performing_arts.jpg"),
  travel: anh("lv_travel.jpg"),
};

// Ảnh đại diện dùng chung theo nhóm cho mục chưa có ảnh thật (chỉ cần đặt file vào `frontend/public/anh/mac_dinh/`).
export const ANH_DAI_DIEN_NHOM = {
  khach_san: `${GOC}mac_dinh/khach_san.jpg`,
  homestay: `${GOC}mac_dinh/homestay.jpg`,
  quan_an: `${GOC}mac_dinh/quan_an.jpg`,
  ca_phe: `${GOC}mac_dinh/ca_phe.jpg`,
};

const SM = `${GOC}son_mai/`;

export const ANH_SON_MAI = {
  heroDark: `${SM}a_hero_dark.jpg`,
  heroDarkVideo: { webm: `${SM}a_hero_dark_loop.webm`, mp4: `${SM}a_hero_dark_loop.mp4`, poster: `${SM}a_hero_dark_video_poster.jpg` },
  heroLight: `${SM}a_hero_light.jpg`,
  heroLightVideo: { webm: `${SM}a_hero_light_loop.webm`, mp4: `${SM}a_hero_light_loop.mp4`, poster: `${SM}a_hero_light_video_poster.jpg` },
  khamPhaVideo: { webm: `${SM}a_kham_pha_loop.webm`, mp4: `${SM}a_kham_pha_loop.mp4`, poster: `${SM}a_kham_pha_poster.jpg` },
  emptyState: `${SM}c_empty_state.jpg`,
  emptyStateVideo: { webm: `${SM}c_empty_state_loop.webm`, mp4: `${SM}c_empty_state_loop.mp4`, poster: `${SM}c_empty_state_video_poster.jpg` },
  bannerChoO: `${SM}a_banner_cho_o.jpg`,
  bannerGioiThieu: `${SM}a_banner_gioi_thieu.jpg`,
  trailer: { mp4: `${SM}hue_trailer_20s.mp4`, poster: `${SM}hue_trailer_poster.jpg` },
  linhVuc: {
    heritages: { src: `${SM}a_lv_heritage.jpg`, fallback: `${SM}a_hero_dark.jpg`, webm: `${SM}v_lv_heritage.webm`, mp4: `${SM}v_lv_heritage.mp4` },
    foods: { src: `${SM}a_lv_food.jpg`, fallback: `${SM}a_lv_heritage.jpg`, webm: `${SM}v_lv_food.webm`, mp4: `${SM}v_lv_food.mp4` },
    festivals: { src: `${SM}a_lv_festivals.jpg`, fallback: `${SM}a_lv_heritage.jpg`, webm: `${SM}v_lv_festivals.webm`, mp4: `${SM}v_lv_festivals.mp4` },
    performing_arts: { src: `${SM}a_lv_arts.jpg`, fallback: `${SM}a_lv_heritage.jpg`, webm: `${SM}v_lv_arts.webm`, mp4: `${SM}v_lv_arts.mp4` },
    travel: { src: `${SM}a_lv_travel.jpg`, fallback: `${SM}a_season_autumn.jpg`, webm: `${SM}v_lv_travel.webm`, mp4: `${SM}v_lv_travel.mp4` },
  },
  mua: {
    xuan: { src: `${SM}a_season_spring.jpg`, fallback: `${SM}a_season_autumn.jpg`, webm: `${SM}v_season_spring.webm`, mp4: `${SM}v_season_spring.mp4` },
    ha: { src: `${SM}a_season_summer.jpg`, fallback: `${SM}a_season_autumn.jpg`, webm: `${SM}v_season_summer.webm`, mp4: `${SM}v_season_summer.mp4` },
    thu: { src: `${SM}a_season_autumn.jpg`, fallback: `${SM}a_hero_light.jpg`, webm: `${SM}v_season_autumn.webm`, mp4: `${SM}v_season_autumn.mp4` },
    dong: { src: `${SM}a_season_winter.jpg`, fallback: `${SM}a_hero_dark.jpg`, webm: `${SM}v_season_winter.webm`, mp4: `${SM}v_season_winter.mp4` },
  },
  thoiKyVideo: {
    thuan_hoa: { webm: `${SM}v_tk_01.webm`, mp4: `${SM}v_tk_01.mp4` },
    chua_nguyen: { webm: `${SM}v_tk_02.webm`, mp4: `${SM}v_tk_02.mp4` },
    tay_son: { webm: `${SM}v_tk_03.webm`, mp4: `${SM}v_tk_03.mp4` },
    kinh_do_nguyen: { webm: `${SM}v_tk_04.webm`, mp4: `${SM}v_tk_04.mp4` },
    dong_tay: { webm: `${SM}v_tk_05.webm`, mp4: `${SM}v_tk_05.mp4` },
    di_san: { webm: `${SM}v_tk_06.webm`, mp4: `${SM}v_tk_06.mp4` },
  },
};
