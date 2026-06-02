"use client";

import { useReport } from "./ReportContext";
import Highlight from "./Hightlight";
import { Comment } from "./types";
import { ReactNode } from "react";

interface ReportContentProps {
  text: string;
  zoom?: number;
  searchQuery?: string;
}

type Segment =
  | { type: "text"; text: string }
  | { type: "highlight"; comment: Comment; text: string };

function buildParagraphSegments(
  paragraph: string,
  comments: Comment[],
): Segment[] {
  const hits: { start: number; end: number; comment: Comment }[] = [];

  for (const comment of comments) {
    const anchor = comment.prefix + comment.passage_text + comment.suffix;
    const anchorIdx = paragraph.indexOf(anchor);

    if (anchorIdx !== -1) {
      const start = anchorIdx + comment.prefix.length;
      const end = start + comment.passage_text.length;
      hits.push({ start, end, comment });
      continue;
    }

    // Fallback: bara passage_text
    const idx = paragraph.indexOf(comment.passage_text);
    if (idx === -1) continue;
    hits.push({ start: idx, end: idx + comment.passage_text.length, comment });
  }

  hits.sort((a, b) => a.start - b.start);
  const filtered: typeof hits = [];
  for (const hit of hits) {
    if (
      filtered.length === 0 ||
      hit.start >= filtered[filtered.length - 1].end
    ) {
      filtered.push(hit);
    }
  }

  const segments: Segment[] = [];
  let cursor = 0;
  for (const hit of filtered) {
    if (hit.start > cursor) {
      segments.push({ type: "text", text: paragraph.slice(cursor, hit.start) });
    }
    segments.push({
      type: "highlight",
      comment: hit.comment,
      text: paragraph.slice(hit.start, hit.end),
    });
    cursor = hit.end;
  }
  if (cursor < paragraph.length) {
    segments.push({ type: "text", text: paragraph.slice(cursor) });
  }
  return segments;
}

function renderWithSearch(text: string, searchQuery: string): ReactNode {
  if (!searchQuery || searchQuery.trim() === "") return text;
  const parts = text.split(new RegExp(`(${searchQuery})`, "gi"));
  return parts.map((part, i) =>
    part.toLowerCase() === searchQuery.toLowerCase() ? (
      <mark key={i} className="search-hit">
        {part}
      </mark>
    ) : (
      part
    ),
  );
}

export default function ReportContent({
  text,
  zoom = 1,
  searchQuery = "",
}: ReportContentProps) {
  const { comments } = useReport();
  const indexById = new Map<string, number>();
  comments.forEach((c: Comment, i: number) => indexById.set(c.id, i + 1));

  const paragraphs = text
    .split(/\n\s*\n/)
    .map((p) => p.trim())
    .filter((p) => p.length > 0);

  return (
    <div
      className="report-content"
      style={{ fontSize: `${zoom}em`, lineHeight: 1.8 }}
    >
      {paragraphs.map((paragraph, pIdx) => {
        const segments = buildParagraphSegments(paragraph, comments);
        return (
          <p key={pIdx} className="report-paragraph">
            {segments.map((seg, sIdx) =>
              seg.type === "highlight" ? (
                <Highlight
                  key={sIdx}
                  comment={seg.comment}
                  number={indexById.get(seg.comment.id) ?? 0}
                >
                  {renderWithSearch(seg.text, searchQuery)}
                </Highlight>
              ) : (
                <span key={sIdx}>
                  {renderWithSearch(seg.text, searchQuery)}
                </span>
              ),
            )}
          </p>
        );
      })}
    </div>
  );
}
