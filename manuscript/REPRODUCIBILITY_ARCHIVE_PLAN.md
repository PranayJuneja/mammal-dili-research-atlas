# Journal of Cheminformatics reproducibility archive plan

## Submission objective

Create one permanent, DOI-minting release from which an independent third party can either:

1. rebuild the study from permitted source records through structure curation, feature generation, grouped validation and reporting; or
2. replay every manuscript number from archived frozen features, fold assignments, predictions and bootstrap arrays.

The Journal of Cheminformatics asks for reproducibility that extends beyond sharing selected scripts. Its editorial guidance specifically emphasises complete workflows, an explicit open-source licence, installation documentation, straightforward installation, readable/linted code and permanent external archiving through services such as Zenodo or Figshare.

Primary guidance:

- https://link.springer.com/journal/13321/submission-guidelines/research
- https://doi.org/10.1186/s13321-023-00730-y
- https://doi.org/10.1186/s13321-023-00798-6

## Current readiness audit

Already present:

- versioned Python source, tests and command-line pipeline;
- locked analysis, curation, embedding, fold and seed configurations;
- chemistry and MAMMAL environment locks;
- protocol, amendments, interpretation rules and gate reports;
- fold/group assignments, out-of-fold predictions and tuning records;
- complete-group bootstrap arrays and result manifests;
- manuscript result companions and TRIPOD+AI applicability records;
- `README.md` and `REPRODUCING.md`.

Completed metadata and licensing:

- the author-selected MIT licence has been added;
- `CITATION.cff` contains both authors, emails and ORCIDs;
- Shivaraj Gowda's email and ORCID have been verified and inserted;
- IEC approval no. `MMCH&RC/IEC/2026/Jul/KAA/62`, dated 10 August 2026, has been inserted.
- a field-level redistribution decision table and fail-closed staging script have been added;
- a source-only predeposit archive has passed secret/absolute-path scanning and checksum generation, but is explicitly not deposit-ready;
- Zenodo and CFF metadata use the existing public repository and aligned author-supplied funding/conflict declarations.

Still required before submission:

- obtain a dated author/institutional determination for the source and derived molecular fields currently marked `HOLD` or `CONDITIONAL`;
- create a whitelist-based archive rather than archiving the working directory;
- conduct a clean-room reproduction on a fresh machine or isolated environment;
- create a public release and mint a permanent DOI;
- insert the DOI and repository URL into the manuscript, supplement and cover letter.

## Whitelist for the public deposit

Include:

- `README.md`, `REPRODUCING.md`, the selected `LICENSE` and `CITATION.cff`;
- `src/mammal_dili/`, `scripts/`, `configs/`, `environment/`, `pyproject.toml` and required lock files;
- protocol and statistical documents in `docs/`;
- non-confidential gate, amendment and QC reports in `audit/`;
- the eligible cohort table or deterministic source-reconstruction inputs, subject to redistribution rights;
- conventional features and frozen mean-pooled MAMMAL representations if the applicable source/model terms permit redistribution;
- development and update group assignments and every outer-fold assignment;
- out-of-fold and update predictions, tuning selections, convergence records and manifests;
- all five primary/sensitivity bootstrap arrays;
- machine-readable model metrics, calibration, ROC/precision--recall data, study-flow counts and error-audit summaries;
- final manuscript sources, bibliography, PDFs and the supplementary information.

Explicitly exclude:

- `.venv-*`, `node_modules`, `.next`, caches and temporary build files;
- downloaded MAMMAL model weights unless their licence explicitly permits redistribution;
- browser profiles, histories and caches under `artifacts/visual/`;
- signed IEC letters, signatures, personal contact records and other private governance files;
- access tokens, credentials, local absolute paths and machine-specific browser/runtime state.

## Data-rights decision

Prepare a field-level redistribution table with one row per released data field and columns for source, licence/terms, transformation, redistribution decision and citation. If raw DILIrank/FDA or PubChem fields cannot be redistributed, archive stable identifiers, source URLs, acquisition dates, hashes and a deterministic reconstruction command. Do not imply that third-party source material is relicensed by this project.

For the MAMMAL checkpoint, record the model identifier, exact revision, tokenizer/model hashes and original licence. Prefer permitting users to download the checkpoint from its authoritative host rather than placing model weights in the archive. If derived embeddings are released, document why that redistribution is allowed.

## Two reproducibility routes

### Route A: complete rebuild

1. Create the chemistry and MAMMAL environments from the pinned lock files.
2. Acquire source records using the versioned acquisition code and verify source hashes.
3. Rebuild standardised structures and the eligible cohort.
4. Validate the three archived 20-structure pilot outputs and their manifests under PA-03.
5. Generate conventional and MAMMAL features.
6. Recreate chemical groups and nested folds.
7. Fit all frozen model/repeat definitions.
8. Recreate bootstrap arrays, supporting metrics, reports and figures.
9. Compare generated hashes with the release manifest.

### Route B: numerical replay

1. Install the lightweight chemistry/statistics environment.
2. Verify archived feature, fold, prediction and bootstrap hashes.
3. Recalculate every table/figure value from the frozen artifacts.
4. Run all statistics, leakage, protocol and reporting tests.
5. Produce a machine-readable comparison against the manuscript values.

Route B is useful for reviewers who cannot download or execute the full foundation model, but it should complement rather than replace Route A.

## Release and DOI workflow

1. Confirm the completed author, ethics, licence and citation metadata against the final submission forms.
2. Build a clean staging directory using the whitelist above.
3. Scan the staging directory for secrets, private documents, absolute local paths and browser artifacts.
4. Test both reproduction routes from the staging directory on a clean environment.
5. Generate `SHA256SUMS.txt` covering every deposited file.
6. Tag a release such as `v1.0.0-manuscript` in the public source repository.
7. Connect the repository to Zenodo and archive that exact release, or upload the release to an equivalent DOI-minting repository.
8. Reserve or mint the DOI, then update all manuscript availability statements and citation metadata.
9. Rebuild the PDFs and submission ZIP; verify that the DOI resolves and that an unauthenticated reader can download every promised public artifact.

## Final acceptance test

The archive is ready only when a third party, starting from its landing page and without private communication, can identify the exact release, install the required environments, reconstruct permitted inputs, rerun or replay the complete analysis, reproduce the manuscript's primary and supporting results, and understand every excluded or externally governed dependency.
