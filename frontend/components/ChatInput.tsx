"use client";

import { useState, useRef } from "react";

type ChatInputProps = {
  onSend: (text: string, file?: File) => void;
  disabled?: boolean;
};

export default function ChatInput({ onSend, disabled }: ChatInputProps) {
  const [text, setText] = useState("");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);


  function send() {
    const trimmed = text.trim();
    if ((!trimmed && !selectedFile) || disabled) return;

    onSend(trimmed, selectedFile ?? undefined);
    setText("");
    setSelectedFile(null);
    if (fileInputRef.current) fileInputRef.current.value = "";
  }

  function handleKeyDown(e: React.KeyboardEvent<HTMLTextAreaElement>) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      send();
    }
  }

  function handleFileChange(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (file && file.type === "application/pdf") {
      setSelectedFile(file);
    }
  }

  function removeFile() {
    setSelectedFile(null);
    if (fileInputRef.current) fileInputRef.current.value = "";
  }


  return (
     <div className="chat-input-wrapper">
      {/* PDF-förhandsvisning */}
      {selectedFile && (
        <div className="chat-file-preview">
          <span className="chat-file-icon">📄</span>
          <span className="chat-file-name">{selectedFile.name}</span>
          <button
            className="chat-file-remove"
            onClick={removeFile}
            type="button"
            aria-label="Ta bort fil"
          >
            ✕
          </button>
        </div>
      )}

      <div className="chat-input-row">
        {/* Dold fil-input */}
        <input
          ref={fileInputRef}
          type="file"
          accept="application/pdf"
          className="chat-file-input"
          onChange={handleFileChange}
          disabled={disabled}
        />

        {/* PDF-uppladdningsknapp */}
        <button
          className="chat-upload-btn"
          onClick={() => fileInputRef.current?.click()}
          disabled={disabled}
          type="button"
          aria-label="Ladda upp PDF"
          title="Ladda upp PDF"
        >
          📎
        </button>

        <textarea
          className="chat-textarea"
          value={text}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="Skriv din text här..."
          disabled={disabled}
          rows={1}
        />

        <button
          className="chat-send-btn"
          onClick={send}
          disabled={disabled || (!text.trim() && !selectedFile)}
          type="button"
        >
          ↑
        </button>
      </div>
    </div>
  );
}