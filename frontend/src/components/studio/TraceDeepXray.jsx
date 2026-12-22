import { useEffect, useMemo, useState } from "react";
import { Check, ChevronDown, Copy, RotateCcw } from "lucide-react";
import {
  dinhDangMs,
  dinhDangSo,
  dinhDangUsd,
  nhanNhanh,
} from "./studioApi.js";

const SEGMENT_COLORS = [
  "var(--db-seg-0)",
  "var(--db-seg-1)",
  "var(--db-seg-2)",
  "var(--db-seg-3)",
  "var(--db-seg-4)",
  "var(--db-seg-5)",
];

function safeStringify(val) {
  if (val === null || val === undefined) return "";
  if (typeof val === "string") return val;
  try {
    return JSON.stringify(val, null, 2);
  } catch {
    return String(val);
  }
}

function formatProviderShort(provider) {
  if (!provider) return "–";
  const p = String(provider).toLowerCase();
  if (p === "openai") return "OpenAI";
  if (p === "openrouter") return "OpenRouter";
  if (p === "bedrock") return "AWS Bedrock";
  return String(provider);
}

function formatEffortShort(val) {
  if (val === null || val === undefined || val === "") return "–";
  const s = String(val).toLowerCase();
  if (s === "none" || s === "off") return "Tắt";
  if (s === "low") return "Thấp (low)";
  if (s === "medium") return "Vừa (medium)";
  if (s === "high") return "Cao (high)";
  return String(val);
}

function statusTone(status) {
  const s = String(status || "").toLowerCase();
  if (["ok", "pass", "passed", "success", "done", "allow", "allowed", "clean"].includes(s)) return "ok";
  if (["error", "err", "fail", "failed", "block", "blocked", "reject", "rejected", "timeout", "loi"].includes(s)) return "err";
  if (["warn", "warning", "skip", "skipped", "triggered", "partial", "empty", "miss", "fallback"].includes(s)) return "warn";
  return "neutral";
}

function tagCls(tone) {
  if (tone === "ok") return "db-tag is-ok";
  if (tone === "warn") return "db-tag is-warn";
  if (tone === "err") return "db-tag is-err";
  return "db-tag";
}

function formatPctVi(pct) {
  if (typeof pct !== "number" || !Number.isFinite(pct)) return "–";
  return `${pct.toFixed(1).replace(".", ",")}%`;
}

async function copyTextSafe(text) {
  const str = String(text ?? "");
  if (navigator.clipboard && typeof navigator.clipboard.writeText === "function") {
    await navigator.clipboard.writeText(str);
    return;
  }
  const el = document.createElement("textarea");
  el.value = str;
  el.setAttribute("readonly", "");
  el.style.position = "fixed";
  el.style.top = "-9999px";
  document.body.appendChild(el);
  el.select();
  document.execCommand("copy");
  el.remove();
}

function CopyBlockButton({ text, label = "Chép" }) {
  const [copied, setCopied] = useState(false);

  async function handleCopy() {
    if (!text) return;
    try {
      await copyTextSafe(text);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1600);
    } catch {
      setCopied(false);
    }
  }

  return (
    <button
      type="button"
      className="db-btn db-btn-xs"
      onClick={handleCopy}
      disabled={!text}
      title={copied ? "Đã chép vào bộ nhớ tạm" : `Chép ${label.toLowerCase()}`}
    >
      {copied ? <Check size={12} aria-hidden="true" /> : <Copy size={12} aria-hidden="true" />}
      <span>{copied ? "Đã chép" : label}</span>
    </button>
  );
}

/* ===== 1. Phân bổ ngữ cảnh (Context Budget) ===== */
function ContextBudgetSection({ budget, noLlmCalls = false }) {
  if (!budget || typeof budget !== "object") return null;
  const segments = Array.isArray(budget.segments) ? budget.segments : [];
  const totalIn = typeof budget.total_input_tokens === "number" ? budget.total_input_tokens : 0;
  const cachedTok = typeof budget.cached_tokens === "number" ? budget.cached_tokens : 0;
  const dungLaiDapAn = noLlmCalls || totalIn === 0;
  const cacheHitPct = dungLaiDapAn
    ? null
    : (typeof budget.cache_hit_pct === "number"
      ? budget.cache_hit_pct
      : (cachedTok / totalIn) * 100);

  if (segments.length === 0 && totalIn === 0 && typeof budget.cache_hit_pct !== "number") return null;

  const totalPctSum = segments.reduce((acc, s) => acc + Math.max(0, Number(s?.pct || 0)), 0) || 100;

  return (
    <section className="db-panel" aria-label="Phân bổ ngữ cảnh (Context Budget)">
      <div className="db-panel-head">
        <div className="db-row-badges">
          <h3 className="db-panel-h">Phân bổ ngữ cảnh (Context Budget)</h3>
          {dungLaiDapAn ? (
            <span className={tagCls("neutral")}>
              N/A (Dùng lại đáp án)
            </span>
          ) : cacheHitPct !== null && (
            <span className={tagCls(cacheHitPct >= 40 ? "ok" : cacheHitPct > 0 ? "warn" : "neutral")}>
              Cache hit {formatPctVi(cacheHitPct)}
            </span>
          )}
        </div>
        <span className="db-muted db-num">
          Tổng đầu vào: <b style={{ color: "var(--db-ink)" }}>{dinhDangSo(totalIn)}</b> token
          {cachedTok > 0 ? ` · Đệm: ${dinhDangSo(cachedTok)}` : ""}
        </span>
      </div>

      {segments.length > 0 && (
        <>
          <div className="db-cb-bar" role="img" aria-label="Thanh tỷ lệ phân bổ token đầu vào">
            {segments.map((seg, idx) => {
              const rawPct = Math.max(0, Number(seg?.pct || 0));
              if (rawPct <= 0) return null;
              const widthPct = (rawPct / totalPctSum) * 100;
              return (
                <div
                  key={seg.key || idx}
                  className="db-cb-seg"
                  style={{
                    width: `${Math.max(1.2, widthPct).toFixed(2)}%`,
                    backgroundColor: SEGMENT_COLORS[idx % SEGMENT_COLORS.length],
                  }}
                  title={`${seg.label || seg.key}: ${dinhDangSo(seg.est_tokens || 0)} token (${formatPctVi(rawPct)})`}
                />
              );
            })}
          </div>

          <div className="db-cb-legend">
            {segments.map((seg, idx) => (
              <span key={seg.key || idx} className="db-leg-item db-num">
                <span
                  className="db-leg-dot"
                  style={{ backgroundColor: SEGMENT_COLORS[idx % SEGMENT_COLORS.length] }}
                />
                <span>{seg.label || seg.key}</span>
                <b style={{ color: "var(--db-ink)" }}>{formatPctVi(Number(seg.pct || 0))}</b>
              </span>
            ))}
          </div>

          <div className="db-table-scroll" style={{ marginTop: 10 }}>
            <table className="db-table">
              <thead>
                <tr>
                  <th>Thành phần</th>
                  <th className="r">Ký tự</th>
                  <th className="r">Ước tính token</th>
                  <th className="r">Tỷ lệ</th>
                </tr>
              </thead>
              <tbody>
                {segments.map((seg, idx) => (
                  <tr key={seg.key || idx}>
                    <td>
                      <span className="db-cb-cell-lbl">
                        <span
                          className="db-leg-dot"
                          style={{ backgroundColor: SEGMENT_COLORS[idx % SEGMENT_COLORS.length] }}
                        />
                        <span className="strong">{seg.label || seg.key || `Phần ${idx + 1}`}</span>
                      </span>
                    </td>
                    <td className="r">{dinhDangSo(seg.chars || 0)}</td>
                    <td className="r">{dinhDangSo(seg.est_tokens || 0)}</td>
                    <td className="r">{formatPctVi(Number(seg.pct || 0))}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </section>
  );
}

/* ===== 2. Kiểm toán quyết định (Decision Audit) ===== */
function DecisionAuditSection({ audit }) {
  if (!audit || typeof audit !== "object") return null;
  const webGate = audit.web_gate && typeof audit.web_gate === "object" ? audit.web_gate : null;
  const guardrails = Array.isArray(audit.guardrails) ? audit.guardrails : [];
  const retrieval = audit.retrieval && typeof audit.retrieval === "object" ? audit.retrieval : null;

  if (!audit.route && !webGate && guardrails.length === 0 && !retrieval) return null;

  return (
    <section className="db-panel" aria-label="Kiểm toán quyết định (Decision Audit)">
      <div className="db-panel-head">
        <h3 className="db-panel-h">Kiểm toán quyết định (Decision Audit)</h3>
      </div>

      <div className="db-audit-grid">
        <div className="db-audit-card">
          <div className="db-audit-k">Định tuyến (Route)</div>
          <div className="db-audit-v">
            <span className="strong">{nhanNhanh(audit.route)}</span>
            {audit.route && <span className="db-mono db-muted"> ({audit.route})</span>}
          </div>
          {audit.route_reason && <p className="db-audit-detail">{audit.route_reason}</p>}
        </div>

        <div className="db-audit-card">
          <div className="db-audit-k">Cổng tra web (Web Gate)</div>
          <div className="db-audit-v">
            {webGate ? (
              <span className={tagCls(webGate.triggered ? "warn" : "neutral")}>
                {webGate.triggered ? "Đã kích hoạt" : "Không kích hoạt"}
              </span>
            ) : (
              <span className="db-muted">Không ghi nhận</span>
            )}
          </div>
          {webGate?.reason && <p className="db-audit-detail">{webGate.reason}</p>}
        </div>

        <div className="db-audit-card">
          <div className="db-audit-k">Truy xuất kho (Retrieval)</div>
          {retrieval ? (
            <div className="db-audit-v db-num" style={{ display: "flex", flexWrap: "wrap", gap: 6, alignItems: "center" }}>
              {retrieval.mode && <span className="db-mono strong">{retrieval.mode}</span>}
              <span className={tagCls(retrieval.rerank_applied ? "ok" : "neutral")}>
                {retrieval.rerank_applied ? "Đã rerank" : "Không rerank"}
              </span>
              {retrieval.n_docs != null && (
                <span className="db-muted">{dinhDangSo(retrieval.n_docs)} đoạn</span>
              )}
            </div>
          ) : (
            <div className="db-audit-v db-muted">Không truy xuất</div>
          )}
        </div>
      </div>

      {guardrails.length > 0 && (
        <div className="db-audit-guards">
          <div className="db-audit-k" style={{ marginBottom: 6 }}>Rào kiểm tra (Guardrails · {guardrails.length})</div>
          <div className="db-guard-list">
            {guardrails.map((g, idx) => {
              const tone = statusTone(g?.status);
              return (
                <div key={`${g?.name || "guard"}-${idx}`} className="db-guard-row">
                  <div className="db-row-badges">
                    <span className="strong">{g?.name || `Kiểm tra ${idx + 1}`}</span>
                    <span className={tagCls(tone)}>{g?.status || "–"}</span>
                  </div>
                  {g?.detail && <span className="db-audit-detail">{g.detail}</span>}
                </div>
              );
            })}
          </div>
        </div>
      )}
    </section>
  );
}

/* ===== 3. Dòng thời gian Agent Loop (LLM <-> Tool <-> Output đầy đủ) ===== */
function AgentTimelineSection({ items }) {
  const [openSet, setOpenSet] = useState(() => new Set());
  const list = Array.isArray(items) ? items : [];
  if (list.length === 0) return null;

  const allOpen = list.length > 0 && openSet.size === list.length;

  function toggleIdx(key) {
    setOpenSet(prev => {
      const next = new Set(prev);
      if (next.has(key)) next.delete(key);
      else next.add(key);
      return next;
    });
  }

  function toggleAll() {
    if (allOpen) {
      setOpenSet(new Set());
    } else {
      setOpenSet(new Set(list.map((it, i) => String(it.idx ?? i))));
    }
  }

  return (
    <section className="db-panel" aria-label="Dòng thời gian Agent Loop">
      <div className="db-panel-head">
        <div className="db-row-badges">
          <h3 className="db-panel-h">Dòng thời gian Agent Loop ({dinhDangSo(list.length)} bước)</h3>
          <span className="db-muted">Kết quả đầy đủ không cắt ngắn</span>
        </div>
        {list.length > 1 && (
          <button type="button" className="db-btn db-btn-xs" onClick={toggleAll}>
            {allOpen ? "Thu gọn tất cả" : "Mở rộng tất cả"}
          </button>
        )}
      </div>

      <ol className="db-tl-list">
        {list.map((item, i) => {
          const key = String(item.idx ?? i);
          const isOpen = openSet.has(key);
          const isLlm = String(item.kind || "").toLowerCase() === "llm_call";
          const stTone = statusTone(item.status);
          const argsText = item.args != null && item.args !== "" ? safeStringify(item.args) : "";
          const outText = item.output_full != null && item.output_full !== "" ? safeStringify(item.output_full) : "";
          const hasPayload = Boolean(argsText || outText);

          return (
            <li key={`${key}-${item.call_id || i}`} className={`db-tl-item${isLlm ? " is-llm" : " is-tool"}`}>
              <button
                type="button"
                className="db-tl-head"
                aria-expanded={isOpen}
                onClick={() => toggleIdx(key)}
              >
                <div className="db-tl-head-main">
                  <span className={`db-tl-idx db-num${isLlm ? " is-llm" : ""}`}>
                    {item.idx != null ? item.idx : i + 1}
                  </span>
                  <div className="db-tl-title-wrap">
                    <div className="db-row-badges">
                      <span className={tagCls(isLlm ? "warn" : "neutral")}>
                        {isLlm ? "LLM" : "Tool"}
                      </span>
                      <span className="strong db-tl-title">
                        {item.title || item.name || (isLlm ? "Gọi mô hình" : "Gọi công cụ")}
                      </span>
                      {item.by && <span className="db-muted">· {item.by}</span>}
                      {item.status && <span className={tagCls(stTone)}>{item.status}</span>}
                    </div>
                    {item.summary && <div className="db-tl-summary">{item.summary}</div>}
                  </div>
                </div>
                <div className="db-tl-meta db-num">
                  {item.ms != null && <span>{dinhDangMs(item.ms)}</span>}
                  <ChevronDown
                    size={14}
                    aria-hidden="true"
                    style={{
                      transform: isOpen ? "rotate(180deg)" : "none",
                      transition: "transform 120ms ease",
                    }}
                  />
                </div>
              </button>

              {isOpen && (
                <div className="db-tl-body">
                  {(item.name || item.call_id) && (
                    <div className="db-tl-kv db-mono db-muted">
                      {item.name && <span>name: <b style={{ color: "var(--db-ink)" }}>{item.name}</b></span>}
                      {item.call_id && <span>call_id: <b style={{ color: "var(--db-ink)" }}>{item.call_id}</b></span>}
                    </div>
                  )}

                  {!hasPayload && (
                    <p className="db-muted" style={{ margin: 0 }}>
                      Bước này không có tham số hoặc nội dung đầu ra chi tiết.
                    </p>
                  )}

                  {argsText && (
                    <div className="db-prompt-box">
                      <div className="db-prompt-box-head">
                        <span>Tham số (args)</span>
                        <CopyBlockButton text={argsText} label="Chép args" />
                      </div>
                      <pre className="db-prompt-pre">{argsText}</pre>
                    </div>
                  )}

                  {outText && (
                    <div className="db-prompt-box">
                      <div className="db-prompt-box-head">
                        <span>Kết quả đầy đủ (output_full · {dinhDangSo(outText.length)} ký tự)</span>
                        <CopyBlockButton text={outText} label="Chép kết quả" />
                      </div>
                      <pre className="db-prompt-pre is-tall">{outText}</pre>
                    </div>
                  )}
                </div>
              )}
            </li>
          );
        })}
      </ol>
    </section>
  );
}

/* ===== 4. Prompt & Messages gửi LLM ===== */
const PROMPT_TABS = [
  { id: "system", label: "System Prompt" },
  { id: "messages", label: "Messages đầu vào" },
  { id: "tools", label: "Tools Schema" },
  { id: "output", label: "Output / Raw Tool Calls" },
];

function LlmPromptInspectorSection({ steps }) {
  const list = useMemo(() => (Array.isArray(steps) ? steps : []), [steps]);
  const [stepIdx, setStepIdx] = useState(0);
  const [subTab, setSubTab] = useState("system");

  useEffect(() => {
    setStepIdx(0);
  }, [list]);

  if (list.length === 0) return null;

  const safeIdx = stepIdx >= 0 && stepIdx < list.length ? stepIdx : 0;
  const activeStep = list[safeIdx];

  const systemText = typeof activeStep?.system_prompt === "string"
    ? activeStep.system_prompt
    : safeStringify(activeStep?.system_prompt);
  const inputItems = Array.isArray(activeStep?.input_items) ? activeStep.input_items : [];
  const toolsSchema = Array.isArray(activeStep?.tools_schema) ? activeStep.tools_schema : [];
  const outputItems = Array.isArray(activeStep?.output_items) ? activeStep.output_items : [];

  const inputRaw = safeStringify(inputItems);
  const toolsRaw = safeStringify(toolsSchema);
  const outputRaw = safeStringify(outputItems);

  return (
    <section className="db-panel" aria-label="Prompt và Messages gửi LLM">
      <div className="db-panel-head">
        <div className="db-row-badges">
          <h3 className="db-panel-h">Prompt &amp; Messages gửi LLM</h3>
          <span className="db-muted db-num">{dinhDangSo(list.length)} vòng gọi</span>
        </div>
        {list.length > 1 && (
          <div className="db-seg" role="group" aria-label="Chọn vòng gọi LLM">
            {list.map((st, idx) => (
              <button
                key={`${st.step ?? idx}-${idx}`}
                type="button"
                aria-pressed={safeIdx === idx}
                onClick={() => setStepIdx(idx)}
              >
                Vòng {st.step ?? idx + 1}
                {st.agent ? ` · ${st.agent}` : st.route ? ` · ${nhanNhanh(st.route)}` : ""}
              </button>
            ))}
          </div>
        )}
      </div>

      {/* Thông số nhanh của vòng LLM đang chọn */}
      <dl className="db-cfg-strip" style={{ marginBottom: 12 }}>
        <div className="db-cfg-item">
          <dt>Vai trò / Route</dt>
          <dd>{activeStep.agent || nhanNhanh(activeStep.route)}</dd>
        </div>
        <div className="db-cfg-item">
          <dt>Model / Provider</dt>
          <dd className="db-mono">{activeStep.model || "–"} · {formatProviderShort(activeStep.provider)}</dd>
        </div>
        <div className="db-cfg-item">
          <dt>Mức suy luận / Thời gian</dt>
          <dd>{formatEffortShort(activeStep.reasoning_effort)} · {dinhDangMs(activeStep.ms)}</dd>
        </div>
        <div className="db-cfg-item">
          <dt>Token (vào / đệm / suy luận / ra)</dt>
          <dd className="db-num">
            {dinhDangSo(activeStep.input_tokens || 0)} / {dinhDangSo(activeStep.cached_tokens || 0)} / {dinhDangSo(activeStep.reasoning_tokens || 0)} / {dinhDangSo(activeStep.output_tokens || 0)}
            {" · "}{dinhDangUsd(activeStep.usd)}
          </dd>
        </div>
      </dl>

      {/* Sub-tabs chọn khối prompt */}
      <div className="db-subtabs" role="tablist" aria-label="Các khối dữ liệu gửi LLM">
        {PROMPT_TABS.map(tab => {
          let count = null;
          if (tab.id === "messages") count = inputItems.length;
          if (tab.id === "tools") count = toolsSchema.length;
          if (tab.id === "output") count = outputItems.length;
          return (
            <button
              key={tab.id}
              type="button"
              role="tab"
              aria-selected={subTab === tab.id}
              className={`db-subtab${subTab === tab.id ? " is-active" : ""}`}
              onClick={() => setSubTab(tab.id)}
            >
              <span>{tab.label}</span>
              {count !== null && <span className="db-tab-count">{count}</span>}
            </button>
          );
        })}
      </div>

      {/* Nội dung từng sub-tab */}
      {subTab === "system" && (
        <div className="db-prompt-box">
          <div className="db-prompt-box-head">
            <span>System Prompt ({dinhDangSo(systemText.length)} ký tự)</span>
            <CopyBlockButton text={systemText} label="Chép" />
          </div>
          {systemText ? (
            <pre className="db-prompt-pre is-tall">{systemText}</pre>
          ) : (
            <p className="db-muted" style={{ margin: 8 }}>Vòng này không ghi System Prompt riêng.</p>
          )}
        </div>
      )}

      {subTab === "messages" && (
        <div className="db-prompt-stack">
          <div className="db-prompt-box-head" style={{ padding: "2px 0" }}>
            <span className="db-muted">{dinhDangSo(inputItems.length)} mục đầu vào</span>
            <CopyBlockButton text={inputRaw} label="Chép toàn bộ JSON" />
          </div>
          {inputItems.length === 0 ? (
            <p className="db-empty">Không có messages đầu vào được lưu.</p>
          ) : (
            inputItems.map((msg, idx) => {
              const contentStr = safeStringify(msg?.content);
              const labelParts = [msg?.role || msg?.type || `Mục ${idx + 1}`];
              if (msg?.name) labelParts.push(msg.name);
              if (msg?.call_id) labelParts.push(`#${msg.call_id}`);
              return (
                <div key={idx} className="db-prompt-box">
                  <div className="db-prompt-box-head">
                    <div className="db-row-badges">
                      <span className={tagCls(msg?.role === "user" ? "warn" : msg?.role === "assistant" ? "ok" : "neutral")}>
                        {labelParts[0]}
                      </span>
                      {msg?.name && <span className="db-mono">{msg.name}</span>}
                      {msg?.call_id && <span className="db-mono db-muted">{msg.call_id}</span>}
                    </div>
                    <CopyBlockButton text={contentStr || safeStringify(msg)} label="Chép" />
                  </div>
                  <pre className="db-prompt-pre">{contentStr || "(Trống)"}</pre>
                </div>
              );
            })
          )}
        </div>
      )}

      {subTab === "tools" && (
        <div className="db-prompt-stack">
          <div className="db-prompt-box-head" style={{ padding: "2px 0" }}>
            <span className="db-muted">{dinhDangSo(toolsSchema.length)} công cụ khai báo</span>
            <CopyBlockButton text={toolsRaw} label="Chép toàn bộ JSON" />
          </div>
          {toolsSchema.length === 0 ? (
            <p className="db-empty">Vòng này không gắn Tools Schema.</p>
          ) : (
            toolsSchema.map((tool, idx) => {
              const paramsStr = safeStringify(tool?.parameters);
              return (
                <details key={`${tool?.name || "tool"}-${idx}`} className="db-prompt-box db-tool-schema-item">
                  <summary className="db-prompt-box-head db-schema-summary">
                    <span className="db-mono strong">{tool?.name || `tool_${idx + 1}`}</span>
                    <span className="db-muted">Xem schema ▾</span>
                  </summary>
                  <div className="db-schema-body">
                    {tool?.description && <p className="db-tool-desc" style={{ marginBottom: 8 }}>{tool.description}</p>}
                    <div className="db-prompt-box-head" style={{ borderTop: "1px solid var(--db-border)", paddingTop: 6 }}>
                      <span className="db-muted">parameters</span>
                      <CopyBlockButton text={paramsStr || safeStringify(tool)} label="Chép" />
                    </div>
                    <pre className="db-prompt-pre">{paramsStr || "{}"}</pre>
                  </div>
                </details>
              );
            })
          )}
        </div>
      )}

      {subTab === "output" && (
        <div className="db-prompt-stack">
          <div className="db-prompt-box-head" style={{ padding: "2px 0" }}>
            <span className="db-muted">{dinhDangSo(outputItems.length)} mục đầu ra</span>
            <CopyBlockButton text={outputRaw} label="Chép toàn bộ JSON" />
          </div>
          {outputItems.length === 0 ? (
            <p className="db-empty">Không có mục output thô nào được lưu.</p>
          ) : (
            outputItems.map((out, idx) => {
              const isFn = String(out?.type || "").toLowerCase().includes("function") || Boolean(out?.arguments);
              const bodyStr = out?.arguments != null && out?.arguments !== ""
                ? safeStringify(out.arguments)
                : safeStringify(out?.content);
              return (
                <div key={idx} className="db-prompt-box">
                  <div className="db-prompt-box-head">
                    <div className="db-row-badges">
                      <span className={tagCls(isFn ? "warn" : "ok")}>{out?.type || "output"}</span>
                      {out?.name && <span className="db-mono strong">{out.name}</span>}
                      {out?.call_id && <span className="db-mono db-muted">{out.call_id}</span>}
                    </div>
                    <CopyBlockButton text={bodyStr || safeStringify(out)} label="Chép" />
                  </div>
                  <pre className="db-prompt-pre is-tall">{bodyStr || "(Trống)"}</pre>
                </div>
              );
            })
          )}
        </div>
      )}
    </section>
  );
}

/* ===== Wrapper tổng hợp X-Ray sâu ===== */
export default function TraceDeepXray({ detailState, onRetry }) {
  if (!detailState) return null;

  if (detailState.loading) {
    return (
      <section className="db-panel db-panel-compact" aria-live="polite">
        <p className="db-muted" style={{ margin: 0 }}>
          Đang tải X-Ray chi tiết (Agent Loop, Prompt, Context Budget, Decision Audit)…
        </p>
      </section>
    );
  }

  if (detailState.error) {
    return (
      <section className="db-panel db-panel-compact" role="status">
        <div className="db-tools-empty-row">
          <span className="db-muted">Chưa tải được chi tiết X-Ray sâu: {detailState.error}</span>
          {onRetry && (
            <button type="button" className="db-btn db-btn-xs" onClick={onRetry}>
              <RotateCcw size={12} aria-hidden="true" />
              Thử lại
            </button>
          )}
        </div>
      </section>
    );
  }

  const data = detailState.data;
  if (detailState.unavailable || !data || data.available === false) {
    return (
      <section className="db-panel db-panel-compact" role="note">
        <div className="db-tools-empty-row">
          <span className="db-muted">
            Trace này chưa lưu dữ liệu X-Ray sâu (bản ghi cũ hoặc chưa bật ghi chi tiết prompt/timeline).
          </span>
          <span className="db-tag">Chỉ hiển thị tóm tắt</span>
        </div>
      </section>
    );
  }

  const hasAny =
    (Array.isArray(data.agent_timeline) && data.agent_timeline.length > 0) ||
    (Array.isArray(data.llm_steps) && data.llm_steps.length > 0) ||
    Boolean(data.context_budget) ||
    Boolean(data.decision_audit);

  if (!hasAny) {
    return (
      <section className="db-panel db-panel-compact" role="note">
        <span className="db-muted">Lượt này không có dữ liệu X-Ray sâu bổ sung.</span>
      </section>
    );
  }

  const noLlmCalls =
    (Array.isArray(data.llm_steps) && data.llm_steps.length === 0) ||
    (Array.isArray(data.llm_calls) && data.llm_calls.length === 0);

  return (
    <div className="db-xray-stack">
      <ContextBudgetSection budget={data.context_budget} noLlmCalls={noLlmCalls} />
      <DecisionAuditSection audit={data.decision_audit} />
      <AgentTimelineSection items={data.agent_timeline} />
      <LlmPromptInspectorSection steps={data.llm_steps} />
    </div>
  );
}
