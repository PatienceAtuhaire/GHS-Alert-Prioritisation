# Project documents

This folder keeps the academic and presentation documents separate from the source
code, while still making them easy to find on GitHub.

```text
docs/
├── proposal/       Project proposal (2 pages)
├── report/         Final project report (12 pages) and its figures
└── presentation/   Course presentation, business pitch deck and videos
```

## Contents

- `proposal/GHS-Alert-Prioritisation-Project-Proposal.docx` (and `.pdf`): the project proposal.
- `report/GHS-Alert-Prioritisation-Project-Report.docx` (and `.pdf`): the project report with IEEE-style references.
- `presentation/GHS-Course-Presentation-Atuhaire-Patience.pptx` (and `.pdf`): the 13-slide course presentation, organised by the marking rubric.
- `presentation/GHS-Pitch-Deck.pptx` (and `.pdf`): the 10-slide business pitch deck.
- `presentation/GHS_Demo_Video.mp4` (6 min) and `presentation/GHS_Learning_Guide.mp4` (16 min) are in this folder on the author's computer but kept out of git because of their size. Share them by link: _add links here_.

The scripts in `tools/` rebuild the report, figures and decks (`python tools/build_report.py`, `python tools/build_academic_deck.py`).
