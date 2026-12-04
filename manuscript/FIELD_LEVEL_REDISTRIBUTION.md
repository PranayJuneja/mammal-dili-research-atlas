# Field-level redistribution decision

Status: **release hold — source-field rights confirmation required**\
Decision date: 14 August 2026\
Machine-readable companion: `../audit/release/redistribution_decisions.csv`

## Decision

The project may publicly release its MIT-licensed source code, author-controlled documentation, aggregate results, redacted non-confidential audit records and dependency metadata. It must not yet deposit the complete outcome-bearing replay bundle.

The FDA describes DILIrank 2.0 as publicly available and provides a direct download, but the dataset page reviewed on 14 August 2026 did not state an explicit redistribution licence. PubChem permits downloads and makes much information available without cost, but expressly warns that contributor-level licensing and copyright can vary. Public availability is therefore not treated as blanket authority to relicense or bulk redistribute every source field.

Until a written author/institutional rights determination is recorded:

- exclude the raw/parsed DILIrank tables, outcome-bearing cohort tables and outcome-bearing prediction rows from a DOI deposit;
- exclude PubChem response caches and contributor-supplied assertions;
- release source URLs, acquisition dates, source hashes, stable identifiers where permitted, and deterministic reconstruction commands;
- do not represent third-party content as covered by this project's MIT licence.

## Clear dependency decisions

- The pinned MAMMAL model card and upstream code repository identify Apache-2.0. The archive should reference the 1.84 GB checkpoint by model ID, revision and hashes rather than duplicate its weights. Derived frozen representations remain conditional because their rows correspond to the source molecular records.
- RDKit is BSD-3-Clause. The archive should cite installed release 2026.03.5 using version DOI `10.5281/zenodo.21741729` and rely on environment locks instead of redistributing binaries.
- Project code and tests are MIT-licensed. Signed ethics records, signatures, private correspondence, browser state, credentials and machine-specific caches are always excluded.

## Approval needed to lift the hold

The corresponding author or institution must provide a dated reference that answers, field by field:

1. whether FDA DILIrank identifiers, names, concern categories, severity and label-section fields may be redistributed;
2. which selected PubChem fields are PubChem-generated or otherwise redistributable with provenance;
3. whether derived structures, fingerprints, embeddings, folds, outcome-bearing predictions and bootstrap arrays may be deposited;
4. what attribution, notices or share-alike terms apply.

If the answer is negative or uncertain, the final DOI archive must use the reconstruction-only route and clearly disclose that a no-login source download is required. The builder reads two explicit file lists in `audit/release/`. The default archive includes aggregate results. Its download inventory reflects the files actually shipped. A conditional build additionally requires a reference covering every field and file in the conditional list. Upstream response caches, reviewer decisions, signatures and correspondence are excluded from both lists.

## Declaration alignment

The release metadata must use exactly these author-supplied statements:

- Funding: no external grant funding; Pranay Juneja personally funded computational resources and other direct research costs; no external funder had a role in design, processing, analysis, interpretation, manuscript preparation or the decision to submit.
- Competing interests: the authors declare no financial or non-financial competing interests.

As of the live check on 14 August 2026, the GitHub `main` branch still carried the older public addendum saying these declarations were unavailable. The revised public addendum includes the author-supplied funding and conflict declarations.
