import type { Metadata } from "next";
import { ChatView } from "@/components/ChatView";

export const metadata: Metadata = { title: "Chat" };

export default function ChatPage() {
  return (
    <>
      <h1 className="text-2xl font-semibold">Ask your data</h1>
      <ChatView />
    </>
  );
}
