# Shramii Voice AI Agent

An AI-powered appointment confirmation and technician scheduling
system for a home appliance repair service, developed as an
AI/ML internship assignment.

The system demonstrates how AI agents can confirm repair visits,
collect customer details, manage technician schedules, allocate
waitlisted customers, and escalate cases requiring human intervention.

All operations use mock data through a text-based customer
conversation simulation.

## Features

- Three-agent workflow using LangGraph.
- Appointment confirmation, cancellation, and rescheduling.
- Hindi, English, and Romanized Hindi information extraction.
- Validated structured output using Pydantic.
- Multi-turn targeted clarification for missing information.
- Technician availability checks and alternative slot suggestions.
- Transactional scheduling with double-booking prevention.
- FIFO waitlist allocation.
- Retrieval-augmented generation (RAG).
- Customer opt-out enforcement.
- Human handoff for urgent or unresolved cases.
- LangSmith workflow tracing.
- PostgreSQL and MongoDB persistence.

## Architecture

```mermaid
flowchart TD
    A([START]) --> B[Calling Agent]
    B --> C{Customer response}
    C -->|Confirm or reschedule| D[Detail Agent]
    C -->|Cancel, invalid, no answer or opt-out| E[Decision Agent]
    D <-->|Customer questions| R[FAQ and Pricing RAG]
    D --> E
    E -->|Escalation required| F[Human Handoff]
    E -->|Other decisions| G([END])
    F --> G
    B --> P[(PostgreSQL)]
    E --> P
    B --> M[(MongoDB)]
    D --> M
    E --> M
```

### Agent Responsibilities

| Agent | Responsibility |
|---|---|
| Calling Agent | Interpret customer responses, persist call outcomes, and enforce opt-out preferences |
| Detail Agent | Collect appliance details, clarify missing information, detect urgency, and answer grounded questions |
| Decision Agent | Manage scheduling decisions, allocate waitlisted customers, and identify human escalation cases |

LangGraph coordinates the agents using shared state and
conditional routing.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.14 | Application development |
| LangChain | Model calls, prompts, and structured output |
| LangGraph | Agent orchestration and conditional routing |
| Google Gemini 3.5 Flash-Lite | Multilingual extraction and grounded responses |
| Pydantic | Structured data validation |
| PostgreSQL 17 | Relational and transactional scheduling data |
| MongoDB 8.0 | Conversation transcripts and decision logs |
| LangSmith | Agent observability and tracing |
| Docker Compose | Local database infrastructure |
| pytest | Automated testing |

## Project Structure

```text
.
├── app.py
├── calling_agent.py
├── detail_agent.py
├── decision_agent.py
├── workflow.py
├── rag.py
├── schemas.py
├── database.py
├── schema.sql
├── seed_database.py
├── docker-compose.yml
├── pyproject.toml
├── .env.example
├── .gitignore
├── evaluation_results.md
├── integration_design.md
├── README.md
├── data/
│   ├── mock_data.json
│   ├── knowledge_base.json
│   └── training_examples.jsonl
└── tests/
    ├── test_calling_agent.py
    ├── test_detail_agent.py
    ├── test_decision_agent.py
    ├── test_workflow.py
    └── test_rag.py
```

## Setup Instructions

### Prerequisites

- Python 3.14
- Git
- Docker Desktop with Docker Compose
- Google Gemini API key
- LangSmith account for tracing

Run the following commands from the repository root using
Windows PowerShell.

### 1. Create a virtual environment

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 2. Install dependencies

```powershell
python -m pip install -e ".[dev]"
```

Project metadata, runtime dependencies, and development
dependencies are defined in `pyproject.toml`.

### 3. Configure environment variables

```powershell
Copy-Item .env.example .env
```

Open `.env` and provide your Google Gemini API key.

The configured model is:

```dotenv
GEMINI_MODEL=gemini-3.5-flash-lite
```

For LangSmith tracing, configure your own API key, regional
endpoint, workspace if required, and registered agent identifier.

Set:

```dotenv
LANGSMITH_TRACING=true
```

Tracing can be disabled for local runs by setting this value
to `false`.

### 4. Start database services

Ensure Docker Desktop is running.

```powershell
docker compose up -d
docker compose ps
```

PostgreSQL is available on port 5432 and MongoDB on port 27017.

### 5. Initialize PostgreSQL tables

```powershell
Get-Content .\schema.sql -Raw | docker compose exec -T postgres psql -U shramii_user -d shramii_db -v ON_ERROR_STOP=1
```

### 6. Initialize mock data

```powershell
python seed_database.py
```

The initial dataset contains:

| Entity | Count |
|---|---:|
| Customers | 14 |
| Scheduled appointments | 10 |
| Technicians | 3 |
| Waitlisted customers | 4 |

The dataset uses a fixed appointment date of 2026-12-30
for reproducible demonstrations and evaluation.

## Running the Application

### Successful appointment confirmation

```powershell
python app.py V008 --response 1 --reply "My TV has a black screen. I live near Dapodi Bridge and prefer 9 AM."
```

### Invalid keypad response

```powershell
python app.py V001 --response 7
```

### Unanswered call

```powershell
python app.py V002
```

### Cancellation and waitlist allocation

```powershell
python app.py V004 --response 2
```

### Appointment rescheduling with multi-turn clarification

```powershell
python app.py V005 --response 3 --reply "My TV has a black screen. I live near Dapodi Bridge." --reply "Come sometime after lunch, maybe." --reply "14:00 works for me."
```

### Urgent appliance problem

```powershell
python app.py V006 --response 1 --reply "There is a burning smell coming from my washing machine."
```

### Supported pricing question

```powershell
python app.py V008 --response 1 --reply "What is the inspection charge?" --reply "My TV has a black screen. I live near Dapodi Bridge and prefer 9 AM."
```

### Unsupported repair cost question

```powershell
python app.py V008 --response 1 --reply "How much will the repair cost?"
```

### Customer opt-out

```powershell
python app.py V001 --response "Do not call me again"
```

### Verify outreach is blocked after opt-out

```powershell
python app.py V001 --response 1
```

Appointment changes and opt-out preferences persist across
executions. Example outcomes depend on the current database state.

## Scheduling Logic

The Decision Agent applies deterministic business rules using
the current PostgreSQL schedule.

- Confirm existing appointments.
- Release explicitly cancelled slots.
- Allocate freed slots to eligible waitlisted customers using FIFO.
- Validate technician availability before rescheduling.
- Offer alternative time slots when a requested slot is full.
- Preserve existing appointments when responses are unresolved.
- Enforce customer do-not-call preferences.
- Record a reason for every decision.

Appointment changes are performed using database transactions.

## Database Design

### PostgreSQL

PostgreSQL stores structured operational data in six tables.

| Table | Purpose |
|---|---|
| customers | Customer details and opt-out preferences |
| technicians | Technician information |
| visits | Appointment details and status |
| waiting_list | Waitlisted customers and priority |
| call_responses | Raw and interpreted call responses |
| final_schedule | Current technician slot assignments |

PostgreSQL was selected because appointment scheduling requires
relational integrity, transactional consistency, and enforceable
uniqueness constraints.

The following unique constraint prevents double booking:

```sql
UNIQUE (technician_id, visit_date, time_slot)
```

### MongoDB

MongoDB stores flexible interaction documents in the
`agent_interactions` collection.

Stored information includes:

- Initial call transcripts.
- Detail Agent conversations.
- Extracted structured JSON.
- Agent decisions and reasons.
- Human escalation records.
- Interaction timestamps.

MongoDB accommodates variable conversation lengths and
different document structures across the three agents.

The `visit_id` connects MongoDB interaction documents to
their corresponding PostgreSQL appointments.

## Database Demonstration Queries

### PostgreSQL — Technician schedule

```sql
SELECT t.name AS technician,
       s.visit_id,
       c.name AS customer,
       s.time_slot,
       v.status
FROM final_schedule s
JOIN technicians t
    ON s.technician_id = t.technician_id
JOIN visits v
    ON s.visit_id = v.visit_id
JOIN customers c
    ON v.customer_id = c.customer_id
WHERE s.visit_date = '2026-12-30'
ORDER BY t.name, s.time_slot;
```

### PostgreSQL — Detect duplicate bookings

```sql
SELECT technician_id,
       visit_date,
       time_slot,
       COUNT(*)
FROM final_schedule
GROUP BY technician_id, visit_date, time_slot
HAVING COUNT(*) > 1;
```

Expected result: zero rows.

### MongoDB — Display a saved detail interaction

```javascript
db.agent_interactions.findOne({
    agent: "detail"
})
```

### MongoDB — Retrieve human escalation cases

```javascript
db.agent_interactions.find({
    agent: "decision",
    escalated: true
})
```

## Retrieval-Augmented Generation

The application uses a small, locally authored knowledge base
containing mock FAQ entries and pricing information.

The retrieval process uses keyword matching to identify relevant
documents. Gemini then generates a response using the retrieved
context.

Unsupported questions are acknowledged and routed to a human.

For example, the knowledge base contains a mock inspection
charge of INR 299. The agent must avoid inferring an exact
repair price from that inspection charge.

## Human Handoff

The system identifies and records cases requiring human review,
including:

- Burning smells and potentially hazardous appliance problems.
- Missing or ambiguous information after bounded clarification.
- Unsupported customer questions.
- Unresolved appointment availability changes.
- Customer opt-out requiring appointment review.
- External model service failures.

Human handoff is represented by an explicit LangGraph workflow
node and searchable MongoDB escalation records.

## Testing and Evaluation

Run the complete automated test suite:

```powershell
python -m pytest -v
```

### Verified Automated Test Results

| Component | Tests Passed |
|---|---:|
| Calling Agent | 10 |
| Detail Agent | 11 |
| Decision Agent | 8 |
| LangGraph Workflow | 8 |
| RAG and Failure Handling | 6 |
| Total | 43 |

Final test execution: **43 passed in 2.97 seconds.**

### Mandatory Assignment Test Cases

| Case | Result |
|---|---|
| Invalid keypad response | Pass |
| Unanswered call | Pass |
| Customer changes initial confirmation | Pass |
| Ambiguous time preference | Pass |
| Fully booked technician slot | Pass |
| Burning smell from appliance | Pass |
| Unknown repair cost | Pass |
| Customer opt-out | Pass |

The unknown repair cost scenario was verified during live
RAG integration testing. Subsequent provider availability
failures were handled through human escalation.

Detailed evaluation results are available in
[evaluation_results.md](evaluation_results.md).

### Database Verification

- 10 active appointment assignments.
- Zero duplicate technician slot bookings.
- Successful waitlist allocation.
- Verified customer opt-out enforcement.
- Verified stored conversation transcripts.
- Verified human escalation queries.

## Fine-Tuning Dataset

The repository includes 10 validated JSONL training examples
mapping Hindi and English customer replies to the application's
structured output schema.

Dataset:
[data/training_examples.jsonl](data/training_examples.jsonl).

These examples are provided for future supervised fine-tuning.
No model training was performed.

## LangSmith Traces

### Successful Trace

[View successful three-agent execution](https://aws.smith.langchain.com/public/101450b6-82d0-4371-8317-803dc3e2bc06/r/01a2c62b-c211-74d3-b482-c227883e45a0?start_time=2026-12-30T08%3A58%3A06.225197Z)

The trace demonstrates:

- Calling Agent confirmation.
- Detail Agent structured extraction using Gemini.
- Decision Agent appointment confirmation.
- Successful workflow termination.

Execution time: 10.31 seconds.

### Failed Trace

[View failed execution for nonexistent appointment V999](https://aws.smith.langchain.com/public/5c65812d-c317-4069-93f3-4680f2f2b781/r/01a2c632-876f-7618-a4de-90be2d8d771b?start_time=2026-12-30T09%3A05%3A29.967611Z)

The trace demonstrates a genuine application failure when
the Calling Agent receives a nonexistent appointment identifier.

The execution raises:

```text
ValueError: Visit V999 not found.
```

Execution time: 2.17 seconds.

## Demonstration Screenshots

### Multi-turn Customer Clarification

![Targeted clarification and afternoon slot suggestions](assets/screenshots/01-customer-clarification.png)

### Scheduling Conflict Prevention

![Fully booked technician slot handling](assets/screenshots/02-scheduling-conflict.png)

### PostgreSQL Schedule and Double-Booking Verification

![PostgreSQL schedule and uniqueness verification](assets/screenshots/03-postgresql-schedule.png)

### MongoDB Human Escalation Records

![MongoDB escalation query](assets/screenshots/04-mongodb-escalations.png)

### Successful LangSmith Trace

![Successful three-agent workflow](assets/screenshots/05-successful-trace.png)

### Failed LangSmith Trace

![Failed execution for invalid appointment](assets/screenshots/06-failed-trace.png)

## Booking Platform Integration

The proposed API and webhook integration architecture is
documented in [integration_design.md](integration_design.md).

## Limitations

- The application uses a text-based call simulation with mock data.
- Technician availability is represented using fixed hourly slots.
- Retrieval uses a small keyword-based knowledge base.
- Language model availability and latency depend on the provider.
- Human escalation is represented by persisted records for review.
- Booking platform integration is a proposed architecture.
- Production voice integration and real-time latency optimization
  are potential future enhancements.

## Stop Database Services

```powershell
docker compose stop
```

Database records are preserved in Docker volumes.