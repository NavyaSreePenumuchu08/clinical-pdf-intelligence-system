import json
from pathlib import Path


def load_json_file(path: Path):
    try:
        if path.exists():
            return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None
    return None


def load_text_file(path: Path):
    try:
        if path.exists():
            return path.read_text(encoding="utf-8")
    except Exception:
        return None
    return None


def json_to_html(obj):
    if isinstance(obj, dict):
        html = "<ul>"
        for key, value in obj.items():
            html += f"<li><b>{key}</b>: {json_to_html(value)}</li>"
        html += "</ul>"
        return html
    elif isinstance(obj, list):
        if not obj:
            return "<i>[]</i>"
        html = "<ul>"
        for item in obj:
            html += f"<li>{json_to_html(item)}</li>"
        html += "</ul>"
        return html
    elif obj is None:
        return "<span style='color:gray;'>null</span>"
    return str(obj)


def load_task_data(out_base: Path, prefix: str):
    json_files = sorted(out_base.glob(f"{prefix}_*.json"))
    if json_files:
        return load_json_file(json_files[0]), "json"

    txt_files = sorted(out_base.glob(f"{prefix}_*.txt"))
    if txt_files:
        return load_text_file(txt_files[0]), "txt"

    return None, None


def render_data_block(data, data_type, empty_message):
    if data is None:
        return f"<div class='empty'>{empty_message}</div>"

    if data_type == "json":
        return json_to_html(data)

    return f"<pre>{data}</pre>"


def build_html_report(out_base: Path) -> str:
    summary_data, summary_type = load_task_data(out_base, "t5")
    ner_data, ner_type = load_task_data(out_base, "t2")
    evidence_data, evidence_type = load_task_data(out_base, "t3")
    safety_data, safety_type = load_task_data(out_base, "t4")
    verify_data, verify_type = load_task_data(out_base, "t6")

    html = f"""
    <html>
    <head>
        <title>Clinical PDF Report</title>
        <style>
            body {{
                font-family: Arial, sans-serif;
                margin: 30px;
                background-color: #f8fafc;
                color: #1e293b;
            }}
            h1 {{
                color: #1d4ed8;
                border-bottom: 2px solid #cbd5e1;
                padding-bottom: 10px;
            }}
            h2 {{
                color: #0f172a;
                margin-top: 30px;
                border-left: 5px solid #3b82f6;
                padding-left: 10px;
            }}
            .card {{
                background: white;
                border-radius: 10px;
                padding: 18px;
                margin-top: 12px;
                box-shadow: 0 2px 8px rgba(0,0,0,0.06);
            }}
            ul {{
                line-height: 1.6;
            }}
            .empty {{
                color: gray;
                font-style: italic;
            }}
            pre {{
                white-space: pre-wrap;
                word-wrap: break-word;
                font-family: Consolas, monospace;
                font-size: 14px;
                background: #f8fafc;
                padding: 12px;
                border-radius: 8px;
            }}
        </style>
    </head>
    <body>
        <h1>Clinical PDF Intelligence Report</h1>

        <div class="card">
            <b>Document:</b> {out_base.name}
        </div>

        <h2>Structured Summary</h2>
        <div class="card">
            {render_data_block(summary_data, summary_type, "No summary data found.")}
        </div>

        <h2>Medical Entity Extraction</h2>
        <div class="card">
            {render_data_block(ner_data, ner_type, "No NER data found.")}
        </div>

        <h2>Evidence Extraction</h2>
        <div class="card">
            {render_data_block(evidence_data, evidence_type, "No evidence data found.")}
        </div>

        <h2>Safety Analysis</h2>
        <div class="card">
            {render_data_block(safety_data, safety_type, "No safety data found.")}
        </div>

        <h2>Verification</h2>
        <div class="card">
            {render_data_block(verify_data, verify_type, "No verification data found.")}
        </div>
    </body>
    </html>
    """
    return html