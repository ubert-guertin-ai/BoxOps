import { BASE_URL } from "./api";
import type { Product } from "./productService";

export interface FormField {
  name: string;
  label: string;
  type: "text" | "number" | "select";
  options?: string[]; // only for "select"
  unit?: string;
  required?: boolean;
}

export type MessageContent =
  | { type: "text"; content: { text: string } }
  | { type: "choice_card"; content: { text: string; products: Product[] } }
  | { type: "form"; content: { text: string; fields: FormField[] } }
  | { type: "yes_no"; content: { text: string } };

export type ChatMessage = MessageContent & { role: "user" | "bot" };

export interface Conversation {
  uuid: string;
  title: string;
  is_finished: boolean;
  created_at: string;
  updated_at: string;
}

// Carries an explanation written by the backend, which can be shown to the user
export class ApiError extends Error {}

// Django REST errors look like {"field": ["message"]} or {"detail": "message"}
async function readError(res: Response): Promise<Error> {
  if (res.status < 500) {
    const body: unknown = await res.json().catch(() => null);
    const message = body && Object.values(body).flat()[0];
    if (typeof message === "string") return new ApiError(message);
  }
  return new Error(`Error: ${res.status}`);
}

async function request<T>(path: string, method = "GET", body?: object): Promise<T> {
  // Django needs the trailing slash
  const res = await fetch(`${BASE_URL}/${path}/`, {
    method,
    headers: body && { "Content-Type": "application/json" },
    body: body && JSON.stringify(body),
  });

  if (!res.ok) {
    throw await readError(res);
  }

  // 204 responses have no content
  return res.status === 204 ? (undefined as T) : res.json();
}

export default class ChatService {
  // Without a conversation, the backend starts a new one.
  // `messages` holds everything that was just saved, the user message included.
  // `grumpy` selects the system prompt used for this answer.
  static send(prompt: string, grumpy: boolean, conversation?: string) {
    return request<{ conversation: Conversation; messages: ChatMessage[] }>("chat", "POST", {
      prompt,
      conversation,
      grumpy,
    });
  }

  static getConversations() {
    return request<Conversation[]>("conversations");
  }

  // The new conversation already contains the bot's greeting
  static startConversation() {
    return request<Conversation & { messages: ChatMessage[] }>("conversations", "POST");
  }

  static getConversation(uuid: string) {
    return request<Conversation & { messages: ChatMessage[] }>(`conversations/${uuid}`);
  }

  static finish(uuid: string) {
    return request<Conversation>(`conversations/${uuid}`, "PATCH", { is_finished: true });
  }

  static rename(uuid: string, title: string) {
    return request<Conversation>(`conversations/${uuid}`, "PATCH", { title });
  }

  static delete(uuid: string) {
    return request<void>(`conversations/${uuid}`, "DELETE");
  }
}
