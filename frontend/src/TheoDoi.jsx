import { lazy, Suspense, useCallback, useEffect, useRef, useState } from "react";
import "./co.css";
import "./components/studio/studio.css";
import RuntimeStrip, { danhGiaTrangThaiHeThong } from "./components/studio/RuntimeStrip.jsx";
import TabSucKhoeLlm from "./components/studio/TabSucKhoeLlm.jsx";
import { dinhDangSo, goiStudioJson, HEADER_KHOA, thongDiepLoi } from "./components/studio/studioApi.js";

const TabLiveTrace = lazy(() => import("./components/studio/TabLiveTrace.jsx"));
const TabLoHongTriThuc = lazy(() => import("./components/studio/TabLoHongTriThuc.jsx"));
const TabPartnerStudio = lazy(() => import("./components/studio/TabPartnerStudio.jsx"));

// Trang theo dõi hệ thống (`#/theo-doi`):
// - PA1 Local: thử gọi `/api/theo_doi/runtime` không kèm khoá. Nếu HTTP 200 ⇒ mở thẳng ("Mở trực tiếp (Local)").
// - HTTP 403/429 ⇒ hiện form nhập khoá, chỉ giữ trong RAM của phiên React (không lưu xuống bộ nhớ trình duyệt).
// - HTTP 503/404 hoặc lỗi kết nối ⇒ báo chưa thể mở trang theo dõi và cho phép thử lại (không hỏi khoá).
const TABS = [
  { id: "llm", nhan: "Tổng quan" },
  { id: "traces", nhan: "Lịch sử hỏi đáp" },
  { id: "gaps", nhan: "Góp ý & Kho bài" },
  { id: "partners", nhan: "Đối tác QR" },
];

export default function TheoDoi() {
  const [dangDoLocal, setDangDoLocal] = useState(true);
  const [cheDoKhongKhoa, setCheDoKhongKhoa] = useState(false);
  const [trangThaiMo, setTrangThaiMo] = useState("can_khoa");
  const [khoaNhap, setKhoaNhap] = useState("");
  const [khoaDung, setKhoaDung] = useState("");
  const [moKhoaPanel, setMoKhoaPanel] = useState(false);

  const [du, setDu] = useState(null);
  const [bao, setBao] = useState("");
  const [dangTai, setDangTai] = useState(false);
  const [tab, setTab] = useState("llm");
  const [infraOpen, setInfraOpen] = useState(false);
  const [traceRouteFilter, setTraceRouteFilter] = useState("");
  const [autoRefresh, setAutoRefresh] = useState(true);
  const [traceLimit, setTraceLimit] = useState(100);

  const [runtimeState, setRuntimeState] = useState({ daTai: false, dang: false, du: null, loi: "" });
  const [llmDays, setLlmDays] = useState(14);
  const [llmState, setLlmState] = useState({ daTai: false, dang: false, du: null, loi: "" });
  const [traceState, setTraceState] = useState({ daTai: false, dang: false, du: null, loi: "" });
  const [sessionState, setSessionState] = useState({ daTai: false, dang: false, du: null, loi: "" });
  const [gapState, setGapState] = useState({ daTai: false, dang: false, du: null, loi: "" });
  const [qrDays, setQrDays] = useState(30);
  const [qrState, setQrState] = useState({ daTai: false, dang: false, du: null, loi: "" });
  const [tokenMoi, setTokenMoi] = useState(null);

  const phienRef = useRef(0);
  const traceInFlightRef = useRef(false);
  const daXacThuc = Boolean(cheDoKhongKhoa || (khoaDung && du));
  const khoaHieuLuc = cheDoKhongKhoa ? "" : khoaDung;

  const taiRuntime = useCallback(async (khoa, phien) => {
    setRuntimeState(prev => ({ ...prev, dang: true, loi: "" }));
    try {
      const data = await goiStudioJson("/api/theo_doi/runtime", khoa);
      if (phienRef.current !== phien) return;
      setRuntimeState({ daTai: true, dang: false, du: data, loi: "" });
    } catch (err) {
      if (phienRef.current !== phien) return;
      setRuntimeState(prev => ({
        ...prev,
        daTai: true,
        dang: false,
        loi: err?.message || "Chưa tải được trạng thái hạ tầng.",
      }));
    }
  }, []);

  const taiTongQuanLog = useCallback(async (khoa, phien) => {
    try {
      const data = await goiStudioJson("/api/theo_doi", khoa);
      if (phienRef.current !== phien) return;
      setDu(data);
    } catch (err) {
      if (phienRef.current !== phien) return;
      setDu(prev => prev || { ngay: [], so_ngay: 14, bo_model_gia: 0, bo_dong_hong: 0, doc_luc: "" });
      setBao(err?.message || "Chưa tải được nhật ký ứng dụng.");
    }
  }, []);

  const taiLlm = useCallback(async (khoa, days, phien) => {
    setLlmState(prev => ({ ...prev, dang: true, loi: "" }));
    try {
      const data = await goiStudioJson(`/api/theo_doi/llm_turns?days=${days}`, khoa);
      if (phienRef.current !== phien) return;
      setLlmState({ daTai: true, dang: false, du: data, loi: "" });
    } catch (err) {
      if (phienRef.current !== phien) return;
      setLlmState(prev => ({
        ...prev,
        daTai: true,
        dang: false,
        loi: err?.message || "Chưa tải được bảng thống kê SQLite WAL.",
      }));
    }
  }, []);

  const taiTraces = useCallback(async (khoa, phien, limitVal = 100, { quiet = false } = {}) => {
    if (traceInFlightRef.current) return;
    traceInFlightRef.current = true;
    if (!quiet) {
      setTraceState(prev => ({ ...prev, dang: true, loi: "" }));
      setSessionState(prev => ({ ...prev, dang: true, loi: "" }));
    }
    try {
      const [resTraces, resSessions] = await Promise.allSettled([
        goiStudioJson(`/api/theo_doi/traces?limit=${limitVal}`, khoa),
        goiStudioJson("/api/theo_doi/sessions?limit=50", khoa),
      ]);
      if (phienRef.current !== phien) return;
      if (resTraces.status === "fulfilled") {
        setTraceState({ daTai: true, dang: false, du: resTraces.value, loi: "" });
      } else {
        setTraceState(prev => ({
          ...prev,
          daTai: true,
          dang: false,
          loi: resTraces.reason?.message || "Chưa tải được lịch sử hỏi đáp.",
        }));
      }
      if (resSessions.status === "fulfilled") {
        setSessionState({ daTai: true, dang: false, du: resSessions.value, loi: "" });
      } else {
        setSessionState(prev => ({ ...prev, daTai: true, dang: false, loi: "" }));
      }
    } finally {
      traceInFlightRef.current = false;
    }
  }, []);

  const taiGaps = useCallback(async (khoa, phien) => {
    setGapState(prev => ({ ...prev, dang: true, loi: "" }));
    try {
      const data = await goiStudioJson("/api/theo_doi/knowledge_gaps", khoa);
      if (phienRef.current !== phien) return;
      setGapState({ daTai: true, dang: false, du: data, loi: "" });
    } catch (err) {
      if (phienRef.current !== phien) return;
      setGapState(prev => ({
        ...prev,
        daTai: true,
        dang: false,
        loi: err?.message || "Chưa tải được dữ liệu góp ý.",
      }));
    }
  }, []);

  const taiQr = useCallback(async (khoa, days, phien) => {
    setQrState(prev => ({ ...prev, dang: true, loi: "" }));
    try {
      const data = await goiStudioJson(`/api/theo_doi/qr_scans?days=${days}`, khoa);
      if (phienRef.current !== phien) return;
      setQrState({ daTai: true, dang: false, du: data, loi: "" });
    } catch (err) {
      if (phienRef.current !== phien) return;
      setQrState(prev => ({
        ...prev,
        daTai: true,
        dang: false,
        loi: err?.message || "Chưa tải được dữ liệu đối tác QR.",
      }));
    }
  }, []);

  // PA1: Thử gọi `/api/theo_doi/runtime` không cần khoá để phân biệt: 200 (mở thẳng local), 403/429 (cần khoá), 503/404/lỗi (chưa cấu hình).
  const thuKetNoiBanDau = useCallback(async () => {
    const phien = phienRef.current + 1;
    phienRef.current = phien;
    setDangDoLocal(true);
    setBao("");

    try {
      const res = await fetch("/api/theo_doi/runtime");
      if (phienRef.current !== phien) return;
      if (res.status === 200) {
        const rtData = await res.json();
        if (phienRef.current !== phien) return;
        setCheDoKhongKhoa(true);
        setKhoaDung("");
        setBao("");
        setRuntimeState({ daTai: true, dang: false, du: rtData, loi: "" });
        setDangDoLocal(false);
        taiTongQuanLog("", phien);
        taiLlm("", 14, phien);
        return;
      }
      setCheDoKhongKhoa(false);
      if (res.status === 403) {
        setTrangThaiMo("can_khoa");
      } else if (res.status === 429) {
        setTrangThaiMo("can_khoa");
        setBao(thongDiepLoi(429));
      } else {
        setTrangThaiMo("chua_cau_hinh");
      }
      setDangDoLocal(false);
    } catch {
      if (phienRef.current !== phien) return;
      setCheDoKhongKhoa(false);
      setTrangThaiMo("chua_cau_hinh");
      setDangDoLocal(false);
    }
  }, [taiLlm, taiTongQuanLog]);

  useEffect(() => {
    thuKetNoiBanDau();
    return () => {
      phienRef.current += 1;
    };
  }, [thuKetNoiBanDau]);

  async function xemBangKhoa(e) {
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
        setCheDoKhongKhoa(false);
        setDu(json);
        setKhoaDung(khoa);
        setMoKhoaPanel(false);
        setRuntimeState({ daTai: false, dang: false, du: null, loi: "" });
        setLlmState({ daTai: false, dang: false, du: null, loi: "" });
        setTraceState({ daTai: false, dang: false, du: null, loi: "" });
        setSessionState({ daTai: false, dang: false, du: null, loi: "" });
        setGapState({ daTai: false, dang: false, du: null, loi: "" });
        setQrState({ daTai: false, dang: false, du: null, loi: "" });
        taiRuntime(khoa, phien);
        if (tab === "llm") taiLlm(khoa, llmDays, phien);
        else if (tab === "traces") taiTraces(khoa, phien, traceLimit);
        else if (tab === "gaps") taiGaps(khoa, phien);
        else if (tab === "partners") taiQr(khoa, qrDays, phien);
      } else if (r.status === 503 || r.status === 404) {
        setTrangThaiMo("chua_cau_hinh");
        setBao("");
      } else {
        setBao(
          r.status === 403
            ? "Sai khoá quản trị."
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

  function khoaLai() {
    phienRef.current += 1;
    setKhoaDung("");
    setKhoaNhap("");
    setDu(null);
    setMoKhoaPanel(false);
    setTrangThaiMo("can_khoa");
    setTokenMoi(null);
    setRuntimeState({ daTai: false, dang: false, du: null, loi: "" });
    setLlmState({ daTai: false, dang: false, du: null, loi: "" });
    setTraceState({ daTai: false, dang: false, du: null, loi: "" });
    setSessionState({ daTai: false, dang: false, du: null, loi: "" });
    setGapState({ daTai: false, dang: false, du: null, loi: "" });
    setQrState({ daTai: false, dang: false, du: null, loi: "" });
  }

  // Nạp dữ liệu theo tab đang chọn (lazy-load).
  useEffect(() => {
    if (!daXacThuc) return;
    const phien = phienRef.current;
    if (tab === "llm" && !llmState.daTai && !llmState.dang) taiLlm(khoaHieuLuc, llmDays, phien);
    if (tab === "traces" && !traceState.daTai && !traceState.dang) taiTraces(khoaHieuLuc, phien, traceLimit);
    if (tab === "gaps" && !gapState.daTai && !gapState.dang) taiGaps(khoaHieuLuc, phien);
    if (tab === "partners" && !qrState.daTai && !qrState.dang) taiQr(khoaHieuLuc, qrDays, phien);
  }, [
    tab,
    daXacThuc,
    khoaHieuLuc,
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
    traceLimit,
    taiLlm,
    taiTraces,
    taiGaps,
    taiQr,
  ]);

  // Tự cập nhật 5s thông minh: CHỈ chạy khi đang mở tab `traces`, bật `autoRefresh`, và cửa sổ đang hiển thị.
  useEffect(() => {
    if (!daXacThuc || tab !== "traces" || !autoRefresh) return undefined;
    const phien = phienRef.current;

    const tick = () => {
      if (document.visibilityState !== "visible") return;
      taiTraces(khoaHieuLuc, phien, traceLimit, { quiet: true });
    };

    const timer = window.setInterval(tick, 5000);
    const onVis = () => {
      if (document.visibilityState === "visible") tick();
    };
    document.addEventListener("visibilitychange", onVis);

    return () => {
      window.clearInterval(timer);
      document.removeEventListener("visibilitychange", onVis);
    };
  }, [daXacThuc, tab, autoRefresh, khoaHieuLuc, traceLimit, taiTraces]);

  function doiLlmDays(days) {
    setLlmDays(days);
    taiLlm(khoaHieuLuc, days, phienRef.current);
  }

  function doiQrDays(days) {
    setQrDays(days);
    taiQr(khoaHieuLuc, days, phienRef.current);
  }

  const refreshTraces = useCallback(() => {
    const phien = phienRef.current;
    taiTraces(khoaHieuLuc, phien, traceLimit);
    taiRuntime(khoaHieuLuc, phien);
  }, [khoaHieuLuc, traceLimit, taiTraces, taiRuntime]);

  const loadAllTraces = useCallback(() => {
    setTraceLimit(500);
    taiTraces(khoaHieuLuc, phienRef.current, 500);
  }, [khoaHieuLuc, taiTraces]);

  function soiTraceNhanh(route) {
    setTraceRouteFilter(route || "");
    setTab("traces");
    taiTraces(khoaHieuLuc, phienRef.current, traceLimit);
  }

  const statusInfo = danhGiaTrangThaiHeThong(runtimeState.du, runtimeState.loi);
  const ringCount = traceState.du?.count ?? runtimeState.du?.live_trace_ring?.count ?? null;
  const gapCount = gapState.du?.tong_su_kien ?? null;
  const partnerCount = qrState.du?.doi_tac?.length ?? null;
  const updatedLabel = runtimeState.du?.doc_luc || du?.doc_luc || "";

  return (
    <div className="khung td-trang">
      {/* Header 1 dòng gọn gàng */}
      <header className="db-head">
        <div className="db-head-left">
          <h1 className="db-title">Theo dõi hệ thống</h1>
          {daXacThuc && (
            <button
              type="button"
              className="db-status-trigger"
              aria-expanded={infraOpen}
              onClick={() => setInfraOpen(prev => !prev)}
              title="Bấm để mở hoặc thu gọn chi tiết hạ tầng"
            >
              <span className={`db-dot ${statusInfo.dotCls}`} />
              <span>{statusInfo.label}</span>
              {statusInfo.detail && <span className="db-status-detail">· {statusInfo.detail}</span>}
              <span className="db-muted" aria-hidden="true">{infraOpen ? "▴" : "▾"}</span>
            </button>
          )}
        </div>

        <div className="db-head-right">
          {daXacThuc && updatedLabel && (
            <span className="db-muted db-num">Cập nhật {String(updatedLabel).slice(0, 5)}</span>
          )}
          {cheDoKhongKhoa && (
            <span className="db-mode-pill" title="Máy chủ nội bộ cho phép mở trực tiếp không cần khoá">
              Mở trực tiếp (Local)
            </span>
          )}
          {!cheDoKhongKhoa && daXacThuc && (
            <button
              type="button"
              className="db-btn"
              onClick={() => setMoKhoaPanel(prev => !prev)}
            >
              Đã mở khóa
            </button>
          )}
        </div>
      </header>

      {/* Đang kiểm tra chế độ mở trực tiếp local */}
      {dangDoLocal && (
        <p className="db-muted" role="status">Đang kiểm tra kết nối máy chủ…</p>
      )}

      {/* Phân biệt trạng thái chưa cấu hình máy chủ (503/404) với trạng thái cần nhập khoá (403/429) */}
      {!dangDoLocal && !daXacThuc && trangThaiMo === "chua_cau_hinh" && (
        <section className="db-auth-card" aria-label="Trạng thái trang theo dõi">
          <h2>Chưa thể mở trang theo dõi</h2>
          <p>Chưa thể mở trang theo dõi. Kiểm tra cấu hình máy chủ hoặc thử lại.</p>
          <div className="db-auth-form">
            <button type="button" className="db-btn db-btn-primary" onClick={thuKetNoiBanDau}>
              Thử lại
            </button>
          </div>
        </section>
      )}

      {!dangDoLocal && !daXacThuc && trangThaiMo === "can_khoa" && (
        <section className="db-auth-card" aria-label="Xác thực quản trị">
          <h2>Nhập khoá quản trị</h2>
          <p>Máy chủ này yêu cầu khoá để xem số liệu vận hành và lịch sử hỏi đáp.</p>
          <form className="db-auth-form" onSubmit={xemBangKhoa}>
            <label htmlFor="td-khoa-o" className="sr-only">Khoá quản trị</label>
            <input
              id="td-khoa-o"
              type="password"
              className="db-input"
              autoComplete="off"
              placeholder="Nhập khoá quản trị…"
              value={khoaNhap}
              onChange={e => setKhoaNhap(e.target.value)}
            />
            <button type="submit" className="db-btn db-btn-primary" disabled={!khoaNhap || dangTai}>
              {dangTai ? "Đang mở…" : "Mở trang"}
            </button>
          </form>
          {bao && <p role="alert" className="db-alert">{bao}</p>}
        </section>
      )}

      {/* Thanh đổi khoá / khóa lại khi bấm nút "Đã mở khóa" */}
      {!cheDoKhongKhoa && daXacThuc && moKhoaPanel && (
        <form className="db-auth-inline" onSubmit={xemBangKhoa}>
          <label htmlFor="td-khoa-doi" className="db-muted">Đổi khoá:</label>
          <input
            id="td-khoa-doi"
            type="password"
            className="db-input"
            autoComplete="off"
            value={khoaNhap}
            onChange={e => setKhoaNhap(e.target.value)}
          />
          <button type="submit" className="db-btn db-btn-primary" disabled={!khoaNhap || dangTai}>
            Áp dụng
          </button>
          <button type="button" className="db-btn db-btn-danger" onClick={khoaLai}>
            Khóa lại
          </button>
          {bao && <span role="alert" className="db-txt-err">{bao}</span>}
        </form>
      )}

      {/* Nội dung Dashboard sau khi xác thực hoặc mở trực tiếp local */}
      {daXacThuc && (
        <>
          {infraOpen && (
            <RuntimeStrip
              du={runtimeState.du}
              dangTai={runtimeState.dang}
              loi={runtimeState.loi}
              onTaiLai={() => taiRuntime(khoaHieuLuc, phienRef.current)}
            />
          )}

          <nav className="db-tabs" role="tablist" aria-label="Phân khu theo dõi">
            {TABS.map(({ id, nhan }) => {
              let count = null;
              if (id === "traces" && ringCount != null) count = dinhDangSo(ringCount);
              if (id === "gaps" && gapCount != null) count = dinhDangSo(gapCount);
              if (id === "partners" && partnerCount != null) count = dinhDangSo(partnerCount);
              return (
                <button
                  key={id}
                  id={`stu-tab-${id}`}
                  type="button"
                  role="tab"
                  className="db-tab"
                  aria-selected={tab === id}
                  aria-controls={`stu-panel-${id}`}
                  onClick={() => setTab(id)}
                >
                  <span>{nhan}</span>
                  {count !== null && <span className="db-tab-count">{count}</span>}
                </button>
              );
            })}
          </nav>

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
                  const phien = phienRef.current;
                  taiTongQuanLog(khoaHieuLuc, phien);
                  taiLlm(khoaHieuLuc, llmDays, phien);
                  taiRuntime(khoaHieuLuc, phien);
                }}
                soTrace={ringCount || 0}
                onXemLuotMoiNhat={() => setTab("traces")}
              />
            )}
            {tab !== "llm" && (
              <Suspense fallback={<p className="db-muted" role="status">Đang mở phân khu…</p>}>
                {tab === "traces" && (
                  <TabLiveTrace
                    khoa={khoaHieuLuc}
                    coQuyen={daXacThuc}
                    du={traceState.du}
                    duSessions={sessionState.du}
                    dangTai={traceState.dang}
                    loi={traceState.loi}
                    initialRoute={traceRouteFilter}
                    onClearInitialRoute={() => setTraceRouteFilter("")}
                    autoRefresh={autoRefresh}
                    onChangeAutoRefresh={setAutoRefresh}
                    traceLimit={traceLimit}
                    onLoadAll={loadAllTraces}
                    onTaiLai={refreshTraces}
                    onCleared={refreshTraces}
                  />
                )}
                {tab === "gaps" && (
                  <TabLoHongTriThuc
                    khoa={khoaHieuLuc}
                    coQuyen={daXacThuc}
                    du={gapState.du}
                    dangTai={gapState.dang}
                    loi={gapState.loi}
                    onTaiLai={() => taiGaps(khoaHieuLuc, phienRef.current)}
                    onSoiTraceRoute={soiTraceNhanh}
                  />
                )}
                {tab === "partners" && (
                  <TabPartnerStudio
                    khoa={khoaHieuLuc}
                    coQuyen={daXacThuc}
                    du={qrState.du}
                    days={qrDays}
                    dangTai={qrState.dang}
                    loi={qrState.loi}
                    tokenMoi={tokenMoi}
                    onDoiNgay={doiQrDays}
                    onTaiLai={() => taiQr(khoaHieuLuc, qrDays, phienRef.current)}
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
