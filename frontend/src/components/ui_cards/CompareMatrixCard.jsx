import { Columns2 } from "lucide-react";

export function CompareMatrixCard({ card }) {
  const columns = Array.isArray(card?.columns)
    ? card.columns.filter(col => typeof col === "string" && col.trim())
    : [];
  const rows = Array.isArray(card?.rows)
    ? card.rows.filter(row => row && typeof row === "object")
    : [];
  if (columns.length === 0 || rows.length < 2) return null;

  const title = typeof card.title === "string" && card.title.trim() ? card.title.trim() : "Đối chiếu điểm đến";

  return (
    <section className="uic-card" aria-label={title}>
      <header className="uic-head">
        <div className="uic-title-wrap">
          <Columns2 size={17} className="uic-icon" aria-hidden="true" />
          <h3 className="uic-title">{title}</h3>
        </div>
      </header>
      <div className="uic-table-wrap">
        <table className="uic-table">
          <thead>
            <tr>
              {columns.map(col => <th key={col} scope="col">{col}</th>)}
            </tr>
          </thead>
          <tbody>
            {rows.map((row, idx) => (
              <tr key={`${row[columns[0]] || "r"}-${idx}`}>
                {columns.map(col => (
                  <td key={col} data-label={col}>
                    {typeof row[col] === "string" && row[col].trim() ? row[col].trim() : "—"}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
