"use client";

import { useState } from "react";
import ChatInput from "../components/ChatInput";

type Message = {
  role: "user" | "assistant";
  text: string;
};

export default function Page() {
  const [messages, setMessages] = useState<Message[]>([]);

  function handleSend(text: string) {
    setMessages((m) => [...m, { role: "user", text }]);

    setTimeout(() => {
      setMessages((m) => [
        ...m,
        { role: "assistant", text: "Jag har tagit emot din text." },
      ]);
    }, 500);
  }

  return (
    <main className="chat-page">
      <div className="chat-layout">
        <h1 className="chat-title">AI-rapportåterkoppling</h1>

        <div className="chat-window">
          {messages.length === 0 ? (
            <div className="chat-empty">
              Skriv in din text här så får du återkoppling på språk och struktur.
            </div>
          ) : (
            messages.map((m, i) => (
              <div key={i} className={`message-row ${m.role}`}>
                <div className={`message-bubble ${m.role}`}>{m.text}</div>
              </div>
            ))
          )}
        </div>

        <div className="chat-input-bar">
          <ChatInput onSend={handleSend} />
        </div>
      </div>
    </main>
  );
}