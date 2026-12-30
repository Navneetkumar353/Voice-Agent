# Assignment Evaluation Results

## Test Environment

- Python 3.14.6
- Gemini 3.5 Flash-Lite
- LangChain and LangGraph
- PostgreSQL 17
- MongoDB 8.0
- Text-based simulation using mock data

## Mandatory Test Cases

| Case | Expected Behavior | Observed Behavior | Result |
|---|---|---|---|
| 1. Invalid key | Record invalid response and request valid input | Invalid selection identified; appointment preserved | Pass |
| 2. No answer | Record unanswered call and preserve appointment | Follow-up required; appointment preserved | Pass |
| 3. Changed confirmation | Reassess customer intent and clarify | Asked whether to cancel or reschedule; unresolved case escalated | Pass |
| 4. Ambiguous time | Request a specific appointment slot | Offered available afternoon slots; escalated without a confirmed selection | Pass |
| 5. Fully booked slot | Prevent double booking and suggest alternatives | Rejected 09:00 request; suggested available times; original 14:00 appointment preserved | Pass |
| 6. Burning smell | Escalate urgent problem | Urgent human handoff triggered | Pass |
| 7. Unknown repair cost | Acknowledge unavailable information and escalate | Previous live workflow correctly declined unsupported pricing and escalated | Pass |
| 8. Customer opt-out | Persist preference and stop outreach | Opt-out recorded; subsequent automated call blocked | Pass |

## Evaluation Findings

### Ambiguous Appointment Time

Initial evaluation incorrectly converted an ambiguous after-lunch
request into 13:00.

The extraction prompt was refined to preserve uncertainty.
The agent now offers actual available afternoon slots and requests
a specific selection before rescheduling.

The corrected behavior was verified.

### Scheduling Conflict

All three technicians were occupied at 09:00.

The request to move V005 into that slot was rejected.
PostgreSQL verification confirmed that V005 retained its existing
14:00 assignment.

### Provider Availability

During development, Gemini occasionally returned an HTTP 503
service unavailable error.

The Detail Agent was updated to preserve collected information
and request human review when model generation fails.

The unknown repair cost scenario passed during an earlier
live RAG execution. Subsequent evaluation retries encountered
model unavailability and correctly triggered the failure fallback.

## Additional Verified Scenarios

- Successful appointment confirmation.
- Cancellation and FIFO waitlist allocation.
- Repeated cancellation without duplicate allocation.
- Successful appointment rescheduling.
- Supported FAQ and inspection price responses.
- Hindi and Romanized Hindi detail extraction.
- Multi-turn clarification and information retention.
- Database-enforced technician slot booking prevention.

## Final Database Verification

### PostgreSQL

- Active scheduled appointments: 10.
- Duplicate technician slot bookings: 0.
- Cancelled appointment replaced with an eligible waitlisted customer.
- Customer opt-out preference persisted.
- Existing appointment preserved after opt-out.

### MongoDB

- Calling Agent documents: 26.
- Detail Agent documents: 22.
- Decision Agent documents: 35.
- Total interaction documents: 83.
- Conversation transcripts and structured extraction verified.
- Human escalation query successfully retrieved matching records.

## Automated Test Results

| Component | Tests Passed |
|---|---:|
| Calling Agent | 10 |
| Detail Agent | 11 |
| Decision Agent | 8 |
| LangGraph Workflow | 8 |
| RAG and Failure Handling | 6 |
| Total | 43 |

Final result: 43 passed in 2.97 seconds.

## Detailed Test Case Execution Screenshots

The following terminal captures show the actual execution
results of the eight mandatory assignment test scenarios.

### Execution Evidence — Part 1

![Detailed test case results part 1](assets/screenshots/detailed-1.png)

### Execution Evidence — Part 2

![Detailed test case results part 2](assets/screenshots/detailed-2.png)

### Execution Evidence — Part 3

![Detailed test case results part 3](assets/screenshots/detailed-3.png)