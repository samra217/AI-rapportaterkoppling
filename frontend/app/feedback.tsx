"use client";
import React from "react";
import { useState, useEffect, useRef, JSX} from "react";
import "../styles/feedback.css";


const FEEDBACKTEMP = `# Övergripande bedömning

Din rapport visar på ett gott akademiskt grepp och en tydlig struktur. Nedan följer detaljerad återkoppling per avsnitt.

# Styrkor

Inledningen: är välskriven och ger en god kontextualisering av problemet.
Metodavsnittet: beskriver datainsamlingen tydligt och motiverar valet av kvalitativ ansats.
Figurerna är välformatterade och direkt kopplade till analystexten.

## Förbättringsområden

1. Frågeställningen är något bred — försök avgränsa den så att den blir mer mätbar. 
2. Abstractet överstiger rekommenderat antal ord (ca 310 ord). Komprimera metoddelen. 
3. **Källförteckningen** har inkonsekvent APA-formatering — kontrollera webbkällor. 

Förslag

Överväg att lägga till ett avsnitt om forskningsetiska överväganden.`;


/*Slicar text vid specialtecken som instruerar progemmet hur texten ska visas, t.ex om den är i italic eller bold*/ 
function formatInline(text: string): (string | JSX.Element)[] {
  return text.split(/(\*\*[^*]+\*\*|\[\d+\])/g).map((part, i) => {
    if (/^\*\*[^*]+\*\*$/.test(part)) return <strong key={i}>{part.slice(2, -2)}</strong>;
    if (/^\[\d+\]$/.test(part)) return <span key={i} className="ref">{part}</span>;
    return part;
  });
}

/*
Hanterar fall då text ska vara fetstilt mm (kan enkelt utökas):
fetstil: *TEXT*
rubrik1: #
rubrik2: ##
rubrik3: ###
*/ 

function renderMarkdown(text: string): (JSX.Element | null)[] {
  return text.split("\n").map((line, i) => {
    if (line.startsWith("# ")) return <h2 key={i} className="md-h1">{line.slice(2)}</h2>;
    if (line.startsWith("## ")) return <h2 key={i} className="md-h2">{line.slice(3)}</h2>;
    if (line.startsWith("### ")) return <h3 key={i} className="md-h3">{line.slice(4)}</h3>;
    if (line.startsWith("*") && line.endsWith("*")) return <p key={i} className="md-bold">{line.slice(1, -1)}</p>;
    if (line.trim()) return <p key={i} className="md-p">{formatInline(line)}</p>;
    return null;
  });
}

export default function FeedBack() : JSX.Element {

    //Sätter deafaults som kollar ifall systemet genererar ett svar eller inte
    const [shown, setShown] = useState<string>("");
    const [running, setRunning] = useState<boolean>(false);
    //const [done, setDone] = useState<boolean>(false);
    const idx = useRef<number>(0);

    function startFeedback(): void {
        setShown("");
        setRunning(true);
        //setDone(false);
        idx.current = 0;
    }

    useEffect(() => {
        if(!running) return;

        const t = setInterval(() => { //Sätter en timer t
            idx.current += Math.round(Math.random() * 5) + 3;

            if(idx.current >= FEEDBACKTEMP.length) {
                setShown(FEEDBACKTEMP);
                setRunning(false);
                //setDone(true);
                clearInterval(t) //Rensar timern t
            } else {
                setShown(FEEDBACKTEMP.slice(0, idx.current));
            }
        }, 20);
        return () => clearInterval(t);
    }, [running]);

    //Kör återkopplingen direkt, tillfällig lösning innan knapp
    useEffect(() => {
        startFeedback();
    }, []);


    return (
    <div className="wrap">
        <div className="layout">
            <div className="chat-section">

                {/* Användarens "meddelande" */}
                <div className="user-bubble">
                    <div className="avatar user-avatar">Du</div>
                    <div className="bubble">
                        <p>Temp: Ge återkoppling på detta:</p>
                    </div>
                </div>
                
                {/* AI-svar */}
                {(shown || running) && (
                    <div className="ai-bubble">
                        <div className="avatar ai-avatar">AI</div>
                        <div className="ai-content">
                            {renderMarkdown(shown)}
                            {running && <span className="cursor">▍</span>}
                        </div>
                    </div>
                )}
                
                {/* Tom */}
                {(!shown || !running) && (
                    <div className="empty">
                        <p>Skicka in text och klicka <em>Generara återkoppling</em></p>
                    </div>
                )}
            </div>
        </div>
    </div>);
}





