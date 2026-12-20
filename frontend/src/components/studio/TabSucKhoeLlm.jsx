import { RotateCcw } from "lucide-react";
import LlmChartsSvg from "./LlmChartsSvg.jsx";
import {
  dinhDangGiay,
  dinhDangNgayVn,
  dinhDangPhanTram,
  dinhDangSo,
  dinhDangTiLe,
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

function deltaPct(curr, prev, lowerIsBetter = true) {
  if (typeof curr !== "number" || typeof prev !== "number" || !Number.isFinite(curr) || !Number.isFinite(prev) || prev === 0) {
    return null;
  }
  const diff = ((curr - prev) / Math.abs(prev)) * 100;
  if (Math.abs(diff) < 0.5) return null;
  const good = lowerIsBetter ? diff < 0 : diff > 0;
  const arrow = diff > 0 ? "▲" : "▼";
  return { text: `${arrow} ${Math.abs(diff).toFixed(0)}%`, cls: good ? "stu-txt-ok" : "stu-txt-err" };
}

export default function TabSucKhoeLlm({
  duLog,
  duLlm,
  duRuntime,
  days,
  dangTai,
  loi,
  onDoiNgay,
  onTaiLai,
}) {
  const tong = duLlm?.tong || null;
  const ngayLlm = Array.isArray(duLlm?.ngay) ? duLlm.ngay : [];
  const routes = Array.isArray(duLlm?.theo_route) ? duLlm.theo_route : [];
  const theoSha = Array.isArray(duLlm?.theo_git_sha) ? duLlm.theo_git_sha : [];
  const savings = duLlm?.savings || null;
  const stageAvg = duLlm?.stage_avg_ms || null;

  const serperRt = duRuntime?.serper_cache || null;
  const visionRt = duRuntime?.vision_stats || null;

  const promptSavedUsd = Number(savings?.prompt_cache_usd || 0);
  const serperSavedUsd = Number(savings?.serper_cache_usd ?? serperRt?.saved_usd ?? 0);
  const serperHits = Number(savings?.serper_cache_hits ?? serperRt?.hits ?? 0);
  const serperMisses = Number(serperRt?.misses || 0);
  const visionLocal = Number(savings?.vision_local_count ?? ((visionRt?.direct_accept || 0) + (visionRt?.direct_reject || 0)));
  const visionTotal = Number(savings?.vision_total_count ?? visionRt?.total ?? 0);
  const visionRate = savings?.vision_local_rate ?? visionRt?.local_zero_usd_rate ?? (visionTotal > 0 ? visionLocal / visionTotal : null);
  const totalSavedUsd = promptSavedUsd + serperSavedUsd;

  const inputTok = Number(savings?.input_tokens ?? tong?.input_tokens ?? 0);
  const cachedTok = Number(savings?.cached_tokens ?? tong?.cached_tokens ?? 0);
  const cacheRatePct = inputTok > 0 ? Math.min(100, (cachedTok / inputTok) * 100) : 0;
  const visionRatePct = visionRate != null ? Math.min(100, visionRate * 100) : 0;
  const serperTotal = serperHits + serperMisses;
  const serperRatePct = serperTotal > 0 ? Math.min(100, (serperHits / serperTotal) * 100) : 0;

  const avgCalls = tong && tong.luot > 0 ? (Number(tong.n_llm_calls || 0) / tong.luot).toFixed(2) : "0";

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
            <span className="stu-kpi-sub">{dinhDangSo(tong.n_llm_calls)} gọi model ({avgCalls}/lượt)</span>
          </div>
          <div className="stu-kpi">
            <span className="stu-kpi-label">Độ trễ p50 / p95</span>
            <span className="stu-kpi-val">
              {dinhDangGiay(tong.p50_ms)} / {dinhDangGiay(tong.p95_ms)} s
            </span>
            <span className="stu-kpi-sub">
              TTFT: {dinhDangGiay(tong.p50_first_text_ms)} / {dinhDangGiay(tong.p95_first_text_ms)} s
            </span>
          </div>
          <div className="stu-kpi">
            <span className="stu-kpi-label">Chi phí thực trả</span>
            <span className="stu-kpi-val">{dinhDangUsd(tong.usd)}</span>
            <span className={`stu-kpi-sub${totalSavedUsd > 0 ? " stu-txt-ok" : ""}`}>
              {totalSavedUsd > 0 ? `Tiết kiệm ước tính ${dinhDangUsd(totalSavedUsd)}` : `Trong ${duLlm.so_ngay} ngày gần nhất`}
            </span>
          </div>
          <div className="stu-kpi">
            <span className="stu-kpi-label">Prompt Cache (90%)</span>
            <span className="stu-kpi-val">{dinhDangPhanTram(tong.cached_tokens, tong.input_tokens)}</span>
            <span className="stu-kpi-sub">
              {dinhDangSo(tong.cached_tokens)} / {dinhDangSo(tong.input_tokens)} token vào
            </span>
          </div>
          <div className="stu-kpi">
            <span className="stu-kpi-label">Tỉ lệ lỗi</span>
            <span className={`stu-kpi-val${tong.loi > 0 ? " is-err" : ""}`}>
              {dinhDangPhanTram(tong.loi, tong.luot)}
            </span>
            <span className="stu-kpi-sub">{dinhDangSo(tong.loi)} lượt lỗi</span>
          </div>
          <div className="stu-kpi">
            <span className="stu-kpi-label">Có tra web</span>
            <span className="stu-kpi-val">{dinhDangSo(tong.web)}</span>
            <span className="stu-kpi-sub">{dinhDangPhanTram(tong.web, tong.luot)} tổng lượt</span>
          </div>
          <div className="stu-kpi">
            <span className="stu-kpi-label">Vision ONNX ($0)</span>
            <span className="stu-kpi-val">{visionTotal > 0 ? dinhDangTiLe(visionRate) : "–"}</span>
            <span className="stu-kpi-sub">
              {visionTotal > 0 ? `${dinhDangSo(visionLocal)}/${dinhDangSo(visionTotal)} ảnh xử lý tại chỗ` : "Mốc ĐATN: 73,4%"}
            </span>
          </div>
        </section>
      )}

      {duLlm?.state_db_bat && (ngayLlm.length > 0 || routes.length > 0 || stageAvg) && (
        <LlmChartsSvg ngayLlm={ngayLlm} routes={routes} tong={tong} stageAvg={stageAvg} />
      )}

      {(savings || serperRt || visionRt) && (
        <section className="stu-card" aria-labelledby="stu-econ-h">
          <div className="stu-card-head">
            <h2 id="stu-econ-h" className="stu-card-h">Kinh tế học &amp; Tiết kiệm (Kiến trúc lai Local ONNX + Cache)</h2>
            <p className="stu-card-meta">Đơn giá thật theo pricing.py (Prompt Cache giảm 90% · Serper $0,001/lần · ONNX $0)</p>
          </div>
          <div className="stu-econ-grid">
            <div className="stu-econ-item">
              <div className="stu-econ-top">
                <span>OpenAI Prompt Cache (giảm 90% token đệm)</span>
                <b className="stu-txt-ok">Tiết kiệm {dinhDangUsd(promptSavedUsd)}</b>
              </div>
              <div className="stu-bar-track" aria-hidden="true">
                <div className="stu-bar-fill is-ok" style={{ width: `${cacheRatePct.toFixed(1)}%` }} />
              </div>
              <p className="stu-card-meta">
                Trúng đệm {dinhDangPhanTram(cachedTok, inputTok)} ({dinhDangSo(cachedTok)} / {dinhDangSo(inputTok)} token vào)
              </p>
            </div>

            <div className="stu-econ-item">
              <div className="stu-econ-top">
                <span>Vision OOD ONNX d2_v3 ($0/ảnh)</span>
                <b className="stu-txt-ok">{visionTotal > 0 ? `${dinhDangSo(visionLocal)}/${dinhDangSo(visionTotal)} ảnh $0` : "0 lượt ảnh"}</b>
              </div>
              <div className="stu-bar-track" aria-hidden="true">
                <div className="stu-bar-fill is-vision" style={{ width: `${visionRatePct.toFixed(1)}%` }} />
              </div>
              <p className="stu-card-meta">
                Tỉ lệ tại chỗ: {visionTotal > 0 ? dinhDangTiLe(visionRate) : "chưa có mẫu phiên này"} · Mốc thực nghiệm ĐATN: 73,36% @ 95,95%
              </p>
            </div>

            <div className="stu-econ-item">
              <div className="stu-econ-top">
                <span>Serper Web Cache ($0,001/hit)</span>
                <b className="stu-txt-ok">Tiết kiệm {dinhDangUsd(serperSavedUsd)}</b>
              </div>
              <div className="stu-bar-track" aria-hidden="true">
                <div className="stu-bar-fill is-web" style={{ width: `${serperRatePct.toFixed(1)}%` }} />
              </div>
              <p className="stu-card-meta">
                {dinhDangSo(serperHits)} trúng / {dinhDangSo(serperMisses)} mới
                {serperRt ? ` · Đang giữ ${dinhDangSo(serperRt.size || 0)}/${dinhDangSo(serperRt.max_size || 500)} mục` : ""}
              </p>
            </div>
          </div>
          <p className="stu-card-meta">
            Tác vụ cục bộ $0 USD: Reranker INT8 (CPU) · Bộ giải CP-SAT lập lịch · Xuất .pptx / .docx thuần code.
          </p>
        </section>
      )}

      {theoSha.length > 0 && (
        <section className="stu-card" aria-labelledby="stu-sha-h">
          <div className="stu-card-head">
            <h2 id="stu-sha-h" className="stu-card-h">So sánh trước–sau theo phiên bản code (git_sha)</h2>
            <p className="stu-card-meta">Tối đa 5 bản gần nhất trong cửa sổ {duLlm?.so_ngay || days} ngày</p>
          </div>
          <div className="td-cuon">
            <table className="td-bang">
              <thead>
                <tr>
                  <th className="stu-left">Bản code</th>
                  <th>Khoảng ngày</th>
                  <th>Lượt</th>
                  <th>Lỗi %</th>
                  <th>p50 / p95 (s)</th>
                  <th>TTFT (s)</th>
                  <th>Cache %</th>
                  <th>$/100 lượt</th>
                  <th>Tiết kiệm đệm</th>
                </tr>
              </thead>
              <tbody>
                {theoSha.map((row, idx) => {
                  const prev = theoSha[idx + 1] || null;
                  const dP50 = prev ? deltaPct(row.p50_ms, prev.p50_ms, true) : null;
                  const currCache = row.input_tokens > 0 ? row.cached_tokens / row.input_tokens : null;
                  const prevCache = prev && prev.input_tokens > 0 ? prev.cached_tokens / prev.input_tokens : null;
                  const dCache = prev ? deltaPct(currCache, prevCache, false) : null;
                  const dUsd = prev ? deltaPct(row.usd_per_100_turns, prev.usd_per_100_turns, true) : null;
                  const errPct = row.luot > 0 ? `${((row.loi / row.luot) * 100).toFixed(1)}%` : "–";

                  return (
                    <tr key={row.git_sha || idx}>
                      <td className="stu-left td-sha">
                        <b>{row.git_sha || "–"}</b>
                        {idx === 0 && <span className="stu-badge stu-badge-xs is-ok" style={{ marginLeft: 6 }}>Mới nhất</span>}
                      </td>
                      <td>
                        {dinhDangNgayVn(row.tu_ngay)}
                        {row.den_ngay && row.den_ngay !== row.tu_ngay ? `–${dinhDangNgayVn(row.den_ngay)}` : ""}
                      </td>
                      <td><b>{dinhDangSo(row.luot)}</b></td>
                      <td className={row.loi > 0 ? "td-loi" : undefined}>{errPct}</td>
                      <td>
                        {dinhDangGiay(row.p50_ms)} / {dinhDangGiay(row.p95_ms)}
                        {dP50 && <small className={`stu-delta ${dP50.cls}`}>{dP50.text}</small>}
                      </td>
                      <td>{dinhDangGiay(row.p50_first_text_ms)}</td>
                      <td>
                        {dinhDangPhanTram(row.cached_tokens, row.input_tokens)}
                        {dCache && <small className={`stu-delta ${dCache.cls}`}>{dCache.text}</small>}
                      </td>
                      <td>
                        {dinhDangUsd(row.usd_per_100_turns)}
                        {dUsd && <small className={`stu-delta ${dUsd.cls}`}>{dUsd.text}</small>}
                      </td>
                      <td className="stu-txt-ok">{dinhDangUsd(row.saved_usd_cache_estimate)}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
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
