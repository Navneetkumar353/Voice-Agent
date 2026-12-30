# Shramii Voice AI Agent — Booking Platform Integration

## Proposed Architecture

```mermaid
flowchart TD
    S[Shramii AI Agent Service] --> A[REST API Integration Layer]

    subgraph BP[Existing Booking Platform]
        B[Booking Platform API]
        P[(PostgreSQL<br/>Customers, visits, technicians,<br/>waiting list, responses, schedule)]
        B <-->|Read and update| P
    end

    A -->|GET appointments, availability, waitlist| B
    B -->|POST confirmation run| A
    A --> C[LangGraph Workflow]

    subgraph AG[AI Agent Workflow]
        C --> D[Calling Agent]
        D --> E{Customer response}
        E -->|Confirm or reschedule| F[Detail Agent]
        E -->|Other responses| G[Decision Agent]
        F <-->|Grounded answers| R[FAQ and Pricing RAG]
        F --> G
        G --> H{Decision}
    end

    H -->|Structured decision events| W[Decision Webhook]
    H -->|Urgent or unresolved| U[Human Handoff]
    H -->|Full slot| V[Available Alternatives]

    W -->|POST /webhooks/agent-events| B
    U --> J[Human Operator]

    D --> M[(MongoDB<br/>Transcripts, extracted JSON,<br/>decision and escalation logs)]
    F --> M
    G --> M

    C -.-> L[LangSmith Tracing]
```

## Proposed API Contracts

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/confirmation-runs` | Start appointment confirmations |
| GET | `/api/visits` | Retrieve scheduled appointments |
| GET | `/api/availability` | Retrieve available technician slots |
| GET | `/api/waiting-list` | Retrieve eligible waitlisted customers |
| POST | `/webhooks/agent-events` | Receive structured agent decisions |

## Integration and Data Ownership

The existing booking platform initiates confirmation runs and
provides appointment data through APIs. The AI service processes
customer interactions and returns decision events through webhooks.

The booking platform owns operational records in PostgreSQL
and validates scheduling changes transactionally. MongoDB stores
AI conversations, extracted JSON and decision logs.

## Failure Handling

- Authenticate API requests and verify webhook signatures.
- Use bounded retries for transient service failures.
- Deduplicate webhook events using unique event IDs.
- Validate scheduling changes atomically to prevent double bookings.
- Log failures and escalate unresolved cases to human operators.

The integration represents proposed API contracts.
The working prototype uses local databases and text simulation.