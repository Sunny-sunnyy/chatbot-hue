import { useMemo, useState } from "react";
import { dinhDangGiay, dinhDangMs, dinhDangNgayVn, dinhDangSo, dinhDangUsd } from "./studioApi.js";

const STAGE_ITEMS = [
  { key: "router_ms", label: "Router", color: "var(--stu-sp-router)" },
  { key: "retriever_ms", label: "Qdrant", color: "var(--stu-sp-retriever)" },
  { key: "reranker_ms", label: "Rerank INT8", color: "var(--stu-sp-reranker)" },
  { key: "planner_ms", label: "CP-SAT", color: "var(--stu-sp-planner)" },
  { key: "web_search_ms", label: "Web A2a", color: "var(--stu-sp-web)" },
  { key: "llm_ms", label: "LLM", color: "var(--stu-sp-llm)" },
  { key: "guardrail_ms", label: "Guardrail", color: "var(--stu-sp-guardrail)" },
];

function TrafficUsdChart({ daysAsc }) {
  const [hoverIdx, setHoverIdx] = useState(null);
  const w = 520;
  const h = 196;
  const pad = { top: 18, right: 44, bottom: 28, left: 36 };
  const plotW = w - pad.left - pad.right;
  const plotH = h - pad.top - pad.bottom;

  const maxTurns = Math.max(1, ...daysAsc.map(d => Number(d.luot || 0)));
  const maxUsd = Math.max(0.0001, ...daysAsc.map(d => Number(d.usd || 0)));
  const step = plotW / Math.max(1, daysAsc.length);
  const barW = Math.min(28, Math.max(8, step * 0.56));

  const linePoints = daysAsc.map((d, i) => {
    const cx = pad.left + step * i + step / 2;
    const cy = pad.top + plotH - (Number(d.usd || 0) / maxUsd) * plotH;
    return `${cx.toFixed(1)},${cy.toFixed(1)}`;
  }).join(" ");

  const active = hoverIdx != null ? daysAsc[hoverIdx] : null;
  const labelEvery = Math.max(1, Math.ceil(daysAsc.length / 7));

  return (
    <div className="stu-chart-card">
      <div className="stu-chart-head">
        <div>
          <h3 className="stu-chart-title">Lưu lượng &amp; Chi phí theo ngày</h3>
          <p className="stu-chart-sub">
            {active
              ? `${dinhDangNgayVn(active.ngay)} · ${dinhDangSo(active.luot)} lượt (Web: ${dinhDangSo(active.web)}, Lỗi: ${dinhDangSo(active.loi)}) · ${dinhDangUsd(active.usd)}`
              : "Di chuột lên cột để xem chi tiết từng ngày"}
          </p>
        </div>
        <div className="stu-legend">
          <span><i className="stu-lg-dot" style={{ background: "var(--jade)" }} />Kho</span>
          <span><i className="stu-lg-dot" style={{ background: "var(--stu-sp-web)" }} />Web</span>
          <span><i className="stu-lg-dot" style={{ background: "var(--error)" }} />Lỗi</span>
          <span><i className="stu-lg-line" style={{ background: "var(--accent)" }} />USD</span>
        </div>
      </div>

      {daysAsc.length === 0 ? (
        <p className="stu-empty">Chưa có dữ liệu theo ngày.</p>
      ) : (
        <svg className="stu-svg" viewBox={`0 0 ${w} ${h}`} role="img" aria-label="Biểu đồ lưu lượng lượt hỏi và chi phí USD theo ngày">
          {[0, 0.5, 1].map(t => {
            const y = pad.top + plotH * (1 - t);
            return (
              <g key={t}>
                <line x1={pad.left} y1={y} x2={w - pad.right} y2={y} className="stu-svg-grid" />
                <text x={pad.left - 6} y={y + 4} textAnchor="end" className="stu-svg-axis">
                  {Math.round(maxTurns * t)}
                </text>
                <text x={w - pad.right + 6} y={y + 4} textAnchor="start" className="stu-svg-axis is-accent">
                  ${(maxUsd * t).toFixed(maxUsd >= 0.1 ? 2 : 3)}
                </text>
              </g>
            );
          })}

          {daysAsc.map((d, i) => {
            const luot = Number(d.luot || 0);
            const web = Math.min(luot, Number(d.web || 0));
            const loi = Math.min(Math.max(0, luot - web), Number(d.loi || 0));
            const kho = Math.max(0, luot - web - loi);
            const x = pad.left + step * i + (step - barW) / 2;
            const hKho = (kho / maxTurns) * plotH;
            const hWeb = (web / maxTurns) * plotH;
            const hLoi = (loi / maxTurns) * plotH;
            const yKho = pad.top + plotH - hKho;
            const yWeb = yKho - hWeb;
            const yLoi = yWeb - hLoi;
            const cx = pad.left + step * i + step / 2;
            const showX = i === 0 || i === daysAsc.length - 1 || i % labelEvery === 0;
            return (
              <g
                key={d.ngay}
                className={hoverIdx === i ? "stu-svg-col is-hover" : "stu-svg-col"}
                onMouseEnter={() => setHoverIdx(i)}
                onMouseLeave={() => setHoverIdx(null)}
              >
                <rect x={pad.left + step * i} y={pad.top} width={step} height={plotH} fill="transparent" />
                {hKho > 0 && <rect x={x} y={yKho} width={barW} height={hKho} rx="2" fill="var(--jade)" opacity={hoverIdx === i ? 1 : 0.85} />}
                {hWeb > 0 && <rect x={x} y={yWeb} width={barW} height={hWeb} rx="2" fill="var(--stu-sp-web)" opacity={hoverIdx === i ? 1 : 0.9} />}
                {hLoi > 0 && <rect x={x} y={yLoi} width={barW} height={hLoi} rx="2" fill="var(--error)" />}
                {showX && (
                  <text x={cx} y={h - 8} textAnchor="middle" className="stu-svg-axis">
                    {dinhDangNgayVn(d.ngay)}
                  </text>
                )}
              </g>
            );
          })}

          {daysAsc.length > 1 && (
            <polyline fill="none" stroke="var(--accent)" strokeWidth="2.2" strokeLinejoin="round" strokeLinecap="round" points={linePoints} />
          )}
          {daysAsc.map((d, i) => {
            const cx = pad.left + step * i + step / 2;
            const cy = pad.top + plotH - (Number(d.usd || 0) / maxUsd) * plotH;
            return (
              <circle
                key={`usd-${d.ngay}`}
                cx={cx}
                cy={cy}
                r={hoverIdx === i ? 4.5 : 3}
                fill="var(--bg-surface)"
                stroke="var(--accent)"
                strokeWidth="2"
              />
            );
          })}
        </svg>
      )}
    </div>
  );
}

function LatencyTtftChart({ daysAsc, tongTtftMs }) {
  const [hoverIdx, setHoverIdx] = useState(null);
  const w = 520;
  const h = 196;
  const pad = { top: 18, right: 18, bottom: 28, left: 42 };
  const plotW = w - pad.left - pad.right;
  const plotH = h - pad.top - pad.bottom;

  const sloWebMs = 11500;
  const maxVal = Math.max(
    sloWebMs,
    ...daysAsc.map(d => Math.max(Number(d.p95_ms || 0), Number(d.p50_ms || 0), Number(d.p50_first_text_ms || 0))),
    Number(tongTtftMs || 0),
  );
  const yMax = Math.ceil(maxVal / 2000) * 2000;
  const step = daysAsc.length > 1 ? plotW / (daysAsc.length - 1) : plotW / 2;
  const xAt = i => (daysAsc.length > 1 ? pad.left + step * i : pad.left + plotW / 2);
  const yAt = ms => pad.top + plotH - (Math.max(0, ms) / yMax) * plotH;

  const pathOf = key =>
    daysAsc
      .map((d, i) => (typeof d[key] === "number" ? `${xAt(i).toFixed(1)},${yAt(d[key]).toFixed(1)}` : null))
      .filter(Boolean)
      .join(" ");

  const hasDailyTtft = daysAsc.some(d => typeof d.p50_first_text_ms === "number");
  const active = hoverIdx != null ? daysAsc[hoverIdx] : null;
  const labelEvery = Math.max(1, Math.ceil(daysAsc.length / 7));

  return (
    <div className="stu-chart-card">
      <div className="stu-chart-head">
        <div>
          <h3 className="stu-chart-title">Độ trễ p50 / p95 &amp; Chữ đầu (TTFT)</h3>
          <p className="stu-chart-sub">
            {active
              ? `${dinhDangNgayVn(active.ngay)} · p50: ${dinhDangGiay(active.p50_ms)}s · p95: ${dinhDangGiay(active.p95_ms)}s${active.p50_first_text_ms != null ? ` · TTFT: ${dinhDangGiay(active.p50_first_text_ms)}s` : ""}`
              : `Mốc SLO web: 11,5s · TTFT p50 tổng: ${dinhDangGiay(tongTtftMs)}s`}
          </p>
        </div>
        <div className="stu-legend">
          <span><i className="stu-lg-line" style={{ background: "var(--coral)" }} />p95</span>
          <span><i className="stu-lg-line" style={{ background: "var(--accent)" }} />p50</span>
          <span><i className="stu-lg-line" style={{ background: "var(--jade)" }} />TTFT</span>
        </div>
      </div>

      {daysAsc.length === 0 ? (
        <p className="stu-empty">Chưa có dữ liệu độ trễ.</p>
      ) : (
        <svg className="stu-svg" viewBox={`0 0 ${w} ${h}`} role="img" aria-label="Biểu đồ độ trễ p50, p95 và thời gian chữ đầu TTFT">
          {[0, 0.5, 1].map(t => {
            const y = pad.top + plotH * (1 - t);
            return (
              <g key={t}>
                <line x1={pad.left} y1={y} x2={w - pad.right} y2={y} className="stu-svg-grid" />
                <text x={pad.left - 6} y={y + 4} textAnchor="end" className="stu-svg-axis">
                  {((yMax * t) / 1000).toFixed(0)}s
                </text>
              </g>
            );
          })}

          <line
            x1={pad.left}
            y1={yAt(sloWebMs)}
            x2={w - pad.right}
            y2={yAt(sloWebMs)}
            stroke="var(--error)"
            strokeWidth="1.2"
            strokeDasharray="4 4"
            opacity="0.7"
          />
          <text x={w - pad.right - 2} y={yAt(sloWebMs) - 4} textAnchor="end" className="stu-svg-axis is-err">
            SLO web 11,5s
          </text>

          {!hasDailyTtft && typeof tongTtftMs === "number" && tongTtftMs > 0 && (
            <>
              <line
                x1={pad.left}
                y1={yAt(tongTtftMs)}
                x2={w - pad.right}
                y2={yAt(tongTtftMs)}
                stroke="var(--jade)"
                strokeWidth="1.6"
                strokeDasharray="5 3"
              />
              <text x={pad.left + 4} y={yAt(tongTtftMs) - 4} textAnchor="start" className="stu-svg-axis is-ok">
                TTFT p50 ({dinhDangGiay(tongTtftMs)}s)
              </text>
            </>
          )}

          {daysAsc.length > 1 && (
            <>
              <polyline fill="none" stroke="var(--coral)" strokeWidth="2.2" strokeLinejoin="round" points={pathOf("p95_ms")} />
              <polyline fill="none" stroke="var(--accent)" strokeWidth="2.2" strokeLinejoin="round" points={pathOf("p50_ms")} />
              {hasDailyTtft && (
                <polyline fill="none" stroke="var(--jade)" strokeWidth="2" strokeLinejoin="round" points={pathOf("p50_first_text_ms")} />
              )}
            </>
          )}

          {daysAsc.map((d, i) => {
            const cx = xAt(i);
            const showX = i === 0 || i === daysAsc.length - 1 || i % labelEvery === 0;
            const bandW = daysAsc.length > 1 ? step : plotW;
            return (
              <g
                key={d.ngay}
                onMouseEnter={() => setHoverIdx(i)}
                onMouseLeave={() => setHoverIdx(null)}
              >
                <rect x={cx - bandW / 2} y={pad.top} width={bandW} height={plotH} fill="transparent" />
                {typeof d.p95_ms === "number" && (
                  <circle cx={cx} cy={yAt(d.p95_ms)} r={hoverIdx === i ? 4.5 : 3} fill="var(--bg-surface)" stroke="var(--coral)" strokeWidth="2" />
                )}
                {typeof d.p50_ms === "number" && (
                  <circle cx={cx} cy={yAt(d.p50_ms)} r={hoverIdx === i ? 4.5 : 3} fill="var(--bg-surface)" stroke="var(--accent)" strokeWidth="2" />
                )}
                {typeof d.p50_first_text_ms === "number" && (
                  <circle cx={cx} cy={yAt(d.p50_first_text_ms)} r={hoverIdx === i ? 4 : 2.6} fill="var(--bg-surface)" stroke="var(--jade)" strokeWidth="2" />
                )}
                {showX && (
                  <text x={cx} y={h - 8} textAnchor="middle" className="stu-svg-axis">
                    {dinhDangNgayVn(d.ngay)}
                  </text>
                )}
              </g>
            );
          })}
        </svg>
      )}
    </div>
  );
}

function RouteAndStageChart({ routes, stageAvg }) {
  const topRoutes = useMemo(
    () => [...routes].sort((a, b) => (b.luot || 0) - (a.luot || 0)).slice(0, 6),
    [routes],
  );
  const maxRoute = Math.max(1, ...topRoutes.map(r => Number(r.luot || 0)));
  const totalRouteTurns = topRoutes.reduce((s, r) => s + Number(r.luot || 0), 0) || 1;

  const stages = useMemo(() => {
    if (!stageAvg) return [];
    return STAGE_ITEMS
      .map(s => ({ ...s, ms: typeof stageAvg[s.key] === "number" && stageAvg[s.key] > 0 ? stageAvg[s.key] : 0 }))
      .filter(s => s.ms > 0);
  }, [stageAvg]);
  const totalStageMs = stages.reduce((s, x) => s + x.ms, 0);

  return (
    <div className="stu-chart-card stu-chart-wide">
      <div className="stu-chart-split">
        <div className="stu-chart-col">
          <h3 className="stu-chart-title">Phân bố nhánh xử lý (route)</h3>
          {topRoutes.length === 0 ? (
            <p className="stu-empty">Chưa có dữ liệu nhánh xử lý.</p>
          ) : (
            <div className="stu-hbar-list">
              {topRoutes.map(r => {
                const pct = Math.round(((r.luot || 0) / maxRoute) * 100);
                const share = (((r.luot || 0) / totalRouteTurns) * 100).toFixed(0);
                return (
                  <div key={r.route} className="stu-hbar-row">
                    <div className="stu-hbar-meta">
                      <span className="td-sha">{r.route}</span>
                      <span>
                        <b>{dinhDangSo(r.luot)}</b> ({share}%) · p50 {dinhDangGiay(r.p50_ms)}s
                      </span>
                    </div>
                    <svg className="stu-hbar-svg" viewBox="0 0 240 8" preserveAspectRatio="none" aria-hidden="true">
                      <rect x="0" y="0" width="240" height="8" rx="4" fill="var(--surface-subtle)" />
                      <rect x="0" y="0" width={Math.max(4, (pct / 100) * 240)} height="8" rx="4" fill="var(--accent)" />
                    </svg>
                  </div>
                );
              })}
            </div>
          )}
        </div>

        <div className="stu-chart-col">
          <div className="stu-chart-head-inline">
            <h3 className="stu-chart-title">Phân rã độ trễ trung bình từng chặng</h3>
            {stageAvg?.sample_count > 0 && (
              <span className="stu-card-meta">Trung bình {dinhDangSo(stageAvg.sample_count)} lượt RAM</span>
            )}
          </div>
          {totalStageMs <= 0 ? (
            <p className="stu-empty">Chưa có lượt chat nào trong RAM ring-buffer để tính tỷ trọng từng chặng.</p>
          ) : (
            <>
              <svg className="stu-stage-svg" viewBox="0 0 400 28" role="img" aria-label="Thanh phân rã tỷ trọng thời gian từng chặng xử lý">
                {(() => {
                  let xCursor = 0;
                  return stages.map(st => {
                    const segW = Math.max(4, (st.ms / totalStageMs) * 400);
                    const x = xCursor;
                    xCursor += segW;
                    return (
                      <rect
                        key={st.key}
                        x={x}
                        y="2"
                        width={Math.min(segW, Math.max(0, 400 - x))}
                        height="24"
                        fill={st.color}
                      >
                        <title>{`${st.label}: ${dinhDangMs(st.ms)} (${((st.ms / totalStageMs) * 100).toFixed(1)}%)`}</title>
                      </rect>
                    );
                  });
                })()}
              </svg>
              <div className="stu-stage-legend">
                {stages.map(st => (
                  <div key={st.key} className="stu-stage-pill">
                    <i className="stu-lg-dot" style={{ background: st.color }} />
                    <span>{st.label}</span>
                    <b>{dinhDangMs(st.ms)}</b>
                    <small>{((st.ms / totalStageMs) * 100).toFixed(0)}%</small>
                  </div>
                ))}
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
}

export default function LlmChartsSvg({ ngayLlm, routes, tong, stageAvg }) {
  const daysAsc = useMemo(
    () => [...ngayLlm].sort((a, b) => String(a.ngay || "").localeCompare(String(b.ngay || ""))),
    [ngayLlm],
  );

  return (
    <section className="stu-charts-grid" aria-label="Biểu đồ trực quan sức khỏe LLM">
      <TrafficUsdChart daysAsc={daysAsc} />
      <LatencyTtftChart daysAsc={daysAsc} tongTtftMs={tong?.p50_first_text_ms} />
      <RouteAndStageChart routes={routes} stageAvg={stageAvg} />
    </section>
  );
}
