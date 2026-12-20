import { useEffect, useMemo, useState } from "react";
import { ChevronDown, Download, RotateCcw, ThumbsDown, ThumbsUp, Trash2, Users, X } from "lucide-react";
import {
  dinhDangGioVn,
  dinhDangMs,
  dinhDangPhanTram,
  dinhDangSo,
  dinhDangUsd,
  goiStudioJson,
  taiJsonTep,
} from "./studioApi.js";

const SPAN_META = {
  VISION_OOD: { label: "Vision OOD", color: "var(--stu-sp-vision)" },
  ROUTER: { label: "Router", color: "var(--stu-sp-router)" },
  RETRIEVER: { label: "Retriever", color: "var(--stu-sp-retriever)" },
  RERANKER: { label: "Reranker", color: "var(--stu-sp-reranker)" },
  PLANNER: { label: "Planner", color: "var(--stu-sp-planner)" },
  WEB_SEARCH: { label: "Web Search", color: "var(--stu-sp-web)" },
  LLM: { label: "LLM", color: "var(--stu-sp-llm)" },
  GUARDRAIL: { label: "Guardrail", color: "var(--stu-sp-guardrail)" },
};

const SLOW_THRESHOLD_MS = 8000;

const ERROR_OUTCOMES = new Set([
  "error",
  "failed",
  "timeout",
  "generation_failed",
  "stream_error_after_text",
  "retracted",
  "loi_model",
  "internal_error",
  "generator_unavailable",
  "qua_tai",
]);

const REFUSAL_OUTCOMES = new Set([
  "refusal",
  "refusal_no_sources",
  "max_turns",
  "out_of_scope",
  "insufficient",
  "tu_choi",
  "ngoai_pham_vi",
  "khong_nhan_ra",
]);

const DISCONNECT_OUTCOMES = new Set(["client_disconnect", "client_disconnected", "cancelled", "stopped"]);

function normOutcome(t) {
  return String(t?.outcome || "").toLowerCase();
}

function isErrorTrace(t) {
  if (!t) return false;
  if (typeof t.status_code === "number" && t.status_code >= 400) return true;
  const o = normOutcome(t);
  return ERROR_OUTCOMES.has(o) || o.startsWith("loi_");
}

function isRefusalTrace(t) {
  if (!t) return false;
  const o = normOutcome(t);
  return REFUSAL_OUTCOMES.has(o) || o.startsWith("tu_choi_");
}

function isDisconnectTrace(t) {
  if (!t) return false;
  return DISCONNECT_OUTCOMES.has(normOutcome(t));
}

function isSuccessTrace(t) {
  if (!t) return false;
  return !isErrorTrace(t) && !isRefusalTrace(t) && !isDisconnectTrace(t);
}

function effectiveSessionId(t) {
  if (!t) return "";
  if (t.session_id) return t.session_id;
  return t.client_ip ? `ip:${t.client_ip}` : "";
}

function hasTool(trace, name) {
  if (!Array.isArray(trace?.tools_used)) return false;
  return trace.tools_used.some(item => (typeof item === "string" ? item === name : item?.name === name));
}

function outcomeBadge(t) {
  if (t.failover_used) return { text: "FALLBACK", cls: "is-warn" };
  if (isErrorTrace(t)) return { text: "LỖI", cls: "is-revoked" };
  if (isDisconnectTrace(t)) return { text: "NGẮT", cls: "is-warn" };
  if (isRefusalTrace(t)) return { text: "TỪ CHỐI", cls: "is-warn" };
  if (t.kind === "anh" && Number(t.usd || 0) === 0) return { text: "ONNX $0", cls: "is-ok" };
  if (t.web || hasTool(t, "tra_web")) return { text: "WEB", cls: "is-ro" };
  return { text: "OK", cls: "is-ok" };
}

function formatScore(val) {
  if (typeof val !== "number" || !Number.isFinite(val)) return "–";
  return val.toFixed(4);
}

function formatAttrVal(val) {
  if (val === null || val === undefined) return "–";
  if (typeof val === "boolean") return val ? "có" : "không";
  if (typeof val === "number") return Number.isInteger(val) ? val.toLocaleString("vi-VN") : String(Number(val.toFixed(4)));
  if (typeof val === "string") return val;
  if (Array.isArray(val)) {
    if (val.length === 0) return "[]";
    if (val.every(v => typeof v === "string" || typeof v === "number")) return val.join(", ");
    return JSON.stringify(val);
  }
  return JSON.stringify(val);
}

function shortId(id, len = 10) {
  if (typeof id !== "string" || !id) return "–";
  return id.length > len ? `${id.slice(0, len)}…` : id;
}

function WaterfallSvg({ trace, selectedSpanId, onSelectSpan }) {
  const spans = Array.isArray(trace?.spans) ? trace.spans : [];
  if (spans.length === 0) {
    return <p className="stu-empty">Lượt này chưa ghi nhận span chi tiết.</p>;
  }

  const maxSpanEnd = Math.max(
    1,
    Number(trace.total_ms || 0),
    ...spans.map(s => Number(s.start_ms || 0) + Number(s.duration_ms || 0)),
  );
  const hasTtft = typeof trace.first_text_ms === "number" && trace.first_text_ms > 0 && trace.first_text_ms <= maxSpanEnd * 1.05;
  const labelW = 196;
  const trackW = 360;
  const rightPad = 56;
  const totalW = labelW + trackW + rightPad;
  const rowH = 30;
  const headerH = 40;
  const totalH = headerH + spans.length * rowH + 8;

  const xOfMs = ms => labelW + (Math.max(0, Math.min(ms, maxSpanEnd)) / maxSpanEnd) * trackW;
  const ttftX = hasTtft ? xOfMs(trace.first_text_ms) : null;

  return (
    <div className="stu-wf-wrap">
      <svg
        className="stu-wf-svg"
        viewBox={`0 0 ${totalW} ${totalH}`}
        role="img"
        aria-label={`Biểu đồ thác nước ${spans.length} chặng cho lượt ${trace.turn_id}`}
      >
        {[0, 0.25, 0.5, 0.75, 1].map(t => {
          const x = labelW + t * trackW;
          return (
            <g key={t}>
              <line x1={x} y1={headerH - 4} x2={x} y2={totalH - 4} className="stu-svg-grid" />
              <text x={x} y={12} textAnchor={t === 0 ? "start" : t === 1 ? "end" : "middle"} className="stu-svg-axis">
                {dinhDangMs(maxSpanEnd * t)}
              </text>
            </g>
          );
        })}

        {spans.map((sp, idx) => {
          const meta = SPAN_META[sp.kind] || { label: sp.kind || "SPAN", color: "var(--accent)" };
          const y = headerH + idx * rowH;
          const startMs = Number(sp.start_ms || 0);
          const durMs = Math.max(0, Number(sp.duration_ms || 0));
          const x = xOfMs(startMs);
          const barW = Math.max(4, (durMs / maxSpanEnd) * trackW);
          const selected = sp.id === selectedSpanId;
          const indent = sp.parent_id ? 12 : 0;
          const isErr = String(sp.status || "").toLowerCase() === "error";
          const shortName = String(sp.name || meta.label).slice(0, 22);

          return (
            <g
              key={sp.id || idx}
              className={`stu-wf-row${selected ? " is-selected" : ""}`}
              role="button"
              tabIndex={0}
              aria-label={`Xem chi tiết chặng ${meta.label} ${sp.name || ""} (${dinhDangMs(durMs)})`}
              onClick={() => onSelectSpan(sp.id)}
              onKeyDown={e => {
                if (e.key === "Enter" || e.key === " ") {
                  e.preventDefault();
                  onSelectSpan(sp.id);
                }
              }}
            >
              <rect x="0" y={y} width={totalW} height={rowH - 2} rx="4" className="stu-wf-bg" />
              <rect x={4 + indent} y={y + 7} width="6" height="14" rx="2" fill={meta.color} />
              <text x={15 + indent} y={y + 18} className="stu-wf-label">
                {indent > 0 ? "└ " : ""}
                {shortName}
              </text>
              <rect
                x={x}
                y={y + 6}
                width={Math.min(barW, Math.max(4, labelW + trackW - x))}
                height="16"
                rx="3"
                fill={isErr ? "var(--error)" : meta.color}
                opacity={selected ? 1 : 0.88}
              />
              <text x={Math.min(labelW + trackW + 4, x + barW + 5)} y={y + 18} className="stu-wf-dur">
                {dinhDangMs(durMs)}
              </text>
            </g>
          );
        })}

        {ttftX != null && (
          <g className="stu-wf-ttft">
            <line
              x1={ttftX}
              y1={headerH - 4}
              x2={ttftX}
              y2={totalH - 2}
              stroke="var(--accent)"
              strokeWidth="1.6"
              strokeDasharray="4 3"
            />
            <rect x={Math.min(totalW - 78, Math.max(labelW, ttftX - 36))} y="18" width="76" height="16" rx="4" fill="var(--accent)" />
            <text
              x={Math.min(totalW - 40, Math.max(labelW + 38, ttftX + 2))}
              y="29"
              textAnchor="middle"
              className="stu-wf-ttft-txt"
            >
              TTFT {dinhDangMs(trace.first_text_ms)}
            </text>
          </g>
        )}
      </svg>
    </div>
  );
}

export default function TabLiveTrace({
  khoa,
  du,
  duSessions,
  dangTai,
  loi,
  initialRoute = "",
  onClearInitialRoute,
  onTaiLai,
  onCleared,
}) {
  const [kindFilter, setKindFilter] = useState("all");
  const [routeFilter, setRouteFilter] = useState(initialRoute || "all");
  const [outcomeFilter, setOutcomeFilter] = useState("all");
  const [modelFilter, setModelFilter] = useState("all");
  const [sessionFilter, setSessionFilter] = useState("all");
  const [ipFilter, setIpFilter] = useState("all");
  const [onlySlowOrErr, setOnlySlowOrErr] = useState(false);
  const [autoRefresh, setAutoRefresh] = useState(false);
  const [showSessions, setShowSessions] = useState(false);
  const [selectedTurnId, setSelectedTurnId] = useState(null);
  const [selectedSpanId, setSelectedSpanId] = useState(null);
  const [clearing, setClearing] = useState(false);
  const [notice, setNotice] = useState("");

  useEffect(() => {
    if (initialRoute) setRouteFilter(initialRoute);
  }, [initialRoute]);

  useEffect(() => {
    if (!autoRefresh) return undefined;
    const id = window.setInterval(() => {
      onTaiLai();
    }, 5000);
    return () => window.clearInterval(id);
  }, [autoRefresh, onTaiLai]);

  const traces = Array.isArray(du?.traces) ? du.traces : [];
  const sessions = Array.isArray(duSessions?.sessions) ? duSessions.sessions : [];

  const routeOptions = useMemo(() => {
    const set = new Set();
    if (initialRoute) set.add(initialRoute);
    for (const t of traces) if (t.route) set.add(t.route);
    return [...set].sort();
  }, [traces, initialRoute]);

  const modelOptions = useMemo(() => {
    const set = new Set();
    for (const t of traces) if (t.model) set.add(t.model);
    return [...set].sort();
  }, [traces]);

  const sessionOptions = useMemo(() => {
    const set = new Set();
    for (const s of sessions) if (s.session_id) set.add(s.session_id);
    for (const t of traces) {
      const sid = effectiveSessionId(t);
      if (sid) set.add(sid);
    }
    return [...set];
  }, [sessions, traces]);

  const ipOptions = useMemo(() => {
    const set = new Set();
    for (const s of sessions) if (s.client_ip) set.add(s.client_ip);
    for (const t of traces) if (t.client_ip) set.add(t.client_ip);
    return [...set].sort();
  }, [sessions, traces]);

  const filtered = useMemo(() => {
    return traces.filter(t => {
      if (kindFilter !== "all" && t.kind !== kindFilter) return false;
      if (routeFilter !== "all" && t.route !== routeFilter) return false;
      if (outcomeFilter === "success" && !isSuccessTrace(t)) return false;
      if (outcomeFilter === "refusal" && !isRefusalTrace(t)) return false;
      if (outcomeFilter === "error" && !isErrorTrace(t)) return false;
      if (modelFilter === "__failover__" && !t.failover_used) return false;
      if (modelFilter !== "all" && modelFilter !== "__failover__" && t.model !== modelFilter) return false;
      if (sessionFilter !== "all") {
        if (sessionFilter.startsWith("ip:")) {
          if (t.session_id || `ip:${t.client_ip || ""}` !== sessionFilter) return false;
        } else if (t.session_id !== sessionFilter) {
          return false;
        }
      }
      if (ipFilter !== "all" && t.client_ip !== ipFilter) return false;
      if (onlySlowOrErr && !isErrorTrace(t) && Number(t.total_ms || 0) < SLOW_THRESHOLD_MS) return false;
      return true;
    });
  }, [traces, kindFilter, routeFilter, outcomeFilter, modelFilter, sessionFilter, ipFilter, onlySlowOrErr]);

  const activeTrace = useMemo(() => {
    if (filtered.length === 0) return null;
    return filtered.find(t => t.turn_id === selectedTurnId) || filtered[0];
  }, [filtered, selectedTurnId]);

  const activeSpans = Array.isArray(activeTrace?.spans) ? activeTrace.spans : [];
  const activeSpan = useMemo(() => {
    if (activeSpans.length === 0) return null;
    return activeSpans.find(s => s.id === selectedSpanId) || activeSpans[0];
  }, [activeSpans, selectedSpanId]);

  async function xoaSachTrace() {
    if (!khoa || clearing) return;
    setClearing(true);
    setNotice("");
    try {
      const res = await goiStudioJson("/api/theo_doi/traces", khoa, { method: "DELETE" });
      setNotice(`Đã xóa sạch ${dinhDangSo(res?.cleared ?? 0)} lượt trace khỏi bộ lưu trữ.`);
      setSelectedTurnId(null);
      setSelectedSpanId(null);
      onCleared?.();
    } catch (err) {
      setNotice(err?.message || "Chưa xóa được dữ liệu trace.");
    } finally {
      setClearing(false);
    }
  }

  function boTatCaLoc() {
    setKindFilter("all");
    setRouteFilter("all");
    setOutcomeFilter("all");
    setModelFilter("all");
    setSessionFilter("all");
    setIpFilter("all");
    setOnlySlowOrErr(false);
    onClearInitialRoute?.();
  }

  const coLoc =
    kindFilter !== "all"
    || routeFilter !== "all"
    || outcomeFilter !== "all"
    || modelFilter !== "all"
    || sessionFilter !== "all"
    || ipFilter !== "all"
    || onlySlowOrErr;

  const storageLabel = String(du?.storage || "ram").toUpperCase();
  const docs = Array.isArray(activeTrace?.retrieval?.docs) ? activeTrace.retrieval.docs : [];
  const llmCalls = Array.isArray(activeTrace?.llm_calls) ? activeTrace.llm_calls : [];
  const toolsUsed = Array.isArray(activeTrace?.tools_used) ? activeTrace.tools_used : [];

  return (
    <div className="stu-panel">
      <div className="stu-toolbar">
        <div className="stu-toolbar-group">
          <span className={`stu-badge ${du?.enabled === false ? "is-revoked" : "is-ok"}`}>
            Kho Trace ({storageLabel}): {dinhDangSo(du?.count ?? traces.length)}/{dinhDangSo(du?.capacity ?? 500)} lượt
          </span>
          <button
            type="button"
            className="stu-btn-sm"
            aria-expanded={showSessions}
            onClick={() => setShowSessions(prev => !prev)}
          >
            <Users size={14} aria-hidden="true" />
            Phiên ({dinhDangSo(sessions.length)})
            <ChevronDown size={13} className={showSessions ? "nguon-chev is-open" : "nguon-chev"} aria-hidden="true" />
          </button>
        </div>

        <div className="stu-toolbar-group">
          <label className="stu-check">
            <input type="checkbox" checked={autoRefresh} onChange={e => setAutoRefresh(e.target.checked)} />
            <span>Tự làm mới 5s</span>
          </label>
          <button type="button" className="stu-btn-sm" onClick={onTaiLai} disabled={dangTai}>
            <RotateCcw size={14} aria-hidden="true" />
            {dangTai ? "Đang tải…" : "Làm mới"}
          </button>
          <button
            type="button"
            className="stu-btn-sm stu-btn-danger"
            onClick={xoaSachTrace}
            disabled={clearing || !khoa || traces.length === 0}
          >
            <Trash2 size={14} aria-hidden="true" />
            {clearing ? "Đang xóa…" : "Xóa sạch Trace"}
          </button>
        </div>
      </div>

      {loi && <p role="alert" className="td-bao">{loi}</p>}
      {notice && <p role="status" className="stu-note">{notice}</p>}

      {showSessions && (
        <section className="stu-card" aria-label="Danh sách phiên hội thoại">
          <div className="stu-card-head">
            <h2 className="stu-card-h">Các phiên hội thoại đang ghi nhận ({sessions.length})</h2>
            <p className="stu-card-meta">Bấm vào một phiên để lọc toàn bộ lượt của phiên đó</p>
          </div>
          {sessions.length === 0 ? (
            <p className="stu-empty">Chưa có phiên nào được ghi nhận.</p>
          ) : (
            <div className="td-cuon">
              <table className="td-bang">
                <thead>
                  <tr>
                    <th className="stu-left">Session ID</th>
                    <th className="stu-left">Client IP</th>
                    <th>Số lượt</th>
                    <th>Bắt đầu – Gần nhất</th>
                    <th>Tổng token</th>
                    <th>USD</th>
                    <th className="stu-left">Nhánh đã qua</th>
                    <th>Thao tác</th>
                  </tr>
                </thead>
                <tbody>
                  {sessions.map(s => {
                    const active = sessionFilter === s.session_id;
                    return (
                      <tr key={s.session_id || `${s.client_ip}-${s.first_ts_utc}`}>
                        <td className="stu-left td-sha" title={s.session_id || ""}>
                          {shortId(s.session_id, 14)}
                        </td>
                        <td className="stu-left td-sha">{s.client_ip || "–"}</td>
                        <td><b>{dinhDangSo(s.turns)}</b></td>
                        <td>{dinhDangGioVn(s.first_ts_utc)} – {dinhDangGioVn(s.last_ts_utc)}</td>
                        <td>{dinhDangSo(s.total_tokens)}</td>
                        <td>{dinhDangUsd(s.total_usd)}</td>
                        <td className="stu-left td-sha">{Array.isArray(s.routes) ? s.routes.join(", ") : "–"}</td>
                        <td>
                          <button
                            type="button"
                            className={`stu-btn-xs${active ? " stu-btn-accent" : ""}`}
                            onClick={() => setSessionFilter(active ? "all" : s.session_id)}
                          >
                            {active ? "Đang lọc ✓" : "Lọc phiên này"}
                          </button>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </section>
      )}

      <div className="stu-trace-filters">
        <label className="stu-select-wrap">
          <span>Loại</span>
          <select value={kindFilter} onChange={e => setKindFilter(e.target.value)}>
            <option value="all">Tất cả</option>
            <option value="chat">Chat</option>
            <option value="anh">Ảnh (Vision)</option>
          </select>
        </label>

        <label className="stu-select-wrap">
          <span>Nhánh</span>
          <select
            value={routeFilter}
            onChange={e => {
              setRouteFilter(e.target.value);
              if (e.target.value === "all") onClearInitialRoute?.();
            }}
          >
            <option value="all">Tất cả route</option>
            {routeOptions.map(r => <option key={r} value={r}>{r}</option>)}
          </select>
        </label>

        <label className="stu-select-wrap">
          <span>Kết cục</span>
          <select value={outcomeFilter} onChange={e => setOutcomeFilter(e.target.value)}>
            <option value="all">Tất cả</option>
            <option value="success">Thành công</option>
            <option value="refusal">Từ chối</option>
            <option value="error">Lỗi</option>
          </select>
        </label>

        <label className="stu-select-wrap">
          <span>Model / A5</span>
          <select value={modelFilter} onChange={e => setModelFilter(e.target.value)}>
            <option value="all">Tất cả model</option>
            <option value="__failover__">Chỉ lượt Failover (A5)</option>
            {modelOptions.map(m => <option key={m} value={m}>{m}</option>)}
          </select>
        </label>

        {sessionOptions.length > 0 && (
          <label className="stu-select-wrap">
            <span>Phiên</span>
            <select value={sessionFilter} onChange={e => setSessionFilter(e.target.value)}>
              <option value="all">Tất cả phiên</option>
              {sessionOptions.map(sid => <option key={sid} value={sid}>{shortId(sid, 14)}</option>)}
            </select>
          </label>
        )}

        {ipOptions.length > 0 && (
          <label className="stu-select-wrap">
            <span>IP</span>
            <select value={ipFilter} onChange={e => setIpFilter(e.target.value)}>
              <option value="all">Tất cả IP</option>
              {ipOptions.map(ip => <option key={ip} value={ip}>{ip}</option>)}
            </select>
          </label>
        )}

        <label className="stu-check">
          <input type="checkbox" checked={onlySlowOrErr} onChange={e => setOnlySlowOrErr(e.target.checked)} />
          <span>Chỉ chậm (&gt;8s) / lỗi</span>
        </label>

        {coLoc && (
          <button type="button" className="stu-btn-xs" onClick={boTatCaLoc}>
            <X size={12} aria-hidden="true" />
            Bỏ lọc
          </button>
        )}
      </div>

      <div className="stu-trace-grid">
        <section className="stu-card stu-trace-list-card" aria-label="Danh sách lượt trace">
          <div className="stu-card-head">
            <h2 className="stu-card-h">Lượt gần nhất ({filtered.length})</h2>
            {du?.doc_luc && <span className="stu-card-meta">{du.doc_luc}</span>}
          </div>

          {filtered.length === 0 ? (
            <p className="stu-empty">
              {traces.length === 0
                ? "Chưa có lượt chat hoặc nhận diện ảnh nào. Gửi 1 câu hỏi ở giao diện Chat rồi bấm Làm mới."
                : "Không có lượt nào khớp bộ lọc đang chọn."}
            </p>
          ) : (
            <div className="stu-trace-list" role="listbox" aria-label="Chọn lượt trace để soi">
              {filtered.map(t => {
                const badge = outcomeBadge(t);
                const selected = activeTrace?.turn_id === t.turn_id;
                const ipText = t.client_ip || t.client_hash || "–";
                const qText = t.user_query || t.query_preview || "";
                return (
                  <button
                    key={t.turn_id}
                    type="button"
                    role="option"
                    aria-selected={selected}
                    className={`stu-trace-item${selected ? " is-active" : ""}`}
                    onClick={() => {
                      setSelectedTurnId(t.turn_id);
                      setSelectedSpanId(null);
                    }}
                  >
                    <div className="stu-ti-top">
                      <span className="stu-ti-time">{dinhDangGioVn(t.ts_utc)}</span>
                      <span className="td-sha stu-ti-route">{t.route || t.kind}</span>
                      <span className={`stu-badge stu-badge-xs ${badge.cls}`}>{badge.text}</span>
                      {t.feedback === "up" && (
                        <span className="stu-fb is-up" title="Phản hồi tốt" aria-label="Phản hồi tốt">
                          <ThumbsUp size={12} aria-hidden="true" />
                        </span>
                      )}
                      {t.feedback === "down" && (
                        <span className="stu-fb is-down" title="Phản hồi xấu" aria-label="Phản hồi xấu">
                          <ThumbsDown size={12} aria-hidden="true" />
                        </span>
                      )}
                    </div>
                    {qText && <p className="stu-ti-query">{qText}</p>}
                    <div className="stu-ti-mid">
                      <span className="td-sha">{ipText}</span>
                      {t.session_id && (
                        <>
                          <span>·</span>
                          <span className="td-sha" title={t.session_id}>sid:{shortId(t.session_id, 8)}</span>
                        </>
                      )}
                      <span>·</span>
                      <span>{t.model || "–"}</span>
                    </div>
                    <div className="stu-ti-bot">
                      <span><b>{dinhDangMs(t.total_ms)}</b></span>
                      {t.first_text_ms != null && <span>TTFT {dinhDangMs(t.first_text_ms)}</span>}
                      <span>{dinhDangUsd(t.usd)}</span>
                    </div>
                  </button>
                );
              })}
            </div>
          )}
        </section>

        <section className="stu-card stu-trace-detail" aria-label="Chi tiết thác nước trace">
          {!activeTrace ? (
            <p className="stu-empty">Chọn một lượt ở cột trái để xem câu hỏi, câu trả lời, thác nước 8 chặng và tài liệu truy xuất.</p>
          ) : (
            <>
              <div className="stu-card-head">
                <div>
                  <h2 className="stu-card-h">
                    Trace <span className="td-sha">{activeTrace.turn_id}</span>
                  </h2>
                  <p className="stu-card-meta">
                    IP: <b className="td-sha">{activeTrace.client_ip || activeTrace.client_hash || "–"}</b>
                    {" · "}Phiên:{" "}
                    {effectiveSessionId(activeTrace) ? (
                      <button
                        type="button"
                        className="stu-inline-link td-sha"
                        title={`Lọc theo phiên ${effectiveSessionId(activeTrace)}`}
                        onClick={() => setSessionFilter(effectiveSessionId(activeTrace))}
                      >
                        {shortId(effectiveSessionId(activeTrace), 14)}
                      </button>
                    ) : "–"}
                    {" · "}sha <span className="td-sha">{activeTrace.git_sha || "–"}</span>
                    {" · "}{activeTrace.provider || "–"} / {activeTrace.model || "–"}
                    {activeTrace.failover_used ? " · Chuyển mạch A5" : ""}
                  </p>
                </div>
                <button
                  type="button"
                  className="stu-btn-sm stu-btn-accent"
                  onClick={() =>
                    taiJsonTep(
                      `trace_${activeTrace.turn_id}_${activeTrace.git_sha || "local"}.json`,
                      activeTrace,
                    )
                  }
                >
                  <Download size={14} aria-hidden="true" />
                  Xuất JSON
                </button>
              </div>

              {(activeTrace.user_query || activeTrace.assistant_answer) && (
                <div className="stu-qa-box">
                  <div className="stu-qa-q">
                    <span className="stu-qa-label">Câu hỏi người dùng</span>
                    <p>{activeTrace.user_query || "–"}</p>
                  </div>
                  <div className="stu-qa-a">
                    <span className="stu-qa-label">Câu trả lời của AI</span>
                    <div className="stu-qa-answer">{activeTrace.assistant_answer || "–"}</div>
                  </div>
                </div>
              )}

              <div className="stu-trace-stats">
                <div><span>Tổng độ trễ</span><b>{dinhDangMs(activeTrace.total_ms)}</b></div>
                <div><span>Chữ đầu (TTFT)</span><b>{dinhDangMs(activeTrace.first_text_ms)}</b></div>
                <div>
                  <span>Chi phí</span>
                  <b>{dinhDangUsd(activeTrace.usd)}</b>
                  {activeTrace.saved_usd > 0 && <small className="stu-txt-ok"> (-{dinhDangUsd(activeTrace.saved_usd)})</small>}
                </div>
                <div>
                  <span>Token vào / đệm</span>
                  <b>
                    {dinhDangSo(activeTrace.tokens?.input || 0)} / {dinhDangSo(activeTrace.tokens?.cached || 0)}
                    {activeTrace.tokens?.input > 0 ? ` (${dinhDangPhanTram(activeTrace.tokens?.cached || 0, activeTrace.tokens?.input)})` : ""}
                  </b>
                </div>
                <div>
                  <span>Token ra / suy luận</span>
                  <b>{dinhDangSo(activeTrace.tokens?.output || 0)} / {dinhDangSo(activeTrace.tokens?.reasoning || 0)}</b>
                </div>
                <div>
                  <span>Trạng thái &amp; Phản hồi</span>
                  <b>
                    HTTP {activeTrace.status_code ?? "–"} · {activeTrace.outcome || "–"}
                    {activeTrace.feedback === "up" ? " · 👍" : activeTrace.feedback === "down" ? " · 👎" : ""}
                  </b>
                </div>
              </div>

              <div className="stu-span-legend" aria-label="Chú giải màu 8 loại chặng">
                {Object.entries(SPAN_META).map(([k, m]) => (
                  <span key={k}><i className="stu-lg-dot" style={{ background: m.color }} />{m.label}</span>
                ))}
              </div>

              <WaterfallSvg
                trace={activeTrace}
                selectedSpanId={activeSpan?.id}
                onSelectSpan={setSelectedSpanId}
              />

              {activeSpan && (
                <div className="stu-inspector" aria-label="Chi tiết chặng đang chọn">
                  <div className="stu-inspector-head">
                    <span
                      className="stu-badge"
                      style={{
                        borderColor: SPAN_META[activeSpan.kind]?.color || "var(--accent)",
                        color: SPAN_META[activeSpan.kind]?.color || "var(--accent)",
                      }}
                    >
                      {activeSpan.kind}
                    </span>
                    <b>{activeSpan.name}</b>
                    <span className="stu-card-meta">
                      bắt đầu {dinhDangMs(activeSpan.start_ms)} · chạy {dinhDangMs(activeSpan.duration_ms)} · {activeSpan.status || "ok"}
                    </span>
                  </div>
                  {activeSpan.attrs && Object.keys(activeSpan.attrs).length > 0 ? (
                    <dl className="stu-attr-grid">
                      {Object.entries(activeSpan.attrs).map(([k, v]) => (
                        <div key={k} className="stu-attr-item">
                          <dt className="td-sha">{k}</dt>
                          <dd>{formatAttrVal(v)}</dd>
                        </div>
                      ))}
                    </dl>
                  ) : (
                    <p className="stu-card-meta">Chặng này không có thuộc tính bổ sung.</p>
                  )}
                </div>
              )}

              {(activeTrace.embedding || activeTrace.retrieval || activeTrace.reranker) && (
                <div className="stu-subcard">
                  <h3 className="stu-subcard-h">Embedding · Truy xuất kho (Retrieval) · Reranker</h3>
                  <div className="stu-meta-pills">
                    {activeTrace.embedding && (
                      <span className="stu-badge is-ro">
                        Embed: {activeTrace.embedding.model || "e5-small"} ({activeTrace.embedding.backend || "onnx"}, {activeTrace.embedding.dim || 384}d · {dinhDangMs(activeTrace.embedding.dense_ms)})
                      </span>
                    )}
                    {activeTrace.retrieval && (
                      <span className="stu-badge">
                        Tìm kho: {activeTrace.retrieval.treatment || "–"} · {dinhDangMs(activeTrace.retrieval.search_ms)} · vào {activeTrace.retrieval.n_docs_in ?? "–"} → chọn {activeTrace.retrieval.n_docs_out ?? "–"}
                        {activeTrace.retrieval.server_rrf ? " · 1-RPC RRF" : ""}
                        {activeTrace.retrieval.comparative_split ? " · tách so sánh" : ""}
                      </span>
                    )}
                    {activeTrace.reranker && (
                      <span className={`stu-badge ${activeTrace.reranker.applied ? "is-ok" : ""}`}>
                        Rerank: {activeTrace.reranker.applied ? `${activeTrace.reranker.model || "INT8"} (P=${activeTrace.reranker.pool ?? "–"} · ${dinhDangMs(activeTrace.reranker.rerank_ms)})` : "không chạy"}
                      </span>
                    )}
                  </div>

                  {Array.isArray(activeTrace.embedding?.queries) && activeTrace.embedding.queries.length > 0 && (
                    <p className="stu-card-meta">
                      <b>Truy vấn tìm kiếm:</b> {activeTrace.embedding.queries.join(" | ")}
                    </p>
                  )}

                  {docs.length > 0 && (
                    <div className="td-cuon">
                      <table className="td-bang stu-docs-table">
                        <thead>
                          <tr>
                            <th>#</th>
                            <th className="stu-left">Tài liệu &amp; Đoạn trích</th>
                            <th>Dense</th>
                            <th>BM25</th>
                            <th>RRF</th>
                            <th>Rerank</th>
                            <th>Ngữ cảnh</th>
                          </tr>
                        </thead>
                        <tbody>
                          {docs.map((doc, i) => (
                            <tr key={doc.chunk_id || `${doc.title}-${i}`}>
                              <td>{doc.rank ?? i + 1}</td>
                              <td className="stu-left">
                                <div className="stu-doc-head">
                                  <b>{doc.title || "–"}</b>
                                  {doc.chunk_id && <span className="td-sha stu-doc-id">{doc.chunk_id}</span>}
                                </div>
                                {doc.snippet && <p className="stu-doc-snippet">{doc.snippet}</p>}
                              </td>
                              <td className="td-sha">{formatScore(doc.dense_score)}</td>
                              <td className="td-sha">{formatScore(doc.bm25_score)}</td>
                              <td className="td-sha">{formatScore(doc.rrf_score)}</td>
                              <td className="td-sha">{formatScore(doc.rerank_score)}</td>
                              <td>
                                <span className={`stu-badge stu-badge-xs ${doc.selected ? "is-ok" : ""}`}>
                                  {doc.selected ? "Vào LLM" : "Loại"}
                                </span>
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  )}
                </div>
              )}

              {(activeTrace.vision || activeTrace.planner || activeTrace.web) && (
                <div className="stu-subcard">
                  <h3 className="stu-subcard-h">Chặng chuyên biệt (Vision / CP-SAT / Web A2a)</h3>
                  <div className="stu-meta-pills">
                    {activeTrace.vision && (
                      <span className="stu-badge is-ok">
                        Vision OOD: {activeTrace.vision.decision} · {dinhDangMs(activeTrace.vision.vision_ms)}
                        {Array.isArray(activeTrace.vision.candidates) && activeTrace.vision.candidates.length > 0
                          ? ` · [${activeTrace.vision.candidates.join(", ")}]`
                          : ""}
                      </span>
                    )}
                    {activeTrace.planner && (
                      <span className="stu-badge is-ro">
                        Planner: {activeTrace.planner.engine_used || "–"} · {activeTrace.planner.solver_status || "–"} · {dinhDangMs(activeTrace.planner.solve_ms)}
                        {activeTrace.planner.n_places != null ? ` · ${activeTrace.planner.n_places} điểm` : ""}
                      </span>
                    )}
                    {activeTrace.web && (
                      <span className="stu-badge is-warn">
                        Web A2a: {activeTrace.web.outcome || "–"} · {activeTrace.web.n_results ?? 0} KQ · {activeTrace.web.tu_cache ? "Cache HIT ($0)" : dinhDangUsd(activeTrace.web.usd)} · {dinhDangMs(activeTrace.web.ms)}
                      </span>
                    )}
                  </div>
                </div>
              )}

              {(llmCalls.length > 0 || toolsUsed.length > 0) && (
                <div className="stu-subcard">
                  <h3 className="stu-subcard-h">Chi tiết vòng gọi LLM ({llmCalls.length}) &amp; Công cụ ({toolsUsed.length})</h3>
                  {llmCalls.length > 0 && (
                    <div className="td-cuon">
                      <table className="td-bang">
                        <thead>
                          <tr>
                            <th>#</th>
                            <th className="stu-left">Vòng / Route</th>
                            <th className="stu-left">Model</th>
                            <th>Độ trễ</th>
                            <th>Vào (Đệm)</th>
                            <th>Ra (Suy luận)</th>
                            <th>USD</th>
                          </tr>
                        </thead>
                        <tbody>
                          {llmCalls.map((c, idx) => (
                            <tr key={idx}>
                              <td>{idx + 1}</td>
                              <td className="stu-left td-sha">{c.route || "–"}</td>
                              <td className="stu-left td-sha">{c.model || "–"}</td>
                              <td>{dinhDangMs(c.ms)}</td>
                              <td>{dinhDangSo(c.input_tokens || 0)} ({dinhDangSo(c.cached_tokens || 0)})</td>
                              <td>{dinhDangSo(c.output_tokens || 0)} ({dinhDangSo(c.reasoning_tokens || 0)})</td>
                              <td>{dinhDangUsd(c.usd)}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  )}

                  {toolsUsed.length > 0 && (
                    <div className="td-cuon">
                      <table className="td-bang">
                        <thead>
                          <tr>
                            <th className="stu-left">Công cụ</th>
                            <th>Trạng thái</th>
                            <th>Độ trễ</th>
                            <th>Cache</th>
                            <th>Số KQ</th>
                            <th>USD</th>
                          </tr>
                        </thead>
                        <tbody>
                          {toolsUsed.map((tool, idx) => {
                            const obj = typeof tool === "string" ? { name: tool } : (tool || {});
                            return (
                              <tr key={`${obj.name || "tool"}-${idx}`}>
                                <td className="stu-left td-sha"><b>{obj.name || "–"}</b></td>
                                <td>{obj.trang_thai || "ok"}</td>
                                <td>{dinhDangMs(obj.ms)}</td>
                                <td>{obj.tu_cache ? "HIT" : "–"}</td>
                                <td>{obj.n_ket_qua != null ? dinhDangSo(obj.n_ket_qua) : "–"}</td>
                                <td>{obj.usd != null ? dinhDangUsd(obj.usd) : "–"}</td>
                              </tr>
                            );
                          })}
                        </tbody>
                      </table>
                    </div>
                  )}
                </div>
              )}
            </>
          )}
        </section>
      </div>
    </div>
  );
}
