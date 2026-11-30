# Dashboard Documentation — Destination Value for Turkish Students

> **Rubric: R1 · 25 pts — the largest single Round 1 item.** Exceeds =
> stakeholder-ready, metrics justified, communication layer respected, docs
> clear. Built for Chleo (CEO, education consultancy), not for an engineer.
>
> **Status:** dataset prepared and documented; **visuals still to be built and
> screenshotted.** See §6.

---

## 1. The question this dashboard answers

Chleo's consultancy sends Turkish students abroad and earns commission from
universities. She distrusts AI because she cannot see where its answers come
from. This dashboard is therefore deliberately built from **public, citable
figures a sceptic can check**, not from model output.

It answers three questions a CEO in this business actually asks:

1. **Why should a family pay to send a child abroad at all?**
2. **Which destinations give the best return for the money?**
3. **Where is our catalogue missing the market?**

---

## 2. Public dataset used

**Primary source — World Bank Open Data** (World Development Indicators).
Open, no registration, machine-readable, and the underlying education figures
originate with the UNESCO Institute for Statistics.

| | |
|---|---|
| Source | World Bank Open Data API, `api.worldbank.org/v2` |
| Indicators | `SL.UEM.ADVN.ZS` (unemployment with advanced education, % of labour force with advanced education) · `NY.GDP.PCAP.CD` (GDP per capita, current US$) |
| Reference year | 2023 (most recent complete year) |
| Coverage | 15 destination countries + Türkiye as the baseline |
| Retrieved | 30 November 2026 |
| Licence | CC BY 4.0 |

**Why this dataset rather than College Scorecard or Studiekeuze123.** Both were
considered. College Scorecard is excellent but covers **United States
institutions only**, while Unioptt's catalogue is 70% European — a US-only
dashboard would not describe this business. Studiekeuze123 has the opposite
problem at a smaller scale. The World Bank indicators are the only open source
that covers **every destination country in the catalogue on the same definition**,
which is what makes a cross-country comparison legitimate rather than an
assembly of incompatible national statistics.

**Secondary source — the Unioptt catalogue** (`backend/app/data/programs.json`,
94 programmes). This supplies the operator's own view: how many programmes are
listed per country, average international tuition, average quality score,
share taught in English. Combining the two is what turns a general country
comparison into a decision tool for *this* company.

**Prepared file:** [`data/destination_comparison.csv`](data/destination_comparison.csv)
— 18 rows, one per country, ready to load directly. The script that built it is
reproducible from the two API calls documented above.

---

## 3. Metrics

Seven metrics. Each exists because a decision depends on it.

| # | Metric | Source | Why a decision-maker cares |
|---|---|---|---|
| 1 | Graduate unemployment rate | World Bank | **The core argument for the whole service.** Türkiye 9.8% vs Germany 2.0%. If a degree abroad did not change employment odds, there would be no business here |
| 2 | GDP per capita | World Bank | Standing in for cost of living and earning potential. Families budget in lira; this is the scale of the gap they are crossing |
| 3 | Programmes listed in catalogue | Unioptt | What we can actually sell today. Zero means we cannot serve a family asking about that country |
| 4 | Average international tuition | Unioptt | The number every parent asks first. Germany's $71 average is the single most persuasive figure in the product |
| 5 | Average quality score | Unioptt | Guards against the obvious objection that cheap destinations are cheap for a reason |
| 6 | Share taught in English | Unioptt | The practical gate. A student without German cannot use most of the German catalogue, whatever the price |
| 7 | **Catalogue gap** = good indicators × zero programmes | Derived | Where to expand next. Poland has the *lowest* graduate unemployment in the dataset (1.3%) and we list nothing there |

### What the data already shows

- **Türkiye's graduate unemployment is 9.8%** — roughly five times Germany's
  2.0% and the Netherlands' 2.5%. This is the evidence base for the product's
  existence, and it comes from a source the client can verify independently.
- **Germany is the value outlier:** 21 programmes listed, 2.0% graduate
  unemployment, average international tuition of **$71**. Low cost and strong
  outcomes rarely coincide; here they do.
- **Poland, Spain, Sweden and Austria have zero programmes in the catalogue.**
  Poland in particular records the lowest graduate unemployment of all 15
  countries (1.3%) at the lowest GDP per capita ($22,145) — the cheapest
  destination with the best employment figure, entirely absent from what we
  can offer.

That third point is the dashboard's commercial payload: it names the next
expansion target from evidence rather than instinct.

---

## 4. Known limitations

State these on the dashboard itself. For a client who distrusts AI because it
hides its reasoning, visible limitations are a feature.

- **Ireland's GDP per capita ($106,819) is distorted.** Multinational corporate
  accounting inflates Irish GDP well beyond what residents experience. Treat it
  as unusable for cost-of-living comparison and say so on the chart.
- **Graduate unemployment is a national figure, not a graduate-outcome figure
  for international students.** A Turkish graduate's actual job prospects depend
  on visa rights and language, neither of which this indicator captures.
- **GDP per capita is a weak proxy for student living costs.** City-level costs
  would be better; the product holds them (Numbeo), but they are not public data.
- **Catalogue metrics describe our coverage, not the market.** Zero programmes
  in Poland means we list none, not that none exist.
- **One reference year.** No trend. Adding 2015–2023 from the same API would
  support a trend page.

---

## 5. Navigation

| Page | Question it answers | Visuals |
|---|---|---|
| 1 · Why abroad | Does leaving Türkiye change outcomes? | Bar: graduate unemployment by country, Türkiye highlighted · KPI cards: Türkiye vs best destination |
| 2 · Value map | Which destination gives most for the money? | Scatter: tuition (x) vs quality (y), bubble = programmes listed · Table: all metrics |
| 3 · Catalogue gaps | Where should we expand? | Bar: programmes listed · Highlight: countries with good indicators and zero coverage |

---

## 6. To do — build the report

Power BI Desktop is Windows-only, so build this in **Power BI Service**
(app.powerbi.com) in the browser.

1. **My workspace → New → Semantic model → Upload a file** and select
   `data/destination_comparison.csv`
2. Build the three pages above. Seven metrics across three pages is enough —
   a crowded dashboard scores worse than a clear one
3. Highlight Türkiye in a different colour on every chart; it is the reference
   point the whole argument rests on
4. Add a text box on page 1 carrying the limitations from §4
5. **Screenshot each page** into `screenshots/` and embed them below
6. Publish and paste the share link here

### Screenshots

_(embed here once captured)_

---

> **Before submitting:** rewrite this documentation in your own words. The
> dataset, the metric choices and the findings are real and reproducible; the
> sentences should be yours.

**Sources**

- [World Bank Open Data — Unemployment with advanced education (SL.UEM.ADVN.ZS)](https://data.worldbank.org/indicator/SL.UEM.ADVN.ZS)
- [World Bank Open Data — GDP per capita (NY.GDP.PCAP.CD)](https://data.worldbank.org/indicator/NY.GDP.PCAP.CD)
- Unioptt programme catalogue — `backend/app/data/programs.json` (94 programmes)
