import { useEffect, useRef, useState, type FormEvent } from "react";

import ConversationList from "~/components/ConversationList";
import FormBox from "~/components/FormBox";
import GrumpySwitch from "~/components/GrumpySwitch";
import MessageBox from "~/components/MessageBox";
import ProductBox from "~/components/ProductBox";
import TypingBox from "~/components/TypingBox";
import YesNoBox from "~/components/YesNoBox";
import { emptyChat, useChat } from "~/layouts/RootLayout";
import ChatService, { ApiError, type Conversation } from "~/services/chatService";

const GRUMPY_KEY = "grumpy";

export default function ChatPage() {
  const [{ conversation, messages, pending, error, busy }, setChat] = useChat();
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [prompt, setPrompt] = useState("");
  const [grumpy, setGrumpy] = useState(() => localStorage.getItem(GRUMPY_KEY) === "true");
  const listRef = useRef<HTMLUListElement>(null);
  const startedRef = useRef(false); // React runs effects twice in development
  const finished = conversation?.is_finished ?? false;
  // A box can be used until the user has answered
  const lastUserIndex = messages.map((m) => m.role).lastIndexOf("user");
  const answered = lastUserIndex >= 0;

  useEffect(() => {
    listRef.current?.scrollTo(0, listRef.current.scrollHeight);
  }, [messages, pending, error]);

  // Reload the history when a conversation starts, changes or ends
  useEffect(() => {
    let outdated = false;
    ChatService.getConversations()
      .then((list) => !outdated && setConversations(list))
      .catch(console.error);
    return () => {
      outdated = true;
    };
  }, [conversation]);

  useEffect(() => {
    if (conversation || busy || startedRef.current) return;
    startedRef.current = true;
    run(startConversation, "Could not start a conversation.");
  }, []);

  // Block the chat while waiting for the backend. Returns false if it failed.
  async function run(action: () => Promise<void>, fallbackError: string) {
    setChat((chat) => ({ ...chat, busy: true, error: null }));
    try {
      await action();
      return true;
    } catch (e) {
      const error = e instanceof ApiError ? e.message : fallbackError;
      setChat((chat) => ({ ...chat, error }));
      return false;
    } finally {
      setChat((chat) => ({ ...chat, busy: false }));
    }
  }

  async function startConversation() {
    const { messages, ...conversation } = await ChatService.startConversation();
    setChat((chat) => ({ ...chat, conversation, messages }));
  }

  async function loadConversation(uuid: string) {
    const { messages, ...conversation } = await ChatService.getConversation(uuid);
    setChat((chat) => ({ ...chat, conversation, messages }));
  }

  function send(text: string) {
    return run(async () => {
      setChat((chat) => ({ ...chat, pending: text }));
      try {
        const reply = await ChatService.send(text, grumpy, conversation?.uuid);
        setChat((chat) => ({
          ...chat,
          conversation: reply.conversation,
          messages: [...chat.messages, ...reply.messages],
        }));
      } catch (e) {
        // Show what is really saved, in case only the response was lost
        if (conversation) await loadConversation(conversation.uuid).catch(console.error);
        throw e;
      } finally {
        setChat((chat) => ({ ...chat, pending: null }));
      }
    }, "No response. Please try again.");
  }

  async function handleSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const text = prompt.trim();
    if (!text || busy || finished) return;

    // Keep the text in the input if it could not be sent
    if (await send(text)) setPrompt("");
  }

  function changeGrumpy(value: boolean) {
    localStorage.setItem(GRUMPY_KEY, String(value));
    setGrumpy(value);
  }

  function openConversation(uuid: string) {
    run(async () => {
      await loadConversation(uuid);
      setPrompt("");
    }, "Could not open this conversation.");
  }

  function renameConversation(uuid: string, title: string) {
    return run(async () => {
      const renamed = await ChatService.rename(uuid, title);
      setConversations((list) => list.map((c) => (c.uuid === uuid ? renamed : c)));
      if (uuid === conversation?.uuid) setChat((chat) => ({ ...chat, conversation: renamed }));
    }, "Could not rename this conversation.");
  }

  function deleteConversation(uuid: string) {
    run(async () => {
      await ChatService.delete(uuid);
      setConversations((list) => list.filter((c) => c.uuid !== uuid));
      if (uuid !== conversation?.uuid) return;

      setChat({ ...emptyChat, busy: true });
      setPrompt("");
      await startConversation();
    }, "Could not delete this conversation.");
  }

  // Finish the current conversation and start a new one
  function startNewSearch() {
    run(async () => {
      if (conversation && !finished && answered) await ChatService.finish(conversation.uuid);
      setChat({ ...emptyChat, busy: true });
      setPrompt("");
      await startConversation();
    }, "Could not start a new conversation.");
  }

  return (
    <div className="grid h-full grid-cols-1 grid-rows-[minmax(0,1fr)_auto] gap-6 lg:grid-cols-[minmax(0,1fr)_16rem] lg:grid-rows-1 xl:grid-cols-[minmax(0,1fr)_minmax(42rem,50%)_minmax(0,1fr)]">
      <div className="flex min-h-0 flex-col gap-4 xl:col-start-2">
        <div className="flex items-center justify-between">
          <h1 className="text-xl font-bold">Chatbot</h1>
          {answered && (
            <button
              type="button"
              disabled={busy}
              onClick={startNewSearch}
              className="rounded-lg border border-gray-300 px-3 py-1 text-sm text-gray-600 hover:bg-gray-50 disabled:opacity-50"
            >
              Nouvelle conversation
            </button>
          )}
        </div>

        <ul
          ref={listRef}
          aria-live="polite"
          className="flex min-h-0 flex-1 flex-col gap-4 overflow-y-auto"
        >
          {messages.map((message, index) => (
            <li key={`${conversation?.uuid}-${index}`} className="flex flex-col gap-2">
              {message.content.text && (
                <MessageBox role={message.role} text={message.content.text} />
              )}

              {message.type === "choice_card" && (
                <ProductBox
                  products={message.content.products}
                  disabled={busy || finished || index < lastUserIndex}
                  onSelect={(p) => send(`I choose: ${p.name} (${p.sku})`)}
                  onReject={send}
                />
              )}

              {message.type === "form" && (
                <FormBox
                  fields={message.content.fields}
                  disabled={busy || finished || index < lastUserIndex}
                  onSubmit={send}
                />
              )}

              {message.type === "yes_no" && (
                <YesNoBox disabled={busy || finished || index < lastUserIndex} onAnswer={send} />
              )}
            </li>
          ))}

          {pending && (
            <>
              <li className="flex flex-col">
                <MessageBox role="user" text={pending} pending />
              </li>
              <li className="flex flex-col">
                <TypingBox />
              </li>
            </>
          )}
          {error && (
            <li className="flex flex-col">
              <MessageBox role="error" text={error} />
            </li>
          )}
        </ul>

        <form onSubmit={handleSubmit} className="flex flex-wrap gap-2">
          <GrumpySwitch checked={grumpy} disabled={busy || finished} onChange={changeGrumpy} />
          <input
            type="text"
            name="prompt"
            aria-label="Your message"
            placeholder={finished ? "This conversation is finished" : "Your message"}
            disabled={finished}
            readOnly={busy}
            autoComplete="off"
            maxLength={4000}
            value={prompt}
            onChange={(e) => setPrompt(e.target.value)}
            className="min-w-48 flex-1 rounded-lg border border-gray-300 px-4 py-2 disabled:bg-gray-100"
          />
          <button
            type="submit"
            disabled={busy || finished || !prompt.trim()}
            className="rounded-lg bg-blue-600 px-4 py-2 text-white hover:bg-blue-700 disabled:opacity-50"
          >
            {busy ? "Wait…" : "Send"}
          </button>
        </form>
      </div>

      <ConversationList
        conversations={conversations}
        activeUuid={conversation?.uuid}
        disabled={busy}
        onOpen={openConversation}
        onRename={renameConversation}
        onDelete={deleteConversation}
      />
    </div>
  );
}
