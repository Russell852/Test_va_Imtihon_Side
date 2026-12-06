import { Fragment } from "react";
import styles from "./Markdown.module.css";

// Small, safe Markdown for problem statements: builds React elements, never HTML
// strings, so no tag in the text is ever rendered (no XSS, no dependency).
// Supports: # headings, paragraphs, - / 1. lists, ``` code blocks, `code`, **bold**, *italic*.

function inline(text, keyBase) {
  const parts = [];
  const re = /(`[^`]+`|\*\*[^*]+\*\*|\*[^*\s][^*]*\*)/g;
  let last = 0;
  let match;
  let i = 0;
  while ((match = re.exec(text)) !== null) {
    if (match.index > last) parts.push(text.slice(last, match.index));
    const token = match[0];
    const key = `${keyBase}-${i++}`;
    if (token.startsWith("`")) parts.push(<code key={key}>{token.slice(1, -1)}</code>);
    else if (token.startsWith("**")) parts.push(<strong key={key}>{token.slice(2, -2)}</strong>);
    else parts.push(<em key={key}>{token.slice(1, -1)}</em>);
    last = match.index + token.length;
  }
  if (last < text.length) parts.push(text.slice(last));
  return parts;
}

function lines(texts, keyBase) {
  return texts.map((t, i) => (
    <Fragment key={`${keyBase}-l${i}`}>
      {i > 0 && <br />}
      {inline(t, `${keyBase}-l${i}`)}
    </Fragment>
  ));
}

export function parseBlocks(source) {
  const blocks = [];
  const rows = source.replace(/\r\n/g, "\n").split("\n");
  let i = 0;
  while (i < rows.length) {
    const row = rows[i];
    if (row.startsWith("```")) {
      const code = [];
      i += 1;
      while (i < rows.length && !rows[i].startsWith("```")) code.push(rows[i++]);
      i += 1; // closing fence
      blocks.push({ type: "code", text: code.join("\n") });
    } else if (/^#{1,3}\s/.test(row)) {
      const level = row.indexOf(" ");
      blocks.push({ type: "heading", level, text: row.slice(level + 1).trim() });
      i += 1;
    } else if (/^\s*[-*]\s+/.test(row) || /^\s*\d+[.)]\s+/.test(row)) {
      const ordered = /^\s*\d+[.)]\s+/.test(row);
      const marker = ordered ? /^\s*\d+[.)]\s+/ : /^\s*[-*]\s+/;
      const items = [];
      while (i < rows.length && marker.test(rows[i])) items.push(rows[i++].replace(marker, ""));
      blocks.push({ type: ordered ? "ol" : "ul", items });
    } else if (!row.trim()) {
      i += 1;
    } else {
      const para = [];
      while (i < rows.length && rows[i].trim() && !/^(```|#{1,3}\s|\s*[-*]\s+|\s*\d+[.)]\s+)/.test(rows[i])) {
        para.push(rows[i++]);
      }
      blocks.push({ type: "p", lines: para });
    }
  }
  return blocks;
}

export default function Markdown({ text }) {
  const blocks = parseBlocks(text || "");
  return (
    <div className={styles.md}>
      {blocks.map((b, i) => {
        const key = `b${i}`;
        if (b.type === "code") return <pre key={key}>{b.text}</pre>;
        if (b.type === "heading") {
          const Tag = `h${b.level + 2}`;
          return <Tag key={key}>{inline(b.text, key)}</Tag>;
        }
        if (b.type === "ul" || b.type === "ol") {
          const Tag = b.type;
          return (
            <Tag key={key}>
              {b.items.map((item, j) => (
                <li key={`${key}-${j}`}>{inline(item, `${key}-${j}`)}</li>
              ))}
            </Tag>
          );
        }
        return <p key={key}>{lines(b.lines, key)}</p>;
      })}
    </div>
  );
}
