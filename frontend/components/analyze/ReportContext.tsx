// components/analyze/ReportContext.tsx
"use client";

import { createContext, useContext, useRef, useState } from "react";
import type { Comment, ChatMessage } from "./types";

// ── Typer ────────────────────────────────────────────────────
interface ReportContextValue {
  comments: Comment[];
  setComments: (comments: Comment[]) => void;
  activeCommentId: string | null;
  setActiveCommentId: (id: string | null) => void;
  registerMarker: (id: string, el: HTMLElement | null) => void;
  getMarker: (id: string) => HTMLElement | undefined;
  chatHistory: ChatMessage[];
  askChat: (userMessage: string) => void;
}

// ── Kontext ───────────────────────────────────────────────────
const ReportContext = createContext<ReportContextValue | null>(null);

// ── Provider ──────────────────────────────────────────────────
export function ReportProvider({ children }: { children: React.ReactNode }) {
  const [comments, setComments] = useState<Comment[]>([]);
  const [activeCommentId, setActiveCommentId] = useState<string | null>(null);
  const [chatHistory, setChatHistory] = useState<ChatMessage[]>([]);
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

  function askChat(userMessage: string) {
    const newMessage: ChatMessage = { role: "user", content: userMessage };
    setChatHistory((prev) => [...prev, newMessage]);
    //  anropa chat-endpoint (SCRUM-92)
  }

  return (
    <ReportContext.Provider
      value={{
        comments,
        setComments,
        activeCommentId,
        setActiveCommentId,
        registerMarker,
        getMarker,
        chatHistory,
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