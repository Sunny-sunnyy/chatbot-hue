import { useState } from "react";
import { BookOpen, ChevronDown } from "lucide-react";
import { baiHref } from "./route.js";
import { gopLatBang, renderExcerptHtml } from "./markdown.js";
import { linhVuc } from "./song/nhin.js";

// Dòng "Nguồn tham khảo" thu gọn mặc định đóng; ẩn hẳn nhóm "Công cụ đã dùng" khỏi giao diện khách phổ thông.
export function SourceLine({ turn }) {
  const [listOpen, setListOpen] = useState(false);
  const [open, setOpen] = useState(null);
  const sources = [...turn.sources].sort((a, b) => (turn.numbers?.get?.(String(a.id)) ?? 0) - (turn.numbers?.get?.(String(b.id)) ?? 0));
  const baiGroups = [];
  for (const source of sources) {
    if (source.bai_id == null) continue;
    const key = `b:${source.bai_id}`;
    const group = baiGroups.find(item => item.key === key);
    if (group) group.parts.push(source);
    else baiGroups.push({ key, title: source.title, bai_id: source.bai_id, parts: [source] });
  }
  if (baiGroups.length === 0) return null;

  const shown = listOpen ? baiGroups.find(group => group.key === open) : null;
  const listId = `nguon-ds-${turn.key}`;
  const panelId = `nguon-${turn.key}`;

  function toggleList() {
    setListOpen(prev => {
      if (prev) setOpen(null);
      return !prev;
    });
  }

  return (
    <div className="nguon">
      <button
        type="button"
        className="nguon-toggle"
        aria-expanded={listOpen}
        aria-controls={listId}
        onClick={toggleList}
      >
        <BookOpen size={13} aria-hidden="true" />
        <span>{baiGroups.length} nguồn tham khảo</span>
        <ChevronDown size={14} className={listOpen ? "nguon-chev is-open" : "nguon-chev"} aria-hidden="true" />
      </button>

      {listOpen && (
        <div id={listId} className="nguon-mo">
          <p className="nguon-dong">
            {baiGroups.map(group => (
              <span key={group.key}>
                <button
                  type="button"
                  className="nguon-ten"
                  aria-expanded={open === group.key}
                  aria-controls={panelId}
                  data-lv={linhVuc(group.bai_id)}
                  onClick={() => setOpen(open === group.key ? null : group.key)}
                >
                  <i className="nguon-so" aria-hidden="true" />
                  {group.title}
                </button>
              </span>
            ))}
          </p>
          {shown && (
            <div className="nguon-doan" id={panelId}>
              {shown.parts.map(part => (
                <div key={part.id} className="nguon-phan">
                  {part.heading_path.length > 0 && <p className="text-sm text-muted">{part.heading_path.join(" › ")}</p>}
                  {gopLatBang(part.excerpts).map((excerpt, index) => <blockquote key={index} dangerouslySetInnerHTML={{ __html: renderExcerptHtml(excerpt) }} />)}
                </div>
              ))}
              {shown.bai_id && <a className="nguon-bai" href={baiHref(shown.bai_id)}>Đọc cả bài “{shown.title}”</a>}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
