# Journal strategy for the MAMMAL--DILIrank benchmark

Checked against official journal pages on 14 August 2026. Journal policies, charges and metrics can change; recheck immediately before submission.

## Recommended submission order

### 1. Journal of Cheminformatics — strongest conceptual fit if the archive is complete

Why it fits: the paper is fundamentally about molecular representation, QSAR-style benchmarking, chemical structure encodings, data mining and reproducible cheminformatics. The journal explicitly covers chemical structure representations, molecular modelling, QSAR and data mining. Its Research format is unusually welcoming to the paper's real contribution: a rigorous, reproducible benchmark that corrects an assumption about incremental representation value.

Critical constraint: the journal says it will publish only work that is entirely reproducible by third parties. Required datasets, software and algorithms must be openly accessible without registration/login, with open licences; source code is required. A DOI archive containing folds, predictions, tuning records, bootstrap arrays and redistributable cohort data is therefore a submission blocker, not an optional extra.

Format used in `main.tex`: Springer Nature LaTeX, abstract under 350 words, an explicit `Scientific Contribution` subsection within the abstract, 3--10 keywords, standard Introduction/Methods/Results/Discussion/Conclusions, and all required declarations.

Cost consideration: the official page currently lists a fully open-access APC of GBP 1,690 / USD 2,390 / EUR 1,990, subject to tax, institutional agreements and waiver/discount decisions.

Official guidance:

- https://link.springer.com/journal/13321/aims-and-scope
- https://link.springer.com/journal/13321/submission-guidelines/research
- https://link.springer.com/journal/13321/submission-guidelines

### 2. Computational Toxicology — most realistic toxicology-first venue

Why it fits: the official scope explicitly includes computational approaches for toxicological evaluation and safety assessment, prediction of toxicity, pharmaceuticals, big-data analysis and model evaluation/validation. The DILI endpoint and the paper's emphasis on validation discipline should be immediately legible to its readership.

Strategic advantage: this venue may value the endpoint-specific safety lesson more directly than a general cheminformatics journal, and a carefully framed negative benchmark is less dependent on claiming a new algorithm. If the Journal of Cheminformatics open-archive/licensing requirement cannot be satisfied immediately, this is the practical first-choice alternative.

Manuscript adaptation: retain the main scientific content but use the Elsevier article template, move the toxicology impact higher in the abstract/discussion, and prepare highlights and a graphical abstract if requested by the live guide for authors.

Official scope:

- https://www.sciencedirect.com/journal/computational-toxicology

### 3. Toxicological Sciences — high-credibility, broad toxicology target

Why it fits: its current scope includes Computational Toxicology and Databases, Emerging Technologies/Methods/Models, Organ-Specific Toxicology, and Regulatory Science/Risk Assessment. The official guidance encourages public data/code repositories and accepts a streamlined first submission in a common readable format.

Required adaptation: add an Impact Statement at the end of the abstract; keep the abstract at or below 250 words, Introduction at or below 750 words, and Discussion at or below 1,500 words. Use the conventional Materials and Methods / Results / Discussion order. The current manuscript is longer and would need a targeted compression pass.

Cost consideration: the official June 2025 manuscript-preparation page states no page or submission fees; open-access licensing is a separate option.

Official guidance:

- https://academic.oup.com/toxsci/pages/Manuscript_Preparation_Guidelines
- https://academic.oup.com/toxsci/pages/About

### 4. Journal of Chemical Information and Modeling — prestigious but a deliberate stretch

Why it fits: JCIM covers chemical informatics, molecular modelling, machine learning on chemical and biological data, drug discovery and toxicology-related molecular analysis. It accepts TeX/LaTeX and requires a cover letter plus a data-availability statement.

Why it is risky: the journal's own editorial guidance says models for known endpoints or older datasets that show no advantage are less likely to succeed, while provocative papers that reject paradigms must be very well grounded and offer a constructive path forward. A submission would need to foreground general benchmark methodology, prospective freezing, leakage control and actionable evaluation recommendations—not merely the DILI result. The manuscript should be compressed to the current article-length expectation and supplied with a strong TOC graphic.

Official guidance:

- https://researcher-resources.acs.org/publish/author_guidelines?coden=jcisd8

### 5. npj Drug Discovery — ambitious reach option

Why it fits: the journal publishes computational drug-discovery research, accepts compiled LaTeX PDFs at initial submission, and places strong emphasis on data/code availability and reproducible computational methods.

Why it is ambitious: editorial triage prioritises novelty and broad significance; a single-endpoint negative representation benchmark may be judged specialist unless the paper convincingly changes evaluation practice across drug discovery. This becomes a stronger option after multi-endpoint prospective replication or an independently curated second dataset.

Official guidance:

- https://www.nature.com/npjdrugdiscov/for-authors-and-referees
- https://www.nature.com/npjdrugdiscov/for-authors-and-referees/submisions
- https://www.nature.com/npjdrugdiscov/for-authors-and-referees/about/editorial-policies/reporting-standards

## Recommended decision

Prepare the public reproducibility archive first. If it satisfies the Journal of Cheminformatics open-reproduction rule and the APC is feasible or waived, submit there with the current manuscript package. Otherwise submit a toxicology-focused adaptation to Computational Toxicology. Treat JCIM and npj Drug Discovery as reach venues, not as the default first submission.

## Framing that improves acceptance odds

- Lead with the incremental scientific question and prospective controls, not disappointment that the expanded model lost.
- State the negative effect numerically in the title/abstract and avoid euphemisms such as ``comparable performance.''
- Explain that MAMMAL-only performance above chance does not imply incremental value.
- Make the benchmark lesson general: strong baselines, identical folds, scaffold grouping, calibration, complete-group uncertainty and frozen representation contracts.
- Keep mechanistic explanations explicitly hypothetical.
- Do not claim first-in-field status until a current structured search establishes it.
- Do not call the update cohort external, prospective or scaffold-novel.
- Make the code/data archive reviewer-ready before submission, not after acceptance.

## Search summary

- Webcmd fetch-first attempt: DuckDuckGo HTML (returned an unusable 302 page), Bing result page, and direct official journal URLs. Several publisher pages returned redirects or empty extraction.
- Browser search/open fallback: official Springer Nature Journal of Cheminformatics pages; ACS JCIM author guidelines; Oxford Academic Toxicological Sciences pages; Elsevier Computational Toxicology page; Nature npj Drug Discovery author/reporting pages.
- Primary URLs fetched or opened: the official links listed under each journal above.
- Gap: exact APC waiver eligibility, institution-specific publishing agreements and current acceptance probability cannot be determined from public guidance and must be checked by the corresponding author/institution.
