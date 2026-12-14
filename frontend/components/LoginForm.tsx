"use client";

import { useSearchParams } from "next/navigation";
import { useState, type FormEvent } from "react";
import { safeNextPath } from "@/lib/auth";
import { goTo } from "@/lib/navigate";

const MESSAGES: Record<number, string> = {
  401: "Wrong username or password.",
  403: "This account is disabled. Ask an admin to enable it.",
  422: "Enter your username and password.",
  429: "Too many failed attempts. Wait a minute, then try again.",
};

/** The login form. On success the server sets the session cookie. */
export function LoginForm() {
  const next = safeNextPath(useSearchParams().get("next"));
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setPending(true);
    setError("");
    try {
      const response = await fetch("/api/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          username: form.get("username"),
          password: form.get("password"),
        }),
      });
      if (response.ok) {
        // A full page load, so the menu loads this user's permissions.
        goTo(next);
        return;
      }
      setError(MESSAGES[response.status] ?? "Something went wrong. Try again.");
    } catch {
      setError("The server could not be reached. Try again.");
    }
    setPending(false);
  }

  return (
    <form
      onSubmit={handleSubmit}
      className="mt-8 flex flex-col gap-5"
      noValidate
    >
      <label className="flex flex-col gap-2">
        <span className="font-medium">Username</span>
        <input
          name="username"
          autoComplete="username"
          required
          className="h-12 rounded-xl border border-slate-400 bg-slate-50 px-4"
        />
      </label>
      <label className="flex flex-col gap-2">
        <span className="font-medium">Password</span>
        <input
          name="password"
          type="password"
          autoComplete="current-password"
          required
          className="h-12 rounded-xl border border-slate-400 bg-slate-50 px-4"
        />
      </label>
      <p role="alert" className="min-h-6 font-medium text-red-700">
        {error}
      </p>
      <button
        type="submit"
        disabled={pending}
        className="h-12 rounded-xl bg-blue-700 px-4 font-medium text-white hover:bg-blue-800 disabled:opacity-60"
      >
        {pending ? "Logging in..." : "Log in"}
      </button>
    </form>
  );
}
