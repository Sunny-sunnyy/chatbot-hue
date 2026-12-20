import { Cpu, Database, RotateCcw, ShieldAlert, ShieldCheck, ShieldHalf } from "lucide-react";
import { dinhDangSo, dinhDangTiLe } from "./studioApi.js";

function cbClass(state) {
  const s = String(state || "").toUpperCase();
  if (s === "OPEN") return "is-err";
  if (s === "HALF-OPEN" || s === "HALF_OPEN") return "is-warn";
  return "is-ok";
}

function CbIcon({ state }) {
  const s = String(state || "").toUpperCase();
  if (s === "OPEN") return <ShieldAlert size={14} aria-hidden="true" />;
  if (s === "HALF-OPEN" || s === "HALF_OPEN") return <ShieldHalf size={14} aria-hidden="true" />;
  return <ShieldCheck size={14} aria-hidden="true" />;
}

function formatRam(rssMb, totalMb) {
  if (typeof rssMb !== "number" || !Number.isFinite(rssMb)) return "–";
  const rssText = rssMb >= 1024 ? `${(rssMb / 1024).toFixed(2)} GB` : `${Math.round(rssMb)} MB`;
  if (typeof totalMb === "number" && Number.isFinite(totalMb) && totalMb > 0) {
    return `${rssText} / ${(totalMb / 1024).toFixed(1)} GB`;
  }
  return rssText;
}

function formatUptime(sec) {
  if (typeof sec !== "number" || !Number.isFinite(sec) || sec < 0) return "";
  if (sec < 60) return `${Math.round(sec)}s`;
  if (sec < 3600) return `${Math.floor(sec / 60)}p`;
  const h = Math.floor(sec / 3600);
  const m = Math.floor((sec % 3600) / 60);
  return `${h}g ${m}p`;
}

export default function RuntimeStrip({ du, dangTai, loi, onTaiLai }) {
  if (loi && !du) {
    return (
      <section className="stu-runtime stu-runtime-err" aria-label="Trạng thái hạ tầng">
        <span className="stu-runtime-msg">Chưa đọc được trạng thái hạ tầng ({loi}).</span>
        <button type="button" className="stu-btn-sm" onClick={onTaiLai} disabled={dangTai}>
          <RotateCcw size={13} aria-hidden="true" />
          Thử lại
        </button>
      </section>
    );
  }
  if (!du) return null;

  const cb = du.circuit_breaker || {};
  const onnx = du.onnx || {};
  const serper = du.serper_cache || {};
  const wal = du.sqlite_wal || {};
  const budget = du.error_budget_24h || {};
  const rl = du.rate_limit || {};
  const ring = du.live_trace_ring || {};
  const limitPerMin = rl.limit_per_minute ?? du.limit_per_minute;
  const blockedMin = rl.blocked_429_minute ?? du.rate_limit_429_minute ?? 0;
  const blockedDay = rl.blocked_429_today ?? du.rate_limit_429_today ?? 0;
  const cbState = String(cb.state || "CLOSED").toUpperCase();
  const cbCls = cbClass(cbState);
  const sloPct = typeof budget.slo_target === "number" ? `${(budget.slo_target * 100).toFixed(0)}%` : "2%";
  const errRateText = budget.error_rate != null ? dinhDangTiLe(budget.error_rate) : "0,0%";

  return (
    <section className="stu-runtime" aria-label="Dải trạng thái hạ tầng trực tiếp">
      <div className="stu-runtime-row">
        <span className={`stu-chip ${cbCls}`} title="Mạch bảo vệ chuyển đổi dự phòng LLM (A5)">
          <CbIcon state={cbState} />
          <b>CB A5: {cbState}</b>
          <span className="stu-chip-sub">
            {cb.primary_model || "gpt-6-luna"}
            {cb.fallback_configured ? ` → ${cb.fallback_model || "OpenRouter"} (${dinhDangSo(cb.fallback_calls || 0)})` : ""}
            {cb.enabled === false ? " · tắt" : ""}
          </span>
        </span>

        <span className={`stu-chip ${onnx.e5?.ready ? "is-ok" : "is-muted"}`}>
          <Cpu size={13} aria-hidden="true" />
          e5-small {onnx.e5?.ready ? "✓" : "○"}
        </span>

        <span
          className={`stu-chip ${onnx.reranker?.ready ? "is-ok" : onnx.reranker?.enabled ? "is-warn" : "is-muted"}`}
          title={`mode=${onnx.reranker?.mode || "off"}, pool=${onnx.reranker?.pool ?? "–"}`}
        >
          Rerank INT8 {onnx.reranker?.ready ? `P=${onnx.reranker?.pool ?? 12} ✓` : (onnx.reranker?.enabled ? "chờ nạp" : "tắt")}
        </span>

        <span
          className={`stu-chip ${onnx.vision_ood?.ready ? "is-ok" : onnx.vision_ood?.enabled ? "is-warn" : "is-muted"}`}
          title={`alpha=${onnx.vision_ood?.alpha || "–"}`}
        >
          Vision OOD {onnx.vision_ood?.ready ? "d2_v3 ✓" : (onnx.vision_ood?.enabled ? "chờ nạp" : "tắt")}
        </span>

        <span className={`stu-chip ${String(du.planner_engine || "").includes("cpsat") ? "is-ok" : "is-muted"}`}>
          Planner: {du.planner_engine || "greedy_v2"}
        </span>

        <span className={`stu-chip ${serper.enabled ? "is-ok" : "is-muted"}`}>
          Serper Cache: {dinhDangSo(serper.size || 0)}/{dinhDangSo(serper.max_size || 500)}
          {serper.hits > 0 ? ` (${dinhDangSo(serper.hits)} hit)` : ""}
        </span>

        {limitPerMin != null && (
          <span
            className={`stu-chip ${limitPerMin <= 0 ? "is-muted" : blockedMin > 0 ? "is-warn" : "is-ok"}`}
            title="Giới hạn tốc độ theo phút trên từng IP (HUE_LUOT_MOI_PHUT)"
          >
            {limitPerMin > 0 ? `Giới hạn: ${dinhDangSo(limitPerMin)} câu/phút` : "Không giới hạn/phút"}
          </span>
        )}
      </div>

      <div className="stu-runtime-row stu-runtime-row-sub">
        <div className="stu-runtime-metrics">
          <span>RAM: <b>{formatRam(du.ram_rss_mb, du.ram_total_mb)}</b></span>
          <span className="stu-dot" aria-hidden="true">·</span>
          <span>
            <Database size={12} className="stu-ic-inline" aria-hidden="true" />
            SQLite WAL: <b>{wal.enabled ? (wal.journal_mode || "wal").toUpperCase() : "tắt"}</b>
            {wal.async_writes ? " (async)" : ""}
          </span>
          <span className="stu-dot" aria-hidden="true">·</span>
          <span>
            429 phút / ngày:{" "}
            <b className={blockedMin > 0 || blockedDay > 0 ? "stu-txt-err" : ""}>
              {dinhDangSo(blockedMin)} / {dinhDangSo(blockedDay)}
            </b>
          </span>
          <span className="stu-dot" aria-hidden="true">·</span>
          <span>
            Error Budget 24h:{" "}
            <b className={budget.within_budget === false ? "stu-txt-err" : "stu-txt-ok"}>
              {errRateText} / {sloPct}
            </b>
            {typeof budget.total_turns === "number" ? ` (${dinhDangSo(budget.error_turns || 0)}/${dinhDangSo(budget.total_turns)})` : ""}
          </span>
          {ring.storage && (
            <>
              <span className="stu-dot" aria-hidden="true">·</span>
              <span>Trace: <b>{String(ring.storage).toUpperCase()}</b> ({dinhDangSo(ring.count || 0)}/{dinhDangSo(ring.capacity || 500)})</span>
            </>
          )}
          {du.git_sha && (
            <>
              <span className="stu-dot" aria-hidden="true">·</span>
              <span className="td-sha">sha {du.git_sha}</span>
            </>
          )}
          {du.uptime_s != null && (
            <>
              <span className="stu-dot" aria-hidden="true">·</span>
              <span>up {formatUptime(du.uptime_s)}</span>
            </>
          )}
        </div>

        <button type="button" className="stu-btn-xs" onClick={onTaiLai} disabled={dangTai} title="Làm mới trạng thái hạ tầng">
          <RotateCcw size={12} aria-hidden="true" />
          {dangTai ? "Đang đọc…" : (du.doc_luc ? `Lúc ${du.doc_luc.slice(0, 5)}` : "Làm mới")}
        </button>
      </div>
    </section>
  );
}
