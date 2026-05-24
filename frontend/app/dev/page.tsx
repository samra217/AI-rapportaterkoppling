"use client";

import ReportContent from "../../components/analyze/ReportContent";
import { Comment } from "../../components/analyze/types";

const mockText = `Detta är första stycket i rapporten. Vi använde en kvalitativ metod för att samla in data.

Andra stycket beskriver resultaten. Analysen visar att metoden fungerade väl i praktiken.

Tredje stycket är slutsatsen. Sammanfattningsvis bidrar studien med nya insikter inom området.`;

const mockComments: Comment[] = [
    {
        id: "c1",
        passage_text: "Vi använde en kvalitativ metod",
        prefix: "stycket i rapporten.",
        suffix: "för att samla in data.",
        title: "Otydlig metodbeskrivning",
        description: "Beskriv varför kvalitativ metod valdes.",
        suggested_rewrite: "Vi valde kvalitativ metod eftersom...",
        section: "Metod"
    }
];


export default function DevPage() {
    
    return (
        <div style={{ padding: "2rem", maxWidth: "800px", margin: "0 auto" }}>
            <ReportContent text={mockText} comments={mockComments} zoom={1} searchQuery="" />
        </div>
    );
}