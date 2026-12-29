import type { Metadata } from "next";
import { UsersView } from "@/components/UsersView";

export const metadata: Metadata = { title: "Users" };

export default function UsersPage() {
  return (
    <>
      <h1 className="text-2xl font-semibold">Users</h1>
      <p className="mt-2 max-w-prose text-slate-700">
        People who sign up on the register page wait here until you approve
        them. A disabled user is logged out on their next request.
      </p>
      <UsersView />
    </>
  );
}
