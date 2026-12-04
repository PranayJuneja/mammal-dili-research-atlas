# Repository review, 2 December 2026

The reviewed submission worktree is based on Git revision `cfca6df` and contains local revisions. The public branch and the revised submission package represent different states. This is a computational review.

## Numerical replay

All 31,356 frozen prediction rows across the five locked sets reconciled to cohort identities and outcomes. All 19 G3 and 18 G4 artifact hashes verified. Recalculation from saved predictions reproduced every paired estimate and all 14,000 saved complete-group bootstrap draws (2,000 per analysis, absolute tolerance 1e-13). The post-hoc refit was checked from its saved predictions. No model was refitted for this audit.

| Comparison | Change in AUROC, expanded minus conventional | 95% interval |
| --- | ---: | --- |
| Primary, 675 development drugs | −0.0804 | −0.1142 to −0.0420 |
| vMost versus vNo | −0.0758 | −0.1180 to −0.0402 |
| Stratified random split | −0.0658 | −0.0937 to −0.0358 |
| Class-balanced fit | −0.0778 | −0.1114 to −0.0392 |
| Release-era transport, 134 drugs | −0.0293 | −0.1093 to +0.0467 |
| Post-hoc largest-group exclusion, refitted models | −0.0839 | −0.1240 to −0.0464 |
| Post-hoc largest-group exclusion, frozen predictions | −0.0771 | −0.1172 to −0.0379 |

The intervals condition on the saved fitted predictions. Training and tuning variation remains a separate question. The 809 stored vectors and 41 independent repeats passed numerical QC. The maximum absolute repeat difference was 4.47e-8. The local cache lacks the original checkpoint snapshot required for a fresh extraction. Independent recalculation of the Tanimoto diagnostic found zero overlapping chemical groups across the 25 primary train/test splits. Twenty-three of 134 release-era drugs nevertheless shared a ring scaffold with development.

## Provenance and corrections

The August G5 verdict binds the original report manifest. Its recorded download-manifest digest is `690d8c3755bdac68ba2654bf6391e18288c03e6efc68b5c637cc220248dd6f2c`. The historical Windows checkout of commit `7a381a9` gives `55ebc92c5810ec22e5b86de9894c142f9be784c769d56461e2354fb14a830c10`. All 16 entries in that historical inventory match their individual file checksums after accounting for working-tree line endings. The checksum of the inventory file itself remains unreconciled. The underlying statistical outputs replay independently.

- The FDA input now requires its original byte digest. Fitting enforces the analysis configuration used by the lock. Reporting checks the governance record and the complete prediction companion inventory before reading results. The byte conventions needed for checked-out files are explicit.
- Four duplicate-parent records previously allowed reviewers to infer label agreement from eligibility decisions. The regenerated packet masks those dispositions. It covers 982 unique rows, with 755 in the priority queue. Creating a packet at an existing destination now preserves any returned decisions.
- Fresh reporting distinguishes shared threshold-selection rules from fitted thresholds, explains the conditional interval, and reports that only 134 of 300 source additions were eligible for transport evaluation. Repeated report generation yielded matching hashes for all 20 current report companions and all 20 download entries. The current workspace report manifest SHA-256 is `89d4066bf2919ca521ee1f8e666df1666518fc58044ca254680576ef32fa5f15` and its download manifest SHA-256 is `cf1d6c01f729a98cddb7908a80112a32185226f152e7903d0e355307c4add906`. The source-only archive has a reduced download inventory.
- The atlas labels the revised materials as drafts, shows available downloads, and supports keyboard and narrow-screen use. The corrected manuscript, supplement and cover letter were compiled and visually reviewed. The manuscript now points to the protocol-disposition table S7.
- The release builder uses explicit file inventories. The earlier source-only ZIP included 41 FDA identifiers in embedding-QC metadata and source-specific identifiers in tests. The conditional builder previously copied the interim directory including PubChem caches. Source-only archives now omit those files, and both modes exclude upstream response caches and reviewer correspondence. ZIP checksums and download inventory refer to the files in each distribution.
- A future experiment could compare the MAMMAL block with a pre-specified, dimension- and norm-matched random feature block under identical folds. This would test how much of the observed change can occur from adding 768 dimensions alone. It was not run in this study.

## Local verification

The full verification command passed 69 chemistry-environment tests, one PyTorch pooling test, Ruff, TypeScript, ESLint, seven frontend tests, a production Next.js build and the tracked-diff whitespace check. Chromium checks covered desktop and 360 px mobile layouts, keyboard navigation, glossary search and downloads. Two fresh Git checkout tests, one with automatic line-ending conversion enabled and one disabled, reproduced the same bytes for all 86 sampled provenance and report files.

## Submission status

Qualified independent molecular curation remains outstanding (0 of 982 authenticated decisions), along with exact signed amendment wording, the biostatistician's dependence-aware sensitivity, field-level redistribution clearance, and independent replay of a final deposited release. The local source-only archive supports aggregate inspection. The historical G5 document has been preserved.

[Manuscript checklist](../../manuscript/SUBMISSION_CHECKLIST.md) · [Original G5 verdict](../gates/g5-validator.md) · [Reproduction guide](../../REPRODUCING.md)
