from crewai import Task

# A shared “contract” used across tasks to reduce hallucinations and improve consistency
EXTRACTION_RULES = """
RULES (must follow):
1) Use ONLY the provided document content. Do NOT invent facts.
2) If a field is not present, return null and add a note in "missing_fields".
3) Prefer exact values (numbers/units) and copy them as written.
4) Always include evidence:
   - For each extracted claim, include:
     a) a short direct quote (max 25 words)
     b) page_number (integer, if known)
5) If page numbers are unknown, set page_number = null but still include a quote.
6) Output must be valid JSON only. No markdown. No extra commentary outside JSON.
"""

# JSON schemas (simple, consistent)
DOC_STRUCTURE_SCHEMA = """
Return JSON with this schema:
{
  "doc_type_guess": "clinical_trial|device_evaluation|observational_study|systematic_review|other",
  "sections": {
    "title": {"text": "...", "page_number": 1, "quote": "..."},
    "abstract": {"text": "...", "page_number": 1, "quote": "..."},
    "methods": {"text": "...", "page_number": 3, "quote": "..."},
    "results": {"text": "...", "page_number": 5, "quote": "..."},
    "discussion": {"text": "...", "page_number": 7, "quote": "..."},
    "conclusion": {"text": "...", "page_number": 8, "quote": "..."}
  },
  "notes": [],
  "missing_sections": []
}
Only include sections you can confidently locate. If not found, omit that key and list it in missing_sections.
"""

NER_SCHEMA = """
Return JSON with this schema:
{
  "sample_size": {"value": "...", "page_number": null, "quote": "..."},
  "population": {"value": "...", "page_number": null, "quote": "..."},
  "age": {"value": "...", "page_number": null, "quote": "..."},
  "sex": {"value": "...", "page_number": null, "quote": "..."},
  "condition_disease": {"value": "...", "page_number": null, "quote": "..."},
  "device_or_intervention": {"value": "...", "page_number": null, "quote": "..."},
  "study_design": {"value": "...", "page_number": null, "quote": "..."},
  "primary_endpoint": {"value": "...", "page_number": null, "quote": "..."},
  "secondary_endpoints": [{"value": "...", "page_number": null, "quote": "..."}],
  "key_measurements": [
    {"name": "...", "value": "...", "unit": "...", "page_number": null, "quote": "..."}
  ],
  "missing_fields": []
}
Notes:
- sample_size should be an explicit n=, N=, "participants", "patients", etc.
- If multiple sample sizes exist (e.g., screened vs analyzed), include the analyzed one and mention others in missing_fields/notes (if you add notes).
"""

EVIDENCE_SCHEMA = """
Return JSON with this schema:
{
  "primary_results": [
    {
      "outcome": "...",
      "group_or_condition": "...",
      "effect_size": "...",
      "p_value": "...",
      "confidence_interval": "...",
      "page_number": null,
      "quote": "..."
    }
  ],
  "secondary_results": [
    {
      "outcome": "...",
      "effect_size": "...",
      "p_value": "...",
      "page_number": null,
      "quote": "..."
    }
  ],
  "tables_referenced": [
    {"table_name_or_number": "...", "page_number": null, "quote": "..."}
  ],
  "conclusion_claims": [
    {"claim": "...", "page_number": null, "quote": "..."}
  ],
  "missing_fields": []
}
Rules:
- Extract quantitative results when possible.
- If only qualitative statements exist, put them in conclusion_claims (with quote).
"""

SUMMARY_SCHEMA = """
Return JSON with this schema:
{
  "structured_summary": {
    "background": "...",
    "objective": "...",
    "methods": "...",
    "results": "...",
    "conclusion": "...",
    "safety": "..."
  },
  "key_numbers": [
    {"label": "sample_size", "value": "..."},
    {"label": "primary_outcome", "value": "..."}
  ],
  "limitations": [],
  "missing_fields": []
}
Rules:
- Keep each section concise and factual.
- Do not invent numbers.
"""

SAFETY_SCHEMA = """
Return JSON with this schema:
{
  "adverse_events": [
    {"event": "...", "frequency": "...", "severity": "...", "page_number": null, "quote": "..."}
  ],
  "serious_adverse_events": [
    {"event": "...", "frequency": "...", "page_number": null, "quote": "..."}
  ],
  "device_failures_or_complications": [
    {"issue": "...", "frequency": "...", "page_number": null, "quote": "..."}
  ],
  "safety_reporting_quality": {
    "is_reported": true,
    "missing_or_unclear": [],
    "risk_level": "low|medium|high"
  },
  "missing_fields": []
}
Rules:
- If the paper explicitly says “no adverse events”, include that as evidence.
- If safety is not mentioned, mark is_reported=false and add 'safety_not_reported' to missing_or_unclear.
"""

VERIFY_SCHEMA = """
Return JSON with this schema:
{
  "verification_passed": true,
  "issues_found": [
    {"issue": "...", "severity": "low|medium|high", "suggested_fix": "..."}
  ],
  "corrected_fields": {
    "sample_size": null,
    "primary_endpoint": null
  }
}
Rules:
- Check for contradictions (e.g., sample size differs in abstract vs methods).
- Check if any extracted fields lack evidence quotes.
- If you find a better value supported by a quote, put it under corrected_fields.
"""


#def build_tasks(doc_text: str, agents):
def build_tasks(doc_input, agents): 
    """
    doc_text should ideally include page markers like:
    --- Page 1 ---
    ...text...
    --- Page 2 ---
    ...text...
    This improves page_number extraction.
    """
    ocr_agent, ner_agent, evidence_agent, summary_agent, safety_agent = agents
     # Backward compatibility:
    # If doc_input is a dict (chunking), choose the right text per task.
    # If doc_input is a string, use it for all tasks (old behavior).
    if isinstance(doc_input, dict):
        
        doc_for_structure = doc_input.get("structure_text", "")
        doc_for_ner = doc_input.get("ner_text", "")
        doc_for_evidence = doc_input.get("evidence_text", "")
        doc_for_safety = doc_input.get("safety_text", "")
        doc_for_summary = doc_input.get("summary_text", "")
    else:
        doc_for_structure = doc_for_ner = doc_for_evidence = doc_for_safety = doc_for_summary = str(doc_input)

    # Task 1: Document structuring
    t1 = Task(
        description=(
            "You will receive extracted PDF text (with page markers). "
            "Identify the document type and locate major sections.\n"
            f"{EXTRACTION_RULES}\n"
            f"{DOC_STRUCTURE_SCHEMA}\n\n"
            f"DOCUMENT TEXT:\n{doc_for_structure[:20000]}"
        ),
        expected_output="Valid JSON only.",
        agent=ocr_agent,
    )

    # Task 2: Medical NER
    t2 = Task(
        description=(
            "Extract clinical entities (sample size, population, age, condition, device/intervention, endpoints, measurements).\n"
            f"{EXTRACTION_RULES}\n"
            f"{NER_SCHEMA}\n\n"
            f"DOCUMENT TEXT:\n{doc_for_ner[:20000]}"
        ),
        expected_output="Valid JSON only.",
        agent=ner_agent,
    )

    # Task 3: Evidence extraction
    t3 = Task(
        description=(
            "Extract key evidence from Results/Conclusion. Focus on outcomes, effect sizes, p-values, confidence intervals.\n"
            f"{EXTRACTION_RULES}\n"
            f"{EVIDENCE_SCHEMA}\n\n"
            f"DOCUMENT TEXT:\n{doc_for_evidence[:20000]}"
        ),
        expected_output="Valid JSON only.",
        agent=evidence_agent,
    )

    # Task 4: Safety extraction
    t4 = Task(
        description=(
            "Extract safety reporting: adverse events, serious adverse events, device failures/complications.\n"
            f"{EXTRACTION_RULES}\n"
            f"{SAFETY_SCHEMA}\n\n"
            f"DOCUMENT TEXT:\n{doc_for_safety[:20000]}"
        ),
        expected_output="Valid JSON only.",
        agent=safety_agent,
    )

    # Task 5: Structured summary (uses previous tasks implicitly via same doc_text; later we can pass outputs explicitly)
    t5 = Task(
        description=(
            "Create a structured clinical summary. Keep it factual and grounded in the text.\n"
            f"{EXTRACTION_RULES}\n"
            f"{SUMMARY_SCHEMA}\n\n"
            f"DOCUMENT TEXT:\n{doc_for_summary[:20000]}"
        ),
        expected_output="Valid JSON only.",
        agent=summary_agent,
    )

    # Optional Task 6: Verification pass (uses evidence mindset; assign to evidence_agent or safety_agent)
    t6 = Task(
        description=(
            "Verification pass: check extracted content quality and detect contradictions. "
            "If any key fields are missing evidence quotes, flag them. "
            "If you can correct a field with a better quote, provide corrected_fields.\n"
            f"{EXTRACTION_RULES}\n"
            f"{VERIFY_SCHEMA}\n\n"
            "Use your best judgment based ONLY on the document text and the extraction rules.\n\n"
            f"DOCUMENT TEXT:\n{doc_for_evidence[:20000]}"
        ),
        expected_output="Valid JSON only.",
        agent=evidence_agent,
    )

    return [t1, t2, t3, t4, t5, t6]