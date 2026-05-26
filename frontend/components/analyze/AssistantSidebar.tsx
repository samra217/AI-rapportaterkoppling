"use client";

import { useEffect, useRef } from "react";
import { MessageCircle } from "lucide-react";
import FeedbackMessage from "../FeedbackMessage";
import { ChatMessage } from "./types";

import "../../styles/analyze.css";

type AssistantSidebarProps = {
    messages: ChatMessage[];
    isLoading: boolean;
    statusMessage: string | null;
};

export default function AssistantSidebar({
    messages,
    isLoading,
    statusMessage,
}: AssistantSidebarProps) {
 
    // Referens till botten av chatten för auto-scroll
    const bottomRef = useRef<HTMLDivElement | null>(null);

    // Scrollar automatiskt till senaste meddelandet när chatten uppdateras
    useEffect(() => {
        bottomRef.current?.scrollIntoView({
            behavior: "smooth",
        });
    }, [messages, statusMessage]);

    return (
        <aside className="assistant-sidebar">
            {/* Header */}
            <header className="assistant-sidebar-header">
                <MessageCircle
                    size={20}
                    aria-hidden="true"
                />
                <h2 className="assistant-sidebar-title">
                    Återkopplings-assistent
                </h2>
            </header>

            {/* Meddelandelista */}
            <div className="assistant-message-list">
                {messages.map((message, index) => {
                    // Kollar om senaste assistant-meddelandet fortfarande är tomt
                    const isEmptyAssistantMessage =
                        message.role === "assistant" &&
                        message.content.trim() === "";

                    return (
                        <div
                            key={index}
                            className={`assistant-chat-bubble ${message.role}`}
                        >
                            {/* Assistant-meddelanden */}
                            {message.role === "assistant" ? (
                                // Visa statusmeddelande medan AI:n fortfarande laddar
                                isEmptyAssistantMessage && isLoading ? (
                                    <span className="assistant-status-message">
                                        {statusMessage ||
                                            "Söker efter relevant kursinformation..."}
                                    </span>
                                ) : (
                                    // Renderar assistant-meddelanden med existerande FeedbackMessage-komponent
                                    <FeedbackMessage
                                        text={message.content}
                                        isLoading={
                                            isLoading &&
                                            index === messages.length - 1
                                        }
                                    />
                                )
                            ) : (
                                // User-meddelanden visas som vanlig text
                                message.content
                            )}
                        </div>
                    );
                })}

                {/* Visas när chatten är tom */}
                {messages.length === 0 && (
                    <div className="assistant-empty-message">
                        Ställ en fråga om återkopplingen här.
                    </div>
                )}

                {/* Auto-scroll target */}
                <div ref={bottomRef} />
            </div>
        </aside>
    );
}