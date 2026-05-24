"use client";

import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { useReport } from "./ReportContext";
import { Comment } from "./types";

type Props = {
    comment: Comment;
    number: number;
    children: React.ReactNode;
};

export default function Highlight({ comment, number, children }: Props) {
    const { activeCommentId, setActiveCommentId, registerMarker } = useReport();
    const markRef = useRef<HTMLElement | null>(null);
    const buttonRef = useRef<HTMLButtonElement | null>(null);
    const [topOffset, setTopOffset] = useState<number | null>(null);

    useEffect(() => {
        registerMarker(comment.id, buttonRef.current);
        return () => registerMarker(comment.id, null);
    }, [comment.id, registerMarker]);

    useLayoutEffect(() => {
        function update() {
            const m = markRef.current;
            if (!m) return;
            setTopOffset(m.offsetTop);
        }
        update();
        window.addEventListener("resize", update);
        return () => window.removeEventListener("resize", update);
    });

    const isActive = activeCommentId === comment.id;

    return (
        <>
            <mark
                ref={markRef}
                className={"comment-highlight" + (isActive ? " is-active" : "")}
                onClick={() => setActiveCommentId(comment.id)}
                data-comment-id={comment.id}
            >
                {children}
            </mark>
            <button
                ref={buttonRef}
                type="button"
                className={"comment-marker" + (isActive ? " is-active" : "")}
                style={topOffset != null ? { top: topOffset } : undefined}
                onClick={(e) => {
                    e.stopPropagation();
                    setActiveCommentId(comment.id);
                }}
                aria-label={`Visa kommentar ${number}: ${comment.title}`}
            >
                {number}
            </button>
        </>
    );
}