import { useMemo, useState } from "react";
import { RotateCcw } from "lucide-react";
import LlmChartsSvg from "./LlmChartsSvg.jsx";
import {
  dinhDangGiay,
  dinhDangMs,
  dinhDangNgayVn,
  dinhDangPhanTram,
  dinhDangSo,
  dinhDangTiLe,
  dinhDangUsd,
  dinhDangUsdNgan,
  nhanLuuTru,
  nhanNhanh,
} from "./studioApi.js";

const MOC_NGAY = [7, 14, 30, 90];

const STAGE_ITEMS = [
  { key: "router_ms", label: "Định tuyến", color: "var(--db-bar-1)" },
  { key: "retriever_ms", label: "Tìm kho", color: "var(--db-bar-2)" },
  { key: "reranker_ms", label: "Xếp lại kết quả", color: "var(--db-ink-2)" },
  { key: "planner_ms", label: "Lập lịch", color: "var(--db-bar-2)" },
  { key: "web_search_ms", label: "Tra web", color: "var(--db-bar-1)" },
  { key: "llm_ms", label: "Sinh câu trả lời", color: "var(--db-accent)" },
  { key: "guardrail_ms", label: "Kiểm trích dẫn", color: "var(--db-bar-1)" },
];

function tongHopTuLog(ngayArr) {
  const rows = Array.isArray(ngayArr) ? ngayArr : [];
  if (rows.length === 0) return null;

  let luot = 0;
  let loi = 0;
  let ngat = 0;
  let web = 0;
  let lich = 0;
  let tuChoi = 0;
  let cache = 0;
  let usd = 0;

  let p50WeightedSum = 0;
  let p50Weight = 0;
  let p95Max = null;

  for (const r of rows) {
    const n = Number(r.luot || 0);
    const e = Number(r.loi || 0);
    const d = Number(r.ngat || 0);
    const valid = Math.max(0, n - e - d);
    luot += n;
    loi += e;
    ngat += d;
    web += Number(r.web || 0);
    lich += Number(r.lich || 0);
    tuChoi += Number(r.tu_choi || 0);
    cache += Number(r.cache || 0);
    usd += Number(r.usd || 0);

    if (typeof r.p50_ms === "number" && Number.isFinite(r.p50_ms) && valid > 0) {
      p50WeightedSum += r.p50_ms * valid;
      p50Weight += valid;
    }
    if (typeof r.p95_ms === "number" && Number.isFinite(r.p95_ms)) {
      p95Max = p95Max == null ? r.p95_ms : Math.max(p95Max, r.p95_ms);
    }
  }

  const datesSorted = rows.map(r => r.ngay).filter(Boolean).sort();
  const tuNgay = datesSorted[0] || "";
  const denNgay = datesSorted[datesSorted.length - 1] || "";

  return {
    luot,
    loi,
    ngat,
    web,
    lich,
    tuChoi,
    cache,
    usd,
    p50_ms: p50Weight > 0 ? p50WeightedSum / p50Weight : null,
    p95_max_ms: p95Max,
    soNgayCoDuLieu: rows.length,
    tuNgay,
    denNgay,
  };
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
  onXemLuotMoiNhat,
  soTrace = 0,
}) {
  const hasLog = Array.isArray(duLog?.ngay) && duLog.ngay.length > 0;
  const hasSqlite = duLlm?.state_db_bat === true;

  // Mặc định mở nguồn có nhiều dữ liệu thật hơn (thường là Nhật ký ứng dụng).
  const [sourceChoice, setSourceChoice] = useState(null);
  const activeSource = sourceChoice
    ? (sourceChoice === "sqlite" && !hasSqlite ? "log" : sourceChoice)
    : (hasLog ? "log" : hasSqlite ? "sqlite" : "log");

  const logRows = useMemo(() => (Array.isArray(duLog?.ngay) ? duLog.ngay : []), [duLog]);
  const logAgg = useMemo(() => tongHopTuLog(logRows), [logRows]);

  const sqliteTong = duLlm?.tong || null;
  const sqliteDays = useMemo(() => (Array.isArray(duLlm?.ngay) ? duLlm.ngay : []), [duLlm]);
  const routes = useMemo(() => (Array.isArray(duLlm?.theo_route) ? duLlm.theo_route : []), [duLlm]);
  const theoSha = useMemo(() => (Array.isArray(duLlm?.theo_git_sha) ? duLlm.theo_git_sha : []), [duLlm]);
  const stageAvg = duLlm?.stage_avg_ms || null;
  const savings = duLlm?.savings || null;

  const isLog = activeSource === "log";
  const storageType = duRuntime?.live_trace_ring?.storage || (hasSqlite ? "sqlite" : "ram");

  const windowLabel = isLog
    ? logAgg
      ? `${logAgg.soNgayCoDuLieu} ngày có dữ liệu (${dinhDangNgayVn(logAgg.tuNgay)} – ${dinhDangNgayVn(logAgg.denNgay)})`
      : "Nhật ký ứng dụng"
    : `${duLlm?.so_ngay || days} ngày gần nhất (SQLite WAL)`;

  // 4 ô KPI luôn lấy TỪ ĐÚNG MỘT nguồn và MỘT khung thời gian.
  const kpis = useMemo(() => {
    if (isLog) {
      if (!logAgg) {
        return [
          { label: "Tổng lượt hỏi", val: "0", sub: "Chưa có nhật ký", cls: "" },
          { label: "Tốc độ phản hồi", val: "–", sub: "Chưa có mẫu", cls: "" },
          { label: "Tổng chi phí", val: "$0,0000", sub: "Trong khung đã chọn", cls: "" },
          { label: "Tỉ lệ lỗi", val: "–", sub: "Chưa có mẫu", cls: "" },
        ];
      }
      const usdPer100 = logAgg.luot > 0 ? (logAgg.usd / logAgg.luot) * 100 : 0;
      const errRate = logAgg.luot > 0 ? ((logAgg.loi / logAgg.luot) * 100) : 0;
      return [
        {
          label: "Tổng lượt hỏi",
          val: dinhDangSo(logAgg.luot),
          sub: `${dinhDangSo(logAgg.web)} có tra web · ${dinhDangSo(logAgg.lich)} lập lịch`,
          cls: "",
        },
        {
          label: "Tốc độ phản hồi",
          val: logAgg.p50_ms != null ? `${dinhDangGiay(logAgg.p50_ms)} s` : "–",
          sub:
            logAgg.p95_max_ms != null
              ? `Trung bình p50 theo ngày · đỉnh p95 ${dinhDangGiay(logAgg.p95_max_ms)} s`
              : "Tính từ p50 từng ngày",
          cls: "",
        },
        {
          label: "Tổng chi phí",
          val: dinhDangUsdNgan(logAgg.usd),
          sub: `${dinhDangUsdNgan(usdPer100)} / 100 lượt (cùng khung ${logAgg.soNgayCoDuLieu} ngày)`,
          cls: "",
        },
        {
          label: "Tỉ lệ lỗi",
          val: dinhDangPhanTram(logAgg.loi, logAgg.luot),
          sub: `${dinhDangSo(logAgg.loi)} lỗi · ${dinhDangSo(logAgg.tuChoi)} từ chối · ${dinhDangSo(logAgg.ngat)} ngắt`,
          cls: errRate >= 5 ? "db-txt-err" : errRate > 0 ? "db-txt-warn" : "db-txt-ok",
        },
      ];
    }

    if (!sqliteTong || !hasSqlite) {
      return [
        { label: "Tổng lượt hỏi", val: "0", sub: "Bảng thống kê chưa bật", cls: "" },
        { label: "Tốc độ phản hồi", val: "–", sub: "Chưa có dữ liệu", cls: "" },
        { label: "Tổng chi phí", val: "$0,0000", sub: "Chưa có dữ liệu", cls: "" },
        { label: "Tỉ lệ lỗi", val: "–", sub: "Chưa có dữ liệu", cls: "" },
      ];
    }
    const avgCalls = sqliteTong.luot > 0 ? (Number(sqliteTong.n_llm_calls || 0) / sqliteTong.luot).toFixed(1).replace(".", ",") : "0";
    const errRate = sqliteTong.luot > 0 ? ((sqliteTong.loi / sqliteTong.luot) * 100) : 0;
    const savedUsd = Number(savings?.prompt_cache_usd || 0) + Number(savings?.serper_cache_usd || 0);
    return [
      {
        label: "Tổng lượt hỏi",
        val: dinhDangSo(sqliteTong.luot),
        sub: `${dinhDangSo(sqliteTong.n_llm_calls)} lượt gọi mô hình (${avgCalls}/lượt)`,
        cls: "",
      },
      {
        label: "Tốc độ phản hồi",
        val: sqliteTong.p50_ms != null ? `${dinhDangGiay(sqliteTong.p50_ms)} s` : "–",
        sub: `p95 ${dinhDangGiay(sqliteTong.p95_ms)} s · chữ đầu ${dinhDangGiay(sqliteTong.p50_first_text_ms)} s`,
        cls: "",
      },
      {
        label: "Tổng chi phí",
        val: dinhDangUsdNgan(sqliteTong.usd),
        sub: savedUsd > 0 ? `Tiết kiệm ước tính ${dinhDangUsd(savedUsd)}` : `Trong ${duLlm?.so_ngay || days} ngày gần nhất`,
        cls: "",
      },
      {
        label: "Tỉ lệ lỗi",
        val: dinhDangPhanTram(sqliteTong.loi, sqliteTong.luot),
        sub: `${dinhDangSo(sqliteTong.loi)} lượt lỗi / ${dinhDangSo(sqliteTong.luot)} lượt`,
        cls: errRate >= 5 ? "db-txt-err" : errRate > 0 ? "db-txt-warn" : "db-txt-ok",
      },
    ];
  }, [isLog, logAgg, sqliteTong, hasSqlite, savings, duLlm, days]);

  // Các đòn bẩy tiết kiệm CHI PHÍ khớp đúng nguồn đang chọn (ẩn dòng $0 / 0 ảnh gây nhiễu).
  const costRows = useMemo(() => {
    if (isLog) {
      if (!logAgg) return { items: [], note: "Chưa có dữ liệu nhật ký trong khung này." };
      const usdPer100 = logAgg.luot > 0 ? (logAgg.usd / logAgg.luot) * 100 : 0;
      const items = [
        {
          name: "Chi phí trung bình mỗi 100 lượt",
          desc: `Tính từ tổng ${dinhDangUsdNgan(logAgg.usd)} trên ${dinhDangSo(logAgg.luot)} lượt trong nhật ký`,
          val: dinhDangUsdNgan(usdPer100),
          tone: "",
        },
      ];
      if (logAgg.cache > 0) {
        items.push({
          name: "Lượt trúng bản lưu sẵn",
          desc: "Không tốn thêm lượt gọi mô hình sinh lại câu trả lời",
          val: `${dinhDangSo(logAgg.cache)} lượt`,
          tone: "db-txt-ok",
        });
      }
      return {
        items,
        note: hasSqlite
          ? "Chi tiết tiết kiệm từ bộ nhớ đệm token, nhận diện ảnh tại chỗ và đệm tra web nằm ở nguồn SQLite WAL."
          : "Các tác vụ chạy tại chỗ ($0): tìm kiếm ngữ nghĩa, xếp lại kết quả, lập lịch và xuất PPTX/DOCX.",
      };
    }

    const promptSavedUsd = Number(savings?.prompt_cache_usd || 0);
    const inputTok = Number(savings?.input_tokens ?? sqliteTong?.input_tokens ?? 0);
    const cachedTok = Number(savings?.cached_tokens ?? sqliteTong?.cached_tokens ?? 0);
    const serperSavedUsd = Number(savings?.serper_cache_usd || 0);
    const serperHits = Number(savings?.serper_cache_hits || 0);
    const visionLocal = Number(savings?.vision_local_count || 0);
    const visionTotal = Number(savings?.vision_total_count || 0);
    const visionRate = savings?.vision_local_rate ?? (visionTotal > 0 ? visionLocal / visionTotal : null);

    const items = [];
    const inactive = [];

    if (cachedTok > 0 || promptSavedUsd > 0) {
      items.push({
        name: "Bộ nhớ đệm ngữ cảnh (Prompt Cache)",
        desc: `Giảm 90% đơn giá cho ${dinhDangSo(cachedTok)} / ${dinhDangSo(inputTok)} token đầu vào (${dinhDangPhanTram(cachedTok, inputTok)})`,
        val: `Tiết kiệm ${dinhDangUsd(promptSavedUsd)}`,
        tone: "db-txt-ok",
      });
    } else {
      inactive.push("bộ nhớ đệm token");
    }

    if (visionTotal > 0) {
      items.push({
        name: "Nhận diện ảnh tại chỗ ($0)",
        desc: `${dinhDangSo(visionLocal)} / ${dinhDangSo(visionTotal)} ảnh xử lý trực tiếp trên máy chủ`,
        val: dinhDangTiLe(visionRate),
        tone: "db-txt-ok",
      });
    } else {
      inactive.push("ảnh tại chỗ");
    }

    if (serperHits > 0 || serperSavedUsd > 0) {
      items.push({
        name: "Bộ nhớ đệm tra web",
        desc: `${dinhDangSo(serperHits)} lượt tái sử dụng kết quả tra web ($0,001/lần)`,
        val: `Tiết kiệm ${dinhDangUsd(serperSavedUsd)}`,
        tone: "db-txt-ok",
      });
    } else {
      inactive.push("đệm tra web");
    }

    const note = inactive.length > 0
      ? `Chưa phát sinh dữ liệu trong khung ${duLlm?.so_ngay || days} ngày cho: ${inactive.join(", ")}. Các tác vụ tại chỗ ($0): tìm kiếm ngữ nghĩa, xếp lại kết quả, lập lịch và xuất PPTX/DOCX.`
      : "Các tác vụ chạy tại chỗ ($0): tìm kiếm ngữ nghĩa, xếp lại kết quả, lập lịch và xuất PPTX/DOCX.";

    return { items, note };
  }, [isLog, logAgg, hasSqlite, savings, sqliteTong, duLlm, days]);

  // Bảng so sánh phiên bản code theo đúng nguồn đang chọn.
  const versionRows = useMemo(() => {
    if (isLog) {
      return [...logRows]
        .filter(r => r.git_sha)
        .slice(0, 5)
        .map(r => ({
          key: `${r.ngay}-${r.git_sha}`,
          sha: r.git_sha,
          ngay: dinhDangNgayVn(r.ngay),
          luot: r.luot,
          loi: r.loi,
          p50: dinhDangGiay(r.p50_ms),
          p95: dinhDangGiay(r.p95_ms),
          usd: dinhDangUsdNgan(r.usd),
        }));
    }
    return theoSha.map(r => ({
      key: r.git_sha || `${r.tu_ngay}-${r.den_ngay}`,
      sha: r.git_sha || "–",
      ngay: r.den_ngay && r.den_ngay !== r.tu_ngay ? `${dinhDangNgayVn(r.tu_ngay)}–${dinhDangNgayVn(r.den_ngay)}` : dinhDangNgayVn(r.tu_ngay),
      luot: r.luot,
      loi: r.loi,
      p50: dinhDangGiay(r.p50_ms),
      p95: dinhDangGiay(r.p95_ms),
      usd: dinhDangUsdNgan(r.usd),
    }));
  }, [isLog, logRows, theoSha]);

  const stages = useMemo(() => {
    if (!stageAvg) return [];
    return STAGE_ITEMS
      .map(s => ({ ...s, ms: typeof stageAvg[s.key] === "number" && stageAvg[s.key] > 0 ? stageAvg[s.key] : 0 }))
      .filter(s => s.ms > 0);
  }, [stageAvg]);
  const totalStageMs = stages.reduce((sum, s) => sum + s.ms, 0);

  return (
    <div className="db-stack">
      <div className="db-toolbar">
        <div className="db-toolbar-group">
          <div className="db-seg" role="group" aria-label="Chọn nguồn thống kê">
            <button
              type="button"
              aria-pressed={activeSource === "log"}
              onClick={() => setSourceChoice("log")}
            >
              Nhật ký ứng dụng{logAgg ? ` (${dinhDangSo(logAgg.luot)})` : ""}
            </button>
            <button
              type="button"
              aria-pressed={activeSource === "sqlite"}
              disabled={!hasSqlite}
              onClick={() => setSourceChoice("sqlite")}
              title={!hasSqlite ? "Máy chủ chưa bật cơ sở dữ liệu SQLite WAL" : undefined}
            >
              Thống kê SQLite WAL{sqliteTong ? ` (${dinhDangSo(sqliteTong.luot)})` : ""}
            </button>
          </div>

          {!isLog && hasSqlite && (
            <div className="db-seg" role="group" aria-label="Chọn số ngày thống kê SQLite">
              {MOC_NGAY.map(so => (
                <button
                  key={so}
                  type="button"
                  aria-pressed={days === so}
                  disabled={dangTai}
                  onClick={() => onDoiNgay(so)}
                >
                  {so} ngày
                </button>
              ))}
            </div>
          )}
        </div>

        <div className="db-toolbar-group">
          {soTrace > 0 && onXemLuotMoiNhat && (
            <button type="button" className="db-btn" onClick={onXemLuotMoiNhat}>
              Xem lượt vừa hỏi →
            </button>
          )}
          <button type="button" className="db-btn" onClick={onTaiLai} disabled={dangTai}>
            <RotateCcw size={13} aria-hidden="true" />
            {dangTai ? "Đang tải…" : "Tải lại"}
          </button>
        </div>
      </div>

      <p className="db-muted" style={{ margin: 0 }}>
        Khung số liệu đồng nhất: <b style={{ color: "var(--db-ink)" }}>{windowLabel}</b>
        {isLog && duLog?.bo_model_gia > 0 ? ` · đã bỏ ${dinhDangSo(duLog.bo_model_gia)} dòng thử tự động` : ""}
        {` · nguồn lưu vết lượt hỏi: ${nhanLuuTru(storageType)}.`}
      </p>

      {loi && <p role="alert" className="db-alert">{loi}</p>}

      {duLlm?.loi_doc && !isLog && (
        <p role="alert" className="db-notice">
          Không đọc được bảng thống kê SQLite WAL lúc này. Thử tải lại sau hoặc chuyển sang Nhật ký ứng dụng.
        </p>
      )}

      {/* Dải 4 KPI phẳng đồng nhất một nguồn & một khung thời gian */}
      <section className="db-kpi-strip" aria-label="Chỉ số tổng quan">
        {kpis.map(k => (
          <div key={k.label} className="db-kpi-cell">
            <span className="db-kpi-label">{k.label}</span>
            <span className={`db-kpi-val ${k.cls}`}>{k.val}</span>
            <span className="db-kpi-sub">{k.sub}</span>
          </div>
        ))}
      </section>

      {/* 1 biểu đồ SVG gọn duy nhất */}
      <LlmChartsSvg
        ngay={isLog ? logRows : sqliteDays}
        sourceLabel={isLog ? "Nhật ký ứng dụng" : `SQLite WAL (${duLlm?.so_ngay || days} ngày)`}
      />

      {/* 2 cột phẳng: Tối ưu chi phí | So sánh phiên bản code */}
      <div className="db-two-col">
        <section className="db-panel" aria-labelledby="db-cost-h">
          <div className="db-panel-head">
            <h2 id="db-cost-h" className="db-panel-h">Hiệu quả tối ưu chi phí</h2>
            <span className="db-muted">Cùng nguồn đang chọn</span>
          </div>
          {costRows.items.length === 0 ? (
            <p className="db-empty">Chưa có khoản tiết kiệm nào phát sinh trong khung thời gian này.</p>
          ) : (
            <div className="db-flat-list">
              {costRows.items.map(item => (
                <div key={item.name} className="db-flat-row">
                  <div>
                    <div className="db-flat-name">{item.name}</div>
                    <div className="db-flat-desc">{item.desc}</div>
                  </div>
                  <div className={`db-flat-val ${item.tone}`}>{item.val}</div>
                </div>
              ))}
            </div>
          )}
          <p className="db-muted" style={{ margin: "10px 0 0", paddingTop: 10, borderTop: "1px solid var(--db-border)" }}>
            {costRows.note}
          </p>
        </section>

        <section className="db-panel" aria-labelledby="db-sha-h">
          <div className="db-panel-head">
            <h2 id="db-sha-h" className="db-panel-h">So sánh theo phiên bản code</h2>
            <span className="db-muted">{isLog ? "5 ngày gần nhất có mã phiên bản" : "Tối đa 5 bản gần nhất"}</span>
          </div>
          {versionRows.length === 0 ? (
            <p className="db-empty">Chưa có dữ liệu phiên bản code trong khung này.</p>
          ) : (
            <div className="db-table-scroll">
              <table className="db-table">
                <thead>
                  <tr>
                    <th>Phiên bản</th>
                    <th>Ngày</th>
                    <th className="r">Lượt</th>
                    <th className="r">p50 / p95</th>
                    <th className="r">USD</th>
                  </tr>
                </thead>
                <tbody>
                  {versionRows.map((row, idx) => (
                    <tr key={row.key}>
                      <td>
                        <span className="db-mono strong">{row.sha}</span>
                        {idx === 0 && <span className="db-tag" style={{ marginLeft: 6 }}>Mới nhất</span>}
                      </td>
                      <td className="db-num">{row.ngay}</td>
                      <td className="r strong">{dinhDangSo(row.luot)}</td>
                      <td className="r">{row.p50} / {row.p95} s</td>
                      <td className="r">{row.usd}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      </div>

      {/* Ngăn gấp Chi tiết kỹ thuật & bảng số liệu đầy đủ */}
      <details className="db-disclosure">
        <summary>
          <span>Chi tiết kỹ thuật: phân rã thời gian &amp; bảng số liệu từng ngày</span>
          <span className="db-muted">Bấm để mở ▾</span>
        </summary>
        <div className="db-disclosure-body">
          {totalStageMs > 0 && (
            <div>
              <h3 className="db-panel-h" style={{ marginBottom: 6 }}>
                Thời gian trung bình từng bước ({dinhDangSo(stageAvg?.sample_count || 0)} lượt trong {nhanLuuTru(storageType)})
              </h3>
              <div className="db-stage-bar" aria-hidden="true">
                {stages.map(st => (
                  <div
                    key={st.key}
                    className="db-stage-seg"
                    style={{ width: `${(st.ms / totalStageMs) * 100}%`, background: st.color }}
                    title={`${st.label}: ${dinhDangMs(st.ms)}`}
                  />
                ))}
              </div>
              <div className="db-stage-meta" style={{ marginTop: 8 }}>
                {stages.map(st => (
                  <span key={st.key}>
                    {st.label}: <b>{dinhDangMs(st.ms)}</b>
                  </span>
                ))}
              </div>
            </div>
          )}

          {!isLog && routes.length > 0 && (
            <div>
              <h3 className="db-panel-h" style={{ marginBottom: 8 }}>Phân bố theo nhánh xử lý</h3>
              <div className="db-table-scroll">
                <table className="db-table">
                  <thead>
                    <tr>
                      <th>Nhánh</th>
                      <th className="r">Lượt</th>
                      <th className="r">Lỗi</th>
                      <th className="r">p50 / p95 (s)</th>
                      <th className="r">USD</th>
                    </tr>
                  </thead>
                  <tbody>
                    {routes.map(r => (
                      <tr key={r.route}>
                        <td className="strong">{nhanNhanh(r.route)}</td>
                        <td className="r">{dinhDangSo(r.luot)}</td>
                        <td className={`r ${r.loi > 0 ? "db-txt-err" : ""}`}>{dinhDangSo(r.loi)}</td>
                        <td className="r">{dinhDangGiay(r.p50_ms)} / {dinhDangGiay(r.p95_ms)}</td>
                        <td className="r">{dinhDangUsdNgan(r.usd)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          <div>
            <h3 className="db-panel-h" style={{ marginBottom: 8 }}>
              Bảng chi tiết từng ngày ({isLog ? "Nhật ký ứng dụng" : "SQLite WAL"})
            </h3>
            {(isLog ? logRows : sqliteDays).length === 0 ? (
              <p className="db-empty">Chưa có bản ghi nào.</p>
            ) : isLog ? (
              <div className="db-table-scroll">
                <table className="db-table">
                  <thead>
                    <tr>
                      <th>Ngày</th>
                      <th className="r">Tổng</th>
                      <th className="r">Từ kho</th>
                      <th className="r">Tra web</th>
                      <th className="r">Lịch</th>
                      <th className="r">Từ chối</th>
                      <th className="r">Lỗi</th>
                      <th className="r">p50 (s)</th>
                      <th className="r">p95 (s)</th>
                      <th className="r">USD</th>
                    </tr>
                  </thead>
                  <tbody>
                    {logRows.map(n => (
                      <tr key={n.ngay}>
                        <td className="strong db-num">{dinhDangNgayVn(n.ngay)}</td>
                        <td className="r strong">{dinhDangSo(n.luot)}</td>
                        <td className="r">{dinhDangSo(n.tra_loi)}</td>
                        <td className="r">{dinhDangSo(n.web)}</td>
                        <td className="r">{dinhDangSo(n.lich)}</td>
                        <td className="r">{dinhDangSo(n.tu_choi)}</td>
                        <td className={`r ${n.loi > 0 ? "db-txt-err" : ""}`}>{dinhDangSo(n.loi)}</td>
                        <td className="r">{dinhDangGiay(n.p50_ms)}</td>
                        <td className="r">{dinhDangGiay(n.p95_ms)}</td>
                        <td className="r">{dinhDangUsd(n.usd)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <div className="db-table-scroll">
                <table className="db-table">
                  <thead>
                    <tr>
                      <th>Ngày</th>
                      <th className="r">Lượt</th>
                      <th className="r">Lỗi</th>
                      <th className="r">Tra web</th>
                      <th className="r">Token vào</th>
                      <th className="r">Token đệm</th>
                      <th className="r">Token ra</th>
                      <th className="r">p50 / p95 (s)</th>
                      <th className="r">USD</th>
                    </tr>
                  </thead>
                  <tbody>
                    {sqliteDays.map(n => (
                      <tr key={n.ngay}>
                        <td className="strong db-num">{dinhDangNgayVn(n.ngay)}</td>
                        <td className="r strong">{dinhDangSo(n.luot)}</td>
                        <td className={`r ${n.loi > 0 ? "db-txt-err" : ""}`}>{dinhDangSo(n.loi)}</td>
                        <td className="r">{dinhDangSo(n.web)}</td>
                        <td className="r">{dinhDangSo(n.input_tokens)}</td>
                        <td className="r">{dinhDangSo(n.cached_tokens)}</td>
                        <td className="r">{dinhDangSo(n.output_tokens)}</td>
                        <td className="r">{dinhDangGiay(n.p50_ms)} / {dinhDangGiay(n.p95_ms)}</td>
                        <td className="r">{dinhDangUsd(n.usd)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>
      </details>
    </div>
  );
}
