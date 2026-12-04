# Post-hoc outcome-free train--test Tanimoto diagnostic

Status: complete. This diagnostic was specified after the primary results were known. It uses only locked Morgan fingerprints, drug identifiers, chemical-group identifiers and outer-fold assignments; it does not read outcome labels, predictions or performance values.

For each query drug, the diagnostic calculates the maximum binary Tanimoto similarity to the corresponding training set. The development calculation is repeated for every drug in each of five outer-fold repeats (3375 query--repeat rows). The release-era calculation compares each of the 134 held-out added drugs with all 675 development drugs. This quantifies chemical proximity; it is not an external-validation claim and does not establish absence from MAMMAL pretraining.

| Population | Query rows | Mean | Median | Q90 | Q95 | Maximum | $\geq$0.50 | $\geq$0.70 | $\geq$0.85 | Exact fingerprint |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Development outer test versus its training fold | 3375 | 0.370 | 0.333 | 0.568 | 0.630 | 1.000 | 20.8% | 2.2% | 0.4% | 0.2% |
| Release-era drugs versus all development drugs | 134 | 0.312 | 0.262 | 0.471 | 0.558 | 0.831 | 9.7% | 2.2% | 0.0% | 0.0% |

Across all 25 development outer splits, the number of chemical-group identifiers present in both training and test was **0**. A zero value confirms implementation of the locked group boundary; the Tanimoto distribution still shows how similar different groups can be.

The maximum development value of 1.000 comprises **6 query--repeat rows from 2 unique query drugs**. These are collisions under the locked 2,048-bit Morgan representation across different group identifiers, not proof of identical curated parent structures. In the release-era cohort, **23/134 drugs** had a ring-scaffold identifier also present in development, and the nearest training drug was in that same ring-scaffold for **17** rows. Acyclic clusters were built independently within each population and have local ordinal IDs, so their IDs are deliberately not compared across populations; acyclic proximity is represented only by the direct Tanimoto values. This reinforces that release-era transport is not scaffold-novel external validation.

Machine-readable row-level results and exact source hashes are recorded in the accompanying post-hoc artifact and manifest. No outcome column is present in that artifact.
