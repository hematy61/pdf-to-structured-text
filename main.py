#!/usr/bin/env python3
"""
main.py

Thin CLI wrapper around pdf_to_structured_text.py to convert a PDF into
structured Markdown-like text (titles, headings, lists).

Usage:
  python main.py /path/to/input.pdf -o /path/to/output.md

If you omit arguments, you'll be prompted interactively.
"""

from __future__ import annotations

import argparse
import os
import sys
from typing import Optional, List

# Ensure we can import the sibling module even if run from another directory.
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

try:
    import fitz  # PyMuPDF
except Exception:
    sys.stderr.write(
        "Error: PyMuPDF (fitz) is not installed or failed to import.\n"
        "Install it in your environment, e.g.:\n"
        "  pip install pymupdf\n"
    )
    raise

try:
    # Import the helper from your library file in the same folder
    from pdf_to_structured_text import build_document_structure
except ImportError:
    sys.stderr.write(
        "Error: Could not import 'build_document_structure' from pdf_to_structured_text.\n"
        "Make sure pdf_to_structured_text.py is in the same directory as this main.py.\n"
    )
    raise


def convert_pdf_to_markdown(input_pdf: str, output_path: Optional[str] = None) -> str:
    """Convert a PDF to Markdown-like text and write to output_path. Returns output path."""
    if not os.path.isfile(input_pdf):
        raise FileNotFoundError(f"Input file not found: {input_pdf}")

    if output_path is None:
        stem, _ = os.path.splitext(input_pdf)
        output_path = stem + ".md"

    out_dir = os.path.dirname(os.path.abspath(output_path)) or "."
    os.makedirs(out_dir, exist_ok=True)

    with fitz.open(input_pdf) as document:
        md = build_document_structure(document)

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(md)

    return output_path


def parse_args(argv: List[str]) -> argparse.Namespace:
    ap = argparse.ArgumentParser(
        description="Convert a PDF to structured Markdown using pdf_to_structured_text."
    )
    ap.add_argument("input_pdf", nargs="?", help="Path to input PDF")
    ap.add_argument("-o", "--output", help="Path to output .md (default: <input>.md)")
    return ap.parse_args(argv)


def interactive_prompt_if_needed(args: argparse.Namespace) -> tuple[str, Optional[str]]:
    input_pdf = args.input_pdf
    output = args.output

    if not input_pdf:
        input_pdf = input("Enter path to input PDF: ").strip()

    if not output:
        out = input(
            "Enter path to output .md (press Enter to use default <input>.md): "
        ).strip()
        output = out or None

    return input_pdf, output


def main(argv: Optional[List[str]] = None) -> int:
    argv = argv if argv is not None else sys.argv[1:]
    args = parse_args(argv)
    input_pdf, output = interactive_prompt_if_needed(args)

    try:
        out_path = convert_pdf_to_markdown(input_pdf, output)
        print(f"✅ Wrote: {out_path}")
        return 0
    except FileNotFoundError as e:
        sys.stderr.write(f"❌ {e}\n")
        return 1
    except PermissionError as e:
        sys.stderr.write(f"❌ Permission error: {e}\n")
        return 1
    except Exception as e:
        sys.stderr.write(f"❌ Unexpected error: {e}\n")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
