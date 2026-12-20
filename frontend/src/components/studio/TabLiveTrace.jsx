import { useEffect, useMemo, useState } from "react";
import { ChevronDown, Download, Filter, List, RotateCcw, Trash2, X } from "lucide-react";
import {
  dinhDangGioPhutVn,
  dinhDangGioVn,
  dinhDangMs,
  dinhDangPhanTram,
  dinhDangSo,
  dinhDangUsd,
  effectiveSessionId,
  goiStudioJson,
  isErrorTrace,
  isRefusalTrace,
  isUnchangedItineraryTrace,
  nhanLuuTru,
  nhanNhanh,
  phanLoaiKetQuaTrace,
  shortId,
  taiJsonTep,
} from "./studioApi.js";

const SLOW_THRESHOLD_MS = 8000;

function formatScore(val) {
  if (typeof val !== "number" || !Number.isFinite(val)) return "–";
  return val.toFixed(4).replace(".", ",");
}

function formatAttrVal(val) {
  if (val === null || val === undefined) return "–";
  if (typeof val === "boolean") return val ? "có" : "không";
  if (typeof val === "number") return Number.isInteger(val) ? val.toLocaleString("vi-VN") : String(Number(val.toFixed(4))).replace(".", ",");
  if (typeof val === "string") return val;
  if (Array.isArray(val)) {
    if (val.length === 0) return "[]";
    if (val.every(v => typeof v === "string" || typeof v === "number")) return val.join(", ");
    return JSON.stringify(val);
  }
  return JSON.stringify(val);
}

function tagClass(tone) {
  if (tone === "ok") return "db-tag is-ok";
  if (tone === "warn") return "db-tag is-warn";
  if (tone === "err") return "db-tag is-err";
  return "db-tag";
}

function dotClass(tone) {
  if (tone === "warn") return "db-dot is-warn";
  if (tone === "err") return "db-dot is-err";
  if (tone === "neutral") return "db-dot is-idle";
  return "db-dot";
}

function spanLabel(kind, name) {
  const k = String(kind || "").toUpperCase();
  if (k === "VISION_OOD") return "Nhận diện ảnh";
  if (k === "ROUTER") return "Định tuyến";
  if (k === "RETRIEVER") return "Tìm trong kho";
  if (k === "RERANKER") return "Xếp lại kết quả";
  if (k === "PLANNER") return "Lập lịch trình";
  if (k === "WEB_SEARCH") return "Tra cứu web";
  if (k === "GUARDRAIL") return "Kiểm trích dẫn";
  if (k === "LLM") return name || "Sinh câu trả lời";
  return name || k || "Bước xử lý";
}

function getCitedCount(trace) {
  if (typeof trace?.n_cited_sources === "number") return trace.n_cited_sources;
  const spans = Array.isArray(trace?.spans) ? trace.spans : [];
  const gr = spans.find(s => String(s.kind || "").toUpperCase() === "GUARDRAIL");
  if (typeof gr?.attrs?.n_cited === "number") return gr.attrs.n_cited;
  return null;
}

function WaterfallList({ trace, selectedSpanId, onSelectSpan }) {
  const spans = Array.isArray(trace?.spans) ? trace.spans : [];
  if (spans.length === 0) {
    return <p className="db-empty">Lượt này chưa ghi nhận dòng thời gian chi tiết.</p>;
  }

  const maxMs = Math.max(
    1,
    Number(trace.total_ms || 0),
    ...spans.map(s => Math.max(0, Number(s.start_ms || 0)) + Math.max(0, Number(s.duration_ms || 0))),
  );
  const ttftMs = Number(trace.first_text_ms);
  const ttftPct =
    Number.isFinite(ttftMs) && ttftMs > 0 && ttftMs <= maxMs * 1.02
      ? Math.min(100, (ttftMs / maxMs) * 100)
      : null;

  return (
    <div className="db-wf-list" role="list" aria-label="Dòng thời gian từng bước xử lý">
      {spans.map((sp, idx) => {
        const start = Math.max(0, Number(sp.start_ms || 0));
        const dur = Math.max(0, Number(sp.duration_ms || 0));
        const leftPct = Math.min(100, (start / maxMs) * 100);
        const rawWidthPct = (dur / maxMs) * 100;
        const widthPct = Math.min(Math.max(1.2, rawWidthPct), Math.max(1.2, 100 - leftPct));
        const isErr = String(sp.status || "").toLowerCase() === "error";
        const isLlm = String(sp.kind || "").toUpperCase() === "LLM";
        const selected = sp.id === selectedSpanId;

        return (
          <button
            key={sp.id || idx}
            type="button"
            className={`db-wf-row${selected ? " is-selected" : ""}`}
            onClick={() => onSelectSpan(selected ? null : sp.id)}
          >
            <div className={`db-wf-name${sp.parent_id ? " is-child" : ""}`}>
              {sp.parent_id ? "└ " : ""}
              {spanLabel(sp.kind, sp.name)}
              <span className="db-wf-sub">{sp.name || sp.kind}</span>
            </div>
            <div className="db-wf-track">
              <div
                className={`db-wf-bar${isErr ? " is-err" : isLlm ? " is-llm" : ""}`}
                style={{ left: `${leftPct.toFixed(1)}%`, width: `${widthPct.toFixed(1)}%` }}
              />
              {ttftPct != null && (
                <div
                  className="db-wf-ttft"
                  style={{ left: `${ttftPct.toFixed(1)}%` }}
                  title={`Chữ đầu tiên: ${dinhDangMs(ttftMs)}`}
                />
              )}
            </div>
            <div className="db-wf-dur">{dinhDangMs(dur)}</div>
          </button>
        );
      })}
    </div>
  );
}

function RetrievalSection({ trace }) {
  const [showAll, setShowAll] = useState(false);
  const retrieval = trace?.retrieval || null;
  const reranker = trace?.reranker || null;
  const embedding = trace?.embedding || null;
  const docs = Array.isArray(retrieval?.docs) ? retrieval.docs : [];
  const hasAnyScore = docs.some(d => d.dense_score != null || d.bm25_score != null || d.rrf_score != null || d.rerank_score != null);
  const allDenseNull = docs.every(d => d.dense_score == null);
  const allBm25Null = docs.every(d => d.bm25_score == null);
  const isOneRpc = Boolean(retrieval?.server_rrf) && allDenseNull && allBm25Null;

  const nFound = retrieval?.n_docs_in ?? (docs.length > 0 ? docs.length : null);
  const selectedFromDocs = docs.filter(d => d.selected).length;
  const nIntoModel = retrieval?.n_docs_out ?? (docs.length > 0 ? selectedFromDocs : null);
  const nCited = getCitedCount(trace);

  if (!retrieval && !reranker && !embedding) return null;

  const visibleDocs = showAll ? docs : docs.slice(0, 3);
  const hiddenCount = Math.max(0, docs.length - visibleDocs.length);

  return (
    <div className="db-panel">
      <div className="db-panel-head">
        <div>
          <h3 className="db-panel-h">Tài liệu truy xuất từ kho</h3>
          <span className="db-muted">
            {isOneRpc
              ? "Qdrant trả thứ hạng kết hợp (ẩn hai cột điểm thành phần trống)"
              : reranker?.applied
                ? `Đã xếp lại thứ tự (${dinhDangMs(reranker.rerank_ms)})`
                : "Kết quả tìm kiếm từ kho"}
          </span>
        </div>
        {hiddenCount > 0 && (
          <button type="button" className="db-btn db-btn-xs" onClick={() => setShowAll(true)}>
            Xem thêm {hiddenCount} đoạn
          </button>
        )}
        {showAll && docs.length > 3 && (
          <button type="button" className="db-btn db-btn-xs" onClick={() => setShowAll(false)}>
            Thu gọn về 3 đoạn
          </button>
        )}
      </div>

      {/* Phân biệt rõ 3 con số: tìm thấy / đưa vào model / được trích */}
      <div className="db-doc-counts">
        <span>Đoạn tìm thấy: <b>{nFound != null ? dinhDangSo(nFound) : "chưa ghi"}</b></span>
        <span>Đoạn đưa vào model: <b>{nIntoModel != null ? dinhDangSo(nIntoModel) : "chưa ghi"}</b></span>
        <span>Đoạn được trích: <b>{nCited != null ? dinhDangSo(nCited) : "chưa ghi"}</b></span>
        {embedding?.dense_ms != null && (
          <span>Mã hóa câu hỏi: <b>{dinhDangMs(embedding.dense_ms)}</b></span>
        )}
      </div>

      {docs.length === 0 ? (
        <p className="db-empty">Lượt này không ghi chi tiết danh sách đoạn trích.</p>
      ) : (
        <>
          {!showAll && docs.length > 3 && (
            <p className="db-muted" style={{ margin: "0 0 8px", fontSize: 12 }}>
              Đang hiển thị Top 3 đoạn xếp đầu (không mặc định là 3 nguồn đã trích dẫn trong câu trả lời).
            </p>
          )}
          <div className="db-table-scroll">
            <table className="db-table">
              <thead>
                <tr>
                  <th>#</th>
                  <th>Tài liệu &amp; đoạn trích</th>
                  {!isOneRpc && !allDenseNull && <th className="r">Dense</th>}
                  {!isOneRpc && !allBm25Null && <th className="r">BM25</th>}
                  {hasAnyScore && !docs.every(d => d.rrf_score == null) && <th className="r">RRF</th>}
                  {hasAnyScore && !docs.every(d => d.rerank_score == null) && <th className="r">Xếp lại</th>}
                  <th>Ngữ cảnh</th>
                </tr>
              </thead>
              <tbody>
                {visibleDocs.map((doc, i) => (
                  <tr key={doc.chunk_id || `${doc.title}-${i}`}>
                    <td className="db-num">{doc.rank ?? i + 1}</td>
                    <td>
                      <div className="strong">{doc.title || "–"}</div>
                      {doc.snippet && <p className="db-doc-snippet">{doc.snippet}</p>}
                    </td>
                    {!isOneRpc && !allDenseNull && <td className="r db-mono">{formatScore(doc.dense_score)}</td>}
                    {!isOneRpc && !allBm25Null && <td className="r db-mono">{formatScore(doc.bm25_score)}</td>}
                    {hasAnyScore && !docs.every(d => d.rrf_score == null) && (
                      <td className="r db-mono">{formatScore(doc.rrf_score)}</td>
                    )}
                    {hasAnyScore && !docs.every(d => d.rerank_score == null) && (
                      <td className="r db-mono">{formatScore(doc.rerank_score)}</td>
                    )}
                    <td>
                      <span className={doc.selected ? "db-tag is-ok" : "db-tag"}>
                        {doc.selected ? "Vào model" : "Ngoài ngữ cảnh"}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </div>
  );
}

function TraceTechDetails({ trace, selectedSpanId, onSelectSpan, compact = false }) {
  const spans = Array.isArray(trace?.spans) ? trace.spans : [];
  const activeSpan = spans.find(s => s.id === selectedSpanId) || null;
  const llmCalls = Array.isArray(trace?.llm_calls) ? trace.llm_calls : [];
  const toolsUsed = Array.isArray(trace?.tools_used) ? trace.tools_used : [];
  const maxSpanEnd = Math.max(
    1,
    Number(trace?.total_ms || 0),
    ...spans.map(s => Number(s.start_ms || 0) + Number(s.duration_ms || 0)),
  );

  return (
    <div className="db-detail-col">
      {/* Dòng thời gian xử lý 2 tông màu */}
      <div className="db-panel">
        <div className="db-panel-head">
          <div>
            <h3 className="db-panel-h">Dòng thời gian xử lý</h3>
            <span className="db-muted db-num">
              Trục 0 → {dinhDangMs(maxSpanEnd)}
              {trace?.first_text_ms != null ? ` · Vạch nhấn: chữ đầu (${dinhDangMs(trace.first_text_ms)})` : ""}
              {" · Bấm từng dòng để xem thông số"}
            </span>
          </div>
          {compact && (
            <button
              type="button"
              className="db-btn db-btn-xs"
              onClick={() =>
                taiJsonTep(`trace_${trace.turn_id}_${trace.git_sha || "local"}.json`, trace)
              }
            >
              <Download size={12} aria-hidden="true" />
              Xuất JSON
            </button>
          )}
        </div>

        <WaterfallList trace={trace} selectedSpanId={selectedSpanId} onSelectSpan={onSelectSpan} />

        {activeSpan && (
          <div className="db-inspector">
            <div style={{ display: "flex", flexWrap: "wrap", gap: 8, alignItems: "center" }}>
              <span className="db-tag">{spanLabel(activeSpan.kind, activeSpan.name)}</span>
              <span className="db-mono strong">{activeSpan.name}</span>
              <span className="db-muted db-num">
                bắt đầu {dinhDangMs(activeSpan.start_ms)} · chạy {dinhDangMs(activeSpan.duration_ms)} · {activeSpan.status || "ok"}
              </span>
            </div>
            {activeSpan.attrs && Object.keys(activeSpan.attrs).length > 0 ? (
              <dl className="db-attr-grid">
                {Object.entries(activeSpan.attrs).map(([k, v]) => (
                  <div key={k}>
                    <dt>{k}</dt>
                    <dd>{formatAttrVal(v)}</dd>
                  </div>
                ))}
              </dl>
            ) : (
              <p className="db-muted" style={{ margin: "6px 0 0" }}>Không có thuộc tính bổ sung.</p>
            )}
          </div>
        )}
      </div>

      {/* Tài liệu truy xuất từ kho (phân biệt rõ 3 số & xử lý 1-RPC) */}
      <RetrievalSection key={trace.turn_id} trace={trace} />

      {/* Ngăn gấp Chi tiết kỹ thuật sâu */}
      <details className="db-disclosure" open={compact ? false : undefined}>
        <summary>
          <span>Chi tiết kỹ thuật (mô hình, token, công cụ, lịch trình &amp; web)</span>
          <span className="db-muted">Bấm để mở ▾</span>
        </summary>
        <div className="db-disclosure-body">
          <div className="db-doc-counts">
            <span>Mã lượt: <b className="db-mono">{trace.turn_id}</b></span>
            <span>HTTP: <b>{trace.status_code ?? "–"}</b></span>
            <span>Kết cục thô: <b className="db-mono">{trace.outcome || "–"}</b></span>
            <span>Từ chối: <b>{trace.refusal === true ? "có" : "không"}</b></span>
            <span>Mô hình: <b className="db-mono">{trace.model || "–"}</b></span>
            <span>Bản code: <b className="db-mono">{trace.git_sha || "–"}</b></span>
            <span>IP: <b className="db-mono">{trace.client_ip || "–"}</b></span>
            <span>Token vào / đệm: <b>{dinhDangSo(trace.tokens?.input || 0)} / {dinhDangSo(trace.tokens?.cached || 0)}</b>
              {trace.tokens?.input > 0 ? ` (${dinhDangPhanTram(trace.tokens?.cached || 0, trace.tokens?.input)})` : ""}
            </span>
            <span>Token ra / suy luận: <b>{dinhDangSo(trace.tokens?.output || 0)} / {dinhDangSo(trace.tokens?.reasoning || 0)}</b></span>
          </div>

          {Array.isArray(trace.embedding?.queries) && trace.embedding.queries.length > 0 && (
            <p className="db-muted" style={{ margin: 0 }}>
              <b style={{ color: "var(--db-ink)" }}>Truy vấn tìm kho:</b> {trace.embedding.queries.join(" · ")}
            </p>
          )}

          {(trace.vision || trace.planner || trace.web || trace.sua_lich_n_hanh_dong != null) && (
            <div className="db-row-badges">
              {trace.vision && (
                <span className="db-tag is-ok">
                  Ảnh: {trace.vision.decision} · {dinhDangMs(trace.vision.vision_ms)}
                </span>
              )}
              {trace.planner && (
                <span className="db-tag">
                  Lập lịch: {trace.planner.engine_used || "–"} · {trace.planner.solver_status || "–"} · {dinhDangMs(trace.planner.solve_ms)}
                </span>
              )}
              {trace.sua_lich_n_hanh_dong != null && (
                <span className="db-tag">
                  Thao tác đổi lịch: {dinhDangSo(trace.sua_lich_n_hanh_dong)}
                </span>
              )}
              {trace.web && (
                <span className="db-tag">
                  Web: {trace.web.outcome || "–"} · {trace.web.n_results ?? 0} kết quả · {trace.web.tu_cache ? "từ bộ nhớ đệm ($0)" : dinhDangUsd(trace.web.usd)}
                </span>
              )}
            </div>
          )}

          {llmCalls.length > 0 && (
            <div className="db-table-scroll">
              <table className="db-table">
                <thead>
                  <tr>
                    <th>#</th>
                    <th>Bước</th>
                    <th>Mô hình</th>
                    <th className="r">Thời gian</th>
                    <th className="r">Vào (đệm)</th>
                    <th className="r">Ra (suy luận)</th>
                    <th className="r">USD</th>
                  </tr>
                </thead>
                <tbody>
                  {llmCalls.map((c, idx) => (
                    <tr key={idx}>
                      <td className="db-num">{idx + 1}</td>
                      <td>{nhanNhanh(c.route)}</td>
                      <td className="db-mono">{c.model || "–"}</td>
                      <td className="r">{dinhDangMs(c.ms)}</td>
                      <td className="r">{dinhDangSo(c.input_tokens || 0)} ({dinhDangSo(c.cached_tokens || 0)})</td>
                      <td className="r">{dinhDangSo(c.output_tokens || 0)} ({dinhDangSo(c.reasoning_tokens || 0)})</td>
                      <td className="r">{dinhDangUsd(c.usd)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {toolsUsed.length > 0 && (
            <div className="db-table-scroll">
              <table className="db-table">
                <thead>
                  <tr>
                    <th>Công cụ</th>
                    <th>Trạng thái</th>
                    <th className="r">Thời gian</th>
                    <th className="r">Kết quả</th>
                    <th className="r">USD</th>
                  </tr>
                </thead>
                <tbody>
                  {toolsUsed.map((tool, idx) => {
                    const obj = typeof tool === "string" ? { name: tool } : (tool || {});
                    return (
                      <tr key={`${obj.name || "tool"}-${idx}`}>
                        <td className="db-mono strong">{obj.name || "–"}</td>
                        <td>{obj.trang_thai || "ok"}{obj.tu_cache ? " (đệm)" : ""}</td>
                        <td className="r">{dinhDangMs(obj.ms)}</td>
                        <td className="r">{obj.n_ket_qua != null ? dinhDangSo(obj.n_ket_qua) : "–"}</td>
                        <td className="r">{obj.usd != null ? dinhDangUsd(obj.usd) : "–"}</td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </details>
    </div>
  );
}

export default function TabLiveTrace({
  khoa,
  coQuyen,
  du,
  duSessions,
  dangTai,
  loi,
  initialRoute = "",
  onClearInitialRoute,
  autoRefresh,
  onChangeAutoRefresh,
  traceLimit,
  onLoadAll,
  onTaiLai,
  onCleared,
}) {
  const [viewMode, setViewMode] = useState("traces"); // "traces" | "sessions"
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("all");
  const [routeFilter, setRouteFilter] = useState(initialRoute || "all");
  const [selectedTurnId, setSelectedTurnId] = useState(null);
  const [selectedSessionId, setSelectedSessionId] = useState(null);
  const [expandedTurnId, setExpandedTurnId] = useState(null);
  const [selectedSpanId, setSelectedSpanId] = useState(null);
  const [pickerOpen, setPickerOpen] = useState(false);
  const [filtersOpen, setFiltersOpen] = useState(false);
  const [clearing, setClearing] = useState(false);
  const [notice, setNotice] = useState("");
  const [seenTopTurnId, setSeenTopTurnId] = useState(null);

  useEffect(() => {
    if (initialRoute) {
      setRouteFilter(initialRoute);
      setViewMode("traces");
    }
  }, [initialRoute]);

  const traces = useMemo(() => (Array.isArray(du?.traces) ? du.traces : []), [du]);
  const apiSessions = useMemo(() => (Array.isArray(duSessions?.sessions) ? duSessions.sessions : []), [duSessions]);

  // Phát hiện có lượt mới mà KHÔNG tự nhảy khỏi lượt người dùng đang đọc.
  const latestTurnId = traces[0]?.turn_id || null;
  useEffect(() => {
    if (!latestTurnId) return;
    if (seenTopTurnId === null) {
      setSeenTopTurnId(latestTurnId);
    }
  }, [latestTurnId, seenTopTurnId]);

  const newTurnsCount = useMemo(() => {
    if (!seenTopTurnId || !latestTurnId || seenTopTurnId === latestTurnId) return 0;
    if (!selectedTurnId || selectedTurnId === latestTurnId) return 0;
    const idx = traces.findIndex(t => t.turn_id === seenTopTurnId);
    return idx > 0 ? idx : 1;
  }, [traces, seenTopTurnId, latestTurnId, selectedTurnId]);

  const routeOptions = useMemo(() => {
    const set = new Set();
    if (initialRoute) set.add(initialRoute);
    for (const t of traces) if (t.route) set.add(t.route);
    return [...set].sort();
  }, [traces, initialRoute]);

  const filteredTraces = useMemo(() => {
    const q = search.trim().toLowerCase();
    return traces.filter(t => {
      if (routeFilter !== "all" && t.route !== routeFilter) return false;
      if (statusFilter === "answered" && (isErrorTrace(t) || isRefusalTrace(t) || isUnchangedItineraryTrace(t))) return false;
      if (statusFilter === "refusal" && !isRefusalTrace(t)) return false;
      if (statusFilter === "error_slow" && !isErrorTrace(t) && Number(t.total_ms || 0) < SLOW_THRESHOLD_MS) return false;
      if (q) {
        const hay = `${t.user_query || ""} ${t.assistant_answer || ""} ${t.route || ""} ${nhanNhanh(t.route)} ${t.turn_id || ""} ${t.session_id || ""}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });
  }, [traces, routeFilter, statusFilter, search]);

  // Xây dựng danh sách cuộc trò chuyện (sessions) nhóm theo `session_id` + bổ sung từ `/api/theo_doi/sessions`.
  const sessionList = useMemo(() => {
    const map = new Map();
    for (const s of apiSessions) {
      const sid = s.session_id || (s.client_ip ? `ip:${s.client_ip}` : "");
      if (!sid) continue;
      map.set(sid, {
        session_id: sid,
        client_ip: s.client_ip || "",
        turnsCount: Number(s.turns || 0),
        first_ts_utc: s.first_ts_utc || "",
        last_ts_utc: s.last_ts_utc || "",
        total_usd: Number(s.total_usd || 0),
        total_tokens: Number(s.total_tokens || 0),
        routes: Array.isArray(s.routes) ? [...s.routes] : [],
        traces: [],
      });
    }

    for (const t of traces) {
      const sid = effectiveSessionId(t) || `turn:${t.turn_id}`;
      let entry = map.get(sid);
      if (!entry) {
        entry = {
          session_id: sid,
          client_ip: t.client_ip || "",
          turnsCount: 0,
          first_ts_utc: t.ts_utc || "",
          last_ts_utc: t.ts_utc || "",
          total_usd: 0,
          total_tokens: 0,
          routes: [],
          traces: [],
        };
        map.set(sid, entry);
      }
      entry.traces.push(t);
    }

    const q = search.trim().toLowerCase();
    const result = [];
    for (const entry of map.values()) {
      // Sắp xếp lượt trong cùng 1 phiên theo thứ tự thời gian: Lượt 1 -> Lượt 2 -> ...
      entry.traces.sort((a, b) => String(a.ts_utc || "").localeCompare(String(b.ts_utc || "")));
      if (entry.traces.length > 0) {
        entry.turnsCount = Math.max(entry.turnsCount, entry.traces.length);
        entry.first_ts_utc = entry.traces[0].ts_utc || entry.first_ts_utc;
        entry.last_ts_utc = entry.traces[entry.traces.length - 1].ts_utc || entry.last_ts_utc;
        const sumUsd = entry.traces.reduce((acc, item) => acc + Number(item.usd || 0), 0);
        if (sumUsd > 0) entry.total_usd = sumUsd;
        const sumTok = entry.traces.reduce(
          (acc, item) => acc + Number(item.tokens?.input || 0) + Number(item.tokens?.output || 0),
          0,
        );
        if (sumTok > 0) entry.total_tokens = sumTok;
        if (!entry.client_ip) entry.client_ip = entry.traces[0].client_ip || "";
        const rSet = new Set(entry.routes);
        for (const t of entry.traces) if (t.route) rSet.add(t.route);
        entry.routes = [...rSet];
      }

      entry.firstQuery = entry.traces[0]?.user_query || "(Chưa lưu nội dung câu mở đầu)";
      entry.hasError = entry.traces.some(isErrorTrace);
      entry.hasRefusal = entry.traces.some(isRefusalTrace);
      entry.hasUnchanged = entry.traces.some(isUnchangedItineraryTrace);

      if (routeFilter !== "all" && !entry.routes.includes(routeFilter)) continue;
      if (statusFilter === "answered" && (entry.hasError || entry.hasRefusal || entry.hasUnchanged)) continue;
      if (statusFilter === "refusal" && !entry.hasRefusal) continue;
      if (statusFilter === "error_slow" && !entry.hasError && !entry.traces.some(t => Number(t.total_ms || 0) >= SLOW_THRESHOLD_MS)) continue;
      if (q) {
        const hay = `${entry.session_id} ${entry.client_ip} ${entry.traces.map(t => `${t.user_query || ""} ${t.assistant_answer || ""}`).join(" ")}`.toLowerCase();
        if (!hay.includes(q)) continue;
      }
      result.push(entry);
    }

    result.sort((a, b) => String(b.last_ts_utc || "").localeCompare(String(a.last_ts_utc || "")));
    return result;
  }, [apiSessions, traces, search, routeFilter, statusFilter]);

  const activeTrace = useMemo(() => {
    if (filteredTraces.length === 0) return null;
    return filteredTraces.find(t => t.turn_id === selectedTurnId) || filteredTraces[0];
  }, [filteredTraces, selectedTurnId]);

  const activeTraceIndex = activeTrace ? filteredTraces.findIndex(t => t.turn_id === activeTrace.turn_id) : -1;

  const activeSession = useMemo(() => {
    if (sessionList.length === 0) return null;
    return sessionList.find(s => s.session_id === selectedSessionId) || sessionList[0];
  }, [sessionList, selectedSessionId]);

  const activeSessionIndex = activeSession ? sessionList.findIndex(s => s.session_id === activeSession.session_id) : -1;

  async function xoaSachTrace() {
    if (!coQuyen || clearing) return;
    setClearing(true);
    setNotice("");
    try {
      const res = await goiStudioJson("/api/theo_doi/traces", khoa, { method: "DELETE" });
      setNotice(`Đã xóa sạch ${dinhDangSo(res?.cleared ?? 0)} lượt hỏi đáp.`);
      setSelectedTurnId(null);
      setSelectedSessionId(null);
      setExpandedTurnId(null);
      setSelectedSpanId(null);
      setSeenTopTurnId(null);
      onCleared?.();
    } catch (err) {
      setNotice(err?.message || "Chưa xóa được dữ liệu lịch sử.");
    } finally {
      setClearing(false);
    }
  }

  function xemLuotMoiNhat() {
    if (traces[0]) {
      setSelectedTurnId(traces[0].turn_id);
      setSelectedSessionId(effectiveSessionId(traces[0]) || null);
      setSelectedSpanId(null);
      setSeenTopTurnId(traces[0].turn_id);
    }
  }

  function xuatJson() {
    if (viewMode === "traces") {
      if (!activeTrace || filteredTraces.length === 0) return;
      taiJsonTep(`trace_${activeTrace.turn_id}_${activeTrace.git_sha || "local"}.json`, activeTrace);
      return;
    }
    if (!activeSession || activeSession.traces.length === 0) return;
    taiJsonTep(`session_${shortId(activeSession.session_id, 12).replace(/[^a-zA-Z0-9_-]/g, "")}.json`, activeSession);
  }

  function boLoc() {
    setSearch("");
    setStatusFilter("all");
    setRouteFilter("all");
    onClearInitialRoute?.();
  }

  const canExport =
    viewMode === "traces"
      ? Boolean(activeTrace && filteredTraces.length > 0)
      : Boolean(activeSession && activeSession.traces.length > 0);
  const coLoc = Boolean(search.trim()) || statusFilter !== "all" || routeFilter !== "all";
  const storageLabel = nhanLuuTru(du?.storage || "ram");
  const activeStatus = activeTrace ? phanLoaiKetQuaTrace(activeTrace) : null;

  return (
    <div className="db-stack">
      {/* Thanh đầu: chuyển chế độ Theo lượt / Theo cuộc trò chuyện + Tự cập nhật 5s */}
      <div className="db-toolbar">
        <div className="db-toolbar-group">
          <div className="db-seg" role="group" aria-label="Chế độ xem lịch sử hỏi đáp">
            <button
              type="button"
              aria-pressed={viewMode === "traces"}
              onClick={() => {
                setViewMode("traces");
                setPickerOpen(false);
              }}
            >
              Theo lượt ({dinhDangSo(filteredTraces.length)})
            </button>
            <button
              type="button"
              aria-pressed={viewMode === "sessions"}
              onClick={() => {
                setViewMode("sessions");
                setPickerOpen(false);
              }}
            >
              Theo cuộc trò chuyện ({dinhDangSo(sessionList.length)})
            </button>
          </div>
          <span className="db-muted">
            Lưu ở <b style={{ color: "var(--db-ink)" }}>{storageLabel}</b> · {dinhDangSo(du?.count ?? traces.length)}/{dinhDangSo(du?.capacity ?? 500)}
          </span>
        </div>

        <div className="db-toolbar-group">
          <label className={`db-live-pill${autoRefresh ? " is-on" : ""}`} title="Chỉ tải khi tab đang mở và cửa sổ trình duyệt đang hiển thị">
            <input
              type="checkbox"
              checked={autoRefresh}
              onChange={e => onChangeAutoRefresh?.(e.target.checked)}
            />
            <span className={`db-dot${autoRefresh ? "" : " is-idle"}`} />
            <span>Tự cập nhật 5s</span>
          </label>
          <button type="button" className="db-btn" onClick={onTaiLai} disabled={dangTai}>
            <RotateCcw size={13} aria-hidden="true" />
            {dangTai ? "Đang cập nhật…" : "Làm mới"}
          </button>
          <button
            type="button"
            className="db-btn"
            onClick={xuatJson}
            disabled={!canExport}
            title={!canExport ? "Không có dữ liệu khớp bộ lọc để xuất JSON" : undefined}
          >
            <Download size={13} aria-hidden="true" />
            Xuất JSON
          </button>
          <button
            type="button"
            className="db-btn db-btn-danger"
            onClick={xoaSachTrace}
            disabled={clearing || !coQuyen || traces.length === 0}
          >
            <Trash2 size={13} aria-hidden="true" />
            {clearing ? "Đang xóa…" : "Xóa lịch sử"}
          </button>
        </div>
      </div>

      {/* Thanh thông báo khi có lượt mới về lúc đang đọc lượt cũ */}
      {newTurnsCount > 0 && (
        <div className="db-new-banner" role="status">
          <span>Có <b>{dinhDangSo(newTurnsCount)}</b> lượt hỏi mới vừa được ghi nhận.</span>
          <button type="button" className="db-btn db-btn-xs db-btn-primary" onClick={xemLuotMoiNhat}>
            Xem lượt mới nhất
          </button>
        </div>
      )}

      {loi && <p role="alert" className="db-alert">{loi}</p>}
      {notice && <p role="status" className="db-notice">{notice}</p>}

      {/* Thanh chuyển nhanh & nút thu gọn bộ lọc khi màn hình < 960px (768×695 & mobile) */}
      <div className="db-mobile-switcher">
        <button
          type="button"
          className="db-btn"
          aria-expanded={pickerOpen}
          onClick={() => setPickerOpen(prev => !prev)}
        >
          <List size={14} aria-hidden="true" />
          {viewMode === "traces"
            ? `${pickerOpen ? "Đóng danh sách" : "Đổi lượt"} (${activeTraceIndex >= 0 ? activeTraceIndex + 1 : 0}/${filteredTraces.length})`
            : `${pickerOpen ? "Đóng danh sách" : "Đổi phiên"} (${activeSessionIndex >= 0 ? activeSessionIndex + 1 : 0}/${sessionList.length})`}
        </button>

        <button
          type="button"
          className="db-btn"
          aria-expanded={filtersOpen}
          onClick={() => setFiltersOpen(prev => !prev)}
        >
          <Filter size={13} aria-hidden="true" />
          {filtersOpen ? "Ẩn bộ lọc" : "Bộ lọc"}
          {coLoc ? " •" : ""}
        </button>
      </div>

      {/* Thanh bộ lọc gọn 1 dòng */}
      <div className={`db-filter-bar${filtersOpen ? "" : " is-mobile-collapsed"}`}>
        <input
          type="search"
          className="db-input db-search"
          placeholder={viewMode === "traces" ? "Tìm câu hỏi, nội dung trả lời hoặc mã lượt…" : "Tìm theo mã phiên, IP hoặc câu hỏi…"}
          value={search}
          onChange={e => setSearch(e.target.value)}
        />
        <select
          className="db-select"
          aria-label="Lọc kết quả"
          value={statusFilter}
          onChange={e => setStatusFilter(e.target.value)}
        >
          <option value="all">Kết quả: Tất cả</option>
          <option value="answered">Đã trả lời</option>
          <option value="refusal">Chưa đủ thông tin</option>
          <option value="error_slow">Lỗi / chậm (&gt;8s)</option>
        </select>
        <select
          className="db-select"
          aria-label="Lọc nhánh xử lý"
          value={routeFilter}
          onChange={e => {
            setRouteFilter(e.target.value);
            if (e.target.value === "all") onClearInitialRoute?.();
          }}
        >
          <option value="all">Nhánh: Tất cả</option>
          {routeOptions.map(r => (
            <option key={r} value={r}>{nhanNhanh(r)}</option>
          ))}
        </select>
        {coLoc && (
          <button type="button" className="db-btn db-btn-ghost db-btn-xs" onClick={boLoc}>
            <X size={13} aria-hidden="true" />
            Bỏ lọc
          </button>
        )}
        {traceLimit < 500 && traces.length >= traceLimit && onLoadAll && (
          <button type="button" className="db-btn db-btn-xs" onClick={onLoadAll} disabled={dangTai}>
            Tải đủ 500 lượt
          </button>
        )}
      </div>

      {/* ===== CHẾ ĐỘ 1: THEO LƯỢT (TRACES) ===== */}
      {viewMode === "traces" && (
        <div className={`db-trace-split${pickerOpen ? " is-picker-open" : ""}`}>
          <aside className="db-list-card" aria-label="Danh sách lượt hỏi đáp">
            <div className="db-list-head">
              <span>Các lượt gần nhất</span>
              <span className="db-num">{filteredTraces.length} lượt</span>
            </div>
            {filteredTraces.length === 0 ? (
              <div style={{ padding: 16 }} className="db-muted">
                {traces.length === 0
                  ? "Đang chờ lượt hỏi mới. Hãy gửi một câu hỏi ở trang Trợ lý AI."
                  : "Không có lượt nào khớp bộ lọc."}
              </div>
            ) : (
              <div className="db-list-scroll" role="listbox" aria-label="Chọn lượt hỏi">
                {filteredTraces.map(t => {
                  const st = phanLoaiKetQuaTrace(t);
                  const active = activeTrace?.turn_id === t.turn_id;
                  return (
                    <button
                      key={t.turn_id}
                      type="button"
                      role="option"
                      aria-selected={active}
                      className={`db-list-row${active ? " is-active" : ""}`}
                      onClick={() => {
                        setSelectedTurnId(t.turn_id);
                        setSelectedSpanId(null);
                        setPickerOpen(false);
                        setSeenTopTurnId(traces[0]?.turn_id || t.turn_id);
                      }}
                    >
                      <div className="db-row-title">{t.user_query || "(Không có nội dung câu hỏi)"}</div>
                      <div className="db-row-meta">
                        <span>{nhanNhanh(t.route)}</span>
                        <span className={tagClass(st.tone)}>{st.label}</span>
                      </div>
                      <div className="db-row-meta">
                        <span>{dinhDangGioVn(t.ts_utc)}</span>
                        <span>{dinhDangMs(t.total_ms)} · {dinhDangUsd(t.usd)}</span>
                      </div>
                    </button>
                  );
                })}
              </div>
            )}
          </aside>

          <div className="db-detail-col">
            {!activeTrace ? (
              <div className="db-panel">
                <p className="db-empty">
                  {traces.length === 0
                    ? "Chưa có lượt hỏi hoàn tất nào để hiển thị."
                    : "Không có lượt nào khớp bộ lọc đang chọn."}
                </p>
              </div>
            ) : (
              <>
                {/* Câu hỏi & Câu trả lời LUÔN ĐỨNG ĐẦU */}
                <article className="db-qa-card">
                  <div className="db-qa-top">
                    <div className="db-row-badges">
                      <span className={dotClass(activeStatus?.tone)} />
                      <span className="strong">{nhanNhanh(activeTrace.route)}</span>
                      <span className={tagClass(activeStatus?.tone)}>{activeStatus?.label}</span>
                      <span className="db-muted db-num">· {dinhDangGioVn(activeTrace.ts_utc)}</span>
                    </div>
                    {effectiveSessionId(activeTrace) && (
                      <button
                        type="button"
                        className="db-inline-btn"
                        style={{ fontSize: 12 }}
                        onClick={() => {
                          setSelectedSessionId(effectiveSessionId(activeTrace));
                          setViewMode("sessions");
                          setExpandedTurnId(activeTrace.turn_id);
                        }}
                      >
                        Xem cả cuộc trò chuyện →
                      </button>
                    )}
                  </div>

                  <div className="db-qa-body">
                    <div>
                      <div className="db-qa-label">Khách hỏi</div>
                      <div className="db-qa-question">{activeTrace.user_query || "–"}</div>
                    </div>
                    <div>
                      <div className="db-qa-label">Trợ lý AI trả lời</div>
                      <div className="db-qa-answer">{activeTrace.assistant_answer || "(Chưa có nội dung trả lời)"}</div>
                    </div>
                  </div>

                  <div className="db-qa-stats">
                    <div className="db-qa-stat">
                      <div className="db-qa-stat-k">Tổng thời gian</div>
                      <div className="db-qa-stat-v">{dinhDangMs(activeTrace.total_ms)}</div>
                    </div>
                    <div className="db-qa-stat">
                      <div className="db-qa-stat-k">Chữ đầu tiên</div>
                      <div className="db-qa-stat-v">{dinhDangMs(activeTrace.first_text_ms)}</div>
                    </div>
                    <div className="db-qa-stat">
                      <div className="db-qa-stat-k">Chi phí lượt này</div>
                      <div className="db-qa-stat-v">{dinhDangUsd(activeTrace.usd)}</div>
                    </div>
                    <div className="db-qa-stat">
                      <div className="db-qa-stat-k">Phản hồi</div>
                      <div className="db-qa-stat-v">
                        {activeTrace.feedback === "up"
                          ? "Hài lòng"
                          : activeTrace.feedback === "down"
                            ? "Chưa hài lòng"
                            : "Chưa đánh giá"}
                      </div>
                    </div>
                  </div>
                </article>

                <TraceTechDetails
                  trace={activeTrace}
                  selectedSpanId={selectedSpanId}
                  onSelectSpan={setSelectedSpanId}
                />
              </>
            )}
          </div>
        </div>
      )}

      {/* ===== CHẾ ĐỘ 2: THEO CUỘC TRÒ CHUYỆN (SESSIONS) ===== */}
      {viewMode === "sessions" && (
        <div className={`db-trace-split${pickerOpen ? " is-picker-open" : ""}`}>
          <aside className="db-list-card" aria-label="Danh sách cuộc trò chuyện">
            <div className="db-list-head">
              <span>Các phiên hội thoại</span>
              <span className="db-num">{sessionList.length} phiên</span>
            </div>
            {sessionList.length === 0 ? (
              <div style={{ padding: 16 }} className="db-muted">
                {traces.length === 0
                  ? "Chưa có cuộc trò chuyện nào được ghi nhận."
                  : "Không có phiên nào khớp bộ lọc."}
              </div>
            ) : (
              <div className="db-list-scroll" role="listbox" aria-label="Chọn phiên hội thoại">
                {sessionList.map(s => {
                  const active = activeSession?.session_id === s.session_id;
                  return (
                    <button
                      key={s.session_id}
                      type="button"
                      role="option"
                      aria-selected={active}
                      className={`db-list-row${active ? " is-active" : ""}`}
                      onClick={() => {
                        setSelectedSessionId(s.session_id);
                        setExpandedTurnId(null);
                        setSelectedSpanId(null);
                        setPickerOpen(false);
                      }}
                    >
                      <div className="db-row-title">{s.firstQuery}</div>
                      <div className="db-row-meta">
                        <span className="db-mono">{shortId(s.session_id, 12)}</span>
                        <span><b>{dinhDangSo(s.turnsCount)}</b> lượt · {dinhDangUsd(s.total_usd)}</span>
                      </div>
                      <div className="db-row-meta">
                        <span>{dinhDangGioPhutVn(s.first_ts_utc)} – {dinhDangGioPhutVn(s.last_ts_utc)}</span>
                        <span className="db-row-badges">
                          {s.hasError && <span className="db-tag is-err">Có lỗi</span>}
                          {!s.hasError && s.hasRefusal && <span className="db-tag is-warn">Chưa đủ TT</span>}
                          {!s.hasError && !s.hasRefusal && s.hasUnchanged && <span className="db-tag is-warn">Không đổi lịch</span>}
                        </span>
                      </div>
                    </button>
                  );
                })}
              </div>
            )}
          </aside>

          <div className="db-detail-col">
            {!activeSession ? (
              <div className="db-panel">
                <p className="db-empty">Chọn một phiên bên trái để xem toàn bộ mạch hội thoại.</p>
              </div>
            ) : (
              <>
                <div className="db-panel">
                  <div className="db-panel-head" style={{ marginBottom: 4 }}>
                    <div>
                      <h2 className="db-panel-h">
                        Cuộc trò chuyện <span className="db-mono">{shortId(activeSession.session_id, 18)}</span>
                      </h2>
                      <span className="db-muted db-num">
                        {dinhDangSo(activeSession.turnsCount)} lượt · {dinhDangGioPhutVn(activeSession.first_ts_utc)} – {dinhDangGioPhutVn(activeSession.last_ts_utc)} · Tổng {dinhDangUsd(activeSession.total_usd)}
                        {activeSession.client_ip ? ` · IP ${activeSession.client_ip}` : ""}
                      </span>
                    </div>
                  </div>
                  <p className="db-muted" style={{ margin: 0 }}>
                    Bấm vào bất kỳ lượt nào bên dưới để mở nguồn trích, thứ hạng tìm kiếm, dòng thời gian xử lý và công cụ của đúng lượt đó.
                  </p>
                </div>

                {activeSession.traces.length === 0 ? (
                  <div className="db-panel">
                    <p className="db-empty">
                      Phiên này có {dinhDangSo(activeSession.turnsCount)} lượt trong bộ đếm nhưng chưa tải chi tiết nội dung từng lượt.
                    </p>
                  </div>
                ) : (
                  <div className="db-thread" role="list" aria-label="Mạch hội thoại theo thứ tự thời gian">
                    {activeSession.traces.map((t, idx) => {
                      const st = phanLoaiKetQuaTrace(t);
                      const isExpanded = expandedTurnId === t.turn_id;
                      return (
                        <article
                          key={t.turn_id}
                          role="listitem"
                          className={`db-turn-card${isExpanded ? " is-expanded" : ""}`}
                        >
                          <div className="db-turn-head">
                            <div className="db-row-badges">
                              <span className="strong" style={{ color: "var(--db-ink)" }}>Lượt {idx + 1}</span>
                              <span>· {dinhDangGioVn(t.ts_utc)}</span>
                              <span>· {nhanNhanh(t.route)}</span>
                            </div>
                            <span className={tagClass(st.tone)}>{st.label}</span>
                          </div>

                          <div className="db-turn-body">
                            <div className="db-bubble-user">{t.user_query || "(Không có nội dung câu hỏi)"}</div>
                            <div className="db-bubble-ai">{t.assistant_answer || "(Chưa có nội dung trả lời)"}</div>

                            <div className="db-turn-chips">
                              <div className="db-row-badges db-muted db-num">
                                <span>{dinhDangMs(t.total_ms)}</span>
                                {t.first_text_ms != null && <span>· chữ đầu {dinhDangMs(t.first_text_ms)}</span>}
                                <span>· {dinhDangUsd(t.usd)}</span>
                                {t.feedback === "up" && <span className="db-tag is-ok">Hài lòng</span>}
                                {t.feedback === "down" && <span className="db-tag is-err">Chưa hài lòng</span>}
                              </div>
                              <button
                                type="button"
                                className="db-btn db-btn-xs"
                                aria-expanded={isExpanded}
                                onClick={() => {
                                  setExpandedTurnId(isExpanded ? null : t.turn_id);
                                  setSelectedSpanId(null);
                                }}
                              >
                                {isExpanded ? "Thu gọn kỹ thuật" : "Chi tiết kỹ thuật"}
                                <ChevronDown
                                  size={13}
                                  style={{ transform: isExpanded ? "rotate(180deg)" : "none", transition: "transform 120ms ease" }}
                                  aria-hidden="true"
                                />
                              </button>
                            </div>
                          </div>

                          {isExpanded && (
                            <div className="db-turn-tech">
                              <TraceTechDetails
                                trace={t}
                                selectedSpanId={selectedSpanId}
                                onSelectSpan={setSelectedSpanId}
                                compact
                              />
                            </div>
                          )}
                        </article>
                      );
                    })}
                  </div>
                )}
              </>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
