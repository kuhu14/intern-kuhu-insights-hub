import { useEffect, useState } from "react";
import { isIsoDate } from "@/lib/salesFilters";

const DEBOUNCE_MS = 500;

type DateInputProps = {
  id: string;
  className: string;
  /** YYYY-MM-DD, or "" for no date. */
  value: string;
  onChange: (value: string) => void;
};

/** A date input that reports a change only after the typing has paused. */
export function DateInput({ id, className, value, onChange }: DateInputProps) {
  const [draft, setDraft] = useState(value);
  const [previousValue, setPreviousValue] = useState(value);

  // The URL changed some other way (the Back button): show the new date.
  if (value !== previousValue) {
    setPreviousValue(value);
    setDraft(value);
  }

  useEffect(() => {
    if (draft === value) return;
    if (draft !== "" && !isIsoDate(draft)) return;
    const timer = setTimeout(() => onChange(draft), DEBOUNCE_MS);
    return () => clearTimeout(timer);
  }, [draft, value, onChange]);

  return (
    <input
      id={id}
      type="date"
      max="9999-12-31"
      className={className}
      value={draft}
      onChange={(event) => setDraft(event.target.value)}
    />
  );
}
