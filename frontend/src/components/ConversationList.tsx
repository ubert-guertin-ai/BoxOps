import ConversationItem, { type ConversationActions } from "~/components/ConversationItem";
import type { Conversation } from "~/services/chatService";

interface ConversationListProps extends ConversationActions {
  conversations: Conversation[];
  activeUuid?: string;
  disabled: boolean;
}

export default function ConversationList({
  conversations,
  activeUuid,
  disabled,
  ...actions
}: ConversationListProps) {
  return (
    <aside className="flex max-h-40 min-h-0 flex-col gap-2 border-gray-200 max-lg:border-t max-lg:pt-4 lg:max-h-none lg:border-l lg:pl-4">
      <h2 className="font-bold">Historique</h2>

      {conversations.length === 0 && (
        <p className="text-sm text-gray-500">Aucune conversation pour le moment</p>
      )}

      <ul className="flex min-h-0 flex-col gap-1 overflow-y-auto">
        {conversations.map((conversation) => (
          <ConversationItem
            key={conversation.uuid}
            conversation={conversation}
            active={conversation.uuid === activeUuid}
            disabled={disabled}
            {...actions}
          />
        ))}
      </ul>
    </aside>
  );
}
