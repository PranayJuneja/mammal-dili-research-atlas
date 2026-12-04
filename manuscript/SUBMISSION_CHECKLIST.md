# Submission checklist

## Blocking author confirmations

- [x] Pranay Juneja confirmed spelling, first authorship and corresponding-author role; ORCID `0009-0006-1320-8283` and `pj@pranayjuneja.com` inserted.
- [x] Verified Shivaraj Gowda's exact spelling against ORCID `0000-0003-0383-2921`; authorship, order and manuscript approval are recorded as confirmed.
- [x] Inserted the author-supplied institutional affiliations for Malabar Medical College Hospital and Research Centre, Kozhikode, Kerala, India.
- [x] Inserted `drshivaraj@yahoo.com` and ORCID `0000-0003-0383-2921`; both authors' contact/ORCID metadata are complete.
- [x] Drafted conservative CRediT contributions from the author-supplied contribution account; Shivaraj should verify his listed roles before submission.
- [x] Inserted the supplied no-competing-interest declaration and self-funding statement.
- [x] Recorded that both authors approved the manuscript, authorship order and publication.

## Governance and curation

- [x] Inserted IEC approval no. `MMCH&RC/IEC/2026/Jul/KAA/62`, dated 10 August 2026.
- [x] Separated the 10 August original approval from the project-owner-reported 13 August amendment dispositions; no signed wording has been inferred.
- [ ] Transcribe the exact institutional disposition language for PA-01, PA-02 and PA-03 from the signed/redacted 13 August records.
- [x] Generated a label-free molecular-curation packet covering all 982 unique rows (809 provisionally eligible and 173 provisionally excluded), with manifest, priority queue and reviewer attestation.
- [ ] Obtain a qualified independent review decision for 982/982 rows with zero missing/duplicate decisions and signed qualification, independence and blinding attestations; rerun the complete pipeline if any molecular decision changes.
- [ ] Confirm that no personal, confidential or restricted governance evidence enters the public archive.

## Reproducibility archive

- [ ] Create a clean release from the completed branch, excluding local browser profiles, caches, model weights and private governance evidence.
- [x] Added `REPRODUCIBILITY_ARCHIVE_PLAN.md` with a whitelist, data-rights review, two reproduction routes, DOI workflow and final acceptance test.
- [x] Added a field-level redistribution table, fail-closed release builder, aligned `.zenodo.json` metadata and a checksummed source-only predeposit archive; it is explicitly not the final DOI deposit.
- [x] Added the author-selected MIT licence.
- [x] Added `CITATION.cff` with both authors, emails, ORCIDs and the public GitHub repository URL.
- [ ] Include code, environment locks, configurations, protocol/amendments, cohort/group/fold records, predictions, tuning records, bootstrap arrays, results and validation reports needed to reproduce the paper.
- [ ] Confirm redistribution rights for each data field; otherwise provide a source-reconstruction script and permitted identifiers.
- [ ] Deposit the release in Zenodo or another DOI-minting repository.
- [x] Replaced repository-URL placeholders in the manuscript and cover letter with `https://github.com/PranayJuneja/mammal-dili-research-atlas`.
- [ ] Mint the archival DOI, then insert the exact resolving DOI in `CITATION.cff`, manuscript, supplement, cover letter and release metadata.
- [ ] Confirm that a third party can reproduce conclusions without registration, login or non-open licensing barriers, as required by Journal of Cheminformatics.

## Scientific/reporting checks

- [x] Primary result uses paired D-minus-B AUROC and whole-group bootstrap interval.
- [x] Legacy `pr_auroc` is reported as average precision.
- [x] Reader-facing text states that scikit-learn average precision is not trapezoidal precision-recall curve area.
- [x] Added a protocol-analysis disposition table covering every planned analysis, including the generated sensitivity-prioritised threshold output.
- [x] Reframed the tested feature as a frozen mean-pooled MAMMAL representation and distinguished it from MAMMAL's task-specific fine-tuning regime.
- [x] Added-drug analysis is described as exploratory release-era transport, not external/prospective validation.
- [x] The +0.03 value is described as protocol-defined and not clinically validated.
- [x] The 277 error rows are distinguished from 113 unique drugs.
- [x] Bootstrap coverage limitation and pretraining-overlap uncertainty are disclosed.
- [x] Dose/Rule-of-Two is not presented as a completed analysis.
- [x] No novelty/first-study claim is made.
- [x] Added and reported the outcome-free train-test Tanimoto separation diagnostic, including high-similarity bitset collisions and the cross-population acyclic-ID boundary.
- [x] Ran the post-hoc 69-drug largest-group full nested-CV refit and separately labelled frozen-OOF deletion as conditional evaluation contribution only.
- [x] Prepared a result-blinded, send-ready biostatistical consultation packet and response form; recorded honestly that no qualified recipient or dispatch evidence is currently available.
- [ ] Incorporate a biostatistician-approved dependence-aware post-hoc uncertainty sensitivity while preserving the locked complete-scaffold bootstrap as primary.
- [x] Completed and documented a current structured literature/novelty refresh on 14 August 2026; no first-study claim is made.
- [x] Verified every newly added bibliographic record against Crossref and a publisher, PubMed/PMC, JMLR, arXiv, Nature Crossmark, GitHub or Zenodo primary record as applicable.
- [x] Run one final independent numerical comparison between PDF tables/figures and locked machine-readable artifacts.

## Production

- [x] Resolved and removed every yellow author-confirmation box.
- [x] Compile `main.tex`, `supplement.tex` and `cover_letter.tex` without errors.
- [x] Check all citations, cross-references, fonts and figure labels in the PDFs.
- [x] Make a flat submission ZIP with `.tex`, `.bib`, `.bst`, `.cls` and any separate figure/data files requested by the journal.
- [x] Confirm abstract is no more than 350 words and contains a Scientific Contribution section of at most three sentences (298 words; two Scientific Contribution sentences in the current source).
- [x] Confirm figures meet current journal dimensions/resolution rules: all manuscript figures are native vector TikZ artwork sized within the A4 text block, with embedded fonts and no raster-resolution dependency.
- [ ] Prepare suggested reviewers only from verifiable institutional identities and with no conflicts.
