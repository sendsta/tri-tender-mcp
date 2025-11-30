# Tri-Tender – Tender Documents Core MCP (Fixed for FastMCP Cloud)

This MCP is the **core long-form document generator** for Tri-Tender.

> This version removes the `description=` argument from `FastMCP(...)`
> so it plays nicely with the FastMCP Cloud runtime.

It takes **parsed tender data** plus **company profile data**, and then,
using the client LLM (via FastMCP `Context.sample`), generates a complete
set of **multi-document, multi-page tender responses** (HTML or Markdown).

Tools:

- `generate_tender_documents` – full pack of documents
- `plan_document_structure` – planning only, no long-form content
- `generate_selected_documents` – generate only chosen documents

Entrypoint: `server.py` (global `mcp` instance is exported).
