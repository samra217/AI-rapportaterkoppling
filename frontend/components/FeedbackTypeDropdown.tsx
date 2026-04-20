"use client";

// Definierar de tillgängliga återkopplingstyperna och deras visningsnamn
const FEEDBACK_TYPES = [
  { value: "auto",       label: "Automatisk"},
  { value: "general",    label: "Generell återkoppling" },
  { value: "talsprak",   label: "Talspråk → Skriftspråk" },
  { value: "struktur",   label: "Struktur och sammanhang" },
  { value: "grammatik",  label: "Grammatik och formalia" },
  { value: "question",   label: "Ställ en fråga" },
];

type FeedbackTypeDropdownProps = {
  value: string;
  onChange: (value: string) => void;
  disabled?: boolean;
};

export default function FeedbackTypeDropdown({
  value,
  onChange,
  disabled,
}: FeedbackTypeDropdownProps) {
  return (
    <div className="feedback-type-wrapper">
      <label className="feedback-type-label">
        Välj återkopplingstyp:
      </label>
      <select
        className="feedback-type-select"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        disabled={disabled}
      >
        {FEEDBACK_TYPES.map((type) => (
          <option key={type.value} value={type.value}>
            {type.label}
          </option>
        ))}
      </select>
    </div>
  );
}