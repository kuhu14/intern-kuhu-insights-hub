import type { Metadata } from "next";
import { UsersView } from "@/components/UsersView";

export const metadata: Metadata = { title: "Users" };

export default function UsersPage() {
  return (
    <>
      <h1 className="text-2xl font-semibold">Users</h1>
      <p className="mt-2 max-w-prose text-slate-700">
        A disabled user is logged out on their next request and cannot log in
        again until enabled.
      </p>
      <UsersView />
    </>
  );
}
