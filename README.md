<p align="center">
  <img src="./Boxops.png" alt="BoxOps logo" width="400">
</p>

# BoxOps

A furniture catalog with an AI shopping assistant. Users describe what they need in a chat, and an agent powered by Claude searches the catalog, suggests products and guides them to a choice.

> **Status:** under active development. It runs locally and is not ready for production (see [Known limitations](#known-limitations)).

## Features

- **AI shopping assistant**: searches the catalog by category, room, style, color, material, price, dimensions, weight, seating capacity and stock.
- **Interactive answers**: the assistant can reply with plain text, product cards, a short form or Yes/No buttons.
- **Saved conversations**: reopen, rename or delete past conversations. A conversation closes once the user confirms their choice.
- **Grumpy mode** (*Mode bourru*): swaps the friendly assistant for a foul-mouthed Québécois salesman who insults you while he helps. It only speaks Québec French, and contains strong language.
- **Product table**: a read-only page listing every product with all its specifications.
- **Generated product images**: the backend draws each product as an SVG from its type, dimensions, colors and materials. No image files are stored.
- **REST API**: full CRUD on products, plus the chat and conversation endpoints.
- **Fake data generator**: fills the catalog with realistic furniture.

## Tech stack

| Layer | Technologies |
|---|---|
| Backend | Python, Django, Django REST Framework |
| AI agent | LangGraph, LangChain, Pydantic, Claude Haiku 5.5 |
| Database | SQLite |
| Frontend | React, TypeScript, React Router, Vite, Tailwind CSS |

## Getting started

### Prerequisites

- Python 3.13
- Node.js 24
- An [Anthropic API key](https://platform.claude.com/), needed only for the chat

### 1. Clone the repository

```bash
git clone https://github.com/ubert-guertin-ai/BoxOps.git
cd BoxOps
```

### 2. Start the backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # fish: source .venv/bin/activate.fish
pip install -r requirements.txt
cp .env.example .env.local
```

Set your key in `backend/.env.local`:

```text
ANTHROPIC_API_KEY=your_key_here
```

Then create the database, add products and start the server:

```bash
python manage.py makemigrations product chat
python manage.py migrate
python manage.py seed_products --count 1000
python manage.py runserver
```

Migrations are not committed, so the app names in `makemigrations product chat` are required on a fresh clone. Each run of `seed_products` adds new products without replacing the existing ones.

### 3. Start the frontend

In a second terminal, from the root of the repository:

```bash
cd frontend
npm ci
npm run dev
```

### 4. Open the app

| Service | URL |
|---|---|
| App | http://localhost:5173 |
| API | http://localhost:8000/api/ |
| Django admin | http://localhost:8000/admin/ (create a user with `python manage.py createsuperuser`) |

The frontend calls `http://localhost:8000/api` by default. Set `VITE_API_URL` to use another address. The backend only accepts browser requests from `http://localhost:5173`; change `CORS_ALLOWED_ORIGINS` in `backend/boxops/settings.py` if the frontend runs elsewhere.

## How the assistant works

The assistant is a [LangGraph](https://langchain-ai.github.io/langgraph/) loop. The model calls tools until it calls `respond`, which ends its turn:

```text
START ──► model ──► tools ──► respond succeeded? ──yes──► END
            ▲                         │
            └───────────no────────────┘
```

| Tool | Purpose |
|---|---|
| `search_product` | Filters the catalog and returns the number of matches with the 10 cheapest |
| `get_product_details` | Returns everything known about one product, from its SKU |
| `respond` | Sends the answer as `text`, `yes_no`, `choice_product` or `form` |

- **No generated SQL.** The model fills in filters, which the code turns into Django queries. It only sees active products.
- **Validated calls.** Pydantic checks every tool call. Errors, such as an unknown SKU, go back to the model so that it can correct itself.
- **Bounded loop.** A turn is limited to 20 graph steps, or about 10 model calls.
- **All or nothing.** If the agent fails, the API returns a `503` and the message is not saved.

The model, the system prompts and the step limit are in `backend/chat/agent.py`.

## API

| Method | Route | Description |
|---|---|---|
| `GET` `POST` | `/api/products/` | List or create products |
| `GET` `PUT` `PATCH` `DELETE` | `/api/products/<uuid>/` | Read, update or delete a product |
| `GET` | `/api/products/<uuid>/image/` | Get the SVG image of a product |
| `POST` | `/api/chat/` | Send a message and get the answer |
| `GET` `POST` | `/api/conversations/` | List conversations or start one |
| `GET` `PATCH` `DELETE` | `/api/conversations/<uuid>/` | Read, update (title, finished) or delete a conversation |

Example:

```bash
curl -X POST http://localhost:8000/api/chat/ \
  -H "Content-Type: application/json" \
  -d '{"prompt": "I need a sofa under $500", "conversation": null, "grumpy": false}'
```

The response contains the conversation and its new messages. Send the conversation's `uuid` as `conversation` to continue it.

## Project structure

```text
BoxOps/
├── backend/
│   ├── boxops/               Django settings and routes
│   ├── product/              Catalog: model, API, SVG images, seed command
│   ├── chat/                 Conversations and AI agent
│   │   ├── agent.py          System prompts, LangGraph loop, history
│   │   ├── tools.py          Tools the model can call
│   │   └── services.py       Handles a message from prompt to saved answer
│   └── documentation.html    Detailed backend guide (in French)
└── frontend/
    └── src/
        ├── pages/            Products, Chat, About
        ├── components/       Chat boxes, product cards, navigation
        ├── layouts/          Shared layout and chat state
        └── services/         API calls
```

## Known limitations

- **No authentication.** Anyone who can reach the API can edit products, read every conversation and use your API key.
- **Development settings.** `DEBUG` is on, the Django secret key is in the source code and the server is `runserver`.
- **Docker is not usable yet.** The backend image does not create the app's tables on a fresh clone, the frontend image expects a `build/` folder and a `start` script that do not exist, and there is no Compose file.
- **No pagination.** `GET /api/products/` returns the whole catalog at once.
- **Mixed currencies.** Products are priced in USD, but the grumpy mode prompt says CAD.
- **No automated tests.**
