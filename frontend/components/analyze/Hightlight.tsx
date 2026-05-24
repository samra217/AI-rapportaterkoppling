"use client";

import { useLayoutEffect, useEffect, useRef } from "react";

import "../../styles/analyze.css"

interface HighlightProps {
    commentId: string;
    children: React.ReactNode;
    registerMarker?: (id: string, el: HTMLElement | null) => void;
    onClick?: (commentId: string) => void;
}



export default function Highlight({ commentId, children, registerMarker, onClick }: HighlightProps) {
    const markRef = useRef<HTMLElement>(null);

    useEffect(() => {
        if (registerMarker && markRef.current) {
            registerMarker(commentId, markRef.current);
        }
    }, [commentId, registerMarker]);

    return (
        <mark
            ref={markRef}
            className="comment-highlight"
            data-comment-id={commentId}
            onClick={() => onClick?.(commentId)}
            style={{ cursor: "pointer" }}
        >
            {children}
        </mark>
    );
}