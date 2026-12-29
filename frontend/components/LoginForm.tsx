"use client";

import { useSearchParams } from "next/navigation";
import { useState, type FormEvent } from "react";
import { INPUT_CLASS, PasswordInput } from "@/components/PasswordInput";
import { isErrorResponse } from "@/lib/api";
import { safeNextPath } from "@/lib/auth";
import { goTo } from "@/lib/navigate";

const MESSAGES: Record<number, string> = {
  401: "Wrong username or password.",
  403: "This account is disabled. Ask an admin to enable it.",
  422: "Enter your username and password.",
  429: "Too many failed attempts. Wait a minute, then try again.",
};

// A 403 can also mean the account was just registered.
const CODE_MESSAGES: Record<string, string> = {
  ACCOUNT_PENDING:
    "Your account is waiting for an admin to approve it. Try again once they have.",
};

async function errorMessage(response: Response): Promise<string> {
  try {
    const body: unknown = await response.json();
    if (isErrorResponse(body) && CODE_MESSAGES[body.error.code]) {
      return CODE_MESSAGES[body.error.code];
    }
  } catch {
    // No JSON body: fall back to the status.
  }
  return MESSAGES[response.status] ?? "Something went wrong. Try again.";
}

/** The login form. On success the server sets the session cookie. */
export function LoginForm() {
  const params = useSearchParams();
  const next = safeNextPath(params.get("next"));
  // Set by the register page, with the new username filled in.
  const registered = params.get("registered");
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
      setError(await errorMessage(response));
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
      {registered ? (
        <p
          role="status"
          className="rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-emerald-900"
        >
          Account created. An admin needs to approve it before you can log in.
        </p>
      ) : null}
      <label className="flex flex-col gap-2">
        <span className="font-medium">Username</span>
        <input
          name="username"
          autoComplete="username"
          defaultValue={registered ?? undefined}
          required
          className={INPUT_CLASS}
        />
      </label>
      <PasswordInput
        label="Password"
        name="password"
        autoComplete="current-password"
        required
      />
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
