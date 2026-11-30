"""Run deterministic LLM extraction over PDFs listed in config/studies.yaml.

Usage:
    python src/extract.py --all
    python src/extract.py --study Chang2025 Howitt2024 --model gemini-2.5-pro
"""

import argparse
import hashlib
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import yaml
from dotenv import load_dotenv
from google import genai
from google.genai import types

from prompts import GROUP_A_SYSTEM_PROMPT, GROUP_B_SYSTEM_PROMPT, PROMPT_VERSION
from schemas import GroupAExtraction, GroupBExtraction

ROOT = Path(__file__).resolve().parent.parent
MANIFEST_PATH = ROOT / "config" / "studies.yaml"
PAPERS_DIR = ROOT / "papers"
RAW_OUT_DIR = ROOT / "data" / "raw_extractions"
LOG_PATH = ROOT / "data" / "manifests" / "extraction_log.jsonl"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def extract_study(client: genai.Client, study: dict, model_name: str) -> None:
    study_id = study["study_id"]
    group = study["synthesis_group"]
    pdf_path = PAPERS_DIR / study["pdf_filename"]

    if not pdf_path.exists():
        print(f"[SKIP] {study_id}: PDF not found at {pdf_path}")
        return

    is_group_a = group == "Group A"
    schema = GroupAExtraction if is_group_a else GroupBExtraction
    system_prompt = GROUP_A_SYSTEM_PROMPT if is_group_a else GROUP_B_SYSTEM_PROMPT

    user_prompt = (
        f"Study ID: {study_id}\n"
        f"Synthesis Group: {group}\n"
        f"Priority tables/figures to inspect: {study.get('target_locations', 'All relevant tables/figures')}\n\n"
        "Extract the study metadata and all eligible quantitative observations strictly following the schema."
    )

    pdf_hash = sha256_file(pdf_path)
    print(f"[RUN ] {study_id} ({group}) | model={model_name} | sha256={pdf_hash[:12]}...")

    uploaded = client.files.upload(file=str(pdf_path))
    try:
        response = client.models.generate_content(
            model=model_name,
            contents=[uploaded, user_prompt],
            config=types.GenerateContentConfig(
                system_instruction=system_prompt,
                response_mime_type="application/json",
                response_schema=schema,
                temperature=0.0,
            ),
        )
    finally:
        client.files.delete(name=uploaded.name)

    parsed = schema.model_validate_json(response.text)

    RAW_OUT_DIR.mkdir(parents=True, exist_ok=True)
    out_file = RAW_OUT_DIR / f"{study_id}.json"
    out_file.write_text(parsed.model_dump_json(indent=2), encoding="utf-8")

    usage = getattr(response, "usage_metadata", None)
    log_entry = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "study_id": study_id,
        "synthesis_group": group,
        "pdf_filename": study["pdf_filename"],
        "pdf_sha256": pdf_hash,
        "model": model_name,
        "temperature": 0.0,
        "prompt_version": PROMPT_VERSION,
        "prompt_sha256": sha256_text(system_prompt),
        "n_observations": len(parsed.observations),
        "input_tokens": getattr(usage, "prompt_token_count", None),
        "output_tokens": getattr(usage, "candidates_token_count", None),
        "output_file": str(out_file.relative_to(ROOT)),
    }
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    with LOG_PATH.open("a", encoding="utf-8") as log_f:
        log_f.write(json.dumps(log_entry) + "\n")

    print(f"[DONE] {study_id}: extracted {len(parsed.observations)} rows -> {out_file.name}")


def main() -> None:
    load_dotenv(ROOT / ".env")
    parser = argparse.ArgumentParser(description="Extract structured SLR data from PDFs.")
    parser.add_argument("--all", action="store_true", help="Extract all studies in config/studies.yaml")
    parser.add_argument("--study", nargs="+", help="Specific study_id(s) to extract")
    parser.add_argument("--model", default="gemini-4-hydrogen", help="Gemini model ID (default: gemini-4-hydrogen)")
    args = parser.parse_args()

    if not args.all and not args.study:
        parser.error("Provide --all or --study <study_id ...>")

    if not os.getenv("GEMINI_API_KEY"):
        sys.exit("Error: GEMINI_API_KEY not set. Copy .env.example to .env and add your key.")

    manifest = yaml.safe_load(MANIFEST_PATH.read_text(encoding="utf-8"))
    studies = manifest["studies"]
    if args.study:
        wanted = set(args.study)
        studies = [s for s in studies if s["study_id"] in wanted]

    client = genai.Client()
    for study in studies:
        extract_study(client, study, args.model)


if __name__ == "__main__":
    main()
