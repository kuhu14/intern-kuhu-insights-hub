"use client";

import { useState } from "react";
import { api, type Rating } from "@/lib/api";

const BUTTONS: { rating: Rating; icon: string; label: string }[] = [
  { rating: "up", icon: "👍", label: "Good answer" },
  { rating: "down", icon: "👎", label: "Bad answer" },
];

/**
 * Thumbs up or down under one finished answer (Week 9). The rating is saved in
 * chat_log with the question, so wrong answers can be found and looked at.
 * Pressing the other button changes the rating.
 */
export function AnswerFeedback({ chatId }: { chatId: number }) {
  const [rating, setRating] = useState<Rating | null>(null);
  const [saving, setSaving] = useState(false);
  const [failed, setFailed] = useState(false);

  async function rate(choice: Rating) {
    if (saving || choice === rating) return;
    const before = rating;
    setRating(choice); // show it at once; put it back if saving fails
    setSaving(true);
    setFailed(false);
    try {
      await api.rateAnswer(chatId, choice);
    } catch {
      setRating(before);
      setFailed(true);
    } finally {
      setSaving(false);
    }
  }

  return (
    <div
      role="group"
      aria-label="Rate this answer"
      className="flex items-center gap-1 text-sm text-slate-600"
    >
      {BUTTONS.map(({ rating: choice, icon, label }) => (
        <button
          key={choice}
          type="button"
          aria-label={label}
          aria-pressed={rating === choice}
          disabled={saving}
          onClick={() => void rate(choice)}
          className={`flex h-8 w-8 items-center justify-center rounded-lg border ${
            rating === choice
              ? "border-blue-700 bg-blue-50"
              : "border-transparent hover:border-slate-300 hover:bg-slate-100"
          } disabled:opacity-60`}
        >
          <span aria-hidden="true">{icon}</span>
        </button>
      ))}
      {/* Read out by screen readers when it changes. */}
      <span aria-live="polite" className="ml-1">
        {failed
          ? "Could not save your rating. Try again."
          : rating
            ? "Thanks for the feedback."
            : null}
      </span>
    </div>
  );
}
