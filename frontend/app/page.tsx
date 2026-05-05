"use client";

import { useEffect, useState } from "react";
import ChatInput from "../components/ChatInput";
import FeedbackMessage from "../components/FeedbackMessage";
import FeedbackTypeDropdown from "../components/FeedbackTypeDropdown";

type Message = {
  role: "user" | "assistant";
  text: string;
};
function getRagVariant(): boolean {
  return (
    document.cookie
      .split("; ")
      .find((row) => row.startsWith("rag_variant="))
      ?.split("=")[1] === "true"
  );
}

// Hämtar backend-URL från miljövariabel, eller använder localhost som standard vid lokal utveckling
const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export default function Page() {
  const [messages, setMessages] = useState<Message[]>([]);

  // Håller koll på om AI:n just nu genererar ett svar — används för att
  // inaktivera input-fältet och visa blinkande cursor
  const [isLoading, setIsLoading] = useState(false);

  // Eventuellt felmeddelande som visas i chatten om något går fel
  const [error, setError] = useState<string | null>(null);

  // Håller koll på vilket steg i backend-processen vi är i
  const [statusMessage, setStatusMessage] = useState<string | null>(null);

  // Håller koll på vilken återkopplingstyp användaren har valt
  const [feedbackType, setFeedbackType] = useState<string>("general");

  // Håller koll på vilken A/B-testvariant användaren fått
  // true = RAG, false = utan RAG, null = inte hämtad ännu
  const [ragVariant, setRagVariant] = useState<boolean | null>(null);

  //Tilldela A/B-testning-varianten direkt i frontend också, så vi kan skicka den som query-param om vi vill
  useEffect(() => {
    async function initRagVariant() {
      // Anropar backend så att rag_variant-cookie sätts om den inte redan finns
      await fetch(`${API_URL}`, { credentials: "include" });

      // Läser sedan cookien i frontend och sparar varianten i state
      setRagVariant(getRagVariant());
    }

    initRagVariant();
  }, []);

  async function handleSend(text: string, file?: File) {
    // Visa användarens meddelande — PDF-namn om fil skickades, annars texten
    const userText = file ? `📄 ${file.name}${text ? `\n${text}` : ""}` : text;
    // Lägg till användarens meddelande i chatten
    setMessages((m) => [...m, { role: "user", text: userText }]);
    setIsLoading(true);
    setError(null);

    // Sätt en initial status direkt när vi skickar requesten
    setStatusMessage("Startar...");

    // Lägg till ett tomt AI-meddelande som vi fyller på med tokens
    setMessages((m) => [...m, { role: "assistant", text: "" }]);

    try {
      let response: Response;

      if (file) {
        // PDF //
        const formData = new FormData();
        formData.append("file", file);
        formData.append("feedback_type", feedbackType);

        // Skicka användarens text till backend-endpointen POST /api/pdf
        response = await fetch(`${API_URL}/api/feedback/pdf`, {
          method: "POST",
          body: formData,
          // OBS: sätt INTE Content-Type — fetch sätter multipart/form-data automatiskt
          credentials: "include", // Skicka cookies för att backend ska kunna läsa rag_variant
        });
      } else {
        // ── Textflöde ──
        response = await fetch(`${API_URL}/api/feedback`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ text, feedback_type: feedbackType }),
          credentials: "include", // Skicka cookies för att backend ska kunna läsa rag_variant
        });
      }

      if (!response.ok) {
        const errorData = await response.json().catch(() => null);
        throw new Error(
          errorData?.detail || `Något gick fel: ${response.status}`,
        );
      }

      // Läs SSE-strömmen token för token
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

            // Om backend skickar vilket steg vi är i
            if (data.type === "status") {
              setStatusMessage(data.message);
              continue;
            }

            if (data.token) {
              // Lägg till token i det senaste AI-meddelandet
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
      // Ta bort det tomma AI-meddelandet om något gick fel
      setMessages((m) => m.filter((msg) => msg.text !== ""));
    } finally {
      setIsLoading(false);
      setStatusMessage(null);
    }
  }

  // Väljer rätt användartestlänk beroende på cookie
  const userTestLink =
  ragVariant === true
    ? "https://docs.google.com/forms/d/e/1FAIpQLSfhCg4paAY_PhpZZYfnha_MQHRuJU_T7pJWfjFLFs-boC-9mw/viewform?usp=publish-editor"
    : "https://docs.google.com/forms/d/e/1FAIpQLSfYmSwtg7qNL1ARhR455JyedQgb1cpRq0BO-_lQlUqM2811ZA/viewform?usp=dialog";

  return (
    <main className="chat-page">
      <div className="chat-layout">
        <h1 className="chat-title">AI-rapportåterkoppling</h1>


        {/* Visa användartestlänk när vi vet vilken variant användaren har */}
        {ragVariant !== null && (
          <a
            href={userTestLink}
            target="_blank"
            rel="noreferrer"
            className="user-test-link"
          >
            Länk till användartest
          </a>
        )}

        <div className="chat-window">
          {messages.length === 0 ? (
            <div className="chat-empty">
              Skriv in din text här så får du återkoppling på språk och
              struktur.
            </div>
          ) : (
            messages.map((m, i) => (
              <div key={i} className={`message-row ${m.role}`}>
                {m.role === "assistant" ? (
                  <div className={`message-bubble ${m.role}`}>
                    {/* Visa aktuellt steg från backend innan första AI-texten kommit */}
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
                  // Vanliga användarmeddelanden visas som vanlig text
                  <div className={`message-bubble ${m.role}`}>{m.text}</div>
                )}
              </div>
            ))
          )}

          {/* Visa felmeddelande om något gick fel */}
          {error && <div className="error-message">⚠️ {error}</div>}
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
