"use client";

import { useState } from "react";
import UploadPage from "../components/analyze/UploadPage";
import ReportView from "../components/analyze/ReportView";
import { AnalyzeResponse, ChatMessage, Comment } from "../components/analyze/types";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export default function Page() {
    const [report, setReport] = useState<AnalyzeResponse | null>(null);
    const [chatMessages, setChatMessages] = useState<ChatMessage[]>([]);
    const [isChatLoading, setIsChatLoading] = useState(false);
    const [statusMessage, setStatusMessage] = useState<string | null>(null);


    function handleAnalyzed(data: AnalyzeResponse) {
        setReport(data);
        const intro: ChatMessage = {
            role: "assistant",
            content: data.summary || "Hej! jag har analyserat din rapport",
        }
        setChatMessages([intro]);
    }

    function streamChat(userText: string) {
        
    }

    function onAskAboutComment(comment: Comment) {
        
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