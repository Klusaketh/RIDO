"""Build the RIDO report: Markdown -> DOCX (two passes for real page numbers in the contents) -> PDF.

Usage (from the repository root):
    python3 docs/report/build/build_report.py
Needs: node with the `docx` package, LibreOffice (soffice), poppler (pdftotext, pdfinfo).
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPORT = os.path.dirname(HERE)
NAME = "RIDO_Vehicle_Rental_Management_System_Project_Documentation"
MD = os.path.join(REPORT, NAME + ".md")
OUT_DOCX = os.path.join(REPORT, NAME + ".docx")
OUT_PDF = os.path.join(REPORT, NAME + ".pdf")
BUILD = os.path.join(HERE, "build_docx.cjs")
SOFFICE = os.environ.get("SOFFICE_CMD", "soffice")


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"command failed: {' '.join(cmd)}\n{r.stdout}\n{r.stderr}")
    return r.stdout


def to_pdf(docx, outdir):
    cmd = SOFFICE.split() + ["--headless", "--convert-to", "pdf", "--outdir", outdir, docx]
    run(cmd)
    return os.path.join(outdir, os.path.splitext(os.path.basename(docx))[0] + ".pdf")


def fix_bookmarks(docx):
    """docx-js gives every bookmark w:id="1"; renumber each start/end pair so the IDs are unique (Word requires it)."""
    import zipfile
    tmp = docx + ".tmp"
    with zipfile.ZipFile(docx) as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename == "word/document.xml":
                xml, counter, open_ids = data.decode("utf-8"), [0], []

                def repl(m):
                    if m.group(1) == "Start":
                        counter[0] += 1
                        open_ids.append(counter[0])
                        return m.group(0).replace('w:id="1"', f'w:id="{counter[0]}"')
                    return m.group(0).replace('w:id="1"', f'w:id="{open_ids.pop()}"')
                xml = re.sub(r'<w:bookmark(Start|End)\b[^>]*/>', repl, xml)
                data = xml.encode("utf-8")
            zout.writestr(item, data)
    os.replace(tmp, docx)


def norm(s):
    s = s.replace("’", "'").replace("–", "-").replace("—", "-")
    return re.sub(r"\s+", " ", s).strip().lower()


def page_texts(pdf):
    n = int(re.search(r"Pages:\s+(\d+)", run(["pdfinfo", pdf])).group(1))
    return [norm(run(["pdftotext", "-f", str(i), "-l", str(i), "-layout", pdf, "-"])) for i in range(1, n + 1)]


def page_map(pdf, entries):
    pages = page_texts(pdf)
    header = norm("RIDO - Vehicle Rental Management System")
    front = next(i for i, t in enumerate(pages) if t.startswith(header))  # first body page (0-based)
    result, missing = {}, []
    for group in ("toc", "lof", "lot"):
        start = front
        for e in entries[group]:
            key = norm(re.sub(r"\*\*|`", "", e["text"]))[:55]
            hit = next((i for i in range(start, len(pages)) if key in pages[i]), None)
            if hit is None:
                missing.append(e["text"])
                continue
            result[e["id"]] = hit - front + 1
            start = hit
    return result, missing, len(pages), front


def main():
    tmp = tempfile.mkdtemp(prefix="rido-report-")
    try:
        pass1 = os.path.join(tmp, "pass1.docx")
        run(["node", BUILD, MD, pass1])
        fix_bookmarks(pass1)
        entries = json.load(open(pass1 + ".entries.json"))
        pm, missing, _, _ = page_map(to_pdf(pass1, tmp), entries)
        if missing:
            sys.exit("could not locate: " + "; ".join(missing))
        mapfile = os.path.join(tmp, "pagemap.json")
        json.dump(pm, open(mapfile, "w"))
        run(["node", BUILD, MD, OUT_DOCX, mapfile])
        os.remove(OUT_DOCX + ".entries.json")
        fix_bookmarks(OUT_DOCX)
        subprocess.run(["zip", "-d", OUT_DOCX, "*/"], capture_output=True)
        pdf = to_pdf(OUT_DOCX, tmp)
        check, missing, npages, front = page_map(pdf, entries)
        diffs = {k: (pm[k], check.get(k)) for k in pm if pm[k] != check.get(k)}
        shutil.copy(pdf, OUT_PDF)
        print(f"DOCX: {OUT_DOCX}\nPDF:  {OUT_PDF}\n{npages} pages ({front} front-matter pages)")
        print("contents page numbers verified against the PDF" if not diffs and not missing else f"page number mismatches: {diffs} missing: {missing}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
