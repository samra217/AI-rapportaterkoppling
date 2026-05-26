// components/analyze/types.ts

export interface Comment {
  id: string;
  passage_text: string;
  prefix: string;
  suffix: string;
  title: string;
  description: string;
  suggested_rewrite: string | null;
  section: string;
}

export interface AnalyzeResponse {
  report_text: string;
  summary: string;
  comments: Comment[];
}

export interface ChatMessage {
  role: "user" | "assistant";
  content: string;
}
