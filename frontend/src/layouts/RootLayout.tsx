import { useState } from "react";
import { Outlet, useOutletContext } from "react-router-dom";

import NavBar from "~/components/Navbar";
import type { ChatMessage, Conversation } from "~/services/chatService";

interface ChatState {
  // Saved in the backend
  conversation: Conversation | null;
  messages: ChatMessage[];

  // Only on the page
  pending: string | null; // message being sent, not confirmed by the backend yet
  error: string | null;
  busy: boolean;
}

export const emptyChat: ChatState = {
  conversation: null,
  messages: [],
  pending: null,
  error: null,
  busy: false,
};

function useChatState() {
  return useState(emptyChat);
}

export function useChat() {
  return useOutletContext<ReturnType<typeof useChatState>>();
}

export default function RootLayout() {
  const chat = useChatState();

  return (
    <div className="flex h-dvh flex-col">
      <NavBar />
      <main className="min-h-0 flex-1 p-6">
        <Outlet context={chat} />
      </main>
    </div>
  );
}
