# Forward Deployed Engineering engagement

**Stage** · Local prototype, with an integration package for staging. Customer discovery, acceptance sign-off, and production rollout are pending.

## Hear

| Item | Proposed specification |
| --- | --- |
| Customer problem | Service-desk staff repeat policy lookups and device eligibility checks. Workflow retries can create duplicate tickets when a response is lost. These are hypotheses for a synthetic customer. |
| Desired outcome | Resolve known policy questions and submit eligible device repair tickets with less manual handling, independent approval, and an auditable receipt. |
| In scope | Two synthetic tenants, role-scoped knowledge, assigned device validation, one approval workflow, retry and reconciliation. |
| Future scope | SSO, authoritative document sync, admin UI, production ticketing and inventory connectors, queue-based dispatch. |
| Source of truth | PostgreSQL for policy and workflow state in Compose. The MCP server owns seeded inventory. The request ID is the simulated help desk’s idempotency key. |
| Approvals | Service desk validates the process and targets. Security reviews identity and data boundaries. Platform operations owns staging and rollback. |
| Evidence needed | Shadow requesters and reviewers. Collect existing ticket timestamp data and duplicate counts. Agree on approval SLAs and policy owners. |

| Stakeholder | Decision or responsibility |
| --- | --- |
| Service desk manager | Sponsor, baseline, acceptance criteria |
| Requester and reviewer representatives | Validate UX, exceptions, and reverse demo |
| Inventory and knowledge owners | Authoritative sources and document permissions |
| Security lead | Identity, access, data handling, and model approval |
| Platform and ITSM owners | Integration credentials, deployment, retry semantics, support |

## Prototype

Use deterministic rules for tenant filtering, assignment checks, approval transitions, and tool arguments. Compare extractive retrieval against local and Bedrock generation on policy questions. Use the same evidence set to test whether generation improves usefulness enough to justify added latency and cost.

Triage decision for this portfolio build: retain extractive mode as the no-cloud baseline and keep generative adapters optional. The reverse demo is pending. Have a requester and an independent reviewer complete the README walkthrough without prompts, then ask them to explain how they recover the lost response. Capture time, confusion points, incorrect actions, and whether they can locate the one ticket receipt.

Cloud cost is zero for the default configuration. Local hardware and electricity are assumed available. For Bedrock estimate cost per completed answer using total input and output tokens across attempts at the selected model’s regional rates, plus allocated infrastructure cost, divided by completed tasks. Actual model selection, regional rates, and workload metrics are pending.

## Build

| Boundary | Contract |
| --- | --- |
| API → retrieval | Resolve tenant and audience from server-side persona mapping. Query only eligible policy rows and rank by keyword overlap. |
| API → model | Allow one bounded generation call with eligible excerpts. Check output schema and citation membership. Escalate on missing evidence, invalid output, or dependency errors. |
| API → MCP | Start a private stdio subprocess. Pass server-resolved identity and validated asset ID to an allowlisted inventory tool. |
| Requester → reviewer | A proposal stores immutable asset and issue fields. An independent reviewer transitions pending to approved or rejected atomically. |
| Reviewer → n8n | Dispatch sends only the request ID using a fixed authenticated webhook. Unconfirmed delivery returns an actionable retry response. |
| n8n → ticket service | The authenticated callback rechecks approval and atomically writes the receipt and audit event. Replays return the same receipt. |
| Persistence | PostgreSQL in Compose and SQLite locally. The audit trail is transactional application evidence. Production requires restricted access, external retention, and immutable auditing. |

The executable acceptance catalog is in `tests/test_platform.py`. It covers entitlement boundaries, malformed inputs, workflow transitions, denial paths, dependency failure, replay, and audit evidence. The lightweight profile drives an actual MCP child process. A mock simulates transport failure before receipt and a local fault flag simulates a lost response after commit.

## Ship

| Metric | Baseline | Proposed pilot gate | Current evidence |
| --- | --- | --- | --- |
| Median handling time | TBD from comparable service-desk tickets | 25% reduction over two weeks | Pending |
| Policy answer quality | TBD from manual review | ≥90% grounded and correct on agreed samples | Basic extractive fixtures exercised. Human review pending. |
| Unauthorized write or disclosure | TBD | Zero across agreed denied cases | Local access-control cases exercised |
| Duplicate tickets on replay | TBD | Zero across approved retry scenarios | Simulated local replay exercised |
| End-to-end latency | TBD | Report p50 and p95 per workflow before pilot approval | Pending |
| Cloud inference spend | $0 in default mode | $0 for default portfolio workflow | Paid adapter gated by explicit flag |

Before a pilot, expand the golden dataset to at least 50 reviewed cases, including ambiguous and conflicting policies, duplicate requests, production identity changes, and upstream timeouts. Run a real PostgreSQL/n8n rehearsal, review identity and network boundaries, test restore, and verify a named support and rollback owner. Obtain sponsor and security sign-off before production.

## Run

| Signal | Response and owner |
| --- | --- |
| Inventory 503 | Platform operator checks MCP process startup and timeout. Repeat proposal after service recovery. |
| Workflow 503 | Reviewer checks request status. If completed, use the stored receipt. If approved, restore n8n and retry the same ID. |
| Unexplained denial | Security or service desk checks tenant, reviewer role, and device assignment from authoritative records. |
| Incorrect or unsupported answers | Knowledge owner checks source relevance and permissions. Switch to extractive mode and run the evaluation set before reenabling generation. |
| Unexpected spend | Platform owner removes the paid-model opt-in and reviews AWS billing and usage. |
| Suspected unsafe writes | Disable n8n workflow publication or stop the API. Preserve PostgreSQL data and reconcile receipts against approved requests. |

For a reverse handover, have the platform operator demonstrate a failed dispatch, recovery with the original request ID, and a single receipt in the audit trail. For a real ITSM integration, require upstream idempotency or a reconciliation API before automatic write retries. Add alerts for unconfirmed dispatches, policy escalations, invalid model output, and approval backlog before production.
