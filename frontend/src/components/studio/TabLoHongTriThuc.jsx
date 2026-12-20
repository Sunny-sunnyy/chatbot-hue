import { useState } from "react";
import { Download, RotateCcw } from "lucide-react";
import { dinhDangNgayDayDu, dinhDangSo, taiDeXuatMarkdown } from "./studioApi.js";

export default function TabLoHongTriThuc({ khoa, du, dangTai, loi, onTaiLai, onSoiTraceRoute }) {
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
    <div className="stu-panel">
      <div className="stu-toolbar">
        <div className="stu-toolbar-group">
          <span className="stu-badge is-ro">Chỉ-đọc · 0-PII · Không ghi kho trên máy chủ</span>
          {du?.doc_luc && <span className="stu-card-meta">Đọc lúc {du.doc_luc}</span>}
        </div>
        <div className="stu-toolbar-group">
          <button type="button" className="stu-btn-sm stu-btn-accent" onClick={xuatDeXuat} disabled={dangXuat || !khoa}>
            <Download size={14} aria-hidden="true" />
            {dangXuat ? "Đang tạo…" : "Tải DE_XUAT.md"}
          </button>
          <button type="button" className="stu-btn-sm" onClick={onTaiLai} disabled={dangTai}>
            <RotateCcw size={14} aria-hidden="true" />
            {dangTai ? "Đang tải…" : "Tải lại"}
          </button>
        </div>
      </div>

      {(loi || loiXuat) && <p role="alert" className="td-bao">{loi || loiXuat}</p>}

      {du && du.nguon_bat === false && (
        <p className="stu-note" role="status">
          Nguồn ghi nhận phản hồi (HUE_FEEDBACK_LOG_PATH) đang tắt trên máy chủ này.
        </p>
      )}

      {du && (
        <section className="stu-kpis" aria-label="Tổng quan phản hồi và báo sai">
          <div className="stu-kpi">
            <span className="stu-kpi-label">Tổng sự kiện hợp lệ</span>
            <span className="stu-kpi-val is-accent">{dinhDangSo(du.tong_su_kien)}</span>
          </div>
          <div className="stu-kpi">
            <span className="stu-kpi-label">Phản hồi tốt</span>
            <span className="stu-kpi-val">{dinhDangSo(du.phan_hoi_tot)}</span>
          </div>
          <div className="stu-kpi">
            <span className="stu-kpi-label">Phản hồi xấu</span>
            <span className={`stu-kpi-val${du.phan_hoi_xau > 0 ? " is-err" : ""}`}>
              {dinhDangSo(du.phan_hoi_xau)}
            </span>
          </div>
          <div className="stu-kpi">
            <span className="stu-kpi-label">Lượt báo sai bài</span>
            <span className={`stu-kpi-val${du.tong_bao_sai > 0 ? " is-err" : ""}`}>
              {dinhDangSo(du.tong_bao_sai)}
            </span>
          </div>
          <div className="stu-kpi">
            <span className="stu-kpi-label">Dòng hỏng đã bỏ</span>
            <span className="stu-kpi-val">{dinhDangSo(du.bo_dong_hong)}</span>
          </div>
        </section>
      )}

      <section className="stu-card" aria-labelledby="stu-gap-bai-h">
        <div className="stu-card-head">
          <h2 id="stu-gap-bai-h" className="stu-card-h">Bài viết bị báo sai nhiều nhất</h2>
          <p className="stu-card-meta">Gom từ sự kiện chat_bao_sai</p>
        </div>
        {baiBaoSai.length === 0 ? (
          <p className="stu-empty">Chưa có lượt báo sai bài nào.</p>
        ) : (
          <div className="td-cuon">
            <table className="td-bang">
              <thead>
                <tr>
                  <th className="stu-left">Mã bài</th>
                  <th className="stu-left">Tiêu đề</th>
                  <th>Số lần</th>
                  <th>Lần cuối</th>
                </tr>
              </thead>
              <tbody>
                {baiBaoSai.map(row => (
                  <tr key={row.bai_id}>
                    <td className="stu-left td-sha">{row.bai_id}</td>
                    <td className="stu-left">{row.tieu_de || "–"}</td>
                    <td><b>{dinhDangSo(row.so_lan)}</b></td>
                    <td>{dinhDangNgayDayDu(row.lan_cuoi)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <section className="stu-card" aria-labelledby="stu-gap-xau-h">
        <div className="stu-card-head">
          <h2 id="stu-gap-xau-h" className="stu-card-h">Nhóm phản hồi xấu theo nhánh &amp; kết cục</h2>
          <p className="stu-card-meta">Gom từ chat_feedback (rating = down)</p>
        </div>
        {nhomXau.length === 0 ? (
          <p className="stu-empty">Chưa có phản hồi xấu nào.</p>
        ) : (
          <div className="td-cuon">
            <table className="td-bang">
              <thead>
                <tr>
                  <th className="stu-left">Nhánh (route)</th>
                  <th className="stu-left">Kết cục</th>
                  <th>Số lần</th>
                  <th>Lần cuối</th>
                  {onSoiTraceRoute && <th>Live Trace</th>}
                </tr>
              </thead>
              <tbody>
                {nhomXau.map(row => (
                  <tr key={`${row.route}|${row.outcome}`}>
                    <td className="stu-left td-sha">{row.route}</td>
                    <td className="stu-left td-sha">{row.outcome}</td>
                    <td><b>{dinhDangSo(row.so_lan)}</b></td>
                    <td>{dinhDangNgayDayDu(row.lan_cuoi)}</td>
                    {onSoiTraceRoute && (
                      <td>
                        <button
                          type="button"
                          className="stu-btn-xs"
                          onClick={() => onSoiTraceRoute(row.route)}
                        >
                          Soi trace nhánh này →
                        </button>
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <section className="stu-card" aria-labelledby="stu-gap-lydo-h">
        <div className="stu-card-head">
          <h2 id="stu-gap-lydo-h" className="stu-card-h">Gom theo nhóm lý do</h2>
        </div>
        {lyDo.length === 0 ? (
          <p className="stu-empty">Chưa có dữ liệu lý do.</p>
        ) : (
          <div className="td-cuon">
            <table className="td-bang">
              <thead>
                <tr>
                  <th className="stu-left">Nhóm lý do</th>
                  <th>Số lần</th>
                </tr>
              </thead>
              <tbody>
                {lyDo.map(row => (
                  <tr key={row.ly_do}>
                    <td className="stu-left td-sha">{row.ly_do}</td>
                    <td><b>{dinhDangSo(row.so_lan)}</b></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        <p className="stu-card-meta">
          Tệp DE_XUAT.md được tạo trực tiếp trong bộ nhớ để tải về máy cá nhân, không ghi xuống thư mục kho trên máy chủ. Sau khi đối chiếu nguồn, cập nhật qua Git bằng ops.propose_corpus_edit → ops.approve_corpus_edit → ingestion.cap_nhat_rieng.
        </p>
      </section>
    </div>
  );
}
