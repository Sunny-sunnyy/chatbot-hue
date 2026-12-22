import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { ChevronDown, Download, ExternalLink, Filter, List, RotateCcw, Trash2, X } from "lucide-react";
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
  nhanLuuTru,
  nhanNhanh,
  phanLoaiKetQuaTrace,
  shortId,
  taiJsonTep,
} from "./studioApi.js";
import TraceDeepXray from "./TraceDeepXray.jsx";

const SLOW_THRESHOLD_MS = 8000;

const RETRACTED_REASON_LABELS = {
  khong_trich_dan: "Câu trả lời không có trích dẫn nguồn",
  tu_choi_kem_trich_dan: "Câu từ chối nhưng lại kèm trích dẫn",
  ma_nguon_la: "Chứa mã trích dẫn không tồn tại trong ngữ cảnh",
  kiem_lich: "Lịch trình không đạt kiểm tra ràng buộc",
  so_thoi_tiet: "Số liệu thời tiết không khớp nguồn",
  so_khoang_cach: "Số liệu khoảng cách không khớp nguồn",
  gia_phong_luu_tru: "Thông tin giá phòng/lưu trú không khớp nguồn",
  khac: "Không đạt kiểm tra trích dẫn hoặc an toàn",
};

function normalizeViSearch(text) {
  return String(text || "")
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/[đĐ]/g, "d")
    .toLowerCase()
    .trim();
}

function formatUserQueryLabel(trace, fallback = "(Không có nội dung câu hỏi)") {
  if (trace?.user_query) return trace.user_query;
  if (trace?.kind === "anh") return "(Nhận diện ảnh — không có câu hỏi chữ)";
  return fallback;
}

function compareTracesChronological(a, b) {
  const aHasSeq = typeof a?.seq === "number" && Number.isFinite(a.seq);
  const bHasSeq = typeof b?.seq === "number" && Number.isFinite(b.seq);
  if (aHasSeq && bHasSeq && a.seq !== b.seq) return a.seq - b.seq;
  return String(a?.ts_utc || "").localeCompare(String(b?.ts_utc || ""));
}

function getClientOutcomeInfo(trace) {
  if (!trace) return { key: "answered", label: "Chưa rõ", tone: "neutral", summary: "", retractedReason: null };
  const rawOutcome = String(trace.outcome || "").toLowerCase();
  const explicitKey = String(trace.client_outcome || "").toLowerCase();
  const nHd = typeof trace.sua_lich_n_hanh_dong === "number" ? trace.sua_lich_n_hanh_dong : null;
  const nAp = typeof trace.sua_lich_n_ap === "number" ? trace.sua_lich_n_ap : null;
  const reasonCode = trace.retracted_reason || trace.citation_check?.loi_kiem || null;

  let key = explicitKey;
  if (!key) {
    if (rawOutcome === "retracted") {
      key = "retracted";
    } else if (isErrorTrace(trace)) {
      key = "error";
    } else if (rawOutcome === "lap_lich_nhap") {
      key = "lap_lich_nhap";
    } else if (["hoi_lai", "clarify_ambiguous", "clarify", "sua_the", "cho_xac_nhan", "pending_confirm", "needs_confirm", "nhap"].includes(rawOutcome) || rawOutcome.includes("xac_nhan") || rawOutcome.includes("confirm")) {
      key = "clarify";
    } else if (isRefusalTrace(trace) || rawOutcome === "lam_thay") {
      key = "refusal";
    } else if (nAp === 0) {
      key = "itinerary_unchanged";
    } else if (nAp != null && nAp > 0) {
      key = "itinerary_updated";
    } else if (String(trace.route || "").includes("sua_lich") && (trace.planner?.ok === false || nHd === 0)) {
      key = "itinerary_unchanged";
    } else if (nHd != null && nHd > 0) {
      key = "itinerary_updated";
    } else {
      key = "answered";
    }
  }

  const explicitSummary = typeof trace.client_summary === "string" && trace.client_summary.trim()
    ? trace.client_summary.trim()
    : "";

  if (key === "retracted") {
    const rCode = reasonCode ? String(reasonCode) : "khac";
    const rText = RETRACTED_REASON_LABELS[rCode] || RETRACTED_REASON_LABELS.khac;
    return {
      key,
      label: "Đã thu hồi",
      tone: "err",
      summary: explicitSummary || `Bản nháp đã bị thu hồi trước khi gửi khách (${rText}).`,
      retractedReason: rCode,
      retractedLabel: rText,
    };
  }
  if (key === "error") {
    return {
      key,
      label: "Lỗi xử lý",
      tone: "err",
      summary: explicitSummary || "Khách gặp thông báo lỗi xử lý ở lượt này.",
      retractedReason: null,
    };
  }
  if (key === "lap_lich_nhap") {
    return {
      key,
      label: "Thẻ xác nhận lịch",
      tone: "warn",
      summary: explicitSummary || "Hiện thẻ xác nhận lập lịch tự do để khách kiểm tra và bấm Xếp lịch.",
      retractedReason: null,
    };
  }
  if (key === "clarify") {
    return {
      key,
      label: "Hỏi làm rõ / chờ chọn",
      tone: "warn",
      summary: explicitSummary || "Hệ thống hỏi làm rõ hoặc chờ khách chọn trước khi thực hiện.",
      retractedReason: null,
    };
  }
  if (key === "refusal") {
    return {
      key,
      label: rawOutcome === "out_of_scope" || rawOutcome === "ngoai_pham_vi" ? "Ngoài phạm vi" : "Từ chối / thiếu TT",
      tone: "warn",
      summary: explicitSummary || "Báo chưa đủ thông tin xác thực để trả lời chắc chắn.",
      retractedReason: null,
    };
  }
  if (key === "itinerary_unchanged") {
    return {
      key,
      label: "Giữ nguyên lịch",
      tone: "warn",
      summary: explicitSummary || "Giữ nguyên lịch hiện tại (không áp dụng thay đổi nào).",
      retractedReason: null,
    };
  }
  if (key === "itinerary_updated") {
    const base = phanLoaiKetQuaTrace(trace);
    return {
      key,
      label: "Đã cập nhật lịch",
      tone: base.key === "error" ? "err" : "ok",
      summary: explicitSummary || (
        nAp != null && nHd != null && nHd > nAp
          ? `Đã cập nhật lịch (${nAp}/${nHd} yêu cầu được áp dụng).`
          : nAp != null
            ? `Đã cập nhật lịch (${nAp} thay đổi được áp dụng).`
            : "Đã áp dụng thay đổi lên lịch trình."
      ),
      retractedReason: null,
    };
  }
  if (trace.kind === "anh" && Number(trace.usd || 0) === 0) {
    return {
      key: "answered",
      label: "Đã nhận diện ($0)",
      tone: "ok",
      summary: explicitSummary || "Đã xử lý nhận diện ảnh cục bộ ($0).",
      retractedReason: null,
    };
  }
  if (trace.failover_used) {
    return {
      key: "answered",
      label: "Đã trả lời (dự phòng)",
      tone: "warn",
      summary: explicitSummary || "Đã gửi câu trả lời cho khách (dùng mô hình dự phòng).",
      retractedReason: null,
    };
  }
  return {
    key: "answered",
    label: "Đã trả lời",
    tone: "ok",
    summary: explicitSummary || "Đã gửi câu trả lời trực tiếp cho khách.",
    retractedReason: null,
  };
}

function ClientOutcomeBody({ trace, info, compact = false }) {
  const answerText = typeof trace?.assistant_answer === "string" ? trace.assistant_answer.trim() : "";

  if (info.key === "retracted") {
    return (
      <div className="db-client-seen">
        <div className="db-qa-label">Khách đã thấy gì</div>
        <div className="db-client-banner is-err" role="status">
          <div className="db-row-badges">
            <span className="db-tag is-err">Bản nháp bị thu hồi · không gửi khách</span>
            {info.retractedReason && (
              <span className="db-mono db-muted">({info.retractedReason})</span>
            )}
          </div>
          <p>{info.summary}</p>
        </div>
        {answerText && (
          <details className="db-draft-collapse">
            <summary>
              <span>Xem bản nháp đã bị thu hồi (không phải câu khách thấy)</span>
              <span className="db-muted">Bấm để mở ▾</span>
            </summary>
            <div className="db-draft-body">{answerText}</div>
          </details>
        )}
      </div>
    );
  }

  if (info.key === "lap_lich_nhap") {
    return (
      <div className="db-client-seen">
        <div className="db-qa-label">Khách đã thấy gì</div>
        <div className="db-client-banner is-warn" role="status">
          <div className="db-row-badges">
            <span className="db-tag is-warn">Thẻ xác nhận lập lịch</span>
          </div>
          <p>{info.summary}</p>
        </div>
        {answerText && (
          <div className={compact ? "db-bubble-ai" : "db-qa-answer"}>{answerText}</div>
        )}
      </div>
    );
  }

  if (info.key === "itinerary_unchanged") {
    return (
      <div className="db-client-seen">
        <div className="db-qa-label">Khách đã thấy gì</div>
        <div className="db-client-banner is-warn" role="status">
          <div className="db-row-badges">
            <span className="db-tag is-warn">Giữ nguyên lịch</span>
            {typeof trace?.sua_lich_n_ap === "number" && (
              <span className="db-muted db-num">
                Áp dụng {dinhDangSo(trace.sua_lich_n_ap)}/{dinhDangSo(trace.sua_lich_n_hanh_dong ?? 0)} yêu cầu
              </span>
            )}
          </div>
          <p>{info.summary}</p>
        </div>
        {answerText && (
          <div className={compact ? "db-bubble-ai" : "db-qa-answer"}>{answerText}</div>
        )}
      </div>
    );
  }

  return (
    <div className="db-client-seen">
      <div className="db-qa-label">
        {info.key === "answered" ? "Khách đã thấy gì · Trợ lý AI trả lời" : `Khách đã thấy gì · ${info.label}`}
      </div>
      {info.key !== "answered" && info.summary && (
        <div className={`db-client-banner is-${info.tone === "err" ? "err" : info.tone === "warn" ? "warn" : "ok"}`}>
          <p>{info.summary}</p>
        </div>
      )}
      <div className={compact ? "db-bubble-ai" : "db-qa-answer"}>
        {answerText || (info.key === "error" ? "(Không gửi được câu trả lời tới khách)" : "(Chưa có nội dung trả lời)")}
      </div>
    </div>
  );
}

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
  if (typeof trace?.citation_check?.n_cited === "number") return trace.citation_check.n_cited;
  if (typeof trace?.n_cited_sources === "number") return trace.n_cited_sources;
  if (Array.isArray(trace?.cited_sources)) return trace.cited_sources.length;
  const spans = Array.isArray(trace?.spans) ? trace.spans : [];
  const gr = spans.find(s => String(s.kind || "").toUpperCase() === "GUARDRAIL");
  if (typeof gr?.attrs?.n_cited === "number") return gr.attrs.n_cited;
  return null;
}

function safeSourceUrl(url) {
  if (typeof url !== "string") return null;
  const trimmed = url.trim();
  if (!trimmed) return null;
  if (trimmed.startsWith("#/")) return { href: trimmed, external: false };
  try {
    const parsed = new URL(trimmed);
    if (parsed.protocol === "https:" || parsed.protocol === "http:") {
      return { href: parsed.href, external: true };
    }
  } catch {
    return null;
  }
  return null;
}

function formatProvider(provider) {
  if (!provider) return "–";
  const p = String(provider).toLowerCase();
  if (p === "openai") return "OpenAI";
  if (p === "openrouter") return "OpenRouter";
  if (p === "bedrock") return "AWS Bedrock";
  return String(provider);
}

function formatReasoningEffort(val) {
  if (val === null || val === undefined || val === "") return "–";
  const s = String(val).toLowerCase();
  if (s === "none" || s === "off") return "Tắt";
  if (s === "low") return "Thấp (low)";
  if (s === "medium") return "Vừa (medium)";
  if (s === "high") return "Cao (high)";
  return String(val);
}

function formatToggle(val) {
  if (val === true) return "Bật";
  if (val === false) return "Tắt";
  return "–";
}

function formatToolBy(by) {
  const b = String(by || "").toLowerCase();
  if (b === "code") return { label: "Code tự chạy", tone: "neutral" };
  if (b === "model") return { label: "Model gọi", tone: "ok" };
  return null;
}

function formatToolStatus(status) {
  const s = String(status || "ok").toLowerCase();
  if (s === "ok" || s === "success" || s === "done") return { label: status || "ok", tone: "ok" };
  if (s === "loi" || s === "error" || s === "failed" || s === "timeout") return { label: status || "lỗi", tone: "err" };
  if (s === "miss" || s === "empty" || s === "skipped" || s === "warn") return { label: status || "trống", tone: "warn" };
  return { label: status || "ok", tone: "neutral" };
}

function describeLoiKiem(val) {
  if (val === null || val === undefined || val === "" || val === false || val === 0) {
    return { label: "0 lỗi kiểm", tone: "ok" };
  }
  if (Array.isArray(val)) {
    if (val.length === 0) return { label: "0 lỗi kiểm", tone: "ok" };
    return { label: `${val.length} lỗi: ${val.map(v => formatAttrVal(v)).join(", ")}`, tone: "warn" };
  }
  if (typeof val === "number") {
    return { label: `${dinhDangSo(val)} lỗi kiểm`, tone: "err" };
  }
  if (typeof val === "boolean") {
    return { label: "Có lỗi kiểm", tone: "warn" };
  }
  return { label: formatAttrVal(val), tone: "warn" };
}

function describeKiemSoGo(val) {
  if (val === null || val === undefined || val === "") return null;
  if (typeof val === "boolean") return { label: val ? "có" : "không", tone: "neutral" };
  if (typeof val === "number") {
    return { label: val > 0 ? `${dinhDangSo(val)} mục` : "0", tone: val > 0 ? "warn" : "neutral" };
  }
  if (Array.isArray(val)) {
    if (val.length === 0) return { label: "0", tone: "neutral" };
    return { label: `${val.length} mục: ${val.map(v => formatAttrVal(v)).join(", ")}`, tone: "warn" };
  }
  return { label: formatAttrVal(val), tone: "neutral" };
}

function renderToolArgs(args) {
  if (args === null || args === undefined || args === "") {
    return <span className="db-muted">Không có tham số</span>;
  }
  if (typeof args === "string") {
    const trimmed = args.trim();
    if (!trimmed) return <span className="db-muted">Không có tham số</span>;
    return <pre className="db-tool-pre">{trimmed}</pre>;
  }
  if (Array.isArray(args)) {
    if (args.length === 0) return <span className="db-muted">Không có tham số</span>;
    return <pre className="db-tool-pre">{JSON.stringify(args, null, 2)}</pre>;
  }
  if (typeof args === "object") {
    const entries = Object.entries(args);
    if (entries.length === 0) return <span className="db-muted">Không có tham số</span>;
    const isShallow = entries.every(([, v]) => v === null || v === undefined || typeof v !== "object" || (Array.isArray(v) && v.every(i => typeof i !== "object")));
    if (!isShallow) {
      return <pre className="db-tool-pre">{JSON.stringify(args, null, 2)}</pre>;
    }
    return (
      <dl className="db-tool-args-dl">
        {entries.map(([k, v]) => (
          <div key={k} className="db-tool-args-row">
            <dt>{k}</dt>
            <dd>{formatAttrVal(v)}</dd>
          </div>
        ))}
      </dl>
    );
  }
  return <pre className="db-tool-pre">{String(args)}</pre>;
}

function CitedSourcesSection({ trace, embedded = false }) {
  const hasExplicitField = Array.isArray(trace?.cited_sources);
  const explicitSources = hasExplicitField ? trace.cited_sources : [];
  const retrievalDocs = Array.isArray(trace?.retrieval?.docs) ? trace.retrieval.docs : [];
  const fallbackSelected = retrievalDocs.filter(d => d && d.selected);
  const fallbackDocs = fallbackSelected.length > 0 ? fallbackSelected : retrievalDocs.slice(0, 5);
  const usingFallback = !hasExplicitField && fallbackDocs.length > 0;
  const items = hasExplicitField ? explicitSources : (usingFallback ? fallbackDocs : []);

  const rawCheck = trace?.citation_check || null;
  const grSpan = (Array.isArray(trace?.spans) ? trace.spans : []).find(
    s => String(s.kind || "").toUpperCase() === "GUARDRAIL",
  );
  const checkFromSpan = !rawCheck && grSpan?.attrs ? grSpan.attrs : null;

  const checkedByCode = rawCheck
    ? rawCheck.checked_by_code
    : (typeof checkFromSpan?.checked_by_code === "boolean" ? checkFromSpan.checked_by_code : null);
  const nCited = rawCheck?.n_cited ?? checkFromSpan?.n_cited ?? (hasExplicitField ? explicitSources.length : null);
  const nContext = rawCheck?.n_context ?? checkFromSpan?.n_context ?? trace?.retrieval?.n_docs_out ?? (fallbackSelected.length > 0 ? fallbackSelected.length : null);
  const nContextInitial = typeof rawCheck?.n_context_initial === "number" ? rawCheck.n_context_initial : null;
  const maxCitedId = (() => {
    if (typeof rawCheck?.max_cited_id === "number" && Number.isFinite(rawCheck.max_cited_id)) {
      return rawCheck.max_cited_id;
    }
    const nums = explicitSources
      .map(s => (typeof s?.id === "number" && Number.isFinite(s.id) ? s.id : null))
      .filter(v => v !== null);
    return nums.length > 0 ? Math.max(...nums) : null;
  })();
  const nUniqueArticles = (() => {
    if (typeof rawCheck?.n_unique_articles === "number" && Number.isFinite(rawCheck.n_unique_articles)) {
      return rawCheck.n_unique_articles;
    }
    if (!hasExplicitField || explicitSources.length === 0) return null;
    const keys = new Set();
    for (const s of explicitSources) {
      const k = String(s?.article_id || s?.source || s?.url || s?.title || "").trim();
      if (k) keys.add(k);
    }
    return keys.size;
  })();
  const showContextDenominator = nContext != null && (maxCitedId == null || nContext >= maxCitedId);
  const citationMs = rawCheck?.citation_ms ?? checkFromSpan?.citation_ms ?? grSpan?.duration_ms ?? null;
  const hasLoiKiem = rawCheck && Object.prototype.hasOwnProperty.call(rawCheck, "loi_kiem");
  const loiKiemInfo = hasLoiKiem ? describeLoiKiem(rawCheck.loi_kiem) : null;
  const kiemSoGoInfo = rawCheck ? describeKiemSoGo(rawCheck.kiem_so_go) : null;

  const wrapClass = embedded ? "db-qa-sources" : "db-panel";

  return (
    <section className={wrapClass} aria-label="Nguồn tham khảo đã trích">
      <div className="db-src-head">
        <div className="db-row-badges">
          <h3 className="db-panel-h">
            Nguồn tham khảo đã trích
            {items.length > 0 && (
              <span className="db-src-count db-num"> ({dinhDangSo(items.length)})</span>
            )}
          </h3>
          {usingFallback && (
            <span className="db-tag is-warn">
              Trace cũ · fallback từ kết quả tìm kho (retrieval.docs)
            </span>
          )}
        </div>
        {(rawCheck || checkFromSpan) && (
          <span className="db-muted db-num" style={{ fontSize: 12 }}>
            {checkFromSpan && !rawCheck ? "Từ span GUARDRAIL · " : ""}
            {citationMs != null ? dinhDangMs(citationMs) : ""}
          </span>
        )}
      </div>

      {/* Thanh trạng thái kiểm trích dẫn bằng code */}
      {(rawCheck || checkFromSpan) && (
        <div className="db-cite-check" role="status">
          <span className={tagClass(checkedByCode === true ? "ok" : "neutral")}>
            {checkedByCode === true ? "Đã kiểm trích dẫn bằng code" : "Kiểm trích dẫn"}
          </span>
          <span className="db-num">
            Trích <b>{nCited != null ? dinhDangSo(nCited) : "–"}</b> đoạn
            {nUniqueArticles != null && nCited > 0 ? (
              <> (<b>{dinhDangSo(nUniqueArticles)}</b> bài riêng)</>
            ) : null}
            {showContextDenominator ? (
              <> / <b>{dinhDangSo(nContext)}</b> nguồn ngữ cảnh</>
            ) : null}
            {showContextDenominator && nContextInitial != null && nContext > nContextInitial ? (
              <span className="db-muted"> (đầu lượt: {dinhDangSo(nContextInitial)})</span>
            ) : null}
          </span>
          {citationMs != null && (
            <span className="db-num">
              Thời gian kiểm: <b>{dinhDangMs(citationMs)}</b>
            </span>
          )}
          {loiKiemInfo && (
            <span className={tagClass(loiKiemInfo.tone)}>{loiKiemInfo.label}</span>
          )}
          {kiemSoGoInfo && (
            <span className={tagClass(kiemSoGoInfo.tone)}>
              Kiểm số/gỡ: {kiemSoGoInfo.label}
            </span>
          )}
        </div>
      )}

      {items.length === 0 ? (
        <p className="db-empty">
          {hasExplicitField
            ? "Lượt này không trích dẫn nguồn tham khảo riêng."
            : "Trace cũ chưa ghi danh sách nguồn tham khảo đã trích."}
        </p>
      ) : (
        <ol className="db-src-list">
          {items.map((src, idx) => {
            const labelNum = src.index ?? src.rank ?? idx + 1;
            const title = src.title || src.id || src.chunk_id || `Nguồn ${labelNum}`;
            const domain = src.domain || src.linh_vuc || src.topic || "";
            const itemId = src.id || src.chunk_id || "";
            const linkInfo = safeSourceUrl(src.url);
            const snippet = src.snippet || "";
            return (
              <li key={`${itemId || title}-${idx}`} className="db-src-item">
                <span className="db-src-idx db-num">{labelNum}</span>
                <div className="db-src-body">
                  <div className="db-src-title-row">
                    {linkInfo ? (
                      <a
                        href={linkInfo.href}
                        className="db-src-title db-src-link"
                        target={linkInfo.external ? "_blank" : undefined}
                        rel={linkInfo.external ? "noopener noreferrer" : undefined}
                      >
                        <span>{title}</span>
                        {linkInfo.external && <ExternalLink size={11} aria-hidden="true" />}
                      </a>
                    ) : (
                      <span className="db-src-title">{title}</span>
                    )}
                    {domain && <span className="db-tag">{domain}</span>}
                    {itemId && itemId !== title && (
                      <span className="db-src-id db-mono">{itemId}</span>
                    )}
                    {usingFallback && src.selected && (
                      <span className="db-tag is-ok">Vào model</span>
                    )}
                  </div>
                  {snippet && <p className="db-src-snippet">{snippet}</p>}
                </div>
              </li>
            );
          })}
        </ol>
      )}
    </section>
  );
}

function ToolsUsedSection({ trace }) {
  const toolsUsed = Array.isArray(trace?.tools_used) ? trace.tools_used : [];

  if (toolsUsed.length === 0) {
    return (
      <section className="db-panel db-panel-compact" aria-label="Công cụ đã sử dụng">
        <div className="db-tools-empty-row">
          <h3 className="db-panel-h">Công cụ đã sử dụng</h3>
          <span className="db-muted">Không gọi công cụ phụ</span>
        </div>
      </section>
    );
  }

  return (
    <section className="db-panel" aria-label="Công cụ đã sử dụng">
      <div className="db-panel-head">
        <div className="db-row-badges">
          <h3 className="db-panel-h">Công cụ đã sử dụng ({dinhDangSo(toolsUsed.length)})</h3>
          <span className="db-muted">Tham số và bản tóm tắt kết quả trả về</span>
        </div>
      </div>

      <div className="db-tool-list">
        {toolsUsed.map((tool, idx) => {
          const obj = typeof tool === "string" ? { name: tool } : (tool || {});
          const byInfo = formatToolBy(obj.by);
          const statusInfo = formatToolStatus(obj.trang_thai);
          const hasArgs = Object.prototype.hasOwnProperty.call(obj, "args");
          const hasOutput = typeof obj.output_preview === "string" && obj.output_preview.trim().length > 0;
          const legacyNoDetail = !hasArgs && !hasOutput && !obj.mo_ta;

          return (
            <article key={`${obj.name || "tool"}-${idx}`} className="db-tool-card">
              <header className="db-tool-head">
                <div className="db-row-badges">
                  <span className="db-tool-name db-mono">{obj.name || `Công cụ ${idx + 1}`}</span>
                  {byInfo && <span className={tagClass(byInfo.tone)}>{byInfo.label}</span>}
                  <span className={tagClass(statusInfo.tone)}>{statusInfo.label}</span>
                  {obj.tu_cache && <span className="db-tag">Từ cache</span>}
                </div>
                <div className="db-tool-metrics db-num">
                  {obj.ms != null && <span>{dinhDangMs(obj.ms)}</span>}
                  {obj.n_ket_qua != null && <span>{dinhDangSo(obj.n_ket_qua)} kết quả</span>}
                  {obj.usd != null && <span>{dinhDangUsd(obj.usd)}</span>}
                </div>
              </header>

              {obj.mo_ta && <p className="db-tool-desc">{obj.mo_ta}</p>}

              {legacyNoDetail ? (
                <p className="db-muted" style={{ margin: 0, fontSize: 12 }}>
                  Trace cũ chưa lưu mô tả, tham số và bản xem trước kết quả của công cụ này.
                </p>
              ) : (
                <div className="db-tool-io">
                  <div className="db-tool-io-box">
                    <div className="db-tool-io-lbl">Tham số truyền vào</div>
                    {renderToolArgs(obj.args)}
                  </div>
                  <div className="db-tool-io-box">
                    <div className="db-tool-io-lbl">Kết quả trả về</div>
                    {hasOutput ? (
                      <pre className="db-tool-pre db-tool-out">{obj.output_preview}</pre>
                    ) : (
                      <span className="db-muted">Không có bản xem trước kết quả</span>
                    )}
                  </div>
                </div>
              )}
            </article>
          );
        })}
      </div>
    </section>
  );
}

function ModelConfigAndCallsSection({ trace }) {
  const mc = trace?.model_config && typeof trace.model_config === "object" ? trace.model_config : null;
  const llmCalls = Array.isArray(trace?.llm_calls) ? trace.llm_calls : [];

  const model = mc?.model || trace?.model || null;
  const provider = mc?.provider || trace?.provider || llmCalls[0]?.provider || null;
  const reasoningEffort = mc?.reasoning_effort ?? trace?.reasoning_effort ?? llmCalls[0]?.reasoning_effort ?? null;
  const retrievalTreatment = mc?.retrieval_treatment || trace?.retrieval?.treatment || (trace?.retrieval?.server_rrf ? "native_hybrid_rrf" : null);
  const rerankLabel = mc && typeof mc.rerank_enabled === "boolean"
    ? (mc.rerank_enabled
      ? `Bật${mc.rerank_mode ? ` (${mc.rerank_mode}${mc.rerank_pool != null ? `, P=${mc.rerank_pool}` : ""})` : ""}`
      : "Tắt")
    : (trace?.reranker?.applied ? "Đã chạy" : "–");
  const plannerLabel = mc?.planner_engine || trace?.planner?.engine_used || "–";
  const visionLabel = formatToggle(mc?.vision_cascade_enabled);
  const webLabel = formatToggle(mc?.tra_web_enabled);

  const totals = llmCalls.reduce(
    (acc, c) => ({
      inTok: acc.inTok + Number(c.input_tokens || 0),
      cachedTok: acc.cachedTok + Number(c.cached_tokens || 0),
      reasonTok: acc.reasonTok + Number(c.reasoning_tokens || 0),
      outTok: acc.outTok + Number(c.output_tokens || 0),
      ms: acc.ms + Number(c.ms || 0),
      usd: acc.usd + Number(c.usd || 0),
    }),
    { inTok: 0, cachedTok: 0, reasonTok: 0, outTok: 0, ms: 0, usd: 0 },
  );

  return (
    <section className="db-panel" aria-label="Cấu hình và lượt gọi mô hình">
      <div className="db-panel-head">
        <div className="db-row-badges">
          <h3 className="db-panel-h">Cấu hình &amp; Lượt gọi Mô hình</h3>
          {!mc && <span className="db-tag">Trace cũ · suy từ trường sẵn có</span>}
        </div>
        {llmCalls.length > 0 && (
          <span className="db-muted db-num">
            {dinhDangSo(llmCalls.length)} lần gọi LLM · {dinhDangUsd(totals.usd)}
          </span>
        )}
      </div>

      {/* Thanh tóm tắt cấu hình lượt */}
      <dl className="db-cfg-strip">
        <div className="db-cfg-item">
          <dt>Model</dt>
          <dd className="db-mono">{model || "–"}</dd>
        </div>
        <div className="db-cfg-item">
          <dt>Provider</dt>
          <dd>{formatProvider(provider)}</dd>
        </div>
        <div className="db-cfg-item">
          <dt>Mức suy luận</dt>
          <dd>{formatReasoningEffort(reasoningEffort)}</dd>
        </div>
        <div className="db-cfg-item">
          <dt>Tìm kho</dt>
          <dd className="db-mono">{retrievalTreatment || "–"}</dd>
        </div>
        <div className="db-cfg-item">
          <dt>Rerank</dt>
          <dd>{rerankLabel}</dd>
        </div>
        <div className="db-cfg-item">
          <dt>Xếp lịch</dt>
          <dd className="db-mono">{plannerLabel}</dd>
        </div>
        <div className="db-cfg-item">
          <dt>Nhận diện ảnh</dt>
          <dd>{visionLabel}</dd>
        </div>
        <div className="db-cfg-item">
          <dt>Tra web</dt>
          <dd>{webLabel}</dd>
        </div>
      </dl>

      {/* Bảng chi tiết từng lần gọi LLM */}
      {llmCalls.length === 0 ? (
        <p className="db-empty" style={{ marginTop: 10 }}>
          Lượt này không gọi LLM trực tiếp (hoặc trace cũ chưa ghi mảng llm_calls).
        </p>
      ) : (
        <div className="db-table-scroll" style={{ marginTop: 12 }}>
          <table className="db-table db-llm-table">
            <thead>
              <tr>
                <th>#</th>
                <th>Vai trò</th>
                <th>Model</th>
                <th>Provider</th>
                <th>Mức suy luận</th>
                <th className="r">Vào</th>
                <th className="r">Cache</th>
                <th className="r">Suy luận</th>
                <th className="r">Ra</th>
                <th className="r">Thời gian</th>
                <th className="r">USD</th>
              </tr>
            </thead>
            <tbody>
              {llmCalls.map((c, idx) => (
                <tr key={idx}>
                  <td className="db-num">{idx + 1}</td>
                  <td className="strong">{nhanNhanh(c.route)}</td>
                  <td className="db-mono">{c.model || model || "–"}</td>
                  <td>{c.provider ? formatProvider(c.provider) : "–"}</td>
                  <td>{formatReasoningEffort(c.reasoning_effort)}</td>
                  <td className="r">{dinhDangSo(c.input_tokens || 0)}</td>
                  <td className="r">{dinhDangSo(c.cached_tokens || 0)}</td>
                  <td className="r">{dinhDangSo(c.reasoning_tokens || 0)}</td>
                  <td className="r">{dinhDangSo(c.output_tokens || 0)}</td>
                  <td className="r">{dinhDangMs(c.ms)}</td>
                  <td className="r">{dinhDangUsd(c.usd)}</td>
                </tr>
              ))}
            </tbody>
            {llmCalls.length > 1 && (
              <tfoot>
                <tr className="db-tfoot-row">
                  <td colSpan={5} className="strong">Tổng cộng ({llmCalls.length} lần gọi)</td>
                  <td className="r">{dinhDangSo(totals.inTok)}</td>
                  <td className="r">{dinhDangSo(totals.cachedTok)}</td>
                  <td className="r">{dinhDangSo(totals.reasonTok)}</td>
                  <td className="r">{dinhDangSo(totals.outTok)}</td>
                  <td className="r">{dinhDangMs(totals.ms)}</td>
                  <td className="r">{dinhDangUsd(totals.usd)}</td>
                </tr>
              </tfoot>
            )}
          </table>
        </div>
      )}
    </section>
  );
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

function getTraceId(trace) {
  return String(trace?.turn_id || trace?.id || "");
}

function getTraceToolNames(trace) {
  const arr = Array.isArray(trace?.tools_used) ? trace.tools_used : [];
  const names = [];
  for (const item of arr) {
    const n = typeof item === "string" ? item : item?.name;
    if (n) names.push(String(n));
  }
  return names;
}

function getTraceTokenTotals(trace, detailData) {
  if (Array.isArray(detailData?.llm_steps) && detailData.llm_steps.length > 0) {
    return detailData.llm_steps.reduce(
      (acc, s) => ({
        input: acc.input + Number(s.input_tokens || 0),
        cached: acc.cached + Number(s.cached_tokens || 0),
        reasoning: acc.reasoning + Number(s.reasoning_tokens || 0),
        output: acc.output + Number(s.output_tokens || 0),
      }),
      { input: 0, cached: 0, reasoning: 0, output: 0 },
    );
  }
  if (trace?.tokens && typeof trace.tokens === "object") {
    return {
      input: Number(trace.tokens.input || 0),
      cached: Number(trace.tokens.cached || 0),
      reasoning: Number(trace.tokens.reasoning || 0),
      output: Number(trace.tokens.output || 0),
    };
  }
  const llmCalls = Array.isArray(trace?.llm_calls) ? trace.llm_calls : [];
  return llmCalls.reduce(
    (acc, c) => ({
      input: acc.input + Number(c.input_tokens || 0),
      cached: acc.cached + Number(c.cached_tokens || 0),
      reasoning: acc.reasoning + Number(c.reasoning_tokens || 0),
      output: acc.output + Number(c.output_tokens || 0),
    }),
    { input: 0, cached: 0, reasoning: 0, output: 0 },
  );
}

function buildTraceExportPayload(trace, detailState) {
  const base = { ...trace };
  if (detailState?.data && detailState.data.available !== false) {
    base.detail = detailState.data;
  }
  return base;
}

function TraceTechDetails({
  trace,
  selectedSpanId,
  onSelectSpan,
  detailState,
  onRetryDetail,
  compact = false,
}) {
  const spans = Array.isArray(trace?.spans) ? trace.spans : [];
  const activeSpan = spans.find(s => s.id === selectedSpanId) || null;
  const maxSpanEnd = Math.max(
    1,
    Number(trace?.total_ms || 0),
    ...spans.map(s => Number(s.start_ms || 0) + Number(s.duration_ms || 0)),
  );

  return (
    <div className="db-detail-col">
      {/* Trong chế độ Theo cuộc trò chuyện, Nguồn tham khảo nằm ngay dưới câu trả lời */}
      {compact && <CitedSourcesSection trace={trace} />}

      {/* Công cụ đã sử dụng — luôn MỞ SẴN khi có gọi công cụ */}
      <ToolsUsedSection trace={trace} />

      {/* Cấu hình & Lượt gọi Mô hình — luôn mở sẵn để rà nhanh */}
      <ModelConfigAndCallsSection trace={trace} />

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
                taiJsonTep(
                  `trace_${getTraceId(trace)}_${trace.git_sha || "local"}.json`,
                  buildTraceExportPayload(trace, detailState),
                )
              }
            >
              <Download size={12} aria-hidden="true" />
              Tải JSON trace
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

      {/* X-Ray sâu (lazy-load từ /api/theo_doi/traces/:id/detail) */}
      <TraceDeepXray detailState={detailState} onRetry={onRetryDetail} />

      {/* Tài liệu truy xuất từ kho (phân biệt rõ 3 số & xử lý 1-RPC) */}
      <RetrievalSection key={trace.turn_id} trace={trace} />

      {/* Ngăn gấp Thông số kỹ thuật bổ sung */}
      <details className="db-disclosure" open={compact ? false : undefined}>
        <summary>
          <span>Thông số bổ sung (mã lượt, HTTP, token tổng, ảnh, lịch trình &amp; web)</span>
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
  const [quickFilter, setQuickFilter] = useState("all"); // "all" | "error" | "has_tool"
  const [toolFilter, setToolFilter] = useState("all");
  const [selectedTurnId, setSelectedTurnId] = useState(null);
  const [selectedSessionId, setSelectedSessionId] = useState(null);
  const [expandedTurnId, setExpandedTurnId] = useState(null);
  const [selectedSpanId, setSelectedSpanId] = useState(null);
  const [pickerOpen, setPickerOpen] = useState(false);
  const [filtersOpen, setFiltersOpen] = useState(false);
  const [clearing, setClearing] = useState(false);
  const [notice, setNotice] = useState("");
  const [seenTopTurnId, setSeenTopTurnId] = useState(null);
  const [detailMap, setDetailMap] = useState({});
  const detailCacheRef = useRef(new Map());
  const detailInFlightRef = useRef(new Set());

  useEffect(() => {
    if (initialRoute) {
      setRouteFilter(initialRoute);
      setViewMode("traces");
    }
  }, [initialRoute]);

  const loadTraceDetail = useCallback(async (traceId, { force = false } = {}) => {
    if (!traceId || !coQuyen) return;
    if (!force && detailCacheRef.current.has(traceId)) {
      const cached = detailCacheRef.current.get(traceId);
      setDetailMap(prev => (prev[traceId] === cached ? prev : { ...prev, [traceId]: cached }));
      return;
    }
    if (detailInFlightRef.current.has(traceId)) return;
    detailInFlightRef.current.add(traceId);
    const loadingEntry = { loading: true, unavailable: false, data: null, error: "" };
    setDetailMap(prev => ({ ...prev, [traceId]: loadingEntry }));
    try {
      const data = await goiStudioJson(`/api/theo_doi/traces/${encodeURIComponent(traceId)}/detail`, khoa);
      const entry = !data || data.available === false
        ? { loading: false, unavailable: true, data: data || null, error: "" }
        : { loading: false, unavailable: false, data, error: "" };
      detailCacheRef.current.set(traceId, entry);
      setDetailMap(prev => ({ ...prev, [traceId]: entry }));
    } catch (err) {
      if (err?.status === 404) {
        const entry = { loading: false, unavailable: true, data: null, error: "" };
        detailCacheRef.current.set(traceId, entry);
        setDetailMap(prev => ({ ...prev, [traceId]: entry }));
      } else {
        const entry = {
          loading: false,
          unavailable: false,
          data: null,
          error: err?.message || "Không tải được dữ liệu chi tiết.",
        };
        setDetailMap(prev => ({ ...prev, [traceId]: entry }));
      }
    } finally {
      detailInFlightRef.current.delete(traceId);
    }
  }, [khoa, coQuyen]);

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

  const toolOptions = useMemo(() => {
    const set = new Set();
    for (const t of traces) {
      for (const name of getTraceToolNames(t)) set.add(name);
    }
    return [...set].sort();
  }, [traces]);

  const filteredTraces = useMemo(() => {
    const q = normalizeViSearch(search);
    return traces.filter(t => {
      if (routeFilter !== "all" && t.route !== routeFilter) return false;
      const co = getClientOutcomeInfo(t);
      if (quickFilter === "error" && co.key !== "error" && co.key !== "retracted") return false;
      const tTools = getTraceToolNames(t);
      if (quickFilter === "has_tool" && tTools.length === 0) return false;
      if (toolFilter !== "all" && !tTools.includes(toolFilter)) return false;
      if (statusFilter === "answered" && (co.key === "error" || co.key === "retracted" || co.key === "refusal" || co.key === "itinerary_unchanged")) return false;
      if (statusFilter === "refusal" && co.key !== "refusal") return false;
      if (statusFilter === "error_slow" && co.key !== "error" && co.key !== "retracted" && Number(t.total_ms || 0) < SLOW_THRESHOLD_MS) return false;
      if (q) {
        const hay = normalizeViSearch(
          `${t.user_query || ""} ${t.assistant_answer || ""} ${t.client_summary || ""} ${t.route || ""} ${nhanNhanh(t.route)} ${t.turn_id || ""} ${t.session_id || ""} ${tTools.join(" ")}`,
        );
        if (!hay.includes(q)) return false;
      }
      return true;
    });
  }, [traces, routeFilter, statusFilter, quickFilter, toolFilter, search]);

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

    const q = normalizeViSearch(search);
    const result = [];
    for (const entry of map.values()) {
      // Sắp xếp lượt trong cùng 1 phiên theo (seq ASC, ts_utc ASC) để tránh đảo lượt khi đồng hồ lệch.
      entry.traces.sort(compareTracesChronological);
      if (entry.traces.length > 0) {
        entry.turnsCount = Math.max(entry.turnsCount, entry.traces.length);
        const tsValues = entry.traces.map(item => String(item.ts_utc || "")).filter(Boolean).sort();
        if (tsValues.length > 0) {
          entry.first_ts_utc = tsValues[0];
          entry.last_ts_utc = tsValues[tsValues.length - 1];
        }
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

      entry.firstQuery = formatUserQueryLabel(entry.traces[0], "(Chưa lưu nội dung câu mở đầu)");
      const outcomes = entry.traces.map(getClientOutcomeInfo);
      entry.hasError = outcomes.some(o => o.key === "error");
      entry.hasRetracted = outcomes.some(o => o.key === "retracted");
      entry.hasRefusal = outcomes.some(o => o.key === "refusal");
      entry.hasUnchanged = outcomes.some(o => o.key === "itinerary_unchanged");
      entry.hasUpdated = outcomes.some(o => o.key === "itinerary_updated");

      if (routeFilter !== "all" && !entry.routes.includes(routeFilter)) continue;
      if (quickFilter === "error" && !entry.hasError && !entry.hasRetracted) continue;
      const sessionTools = new Set();
      for (const t of entry.traces) {
        for (const name of getTraceToolNames(t)) sessionTools.add(name);
      }
      if (quickFilter === "has_tool" && sessionTools.size === 0) continue;
      if (toolFilter !== "all" && !sessionTools.has(toolFilter)) continue;
      if (statusFilter === "answered" && (entry.hasError || entry.hasRetracted || entry.hasRefusal || entry.hasUnchanged)) continue;
      if (statusFilter === "refusal" && !entry.hasRefusal) continue;
      if (statusFilter === "error_slow" && !entry.hasError && !entry.hasRetracted && !entry.traces.some(t => Number(t.total_ms || 0) >= SLOW_THRESHOLD_MS)) continue;
      if (q) {
        const hay = normalizeViSearch(
          `${entry.session_id} ${entry.client_ip} ${entry.traces.map(t => `${t.turn_id || ""} ${t.user_query || ""} ${t.assistant_answer || ""} ${t.client_summary || ""}`).join(" ")}`,
        );
        if (!hay.includes(q)) continue;
      }
      result.push(entry);
    }

    result.sort((a, b) => String(b.last_ts_utc || "").localeCompare(String(a.last_ts_utc || "")));
    return result;
  }, [apiSessions, traces, search, routeFilter, statusFilter, quickFilter, toolFilter]);

  const activeTrace = useMemo(() => {
    if (filteredTraces.length === 0) return null;
    return filteredTraces.find(t => t.turn_id === selectedTurnId) || filteredTraces[0];
  }, [filteredTraces, selectedTurnId]);

  const activeTraceId = activeTrace ? getTraceId(activeTrace) : "";
  const activeDetailState = activeTraceId ? (detailMap[activeTraceId] || null) : null;

  useEffect(() => {
    if (viewMode === "traces" && activeTraceId) {
      loadTraceDetail(activeTraceId);
    }
  }, [viewMode, activeTraceId, loadTraceDetail]);

  useEffect(() => {
    if (viewMode === "sessions" && expandedTurnId) {
      loadTraceDetail(expandedTurnId);
    }
  }, [viewMode, expandedTurnId, loadTraceDetail]);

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
      detailCacheRef.current.clear();
      detailInFlightRef.current.clear();
      setDetailMap({});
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
      const tid = getTraceId(activeTrace);
      const payload = buildTraceExportPayload(activeTrace, detailMap[tid] || detailCacheRef.current.get(tid));
      taiJsonTep(`trace_${tid}_${activeTrace.git_sha || "local"}.json`, payload);
      return;
    }
    if (!activeSession || activeSession.traces.length === 0) return;
    taiJsonTep(`session_${shortId(activeSession.session_id, 12).replace(/[^a-zA-Z0-9_-]/g, "")}.json`, activeSession);
  }

  function boLoc() {
    setSearch("");
    setStatusFilter("all");
    setRouteFilter("all");
    setQuickFilter("all");
    setToolFilter("all");
    onClearInitialRoute?.();
  }

  const canExport =
    viewMode === "traces"
      ? Boolean(activeTrace && filteredTraces.length > 0)
      : Boolean(activeSession && activeSession.traces.length > 0);
  const coLoc =
    Boolean(search.trim()) ||
    statusFilter !== "all" ||
    routeFilter !== "all" ||
    quickFilter !== "all" ||
    toolFilter !== "all";
  const storageLabel = nhanLuuTru(du?.storage || "ram");
  const activeStatus = activeTrace ? getClientOutcomeInfo(activeTrace) : null;
  const activeTokens = activeTrace ? getTraceTokenTotals(activeTrace, activeDetailState?.data) : null;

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
        {toolOptions.length > 0 && (
          <select
            className="db-select"
            aria-label="Lọc theo công cụ"
            value={toolFilter}
            onChange={e => setToolFilter(e.target.value)}
          >
            <option value="all">Công cụ: Tất cả</option>
            {toolOptions.map(toolName => (
              <option key={toolName} value={toolName}>{toolName}</option>
            ))}
          </select>
        )}
        <div className="db-quick-filters" role="group" aria-label="Bộ lọc nhanh">
          <button
            type="button"
            className={`db-chip-btn${quickFilter === "all" ? " is-active" : ""}`}
            aria-pressed={quickFilter === "all"}
            onClick={() => setQuickFilter("all")}
          >
            Tất cả
          </button>
          <button
            type="button"
            className={`db-chip-btn${quickFilter === "error" ? " is-active is-err" : ""}`}
            aria-pressed={quickFilter === "error"}
            onClick={() => setQuickFilter(prev => (prev === "error" ? "all" : "error"))}
          >
            Chỉ xem lỗi
          </button>
          <button
            type="button"
            className={`db-chip-btn${quickFilter === "has_tool" ? " is-active" : ""}`}
            aria-pressed={quickFilter === "has_tool"}
            onClick={() => setQuickFilter(prev => (prev === "has_tool" ? "all" : "has_tool"))}
          >
            Có công cụ
          </button>
        </div>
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
                  const st = getClientOutcomeInfo(t);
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
                      <div className="db-row-title">{formatUserQueryLabel(t)}</div>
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
                    <div className="db-row-badges">
                      <button
                        type="button"
                        className="db-btn db-btn-xs"
                        onClick={xuatJson}
                        title="Tải JSON gộp cả tóm tắt trace và X-Ray chi tiết"
                      >
                        <Download size={12} aria-hidden="true" />
                        Tải JSON trace
                      </button>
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
                  </div>

                  <div className="db-qa-body">
                    <div>
                      <div className="db-qa-label">Khách hỏi</div>
                      <div className="db-qa-question">{formatUserQueryLabel(activeTrace, "–")}</div>
                    </div>
                    <ClientOutcomeBody trace={activeTrace} info={activeStatus} />
                  </div>

                  {/* Nguồn tham khảo đã trích + Kiểm trích dẫn bằng code ngay dưới câu trả lời */}
                  <CitedSourcesSection trace={activeTrace} embedded />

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
                  {activeTokens && (activeTokens.input > 0 || activeTokens.output > 0 || activeTokens.cached > 0 || activeTokens.reasoning > 0) && (
                    <div className="db-token-strip db-num" aria-label="Tổng token lượt này">
                      <span className="db-token-strip-lbl">Token lượt này:</span>
                      <span>Vào <b>{dinhDangSo(activeTokens.input)}</b></span>
                      <span>Cache <b>{dinhDangSo(activeTokens.cached)}</b>
                        {activeTokens.input > 0 ? ` (${dinhDangPhanTram(activeTokens.cached, activeTokens.input)})` : ""}
                      </span>
                      <span>Suy luận <b>{dinhDangSo(activeTokens.reasoning)}</b></span>
                      <span>Ra <b>{dinhDangSo(activeTokens.output)}</b></span>
                    </div>
                  )}
                </article>

                <TraceTechDetails
                  trace={activeTrace}
                  selectedSpanId={selectedSpanId}
                  onSelectSpan={setSelectedSpanId}
                  detailState={activeDetailState}
                  onRetryDetail={() => loadTraceDetail(activeTraceId, { force: true })}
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
                          {!s.hasError && s.hasRetracted && <span className="db-tag is-err">Có thu hồi</span>}
                          {!s.hasError && !s.hasRetracted && s.hasUnchanged && (
                            <span className="db-tag is-warn">
                              {s.hasUpdated ? "Có lượt giữ nguyên" : "Không đổi lịch"}
                            </span>
                          )}
                          {!s.hasError && !s.hasRetracted && !s.hasUnchanged && s.hasRefusal && (
                            <span className="db-tag is-warn">Chưa đủ TT</span>
                          )}
                          {!s.hasError && !s.hasRetracted && !s.hasUnchanged && !s.hasRefusal && s.hasUpdated && (
                            <span className="db-tag is-ok">Đã đổi lịch</span>
                          )}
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
                      const st = getClientOutcomeInfo(t);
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
                            <div className="db-bubble-user">{formatUserQueryLabel(t)}</div>
                            <ClientOutcomeBody trace={t} info={st} compact />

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
                                detailState={detailMap[getTraceId(t)] || null}
                                onRetryDetail={() => loadTraceDetail(getTraceId(t), { force: true })}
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
