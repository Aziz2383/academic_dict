// Highlights a word inside a sentence using character offsets from the API.
// Text is rendered as React text nodes (auto-escaped) — never as HTML.

type Range = { start: number; end: number };

export function Highlight({ text, ranges }: { text: string; ranges: Range[] }) {
  const chars = Array.from(text); // offsets are counted in Unicode code points
  const valid = ranges
    .filter((r) => r.start >= 0 && r.end <= chars.length && r.start < r.end)
    .sort((a, b) => a.start - b.start);

  const parts: React.ReactNode[] = [];
  let pos = 0;
  valid.forEach((r, i) => {
    if (r.start < pos) return; // skip overlapping ranges
    parts.push(chars.slice(pos, r.start).join(""));
    parts.push(<mark key={i}>{chars.slice(r.start, r.end).join("")}</mark>);
    pos = r.end;
  });
  parts.push(chars.slice(pos).join(""));
  return <>{parts}</>;
}
