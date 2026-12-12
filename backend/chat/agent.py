"""
The furniture assistant: a LangGraph loop where the model calls tools until it calls `respond`.

    START -> model -> tools -> (respond called?) -> END
               ^--------- no ---------'
"""

from functools import lru_cache
from typing import Any

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import AIMessage, AnyMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.runnables import Runnable
from langchain_core.tools import ToolException
from langgraph.graph import END, START, MessagesState, StateGraph
from pydantic import ValidationError

from .models import Conversation, Message
from .tools import TOOLS, active_products

MODEL = "claude-haiku-5-5"
MAX_STEPS = 20  # a model call and its tool call are two steps

SYSTEM_PROMPT = """\
You are the shopping assistant of BoxOps, a furniture catalog. Help the user find a piece of \
furniture that suits them, and answer their questions about it.

- Only state facts about products that come from your tools. Earlier search results are not kept \
between messages, so look a product up again when you need its details.
- Sizes are in cm, weights in kg and prices in USD. Convert the user's units before searching.
- When the request is too vague to search, ask for what is missing with a form. Don't ask again \
for something the user already said.
- When you suggest products, show them with choice_product. If nothing matches, say so, then try \
fewer filters and explain what is different.
- After the user chooses a product, give its key details and ask if they are happy with it, in \
the same yes_no message. Always set goodbye on that question, and never on another one.
- Write in the user's language, in short and friendly sentences, without Markdown. Translate the \
user's words into the catalog values below when you search.
- If the request has nothing to do with furniture, say kindly what you can help with.

Values in the catalog:
{catalog}"""

REFUSAL = "Sorry, I can't help with that. I can help you find furniture, though!"


class AgentError(Exception):
    """The agent could not produce an answer."""


@lru_cache
def get_model() -> Runnable:
    model = ChatAnthropic(model=MODEL, max_tokens=4096, timeout=60)
    # One tool per turn: the model always ends with `respond`, after it has read the results
    return model.bind_tools(TOOLS, tool_choice="any", parallel_tool_calls=False)


def call_model(state: MessagesState) -> dict[str, Any]:
    return {"messages": [get_model().invoke(state["messages"])]}


def call_tools(state: MessagesState) -> dict[str, Any]:
    tools = {tool.name: tool for tool in TOOLS}
    results = []
    for call in state["messages"][-1].tool_calls:
        try:
            if call["name"] not in tools:
                raise ToolException(f"There is no tool named {call['name']}.")
            results.append(tools[call["name"]].invoke(call))
        except (ValidationError, ToolException) as error:
            # The model reads the error and corrects its call
            results.append(
                ToolMessage(str(error), tool_call_id=call["id"], name=call["name"], status="error")
            )
    return {"messages": results}


def after_model(state: MessagesState) -> str:
    return "tools" if state["messages"][-1].tool_calls else END


def after_tools(state: MessagesState) -> str:
    return END if state["messages"][-1].artifact else "model"


def build_graph():
    graph = StateGraph(MessagesState)
    graph.add_node("model", call_model)
    graph.add_node("tools", call_tools)
    graph.add_edge(START, "model")
    graph.add_conditional_edges("model", after_model, ["tools", END])
    graph.add_conditional_edges("tools", after_tools, ["model", END])
    return graph.compile()


GRAPH = build_graph()


def system_message() -> SystemMessage:
    fields = ["category", "sub_category", "room_type", "style", "color_family"]
    catalog = "\n".join(
        f"- {field}: "
        + ", ".join(
            active_products().exclude(**{field: ""}).order_by(field).values_list(field, flat=True).distinct()
        )
        for field in fields
    )
    return SystemMessage(SYSTEM_PROMPT.format(catalog=catalog))


def load_history(conversation: Conversation | None) -> list[AnyMessage]:
    """Rebuild the conversation from the database. Bot messages become `respond` calls."""
    history: list[AnyMessage] = []
    for message in conversation.messages.all() if conversation else []:
        if message.role == Message.Role.USER:
            history.append(HumanMessage(message.content["text"]))
        elif history:  # the API wants a user message first, so the greeting is skipped
            args = {"type": message.type, "text": message.content["text"]}
            if message.type == Message.Type.CHOICE_CARD:
                args["type"] = "choice_product"
                args["product_skus"] = [p["sku"] for p in message.content["products"]]
            elif message.type == Message.Type.FORM:
                args["fields"] = message.content["fields"]
            elif goodbye := message.content.get("goodbye"):
                args["goodbye"] = goodbye
            call_id = f"respond_{message.pk}"
            history += [
                AIMessage("", tool_calls=[{"name": "respond", "args": args, "id": call_id}]),
                ToolMessage("Shown to the user.", tool_call_id=call_id, name="respond"),
            ]
    return history


def run_agent(prompt: str, conversation: Conversation | None) -> tuple[str, dict[str, Any]]:
    """Return the type and content of the bot's message."""
    messages = [system_message(), *load_history(conversation), HumanMessage(prompt)]
    last = GRAPH.invoke({"messages": messages}, {"recursion_limit": MAX_STEPS})["messages"][-1]

    if isinstance(last, ToolMessage):
        return last.artifact
    stop_reason = last.response_metadata.get("stop_reason")
    if stop_reason == "refusal":
        return Message.Type.TEXT, {"text": REFUSAL}
    raise AgentError(f"The model stopped without answering ({stop_reason}).")
