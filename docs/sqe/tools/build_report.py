#!/usr/bin/env python3
"""Build the final PDF report from the markdown documents in docs/sqe.

    <python-with-markdown> docs/sqe/tools/build_report.py --out build/report \
        --mermaid ../tools/report-node/node_modules/mermaid/dist/mermaid.min.js
    node docs/sqe/tools/print_pdf.mjs build/report/report.html build/report/report.pdf

The chapter order is docs/sqe/report/order.txt (one markdown path per line, '#' = comment).
Relative links to repository files are rewritten to GitHub URLs so they work inside the PDF.
Requires: pip install markdown pymdown-extensions
"""
import argparse
import html
import os
import pathlib
import re
import shutil

import markdown

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
REPO_URL = "https://github.com/tayyabhamad/grocy-sqe-project/blob/main/"

CSS = """
@page { size: A4; margin: 16mm 14mm 18mm 14mm; }
body { font-family: "Segoe UI", Arial, sans-serif; font-size: 10.2pt; line-height: 1.42; color: #1a1a1a; }
h1 { font-size: 19pt; border-bottom: 2px solid #2b5797; padding-bottom: 4px; margin-top: 0; color: #1f3d6d; }
h2 { font-size: 14pt; color: #1f3d6d; margin-top: 18px; }
h3 { font-size: 11.5pt; color: #2b5797; }
h4 { font-size: 10.5pt; break-after: avoid; page-break-after: avoid; }
p:has(> img) { break-inside: avoid; break-before: avoid; page-break-before: avoid; }
table { border-collapse: collapse; width: 100%; margin: 8px 0 12px; font-size: 8.6pt; page-break-inside: auto; }
tr { page-break-inside: avoid; }
th, td { border: 1px solid #b9c3d3; padding: 3px 5px; vertical-align: top; text-align: left; }
th { background: #e8eef7; }
code { font-family: Consolas, monospace; font-size: 8.6pt; background: #f3f5f8; padding: 0 2px; word-break: break-word; }
pre { background: #f3f5f8; border: 1px solid #dde3ec; padding: 6px 8px; font-size: 8pt; white-space: pre-wrap; word-break: break-word; }
pre code { background: none; padding: 0; }
a { color: #1c4fa3; text-decoration: none; word-break: break-word; }
blockquote { border-left: 3px solid #b9c3d3; margin: 6px 0; padding: 2px 10px; color: #444; }
.chapter { page-break-before: always; }
.chapter:first-of-type { page-break-before: avoid; }
.src { color: #777; font-size: 7.5pt; margin-bottom: 6px; }
.mermaid { text-align: center; margin: 8px 0; }
img { max-width: 100%; max-height: 235mm; display: block; margin: 6px auto; border: 1px solid #ccd5e0; }
"""


def rewrite_links(md_text, md_path):
    base = os.path.dirname(md_path)

    def fix(m):
        label, target = m.group(1), m.group(2)
        if re.match(r"^(https?:|mailto:|#)", target):
            return m.group(0)
        abs_t = os.path.normpath(os.path.join(base, target.split("#")[0]))
        rel = os.path.relpath(abs_t, ROOT).replace(os.sep, "/")
        if rel.startswith(".."):
            return m.group(0)
        return f"[{label}]({REPO_URL}{rel})"

    def img(m):
        alt, target = m.group(1), m.group(2)
        if re.match(r"^(https?:|data:)", target):
            return m.group(0)
        abs_t = os.path.normpath(os.path.join(base, target))
        return f"![{alt}]({pathlib.Path(abs_t).as_uri()})" if os.path.exists(abs_t) else f"*[missing image: {target}]*"

    md_text = re.sub(r"!\[([^\]]*)\]\(([^)\s]+)\)", img, md_text)
    return re.sub(r"(?<!!)\[([^\]]*)\]\(([^)\s]+)\)", fix, md_text)


def convert(md_text):
    md_text = re.sub(r"```mermaid\n(.*?)```", lambda m: f'<div class="mermaid">{html.escape(m.group(1))}</div>',
                     md_text, flags=re.S)
    return markdown.markdown(md_text, extensions=["tables", "fenced_code", "sane_lists", "toc", "attr_list",
                                                  "pymdownx.tilde"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="build/report")
    ap.add_argument("--mermaid", required=True)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    shutil.copy(a.mermaid, os.path.join(a.out, "mermaid.min.js"))
    order = os.path.join(ROOT, "docs", "sqe", "report", "order.txt")
    parts = []
    for line in open(order, encoding="utf-8"):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        path = os.path.join(ROOT, line)
        if not os.path.exists(path):
            parts.append(f'<section class="chapter"><h1>Missing: {html.escape(line)}</h1></section>')
            continue
        text = rewrite_links(open(path, encoding="utf-8").read(), path)
        parts.append(f'<section class="chapter"><div class="src">Source: <a href="{REPO_URL}{line}">{line}</a></div>'
                     f"{convert(text)}</section>")
    doc = (f"<!DOCTYPE html><html><head><meta charset='utf-8'><title>SQE Final Project Report</title>"
           f"<style>{CSS}</style><script src='mermaid.min.js'></script></head><body>"
           + "\n".join(parts) +
           "<script>mermaid.initialize({startOnLoad:true, theme:'neutral'});</script></body></html>")
    out = os.path.join(a.out, "report.html")
    open(out, "w", encoding="utf-8").write(doc)
    print(out)


if __name__ == "__main__":
    main()
