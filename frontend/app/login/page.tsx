import type { Metadata } from "next";
import { Suspense } from "react";
import { LoginForm } from "@/components/LoginForm";

export const metadata: Metadata = { title: "Login" };

export default function LoginPage() {
  return (
    <>
      <h1 className="text-2xl font-semibold">Log in</h1>
      <p className="mt-2 text-slate-700">
        Use the username and password you were given.
      </p>
      {/* The form reads ?next= from the URL, which is only known per request. */}
      <Suspense fallback={null}>
        <LoginForm />
      </Suspense>
    </>
  );
}
