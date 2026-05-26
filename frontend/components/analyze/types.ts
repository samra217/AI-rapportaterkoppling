export type ChatMessage = {
    role: "user" | "assistant";
    content: string;
};

export type Comment = {
    id: string;
    title: string;
    description: string;
};

export type AnalyzeResponse = {
    summary: string;
    comments: Comment[];
};