# Tri-Tender – Tender Documents Core MCP

This MCP is the **core long-form document generator** for Tri-Tender.

It takes **parsed tender data** plus **company profile data**, and then,
using the client LLM (via FastMCP `Context.sample`), generates a complete
set of **multi-document, multi-page tender responses** (HTML or Markdown).

---

## Features

- ✅ Designed for **FastMCP 2.0** and **FastMCP Cloud**
- ✅ Main tools:
  - `generate_tender_documents` – full pack of documents
  - `generate_selected_documents` – only chosen documents
  - `plan_document_structure` – planning only, no long-form content
- ✅ Uses the client LLM via `ctx.sample()` (no direct API keys needed)
- ✅ Outputs a **structured JSON bundle** of documents:
  - Perfect for Dyad / Tri-Tender templates
  - Easy to save as multiple files under `tender-output/<project_id>/`

---

## Installation (local)

```bash
pip install fastmcp
```

Then run:

```bash
fastmcp run server.py
```

You can connect with any MCP-compatible client (Claude Desktop, Cursor,
custom client, etc.) and call the tools.

---

## Tools

### 1. `generate_tender_documents`

Core engine that reads **parsed tender data** and **company profile** and
returns **full, long-form tender documents**.

Signature:

```python
generate_tender_documents(
    parsed_tender: dict,
    company_profile: dict | None = None,
    project_id: str = "tri_tender_project",
    output_format: Literal["html", "markdown"] = "html",
    ctx: Context | None = None
) -> dict
```

**Output shape**

```jsonc
{
  "project_id": "tri_tender_project",
  "overview": {
    "tender_title": "Provision of Security Services",
    "tender_reference": "BID 123/2025",
    "summary": "2–4 paragraph high-level overview of the response..."
  },
  "documents": [
    {
      "id": "exec_summary",
      "title": "Executive Summary",
      "filename": "exec_summary.html",
      "format": "html",
      "section_type": "executive_summary",
      "content": "<h1>Executive Summary</h1> ... full multi-page HTML ..."
    },
    {
      "id": "technical_proposal",
      "title": "Technical Proposal",
      "filename": "technical_proposal.html",
      "format": "html",
      "section_type": "technical_proposal",
      "content": "<h1>Technical Proposal</h1> ... full content ..."
    }
  ]
}
```

Your **Tri-Tender / Dyad app** should:

1. Read the JSON.
2. For each document in `documents`:
   - Save `content` to disk using `filename` under your chosen folder
     (e.g. `tender-output/<project_id>/<filename>`).
3. Use `section_type` to build a **TOC & preview UI**.

If the LLM ever returns invalid JSON, the MCP wraps everything into a
single `full_output` document as a fallback.

---

### 2. `plan_document_structure`

Creates a **plan/outline** of documents and sections that SHOULD be
generated – no full content. Useful for previews, or letting the user
choose which docs to generate.

**Returns**

```jsonc
{
  "recommended_documents": [
    {
      "id": "exec_summary",
      "title": "Executive Summary",
      "section_type": "executive_summary",
      "description": "High-level overview of the bid...",
      "priority": "high"
    },
    {
      "id": "technical_proposal",
      "title": "Technical Proposal",
      "section_type": "technical_proposal",
      "description": "Full technical response to the scope...",
      "priority": "high"
    }
  ]
}
```

---

### 3. `generate_selected_documents`

Generates **only a subset** of documents, based on what the user chooses
from `recommended_documents`.

Typical flow:

1. Call `plan_document_structure(parsed_tender)`.
2. Show `recommended_documents` to the user.
3. User selects which entries they want.
4. Call `generate_selected_documents` with that subset.

Signature:

```python
generate_selected_documents(
    parsed_tender: dict,
    selected_documents: list[dict],
    company_profile: dict | None = None,
    project_id: str = "tri_tender_project",
    output_format: Literal["html", "markdown"] = "html",
    ctx: Context | None = None
) -> dict
```

`selected_documents` should be a list of objects like:

```jsonc
[
  {
    "id": "technical_proposal",
    "title": "Technical Proposal",
    "section_type": "technical_proposal",
    "description": "Full technical response to the scope...",
    "priority": "high"
  }
]
```

**Return shape** is the same as `generate_tender_documents`, but only for
the selected items.

---

## Deploying on FastMCP Cloud

1. **Create a GitHub repo** and push this folder:

   ```bash
   git init
   git add .
   git commit -m "Add Tri-Tender Documents Core MCP"
   git branch -M main
   git remote add origin https://github.com/<your-username>/tender-docs-core-mcp.git
   git push -u origin main
   ```

2. Go to **fastmcp.cloud** and create a **New Project**:
   - Connect your GitHub account.
   - Select this repository.
   - **Entrypoint**: `server.py` (the `mcp` instance is the global FastMCP object).

3. Deploy.

4. In your Tri-Tender Desktop / Dyad config, add an MCP server entry
   pointing to the FastMCP Cloud URL, e.g.

   ```json
   {
     "mcpServers": {
       "tender-docs-core": {
         "url": "https://your-project-name.fastmcp.app/mcp"
       }
     }
   }
   ```

Then your Tri-Tender app can call:

- `tender-docs-core.generate_tender_documents`
- `tender-docs-core.generate_selected_documents`
- `tender-docs-core.plan_document_structure`

as the **core tender documents engine**.
