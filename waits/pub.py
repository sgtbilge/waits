"""PUB — Stanford AI Lab Document Compiler (Larry Tesler, 1972).

Formats `.PUB` markup files with `.DEVICE`, `.PAGE FRAME`, `.TITLE`, `.CENTER`,
`.FLUSH RIGHT`, `.FILL` / `.NOFILL`, `.INDENT`, `.SKIP`, `.SECTION` (numbered
sections + `.TOC` table of contents), `.NEXT PAGE`, `.FOOTNOTE`, and `{PAGE}` /
`{DATE}` macro substitution.
"""

from __future__ import annotations

import datetime
import re
import textwrap
from typing import List, Optional, Tuple

from waits.fs import PPN, WAITSFileSystem, parse_file_spec
from waits.tty import Terminal


def compile_pub(source: str) -> str:
    """Compile PUB markup source text into paginated formatted output."""
    width = 70
    page_height = 55
    title = ""
    fill_mode = True
    indent = 0
    toc_requested = False

    sections: List[Tuple[int, str, int]] = []
    pages: List[List[str]] = [[]]
    footnotes: List[str] = []
    para_buf: List[str] = []

    today = datetime.date.today().strftime("%Y-%m-%d")

    def expand_macros(text: str, page_no: int) -> str:
        return (
            text.replace("{PAGE}", str(page_no))
            .replace("{DATE}", today)
        )

    def flush_para() -> None:
        nonlocal para_buf
        if not para_buf:
            return
        text = " ".join(p.strip() for p in para_buf if p.strip())
        para_buf = []
        if not text:
            return
        if fill_mode:
            prefix = " " * indent
            wrapped = textwrap.wrap(
                text,
                width=max(20, width - indent),
                initial_indent=prefix,
                subsequent_indent="",
            )
            pages[-1].extend(wrapped)
        else:
            pages[-1].append((" " * indent) + text)

    def new_page() -> None:
        flush_para()
        pages.append([])

    sec_num = 0
    for raw_line in source.splitlines():
        line = raw_line.rstrip()
        stripped = line.strip()
        if stripped.startswith("."):
            upper = stripped.upper()
            if upper.startswith(".DEVICE"):
                continue
            if upper.startswith(".PAGE FRAME"):
                m_w = re.search(r"(\d+)\s+WIDE", upper)
                m_h = re.search(r"(\d+)\s+HIGH", upper)
                if m_w:
                    width = max(30, min(120, int(m_w.group(1))))
                if m_h:
                    page_height = max(20, min(120, int(m_h.group(1))))
                continue
            if upper.startswith(".TITLE "):
                title = stripped[7:].strip()
                continue
            if upper.startswith(".CENTER"):
                flush_para()
                text = stripped[7:].strip()
                if text:
                    pages[-1].append(text.center(width))
                continue
            if upper.startswith(".FLUSH RIGHT"):
                flush_para()
                text = stripped[12:].strip()
                if text:
                    pages[-1].append(text.rjust(width))
                continue
            if upper == ".FILL":
                flush_para()
                fill_mode = True
                continue
            if upper == ".NOFILL":
                flush_para()
                fill_mode = False
                continue
            if upper.startswith(".INDENT"):
                flush_para()
                parts = upper.split()
                indent = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 4
                continue
            if upper.startswith(".SKIP"):
                flush_para()
                parts = upper.split()
                cnt = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 1
                pages[-1].extend([""] * max(1, cnt))
                continue
            if upper == ".NEXT PAGE":
                new_page()
                continue
            if upper == ".TOC":
                flush_para()
                toc_requested = True
                pages[-1].append("<<PUB_TOC_PLACEHOLDER>>")
                continue
            if upper.startswith(".SECTION "):
                flush_para()
                sec_num += 1
                heading = stripped[9:].strip()
                page_no = len(pages)
                sections.append((sec_num, heading, page_no))
                pages[-1].append("")
                pages[-1].append(f"{sec_num}. {heading}")
                pages[-1].append("-" * min(width, len(f"{sec_num}. {heading}")))
                continue
            if upper.startswith(".FOOTNOTE "):
                flush_para()
                footnotes.append(stripped[10:].strip())
                continue
            continue

        if not stripped:
            flush_para()
            pages[-1].append("")
            continue

        if fill_mode:
            para_buf.append(stripped)
        else:
            pages[-1].append(line)

    flush_para()

    # Build final rendered output with headers, TOC, and footnotes
    toc_lines: List[str] = []
    if toc_requested and sections:
        toc_lines.append("TABLE OF CONTENTS")
        for num, heading, pg in sections:
            dots = "." * max(2, width - len(f"  {num}. {heading} ") - len(str(pg)))
            toc_lines.append(f"  {num}. {heading} {dots} {pg}")
        toc_lines.append("")

    rendered_pages: List[str] = []
    for p_idx, p_lines in enumerate(pages, start=1):
        header = ""
        if title:
            left = expand_macros(title, p_idx)
            right = f"PAGE {p_idx}"
            gap = max(2, width - len(left) - len(right))
            header = left + (" " * gap) + right
        out_lines: List[str] = []
        if header:
            out_lines.append(header)
            out_lines.append("=" * min(width, len(header)))
        for ln in p_lines:
            if ln == "<<PUB_TOC_PLACEHOLDER>>":
                out_lines.extend(toc_lines)
            else:
                out_lines.append(expand_macros(ln, p_idx))
        if p_idx == len(pages) and footnotes:
            out_lines.append("")
            out_lines.append("_" * min(32, width))
            for fn in footnotes:
                out_lines.append(expand_macros(fn, p_idx))
        rendered_pages.append("\n".join(out_lines))

    return ("\n\f\n").join(rendered_pages).rstrip() + "\n"


def run_pub_command(
    fs: WAITSFileSystem,
    term: Terminal,
    ppn: PPN,
    args: List[str],
) -> None:
    if not args:
        term.writeline("Usage: PUB <source.pub> [<output.doc>]")
        return
    src_spec = args[0]
    wf = fs.resolve_file(
        src_spec,
        ppn,
        search_exts=("PUB", ""),
        fallback_ppns=(PPN("DOC", "MUS"), PPN("AIM", "DOC"), PPN("1", "STU")),
    )
    if wf is None:
        term.writeline(f"?FILE NOT FOUND: {src_spec}")
        return
    compiled = compile_pub(wf.content)
    term.writeline(compiled.replace("\f", "\n--- [PAGE BREAK] ---\n"))
    if len(args) >= 2:
        dst_name, dst_ext, dst_ppn = parse_file_spec(args[1], ppn, default_ext="DOC")
        out_wf = fs.write_file(dst_name, dst_ext, dst_ppn, compiled)
        term.writeline(f"PUB OUTPUT WRITTEN TO {out_wf.full_name}{out_wf.ppn}")
