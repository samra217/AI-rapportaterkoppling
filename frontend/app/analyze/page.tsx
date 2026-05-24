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

    function onSendChat(text: string) {
        // SCRUM-92
    }

    function onAskAboutComment(comment: Comment) {
        // SCRUM-92
    }

    if (!report) return <UploadPage setReport={setReport} />;

    return (
        <ReportView
            data={report}
            chatMessages={chatMessages}
            isChatLoading={isChatLoading}
            statusMessage={statusMessage}
            onSendChat={onSendChat}
            onAskAboutComment={onAskAboutComment}
        />
    );
}