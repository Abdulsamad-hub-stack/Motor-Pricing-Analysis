# Motor Portfolio Pricing Analysis

An independent project pricing a French motor third-party liability portfolio (677,991 policies, 358k policy-years) by modelling claim frequency and severity separately, then combining them into an expected cost per policy — the same approach used in real motor insurance pricing.

**[Read the two-page underwriting note (PDF)](./output/Motor_Pricing_Underwriting_Note.pdf)** — the summary of findings and appetite recommendation, written for a non-technical reader.

## Headline findings

- **Bonus-malus (prior claims history) is the dominant rating factor** — policies at the worst band run at 5.5–6.2× the baseline claim frequency, roughly double the spread of every other factor.
- **Vehicle age has a non-monotonic effect** — frequency peaks at 6–10 years then falls, with vehicles 16+ years old the *safest* band in the book, contradicting the intuitive assumption that older cars are riskier.
- **Severity is far harder to explain than frequency** — most rating factors are not statistically significant predictors of claim size, a genuine feature of motor risk (how often you crash is predictable; how expensive the crash is, isn't) rather than a modelling weakness.
- **A narrow, identifiable segment drives disproportionate cost** — the worst-performing 10% of the book is dominated by young drivers with poor claims history in dense urban areas, supporting targeted pricing over blanket exclusions.

## Method

1. **Data cleaning** — investigated and resolved a data-quality issue in the exposure field (1,224 policies with impossible values), and validated an outlier claims policy before deciding not to alter it. Every decision logged with reasoning.
2. **Exploratory analysis** — ranked all seven rating factors by exposure-weighted claim frequency.
3. **Frequency model** — Poisson GLM with a log-exposure offset.
4. **Severity model** — Gamma GLM, with claims capped at €100,000 after finding 0.16% of claims carried 24.5% of total value.
5. **Pricing and segmentation** — combined frequency × severity into expected cost per policy, segmented into deciles, and profiled the highest-risk segment.

## Repository structure

```
notebooks/    01_explore.ipynb — full analysis, runnable top to bottom
src/          rda.py — custom parser for the source R data files (no R installation needed)
data/         raw .rda source files (converted CSVs are regenerated locally, not committed)
notes/        decisions.txt — a running log of every data-quality and modelling judgement call made
output/       the underwriting note (final deliverable)
```

## Reproducing this

```
pip install -r requirements.txt
python src/rda.py data/freMTPL2freq.rda data/freMTPL2freq.csv
python src/rda.py data/freMTPL2sev.rda data/freMTPL2sev.csv
```

Then open `notebooks/01_explore.ipynb`.

## Data source

[freMTPL2](https://github.com/dutangc/CASdatasets), a public French motor insurance dataset, ~2011–2013.

## Author

Abdulsamad Sawo — [LinkedIn](https://www.linkedin.com/in/abdulsamad-sawo-9a7b09329/)
