import type { Metadata } from "next";
import { ChatView } from "@/components/ChatView";

export const metadata: Metadata = { title: "Chat" };

export default function ChatPage() {
  return (
    <>
      <h1 className="text-2xl font-semibold">Chat</h1>
      <p className="mt-2 max-w-prose text-slate-700">
        Ask the assistant about total sales. It only sees the data your role
        allows, and it shows which tool it used for each figure.
      </p>
      <ChatView />
    </>
  );
}
