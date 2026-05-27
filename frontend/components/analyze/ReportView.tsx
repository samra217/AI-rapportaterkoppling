"use client";

import { useState } from "react";
//import AssistantSidebar from "./AssistantSidebar";
import CommentPopup from "./CommentPopup";
import ReportContent from "./ReportContent";
import { ReportProvider } from "./ReportContext";
import ReportToolbar from "./ReportToolbar";
import { AnalyzeResponse, ChatMessage, Comment } from "./types";

import "../../styles/analyze.css";


interface ReportViewProps {
    data: AnalyzeResponse;
    chatMessages: ChatMessage[];
    isChatLoading: boolean;
    statusMessage: string | null;
    onSendChat: (text: string) => void;
    onAskAboutComment: (comment: Comment) => void;
}


export default function ReportView({data, chatMessages, isChatLoading, statusMessage, onSendChat, onAskAboutComment}:ReportViewProps) {
    const [zoom, setZoom] = useState<number>(1);
    const [searchQuery, setSearchQuery] = useState<string>("");

    function askChat(commentId: string) {
        const comment = data.comments.find(c => c.id === commentId);
        if (comment) onAskAboutComment(comment);
    }
    return (
        <ReportProvider comments={data.comments} askChat={askChat}>
            <div className="analyze-app">
                <ReportToolbar
                zoom={zoom}
                setZoom={setZoom}
                searchQuery={searchQuery}
                setSearchQuery={setSearchQuery}/>
                <div className="report-layout">
                    <main className="report-main">
                        <div className="report-page">
                            <ReportContent text={data.report_text} zoom={zoom} searchQuery={searchQuery}/>
                        </div>
                    </main>
                    {/*<AssistantSidebar messages={chatMessages} isLoading={isChatLoading} statusMessage={statusMessage} onSend={onSendChat}/>*/}
                </div>
                <CommentPopup/>
            </div>
        </ReportProvider>
    )
}