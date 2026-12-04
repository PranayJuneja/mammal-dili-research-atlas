# Manuscript package

This directory contains the submission-oriented LaTeX manuscript for the completed MAMMAL--DILIrank benchmark.

## Files

- `main.tex` / `main.pdf`: full Journal of Cheminformatics research-article draft.
- `supplement.tex` / `supplement.pdf`: representation contract, repeat results, cohort accounting and audit qualifications.
- `cover_letter.tex` / `cover_letter.pdf`: target-journal cover-letter draft.
- `references.bib`: checked working bibliography.
- `JOURNAL_STRATEGY.md`: ranked venue analysis based on current official journal guidance.
- `LITERATURE_REFRESH_AUDIT.md`: dated source/metadata/claim audit for the 2026 foundation-model and DILI reviews, modern molecular OOD work, CV inference and the exact RDKit release.
- `REPRODUCIBILITY_ARCHIVE_PLAN.md`: whitelist-based public archive, data-rights, clean-room replay and DOI workflow for Journal of Cheminformatics.
- `SUBMISSION_CHECKLIST.md`: blocking author, archive and governance tasks.


## Build

Place `sn-jnl.cls` and `sn-basic.bst` from the official Springer Nature LaTeX author template in this directory. The PDFs were built using template v3.1 (December 2024). [Publisher’s LaTeX author resources](https://www.springernature.com/gp/authors/campaigns/latex-author-support)

Then compile from this directory:

```powershell
tectonic main.tex --keep-intermediates
tectonic supplement.tex --keep-intermediates
tectonic cover_letter.tex --keep-intermediates
```

The local build used Tectonic 0.17.0. The review PDFs explicitly use A4 paper with an 18--19 mm reader-facing margin and compact float spacing. Springer Nature currently compiles submissions with pdfLaTeX/TeX Live; a final submission ZIP should keep all manuscript source files in one directory and should be test-compiled with pdfLaTeX if available.

## Numerical source of truth

The manuscript numbers come from:

- `../public/results/research_summary.json`
- `../public/results/model_performance.csv`
- `../public/results/model_metric_uncertainty.csv`
- `../public/results/sensitivity_analyses.csv`
- `../artifacts/report/repeat_stability.csv`
- `../audit/gates/g5-validator.md`

The hash-locked machine-readable artifacts, rather than rounded manuscript text, remain authoritative.

## Important status

This is a complete scientific draft, but it is intentionally **not submission-authorised**. The 10 August 2026 original IEC approval is now separated from the project-owner-reported 13 August amendment dispositions, but exact signed institutional wording for those dispositions remains restricted and must be transcribed before submission. A label-free 982-row molecular-curation packet has been generated; qualified independent review of all 982 rows is still outstanding. The outcome-free Tanimoto diagnostic and the post-hoc 69-drug-group influence analyses are complete and independently validated. The public GitHub URL is inserted, while DOI minting, field-level redistribution review, clean-room reproduction, and authenticated biostatistician input on dependence-aware uncertainty remain open. The send-ready statistical request is deliberately result-blinded, but no qualified recipient is identified in the repository and no outreach or approval is claimed.
