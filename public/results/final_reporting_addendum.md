# Final reporting addendum

## Structured abstract

**Background:** We tested whether one prospectively frozen 768-dimensional, final-layer, all-attended-token mean-pooled MAMMAL representation adds drug-level DILI concern discrimination beyond conventional physicochemical descriptors and a chirality-aware Morgan fingerprint. **Methods:** DILIrank 2.0 drugs underwent rule-based structural curation and were divided into 675 original-list development drugs (471 concern events; 204 non-events) and 134 added-drug release-era transport records (44 events; 90 non-events), and evaluated with five repeats of nested scaffold-grouped cross-validation. The primary estimand was the mean of the five paired repeat-level AUROC differences for Model D minus Model B. The 95% percentile interval used 2,000 complete-group resamples of frozen out-of-fold predictions and is conditional on those predictions. **Results:** Primary delta AUROC was -0.0804 (95% CI -0.1142 to -0.0420). All three completed prespecified development robustness analyses were negative. The untouched release-era estimate was -0.0293 (95% CI -0.1093 to 0.0467), so it did not support an improvement and remained uncertain. **Conclusion:** Under this exact checkpoint, prompt, mean-pooling rule, cohort, comparator, learner, and validation design, adding the frozen mean-pooled MAMMAL representation worsened development discrimination. The experiment did not test MAMMAL's published task-specific fine-tuning regime. This is a drug-level benchmark, not a patient-risk model or clinical recommendation.

## Outcome ascertainment

DILIrank 2.0 supplies regulatory/evidentiary drug-level concern categories. The public source describes its curation basis, but the locked source materials do not report predictor-aware assessor identities or whether upstream assessors were blinded to molecular predictors. Those details are therefore reported as unavailable, not silently assumed. Downstream feature generation and model development were outcome-controlled under the locked protocol.

## Governance and administrative declarations

- Ethics/governance: the original protocol received IEC approval no. `MMCH&RC/IEC/2026/Jul/KAA/62`, dated 2026-08-10. Public change-control records contain project-owner-reported post-proposal IEC dispositions for PA-01, PA-02, and PA-03 dated 2026-08-13, but the exact signed institutional disposition language is restricted and must be transcribed from the signed originals before submission.
- Funding: the authors report that the research received no external grant funding. Pranay Juneja personally funded computational resources and other direct research costs; no external funder had a role in design, processing, analysis, interpretation, manuscript preparation, or the decision to submit.
- Conflicts: the authors declare no financial or non-financial competing interests.
- Registration: no prospective study-registration identifier was supplied in the project record.
- Patient/public involvement: none was documented for this non-person, public-drug-record benchmark.
- Availability: public report outputs, checksums, code, configuration, and audit gates are included in this repository. FDA/PubChem and model assets remain subject to their source terms; raw private governance evidence is restricted.

## Population and predictor characteristics

| Population | Drugs | Events | Non-events | Chemical groups | Descriptor missing cells | Median MW | Median logP | Median TPSA | Median HBD | Median HBA | Median rotatable bonds | Median rings | Median charge | Median fraction Csp3 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Development/original list | 675 | 471 | 204 | 460 | 0 | 324.399 | 2.582 | 72.680 | 2 | 4 | 4 | 3 | 0 | 0.400 |
| Exploratory update/added drugs | 134 | 44 | 90 | 125 | 0 | 431.094 | 3.456 | 89.740 | 2 | 5 | 5 | 4 | 0 | 0.350 |

The update population is smaller, has a reversed class balance, and has higher median molecular weight, lipophilicity, polar surface area, acceptor count, rotatable-bond count, and ring count. Its estimate is therefore explicitly exploratory transport evidence.

## Analysis denominators

| Analysis | Unique drugs | Events | Non-events | Role |
|---|---:|---:|---:|---|
| Primary nested scaffold validation | 675 | 471 | 204 | Confirmatory |
| vMost versus vNo sensitivity | 382 | 178 | 204 | Prespecified robustness |
| Stratified random split | 675 | 471 | 204 | Optimistic robustness |
| Class-balanced learner | 675 | 471 | 204 | Prespecified robustness |
| Added-drug release-era transport | 134 | 44 | 90 | Exploratory |
| Largest-group exclusion, full nested-CV refit | 606 | 431 | 175 | Post-hoc model-building influence sensitivity |
| Largest-group exclusion, frozen-OOF deletion | 606 | 431 | 175 | Post-hoc conditional evaluation contribution only |

The false-negative audit contains **277 model-drug rows representing 113 unique drugs**. Repeated rows reflect different models; they are not 277 distinct drugs. The generated audit renders empty curation-warning fields as `none` and inapplicable active-moiety fields as `not applicable`. The frozen curation records retain the pending independent-review flag. Completed outcome-blinded review of all records has yet to be documented.

## Post-hoc chemical-separation and group-influence diagnostics

The outcome-free nearest-training Tanimoto diagnostic covered 3,375 development drug-repeat queries and all 134 release-era drugs. Development median similarity was 0.333; 20.8% were at least 0.50, and no chemical-group ID crossed any of the 25 outer train/test boundaries. Six rows from two unique drugs had an identical Morgan bitset to a training drug in a different group. Twenty-three release-era drugs shared a canonical ring scaffold with development; population-local acyclic cluster IDs were not compared.

The 69-drug largest group was then excluded post hoc. A complete five-repeat nested-CV refit on the remaining 606 drugs gave delta AUROC -0.0839 (95% complete-group sensitivity interval -0.1240 to -0.0464), versus the locked primary -0.0804. A separate no-refit deletion from frozen OOF predictions gave -0.0771 (-0.1172 to -0.0379) and is labelled conditional evaluation contribution only. The locked analysis and bootstrap remain primary.

## Model specification and export

The benchmark intentionally has no single deployable fitted model: predictions come from repeated outer-fold fits and the estimand compares out-of-fold representations. Exporting one fitted object would misrepresent the evaluated procedure. The complete reproducible specification is the locked Python implementation, fixed feature definitions, seven-value regularisation grid, deterministic seeds, fold assignments, tuning records, prediction manifests, and protocol/G3/G4 hashes. No clinical or production model is claimed.

## Manifest clarification

`report_manifest.json` inventories the full internally generated report companion set, including large curve tables retained in the reproducible workspace. `download_manifest.json` inventories the smaller public download bundle. The historical G5 verdict identifies the original August 2026 report and download manifests by SHA-256. The historical report manifest matches the verdict, and all 16 files listed in the committed historical download manifest match that manifest's member hashes. The committed historical download manifest itself has a different SHA-256 from the value recorded in the verdict. Use the regenerated report and download manifests to verify the current bundle.
