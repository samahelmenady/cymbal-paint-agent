import type { ReactNode } from "react";

const INLINE_PATTERN = /(\*\*[^*\n]+\*\*|\*[^*\n]+\*|`[^`\n]+`|\[[^\]\n]+\]\(https:\/\/[^)\s]+\))/g;

function renderInline(text: string, keyPrefix: string): ReactNode[] {
  const parts = text.split(INLINE_PATTERN);
  return parts.map((part, index) => {
    const key = `${keyPrefix}-${index}`;
    if (part.startsWith("**") && part.endsWith("**") && part.length > 4) {
      return <strong key={key}>{part.slice(2, -2)}</strong>;
    }
    if (part.startsWith("*") && part.endsWith("*") && part.length > 2) {
      return <em key={key}>{part.slice(1, -1)}</em>;
    }
    if (part.startsWith("`") && part.endsWith("`") && part.length > 2) {
      return <code key={key}>{part.slice(1, -1)}</code>;
    }
    if (part.startsWith("[")) {
      const match = part.match(/^\[([^\]]+)\]\((https:\/\/[^)\s]+)\)$/);
      if (match) {
        return (
          <a key={key} href={match[2]} target="_blank" rel="noreferrer noopener">
            {match[1]}
          </a>
        );
      }
    }
    return part;
  });
}

export function renderMarkdown(content: string): ReactNode[] {
  const lines = content.replace(/\r\n/g, "\n").split("\n");
  const blocks: ReactNode[] = [];
  let i = 0;

  while (i < lines.length) {
    const line = lines[i];
    const trimmed = line.trim();

    if (!trimmed) {
      i += 1;
      continue;
    }

    const heading = trimmed.match(/^(#{1,3})\s+(.+)$/);
    if (heading) {
      blocks.push(
        <div key={`h-${i}`} className="chat-md__heading">
          {renderInline(heading[2], `h-${i}`)}
        </div>,
      );
      i += 1;
      continue;
    }

    if (/^[-*]\s+/.test(trimmed)) {
      const items: ReactNode[] = [];
      while (i < lines.length && /^[-*]\s+/.test(lines[i].trim())) {
        const itemText = lines[i].trim().replace(/^[-*]\s+/, "");
        items.push(<li key={`ul-li-${i}`}>{renderInline(itemText, `ul-${i}`)}</li>);
        i += 1;
      }
      blocks.push(<ul key={`ul-${i}`} className="chat-md__list">{items}</ul>);
      continue;
    }

    if (/^\d+\.\s+/.test(trimmed)) {
      const items: ReactNode[] = [];
      while (i < lines.length && /^\d+\.\s+/.test(lines[i].trim())) {
        const itemText = lines[i].trim().replace(/^\d+\.\s+/, "");
        items.push(<li key={`ol-li-${i}`}>{renderInline(itemText, `ol-${i}`)}</li>);
        i += 1;
      }
      blocks.push(<ol key={`ol-${i}`} className="chat-md__list">{items}</ol>);
      continue;
    }

    const paragraphLines: string[] = [];
    while (
      i < lines.length &&
      lines[i].trim() !== "" &&
      !/^(#{1,3})\s+/.test(lines[i].trim()) &&
      !/^[-*]\s+/.test(lines[i].trim()) &&
      !/^\d+\.\s+/.test(lines[i].trim())
    ) {
      paragraphLines.push(lines[i]);
      i += 1;
    }
    blocks.push(
      <p key={`p-${i}`}>
        {paragraphLines.map((pLine, idx) => (
          <span key={`pl-${i}-${idx}`}>
            {idx > 0 && <br />}
            {renderInline(pLine, `p-${i}-${idx}`)}
          </span>
        ))}
      </p>,
    );
  }

  return blocks;
}
