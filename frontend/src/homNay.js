import { anhCuaBai, khoaBai } from "./anhBai.js";

// Ô "Hôm nay ở Huế" của Trang chủ (23/11/2026): mỗi ngày MỘT bài của kho, do code chọn — không model, không API mới, không ảnh mới.
// Tập chọn = bài của `/api/kham_pha` thuộc các nhóm ở `NHOM`, có ảnh mà ảnh KHÔNG mang dấu "không chắc" (`kc`), xếp theo khoá băm của mã bài (thứ tự ổn định, trông như đã xáo);
// bài của ngày = phần tử thứ (số ngày theo giờ Việt Nam) chia dư cho cỡ tập ⇒ ai mở cùng ngày cũng thấy cùng bài, hết tập thì quay vòng.
// File riêng (không nằm trong TrangChu.jsx) để phép chọn chạy được bằng Node khi kiểm, không cần dựng giao diện.
// Chỉ nhóm bài "điểm đến / di tích – di sản / đặc sản" (phiên điều phối chốt 23/11/2026): một QUÁN ăn hay quán cà phê cụ thể đứng dưới chữ "Hôm nay ở Huế"
// trông như quảng cáo (tính năng hỏi bằng ảnh cũng không nhận quán); bài vé / dịch vụ / cẩm nang không phải thứ để "ghé hôm nay".
// KHÔNG lấy bài lễ hội / chương trình biểu diễn: tên một lễ hội đứng dưới chữ "Hôm nay ở Huế" sẽ được đọc là "hôm nay có lễ hội đó" — sai về ngày.
const NHOM = new Set(["places", "heritage", "local_specialties"]);
const LECH_VN_MS = 7 * 3600 * 1000;  // giờ Việt Nam = UTC+7 quanh năm (không đổi giờ theo mùa) ⇒ mốc đổi bài là 0 giờ Việt Nam
const MOT_NGAY_MS = 24 * 3600 * 1000;

export function soNgayVN(luc = Date.now()) {
  return Math.floor((luc + LECH_VN_MS) / MOT_NGAY_MS);
}

export function baiHomNay(bai, luc = Date.now()) {
  const tap = (bai || []).filter(b => { const a = anhCuaBai(b.id); return a && !a.kc && b.tieu_de && NHOM.has(b.loai_con); })
    .map(b => [khoaBai(b.id), b]).sort((x, y) => (x[0] < y[0] ? -1 : x[0] > y[0] ? 1 : 0));
  if (!tap.length) return null;  // danh sách chưa tải / lỗi / không bài nào có ảnh chắc ⇒ Trang chủ không vẽ ô
  const b = tap[soNgayVN(luc) % tap.length][1];
  return { bai: b, anh: anhCuaBai(b.id).anh };
}

// Khối "Mùa này ở Huế" (chủ dự án chốt 08/12/2026): tự đổi theo 4 mùa thực tế của Huế (giờ VN),
// thay cho chọn bài ngẫu nhiên theo ngày trên Trang chủ.
const BON_MUA = [
  {
    id: "xuan",
    nhan: "Mùa xuân ở Huế",
    tieu_de: "Xuân chậm trên đất Cố đô",
    mo_ta: "Tiết trời se mát, sân Điện Thái Hòa rợp sắc mai vàng và những lễ hội đầu năm rộn ràng khắp các làng cổ.",
    anh: "lich/dai_noi",
    linh_vuc: "festivals",
    bai_duoi: "Đại Nội Huế.md",
  },
  {
    id: "ha",
    nhan: "Mùa hạ ở Huế",
    tieu_de: "Sắc hạ trong veo bên biển và đầm phá",
    mo_ta: "Nắng vàng trải dài trên mặt nước phá Tam Giang, biển Lăng Cô xanh ngắt và những buổi chiều mát rượi dưới tán thông đồi Thiên An.",
    anh: "lich/pha_tam_giang",
    linh_vuc: "travel",
    bai_duoi: "Phá Tam Giang.md",
  },
  {
    id: "thu",
    nhan: "Mùa thu ở Huế",
    tieu_de: "Chiều thu lắng đọng dọc sông Hương",
    mo_ta: "Nắng dịu dần trên những mái ngói cổ, lý tưởng để thong thả dạo bước qua các lăng tẩm và dừng chân ở những quán trà yên tĩnh.",
    anh: "lich/chua_thien_mu",
    linh_vuc: "heritages",
    bai_duoi: "Chùa Thiên Mụ.md",
  },
  {
    id: "dong",
    nhan: "Mùa đông ở Huế",
    tieu_de: "Huế trầm mặc trong làn mưa cuối năm",
    mo_ta: "Mưa giăng nhẹ qua tường thành rêu phong — khoảnh khắc tuyệt nhất để thưởng thức tô bún bò nóng hổi, nhâm nhi cà phê muối và lắng nghe ca Huế về đêm.",
    anh: "lich/kinh_thanh",
    linh_vuc: "foods",
    bai_duoi: "Đại Nội Huế.md",
  },
];

export function muaNayOHue(bai, luc = Date.now()) {
  const vn = new Date(luc + LECH_VN_MS);
  const thang = vn.getUTCMonth() + 1;  // 1..12 theo giờ VN
  const idx = thang <= 3 ? 0 : thang <= 6 ? 1 : thang <= 9 ? 2 : 3;
  const mua = BON_MUA[idx];
  const baiChon = (bai || []).find(b => b.id.endsWith(mua.bai_duoi)) || null;
  return { ...mua, baiId: baiChon?.id || null };
}
