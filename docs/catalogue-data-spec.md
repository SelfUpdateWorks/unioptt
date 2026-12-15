# Unioptt — programme data specification

**For:** anyone collecting programme records for the Unioptt catalogue
**Version:** 14 December 2026
**Current catalogue:** 394 programmes, 14 countries

Hand this document, plus `catalogue-template.csv`, to whoever is collecting.
It is written to be read without knowing the project.

---

## 0. The one rule that matters

**Every value must come from a page you can link to, or be left empty.**

An empty cell is a correct answer. A guess that looks plausible is the worst
possible outcome, because nothing downstream can tell it apart from a checked
fact. The product's entire claim is that each number carries a source, so:

- If a programme's page doesn't state the tuition, leave `base_tuition_international` empty — do not copy the figure from a similar programme.
- If you cannot find the deadline, leave it empty — do not write "usually July".
- Never average, round or "approximately" anything. Copy what the page says.
- If two pages disagree, use the university's own page and note the conflict.

Two columns make this enforceable and are **required on every row**:
`source_url` and `last_verified`.

---

## 1. Format

**CSV, UTF-8, comma-separated, one programme per row.** Use
`catalogue-template.csv` as the header row. Google Sheets exported as CSV is
fine.

- **Dates:** `YYYY-MM-DD` (e.g. `2026-12-14`). For application windows, the
  format the university uses is acceptable in `application_deadline_non_eu`.
- **Money:** plain numbers, no currency symbols, no thousands separators —
  `4000` not `€4,000`. State the currency in `tuition_currency`.
- **Lists:** separate with a semicolon — `IB;ABITUR;MATURA`
- **True/false:** `TRUE` / `FALSE`
- **Empty:** leave the cell blank. Not `N/A`, not `-`, not `unknown`.

---

## 2. Required columns

Nothing is usable without these seven.

| Column | Type | Example | Notes |
|---|---|---|---|
| `university` | text | `Politecnico di Milano` | Official English name |
| `program` | text | `Music and Acoustic Engineering` | Exactly as the university writes it |
| `country` | text | `Italy` | English country name |
| `city` | text | `Milan` | English city name |
| `language` | enum | `EN` | Language of instruction: `EN` `DE` `FR` `IT` `NL` `ES` |
| `source_url` | URL | `https://www.polimi.it/...` | **The university's own page.** Not a ranking site, not an agency, not Wikipedia |
| `last_verified` | date | `2026-12-14` | The day you actually looked at the page |

---

## 3. Core columns — fill wherever the page states them

| Column | Type | Example | Notes |
|---|---|---|---|
| `degree_level` | enum | `BACHELOR` | `BACHELOR` or `MASTER`. We currently use bachelor only |
| `program_type` | text | `Computer Science` | Subject area — see §5, this one matters more than it looks |
| `base_tuition_international` | number | `4000` | Per **year**, for a non-EU student. `0` if genuinely free |
| `base_tuition_domestic` | number | `1500` | Per year, domestic/EU rate |
| `tuition_currency` | enum | `EUR` | `EUR` `USD` `GBP` `CHF` … |
| `min_language_cefr` | enum | `B2` | `A2` `B1` `B2` `C1` `C2`. **Only if the page states a CEFR level.** Do not convert from an exam score — see §6 |
| `accepted_language_exams` | list | `IELTS;TOEFL iBT;TestDaF` | Names only |
| `application_deadline_non_eu` | text | `27.04.2027 - 01.06.2027` | As the page writes it |
| `admission_mode` | text | `Without admission restriction` | Whether entry is capped. Copy the page's own wording |
| `institution_type` | text | `UNIVERSITAET` | For Germany: `UNIVERSITAET` or `FACHHOCHSCHULE`. Elsewhere describe plainly |
| `is_research_university` | bool | `TRUE` | Research university vs university of applied sciences |
| `domain` | text | `polimi.it` | The institution's official domain |
| `program_url` | URL | `https://...` | Direct link to this programme's page, if different from `source_url` |

---

## 4. Entry requirements

| Column | Type | Example | Notes |
|---|---|---|---|
| `required_curriculum` | list | `IB;ABITUR;MATURA;STANDARD_YKS` | Which school-leaving qualifications are accepted — see the vocabulary below |
| `accepts_studienkolleg` | bool | `FALSE` | Germany only: is a foundation year accepted or required |
| `min_gpa` | number | `3.0` | Only if the page states a minimum |
| `entrance_exam` | text | `TestAS` | Any required entrance exam |

**`required_curriculum` vocabulary** — use these exact strings:

`IB` · `ABITUR` · `MATURA` · `GIB` (German International Abitur) ·
`DSD_TRACK` (schools awarding the DSD II diploma) · `AP5_TRACK` (US AP route) ·
`FRENCH_BAC_AEFE` · `FRENCH_BAC_BILATERAL` · `STANDARD_YKS` (Turkish general
high school) · `VOCATIONAL_YKS` (Turkish vocational / Meslek Lisesi)

If a qualification you need isn't listed, add it and tell me — don't force it
into the nearest match.

---

## 5. The two gaps that matter most

This is where outside help is worth the most, in priority order.

### 5.1 Subject classification — the single highest-value column

The engine currently has **no reliable concept of field of study**, because
`program_type` is inconsistent across sources. Real values in the catalogue
today include `Business Administration International Business Administratio`
(truncated), `Sociology, Social Science`, and `Engineering and Management`.
They cannot be grouped.

So alongside the university's own wording, please fill:

| Column | Type | Example | Notes |
|---|---|---|---|
| `discipline_broad` | enum | `Engineering & Technology` | Pick one from the list below |
| `discipline_narrow` | text | `Acoustic Engineering` | Free text, specific |

**`discipline_broad` — choose exactly one:**

`Engineering & Technology` · `Computer Science & IT` ·
`Natural Sciences & Mathematics` · `Life Sciences & Medicine` ·
`Business & Economics` · `Law` · `Social Sciences` ·
`Humanities` · `Arts & Design` · `Education` · `Architecture & Planning` ·
`Agriculture & Environment`

### 5.2 A sourced quality signal

300 of our records carry **no** indication of a programme's standing, because
the national register doesn't publish one. That gap is why our ranking can
separate programmes on cost and language but little else.

| Column | Type | Example | Notes |
|---|---|---|---|
| `ranking_name` | text | `QS World University Rankings 2027` | **Which ranking**, with its year |
| `ranking_position` | text | `142` or `201-250` | As published, including band form |
| `ranking_url` | URL | `https://...` | Link to the entry |

**Do not invent a score.** Give me the ranking's own name, position and link,
and the conversion to an internal number happens on our side where it can be
documented. A number with no named source is worse than an empty cell.

---

## 6. Things that have gone wrong before — please avoid

**Do not derive a CEFR level from an exam name.** TestDaF 4 is *roughly*
B2/C1, and "roughly" drives a blocking task and a months-of-study estimate in
our system. If the page says "B2", write B2. If it says "IELTS 6.5", put that
in `accepted_language_exams` and leave `min_language_cefr` empty. We hit
exactly this bug: a page listing several accepted certificates produced a C2
requirement for a programme that also accepts B2.

**Do not use agency or aggregator sites as `source_url`.** We specifically
exclude studyqa, gotouniversity, educations.com and similar. University pages
and official national bodies only (DAAD, uni-assist, Nuffic, YÖK, anabin).

**Do not record visa information.** We do not publish visa guidance and are
removing what little we had. If a page states a *financial proof* amount —
the sum a student must show for a residence permit — put it in
`financial_proof_amount` with its own source, and nothing else.

**Watch the intake year.** A page for 2024/25 is not evidence about 2027/28.
Note the year in `intake_year` (`2027/28`).

**Respect the source's terms.** Our own harvest from the German national
register is capped at 300 records in code for database-right reasons
(UrhG §87a–87e). If you are pulling from a database with terms, check them
first and tell me what they say before collecting at scale.

---

## 7. Where new coverage helps most

Current distribution — Germany is 321 of 394, everything else is thin:

> Germany 321 · UK 14 · USA 12 · Canada 11 · Netherlands 9 · Italy 8 ·
> France 4 · Australia 4 · Ireland 4 · Hong Kong 2 · Singapore 2 ·
> Denmark 1 · Japan 1 · Türkiye 1

**Priority order:**

1. **Netherlands** — English-taught bachelors, non-EEA tuition. Our pilot
   covers DE and NL, and NL has 9 records against Germany's 321.
2. **`discipline_broad` for the existing 394** — I can send the current list
   as a CSV to tag. This is the biggest single improvement to the product and
   needs no new research.
3. **Rankings for the German 300** — see §5.2.
4. Then Ireland, Italy, France: English-taught, EU, affordable.

Depth beats breadth. Thirty complete Dutch records are worth more than three
hundred partial ones.

---

## 8. What happens to it

Each row becomes a record in our catalogue marked **`Inferred`** — meaning
"stated by a credible source, not yet confirmed by our own verification
agent". A separate automated step later re-reads the university page, checks
each fact against the quoted sentence, and promotes it to **`Verified`**.

That means **you are not expected to be perfect** — you are expected to be
*traceable*. A record with a correct `source_url` and an honest empty cell can
be checked and improved later. A record with a confident wrong number cannot,
because nothing flags it.

---

## 9. Questions worth asking me before starting

- A qualification or discipline that doesn't fit the vocabulary
- A university page that contradicts a national source
- A source whose terms you're unsure about
- Anything that would take more than ~10 minutes per programme — tell me and
  we drop the column instead
