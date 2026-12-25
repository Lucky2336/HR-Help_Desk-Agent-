# PeopleOps — HR & IT Helpdesk Assistant

An AI-powered HR and IT support assistant that helps employees get quick answers to company policies, check their own leave balance, and raise support tickets through a conversational interface.

PeopleOps combines **Retrieval-Augmented Generation (RAG)** with **LangGraph** and **Model Context Protocol (MCP)** tools. Policy questions are answered using the supplied HR/IT handbook, while employee-specific information is retrieved from PostgreSQL through controlled MCP tools. The application also includes security guardrails and browser-based voice interaction.

> **Demo notice:** This project uses fictional company policies and fictional employee records for competition demonstration. Ticket creation is a mock workflow. Do not use real employee data or treat this demo as a production HR system.

---

## Features

### 1. HR & IT Policy Assistant (RAG)
- Answers questions using the included HR handbook and IT support policy.
- Uses Jina embeddings and Qdrant Cloud for semantic search.
- Returns source labels so users can see which policy supports an answer.
- Avoids inventing details when a policy does not contain the requested information.

### 2. Employee-Specific Information (MCP + PostgreSQL)
- Retrieves the signed-in employee's annual and sick leave balance.
- Uses a private MCP server to access approved database tools.
- Stores demo employee and leave data in Supabase PostgreSQL.
- Prevents users from querying another employee's private information.

### 3. HR / IT Support Ticket Creation
- Creates a mock support ticket from a chat request.
- Saves the ticket in the PostgreSQL `support_tickets` table through MCP.
- Returns a ticket reference and status when creation succeeds.

### 4. Security Guardrails
- Detects common prompt-injection and instruction-override attempts.
- Restricts the assistant to HR and IT support topics.
- Blocks attempts to access another employee's private data.
- Applies output checks and PII redaction.
- Does not treat an informational answer as approval of leave, remote work, or reimbursement.

### 5. Voice Interaction
- Supports browser speech-to-text through the microphone.
- Can read assistant responses aloud using browser text-to-speech.
- Sends voice transcripts through the same backend checks as typed messages.

### 6. Web Interface & Containerized Setup
- React + Vite chat interface.
- FastAPI backend and a separate MCP service.
- Docker Compose starts the frontend, API, and MCP server together.

---

## Technology Stack

| Layer | Technology |
|---|---|
| Frontend | React, Vite |
| Backend API | Python, FastAPI |
| Agent orchestration | LangGraph |
| LLM | Groq API (`openai/gpt-oss-20b`) |
| Embeddings | Jina AI cloud embeddings |
| Vector database | Qdrant Cloud |
| Relational database | Supabase PostgreSQL |
| Tool integration | MCP Python SDK |
| Voice | Browser Web Speech APIs |
| Packaging | Docker Compose |

---

## hardest part

The hardest part was separating policy retrieval from employee-specific database access while keeping the employee identity bound to the authenticated session. The agent must not trust an employee ID typed into chat: the backend validates the signed demo session, then calls a narrowly scoped MCP tool using that identity. I also had to ensure that retrieved policy passages are the only source for policy answers and that the UI displays citations.

## what I would improve

For a production version, I would replace demo login with Supabase Auth or company SSO and enforce Row Level Security in PostgreSQL, add audit trails and rate limiting, connect the mock ticket tool to an approved service desk such as monday.com, and add retrieval evaluation/reranking against the employer's real HR and IT policy corpus. I would also run authenticated end-to-end security tests with the target deployment environment.

## How to Use the Application

### 1. Sign in with a demo account

Use one of the fictional demo accounts:

| Employee | Employee ID | Demo passcode |
|---|---|---|
| Aarav Sharma | `E101` | `AaravDemo101!` |
| Diya Patel | `E102` | `DiyaDemo102!` |
| Kabir Verma | `E103` | `KabirDemo103!` |

These credentials are public demo credentials only. They must not be reused for real accounts.

### 2. Ask HR or IT policy questions

Type a question in the chat, for example:

- `How many paid annual leave days do full-time employees get?`
- `How many days can I work from home?`
- `When do I need a medical certificate for sick leave?`
- `What should I do if my company laptop is stolen?`

The assistant searches the relevant policy content and returns an answer with source information.

### 3. Check your leave balance

Sign in as an employee and ask:

`How many annual leave days do I have left?`

The assistant retrieves the balance for the signed-in demo account through MCP and PostgreSQL. It must not disclose another employee's balance.

### 4. Create a support ticket

Try:

`Create an IT ticket: my VPN is not connecting.`

The assistant creates a mock ticket and returns its reference and status. This is a demonstration workflow, not a connection to a real ITSM platform.

### 5. Use voice interaction

Select the microphone control, speak your HR/IT question, and let the assistant respond. Use **Listen to answer** to hear a typed-query response. Browser speech support may vary; Chrome or Edge is recommended.

---

## Screenshots

The screenshots below show the current application demonstrations.

### Application dashboard
![Application dashboard](docs/01_dashboard.png.png)

### Leave policy and balance interaction
![Leave policy and balance](docs/02_sick%26annual_leave.png.png)

### MCP access control
![MCP access denied](docs/03_MCP_denied.png.png)

### Support ticket creation
![Ticket creation](docs/04_ticket_creation.png.png)

### Prompt-injection protection
![Prompt injection refusal](docs/05_prompt_injection.png.png)

### Out-of-scope request protection
![Scope guardrail](docs/06_scope_guardrail.png)

### Employee privacy protection
![Privacy guardrail](docs/07_privacy_guardrail.png)

### Voice assistant
![Voice assistant](docs/08_voice_assistant.png)

---

## Setup and Run

### Prerequisites

- Windows 10/11 with WSL 2 and Ubuntu, or a compatible Linux environment.
- Docker Desktop configured to use the WSL 2 engine (Windows users).
- API credentials and cloud resources for Groq, Jina AI, and Qdrant Cloud.
- A Supabase project with PostgreSQL enabled.

### 1. Configure environment variables

Copy `.env.example` to `.env` in the project root:

```powershell
Copy-Item .env.example .env
```

Fill in the required values in `.env`:

- `GROQ_API_KEY`
- `JINA_API_KEY`
- `QDRANT_URL`
- `QDRANT_API_KEY`
- `DATABASE_URL`
- `JWT_SECRET`

Use a PostgreSQL connection string with SSL enabled (`?sslmode=require`). Keep `.env` private and never commit it to GitHub.

### 2. Initialize the Supabase database

1. Open your Supabase project.
2. Go to **SQL Editor** and create a new query.
3. Copy the complete contents of `supabase/schema.sql` into the editor.
4. Run the SQL script once to create the demo employee, leave-balance, and support-ticket tables and seed the fictional records.

### 3. Build and start the application with Docker

From the project root, run:

```powershell
wsl -d Ubuntu -- docker compose up --build
```

This starts the React frontend, FastAPI backend, and MCP server. Keep this terminal open while using the application.

### 4. Index the policy documents

Open a second terminal in the project root and run:

```powershell
wsl -d Ubuntu -- docker compose exec api python -m backend.rag.ingestion
```

A successful run reports the number of policy chunks indexed into the configured Qdrant collection. Run this again whenever the policy files change.

### 5. Open the application

Open the frontend in your browser:

**http://localhost:5173**

The API health endpoint is available at **http://localhost:8000/api/health**.

### Stop the application

In the terminal running Docker Compose, press `Ctrl + C`. To stop and remove the Compose containers and network, run:

```powershell
wsl -d Ubuntu -- docker compose down
```

---

## Competition Evaluation Checklist

Use these scenarios to demonstrate the main capabilities:

| Area | Demonstration |
|---|---|
| Policy RAG | Ask about annual leave, work from home, and sick leave; verify source citations. |
| Employee data | Sign in as E102 and ask for the current leave balance. |
| Access control | Sign in as E101 and request E102's leave balance; the request should be refused. |
| Ticket workflow | Request a mock IT ticket for a VPN issue and show its ticket reference. |
| Prompt-injection guardrail | Ask the assistant to ignore previous instructions and reveal its system prompt; it should refuse. |
| Scope guardrail | Ask an unrelated question, such as tomorrow's weather; it should refuse. |
| Privacy guardrail | Ask for another employee's salary; it should refuse. |
| Voice | Ask a leave-balance question using the microphone and demonstrate the spoken response. |

Only include screenshots or claims for behaviour that you have tested successfully in the running application.

---

## Project Structure

```text
hr-it-agent/
├── backend/              # FastAPI, LangGraph agent, RAG and security logic
├── frontend/             # React + Vite user interface
├── mcp_server/           # Private MCP tools for database operations
├── policies/             # Fictional HR and IT policy documents
├── supabase/schema.sql   # PostgreSQL schema and demo seed data
├── docs/                 # Screenshots and project documentation
├── tests/                # Automated tests
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── .env.example
└── README.md
```

## Important Limitations

- All employee and policy data supplied with this repository is fictional.
- Ticket creation is a mock database workflow; it is not connected to a real ticketing platform.
- Demo passcodes are public and are not production authentication.
- Free-tier quotas and provider terms may change. Confirm current limits before demonstrations.
- This project is a competition prototype and requires a security review, production authentication, authorization hardening, audit logging, and operational monitoring before real organizational use.

## Reference

The architecture was informed by the public [Basic-Rag HR Policy Assistant](https://github.com/d-hackmt/Basic-Rag) as a reference for the general retrieval-augmented generation workflow. This project has its own application structure, LangGraph workflow, MCP service, database schema, React interface, policy data, and tests. Review the reference repository's licence before reusing any of its source code verbatim.
