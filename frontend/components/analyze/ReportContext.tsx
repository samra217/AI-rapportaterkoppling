// components/analyze/ReportContext.tsx
"use client";

import { createContext, useContext, useRef, useState } from "react";
import type { Comment, ChatMessage } from "./types";

// ── Typer ────────────────────────────────────────────────────
interface ReportContextValue {
  comments: Comment[];
  activeCommentId: string | null;
  setActiveCommentId: (id: string | null) => void;
  registerMarker: (id: string, el: HTMLElement | null) => void;
  getMarker: (id: string) => HTMLElement | undefined;
  askChat: (userMessage: string) => void;
}

interface ReportProviderProps {
  children: React.ReactNode;
  comments: Comment[];         
  askChat: (commentId: string) => void;
}

// ── Kontext ───────────────────────────────────────────────────
const ReportContext = createContext<ReportContextValue | null>(null);

// ── Provider ──────────────────────────────────────────────────
export function ReportProvider({ children, comments, askChat }: ReportProviderProps) {
  const [activeCommentId, setActiveCommentId] = useState<string | null>(null);
  const markerRefs = useRef<Map<string, HTMLElement>>(new Map());

  function registerMarker(id: string, el: HTMLElement | null) {
    if (el) {
      markerRefs.current.set(id, el);
    } else {
      markerRefs.current.delete(id);
    }
  }

  function getMarker(id: string): HTMLElement | undefined {
    return markerRefs.current.get(id);
  }



  return (
    <ReportContext.Provider
      value={{
        comments,
        activeCommentId,
        setActiveCommentId,
        registerMarker,
        getMarker,
        askChat,
      }}
    >
      {children}
    </ReportContext.Provider>
  );
}

// ── Hook ──────────────────────────────────────────────────────
export function useReport(): ReportContextValue {
  const ctx = useContext(ReportContext);
  if (!ctx) throw new Error("useReport måste användas inom en ReportProvider");
  return ctx;
}