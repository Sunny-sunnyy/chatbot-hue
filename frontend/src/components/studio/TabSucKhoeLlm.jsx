import { RotateCcw } from "lucide-react";
import {
  dinhDangGiay,
  dinhDangNgayVn,
  dinhDangPhanTram,
  dinhDangSo,
  dinhDangUsd,
} from "./studioApi.js";

const COT_LOG_CU = [
  ["tra_loi", "Trả lời từ kho"],
  ["tu_choi", "Từ chối"],
  ["ngoai_pham_vi", "Ngoài phạm vi"],
  ["web", "Có mục web"],
  ["lich", "Lịch / sửa lịch"],
  ["cache", "Trúng bản lưu"],
  ["ngat", "Người dùng ngắt"],
  ["loi", "Lỗi"],
];
const MOC_NGAY = [7, 14, 30, 90];

export default function TabSucKhoeLlm({
  duLog,
  duLlm,
  days,
  dangTai,
  loi,
  onDoiNgay,
  onTaiLai,
}) {
  const tong = duLlm?.tong || null;
  const ngayLlm = Array.isArray(duLlm?.ngay) ? duLlm.ngay : [];
  const routes = Array.isArray(duLlm?.theo_route) ? duLlm.theo_route : [];

  const maxLog = duLog && Array.isArray(duLog.ngay) && duLog.ngay.length > 0
    ? Math.max(1, ...duLog.ngay.map(n => n.luot))
    : 1;
  const tongLog = k => (duLog?.ngay || []).reduce((s, n) => s + (n[k] || 0), 0);

  return (
    <div className="stu-panel">
      <div className="stu-toolbar">
        <div className="stu-toolbar-group">
          <span className="stu-card-meta">Cửa sổ bảng llm_turns (SQLite WAL):</span>
          <div className="stu-pill-group" role="group" aria-label="Chọn số ngày thống kê LLM">
            {MOC_NGAY.map(so => (
              <button
                key={so}
                type="button"
                className="stu-pill"
                aria-pressed={days === so}
                onClick={() => onDoiNgay(so)}
                disabled={dangTai}
              >
                {so} ngày
              </button>
            ))}
          </div>
        </div>
        <button type="button" className="stu-btn-sm" onClick={onTaiLai} disabled={dangTai}>
          <RotateCcw size={14} aria-hidden="true" />
          {dangTai ? "Đang tải…" : "Tải lại LLM"}
        </button>
      </div>

      {loi && <p role="alert" className="td-bao">{loi}</p>}

      {duLlm && duLlm.state_db_bat === false && (
        <p className="stu-note" role="status">
          Máy chủ chưa bật cơ sở dữ liệu trạng thái (HUE_STATE_DB_PATH) nên bảng llm_turns chưa có dữ liệu. Bảng số liệu từ tệp log phía dưới vẫn hoạt động bình thường.
        </p>
      )}

      {duLlm && duLlm.loi_doc && (
        <p className="stu-note" role="alert">
          Không đọc được bảng llm_turns lúc này. Hãy thử tải lại sau.
        </p>
      )}

      {tong && duLlm?.state_db_bat && (
        <section className="stu-kpis" aria-label="Chỉ số tổng hợp LLM">
          <div className="stu-kpi">
            <span className="stu-kpi-label">Tổng lượt</span>
            <span className="stu-kpi-val is-accent">{dinhDangSo(tong.luot)}</span>
            <span className="stu-kpi-sub">{dinhDangSo(tong.n_llm_calls)} lần gọi model</span>
          </div>
          <div className="stu-kpi">
            <span className="stu-kpi-label">Tỉ lệ lỗi</span>
            <span className={`stu-kpi-val${tong.loi > 0 ? " is-err" : ""}`}>
              {dinhDangPhanTram(tong.loi, tong.luot)}
            </span>
            <span className="stu-kpi-sub">{dinhDangSo(tong.loi)} lượt lỗi</span>
          </div>
          <div className="stu-kpi">
            <span className="stu-kpi-label">Chi phí ước tính</span>
            <span className="stu-kpi-val">{dinhDangUsd(tong.usd)}</span>
            <span className="stu-kpi-sub">Trong {duLlm.so_ngay} ngày gần nhất</span>
          </div>
          <div className="stu-kpi">
            <span className="stu-kpi-label">Trúng bộ nhớ đệm</span>
            <span className="stu-kpi-val">{dinhDangPhanTram(tong.cached_tokens, tong.input_tokens)}</span>
            <span className="stu-kpi-sub">
              {dinhDangSo(tong.cached_tokens)} / {dinhDangSo(tong.input_tokens)} token vào
            </span>
          </div>
          <div className="stu-kpi">
            <span className="stu-kpi-label">Độ trễ p50 / p95</span>
            <span className="stu-kpi-val">
              {dinhDangGiay(tong.p50_ms)} / {dinhDangGiay(tong.p95_ms)} s
            </span>
            <span className="stu-kpi-sub">
              Chữ đầu: {dinhDangGiay(tong.p50_first_text_ms)} / {dinhDangGiay(tong.p95_first_text_ms)} s
            </span>
          </div>
          <div className="stu-kpi">
            <span className="stu-kpi-label">Có tra web</span>
            <span className="stu-kpi-val">{dinhDangSo(tong.web)}</span>
            <span className="stu-kpi-sub">{dinhDangPhanTram(tong.web, tong.luot)} tổng lượt</span>
          </div>
        </section>
      )}

      {duLlm?.state_db_bat && (
        <section className="stu-card" aria-labelledby="stu-llm-ngay-h">
          <div className="stu-card-head">
            <h2 id="stu-llm-ngay-h" className="stu-card-h">Diễn biến theo ngày (UTC)</h2>
            <p className="stu-card-meta">Đọc lúc {duLlm.doc_luc} · Không lưu nội dung hay mã lượt</p>
          </div>
          {ngayLlm.length === 0 ? (
            <p className="stu-empty">Chưa có bản ghi nào trong bảng llm_turns.</p>
          ) : (
            <div className="td-cuon">
              <table className="td-bang">
                <thead>
                  <tr>
                    <th>Ngày</th>
                    <th>Lượt</th>
                    <th>Lỗi</th>
                    <th>Tra web</th>
                    <th>Gọi model</th>
                    <th>Token vào</th>
                    <th>Token đệm</th>
                    <th>Token ra</th>
                    <th>USD</th>
                    <th>p50 (s)</th>
                    <th>p95 (s)</th>
                    <th>Bản code</th>
                  </tr>
                </thead>
                <tbody>
                  {ngayLlm.map(n => (
                    <tr key={n.ngay}>
                      <td>{dinhDangNgayVn(n.ngay)}</td>
                      <td><b>{dinhDangSo(n.luot)}</b></td>
                      <td className={n.loi > 0 ? "td-loi" : undefined}>{dinhDangSo(n.loi)}</td>
                      <td>{dinhDangSo(n.web)}</td>
                      <td>{dinhDangSo(n.n_llm_calls)}</td>
                      <td>{dinhDangSo(n.input_tokens)}</td>
                      <td>{dinhDangSo(n.cached_tokens)}</td>
                      <td>{dinhDangSo(n.output_tokens)}</td>
                      <td>{Number(n.usd || 0).toFixed(4)}</td>
                      <td>{dinhDangGiay(n.p50_ms)}</td>
                      <td>{dinhDangGiay(n.p95_ms)}</td>
                      <td className="td-sha">{n.git_sha || "–"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      )}

      {routes.length > 0 && (
        <section className="stu-card" aria-labelledby="stu-llm-route-h">
          <div className="stu-card-head">
            <h2 id="stu-llm-route-h" className="stu-card-h">Phân bố theo nhánh xử lý (route)</h2>
          </div>
          <div className="td-cuon">
            <table className="td-bang">
              <thead>
                <tr>
                  <th>Nhánh</th>
                  <th>Lượt</th>
                  <th>Lỗi</th>
                  <th>USD</th>
                  <th>p50 (s)</th>
                  <th>p95 (s)</th>
                </tr>
              </thead>
              <tbody>
                {routes.map(r => (
                  <tr key={r.route}>
                    <td className="stu-left td-sha">{r.route}</td>
                    <td><b>{dinhDangSo(r.luot)}</b></td>
                    <td className={r.loi > 0 ? "td-loi" : undefined}>{dinhDangSo(r.loi)}</td>
                    <td>{Number(r.usd || 0).toFixed(4)}</td>
                    <td>{dinhDangGiay(r.p50_ms)}</td>
                    <td>{dinhDangGiay(r.p95_ms)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}

      <section className="stu-card" aria-labelledby="stu-log-cu-h">
        <div className="stu-card-head">
          <h2 id="stu-log-cu-h" className="stu-card-h">Tổng hợp theo ngày từ log ứng dụng</h2>
          {duLog?.doc_luc && <p className="stu-card-meta">Đọc lúc {duLog.doc_luc}</p>}
        </div>
        {duLog && duLog.ngay.length === 0 && <p className="co-p">Log chưa có lượt nào.</p>}
        {duLog && duLog.ngay.length > 0 && (
          <>
            <div className="td-cuon">
              <table className="td-bang">
                <thead>
                  <tr>
                    <th>Ngày</th>
                    <th>Số lượt</th>
                    {COT_LOG_CU.map(([k, ten]) => <th key={k}>{ten}</th>)}
                    <th>USD</th>
                    <th>p50 (s)</th>
                    <th>p95 (s)</th>
                    <th>Bản code</th>
                  </tr>
                </thead>
                <tbody>
                  {duLog.ngay.map(n => (
                    <tr key={n.ngay}>
                      <td>{dinhDangNgayVn(n.ngay)}</td>
                      <td className="td-luot">
                        <span className="td-thanh" style={{ width: `${Math.round((n.luot / maxLog) * 100)}%` }} aria-hidden="true" />
                        <b>{n.luot}</b>
                      </td>
                      {COT_LOG_CU.map(([k]) => (
                        <td key={k} className={k === "loi" && n.loi > 0 ? "td-loi" : undefined}>{n[k]}</td>
                      ))}
                      <td>{n.usd.toFixed(4)}</td>
                      <td>{dinhDangGiay(n.p50_ms)}</td>
                      <td>{dinhDangGiay(n.p95_ms)}</td>
                      <td className="td-sha">{n.git_sha || "–"}</td>
                    </tr>
                  ))}
                </tbody>
                <tfoot>
                  <tr>
                    <td>Tổng</td>
                    <td><b>{tongLog("luot")}</b></td>
                    {COT_LOG_CU.map(([k]) => <td key={k}>{tongLog(k)}</td>)}
                    <td>{tongLog("usd").toFixed(4)}</td>
                    <td />
                    <td />
                    <td />
                  </tr>
                </tfoot>
              </table>
            </div>
            <p className="co-p td-chu">
              {duLog.ngay.length} ngày gần nhất có lượt hỏi (tối đa {duLog.so_ngay}), đọc từ log lúc {duLog.doc_luc}. Mỗi lượt nằm ở đúng một cột; "Từ chối" gồm cả lượt hết số lần tìm; độ trễ không tính lượt lỗi và lượt người dùng ngắt;
              "Bản code" là bản của lượt gần nhất trong ngày. Đã bỏ {duLog.bo_model_gia} dòng của bộ thử tự động{duLog.bo_dong_hong > 0 ? ` và ${duLog.bo_dong_hong} dòng hỏng` : ""}.
              Ở máy phát triển, số còn lẫn lượt thử của nhóm (nhất là cột Lỗi).
            </p>
          </>
        )}
      </section>
    </div>
  );
}
