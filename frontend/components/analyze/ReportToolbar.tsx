import { Minus, Plus, Search } from "lucide-react";

interface ToolbarProps {
    zoom?: number;
    setZoom: (z: number) => void;
    searchQuery?: string;
    setSearchQuery: (s: string) => void;
}

export default function ReportToolbar({ zoom = 1, setZoom, searchQuery = "", setSearchQuery }: ToolbarProps) {
    const handleZoomIn = () => setZoom(Math.min(zoom + 0.1, 2));
    const handleZoomOut = () => setZoom(Math.max(zoom - 0.1, 0.5));

    return (
        <div className="toolbar-wrapper">
            <div className="toolbar">
                <button onClick={handleZoomOut} className="toolbar-btn" aria-label="Zoom out">
                    <Minus size={16} />
                </button>

                <div className="toolbar-divider" />

                <div className="toolbar-zoom">
                    {Math.round(zoom * 100)}%
                </div>

                <div className="toolbar-divider" />

                <button onClick={handleZoomIn} className="toolbar-btn" aria-label="Zoom in">
                    <Plus size={16} />
                </button>

                <div className="toolbar-divider" />

                <div className="toolbar-search">
                    <Search size={16} className="toolbar-search-icon" />
                    <input
                        type="text"
                        placeholder="Sök i PDF..."
                        className="toolbar-search-input"
                        value={searchQuery}
                        onChange={(e) => setSearchQuery(e.target.value)}
                    />
                </div>
            </div>
        </div>
    );
}