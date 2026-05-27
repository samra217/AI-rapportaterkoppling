"use client";

import { useEffect, useRef } from "react";
import { Bot } from "lucide-react";
import FeedbackMessage from "../FeedbackMessage";
import SidebarChatInput from "./SidebarChatInput";
import { ChatMessage } from "./types";

import "../../styles/analyze.css";

type AssistantSidebarProps = {
    messages: ChatMessage[];
    isLoading: boolean;
    statusMessage: string | null;
    onSend: (text: string) => void;
};

export default function AssistantSidebar({
    messages,
    isLoading,
    statusMessage,
    onSend,
}: AssistantSidebarProps) {
    const bottomRef = useRef<HTMLDivElement | null>(null);

    // Scrollar automatiskt till senaste meddelandet när chatten uppdateras
    useEffect(() => {
        bottomRef.current?.scrollIntoView({
            behavior: "smooth",
        });
    }, [messages, statusMessage]);

    return (
        <aside className="assistant-sidebar">
            <header className="assistant-sidebar-header">
                <Bot size={20} aria-hidden="true" />

                <h2 className="assistant-sidebar-title">
                    Återkopplings-assistent
                </h2>
            </header>

            <div className="assistant-message-list">
                {messages.map((message, index) => {
                    const isEmptyAssistantMessage =
                        message.role === "assistant" &&
                        message.content.trim() === "";

                    return (
                        <div
                            key={index}
                            className={`assistant-chat-bubble ${message.role}`}
                        >
                            {message.role === "assistant" ? (
                                isEmptyAssistantMessage && isLoading ? (
                                    <span className="assistant-status-message">
                                        {statusMessage ||
                                            "Söker efter relevant kursinformation..."}
                                    </span>
                                ) : (
                                    <FeedbackMessage
                                        text={message.content}
                                        isLoading={
                                            isLoading &&
                                            index === messages.length - 1
                                        }
                                    />
                                )
                            ) : (
                                message.content
                            )}
                        </div>
                    );
                })}

                {messages.length === 0 && (
                    <div className="assistant-empty-message">
                        Ställ en fråga om återkopplingen här.
                    </div>
                )}

                <div ref={bottomRef} />
            </div>

            <div className="assistant-sidebar-input">
                <SidebarChatInput onSend={onSend} disabled={isLoading} />
            </div>
        </aside>
    );
}