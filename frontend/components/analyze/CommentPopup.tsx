"use client";

import { useEffect, useRef, useState } from "react";
import { MessageCircle, X } from "lucide-react";
import { useReport } from "./ReportContext";
import type { Comment } from "./types";

interface Position {
    top: number;
    left: number;
}

const POPUP_WIDTH = 320;

export default function CommentPopup() {
    const { activeCommentId, comments, getMarker, setActiveCommentId, askChat } = useReport();
    const [pos, setPos] = useState<Position | null>(null);
    const popupRef = useRef<HTMLDivElement>(null);

    const comment = comments.find(c => c.id === activeCommentId);

    function updatePosition() {
        if (!activeCommentId) return;
        const el = getMarker(activeCommentId);
        if (!el) return;

        const rect = el.getBoundingClientRect();
        const popupHeight = popupRef.current?.offsetHeight ?? 200;

        const left = rect.left - POPUP_WIDTH - 8 < 8
            ? rect.right + 8
            : rect.left - POPUP_WIDTH - 8;

        const top = Math.min(rect.top, window.innerHeight - popupHeight - 8);

        setPos({ top, left });
    }

    useEffect(() => {
        updatePosition();
        window.addEventListener("scroll", updatePosition, true);
        window.addEventListener("resize", updatePosition);
        return () => {
            window.removeEventListener("scroll", updatePosition, true);
            window.removeEventListener("resize", updatePosition);
        };
    }, [activeCommentId]);

    if (!comment || !pos) return null;

    return (
        <div
            ref={popupRef}
            className="comment-popup"
            style={{ position: "fixed", top: pos.top, left: pos.left, width: POPUP_WIDTH }}
        >
            <div className="comment-popup-header">
                <MessageCircle size={16} />
                <span>{comment.title}</span>
                <button onClick={() => setActiveCommentId(null)}><X size={16} /></button>
            </div>

            <p className="comment-popup-description">{comment.description}</p>

            {comment.suggested_rewrite && (
                <div className="comment-popup-rewrite">
                    <span className="comment-popup-rewrite-label">FÖRESLAGEN OMSKRIVNING</span>
                    <p><em>{comment.suggested_rewrite}</em></p>
                </div>
            )}

            <button className="comment-popup-chat-btn" onClick={() => askChat(`Fråga om: ${comment.title}`)}>
                Skicka fråga till chatten
            </button>
        </div>
    );
}