# Literature refresh audit

Status: completed for the 14 August 2026 manuscript draft\
Scope: DILI machine learning, molecular foundation-model benchmarks, frozen molecular embeddings, molecular scaffold/OOD evaluation, cross-validation inference, and exact RDKit release citation

## Search and verification method

The refresh used title/DOI searches and direct DOI lookups. Bibliographic fields were checked against Crossref and then against a primary publisher, PubMed/PMC, JMLR, arXiv, Nature Crossmark, GitHub release, or Zenodo record as applicable. Search concepts included `DILI machine learning review`, `molecular property foundation model benchmark`, `pretrained molecular embedding ECFP benchmark`, `molecular out-of-distribution scaffold split`, `similarity leakage molecular split`, and `cross-validation confidence interval dependence model selection`.

This was a structured current-literature refresh, not a PRISMA systematic review. It cannot establish absence of an earlier MAMMAL--DILIrank experiment and is not used for a novelty-priority claim.

## Included records and controlled claims

| Record | Authoritative check | Manuscript use and boundary |
|---|---|---|
| Li et al., *JCTC* 2026, 22(10):4866-4887, DOI `10.1021/acs.jctc.5c02081` | ACS issue metadata and Crossref | Supports current foundation-era benchmark context: curation, stereochemistry, split definition and reproducibility remain important. It does not evaluate this MAMMAL extraction contract. |
| Evangelista et al., *J Med Chem* 2026, 69(13):14992-15008, DOI `10.1021/acs.jmedchem.5c02888` | ACS full record, PMC and Crossref | Supports DILI label-quality, imbalance, mechanistic/host-context and multimodal limitations. It does not validate the present endpoint or model. |
| Praski et al., arXiv:2508.06199v4, DOI `10.48550/arXiv.2508.06199` | arXiv v4 dated 23 February 2026 | Supports the narrowly worded observation that nearly all of 25 evaluated frozen-embedding models showed negligible/no improvement over ECFP across 25 datasets. Explicitly labelled a preprint and not a MAMMAL test. |
| Tossou et al., *JCIM* 2024, 64(3):697-711, DOI `10.1021/acs.jcim.3c01774` | ACS and Crossref | Supports deployment- and representation-dependent molecular OOD framing. It does not make this study's release-era set external or OOD. |
| Joeres et al., *Nature Communications* 2025, 16:3337, DOI `10.1038/s41467-025-58606-8` | Nature version of record and Crossmark | Supports similarity-aware leakage reduction and the need to align the similarity function/split with intended deployment. Crossmark reports the 2026 addendum `10.1038/s41467-025-67495-w`; the bibliography records it. |
| Fooladi et al., *JCIM* 2025, 65(19):9871-9891, DOI `10.1021/acs.jcim.5c00475` | ACS, PMC and Crossref | Supports the bounded claim that scaffold splits were among the least challenging of ten OOD splitters in that benchmark. This is not stated as a universal property of all scaffold splits. |
| Bengio and Grandvalet, *JMLR* 2004, 5:1089-1105 | JMLR version of record | Supports the impossibility of a universal unbiased K-fold CV variance estimator. |
| Cawley and Talbot, *JMLR* 2010, 11:2079-2107 | JMLR version of record | Supports treating model selection as part of the fitted procedure when evaluating performance. |
| Bates, Hastie and Tibshirani, *JASA* 2024, 119(546):1434-1445, DOI `10.1080/01621459.2023.2197686` | Publisher/DOI record, PubMed and Crossref | Supports cross-fold correlation and possible severe undercoverage of ordinary CV intervals, and motivates expert review. It is not asserted that the paper's nested-CV interval directly applies to paired grouped AUROC here. |
| RDKit contributors, release 2026.03.5, DOI `10.5281/zenodo.21741729` | Local `rdkit.__version__`, GitHub release API and Zenodo record 21741729 | Replaces the generic website citation with the exact software release used for conventional-feature execution. |

## Search outcome

The refreshed literature strengthens four boundaries already present in the study:

1. Foundation-model scale does not by itself establish incremental value over a strong fingerprint baseline.
2. Structure-only DILI concern classification is not patient-risk prediction and omits exposure and host susceptibility.
3. A named scaffold split does not establish chemical novelty; achieved similarity separation must be measured and interpreted against intended deployment.
4. The locked complete-group bootstrap does not comprehensively propagate model-building and repeated-CV dependence, so it remains primary while a separate expert-selected post-hoc sensitivity is requested.

No retrieved record justifies a claim that this is the first use of MAMMAL with DILIrank. The manuscript therefore continues to make no priority claim.

## Targeted corrections on 2 December 2026

The August search is retained as dated. The manuscript now cites version 5 of the Praski preprint, which expanded to 28 models and identified CheMeleon as the one model ranked above ECFP counts in the main comparison. Its external scaffold-based comparison was inconclusive. [Version 5](https://arxiv.org/abs/2508.06199v5)

The bibliography also corrects author names for the DILIrank, DILI benchmark and MAMMAL papers and credits the archived RDKit release creators. [DILIrank](https://doi.org/10.1016/j.drudis.2025.104485) · [DILI benchmark](https://doi.org/10.3390/ijms21062114) · [MAMMAL](https://doi.org/10.1038/s44386-026-00047-4) · [RDKit release](https://zenodo.org/records/21741729)
