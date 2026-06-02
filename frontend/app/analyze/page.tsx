"use client";

import { useState } from "react";
import UploadPage from "../../components/analyze/UploadPage";
import ReportView from "../../components/analyze/ReportView";
import { AnalyzeResponse, ChatMessage, Comment } from "../../components/analyze/types";
import FeedbackMessage from "@/components/FeedbackMessage";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export default function Page() {
    const [report, setReport] = useState<AnalyzeResponse | null>(() => {
        const saved = sessionStorage.getItem("report");
        return saved ? JSON.parse(saved) : null;
    })
    const [chatMessages, setChatMessages] = useState<ChatMessage[]>([]);
    const [isChatLoading, setIsChatLoading] = useState(false);
    const [statusMessage, setStatusMessage] = useState<string | null>(null);


    function handleAnalyzed(data: AnalyzeResponse) {
        setReport(data);
        sessionStorage.setItem("report", JSON.stringify(data));
        const intro: ChatMessage = {
            role: "assistant",
            content: data.summary || "Hej! jag har analyserat din rapport",
        }
        setChatMessages([intro]);
    }

    function streamChat(userText: string) {
    // Lägg till användarens meddelande i chatten
    const userMsg: ChatMessage = { role: "user", content: userText };
    setChatMessages(prev => [...prev, userMsg]);
    setIsChatLoading(true);
    setStatusMessage("Startar...");

    // Lägg till ett tomt AI-meddelande som fylls på token för token
    const assistantMsg: ChatMessage = { role: "assistant", content: "" };
    setChatMessages(prev => [...prev, assistantMsg]);

    fetch(`${API_URL}/api/feedback`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text: userText, feedback_type: "side_bar_chat"}),
        credentials: "include", // Skicka cookies för A/B-testning
    })
        .then(res => res.body!.getReader())
        .then(async (reader) => {
            const decoder = new TextDecoder();
            let assistantText = "";

            // Läs SSE-strömmen token för token
            while (true) {
                const { done, value } = await reader.read();
                if (done) break;

                const chunk = decoder.decode(value, { stream: true });
                for (const line of chunk.split("\n")) {
                    if (!line.startsWith("data: ")) continue;
                    const jsonStr = line.slice(6).trim();
                    console.log("SSE:", jsonStr);
                    if (!jsonStr) continue;

                    try {
                        const data = JSON.parse(jsonStr);
                        // Visa statusmeddelande från backend (t.ex. "Analyserar...")
                        if (data.type === "status") { setStatusMessage(data.message); continue; }
                        // Bygg upp AI-svaret genom att ersätta sista meddelandet med uppdaterad text
                        if (data.token) {
                            assistantText += data.token;
                            setChatMessages(prev => [
                                ...prev.slice(0, -1),
                                { role: "assistant", content: assistantText },
                            ]);
                        }
                        if (data.done) break;
                    } catch { continue; }
                }
            }
        })
        .catch(() => setStatusMessage("Något gick fel."))
        .finally(() => {
            setIsChatLoading(false);
            setStatusMessage(null);
        });
}

function onAskAboutComment(comment: Comment) {
    // Formatera kommentarens fält till ett strukturerat användarmeddelande
    const userText =
        `Jag har en fråga om kommentaren i avsnittet "${comment.section}":\n` +
        `Titel: ${comment.title}\n` +
        `Beskrivning: ${comment.description}\n` +
        `Förslag: ${comment.suggested_rewrite ?? "–"}\n` +
        `Kan du utveckla resonemanget och förklara mer?`;
    // Skicka det formaterade meddelandet till chat-strömmen
    streamChat(userText);
}

    if (!report) return <UploadPage setReport={handleAnalyzed} />;

    return (
        <ReportView
            data={report}
            chatMessages={chatMessages}
            isChatLoading={isChatLoading}
            statusMessage={statusMessage}
            onSendChat={streamChat}
            onAskAboutComment={onAskAboutComment}
        />
    );
}