# Enterprise AI Agent Platform

Portfolio prototype for an IT service desk. A Python API answers policy questions with citations and checks device assignment through an MCP inventory tool. An independent reviewer authorizes an n8n workflow to create a simulated service-desk ticket. PostgreSQL stores tenant-scoped policies, request state, and audit events in the full-stack demo.

## Start the no-cloud demo

From this directory, with Python 3.12 or a compatible Python version:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m unittest discover -s tests -v
uvicorn app:app
```

Open [API documentation](http://127.0.0.1:8000/docs). The lightweight demo uses SQLite, extractive retrieval, a real MCP stdio session, and an in-process workflow adapter. The demo tokens below are public fixtures for loopback use. Data is synthetic.

| Persona | Demo bearer token | Access |
| --- | --- | --- |
| Alice | `alice-demo` | North policies and assigned DEVICE-100 |
| Avery | `avery-demo` | North policies and assigned DEVICE-200 |
| Rita | `reviewer-demo` | North review queue by ID and restricted North policy |
| Sam | `south_reviewer-demo` | South policies and assigned DEVICE-300 |

### Five-minute walkthrough

Use `Authorization: Bearer <token>` with each request. In Swagger, fill its Authorization header field for each operation.

1. As Alice, call `POST /ask` with `{"question":"Why is my VPN failing?"}`. Expect a citation to `VPN-01`.
2. As Alice, call `POST /requests` with `{"asset":"DEVICE-100","issue":"Laptop battery fails to hold a charge"}`. Save the returned ID. Expect `pending`. Repeat with `DEVICE-300` and expect a denial.
3. As Alice, try `POST /requests/{id}/decision/approve` and expect 403. Repeat as Rita and expect `approved`. Approval does not dispatch the workflow.
4. As Rita, call `POST /requests/{id}/dispatch?simulate_lost_reply=true`. Expect 503 after the simulated help desk has committed the ticket.
5. As Alice, call `GET /requests/{id}`. Expect `completed`, one ticket receipt, and one `ticket_created` audit event. Dispatch again as Rita to see the same receipt.

## Run PostgreSQL and n8n locally

Use a local Docker-compatible engine with Compose. Self-hosted n8n Community is used for a local demonstration. All images and package dependencies require an initial download.

```bash
python -c 'import secrets; from pathlib import Path; p=Path(".env.example"); print("".join(k+"="+secrets.token_hex(24)+"\n" for k in (s.split("=")[0] for s in p.read_text().splitlines())),end="")' > .env
docker compose up -d --build
```

Open [n8n](http://127.0.0.1:5678), create the local owner account, and import `n8n/approved-ticket.json`. Create an HTTP Header Auth credential with header name `X-Workflow-Token` and your local `WORKFLOW_TOKEN` as its value. Assign the credential to the webhook and the ticket receipt HTTP node. Publish or activate the workflow so its production webhook is reachable. Repeat the walkthrough with persona tokens from `.env` and omit `simulate_lost_reply`. An approved request remains retryable if n8n is offline. The ticket receipt is simulated and stored in PostgreSQL.

### Optional generation

- **Local generation with no cloud inference fees.** Start Ollama on the host, pull a model that fits your machine, and set `OLLAMA_MODEL` to that installed model in the host Python demo. The API calls the loopback Ollama endpoint. Choose a model whose license fits your use.
- **AWS Bedrock.** This optional path can incur AWS charges. To deliberately enable it, run the host API with `ENABLE_PAID_BEDROCK=true`, `BEDROCK_MODEL_ID`, the appropriate AWS region and authorized SDK credentials. Grant `bedrock:InvokeModel` for the selected model or inference profile. The adapter uses one Converse request per answered question with retrieved evidence, caps output at 350 tokens, and returns usage. AWS credentials are never needed for the default demo.

The model receives eligible document excerpts and can suggest answers with validated citation IDs. Citation-ID validation does not establish factual grounding. The model has no access to the approval, dispatch, or ticket-writing endpoints.

## Publish on GitHub

Create a repository, commit the extracted project contents, and push to `main`. For a GitHub Pages site, select **Settings → Pages → Deploy from a branch → main → /docs**. A public repository is the intended no-cost GitHub Pages setup. GitHub Pages serves the portfolio page and the API runs locally. Keep `.env`, local state, credentials, and customer data out of the repository.

See [FDE engagement and handover](FDE.md) for the discovery assumptions, acceptance evidence, pilot gates, and operating runbook.

## References

- [Amazon Bedrock Converse examples](https://docs.aws.amazon.com/bedrock/latest/userguide/getting-started-api-ex-python.html)
- [n8n Webhook node](https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.webhook/)
- [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk)
