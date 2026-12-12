import type { ChatMessage } from "~/services/chatService";

type Role = ChatMessage["role"] | "error";

const styles: Record<Role, string> = {
  user: "self-end bg-blue-600 text-white",
  bot: "self-start bg-gray-100",
  error: "self-start bg-red-50 text-red-700",
};

interface MessageBoxProps {
  role: Role;
  text: string;
  pending?: boolean;
}

export default function MessageBox({ role, text, pending }: MessageBoxProps) {
  return (
    <div
      className={`max-w-[80%] rounded-lg px-4 py-2 wrap-anywhere whitespace-pre-wrap ${styles[role]} ${pending ? "opacity-60" : ""}`}
    >
      {text}
    </div>
  );
}
