// components/analyze/SidebarChatInput.tsx
"use client";

import { useRef, useState } from "react";

interface SidebarChatInputProps {
  onSend: (text: string) => void;
  disabled?: boolean;
}

export default function SidebarChatInput({ onSend, disabled }: SidebarChatInputProps) {
  const [text, setText] = useState("");
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  function handleSend() {
    const trimmed = text.trim();
    if (!trimmed || disabled) return;
    onSend(trimmed);
    setText("");
    // Återställ textareans höjd efter skickat meddelande
    if (textareaRef.current) textareaRef.current.style.height = "auto";
  }

  function handleKeyDown(e: React.KeyboardEvent<HTMLTextAreaElement>) {
    // Enter skickar meddelandet, Shift+Enter lägger till ny rad
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  }

  function handleChange(e: React.ChangeEvent<HTMLTextAreaElement>) {
    setText(e.target.value);
    // Anpassa textareans höjd dynamiskt efter innehållet
    e.target.style.height = "auto";
    e.target.style.height = `${e.target.scrollHeight}px`;
  }

  return (
    <div className="sidebar-input-row">
      <textarea
        ref={textareaRef}
        className="sidebar-textarea"
        value={text}
        onChange={handleChange}
        onKeyDown={handleKeyDown}
        placeholder="Ställ en följdfråga..."
        disabled={disabled}
        rows={1}
      />
      <button
        className="sidebar-send-btn"
        onClick={handleSend}
        disabled={disabled || !text.trim()}
        type="button"
        aria-label="Skicka meddelande"
      >
        ↑
      </button>
    </div>
  );
}