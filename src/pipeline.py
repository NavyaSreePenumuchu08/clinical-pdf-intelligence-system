from pathlib import Path

from src.utils.pdf_hybrid_extract import extract_text_hybrid
from src.utils.io import write_json, write_text
from src.utils.json_parse import try_parse_json
from src.crew.crew_runner import run_crew

from src.utils.chunking import (
    split_by_pages,
    chunk_pages,
    select_top_chunks,
    format_chunks_for_prompt
)


def _safe_filename(text: str) -> str:
    return (
        text.replace("/", "_")
            .replace("\\", "_")
            .replace(" ", "_")
            .replace("&", "and")
            .replace("(", "")
            .replace(")", "")
            .replace("__", "_")
    )


def _save_task_outputs(out_base: Path, crew_result: dict):
    task_outputs = crew_result.get("task_outputs", [])

    for item in task_outputs:
        idx = item.get("task_index")
        role = _safe_filename(item.get("agent_role", "unknown"))
        raw = item.get("raw_output") or ""

        txt_path = out_base / f"t{idx}_{role}.txt"
        write_text(txt_path, raw)

        parsed = try_parse_json(raw)
        if parsed is not None:
            json_path = out_base / f"t{idx}_{role}.json"
            write_json(json_path, parsed)


def run_pipeline(pdf_path: str, out_dir: str = "data/outputs"):
    pdf_path = str(pdf_path)
    pdf_name = Path(pdf_path).stem
    out_base = Path(out_dir) / pdf_name
    out_base.mkdir(parents=True, exist_ok=True)

    extracted = extract_text_hybrid(pdf_path, enable_ocr=True)
    write_json(out_base / "extraction.json", extracted)
    write_text(out_base / "full_text.txt", extracted["full_text"])

    try:
        pages = split_by_pages(extracted["full_text"])
        chunks = chunk_pages(pages, max_chars=2500, overlap_chars=300)
        write_json(out_base / "chunks.json", chunks)

        structure_chunks = select_top_chunks(chunks, "structure", top_k=6)
        ner_chunks = select_top_chunks(chunks, "ner", top_k=6)
        evidence_chunks = select_top_chunks(chunks, "evidence", top_k=8)
        safety_chunks = select_top_chunks(chunks, "safety", top_k=8)
        summary_chunks = select_top_chunks(chunks, "summary", top_k=8)

        doc_bundle = {
            "structure_text": format_chunks_for_prompt(structure_chunks, max_total_chars=18000),
            "ner_text": format_chunks_for_prompt(ner_chunks, max_total_chars=18000),
            "evidence_text": format_chunks_for_prompt(evidence_chunks, max_total_chars=18000),
            "safety_text": format_chunks_for_prompt(safety_chunks, max_total_chars=18000),
            "summary_text": format_chunks_for_prompt(summary_chunks, max_total_chars=18000),
        }
        write_json(out_base / "doc_bundle_debug.json", doc_bundle)

        crew_result = run_crew(doc_bundle)

        if isinstance(crew_result, dict):
            write_json(out_base / "crew_result.json", crew_result)
            write_text(out_base / "crew_output.txt", crew_result.get("final_output", ""))
            _save_task_outputs(out_base, crew_result)
        else:
            write_text(out_base / "crew_output.txt", str(crew_result))

    except Exception as e:
        write_text(out_base / "crew_error.txt", str(e))

        fallback = run_crew(extracted["full_text"])

        if isinstance(fallback, dict):
            write_json(out_base / "crew_result_fallback.json", fallback)
            write_text(out_base / "crew_output.txt", fallback.get("final_output", ""))
            _save_task_outputs(out_base, fallback)
        else:
            write_text(out_base / "crew_output.txt", str(fallback))

    return out_base