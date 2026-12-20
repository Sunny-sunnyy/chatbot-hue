import { useMemo, useState } from "react";
import { dinhDangGiay, dinhDangNgayVn, dinhDangSo, dinhDangUsdNgan } from "./studioApi.js";

function VolumeUsdSvg({ daysAsc, activeIdx, onHover }) {
  const w = 920;
  const h = 216;
  const pad = { top: 24, right: 54, bottom: 28, left: 44 };
  const plotW = w - pad.left - pad.right;
  const plotH = h - pad.top - pad.bottom;

  const isSingle = daysAsc.length === 1;
  const maxTurns = Math.max(1, ...daysAsc.map(d => Number(d.luot || 0)));
  const maxUsd = Math.max(0.0001, ...daysAsc.map(d => Number(d.usd || 0)));
  const step = plotW / Math.max(1, daysAsc.length);
  const barW = isSingle ? Math.min(72, plotW * 0.14) : Math.min(34, Math.max(8, step * 0.56));
  const labelEvery = Math.max(1, Math.ceil(daysAsc.length / 8));

  const cxAt = i => pad.left + step * i + step / 2;
  const yUsdAt = val => pad.top + plotH - (Number(val || 0) / maxUsd) * plotH;

  const linePts = daysAsc.map((d, i) => `${cxAt(i).toFixed(1)},${yUsdAt(d.usd).toFixed(1)}`).join(" ");

  return (
    <svg className="db-chart-svg" viewBox={`0 0 ${w} ${h}`} role="img" aria-label="Biểu đồ lượt hỏi và chi phí theo ngày">
      {[0, 0.5, 1].map(t => {
        const y = pad.top + plotH * (1 - t);
        return (
          <g key={t}>
            <line x1={pad.left} y1={y} x2={w - pad.right} y2={y} className="db-chart-grid" />
            <text x={pad.left - 8} y={y + 4} textAnchor="end" className="db-chart-axis">
              {Math.round(maxTurns * t)}
            </text>
            <text x={w - pad.right + 8} y={y + 4} textAnchor="start" className="db-chart-axis is-accent">
              {dinhDangUsdNgan(maxUsd * t)}
            </text>
          </g>
        );
      })}

      {daysAsc.map((d, i) => {
        const luot = Number(d.luot || 0);
        const loi = Math.min(luot, Number(d.loi || 0));
        const ok = Math.max(0, luot - loi);
        const cx = cxAt(i);
        const x = cx - barW / 2;
        const hOk = (ok / maxTurns) * plotH;
        const hLoi = (loi / maxTurns) * plotH;
        const yOk = pad.top + plotH - hOk;
        const yLoi = yOk - hLoi;
        const showX = isSingle || i === 0 || i === daysAsc.length - 1 || i % labelEvery === 0;
        const hovered = activeIdx === i;

        return (
          <g
            key={d.ngay || i}
            onMouseEnter={() => onHover(i)}
            onMouseLeave={() => onHover(null)}
            style={{ cursor: "default" }}
          >
            <rect x={pad.left + step * i} y={pad.top} width={step} height={plotH} fill="transparent" />
            {hOk > 0 && (
              <rect
                x={x}
                y={yOk}
                width={barW}
                height={hOk}
                rx="3"
                fill="var(--db-bar-1)"
                opacity={hovered ? 1 : 0.86}
              />
            )}
            {hLoi > 0 && (
              <rect x={x} y={yLoi} width={barW} height={hLoi} rx="2" fill="var(--db-err)" />
            )}
            {(isSingle || hovered) && (
              <text x={cx} y={Math.max(13, yLoi - 6)} textAnchor="middle" className="db-chart-val-lbl">
                {dinhDangSo(luot)} lượt
              </text>
            )}
            {showX && (
              <text x={cx} y={h - 8} textAnchor="middle" className="db-chart-axis">
                {dinhDangNgayVn(d.ngay)}
              </text>
            )}
          </g>
        );
      })}

      {daysAsc.length > 1 && (
        <polyline
          fill="none"
          stroke="var(--db-accent)"
          strokeWidth="2.2"
          strokeLinejoin="round"
          strokeLinecap="round"
          points={linePts}
        />
      )}

      {daysAsc.map((d, i) => (
        <circle
          key={`pt-${d.ngay || i}`}
          cx={cxAt(i)}
          cy={yUsdAt(d.usd)}
          r={activeIdx === i ? 4.5 : 3.2}
          fill="var(--db-surface)"
          stroke="var(--db-accent)"
          strokeWidth="2"
        />
      ))}
    </svg>
  );
}

function LatencySvg({ daysAsc, activeIdx, onHover }) {
  const w = 920;
  const h = 216;
  const pad = { top: 24, right: 24, bottom: 28, left: 44 };
  const plotW = w - pad.left - pad.right;
  const plotH = h - pad.top - pad.bottom;

  const isSingle = daysAsc.length === 1;
  const maxVal = Math.max(
    4000,
    ...daysAsc.map(d => Math.max(Number(d.p95_ms || 0), Number(d.p50_ms || 0))),
  );
  const yMax = Math.ceil(maxVal / 2000) * 2000;
  const step = daysAsc.length > 1 ? plotW / (daysAsc.length - 1) : plotW;
  const xAt = i => (daysAsc.length > 1 ? pad.left + step * i : pad.left + plotW / 2);
  const yAt = ms => pad.top + plotH - (Math.max(0, ms) / yMax) * plotH;
  const labelEvery = Math.max(1, Math.ceil(daysAsc.length / 8));

  const pathOf = key =>
    daysAsc
      .map((d, i) => (typeof d[key] === "number" ? `${xAt(i).toFixed(1)},${yAt(d[key]).toFixed(1)}` : null))
      .filter(Boolean)
      .join(" ");

  return (
    <svg className="db-chart-svg" viewBox={`0 0 ${w} ${h}`} role="img" aria-label="Biểu đồ tốc độ phản hồi p50 và p95 theo ngày">
      {[0, 0.5, 1].map(t => {
        const y = pad.top + plotH * (1 - t);
        return (
          <g key={t}>
            <line x1={pad.left} y1={y} x2={w - pad.right} y2={y} className="db-chart-grid" />
            <text x={pad.left - 8} y={y + 4} textAnchor="end" className="db-chart-axis">
              {((yMax * t) / 1000).toFixed(0)} s
            </text>
          </g>
        );
      })}

      {isSingle && (() => {
        const d = daysAsc[0];
        const cx = xAt(0);
        const bars = [
          { label: "Trung vị (p50)", ms: d.p50_ms, fill: "var(--db-accent)", dx: -52 },
          { label: "Chậm nhất (p95)", ms: d.p95_ms, fill: "var(--db-bar-2)", dx: 52 },
        ].filter(b => typeof b.ms === "number");
        return bars.map(b => {
          const bh = Math.max(3, (b.ms / yMax) * plotH);
          const by = pad.top + plotH - bh;
          return (
            <g key={b.label}>
              <rect x={cx + b.dx - 28} y={by} width="56" height={bh} rx="3" fill={b.fill} />
              <text x={cx + b.dx} y={Math.max(13, by - 6)} textAnchor="middle" className="db-chart-val-lbl">
                {dinhDangGiay(b.ms)} s
              </text>
              <text x={cx + b.dx} y={h - 8} textAnchor="middle" className="db-chart-axis">
                {b.label} ({dinhDangNgayVn(d.ngay)})
              </text>
            </g>
          );
        });
      })()}

      {!isSingle && (
        <>
          <polyline fill="none" stroke="var(--db-bar-2)" strokeWidth="2" strokeLinejoin="round" points={pathOf("p95_ms")} />
          <polyline fill="none" stroke="var(--db-accent)" strokeWidth="2.3" strokeLinejoin="round" points={pathOf("p50_ms")} />
          {daysAsc.map((d, i) => {
            const cx = xAt(i);
            const showX = i === 0 || i === daysAsc.length - 1 || i % labelEvery === 0;
            const hovered = activeIdx === i;
            return (
              <g key={d.ngay || i} onMouseEnter={() => onHover(i)} onMouseLeave={() => onHover(null)}>
                <rect x={cx - step / 2} y={pad.top} width={step} height={plotH} fill="transparent" />
                {typeof d.p95_ms === "number" && (
                  <circle cx={cx} cy={yAt(d.p95_ms)} r={hovered ? 4.5 : 2.8} fill="var(--db-surface)" stroke="var(--db-bar-2)" strokeWidth="2" />
                )}
                {typeof d.p50_ms === "number" && (
                  <circle cx={cx} cy={yAt(d.p50_ms)} r={hovered ? 4.5 : 3.2} fill="var(--db-surface)" stroke="var(--db-accent)" strokeWidth="2" />
                )}
                {showX && (
                  <text x={cx} y={h - 8} textAnchor="middle" className="db-chart-axis">
                    {dinhDangNgayVn(d.ngay)}
                  </text>
                )}
              </g>
            );
          })}
        </>
      )}
    </svg>
  );
}

export default function LlmChartsSvg({ ngay, sourceLabel }) {
  const [mode, setMode] = useState("volume");
  const [hoverIdx, setHoverIdx] = useState(null);

  const daysAsc = useMemo(
    () => [...(Array.isArray(ngay) ? ngay : [])].sort((a, b) => String(a.ngay || "").localeCompare(String(b.ngay || ""))),
    [ngay],
  );

  const active = hoverIdx != null ? daysAsc[hoverIdx] : null;
  const subText = active
    ? mode === "volume"
      ? `${dinhDangNgayVn(active.ngay)} · ${dinhDangSo(active.luot)} lượt · ${dinhDangSo(active.loi || 0)} lỗi · ${dinhDangUsdNgan(active.usd)}`
      : `${dinhDangNgayVn(active.ngay)} · p50: ${dinhDangGiay(active.p50_ms)} s · p95: ${dinhDangGiay(active.p95_ms)} s`
    : daysAsc.length === 1
      ? `Chỉ có 1 ngày dữ liệu (${dinhDangNgayVn(daysAsc[0].ngay)}) trong ${sourceLabel}`
      : `Di chuột lên từng ngày để xem chi tiết · Nguồn: ${sourceLabel}`;

  return (
    <section className="db-panel" aria-label="Biểu đồ theo ngày">
      <div className="db-panel-head">
        <div>
          <h2 className="db-panel-h">
            {mode === "volume" ? "Lượt hỏi & chi phí theo ngày" : "Tốc độ phản hồi (p50 / p95)"}
          </h2>
          <span className="db-muted db-num">{subText}</span>
        </div>
        <div className="db-seg" role="group" aria-label="Chọn loại biểu đồ">
          <button
            type="button"
            aria-pressed={mode === "volume"}
            onClick={() => {
              setMode("volume");
              setHoverIdx(null);
            }}
          >
            Lượt hỏi &amp; chi phí
          </button>
          <button
            type="button"
            aria-pressed={mode === "latency"}
            onClick={() => {
              setMode("latency");
              setHoverIdx(null);
            }}
          >
            Tốc độ (p50 / p95)
          </button>
        </div>
      </div>

      {daysAsc.length === 0 ? (
        <p className="db-empty">Chưa có dữ liệu theo ngày trong khung thời gian đang chọn.</p>
      ) : (
        <div className="db-chart-wrap">
          {mode === "volume" ? (
            <VolumeUsdSvg daysAsc={daysAsc} activeIdx={hoverIdx} onHover={setHoverIdx} />
          ) : (
            <LatencySvg daysAsc={daysAsc} activeIdx={hoverIdx} onHover={setHoverIdx} />
          )}
          <div className="db-chart-legend">
            {mode === "volume" ? (
              <>
                <span className="db-leg-item"><i className="db-leg-dot" style={{ background: "var(--db-bar-1)" }} />Lượt thành công</span>
                <span className="db-leg-item"><i className="db-leg-dot" style={{ background: "var(--db-err)" }} />Lượt lỗi</span>
                <span className="db-leg-item"><i className="db-leg-sw" style={{ background: "var(--db-accent)" }} />Chi phí (USD)</span>
              </>
            ) : (
              <>
                <span className="db-leg-item"><i className="db-leg-sw" style={{ background: "var(--db-accent)" }} />Trung vị (p50)</span>
                <span className="db-leg-item"><i className="db-leg-sw" style={{ background: "var(--db-bar-2)" }} />95% lượt nhanh hơn mức này (p95)</span>
              </>
            )}
          </div>
        </div>
      )}
    </section>
  );
}
