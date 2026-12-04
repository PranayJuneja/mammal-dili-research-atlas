# DOI minting handoff

Status: awaiting final validated release and authenticated archive deposit.

Use the existing public repository: `https://github.com/PranayJuneja/mammal-dili-research-atlas`. A second GitHub profile or duplicate repository is not required.

## Release sequence

1. Complete every local validation gate and resolve or explicitly retain each external submission hold.
2. Build the whitelist-based archive described in `REPRODUCIBILITY_ARCHIVE_PLAN.md`.
3. Verify data-field redistribution rights, remove private governance records and local/browser/cache state, and generate checksums.
4. Tag the exact validated source revision (proposed tag: `v1.0.0-manuscript`).
5. Connect the existing GitHub repository to Zenodo or deposit the exact release in an equivalent DOI-minting archive using an authorised author account.
6. Confirm that the deposited files are downloadable without login and that the DOI resolves.
7. Record the release tag, Git commit, archive record URL, version DOI and concept DOI below.
8. Replace every `DOI pending` statement in manuscript/CFF/release metadata with the minted identifier, rebuild all PDFs and the submission ZIP, and rerun the placeholder scan.

## Returned archive metadata

- Git release/tag:
- Git commit SHA:
- Archive service:
- Archive record URL:
- Version DOI:
- Concept DOI, if supplied:
- Deposit date/time zone:
- Depositing author:
- Unauthenticated download check:
- DOI resolver check:

No DOI may be guessed, fabricated or presented as minted before the archive service returns it.

## Readiness evidence from 14 August 2026

- Existing public repository confirmed: `PranayJuneja/mammal-dili-research-atlas`; public, default branch `main`, no release or tag, live `main` at `cfca6df55e91ff7efe27713a84e9eb646365f7a1` when checked.
- GitHub CLI authentication is available for the repository owner, but no release was created because the candidate worktree is uncommitted and not final.
- A fail-closed archive builder now exists at `../scripts/build-submission-release.ps1`.
- The earlier v3--v8 control builds are superseded; v9 incorporates the remediated cache/bytecode exclusion, destination containment and the independently completed final numerical-verification checklist. The August control build was `.codex-local/release-staging/source-only-2026-08-14-v9.zip`; 166 staged files (165 checksum-manifest entries plus `SHA256SUMS.txt`); SHA-256 `e572732c37ac65c2213b43400df61a7f7e1981d516a85248fc830e2f42bf1bce`; explicitly `deposit_ready=false`. The builder found zero cache/bytecode entries and zero known machine-path byte sequences. This control archive predates only the addition of this audit sentence to the source handoff and is not a deposit candidate.
- Conditional data inclusion correctly refuses to run without a rights-approval reference.
- The field-level decision is recorded in `FIELD_LEVEL_REDISTRIBUTION.md` and `../audit/release/redistribution_decisions.csv`.
- `.zenodo.json` and `CITATION.cff` contain the real repository/authorship/licence metadata but intentionally contain no invented archive DOI.

Outstanding release holds: exact signed IEC amendment wording; qualified independent 982/982 molecular review; authenticated biostatistician method decision and executed sensitivity; source-field redistribution approval; a tagged final version and independent archive replay. The public draft includes the corrected funding and conflict declarations. Because a DOI identifies a specific immutable deposit, minting before those items would archive a knowingly incomplete submission package.

On 2 December 2026, the source-only build was revised to use an explicit file allowlist. Previous local ZIPs include an embedding-QC file with source identifiers. Use the current builder and verify the ZIP against its checksums before any distribution.
