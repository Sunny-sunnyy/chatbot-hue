import { useMemo, useState } from "react";
import { Check, Copy, ExternalLink, KeyRound, RotateCcw, ShieldOff, X } from "lucide-react";
import { camNangHref } from "../../route.js";
import { dinhDangNgayDayDu, dinhDangSo, goiStudioJson } from "./studioApi.js";

const MOC_NGAY = [7, 14, 30, 90];

export default function TabPartnerStudio({
  khoa,
  coQuyen,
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

  const doiTac = useMemo(() => (Array.isArray(du?.doi_tac) ? du.doi_tac : []), [du]);
  const chiTiet = useMemo(() => (Array.isArray(du?.chi_tiet) ? du.chi_tiet : []), [du]);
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
    if (!coQuyen) return;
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
      setLoiThaoTac(err?.message || "Chưa cấp được mã đối tác.");
    } finally {
      setDangXuLyMa("");
    }
  }

  async function thuHoiToken(ma) {
    if (!coQuyen) return;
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
      setLoiThaoTac(err?.message || "Chưa thu hồi được mã đối tác.");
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
    <div className="db-stack">
      <div className="db-toolbar">
        <div className="db-toolbar-group">
          <div className="db-seg" role="group" aria-label="Chọn số ngày thống kê QR">
            {MOC_NGAY.map(so => (
              <button
                key={so}
                type="button"
                aria-pressed={days === so}
                onClick={() => onDoiNgay(so)}
                disabled={dangTai}
              >
                {so} ngày
              </button>
            ))}
          </div>
          <span className="db-muted">Nguồn lưu: SQLite WAL</span>
        </div>
        <button type="button" className="db-btn" onClick={onTaiLai} disabled={dangTai}>
          <RotateCcw size={13} aria-hidden="true" />
          {dangTai ? "Đang tải…" : "Tải lại"}
        </button>
      </div>

      {(loi || loiThaoTac) && <p role="alert" className="db-alert">{loi || loiThaoTac}</p>}

      {du && !dbBat && (
        <p className="db-notice" role="status">
          Máy chủ chưa bật cơ sở dữ liệu SQLite WAL. Các thao tác cấp/thu hồi mã và đếm lượt quét QR cần SQLite WAL.
        </p>
      )}

      {tokenMoi?.token && (
        <section className="db-token-box" role="status" aria-label="Mã đối tác vừa cấp">
          <div className="db-panel-head" style={{ marginBottom: 0 }}>
            <strong>Mã mới cho {tokenMoi.ten || tokenMoi.ma}</strong>
            <button type="button" className="db-btn db-btn-xs" onClick={onAnToken} aria-label="Ẩn mã vừa cấp">
              <X size={13} aria-hidden="true" />
              Ẩn
            </button>
          </div>
          <div className="db-token-row">
            <code className="db-token-code">{tokenMoi.token}</code>
            <button type="button" className="db-btn db-btn-primary" onClick={chepToken}>
              {daChep ? <Check size={13} aria-hidden="true" /> : <Copy size={13} aria-hidden="true" />}
              {daChep ? "Đã sao chép" : "Sao chép mã"}
            </button>
          </div>
          <p className="db-muted" style={{ margin: 0 }}>
            Chỉ hiện 1 lần duy nhất (máy chủ chỉ lưu mã băm). Chủ cơ sở cập nhật lời chào tối đa 240 ký tự qua API cẩm nang của cơ sở.
          </p>
        </section>
      )}

      {du && (
        <section className="db-kpi-strip is-3" aria-label="Tổng quan đối tác QR">
          <div className="db-kpi-cell">
            <span className="db-kpi-label">Tổng lượt quét QR</span>
            <span className="db-kpi-val">{dinhDangSo(du.tong_luot)}</span>
            <span className="db-kpi-sub">Trong {du.so_ngay} ngày gần nhất</span>
          </div>
          <div className="db-kpi-cell">
            <span className="db-kpi-label">Cơ sở có lượt quét</span>
            <span className="db-kpi-val">{dinhDangSo(du.so_co_so_co_quet)}</span>
            <span className="db-kpi-sub">Trên {dinhDangSo(doiTac.length)} cơ sở danh mục</span>
          </div>
          <div className="db-kpi-cell">
            <span className="db-kpi-label">Mã đang hoạt động</span>
            <span className="db-kpi-val">{dinhDangSo(du.so_co_so_co_token)}</span>
            <span className="db-kpi-sub">Chỉ lưu mã băm trên máy chủ</span>
          </div>
        </section>
      )}

      <section className="db-panel" aria-labelledby="db-partner-list-h">
        <div className="db-panel-head">
          <h2 id="db-partner-list-h" className="db-panel-h">Cấp &amp; thu hồi mã cơ sở lưu trú</h2>
          <span className="db-muted db-num">
            {dinhDangSo(dsLoc.length)} / {dinhDangSo(doiTac.length)} cơ sở
          </span>
        </div>

        <div className="db-filter-bar" style={{ marginBottom: 12 }}>
          <input
            type="search"
            className="db-input db-search"
            placeholder="Tìm tên homestay, khách sạn hoặc khu vực…"
            value={tuKhoa}
            onChange={e => setTuKhoa(e.target.value)}
          />
          <label className="db-live-pill">
            <input
              type="checkbox"
              checked={chiHomestay}
              onChange={e => setChiHomestay(e.target.checked)}
            />
            <span>Chỉ hiện homestay</span>
          </label>
        </div>

        {dsLoc.length === 0 ? (
          <p className="db-empty">Không có cơ sở nào khớp bộ lọc.</p>
        ) : (
          <div className="db-table-scroll is-tall">
            <table className="db-table">
              <thead>
                <tr>
                  <th>Cơ sở</th>
                  <th>Khu vực</th>
                  <th className="r">Quét QR</th>
                  <th>Trạng thái</th>
                  <th className="r">Thao tác</th>
                </tr>
              </thead>
              <tbody>
                {dsLoc.map(item => {
                  const dangBan = dangXuLyMa === item.ma;
                  const dangBat = item.co_token && !item.revoked;
                  return (
                    <tr key={item.ma}>
                      <td className="db-path-cell">
                        <div className="strong">{item.ten}</div>
                        <div className="db-muted">
                          <span className="db-mono">{item.ma}</span>
                          {" · "}
                          <a
                            className="db-link"
                            href={camNangHref(item.ma)}
                            target="_blank"
                            rel="noopener noreferrer"
                          >
                            Cẩm nang
                            <ExternalLink size={11} aria-hidden="true" />
                          </a>
                        </div>
                      </td>
                      <td>{item.ten_khu || "–"}</td>
                      <td className="r strong">{dinhDangSo(item.tong_luot)}</td>
                      <td>
                        {dangBat ? (
                          <span className="db-tag is-ok">
                            Đang bật{item.co_loi_chao ? " · có lời chào" : ""}
                          </span>
                        ) : item.co_token && item.revoked ? (
                          <span className="db-tag is-err">Đã thu hồi</span>
                        ) : (
                          <span className="db-tag">Chưa cấp</span>
                        )}
                      </td>
                      <td className="r">
                        <div style={{ display: "inline-flex", gap: 6, flexWrap: "wrap", justifyContent: "flex-end" }}>
                          <button
                            type="button"
                            className="db-btn db-btn-xs"
                            disabled={!dbBat || !coQuyen || Boolean(dangXuLyMa)}
                            onClick={() => capToken(item.ma)}
                          >
                            <KeyRound size={12} aria-hidden="true" />
                            {dangBan ? "…" : dangBat ? "Đổi mã" : "Cấp mã"}
                          </button>
                          {dangBat && (
                            <button
                              type="button"
                              className="db-btn db-btn-xs db-btn-danger"
                              disabled={!dbBat || !coQuyen || Boolean(dangXuLyMa)}
                              onClick={() => thuHoiToken(item.ma)}
                            >
                              <ShieldOff size={12} aria-hidden="true" />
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

      {chiTiet.length > 0 && (
        <section className="db-panel" aria-labelledby="db-qr-log-h">
          <div className="db-panel-head">
            <h2 id="db-qr-log-h" className="db-panel-h">Lượt quét QR theo ngày</h2>
            {du?.doc_luc && <span className="db-muted">Đọc lúc {du.doc_luc}</span>}
          </div>
          <div className="db-table-scroll">
            <table className="db-table">
              <thead>
                <tr>
                  <th>Ngày</th>
                  <th>Cơ sở</th>
                  <th>Khu vực</th>
                  <th className="r">Lượt quét</th>
                </tr>
              </thead>
              <tbody>
                {chiTiet.map(row => (
                  <tr key={`${row.ngay}|${row.ma}`}>
                    <td className="db-num">{dinhDangNgayDayDu(row.ngay)}</td>
                    <td className="db-path-cell strong">{row.ten || "(Ngoài danh mục hiện tại)"}</td>
                    <td>{row.ten_khu || "–"}</td>
                    <td className="r strong">{dinhDangSo(row.luot)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}
    </div>
  );
}
