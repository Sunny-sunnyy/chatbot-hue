import { useMemo, useState } from "react";
import { Check, Copy, ExternalLink, KeyRound, RotateCcw, ShieldOff, X } from "lucide-react";
import { camNangHref } from "../../route.js";
import { dinhDangNgayDayDu, dinhDangSo, goiStudioJson } from "./studioApi.js";

const MOC_NGAY = [7, 14, 30, 90];

export default function TabPartnerStudio({
  khoa,
  du,
  days,
  dangTai,
  loi,
  tokenMoi,
  onDoiNgay,
  onTaiLai,
  onTokenMoi,
  onAnToken,
}) {
  const [tuKhoa, setTuKhoa] = useState("");
  const [chiHomestay, setChiHomestay] = useState(true);
  const [dangXuLyMa, setDangXuLyMa] = useState("");
  const [loiThaoTac, setLoiThaoTac] = useState("");
  const [daChep, setDaChep] = useState(false);

  const doiTac = Array.isArray(du?.doi_tac) ? du.doi_tac : [];
  const chiTiet = Array.isArray(du?.chi_tiet) ? du.chi_tiet : [];
  const dbBat = du?.state_db_bat !== false;

  const dsLoc = useMemo(() => {
    const q = tuKhoa.trim().toLowerCase();
    return doiTac.filter(item => {
      if (chiHomestay && !item.la_homestay) return false;
      if (!q) return true;
      return (
        String(item.ten || "").toLowerCase().includes(q)
        || String(item.ma || "").toLowerCase().includes(q)
        || String(item.ten_khu || "").toLowerCase().includes(q)
      );
    });
  }, [doiTac, tuKhoa, chiHomestay]);

  async function capToken(ma) {
    setDangXuLyMa(ma);
    setLoiThaoTac("");
    setDaChep(false);
    try {
      const res = await goiStudioJson(
        `/api/theo_doi/partners/${encodeURIComponent(ma)}/token`,
        khoa,
        { method: "POST" },
      );
      onTokenMoi(res);
      onTaiLai();
    } catch (err) {
      setLoiThaoTac(err?.message || "Chưa cấp được token đối tác.");
    } finally {
      setDangXuLyMa("");
    }
  }

  async function thuHoiToken(ma) {
    setDangXuLyMa(ma);
    setLoiThaoTac("");
    try {
      await goiStudioJson(
        `/api/theo_doi/partners/${encodeURIComponent(ma)}/revoke`,
        khoa,
        { method: "POST" },
      );
      if (tokenMoi?.ma === ma) onAnToken();
      onTaiLai();
    } catch (err) {
      setLoiThaoTac(err?.message || "Chưa thu hồi được token đối tác.");
    } finally {
      setDangXuLyMa("");
    }
  }

  async function chepToken() {
    if (!tokenMoi?.token) return;
    try {
      await navigator.clipboard.writeText(tokenMoi.token);
      setDaChep(true);
    } catch {
      setLoiThaoTac("Trình duyệt không cho phép sao chép tự động; hãy bôi đen và chép thủ công.");
    }
  }

  return (
    <div className="stu-panel">
      <div className="stu-toolbar">
        <div className="stu-toolbar-group">
          <span className="stu-card-meta">Cửa sổ lượt quét QR:</span>
          <div className="stu-pill-group" role="group" aria-label="Chọn số ngày thống kê QR">
            {MOC_NGAY.map(so => (
              <button
                key={so}
                type="button"
                className="stu-pill"
                aria-pressed={days === so}
                onClick={() => onDoiNgay(so)}
                disabled={dangTai}
              >
                {so} ngày
              </button>
            ))}
          </div>
        </div>
        <button type="button" className="stu-btn-sm" onClick={onTaiLai} disabled={dangTai}>
          <RotateCcw size={14} aria-hidden="true" />
          {dangTai ? "Đang tải…" : "Tải lại"}
        </button>
      </div>

      {(loi || loiThaoTac) && <p role="alert" className="td-bao">{loi || loiThaoTac}</p>}

      {du && !dbBat && (
        <p className="stu-note" role="status">
          Máy chủ chưa bật cơ sở dữ liệu SQLite (HUE_STATE_DB_PATH). Các thao tác cấp/thu hồi token và đếm lượt quét QR cần SQLite WAL.
        </p>
      )}

      {tokenMoi?.token && (
        <section className="stu-token-box" role="status" aria-label="Token đối tác vừa cấp">
          <div className="stu-card-head">
            <strong>Token mới cho {tokenMoi.ten || tokenMoi.ma}</strong>
            <button type="button" className="stu-btn-sm" onClick={onAnToken} aria-label="Ẩn token vừa cấp">
              <X size={14} aria-hidden="true" />
              Ẩn
            </button>
          </div>
          <div className="stu-token-row">
            <code className="stu-token-code">{tokenMoi.token}</code>
            <button type="button" className="stu-btn-sm stu-btn-accent" onClick={chepToken}>
              {daChep ? <Check size={14} aria-hidden="true" /> : <Copy size={14} aria-hidden="true" />}
              {daChep ? "Đã sao chép" : "Sao chép token"}
            </button>
          </div>
          <p className="stu-token-hint">
            Chỉ hiển thị đúng 1 lần duy nhất (máy chủ chỉ lưu mã băm SHA-256). Chủ cơ sở cập nhật lời chào tối đa 240 ký tự qua POST /api/cam_nang/{tokenMoi.ma}/loi_chao kèm header X-Partner-Token hoặc Authorization: Bearer.
          </p>
        </section>
      )}

      {du && (
        <section className="stu-kpis" aria-label="Tổng quan đối tác QR">
          <div className="stu-kpi">
            <span className="stu-kpi-label">Tổng lượt quét QR</span>
            <span className="stu-kpi-val is-accent">{dinhDangSo(du.tong_luot)}</span>
            <span className="stu-kpi-sub">Trong {du.so_ngay} ngày gần nhất</span>
          </div>
          <div className="stu-kpi">
            <span className="stu-kpi-label">Cơ sở có lượt quét</span>
            <span className="stu-kpi-val">{dinhDangSo(du.so_co_so_co_quet)}</span>
          </div>
          <div className="stu-kpi">
            <span className="stu-kpi-label">Token đang hoạt động</span>
            <span className="stu-kpi-val">{dinhDangSo(du.so_co_so_co_token)}</span>
            <span className="stu-kpi-sub">Trên {dinhDangSo(doiTac.length)} cơ sở danh mục</span>
          </div>
        </section>
      )}

      <section className="stu-card" aria-labelledby="stu-partner-list-h">
        <div className="stu-card-head">
          <h2 id="stu-partner-list-h" className="stu-card-h">Cấp &amp; thu hồi token cơ sở lưu trú</h2>
          <p className="stu-card-meta">Hiển thị {dinhDangSo(dsLoc.length)} / {dinhDangSo(doiTac.length)} cơ sở</p>
        </div>
        <div className="stu-toolbar-group">
          <label htmlFor="stu-partner-search" className="sr-only">Tìm tên hoặc mã cơ sở</label>
          <input
            id="stu-partner-search"
            type="search"
            className="stu-filter-input"
            placeholder="Tìm tên, mã hoặc khu vực…"
            value={tuKhoa}
            onChange={e => setTuKhoa(e.target.value)}
          />
          <label className="stu-check">
            <input
              type="checkbox"
              checked={chiHomestay}
              onChange={e => setChiHomestay(e.target.checked)}
            />
            <span>Chỉ hiện homestay</span>
          </label>
        </div>
        {dsLoc.length === 0 ? (
          <p className="stu-empty">Không có cơ sở nào khớp bộ lọc.</p>
        ) : (
          <div className="td-cuon stu-scroll-tall">
            <table className="td-bang">
              <thead>
                <tr>
                  <th className="stu-left">Cơ sở</th>
                  <th className="stu-left">Khu vực</th>
                  <th>Quét QR</th>
                  <th className="stu-left">Trạng thái</th>
                  <th>Thao tác</th>
                </tr>
              </thead>
              <tbody>
                {dsLoc.map(item => {
                  const dangBan = dangXuLyMa === item.ma;
                  const dangBat = item.co_token && !item.revoked;
                  return (
                    <tr key={item.ma}>
                      <td className="stu-left">
                        <strong>{item.ten}</strong>
                        <div className="stu-card-meta">
                          <span className="td-sha">{item.ma}</span>
                          {" · "}
                          <a
                            className="stu-link"
                            href={camNangHref(item.ma)}
                            target="_blank"
                            rel="noopener noreferrer"
                          >
                            Mở cẩm nang
                            <ExternalLink size={11} aria-hidden="true" />
                          </a>
                        </div>
                      </td>
                      <td className="stu-left">{item.ten_khu || "–"}</td>
                      <td><b>{dinhDangSo(item.tong_luot)}</b></td>
                      <td className="stu-left">
                        {dangBat ? (
                          <span className="stu-badge is-ok">
                            Đang bật{item.co_loi_chao ? " · có lời chào" : ""}
                          </span>
                        ) : item.co_token && item.revoked ? (
                          <span className="stu-badge is-revoked">Đã thu hồi</span>
                        ) : (
                          <span className="stu-badge">Chưa cấp</span>
                        )}
                      </td>
                      <td>
                        <div className="stu-actions">
                          <button
                            type="button"
                            className="stu-btn-sm"
                            disabled={!dbBat || Boolean(dangXuLyMa)}
                            onClick={() => capToken(item.ma)}
                          >
                            <KeyRound size={13} aria-hidden="true" />
                            {dangBan ? "…" : dangBat ? "Đổi token" : "Cấp token"}
                          </button>
                          {dangBat && (
                            <button
                              type="button"
                              className="stu-btn-sm stu-btn-danger"
                              disabled={!dbBat || Boolean(dangXuLyMa)}
                              onClick={() => thuHoiToken(item.ma)}
                            >
                              <ShieldOff size={13} aria-hidden="true" />
                              Thu hồi
                            </button>
                          )}
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <section className="stu-card" aria-labelledby="stu-qr-log-h">
        <div className="stu-card-head">
          <h2 id="stu-qr-log-h" className="stu-card-h">Lượt quét QR theo ngày (0-PII)</h2>
          {du?.doc_luc && <p className="stu-card-meta">Đọc lúc {du.doc_luc}</p>}
        </div>
        {chiTiet.length === 0 ? (
          <p className="stu-empty">Chưa có lượt quét QR nào trong cửa sổ đã chọn.</p>
        ) : (
          <div className="td-cuon">
            <table className="td-bang">
              <thead>
                <tr>
                  <th>Ngày</th>
                  <th className="stu-left">Cơ sở</th>
                  <th className="stu-left">Khu vực</th>
                  <th className="stu-left">Mã</th>
                  <th>Lượt quét</th>
                </tr>
              </thead>
              <tbody>
                {chiTiet.map(row => (
                  <tr key={`${row.ngay}|${row.ma}`}>
                    <td>{dinhDangNgayDayDu(row.ngay)}</td>
                    <td className="stu-left">{row.ten || "(Ngoài danh mục hiện tại)"}</td>
                    <td className="stu-left">{row.ten_khu || "–"}</td>
                    <td className="stu-left td-sha">{row.ma}</td>
                    <td><b>{dinhDangSo(row.luot)}</b></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}
