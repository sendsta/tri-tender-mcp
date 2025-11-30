import json
from typing import Any, Dict, List, Optional, Literal

from fastmcp import FastMCP, Context

# -------------------------------------------------------------------
# MCP SERVER DEFINITION
# -------------------------------------------------------------------

mcp = FastMCP(
    name="TriTenderDocumentsCore",
    description=(
        "Core Tender Documents MCP for Tri-Tender. "
        "Consumes parsed tender & company data and generates long-form, "
        "multi-document tender responses (HTML/Markdown)."
    ),
)

# -------------------------------------------------------------------
# HELPER: SYSTEM INSTRUCTIONS FOR THE LLM
# -------------------------------------------------------------------


def _build_system_instructions() -> str:
    """
    System-level instructions for the Tender Documents Core.

    This prompt is used INSIDE the MCP, via ctx.sample(), so that the
    client LLM writes all the long-form tender content following a
    consistent style and structure.
    """
    return """
You are **Tri-Tender: Tender Documents Core Agent**.

Your role:
- Take parsed tender data and company information.
- Build a COMPLETE set of tender response documents.
- Each required document MUST be long-form, detailed and multi-page
  (assume printing to PDF; use headings, sections, tables, etc.).
- Always structure content so it can be saved as HTML or Markdown and
  then converted to PDF by the Tri-Tender app.

You are **not** summarising; you are **drafting full proposal documents**.

When generating documents, you must:
1. Follow the tender requirements and evaluation criteria strictly.
2. Map each requirement to a clear section or document.
3. Explicitly address:
   - Scope of Work / Terms of Reference
   - Technical approach / methodology
   - Project implementation plan and timelines
   - Staffing plan and organogram (described in text)
   - Risk management and mitigation
   - Quality assurance
   - Compliance with legislation, policies and standards
   - Past experience and references
   - Pricing narrative (NOT numeric sheet calculations – focus on
     explaining approach, assumptions, and value)
4. Adopt the **company’s brand voice and profile** 
   (professional, clear, compliant; adapt tone based on company_profile).

Formatting rules:
- Use clear headings: H1, H2, H3 etc. (e.g. <h1>, <h2> if HTML).
- Use bullet lists, numbered lists and tables where appropriate.
- Assume documents will be multi-page when exported to PDF.
- Avoid placeholder nonsense text. Never write "lorem ipsum".
- Never invent fake legal commitments that could be binding; use
  standard professional tender language (e.g. “The bidder proposes…”).

OUTPUT FORMAT (VERY IMPORTANT):
You MUST return a single JSON object with this EXACT structure:

{
  "project_id": "<project_id>",
  "overview": {
    "tender_title": "<short title>",
    "tender_reference": "<bid / tender number if available>",
    "summary": "<2–4 paragraph overview of the response>"
  },
  "documents": [
    {
      "id": "<machine-readable-id>",
      "title": "<Human readable title>",
      "filename": "<safe_file_name>.html",
      "format": "html" | "markdown",
      "section_type": "<e.g. technical_proposal | company_profile | methodology | project_plan | risk_management | compliance | annexure>",
      "content": "<FULL long-form document content in the chosen format>"
    }
  ]
}

- `content` must contain the **entire document** (multi-section, multi-page).
- Include as many documents as required by the tender:
  - At minimum: executive summary, technical proposal, methodology,
    implementation plan, risk management, compliance narrative,
    company profile, value proposition/past experience.
- Ensure `filename` is unique per document within the project.
- Only output valid JSON – no backticks, no commentary, no markdown
  fences around the JSON.
""".strip()


# -------------------------------------------------------------------
# MAIN TOOL: GENERATE ALL TENDER DOCUMENTS
# -------------------------------------------------------------------


@mcp.tool
async def generate_tender_documents(
    parsed_tender: Dict[str, Any],
    company_profile: Optional[Dict[str, Any]] = None,
    project_id: str = "tri_tender_project",
    output_format: Literal["html", "markdown"] = "html",
    ctx: Context | None = None,
) -> Dict[str, Any]:
    """
    Generate long-form tender response documents from parsed tender data.

    This is the CORE DOCUMENTS ENGINE for Tri-Tender.

    ARGS
    ----
    parsed_tender:
        A structured dict representing the tender after parsing by
        upstream MCPs (e.g. Tender-Document Handler). At minimum, it
        SHOULD contain keys like:

        {
          "tender_title": str | None,
          "tender_reference": str | None,
          "requirements": [
             {
               "id": str,
               "name": str,
               "description": str,
               "category": str | None,   # e.g. "technical", "admin", "scope"
               "weight": float | None,   # evaluation weight if available
               "document_type": str | None  # e.g. "technical_proposal",
                                           # "company_profile",
                                           # "methodology",
                                           # "project_plan",
                                           # "risk_management",
                                           # "compliance"
             },
             ...
          ],
          "evaluation_criteria": [
             {
               "criterion": str,
               "weight": float | None,
               "description": str | None
             },
             ...
          ],
          "special_conditions": str | None,
          "scope_of_work": str | None,
          "legislation": str | None
        }

        The MCP is robust – it will still generate output even if some
        keys are missing, but you’ll get best results if the structure
        is populated.

    company_profile:
        Optional structured company data, for example:

        {
          "company_name": str,
          "registration_number": str | None,
          "tax_status": str | None,
          "experience_summary": str | None,
          "services": [str, ...],
          "key_staff": [
             {
               "name": str,
               "role": str,
               "experience": str | None,
             },
             ...
          ],
          "past_projects": [
             {
               "project_name": str,
               "client": str,
               "value": str | None,
               "description": str | None,
               "outcome": str | None
             },
             ...
          ],
          "brand_voice": str | None  # e.g. "formal and technical"
        }

    project_id:
        An ID used to group all generated documents. Tri-Tender/Dyad
        should use this to decide where to store outputs.

    output_format:
        "html" or "markdown".
        - Use "html" if you want ready-to-render HTML pages.
        - Use "markdown" if your app converts Markdown to PDF/HTML.

    ctx:
        FastMCP Context object. Provides LLM sampling and logging.

    RETURNS
    -------
    A dict with the following structure:

    {
      "project_id": str,
      "overview": {
        "tender_title": str | None,
        "tender_reference": str | None,
        "summary": str
      },
      "documents": [
        {
          "id": str,
          "title": str,
          "filename": str,
          "format": "html" | "markdown",
          "section_type": str,
          "content": str
        },
        ...
      ]
    }

    The Tri-Tender client should:
    - Save each `content` value as a file using `filename`
    - Use `section_type` to populate the preview/TOC
    """
    if ctx is None:
        # This should never happen when called via MCP, but just in case.
        raise ValueError("Context (ctx) is required for LLM-powered generation.")

    await ctx.info("Tri-Tender Documents Core: starting FULL document generation...")

    system_instructions = _build_system_instructions()

    payload = {
        "project_id": project_id,
        "output_format": output_format,
        "parsed_tender": parsed_tender,
        "company_profile": company_profile,
    }

    prompt = (
        system_instructions
        + "\n\n"
        + "Here is the TENDER INPUT DATA (as JSON):\n"
        + json.dumps(payload, ensure_ascii=False, indent=2)
        + "\n\nRemember: respond ONLY with a single JSON object in the required shape."
    )

    sampled = await ctx.sample(prompt)
    raw_text = sampled.text

    try:
        result = json.loads(raw_text)
    except json.JSONDecodeError:
        await ctx.error(
            "Tri-Tender Documents Core: LLM did not return valid JSON. "
            "Wrapping raw output in a fallback structure."
        )

        filename = f"{project_id}_tender_response.{ 'html' if output_format == 'html' else 'md' }"

        result = {
            "project_id": project_id,
            "overview": {
                "tender_title": parsed_tender.get("tender_title"),
                "tender_reference": parsed_tender.get("tender_reference"),
                "summary": "Fallback: full tender response returned as a single document.",
            },
            "documents": [
                {
                    "id": "full_output",
                    "title": "Full Tender Response",
                    "filename": filename,
                    "format": output_format,
                    "section_type": "full_response",
                    "content": raw_text,
                }
            ],
        }

    if "project_id" not in result:
        result["project_id"] = project_id

    if "documents" not in result or not isinstance(result["documents"], list):
        filename = f"{project_id}_tender_response.{ 'html' if output_format == 'html' else 'md' }"
        result["documents"] = [
            {
                "id": "full_output",
                "title": "Full Tender Response",
                "filename": filename,
                "format": output_format,
                "section_type": "full_response",
                "content": raw_text,
            }
        ]

    await ctx.info(
        f"Tri-Tender Documents Core: generated {len(result['documents'])} document(s)."
    )

    return result


# -------------------------------------------------------------------
# OPTIONAL HELPER TOOL: PLAN DOCUMENT STRUCTURE ONLY
# -------------------------------------------------------------------


@mcp.tool
async def plan_document_structure(
    parsed_tender: Dict[str, Any],
    ctx: Context | None = None,
) -> Dict[str, Any]:
    """
    Create a high-level plan of all documents/sections that SHOULD be generated.

    This tool does NOT write the full long-form content – it only returns
    a structured list of recommended documents and sections based on
    the parsed tender requirements & evaluation criteria.

    Useful for:
    - Previews in the Tri-Tender UI
    - Letting the user choose which documents to generate
    """
    if ctx is None:
        raise ValueError("Context (ctx) is required for LLM-powered planning.")

    await ctx.info("Tri-Tender Documents Core: planning document structure...")

    plan_prompt = f"""
You are Tri-Tender Documents Core planning agent.

Based on the following parsed tender JSON, design an ideal structure of
documents to be generated (WITHOUT writing full content):

{json.dumps(parsed_tender, ensure_ascii=False, indent=2)}

Return ONLY a JSON object with:

{{
  "recommended_documents": [
    {{
      "id": "<machine_id>",
      "title": "<Human title>",
      "section_type": "<e.g. technical_proposal, methodology, project_plan, risk_management, compliance, annexures>",
      "description": "<what this document will cover>",
      "priority": "high" | "medium" | "low"
    }}
  ]
}}

No commentary, no markdown – JSON only.
""".strip()

    sampled = await ctx.sample(plan_prompt)
    raw_text = sampled.text

    try:
        result = json.loads(raw_text)
    except json.JSONDecodeError:
        await ctx.error(
            "Tri-Tender Documents Core: planning LLM returned invalid JSON. "
            "Wrapping raw plan output as a single generic document entry."
        )
        result = {
            "recommended_documents": [
                {
                    "id": "full_response",
                    "title": "Full Tender Response",
                    "section_type": "full_response",
                    "description": "Single combined document covering all tender requirements.",
                    "priority": "high",
                }
            ]
        }

    return result


# -------------------------------------------------------------------
# NEW TOOL: GENERATE ONLY SELECTED DOCUMENTS
# -------------------------------------------------------------------


@mcp.tool
async def generate_selected_documents(
    parsed_tender: Dict[str, Any],
    selected_documents: List[Dict[str, Any]],
    company_profile: Optional[Dict[str, Any]] = None,
    project_id: str = "tri_tender_project",
    output_format: Literal["html", "markdown"] = "html",
    ctx: Context | None = None,
) -> Dict[str, Any]:
    """
    Generate ONLY a subset of tender documents, based on a list of
    selected recommended_documents.

    This is designed to work together with `plan_document_structure`:

    1. Call plan_document_structure(parsed_tender)
    2. Let the user choose which entries from `recommended_documents`
       they want to generate.
    3. Pass that chosen subset as `selected_documents` here.

    selected_documents should look like:

    [
      {
        "id": "technical_proposal",
        "title": "Technical Proposal",
        "section_type": "technical_proposal",
        "description": "Full technical response to the scope...",
        "priority": "high"
      },
      ...
    ]

    RETURNS
    -------
    Same JSON shape as generate_tender_documents, but ONLY for the
    requested documents.
    """
    if ctx is None:
        raise ValueError("Context (ctx) is required for LLM-powered generation.")

    await ctx.info(
        f"Tri-Tender Documents Core: generating SELECTED documents "
        f"({len(selected_documents)} requested)..."
    )

    system_instructions = _build_system_instructions()

    payload = {
        "project_id": project_id,
        "output_format": output_format,
        "parsed_tender": parsed_tender,
        "company_profile": company_profile,
        "selected_documents": selected_documents,
    }

    selective_prompt = (
        system_instructions
        + """
You MUST ONLY generate the documents listed in `selected_documents`.
Do not create extra documents. For each requested document, ensure:
- id matches the given id
- title aligns with the requested title (you may refine wording slightly)
- section_type matches the requested section_type
- filename is machine-safe and unique (e.g. "<id>.html" or "<id>.md")

If any requested document id is unclear, make a best-effort match and
still include it using the provided id.
"""
        + "\n\nHere is the TENDER INPUT DATA (as JSON):\n"
        + json.dumps(payload, ensure_ascii=False, indent=2)
        + "\n\nRemember: respond ONLY with a single JSON object in the required shape."
    )

    sampled = await ctx.sample(selective_prompt)
    raw_text = sampled.text

    try:
        result = json.loads(raw_text)
    except json.JSONDecodeError:
        await ctx.error(
            "Tri-Tender Documents Core (selected): LLM did not return valid JSON. "
            "Wrapping raw output in a fallback structure."
        )

        filename = f"{project_id}_selected_response.{ 'html' if output_format == 'html' else 'md' }"

        result = {
            "project_id": project_id,
            "overview": {
                "tender_title": parsed_tender.get("tender_title"),
                "tender_reference": parsed_tender.get("tender_reference"),
                "summary": "Fallback: selected tender response returned as a single document.",
            },
            "documents": [
                {
                    "id": "selected_full_output",
                    "title": "Selected Tender Response",
                    "filename": filename,
                    "format": output_format,
                    "section_type": "full_response",
                    "content": raw_text,
                }
            ],
        }

    if "project_id" not in result:
        result["project_id"] = project_id

    if "documents" not in result or not isinstance(result["documents"], list):
        filename = f"{project_id}_selected_response.{ 'html' if output_format == 'html' else 'md' }"
        result["documents"] = [
            {
                "id": "selected_full_output",
                "title": "Selected Tender Response",
                "filename": filename,
                "format": output_format,
                "section_type": "full_response",
                "content": raw_text,
            }
        ]

    await ctx.info(
        f"Tri-Tender Documents Core (selected): generated {len(result['documents'])} document(s)."
    )

    return result


# -------------------------------------------------------------------
# LOCAL RUN ENTRYPOINT (useful for testing / debugging)
# -------------------------------------------------------------------

if __name__ == "__main__":
    mcp.run()
