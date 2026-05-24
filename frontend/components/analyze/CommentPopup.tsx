"use client";

import { useEffect, useRef, useState } from "react";
import { MessageCircle, X } from "lucide-react";
import { useReport } from "./ReportContext";

const POPUP_WIDTH = 300;
const MARGIN = 12;

export default function CommentPopup() {
    const { comments, activeCommentId, setActiveCommentId, getMarker, askChat } = useReport();
    const [pos, setPos] = useState<{ top: number; left: number } | null>(null);

    const comment = comments.find(c => c.id === activeCommentId);

    useEffect(() => {
        if (!activeCommentId) {
            setPos(null);
            return;
        }

        function update() {
            const el = getMarker(activeCommentId!);
            if (!el) return;
            const rect = el.getBoundingClientRect();

            let left = rect.left - POPUP_WIDTH - MARGIN;
            if (left < 8) left = rect.right + MARGIN;

            let top = rect.top;
            if (top + 220 > window.innerHeight) top = window.innerHeight - 220 - 8;
            if (top < 8) top = 8;

            setPos({ top, left });
        }

        update();
        window.addEventListener("scroll", update, true);
        window.addEventListener("resize", update);
        return () => {
            window.removeEventListener("scroll", update, true);
            window.removeEventListener("resize", update);
        };
    }, [activeCommentId, getMarker]);

    if (!comment || !pos) return null;

    return (
        <div
            className="comment-popup"
            style={{ position: "fixed", top: pos.top, left: pos.left, width: POPUP_WIDTH }}
            role="dialog"
            aria-label={comment.title}
        >
            <div className="comment-popup-header">
                <div className="comment-popup-title">
                    <MessageCircle size={16} aria-hidden="true" />
                    <span>{comment.title}</span>
                </div>
                <button
                    className="comment-popup-close"
                    onClick={() => setActiveCommentId(null)}
                    aria-label="Stäng"
                    type="button"
                >
                    <X size={16} />
                </button>
            </div>

            <p className="comment-popup-description">{comment.description}</p>

            {comment.suggested_rewrite && (
                <div className="comment-popup-rewrite">
                    <span className="comment-popup-rewrite-label">FÖRESLAGEN OMSKRIVNING</span>
                    <p className="comment-popup-rewrite-text"><em>{comment.suggested_rewrite}</em></p>
                </div>
            )}

            <button
                className="comment-popup-send"
                type="button"
                onClick={() => {
                    askChat(comment.id);
                    setActiveCommentId(null);
                }}
            >
                <MessageCircle size={14} aria-hidden="true" /> Skicka fråga till chatten
            </button>
        </div>
    );
}