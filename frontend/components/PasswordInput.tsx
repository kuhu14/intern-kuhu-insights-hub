"use client";

import { useState, type InputHTMLAttributes } from "react";

type PasswordInputProps = Omit<
  InputHTMLAttributes<HTMLInputElement>,
  "type"
> & {
  label: string;
  hint?: string;
};

export const INPUT_CLASS =
  "h-12 w-full rounded-xl border border-slate-400 bg-slate-50 px-4 aria-[invalid=true]:border-red-600";

/**
 * A password field with a Show / Hide button, so people can check what they
 * typed. The button sits outside the input's label, so the label stays
 * "Password" for screen readers and the tests.
 */
export function PasswordInput({
  label,
  hint,
  id,
  ...props
}: PasswordInputProps) {
  const [visible, setVisible] = useState(false);
  const inputId = id ?? props.name ?? "password";
  const hintId = hint ? `${inputId}-hint` : undefined;

  return (
    <div className="flex flex-col gap-2">
      <label htmlFor={inputId} className="font-medium">
        {label}
      </label>
      <div className="relative">
        <input
          {...props}
          id={inputId}
          type={visible ? "text" : "password"}
          aria-describedby={hintId}
          className={`${INPUT_CLASS} pr-20`}
        />
        <button
          type="button"
          aria-label={
            visible
              ? `Hide ${label.toLowerCase()}`
              : `Show ${label.toLowerCase()}`
          }
          aria-pressed={visible}
          onClick={() => setVisible(!visible)}
          className="absolute inset-y-1.5 right-1.5 rounded-lg px-3 text-sm font-medium text-slate-700 hover:bg-slate-200"
        >
          {visible ? "Hide" : "Show"}
        </button>
      </div>
      {hint ? (
        <p id={hintId} className="text-sm text-slate-600">
          {hint}
        </p>
      ) : null}
    </div>
  );
}
