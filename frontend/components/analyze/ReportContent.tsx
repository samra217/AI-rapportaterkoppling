"use client";

import { Comment } from "./types"
import Highlight from "./Hightlight"
import "../../styles/analyze.css"
import { useReport } from "./ReportContext"

interface Segment {
    text: string;
    commentId: string | null;
}

interface ReportContentProps {
    text: string;
    comments: Comment[];
    zoom?: number;
    searchQuery?: string;
}

function buildParagraphSegments(paragraph: string, comments: Comment[]): Segment[] {
    const hits: {start:number; end: number; commentId:string}[] = [];

    for (const comment of comments) {
        const idx = paragraph.indexOf(comment.passage_text);
        if (idx == -1) continue;
        hits.push({start: idx, end: idx + comment.passage_text.length, commentId:comment.id});
    }

    //sortera efter ordning i texten
    hits.sort((a,b) => a.start - b.start);
    //ta bort dubletter
    const filtered: typeof hits = [];
    for (const hit of hits) {
        if (filtered.length == 0 || hit.start >= filtered[filtered.length -1].end) {
            filtered.push(hit);
        };
    };


    const segments: Segment[] = [];
    let cursor = 0;
    for (const hit of filtered) {
        if (cursor < hit.start) {
            segments.push({text: paragraph.slice(cursor,hit.start), commentId:null});
        }
        segments.push({text: paragraph.slice(hit.start,hit.end), commentId:hit.commentId});
        cursor = hit.end;
    }
    if (cursor < paragraph.length) {
        segments.push({text:paragraph.slice(cursor), commentId: null});
    }
    return segments;

}

function renderWithSearch(text:string, searchQuery:string) {
    if (!searchQuery || searchQuery.trim() === "") return text;
  
    const parts = text.split(new RegExp(`(${searchQuery})`, "gi"));
    
    return parts.map((part,i) =>
        part.toLocaleLowerCase() === searchQuery.toLocaleLowerCase()
            ? <mark key={i} style={{backgroundColor: "#FFE066"}}>{part}</mark>
            : part
    );

}

export default function ReportContent({text, comments, zoom = 1,searchQuery=""} : ReportContentProps) {
    const paragraphs = text.split(/\n\s*\n/)
    const [setActiveCommentId, registerMarker] = useReport();

    return (
        <div style={{fontSize: `${zoom}rem`, lineHeight:1.8}}>
            {paragraphs.map((paragraph, pIdx) =>{
                const segments = buildParagraphSegments(paragraph, comments);
                return (
                    <p key={pIdx} className="report-paragraph">
                        {segments.map((seg, sIdx) => 
                            seg.commentId 
                            //Highlight tar emot en onClick={showComment(commentId)} exempelvis. Det används som en knapp
                                ? <Highlight key={sIdx} commentId={seg.commentId} onClick={setActiveCommentId} registerMarker={registerMarker}>{renderWithSearch(seg.text,searchQuery)}</Highlight>
                                : <span key={sIdx}>{renderWithSearch(seg.text,searchQuery)}</span>
                        )}
                    </p>
                )
            })}
        </div>

    )
}