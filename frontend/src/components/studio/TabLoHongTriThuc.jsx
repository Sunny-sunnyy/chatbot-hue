import { useState } from "react";
import { Download, RotateCcw } from "lucide-react";
import { dinhDangNgayDayDu, dinhDangSo, nhanNhanh, taiDeXuatMarkdown } from "./studioApi.js";

export default function TabLoHongTriThuc({ khoa, coQuyen, du, dangTai, loi, onTaiLai, onSoiTraceRoute }) {
  const [dangXuat, setDangXuat] = useState(false);
  const [loiXuat, setLoiXuat] = useState("");

  async function xuatDeXuat() {
    setDangXuat(true);
    setLoiXuat("");
    try {
      await taiDeXuatMarkdown(khoa);
    } catch (err) {
      setLoiXuat(err?.message || "Chưa tải được tệp DE_XUAT.md.");
    } finally {
      setDangXuat(false);
    }
  }

  const baiBaoSai = Array.isArray(du?.bai_bao_sai) ? du.bai_bao_sai : [];
  const nhomXau = Array.isArray(du?.nhom_phan_hoi_xau) ? du.nhom_phan_hoi_xau : [];
  const lyDo = Array.isArray(du?.theo_ly_do) ? du.theo_ly_do : [];

  return (
    <div className="db-stack">
      <div className="db-toolbar">
        <span className="db-muted">
          Chỉ-đọc · không tự ghi vào kho bài trên máy chủ
          {du?.doc_luc ? ` · đọc lúc ${du.doc_luc}` : ""}
        </span>
        <div className="db-toolbar-group">
          <button
            type="button"
            className="db-btn db-btn-primary"
            onClick={xuatDeXuat}
            disabled={dangXuat || !coQuyen}
          >
            <Download size={13} aria-hidden="true" />
            {dangXuat ? "Đang tạo…" : "Tải DE_XUAT.md"}
          </button>
          <button type="button" className="db-btn" onClick={onTaiLai} disabled={dangTai}>
            <RotateCcw size={13} aria-hidden="true" />
            {dangTai ? "Đang tải…" : "Tải lại"}
          </button>
        </div>
      </div>

      {(loi || loiXuat) && <p role="alert" className="db-alert">{loi || loiXuat}</p>}

      {du && du.nguon_bat === false && (
        <p className="db-notice" role="status">
          Nguồn ghi nhận góp ý đang tắt trên máy chủ này.
        </p>
      )}

      {du && (
        <section className="db-kpi-strip" aria-label="Tổng quan góp ý và báo sai">
          <div className="db-kpi-cell">
            <span className="db-kpi-label">Tổng góp ý hợp lệ</span>
            <span className="db-kpi-val">{dinhDangSo(du.tong_su_kien)}</span>
            <span className="db-kpi-sub">{dinhDangSo(du.bo_dong_hong)} dòng lỗi bị bỏ</span>
          </div>
          <div className="db-kpi-cell">
            <span className="db-kpi-label">Đánh giá hài lòng</span>
            <span className="db-kpi-val db-txt-ok">{dinhDangSo(du.phan_hoi_tot)}</span>
            <span className="db-kpi-sub">Phản hồi tích cực</span>
          </div>
          <div className="db-kpi-cell">
            <span className="db-kpi-label">Chưa hài lòng</span>
            <span className={`db-kpi-val${du.phan_hoi_xau > 0 ? " db-txt-err" : ""}`}>
              {dinhDangSo(du.phan_hoi_xau)}
            </span>
            <span className="db-kpi-sub">{nhomXau.length} nhóm nhánh</span>
          </div>
          <div className="db-kpi-cell">
            <span className="db-kpi-label">Báo sai bài viết</span>
            <span className={`db-kpi-val${du.tong_bao_sai > 0 ? " db-txt-warn" : ""}`}>
              {dinhDangSo(du.tong_bao_sai)}
            </span>
            <span className="db-kpi-sub">{baiBaoSai.length} bài cần rà lại</span>
          </div>
        </section>
      )}

      <div className="db-two-col is-even">
        <section className="db-panel" aria-labelledby="db-gap-bai-h">
          <div className="db-panel-head">
            <h2 id="db-gap-bai-h" className="db-panel-h">Bài viết được báo cần rà lại</h2>
            <span className="db-muted">Từ nút báo sai</span>
          </div>
          {baiBaoSai.length === 0 ? (
            <p className="db-empty">Chưa có lượt báo sai bài nào.</p>
          ) : (
            <div className="db-table-scroll">
              <table className="db-table">
                <thead>
                  <tr>
                    <th>Bài viết</th>
                    <th className="r">Lần</th>
                    <th className="r">Gần nhất</th>
                  </tr>
                </thead>
                <tbody>
                  {baiBaoSai.map(row => (
                    <tr key={row.bai_id}>
                      <td className="db-path-cell">
                        <div className="strong">{row.tieu_de || "Chưa rõ tiêu đề"}</div>
                        <div className="db-mono db-muted">{row.bai_id}</div>
                      </td>
                      <td className="r strong">{dinhDangSo(row.so_lan)}</td>
                      <td className="r">{dinhDangNgayDayDu(row.lan_cuoi)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>

        <section className="db-panel" aria-labelledby="db-gap-xau-h">
          <div className="db-panel-head">
            <h2 id="db-gap-xau-h" className="db-panel-h">Nhánh có phản hồi chưa hài lòng</h2>
            <span className="db-muted">Gom theo nhánh</span>
          </div>
          {nhomXau.length === 0 ? (
            <p className="db-empty">Chưa có phản hồi chưa hài lòng nào.</p>
          ) : (
            <div className="db-table-scroll">
              <table className="db-table">
                <thead>
                  <tr>
                    <th>Nhánh</th>
                    <th className="r">Lần</th>
                    <th className="r">Thao tác</th>
                  </tr>
                </thead>
                <tbody>
                  {nhomXau.map(row => (
                    <tr key={`${row.route}|${row.outcome}`}>
                      <td className="db-path-cell">
                        <div className="strong">{nhanNhanh(row.route)}</div>
                        <div className="db-muted db-num">{dinhDangNgayDayDu(row.lan_cuoi)}</div>
                      </td>
                      <td className="r strong">{dinhDangSo(row.so_lan)}</td>
                      <td className="r">
                        {onSoiTraceRoute && (
                          <button
                            type="button"
                            className="db-btn db-btn-xs"
                            onClick={() => onSoiTraceRoute(row.route)}
                          >
                            Xem lịch sử →
                          </button>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      </div>

      {lyDo.length > 0 && (
        <section className="db-panel" aria-labelledby="db-gap-lydo-h">
          <div className="db-panel-head">
            <h2 id="db-gap-lydo-h" className="db-panel-h">Nhóm lý do góp ý</h2>
          </div>
          <div className="db-table-scroll">
            <table className="db-table">
              <thead>
                <tr>
                  <th>Lý do</th>
                  <th className="r">Số lần</th>
                </tr>
              </thead>
              <tbody>
                {lyDo.map(row => (
                  <tr key={row.ly_do}>
                    <td className="db-path-cell strong">{row.ly_do}</td>
                    <td className="r strong">{dinhDangSo(row.so_lan)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}
    </div>
  );
}
