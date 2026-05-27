"use client";

import { useRef, useState } from "react";
import { FileText, Upload } from "lucide-react";
import { AnalyzeResponse } from "./types";

import "../../styles/analyze.css";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

interface UploadPageProps {
    setReport: (report: AnalyzeResponse) => void;
}

export default function UploadPage({ setReport }: UploadPageProps) {
    const [isDragging, setIsDragging] = useState(false);
    const [isAnalyzing, setIsAnalyzing] = useState(false);
    const [error, setError] = useState<string | null>(null);
    const inputRef = useRef<HTMLInputElement>(null);

    async function handleFile(file: File) {
        if (file.type !== "application/pdf") {
            setError("Endast PDF-filer stöds.");
            return;
        }

        setError(null);
        setIsAnalyzing(true);

        try {
            const formData = new FormData();
            formData.append("file", file);

            const res = await fetch(`${API_URL}/api/analyze/pdf`, {
                method: "POST",
                body: formData,
                credentials: "include",
            });

            if (!res.ok) throw new Error(`Fel: ${res.status}`);

            const data: AnalyzeResponse = await res.json();
            setReport(data);
        } catch (e) {
            setError("Något gick fel vid analysen. Försök igen.");
        } finally {
            setIsAnalyzing(false);
        }
    }

    return (
        <div className="upload-screen">
            <div className="text-center" style={{ maxWidth: "480px", marginBottom: "2rem" }}>
                <div className="upload-icon-wrapper">
                    <FileText size={40} color="#4DA3FF" />
                </div>
                <h2>Ladda upp en kandidatrapport</h2>
                <p>Dra och släpp en PDF-fil här eller klicka för att välja en fil. AI-assistenten kommer att analysera texten och generera kommentarer.</p>
            </div>

            <div
                className={`upload-dropzone ${isDragging ? "upload-dropzone--dragging" : ""}`}
                onDragOver={(e) => { e.preventDefault(); setIsDragging(true); }}
                onDragLeave={() => setIsDragging(false)}
                onDrop={(e) => { e.preventDefault(); setIsDragging(false); const file = e.dataTransfer.files[0]; if (file) handleFile(file); }}
                onClick={() => inputRef.current?.click()}
            >
                <input
                    ref={inputRef}
                    type="file"
                    accept="application/pdf"
                    style={{ display: "none" }}
                    onChange={(e) => { const file = e.target.files?.[0]; if (file) handleFile(file); }}
                />

                {isAnalyzing ? (
                    <>
                        <div className="upload-spinner" />
                        <p>Analyserar rapport...</p>
                    </>
                ) : (
                    <>
                        <Upload size={40} color="#b0bec5" />
                        <button className="upload-button" onClick={(e) => { e.stopPropagation(); inputRef.current?.click(); }}>
                            <Upload size={16} />
                            Välj PDF-fil
                        </button>
                        <p>Eller dra och släpp här</p>
                    </>
                )}
            </div>

            {error && <p style={{ color: "red", marginTop: "1rem" }}>{error}</p>}
        </div>
    );
}