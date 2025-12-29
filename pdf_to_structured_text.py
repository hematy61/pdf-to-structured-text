#!/usr/bin/env python3
"""
pdf_to_structured_text.py

Convert a PDF into structured Markdown-like text while attempting to preserve
document hierarchy (title, headings, subheadings) and paragraph structure.

Key points:
- PDFs don't store true "heading levels." This script infers them using font sizes,
  boldness, and indentation.
- Output is Markdown-flavored text: # for H1, ## for H2, etc.
- Bulleted/numbered lists are detected heuristically and indented based on left gutters.

Dependencies:
  pip install pymupdf

You can import build_document_structure(doc) from this module, or run it directly:
  python pdf_to_structured_text.py input.pdf -o output.md
"""

from __future__ import annotations

import os
from typing import Dict, List, Optional

import fitz  # PyMuPDF


def is_bold(font_name: str) -> bool:
    """Heuristic bold check based on font name."""
    if not font_name:
        return False
    name = font_name.lower()
    keywords = ("bold", "black", "demi", "semibold", "heavy", "extrabold")
    return any(k in name for k in keywords)


def cluster_font_sizes(sizes: List[float], tolerance: float = 0.75) -> List[float]:
    """
    Cluster font sizes into representative levels using a simple greedy algorithm.
    Returns sorted (desc) representative sizes.
    """
    if not sizes:
        return []
    sizes = sorted(sizes, reverse=True)
    clusters: List[float] = []
    for s in sizes:
        placed = False
        for i, c in enumerate(clusters):
            if abs(s - c) <= tolerance:
                # merge by averaging to smooth
                clusters[i] = (c + s) / 2.0
                placed = True
                break
        if not placed:
            clusters.append(s)
    clusters.sort(reverse=True)
    return clusters


def heading_level_for_size(size: float, clusters: List[float], max_level: int = 6) -> int:
    """
    Map a font size to a heading level based on relative cluster rank.
    Largest cluster -> H1, next -> H2, etc. Return 0 if considered body text.
    """
    if not clusters:
        return 0
    idx = min(range(len(clusters)), key=lambda i: abs(size - clusters[i]))
    level = idx + 1
    return level if level <= max_level else 0


def normalize_ws(text: str) -> str:
    """Trim and collapse weird whitespace while preserving single spaces."""
    return " ".join(text.replace("\u00ad", "").split())


def looks_like_bullet(text: str) -> bool:
    """Detect bullets and simple numbered items."""
    bullets = ("•", "◦", "‣", "-", "–", "—", "*", "▪", "●")
    t = text.strip()
    if not t:
        return False
    if any(t.startswith(b) for b in bullets):
        return True
    # numbered lists like "1. ", "2) "
    if len(t) >= 3 and t[0].isdigit() and (t[1] in (".", ")")) and t[2] == " ":
        return True
    return False


def indent_level(x0: float, gutters: List[float]) -> int:
    """Return a nesting level based on left x coordinate and discovered gutters."""
    lvl = 0
    for g in gutters:
        if x0 - g > -1.0:
            lvl += 1
        else:
            break
    return max(0, lvl - 1)


def discover_left_gutters(x_positions: List[float]) -> List[float]:
    """Find distinct left x positions (gutters/margins) used for paragraphs/lists."""
    if not x_positions:
        return []
    xs = sorted(set(round(x, 1) for x in x_positions))
    gutters = [xs[0]]
    for x in xs[1:]:
        if x - gutters[-1] > 12.0:  # at least 12pt apart to be a new level
            gutters.append(x)
    return gutters


def extract_spans(page: fitz.Page) -> List[Dict]:
    """Extract spans from a page as a flat list with essential attributes."""
    spans: List[Dict] = []
    data = page.get_text("dict")
    for block in data.get("blocks", []):
        if block.get("type") != 0:
            continue  # skip images, etc.
        for line in block.get("lines", []):
            # combine spans with same style into single text per line
            line_text = ""
            last_style: Optional[tuple] = None
            line_spans: List[Dict] = []
            for sp in line.get("spans", []):
                text = sp.get("text", "")
                if not text.strip():
                    continue
                style = (round(sp.get("size", 0.0), 2), sp.get("font", ""))
                if last_style is None:
                    last_style = style
                    line_text = text
                elif style == last_style:
                    line_text += text
                else:
                    size, font = last_style
                    bbox = sp.get("bbox", line.get("bbox", [0, 0, 0, 0]))
                    line_spans.append(
                        {
                            "text": normalize_ws(line_text),
                            "size": size,
                            "font": font,
                            "bold": is_bold(font),
                            "bbox": line.get("bbox", bbox),
                            "x0": line.get("bbox", bbox)[0],
                            "y0": line.get("bbox", bbox)[1],
                        }
                    )
                    last_style = style
                    line_text = text
            if last_style and line_text.strip():
                size, font = last_style
                bbox = line.get("bbox", [0, 0, 0, 0])
                line_spans.append(
                    {
                        "text": normalize_ws(line_text),
                        "size": size,
                        "font": font,
                        "bold": is_bold(font),
                        "bbox": bbox,
                        "x0": bbox[0],
                        "y0": bbox[1],
                    }
                )
            spans.extend(line_spans)
    return spans


def build_document_structure(doc: fitz.Document) -> str:
    """
    Infer structure from a PyMuPDF Document and render to Markdown-like text.
    """
    all_sizes: List[float] = []
    all_x0: List[float] = []
    pages_spans: List[List[Dict]] = []

    for page in doc:
        spans = extract_spans(page)
        pages_spans.append(spans)
        all_sizes.extend(s["size"] for s in spans if s.get("text"))
        all_x0.extend(s["x0"] for s in spans if s.get("text"))

    size_clusters = cluster_font_sizes(all_sizes, tolerance=0.75)
    gutters = discover_left_gutters(all_x0)

    out_lines: List[str] = []
    last_was_heading = False

    for _pno, spans in enumerate(pages_spans, start=1):
        if not spans:
            continue

        for sp in spans:
            text = sp["text"].strip()
            if not text:
                continue

            size = sp["size"]
            lvl = heading_level_for_size(size, size_clusters, max_level=6)

            # Heuristics adjustments:
            if sp["bold"] and 1 <= lvl <= 5:
                lvl = max(1, lvl)  # bold supports heading inference
            if size_clusters:
                # treat very small fonts as body
                if size < (size_clusters[-1] + 0.2):
                    lvl = 0

            # If it looks like a bullet, treat as list item (body)
            if looks_like_bullet(text):
                nest = indent_level(sp["x0"], gutters)
                prefix = "  " * nest + "- "
                out_lines.append(f"{prefix}{text}")
                last_was_heading = False
                continue

            # Decide heading vs paragraph:
            if lvl and len(text.split()) <= 24 and not text.endswith("."):
                marks = "#" * min(lvl, 6)
                if out_lines and not last_was_heading and out_lines[-1].strip():
                    out_lines.append("")
                out_lines.append(f"{marks} {text}")
                out_lines.append("")  # blank line after heading
                last_was_heading = True
            else:
                out_lines.append(text)
                last_was_heading = False

    # Join and collapse extra blank lines
    final_lines: List[str] = []
    for line in out_lines:
        if line.strip() == "" and (not final_lines or final_lines[-1].strip() == ""):
            continue
        final_lines.append(line)

    return "\n".join(final_lines).strip() + "\n"


# ---- Optional: allow running this module directly as a CLI --------------------

def _cli() -> int:
    import argparse

    ap = argparse.ArgumentParser(
        description="Convert PDF to structured Markdown (headings inferred)."
    )
    ap.add_argument("input_pdf", help="Path to input PDF")
    ap.add_argument(
        "-o", "--output", help="Path to output .md/.txt (default: <input>.md)"
    )
    args = ap.parse_args()

    input_pdf = args.input_pdf
    output_path = args.output or os.path.splitext(input_pdf)[0] + ".md"

    with fitz.open(input_pdf) as document:
        md = build_document_structure(document)

    os.makedirs(os.path.dirname(os.path.abspath(output_path)) or ".", exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(md)

    print(f"Wrote: {output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(_cli())
