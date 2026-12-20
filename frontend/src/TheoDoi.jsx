import { lazy, Suspense, useCallback, useEffect, useRef, useState } from "react";
import { Activity, AlertTriangle, ListTree, QrCode } from "lucide-react";
import "./co.css";
import "./components/studio/studio.css";
import RuntimeStrip from "./components/studio/RuntimeStrip.jsx";
import TabSucKhoeLlm from "./components/studio/TabSucKhoeLlm.jsx";
import { goiStudioJson, HEADER_KHOA, thongDiepLoi } from "./components/studio/studioApi.js";

const TabLiveTrace = lazy(() => import("./components/studio/TabLiveTrace.jsx"));
const TabLoHongTriThuc = lazy(() => import("./components/studio/TabLoHongTriThuc.jsx"));
const TabPartnerStudio = lazy(() => import("./components/studio/TabPartnerStudio.jsx"));

// Trang theo dõi cho CHỦ dự án: KHÔNG có trong menu, vào bằng địa chỉ `#/theo-doi`.
// Khoá quản trị gửi ở header `X-Khoa-Theo-Doi`, chỉ giữ trong bộ nhớ RAM của trang (tải lại là nhập lại;
// không lưu xuống bộ nhớ bền của trình duyệt, không nằm trong URL). File tải riêng (`lazy` ở `App.jsx`).
const TABS = [
  { id: "llm", nhan: "Sức khỏe LLM", Icon: Activity },
  { id: "traces", nhan: "Live Trace", Icon: ListTree },
  { id: "gaps", nhan: "Lỗ hổng tri thức", Icon: AlertTriangle },
  { id: "partners", nhan: "Partner Studio", Icon: QrCode },
];

export default function TheoDoi() {
  const [khoaNhap, setKhoaNhap] = useState("");
  const [khoaDung, setKhoaDung] = useState("");
  const [du, setDu] = useState(null);
  const [bao, setBao] = useState("");
  const [dangTai, setDangTai] = useState(false);
  const [tab, setTab] = useState("llm");
  const [traceRouteFilter, setTraceRouteFilter] = useState("");

  const [runtimeState, setRuntimeState] = useState({ daTai: false, dang: false, du: null, loi: "" });
  const [llmDays, setLlmDays] = useState(7);
  const [llmState, setLlmState] = useState({ daTai: false, dang: false, du: null, loi: "" });
  const [traceState, setTraceState] = useState({ daTai: false, dang: false, du: null, loi: "" });
  const [sessionState, setSessionState] = useState({ daTai: false, dang: false, du: null, loi: "" });
  const [gapState, setGapState] = useState({ daTai: false, dang: false, du: null, loi: "" });
  const [qrDays, setQrDays] = useState(30);
  const [qrState, setQrState] = useState({ daTai: false, dang: false, du: null, loi: "" });
  const [tokenMoi, setTokenMoi] = useState(null);
  const phienRef = useRef(0);

  const taiRuntime = useCallback(async (khoa, phien) => {
    if (!khoa) return;
    setRuntimeState(prev => ({ ...prev, dang: true, loi: "" }));
    try {
      const data = await goiStudioJson("/api/theo_doi/runtime", khoa);
      if (phienRef.current !== phien) return;
      setRuntimeState({ daTai: true, dang: false, du: data, loi: "" });
    } catch (err) {
      if (phienRef.current !== phien) return;
      setRuntimeState(prev => ({ ...prev, daTai: true, dang: false, loi: err?.message || "Chưa tải được trạng thái hạ tầng." }));
    }
  }, []);

  const taiLlm = useCallback(async (khoa, days, phien) => {
    if (!khoa) return;
    setLlmState(prev => ({ ...prev, dang: true, loi: "" }));
    try {
      const data = await goiStudioJson(`/api/theo_doi/llm_turns?days=${days}`, khoa);
      if (phienRef.current !== phien) return;
      setLlmState({ daTai: true, dang: false, du: data, loi: "" });
    } catch (err) {
      if (phienRef.current !== phien) return;
      setLlmState(prev => ({ ...prev, daTai: true, dang: false, loi: err?.message || "Chưa tải được llm_turns." }));
    }
  }, []);

  const taiTraces = useCallback(async (khoa, phien) => {
    if (!khoa) return;
    setTraceState(prev => ({ ...prev, dang: true, loi: "" }));
    setSessionState(prev => ({ ...prev, dang: true, loi: "" }));
    const [resTraces, resSessions] = await Promise.allSettled([
      goiStudioJson("/api/theo_doi/traces?limit=200", khoa),
      goiStudioJson("/api/theo_doi/sessions?limit=50", khoa),
    ]);
    if (phienRef.current !== phien) return;
    if (resTraces.status === "fulfilled") {
      setTraceState({ daTai: true, dang: false, du: resTraces.value, loi: "" });
    } else {
      setTraceState(prev => ({ ...prev, daTai: true, dang: false, loi: resTraces.reason?.message || "Chưa tải được Live Trace." }));
    }
    if (resSessions.status === "fulfilled") {
      setSessionState({ daTai: true, dang: false, du: resSessions.value, loi: "" });
    } else {
      setSessionState(prev => ({ ...prev, daTai: true, dang: false, loi: resSessions.reason?.message || "" }));
    }
  }, []);

  const taiGaps = useCallback(async (khoa, phien) => {
    if (!khoa) return;
    setGapState(prev => ({ ...prev, dang: true, loi: "" }));
    try {
      const data = await goiStudioJson("/api/theo_doi/knowledge_gaps", khoa);
      if (phienRef.current !== phien) return;
      setGapState({ daTai: true, dang: false, du: data, loi: "" });
    } catch (err) {
      if (phienRef.current !== phien) return;
      setGapState(prev => ({ ...prev, daTai: true, dang: false, loi: err?.message || "Chưa tải được lỗ hổng tri thức." }));
    }
  }, []);

  const taiQr = useCallback(async (khoa, days, phien) => {
    if (!khoa) return;
    setQrState(prev => ({ ...prev, dang: true, loi: "" }));
    try {
      const data = await goiStudioJson(`/api/theo_doi/qr_scans?days=${days}`, khoa);
      if (phienRef.current !== phien) return;
      setQrState({ daTai: true, dang: false, du: data, loi: "" });
    } catch (err) {
      if (phienRef.current !== phien) return;
      setQrState(prev => ({ ...prev, daTai: true, dang: false, loi: err?.message || "Chưa tải được dữ liệu đối tác." }));
    }
  }, []);

  async function xem(e) {
    e.preventDefault();
    const khoa = khoaNhap;
    const phien = phienRef.current + 1;
    phienRef.current = phien;
    setDangTai(true);
    setBao("");
    setTokenMoi(null);
    try {
      const r = await fetch("/api/theo_doi", { headers: { [HEADER_KHOA]: khoa } });
      if (phienRef.current !== phien) return;
      if (r.ok) {
        const json = await r.json();
        if (phienRef.current !== phien) return;
        setDu(json);
        setKhoaDung(khoa);
        setRuntimeState({ daTai: false, dang: false, du: null, loi: "" });
        setLlmState({ daTai: false, dang: false, du: null, loi: "" });
        setTraceState({ daTai: false, dang: false, du: null, loi: "" });
        setSessionState({ daTai: false, dang: false, du: null, loi: "" });
        setGapState({ daTai: false, dang: false, du: null, loi: "" });
        setQrState({ daTai: false, dang: false, du: null, loi: "" });
        taiRuntime(khoa, phien);
        if (tab === "llm") taiLlm(khoa, llmDays, phien);
        else if (tab === "traces") taiTraces(khoa, phien);
        else if (tab === "gaps") taiGaps(khoa, phien);
        else if (tab === "partners") taiQr(khoa, qrDays, phien);
      } else {
        setDu(null);
        setKhoaDung("");
        setBao(
          r.status === 403
            ? "Sai khoá."
            : r.status === 429
              ? thongDiepLoi(429)
              : "Trang theo dõi chưa bật trên máy chủ này.",
        );
      }
    } catch {
      if (phienRef.current === phien) setBao("Chưa tải được số liệu. Thử lại.");
    } finally {
      if (phienRef.current === phien) setDangTai(false);
    }
  }

  useEffect(() => {
    if (!khoaDung || !du) return;
    const phien = phienRef.current;
    if (tab === "llm" && !llmState.daTai && !llmState.dang) taiLlm(khoaDung, llmDays, phien);
    if (tab === "traces" && !traceState.daTai && !traceState.dang) taiTraces(khoaDung, phien);
    if (tab === "gaps" && !gapState.daTai && !gapState.dang) taiGaps(khoaDung, phien);
    if (tab === "partners" && !qrState.daTai && !qrState.dang) taiQr(khoaDung, qrDays, phien);
  }, [
    tab,
    khoaDung,
    du,
    llmState.daTai,
    llmState.dang,
    traceState.daTai,
    traceState.dang,
    gapState.daTai,
    gapState.dang,
    qrState.daTai,
    qrState.dang,
    llmDays,
    qrDays,
    taiLlm,
    taiTraces,
    taiGaps,
    taiQr,
  ]);

  function doiLlmDays(days) {
    setLlmDays(days);
    taiLlm(khoaDung, days, phienRef.current);
  }

  function doiQrDays(days) {
    setQrDays(days);
    taiQr(khoaDung, days, phienRef.current);
  }

  const refreshTraces = useCallback(() => {
    const phien = phienRef.current;
    taiTraces(khoaDung, phien);
    taiRuntime(khoaDung, phien);
  }, [khoaDung, taiTraces, taiRuntime]);

  function soiTraceNhanh(route) {
    setTraceRouteFilter(route || "");
    setTab("traces");
    if (khoaDung) taiTraces(khoaDung, phienRef.current);
  }

  const ringInfo = runtimeState.du?.live_trace_ring || null;
  const traceCountBadge = traceState.du
    ? `${traceState.du.count ?? 0}/${traceState.du.capacity ?? 500}`
    : ringInfo
      ? `${ringInfo.count ?? 0}/${ringInfo.capacity ?? 500}`
      : null;

  return (
    <div className="khung co-than td-trang">
      <div className="stu-head">
        <span className="stu-eyebrow">Quản trị nội bộ · Observability</span>
        <h1 className="co-h">Theo dõi &amp; Studio</h1>
        <p className="co-p">
          Trang riêng của chủ dự án (bảo vệ bằng khoá quản trị): giám sát hạ tầng, sức khỏe mô hình, Live Trace đầy đủ kiểu Langfuse (câu hỏi, câu trả lời, embedding, tài liệu truy xuất, thác nước 8 chặng, theo dõi phiên), lỗ hổng tri thức và quản trị token đối tác QR.
        </p>
      </div>

      <form className="td-khoa" onSubmit={xem}>
        <label htmlFor="td-khoa-o">Khoá quản trị</label>
        <input
          id="td-khoa-o"
          type="password"
          autoComplete="off"
          value={khoaNhap}
          onChange={e => setKhoaNhap(e.target.value)}
        />
        <button type="submit" className="nut nut-chinh" disabled={!khoaNhap || dangTai}>
          {du ? "Tải lại" : "Xem"}
        </button>
        {bao && <span role="alert" className="td-bao">{bao}</span>}
      </form>

      {du && (
        <>
          <RuntimeStrip
            du={runtimeState.du}
            dangTai={runtimeState.dang}
            loi={runtimeState.loi}
            onTaiLai={() => taiRuntime(khoaDung, phienRef.current)}
          />

          <div className="stu-tabs" role="tablist" aria-label="Phân khu Studio">
            {TABS.map(({ id, nhan, Icon }) => (
              <button
                key={id}
                id={`stu-tab-${id}`}
                type="button"
                role="tab"
                className="stu-tab"
                aria-selected={tab === id}
                aria-controls={`stu-panel-${id}`}
                onClick={() => setTab(id)}
              >
                <Icon size={15} aria-hidden="true" />
                <span>{nhan}</span>
                {id === "traces" && traceCountBadge && (
                  <span className="stu-tab-pill">{traceCountBadge}</span>
                )}
              </button>
            ))}
          </div>

          <div id={`stu-panel-${tab}`} role="tabpanel" aria-labelledby={`stu-tab-${tab}`}>
            {tab === "llm" && (
              <TabSucKhoeLlm
                duLog={du}
                duLlm={llmState.du}
                duRuntime={runtimeState.du}
                days={llmDays}
                dangTai={llmState.dang}
                loi={llmState.loi}
                onDoiNgay={doiLlmDays}
                onTaiLai={() => {
                  taiLlm(khoaDung, llmDays, phienRef.current);
                  taiRuntime(khoaDung, phienRef.current);
                }}
              />
            )}
            {tab !== "llm" && (
              <Suspense fallback={<p className="co-cho-nhan" role="status">Đang mở phân khu…</p>}>
                {tab === "traces" && (
                  <TabLiveTrace
                    khoa={khoaDung}
                    du={traceState.du}
                    duSessions={sessionState.du}
                    dangTai={traceState.dang}
                    loi={traceState.loi}
                    initialRoute={traceRouteFilter}
                    onClearInitialRoute={() => setTraceRouteFilter("")}
                    onTaiLai={refreshTraces}
                    onCleared={refreshTraces}
                  />
                )}
                {tab === "gaps" && (
                  <TabLoHongTriThuc
                    khoa={khoaDung}
                    du={gapState.du}
                    dangTai={gapState.dang}
                    loi={gapState.loi}
                    onTaiLai={() => taiGaps(khoaDung, phienRef.current)}
                    onSoiTraceRoute={soiTraceNhanh}
                  />
                )}
                {tab === "partners" && (
                  <TabPartnerStudio
                    khoa={khoaDung}
                    du={qrState.du}
                    days={qrDays}
                    dangTai={qrState.dang}
                    loi={qrState.loi}
                    tokenMoi={tokenMoi}
                    onDoiNgay={doiQrDays}
                    onTaiLai={() => taiQr(khoaDung, qrDays, phienRef.current)}
                    onTokenMoi={setTokenMoi}
                    onAnToken={() => setTokenMoi(null)}
                  />
                )}
              </Suspense>
            )}
          </div>
        </>
      )}
    </div>
  );
}
