from pathlib import Path
from src.pipeline import run_pipeline


if __name__ == "__main__":
    pdf_dir = Path("data/pdfs")
    out_dir = Path("data/outputs")
    pdfs = sorted(pdf_dir.glob("*.pdf"))

    if not pdfs:
        raise SystemExit("No PDFs found in data/pdfs. Add at least one PDF.")

    print(f"Found {len(pdfs)} PDF(s). Processing all...\n")

    for i, pdf in enumerate(pdfs, start=1):
        pdf_name = pdf.stem
        pdf_output_dir = out_dir / pdf_name
        completion_file = pdf_output_dir / "crew_output.txt"

        # Skip already processed PDFs
        if completion_file.exists():
            print(f"[{i}/{len(pdfs)}] Skipping already processed PDF: {pdf.name}")
            continue

        print(f"[{i}/{len(pdfs)}] Processing: {pdf.name}")
        try:
            out = run_pipeline(str(pdf))
            print(f"Outputs saved to: {out}\n")
        except Exception as e:
            print(f"Failed to process: {pdf.name}")
            print(f"Error: {e}\n")

    print("Done. All PDFs processed.")