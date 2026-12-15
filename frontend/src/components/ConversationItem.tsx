import { useId, useRef, useState, type FormEvent, type ToggleEvent } from "react";

import type { Conversation } from "~/services/chatService";

export interface ConversationActions {
  onOpen: (uuid: string) => void;
  onRename: (uuid: string, title: string) => Promise<boolean>;
  onDelete: (uuid: string) => void;
}

interface ConversationItemProps extends ConversationActions {
  conversation: Conversation;
  active: boolean;
  disabled: boolean;
}

const smallButtonStyle = "rounded border px-2 py-1 text-xs disabled:opacity-50";
const menuButtonStyle = "block w-full rounded px-3 py-1.5 text-left hover:bg-gray-100";

export default function ConversationItem({
  conversation: { uuid, title, is_finished },
  active,
  disabled,
  onOpen,
  onRename,
  onDelete,
}: ConversationItemProps) {
  const [newTitle, setNewTitle] = useState<string | null>(null); // null when not renaming
  const dotsRef = useRef<HTMLButtonElement>(null);
  const menuRef = useRef<HTMLDivElement>(null);
  const menuId = useId();

  // Open the menu just below the dots, or above them at the bottom of the screen
  function placeMenu(e: ToggleEvent<HTMLDivElement>) {
    if (e.newState !== "open" || !dotsRef.current) return;
    const dots = dotsRef.current.getBoundingClientRect();
    const below = dots.bottom + 100 < window.innerHeight;
    const { style } = e.currentTarget;
    style.right = `${document.documentElement.clientWidth - dots.right}px`;
    style.top = below ? `${dots.bottom + 4}px` : "auto";
    style.bottom = below ? "auto" : `${window.innerHeight - dots.top + 4}px`;
  }

  async function handleRename(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const trimmed = newTitle?.trim();
    if (!trimmed || disabled) return;

    if (trimmed === title || (await onRename(uuid, trimmed))) setNewTitle(null);
  }

  const status = (
    <span className={is_finished ? "text-xs text-gray-500" : "text-xs text-blue-600"}>
      {is_finished ? "Fini" : "En cours..."}
    </span>
  );

  if (newTitle !== null) {
    return (
      <li className={`rounded-lg px-3 py-2 text-sm ${active ? "bg-gray-100" : ""}`}>
        <form onSubmit={handleRename} className="flex items-center gap-1">
          <input
            type="text"
            aria-label="Conversation name"
            autoFocus
            onFocus={(e) => e.target.select()}
            maxLength={255}
            value={newTitle}
            onChange={(e) => setNewTitle(e.target.value)}
            onKeyDown={(e) => e.key === "Escape" && setNewTitle(null)}
            className="min-w-0 flex-1 rounded border border-gray-300 bg-white px-1"
          />
          <button
            type="submit"
            disabled={disabled || !newTitle.trim()}
            className={`${smallButtonStyle} border-blue-600 bg-blue-600 text-white`}
          >
            Enregister
          </button>
          <button
            type="button"
            onClick={() => setNewTitle(null)}
            className={`${smallButtonStyle} border-gray-300 bg-white`}
          >
            Annuler
          </button>
        </form>
        {status}
      </li>
    );
  }

  return (
    <li className="group relative">
      <button
        type="button"
        disabled={disabled}
        aria-current={active}
        title={title}
        onClick={() => onOpen(uuid)}
        className="w-full rounded-lg py-2 pr-10 pl-3 text-left text-sm group-hover:bg-gray-50 aria-[current=true]:bg-gray-100"
      >
        <span className="block truncate">{title}</span>
        {status}
      </button>

      {/* Always visible on touch screens, which have no hover */}
      <button
        ref={dotsRef}
        type="button"
        disabled={disabled}
        popoverTarget={menuId}
        aria-label={`Options for ${title}`}
        className="absolute top-1/2 right-2 -translate-y-1/2 rounded px-2 py-1 leading-none text-gray-600 opacity-0 group-focus-within:opacity-100 group-hover:opacity-100 hover:bg-gray-200 group-has-popover-open:opacity-100 [@media(hover:none)]:opacity-100"
      >
        ⋯
      </button>

      <div
        ref={menuRef}
        id={menuId}
        popover="auto"
        onBeforeToggle={placeMenu}
        className="fixed inset-auto w-36 rounded-lg border border-gray-200 bg-white p-1 text-sm shadow-lg"
      >
        <button
          type="button"
          onClick={() => {
            menuRef.current?.hidePopover();
            setNewTitle(title);
          }}
          className={menuButtonStyle}
        >
          Renommer
        </button>
        <button
          type="button"
          onClick={() => {
            menuRef.current?.hidePopover();
            onDelete(uuid);
          }}
          className={`${menuButtonStyle} text-red-700`}
        >
          Supprimer
        </button>
      </div>
    </li>
  );
}
