"use client";

import { useState } from "react";
import ChatInput from "../components/ChatInput";
import FeedbackMessage from "../components/FeedbackMessage";
import FeedbackTypeDropdown from "../components/FeedbackTypeDropdown";


type Message = {
  role: "user" | "assistant";
  text: string;
};

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export default function Page() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  // Håller koll på vilken återkopplingstyp användaren har valt
  const [feedbackType, setFeedbackType] = useState<string>("general");

  async function handleSend(text: string, file?: File) {
    // Visa användarens meddelande — PDF-namn om fil skickades, annars texten
    const userText = file ? `📄 ${file.name}${text ? `\n${text}` : ""}` : text;
    setMessages((m) => [...m, { role: "user", text: userText }]);
    setIsLoading(true);
    setError(null);
    setStatusMessage("Startar...");
    setMessages((m) => [...m, { role: "assistant", text: "" }]);

    try {
      let response: Response;
      
      if (file) {
        // ── PDF-flöde ───────────────────────────
        const formData = new FormData();
        formData.append("file", file);
        formData.append("feedback_type", feedbackType);
        response = await fetch(`${API_URL}/api/feedback/pdf`, {
          method: "POST",
          body: formData,
        });
      } else {
        // ── Textflöde ──────────────────────────
        response = await fetch(`${API_URL}/api/feedback`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            text,
            feedback_type: feedbackType,
          }),
        });
      }


      if (!response.ok) {
        const errorData = await response.json().catch(() => null);
        throw new Error(errorData?.detail || `Något gick fel: ${response.status}`);
      }

      // ── Läs SSE-strömmen token för token (samma logik för båda endpoints) ──
      const reader = response.body!.getReader();
      const decoder = new TextDecoder();

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        const chunk = decoder.decode(value, { stream: true });
        const lines = chunk.split("\n");

        for (const line of lines) {
          if (!line.startsWith("data: ")) continue;

          const jsonStr = line.slice(6).trim();
          if (!jsonStr) continue;

          try {
            const data = JSON.parse(jsonStr);

            if (data.type === "status") {
              setStatusMessage(data.message);
              continue;
            }

            if (data.token) {
              setMessages((m) => {
                const updated = [...m];
                const last = updated[updated.length - 1];
                if (last.role === "assistant") {
                  updated[updated.length - 1] = {
                    ...last,
                    text: last.text + data.token,
                  };
                }
                return updated;
              });
              continue;
            }

            if (data.done) {
              setStatusMessage(null);
              break;
            }

          } catch {
            continue;
          }
        }
      }
    } catch (err) {
      const message = err instanceof Error ? err.message : "Något gick fel";
      setError(message);
      setStatusMessage(null);
      setMessages((m) => m.filter((msg) => msg.text !== ""));
    } finally {
      setIsLoading(false);
      setStatusMessage(null);
    }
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
                {m.role === "assistant" ? (
                  <div className={`message-bubble ${m.role}`}>
                    {isLoading && i === messages.length - 1 && !m.text ? (
                      statusMessage
                    ) : (
                      <FeedbackMessage
                        text={m.text}
                        isLoading={isLoading && i === messages.length - 1}
                      />
                    )}
                  </div>
                ) : (
                  <div className={`message-bubble ${m.role}`}>
                    {m.text}
                  </div>
                )}
              </div>
            ))
          )}

          {error && (
            <div className="error-message">
              ⚠️ {error}
            </div>
          )}
        </div>

        <div className="chat-input-bar">
          <FeedbackTypeDropdown
            value={feedbackType}
           onChange={setFeedbackType}
           disabled={isLoading}
          />
          <ChatInput onSend={handleSend} disabled={isLoading} />
        </div>
      </div>
    </main>
  );
}