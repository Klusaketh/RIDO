# RIDO project report

| File / folder | What it is |
|---|---|
| `RIDO_Vehicle_Rental_Management_System_Project_Documentation.docx` | The report in Word format (A4, title page, contents, list of figures and tables, page numbers) |
| `RIDO_Vehicle_Rental_Management_System_Project_Documentation.doc` | The same report in the older Word 97–2003 (.doc) format |
| `RIDO_Vehicle_Rental_Management_System_Project_Documentation.pdf` | The same report as PDF |
| `RIDO_Vehicle_Rental_Management_System_Project_Documentation.md` | Editable source text of the report |
| `figures/` | Every image used in the report: `fig-*.png` diagrams and `scr-*.png` screenshots of the running app |
| `diagrams/` | Diagram sources: `make_diagrams.py` (use case, DFD, sequence, architecture, layers) and `*.mmd` Mermaid files (ER, AI flow) |
| `build/` | Scripts that rebuild the report |
| `simple/` | **Short version** in the same format as the original `15.Vehicle_Rental_System.docx` (DOCX, DOC and PDF), built by `simple/make_simple_doc.py` from that file's styles |

Before submitting, replace the placeholders in square brackets (student names, roll numbers, branch, department, college and university) in the `.md` file and rebuild, or edit them directly in the `.docx`.

## Rebuild
From the repository root (needs Node with the `docx` package, LibreOffice and poppler-utils):

```bash
python3 docs/report/build/build_report.py
```

This builds the DOCX twice so the contents pages carry real page numbers, then writes the PDF. For the .doc version run:

```bash
cd docs/report && soffice --headless --convert-to doc:"MS Word 97" RIDO_Vehicle_Rental_Management_System_Project_Documentation.docx
```

Diagrams (needs Playwright with Chromium and the `mermaid` npm package):

```bash
python3 docs/report/diagrams/make_diagrams.py docs/report/diagrams
node docs/report/build/render_diagrams.cjs docs/report/diagrams docs/report/figures path/to/mermaid/dist/mermaid.min.js
```

Screenshots (backend and frontend running locally with freshly seeded demo data):

```bash
node docs/report/build/capture_screenshots.cjs docs/report/figures
```
