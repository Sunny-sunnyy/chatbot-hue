import { useEffect, useState } from "react";
import { BookOpen, CalendarRange, Camera, CloudSun, Globe, MapPin, MessageCircle, Play } from "lucide-react";
import { ANH_DAU_TRANG, ANH_SON_MAI } from "./anh.js";
import { HueTrailerModal } from "./components/HueTrailerModal.jsx";
import { HueQuaCacThoiKy } from "./HueQuaCacThoiKy.jsx";
import "./gt.css";

export function GioiThieu({ tinhNang, daCo, muc, onAskAbout = null }) {
  const anh = !!tinhNang?.anh;
  const [bannerFallback, setBannerFallback] = useState(false);
  const [trailerOpen, setTrailerOpen] = useState(false);

  useEffect(() => {
    if (!muc || !daCo) return;
    const el = document.getElementById(muc);
    let huy = false;
    document.fonts.ready.then(() => requestAnimationFrame(() => { if (!huy) el?.scrollIntoView(); }));
    return () => { huy = true; };
  }, [muc, daCo]);

  const lam = [
    [MessageCircle, "Hỏi đáp về Huế", "Tra cứu nhanh di tích, ẩm thực, lễ hội, nghệ thuật biểu diễn, vé tham quan và kinh nghiệm đi lại."],
    ...(tinhNang?.lich_trinh_bieu_mau ? [[CalendarRange, "Lên kế hoạch chuyến đi", "Gợi ý lịch trình hợp lý theo từng buổi kèm bản đồ lộ trình trực quan"
      + (tinhNang?.xuat_pptx ? " và bộ trình chiếu mang theo." : ".")]] : []),
    ...(tinhNang?.ban_do_lich ? [[MapPin, "Bản đồ Huế", "Xem vị trí điểm tham quan, quán ngon, cà phê và chỗ ở quanh Huế trên cùng một bản đồ."]] : []),
    ...(tinhNang?.tra_web ? [[Globe, "Tra cứu mở rộng", "Khi cần thông tin mới nhất ngoài cẩm nang, trợ lý tự động tìm thêm và gửi kèm đường dẫn để bạn tham khảo."]] : []),
    ...(tinhNang?.thoi_tiet ? [[CloudSun, "Thời tiết theo ngày", "Cập nhật thời tiết hôm nay ngay trên trang chủ và dự báo tới 7 ngày giúp bạn chủ động sắp xếp lịch trình."]] : []),
    ...(anh ? [[Camera, "Nhận diện qua ảnh", "Gửi một bức ảnh địa danh hoặc món ăn ở Huế để nhận ngay thông tin và gợi ý ghé thăm."]] : []),
    ...(tinhNang?.so_tay ? [[BookOpen, "Sổ tay hành trình", "Tóm gọn lịch trình bạn đã chọn thành cuốn cẩm nang nhỏ gọn gồm giờ mở cửa, giá vé và lưu ý quan trọng."]] : []),
  ];

  return (
    <>
      <section className="gt-dau" aria-labelledby="gt-h">
        <div className="gt-nen troi-cuon">
          <img
            src={bannerFallback ? ANH_DAU_TRANG.song.src : ANH_SON_MAI.bannerGioiThieu}
            alt=""
            className="anh-troi"
            decoding="async"
            onError={() => setBannerFallback(true)}
          />
        </div>
        <div className="khung gt-dau-in">
          <p className="vet vao" style={{ "--n": 0 }}><a href="#/">Trang chủ</a> / Giới thiệu</p>
          <h1 id="gt-h" className="gt-h vao" style={{ "--n": 1 }}>Về Trợ lý Huế</h1>
          <p className="gt-dan vao" style={{ "--n": 2 }}>
            Cẩm nang tra cứu văn hoá, ẩm thực và lập lịch trình cho chuyến đi Huế của bạn.
          </p>
          <div className="gt-actions vao" style={{ "--n": 3 }}>
            <button type="button" className="btn-glass btn-trailer nhan-nut" onClick={() => setTrailerOpen(true)}>
              <span className="btn-trailer-ic" aria-hidden="true">
                <Play size={12} fill="currentColor" />
              </span>
              Xem phim ngắn về Huế (20s)
            </button>
          </div>
        </div>
      </section>

      {!daCo ? <div className="gt-cho" /> : (
        <div className="khung gt-than">
          <section className="gt-khoi" aria-labelledby="gt-lam">
            <h2 id="gt-lam" className="khoi-h">Trợ lý làm được gì</h2>
            <ul className="gt-lam">
              {lam.map(([Icon, t, m], i) => (
                <li key={t} className="gt-the nang hien" style={{ "--n": i }}>
                  <span className="gt-ic"><Icon size={24} aria-hidden="true" /></span>
                  <h3>{t}</h3>
                  <p>{m}</p>
                </li>
              ))}
            </ul>
          </section>

          <HueQuaCacThoiKy onAskAbout={onAskAbout} />

          <section className="gt-khoi" aria-labelledby="gt-luu-y">
            <div className="gt-gioi-han hien">
              <h2 id="gt-luu-y" className="gt-h2">Lưu ý khi dùng</h2>
              <ul>
                <li>Giờ mở cửa, giá vé và lịch lễ hội có thể thay đổi theo thời điểm — bạn nên kiểm tra lại trước khi đi.</li>
                <li>Trợ lý chỉ tư vấn thông tin về văn hoá, du lịch Huế và chưa hỗ trợ đặt phòng hay mua vé trực tiếp.</li>
                <li>Không nhập thông tin cá nhân nhạy cảm; {anh ? "câu hỏi và ảnh" : "câu hỏi"} bạn gửi chỉ dùng để trả lời ngay trong lượt mở trang này, không lưu tài khoản hay lịch sử lâu dài.</li>
              </ul>
            </div>
          </section>
        </div>
      )}
      <HueTrailerModal open={trailerOpen} onClose={() => setTrailerOpen(false)} />
    </>
  );
}
