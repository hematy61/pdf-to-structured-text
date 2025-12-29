# PDF to Structured Text

Convert PDFs into structured Markdown-like text, preserving document hierarchy (titles, headings, subheadings) and paragraph structure.

## Features

- **Infers headings**: Uses font size, boldness, and indentation to guess heading levels (H1–H6).
- **Markdown output**: Produces Markdown-flavored text with `#`, `##`, etc. for headings.
- **List detection**: Heuristically detects bulleted and numbered lists, preserving indentation.
- **Paragraph structure**: Maintains paragraph breaks and whitespace normalization.
- **CLI and importable module**: Use as a command-line tool or import `build_document_structure()` in your own code.

## Installation

Requires Python 3.7+ and [PyMuPDF](https://pymupdf.readthedocs.io/) (`fitz`).

```bash
pip install pymupdf
```

Clone or download this repository, or copy the scripts to your project.

## Usage

### Command Line

You can use either `main.py` (recommended) or `pdf_to_structured_text.py` directly.

#### Basic usage

```bash
python main.py /path/to/input.pdf -o /path/to/output.md
```

- If you omit arguments, you'll be prompted interactively for input and output paths.
- If `-o` is omitted, output defaults to `<input>.md` in the same directory as the PDF.

#### Direct module usage

```bash
python pdf_to_structured_text.py input.pdf -o output.md
```

### As a Python Module

You can import the main function for use in your own scripts:

```python
from pdf_to_structured_text import build_document_structure
import fitz  # PyMuPDF

with fitz.open("input.pdf") as doc:
 markdown = build_document_structure(doc)
 # Do something with markdown (write to file, etc.)
```

## How It Works

- **Font size clustering**: Groups font sizes to infer heading levels.
- **Bold detection**: Uses font name heuristics to detect bold text.
- **List and indentation**: Recognizes bullets/numbers and indents based on left margin (gutter) analysis.
- **Markdown rendering**: Outputs headings, lists, and paragraphs in readable Markdown.

## File Overview

- `main.py`: CLI wrapper for converting PDFs to Markdown. Handles argument parsing and user prompts.
- `pdf_to_structured_text.py`: Core logic for PDF parsing and Markdown conversion. Can be run as a script or imported as a module.
- `pyproject.toml`: Project metadata.

## Dependencies

- [PyMuPDF (fitz)](https://pymupdf.readthedocs.io/): PDF parsing and text extraction.

Install with:

```bash
pip install pymupdf
```

## Example

```bash
python main.py sample.pdf
# Output: sample.md
```

## License

MIT License (see source code headers for details).
