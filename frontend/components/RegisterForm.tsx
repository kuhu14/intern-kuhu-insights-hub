"use client";

import { useState, type FormEvent } from "react";
import { INPUT_CLASS, PasswordInput } from "@/components/PasswordInput";
import { isErrorResponse } from "@/lib/api";
import { goTo } from "@/lib/navigate";

/** The same rules as the API (RegisterRequest), checked here first. */
export const MIN_PASSWORD_LENGTH = 12;
const USERNAME_PATTERN = /^[A-Za-z0-9_]{3,30}$/;
const EMAIL_PATTERN = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;

type Field = "username" | "full_name" | "email" | "password" | "confirm";
type Values = Record<Field, string>;
type Errors = Partial<Record<Field, string>>;

/** What is wrong with each field, before anything is sent. */
export function validate(values: Values): Errors {
  const errors: Errors = {};
  const username = values.username.trim();
  if (!USERNAME_PATTERN.test(username)) {
    errors.username = "Use 3 to 30 letters, digits or _ (no spaces).";
  }
  if (values.full_name.trim().length < 2) {
    errors.full_name = "Enter your full name.";
  }
  if (!EMAIL_PATTERN.test(values.email.trim())) {
    errors.email = "Enter an email address like name@example.com.";
  }
  if (values.password.length < MIN_PASSWORD_LENGTH) {
    errors.password = `Use at least ${MIN_PASSWORD_LENGTH} characters.`;
  } else if (
    username &&
    values.password.toLowerCase().includes(username.toLowerCase())
  ) {
    errors.password = "The password must not contain your username.";
  }
  if (values.confirm !== values.password) {
    errors.confirm = "The passwords do not match.";
  }
  return errors;
}

const STATUS_MESSAGES: Record<number, string> = {
  409: "That username or email is already registered. Log in instead, or pick another.",
  422: "Check the details and try again.",
  429: "Too many sign-ups from here. Try again later.",
};

/** The sign-up form. A new account waits for an admin, so no one is logged in. */
export function RegisterForm() {
  const [errors, setErrors] = useState<Errors>({});
  const [formError, setFormError] = useState("");
  const [pending, setPending] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const values = Object.fromEntries(
      (["username", "full_name", "email", "password", "confirm"] as const).map(
        (name) => [name, String(form.get(name) ?? "")],
      ),
    ) as Values;

    const found = validate(values);
    setErrors(found);
    setFormError("");
    if (Object.keys(found).length > 0) {
      // Move to the first field that needs fixing.
      const first = Object.keys(found)[0];
      event.currentTarget
        .querySelector<HTMLInputElement>(`[name="${first}"]`)
        ?.focus();
      return;
    }

    setPending(true);
    try {
      const response = await fetch("/api/auth/register", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          username: values.username.trim(),
          full_name: values.full_name.trim(),
          email: values.email.trim(),
          password: values.password,
        }),
      });
      if (response.ok) {
        const username = values.username.trim().toLowerCase();
        goTo(`/login?registered=${encodeURIComponent(username)}`);
        return;
      }
      let message = STATUS_MESSAGES[response.status];
      if (response.status === 422) {
        // The API names the field, e.g. "body.email: Enter an email address ...".
        const body: unknown = await response.json().catch(() => null);
        if (isErrorResponse(body)) message = body.error.message;
      }
      setFormError(message ?? "Something went wrong. Try again.");
    } catch {
      setFormError("The server could not be reached. Try again.");
    }
    setPending(false);
  }

  return (
    <form
      onSubmit={handleSubmit}
      className="mt-8 flex flex-col gap-4"
      noValidate
    >
      <TextField
        label="Username"
        name="username"
        autoComplete="username"
        hint="3 to 30 letters, digits or _. You log in with it."
        error={errors.username}
      />
      <TextField
        label="Full name"
        name="full_name"
        autoComplete="name"
        error={errors.full_name}
      />
      <TextField
        label="Email"
        name="email"
        type="email"
        autoComplete="email"
        error={errors.email}
      />
      <div>
        <PasswordInput
          label="Password"
          name="password"
          autoComplete="new-password"
          hint={`At least ${MIN_PASSWORD_LENGTH} characters. A short sentence works well.`}
          aria-invalid={errors.password ? true : undefined}
          aria-errormessage={errors.password ? "password-error" : undefined}
          required
        />
        <FieldError id="password-error" message={errors.password} />
      </div>
      <div>
        <PasswordInput
          label="Confirm password"
          name="confirm"
          autoComplete="new-password"
          aria-invalid={errors.confirm ? true : undefined}
          aria-errormessage={errors.confirm ? "confirm-error" : undefined}
          required
        />
        <FieldError id="confirm-error" message={errors.confirm} />
      </div>

      <p role="alert" className="min-h-6 font-medium text-red-700">
        {formError}
      </p>
      <button
        type="submit"
        disabled={pending}
        className="h-12 rounded-xl bg-blue-700 px-4 font-medium text-white hover:bg-blue-800 disabled:opacity-60"
      >
        {pending ? "Creating account..." : "Create account"}
      </button>
    </form>
  );
}

type TextFieldProps = {
  label: string;
  name: Field;
  type?: string;
  autoComplete: string;
  hint?: string;
  error?: string;
};

function TextField({
  label,
  name,
  type = "text",
  autoComplete,
  hint,
  error,
}: TextFieldProps) {
  const hintId = hint ? `${name}-hint` : undefined;
  return (
    <div className="flex flex-col gap-2">
      <label htmlFor={name} className="font-medium">
        {label}
      </label>
      <input
        id={name}
        name={name}
        type={type}
        autoComplete={autoComplete}
        required
        aria-describedby={hintId}
        aria-invalid={error ? true : undefined}
        aria-errormessage={error ? `${name}-error` : undefined}
        className={INPUT_CLASS}
      />
      {hint ? (
        <p id={hintId} className="text-sm text-slate-600">
          {hint}
        </p>
      ) : null}
      <FieldError id={`${name}-error`} message={error} />
    </div>
  );
}

function FieldError({ id, message }: { id: string; message?: string }) {
  if (!message) return null;
  return (
    <p id={id} className="mt-1 text-sm font-medium text-red-700">
      {message}
    </p>
  );
}
