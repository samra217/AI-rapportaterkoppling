"use client";

import React, { JSX } from "react";

/**
 * Hanterar inline-formattering i en rad text.
 * - **text** → fetstil
 * - [1], [2] → referenser
 */
function formatInline(text: string): (string | JSX.Element)[] {
  return text.split(/(\*\*[^*]+\*\*|\[\d+\])/g).map((part, i) => {
    // Fetstil
    if (/^\*\*[^*]+\*\*$/.test(part)) {
      return <strong key={i}>{part.slice(2, -2)}</strong>;
    }

    // Referenser
    if (/^\[\d+\]$/.test(part)) {
      return (
        <span key={i} className="ref">
          {part}
        </span>
      );
    }

    // Vanlig text
    return part;
  });
}

/**
 * En enkel markdown-liknande renderer.
 * Tolkar rubriker och stycken från texten och gör om till JSX.
 */
function renderMarkdown(text: string): (JSX.Element | null)[] {
  return text.split("\n").map((line, i) => {
    // Rubrik nivå 1
    if (line.startsWith("# ")) {
      return (
        <h1 key={i} className="md-h1">
          {line.slice(2)}
        </h1>
      );
    }

    // Rubrik nivå 2
    if (line.startsWith("## ")) {
      return (
        <h2 key={i} className="md-h2">
          {line.slice(3)}
        </h2>
      );
    }

    // Rubrik nivå 3
    if (line.startsWith("### ")) {
      return (
        <h3 key={i} className="md-h3">
          {line.slice(4)}
        </h3>
      );
    }

    // Rad markerad med *text*
    if (line.startsWith("*") && line.endsWith("*")) {
      return (
        <p key={i} className="md-bold">
          {line.slice(1, -1)}
        </p>
      );
    }

    // Vanlig paragraf
    if (line.trim()) {
      return (
        <p key={i} className="md-p">
          {formatInline(line)}
        </p>
      );
    }

    // Tom rad → renderas inte
    return null;
  });
}

type FeedbackMessageProps = {
  text: string;
  isLoading?: boolean;
};

/**
 * Wrapper-komponent för att visa AI-svar i chatten.
 * Använder markdown-rendering ovan + visar cursor vid streaming.
 */
export default function FeedbackMessage({
  text,
  isLoading = false,
}: FeedbackMessageProps): JSX.Element {
  return (
    <div className="feedback-message">
      {renderMarkdown(text)}

      {/* Blinkande cursor medan svar fortfarande genereras */}
      {isLoading && <span className="cursor">▍</span>}
    </div>
  );
}