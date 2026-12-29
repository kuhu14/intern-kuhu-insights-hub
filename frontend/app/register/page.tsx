import type { Metadata } from "next";
import Link from "next/link";
import { AuthCard } from "@/components/AuthCard";
import { RegisterForm } from "@/components/RegisterForm";

export const metadata: Metadata = { title: "Create an account" };

export default function RegisterPage() {
  return (
    <AuthCard
      title="Create an account"
      intro="An admin approves every new account and decides which sales it can see."
    >
      <RegisterForm />
      <p className="mt-6 text-center text-slate-700">
        Already have an account?{" "}
        <Link
          href="/login"
          className="font-medium text-blue-700 underline-offset-4 hover:underline"
        >
          Log in
        </Link>
      </p>
    </AuthCard>
  );
}
