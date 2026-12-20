import { RotateCcw } from "lucide-react";
import { dinhDangSo, dinhDangTiLe, nhanLuuTru } from "./studioApi.js";

export function formatRamShort(rssMb, totalMb) {
  if (typeof rssMb !== "number" || !Number.isFinite(rssMb)) return "–";
  const rssText = rssMb >= 1024 ? `${(rssMb / 1024).toFixed(1).replace(".", ",")} GB` : `${Math.round(rssMb)} MB`;
  if (typeof totalMb === "number" && Number.isFinite(totalMb) && totalMb > 0) {
    return `${rssText} / ${(totalMb / 1024).toFixed(1).replace(".", ",")} GB`;
  }
  return rssText;
}

function formatUptime(sec) {
  if (typeof sec !== "number" || !Number.isFinite(sec) || sec < 0) return "–";
  if (sec < 60) return `${Math.round(sec)} giây`;
  if (sec < 3600) return `${Math.floor(sec / 60)} phút`;
  const h = Math.floor(sec / 3600);
  const m = Math.floor((sec % 3600) / 60);
  return `${h} giờ ${m} phút`;
}

export function danhGiaTrangThaiHeThong(du, loi) {
  if (loi && !du) return { dotCls: "is-warn", label: "Chưa đọc được hạ tầng", detail: "" };
  if (!du) return { dotCls: "is-idle", label: "Đang kiểm tra hạ tầng…", detail: "" };

  const cbState = String(du.circuit_breaker?.state || "CLOSED").toUpperCase();
  const rl = du.rate_limit || {};
  const blockedMin = Number(rl.blocked_429_minute ?? du.rate_limit_429_minute ?? 0);
  const budget = du.error_budget_24h || {};
  const onnx = du.onnx || {};
  const readyModels = [onnx.e5?.ready, onnx.reranker?.ready, onnx.vision_ood?.ready].filter(Boolean).length;

  let dotCls = "";
  let label = "Hệ thống ổn định";
  if (cbState === "OPEN") {
    dotCls = "is-err";
    label = "Đang dùng mô hình dự phòng";
  } else if (budget.within_budget === false) {
    dotCls = "is-err";
    label = "Tỉ lệ lỗi 24h vượt ngưỡng";
  } else if (cbState === "HALF-OPEN" || cbState === "HALF_OPEN" || blockedMin > 0) {
    dotCls = "is-warn";
    label = blockedMin > 0 ? `Có ${blockedMin} lượt bị giới hạn tốc độ` : "Đang kiểm tra lại mô hình chính";
  }

  const parts = [];
  if (typeof du.ram_rss_mb === "number") {
    parts.push(`RAM ${formatRamShort(du.ram_rss_mb, du.ram_total_mb)}`);
  }
  if (readyModels > 0) {
    parts.push(`${readyModels} mô hình tại chỗ`);
  }
  const storage = du.live_trace_ring?.storage;
  if (storage) {
    parts.push(nhanLuuTru(storage));
  }

  return { dotCls, label, detail: parts.join(" · ") };
}

export default function RuntimeStrip({ du, dangTai, loi, onTaiLai }) {
  if (loi && !du) {
    return (
      <section className="db-infra-drawer" aria-label="Chi tiết hạ tầng máy chủ">
        <div className="db-toolbar">
          <span className="db-txt-warn">Chưa đọc được thông tin hạ tầng ({loi}).</span>
          <button type="button" className="db-btn db-btn-xs" onClick={onTaiLai} disabled={dangTai}>
            <RotateCcw size={13} aria-hidden="true" />
            Thử lại
          </button>
        </div>
      </section>
    );
  }
  if (!du) return null;

  const cb = du.circuit_breaker || {};
  const onnx = du.onnx || {};
  const serper = du.serper_cache || {};
  const wal = du.sqlite_wal || {};
  const budget = du.error_budget_24h || {};
  const rl = du.rate_limit || {};
  const ring = du.live_trace_ring || {};

  const cbState = String(cb.state || "CLOSED").toUpperCase();
  const cbText =
    cbState === "OPEN"
      ? "Đang chuyển dự phòng"
      : cbState === "HALF-OPEN" || cbState === "HALF_OPEN"
        ? "Đang thăm dò lại"
        : cb.enabled === false
          ? "Bình thường (dự phòng đang tắt)"
          : "Bình thường (sẵn sàng dự phòng)";

  const limitPerMin = rl.limit_per_minute ?? du.limit_per_minute;
  const blockedMin = Number(rl.blocked_429_minute ?? du.rate_limit_429_minute ?? 0);
  const blockedDay = Number(rl.blocked_429_today ?? du.rate_limit_429_today ?? 0);
  const sloPct = typeof budget.slo_target === "number" ? `${(budget.slo_target * 100).toFixed(0)}%` : "2%";
  const errRateText = budget.error_rate != null ? dinhDangTiLe(budget.error_rate) : "0,0%";

  const localModels = [
    `Tìm kiếm e5-small: ${onnx.e5?.ready ? "sẵn sàng" : "chưa nạp"}`,
    `Xếp lại Reranker: ${onnx.reranker?.ready ? `sẵn sàng (top ${onnx.reranker?.pool ?? 12})` : onnx.reranker?.enabled ? "chờ nạp" : "tắt"}`,
    `Nhận diện ảnh: ${onnx.vision_ood?.ready ? "sẵn sàng" : onnx.vision_ood?.enabled ? "chờ nạp" : "tắt"}`,
  ].join(" · ");

  const plannerText = String(du.planner_engine || "").includes("cpsat")
    ? "Tối ưu CP-SAT"
    : "Lập lịch cơ bản";

  return (
    <section className="db-infra-drawer" aria-label="Chi tiết hạ tầng máy chủ">
      <div className="db-infra-grid">
        <div className="db-infra-item">
          <span className="db-infra-k">Mô hình chính &amp; mạch dự phòng</span>
          <span className="db-infra-v">
            {cb.primary_model || "gpt-6-luna"} · {cbText}
            {cb.fallback_configured && cb.fallback_calls > 0 ? ` (${dinhDangSo(cb.fallback_calls)} lượt)` : ""}
          </span>
        </div>

        <div className="db-infra-item">
          <span className="db-infra-k">Mô hình chạy tại chỗ ($0)</span>
          <span className="db-infra-v">{localModels}</span>
        </div>

        <div className="db-infra-item">
          <span className="db-infra-k">Bộ lập lịch &amp; bộ nhớ đệm tra web</span>
          <span className="db-infra-v db-num">
            {plannerText} · Đệm web {dinhDangSo(serper.size || 0)}/{dinhDangSo(serper.max_size || 500)} mục
          </span>
        </div>

        <div className="db-infra-item">
          <span className="db-infra-k">Nguồn lưu trữ &amp; bộ nhớ máy chủ</span>
          <span className="db-infra-v db-num">
            Lịch sử: {nhanLuuTru(ring.storage || (wal.enabled ? "sqlite" : "ram"))} ({dinhDangSo(ring.count || 0)}/{dinhDangSo(ring.capacity || 500)}) · RAM {formatRamShort(du.ram_rss_mb, du.ram_total_mb)}
          </span>
        </div>

        <div className="db-infra-item">
          <span className="db-infra-k">Giới hạn tốc độ &amp; ngưỡng lỗi 24h</span>
          <span className="db-infra-v db-num">
            {limitPerMin != null && limitPerMin > 0 ? `${dinhDangSo(limitPerMin)} câu/phút` : "Không giới hạn/phút"}
            {` · Chặn 429: ${dinhDangSo(blockedMin)}/${dinhDangSo(blockedDay)}`}
            {` · Lỗi 24h (bảng thống kê): ${errRateText} / ${sloPct}`}
            {typeof budget.total_turns === "number" ? ` (${dinhDangSo(budget.error_turns || 0)}/${dinhDangSo(budget.total_turns)})` : ""}
          </span>
        </div>

        <div className="db-infra-item">
          <span className="db-infra-k">Phiên bản &amp; thời gian chạy</span>
          <span className="db-infra-v">
            <span className="db-mono">{du.git_sha || "–"}</span> · Đã chạy {formatUptime(du.uptime_s)}
          </span>
        </div>
      </div>

      <div className="db-infra-foot">
        <span className="db-muted">
          {wal.enabled
            ? "Dữ liệu lưu bền trên ổ đĩa (SQLite WAL), còn giữ lại sau khi khởi động lại máy chủ."
            : "Đang lưu tạm trong RAM — dữ liệu lịch sử hỏi đáp sẽ mất nếu khởi động lại máy chủ."}
        </span>
        <button type="button" className="db-btn db-btn-xs" onClick={onTaiLai} disabled={dangTai}>
          <RotateCcw size={12} aria-hidden="true" />
          {dangTai ? "Đang đọc…" : "Làm mới hạ tầng"}
        </button>
      </div>
    </section>
  );
}
