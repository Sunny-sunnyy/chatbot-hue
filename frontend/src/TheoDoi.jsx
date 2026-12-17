import { lazy, Suspense, useCallback, useEffect, useRef, useState } from "react";
import { Activity, AlertTriangle, QrCode } from "lucide-react";
import "./co.css";
import "./components/studio/studio.css";
import TabSucKhoeLlm from "./components/studio/TabSucKhoeLlm.jsx";
import { goiStudioJson, HEADER_KHOA, thongDiepLoi } from "./components/studio/studioApi.js";

const TabLoHongTriThuc = lazy(() => import("./components/studio/TabLoHongTriThuc.jsx"));
const TabPartnerStudio = lazy(() => import("./components/studio/TabPartnerStudio.jsx"));

// Trang theo dõi cho CHỦ dự án: KHÔNG có trong menu, vào bằng địa chỉ `#/theo-doi`.
// Khoá quản trị gửi ở header `X-Khoa-Theo-Doi`, chỉ giữ trong bộ nhớ RAM của trang (tải lại là nhập lại;
// không lưu xuống bộ nhớ bền của trình duyệt, không nằm trong URL). File tải riêng (`lazy` ở `App.jsx`).
const TABS = [
  { id: "llm", nhan: "Sức khỏe LLM", Icon: Activity },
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

  const [llmDays, setLlmDays] = useState(7);
  const [llmState, setLlmState] = useState({ daTai: false, dang: false, du: null, loi: "" });
  const [gapState, setGapState] = useState({ daTai: false, dang: false, du: null, loi: "" });
  const [qrDays, setQrDays] = useState(30);
  const [qrState, setQrState] = useState({ daTai: false, dang: false, du: null, loi: "" });
  const [tokenMoi, setTokenMoi] = useState(null);
  const phienRef = useRef(0);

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
        setLlmState({ daTai: false, dang: false, du: null, loi: "" });
        setGapState({ daTai: false, dang: false, du: null, loi: "" });
        setQrState({ daTai: false, dang: false, du: null, loi: "" });
        if (tab === "llm") taiLlm(khoa, llmDays, phien);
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
    if (tab === "gaps" && !gapState.daTai && !gapState.dang) taiGaps(khoaDung, phien);
    if (tab === "partners" && !qrState.daTai && !qrState.dang) taiQr(khoaDung, qrDays, phien);
  }, [tab, khoaDung, du, llmState.daTai, llmState.dang, gapState.daTai, gapState.dang, qrState.daTai, qrState.dang, llmDays, qrDays, taiLlm, taiGaps, taiQr]);

  function doiLlmDays(days) {
    setLlmDays(days);
    taiLlm(khoaDung, days, phienRef.current);
  }

  function doiQrDays(days) {
    setQrDays(days);
    taiQr(khoaDung, days, phienRef.current);
  }

  return (
    <div className="khung co-than td-trang">
      <div className="stu-head">
        <span className="stu-eyebrow">Quản trị nội bộ · 0-PII</span>
        <h1 className="co-h">Theo dõi &amp; Studio</h1>
        <p className="co-p">
          Trang riêng của chủ dự án: số lượt hỏi, sức khỏe mô hình, lỗ hổng tri thức chỉ-đọc và quản trị token đối tác QR. Không có nội dung câu hỏi hay dữ liệu cá nhân ở đây.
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
              </button>
            ))}
          </div>

          <div id={`stu-panel-${tab}`} role="tabpanel" aria-labelledby={`stu-tab-${tab}`}>
            {tab === "llm" && (
              <TabSucKhoeLlm
                duLog={du}
                duLlm={llmState.du}
                days={llmDays}
                dangTai={llmState.dang}
                loi={llmState.loi}
                onDoiNgay={doiLlmDays}
                onTaiLai={() => taiLlm(khoaDung, llmDays, phienRef.current)}
              />
            )}
            {tab !== "llm" && (
              <Suspense fallback={<p className="co-cho-nhan" role="status">Đang mở phân khu…</p>}>
                {tab === "gaps" && (
                  <TabLoHongTriThuc
                    khoa={khoaDung}
                    du={gapState.du}
                    dangTai={gapState.dang}
                    loi={gapState.loi}
                    onTaiLai={() => taiGaps(khoaDung, phienRef.current)}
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
