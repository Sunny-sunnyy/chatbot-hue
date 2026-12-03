import { useEffect } from "react";
import { BookOpen, CalendarRange, Camera, CloudSun, FolderOpen, Globe, MapPin, MessageCircle } from "lucide-react";
import { ANH_DAU_TRANG } from "./anh.js";
import { Anh } from "./chung.jsx";
import { HueQuaCacThoiKy } from "./HueQuaCacThoiKy.jsx";
import "./gt.css";

export function GioiThieu({ tinhNang, daCo, muc, onAskAbout = null }) {
  const anh = !!tinhNang?.anh;

  useEffect(() => {
    if (!muc || !daCo) return;
    const el = document.getElementById(muc);
    let huy = false;
    document.fonts.ready.then(() => requestAnimationFrame(() => { if (!huy) el?.scrollIntoView(); }));
    return () => { huy = true; };
  }, [muc, daCo]);

  const lam = [
    [MessageCircle, "Hỏi về Huế", "Món ăn, di tích, lễ hội, nghệ thuật biểu diễn, đi lại và vé tham quan — trả lời bằng tiếng Việt, kèm nguồn."],
    ...(tinhNang?.lich_trinh_bieu_mau ? [[CalendarRange, "Lên kế hoạch", "Chọn số ngày, người đi cùng, sở thích; trợ lý xếp lịch theo buổi kèm bản đồ tương tác"
      + (tinhNang?.xuat_pptx ? " và tải về PowerPoint (.pptx)." : ".")]] : []),
    ...(tinhNang?.ban_do_lich ? [[MapPin, "Bản đồ Huế", "Khám phá các điểm tham quan, quán ăn, cà phê và chỗ ở tại Huế trên bản đồ tương tác nhiều lớp."]] : []),
    ...(tinhNang?.tra_web ? [[Globe, "Tham khảo thêm từ web", "Khi tư liệu về Huế chưa có câu trả lời, trợ lý có thể tra web và đưa đường dẫn để bạn đọc thêm."]] : []),
    ...(tinhNang?.thoi_tiet ? [[CloudSun, "Thời tiết Huế", "Thời tiết hôm nay ở trang chủ; hỏi trợ lý “mai trời thế nào” để có dự báo tới 7 ngày, kèm nguồn."]] : []),
    ...(anh ? [[Camera, "Hỏi bằng ảnh", "Gửi ảnh kèm câu hỏi; trợ lý nhận diện địa điểm hoặc món ăn ở Huế và trả lời ngay."]] : []),
    ...(tinhNang?.so_tay ? [[BookOpen, "Sổ tay cho chuyến đi", "Tổng hợp lịch trình bạn đã lập thành cuốn sổ tay gọn gàng: điểm nên xem, giờ mở cửa, giá vé và lưu ý cần nhớ, tải về file Word (.docx)."]] : []),
    ...(tinhNang?.ho_so_chu_de ? [[FolderOpen, "Hồ sơ theo chủ đề", "Đọc tóm tắt theo từng chủ đề văn hoá – du lịch Huế tổng hợp từ nhiều bài viết, kèm lưu ý an toàn, đường dẫn về bài gốc và tải về file Word (.docx)."]] : []),
  ];

  return (
    <>
      <section className="gt-dau" aria-labelledby="gt-h">
        <div className="gt-nen troi-cuon"><Anh a={ANH_DAU_TRANG.song} className="anh-troi" /></div>
        <div className="khung gt-dau-in">
          <p className="vet vao" style={{ "--n": 0 }}><a href="#/">Trang chủ</a> / Giới thiệu</p>
          <h1 id="gt-h" className="gt-h vao" style={{ "--n": 1 }}>Về Trợ lý Huế</h1>
          <p className="gt-dan vao" style={{ "--n": 2 }}>
            Người bạn đồng hành tra cẩm nang về Huế: hỏi gì cũng trả lời từ tài liệu đã biên soạn, và chỉ cho bạn nguồn tham khảo.
          </p>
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
                <li>Không nhập thông tin cá nhân nhạy cảm; {anh ? "câu hỏi và ảnh" : "câu hỏi"} bạn gửi chỉ dùng để xử lý trong phiên hiện tại, không lưu tài khoản hay lịch sử lâu dài.</li>
              </ul>
            </div>
          </section>
        </div>
      )}
    </>
  );
}
