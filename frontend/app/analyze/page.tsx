"use client";

import { useEffect, useState } from "react";
import UploadPage from "../components/analyze/UploadPage";
import ReportView from "../components/analyze/ReportView";
import { AnalyzeResponse, ChatMessage } from "../components/analyze/types";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export default function Page() {
    const [report, setReport] = useState<AnalyzeResponse | null>(null);
    const [chatMessages, setChatMessages] = useState<ChatMessage[]>([]);    

    const [statusMessage, setStatusMessage] = useState<string | null>(null);

    const [isChatLoading, setIsChatLoading] = useState(false);

    return (
        <div>
            {report
                ? <ReportView report={report} />
                : <UploadPage setReport={setReport} />
            }
        </div>
    )
}