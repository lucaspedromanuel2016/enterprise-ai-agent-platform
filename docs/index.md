---
title: Enterprise AI Agent Platform
---

# Enterprise AI Agent Platform

A Python service-desk agent prototype with permission-aware policy retrieval, MCP inventory lookup, and human-approved ticket workflows.

| Scenario | Behavior |
| --- | --- |
| Employee asks a VPN question | Retrieve policies for the employee’s tenant and return an answer with source IDs. |
| Employee requests a laptop repair | Use MCP to verify device assignment and record a pending proposal. |
| Independent reviewer approves | Authorize the fixed n8n workflow and persist an auditable ticket receipt. |
| Workflow response is lost | Inspect the stored receipt and safely retry with the same request ID. |

The default demo runs locally with synthetic data and no AWS calls. Self-hosted PostgreSQL and n8n provide the integration demo. Amazon Bedrock is an optional adapter that can incur AWS charges when enabled.

This page documents the project. Run the API locally to try the interactive OpenAPI demo.
