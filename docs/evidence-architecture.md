# Evidence Object Architecture

**Location:** `frontend/src/lib/evidence.ts`  
**Schema version:** `1.0.0`  
**Status:** Active — all new UI components must consume this object.

---

## Purpose

`EvidenceObject` is the single source of truth for every recommendation.  
It is built once per `(program × student)` pair and consumed by all UI
components, reports, comparison tools, decision dashboards, and AI explanation
layers.  No component should re-derive signals, dimension scores, or limiting
factors on its own.

### Why this matters

Before this object existed, the same logic was duplicated in at least six places:

| Component / file | Duplicated logic |
|---|---|
| `page.tsx` → `computeBreakdown()` | Dimension scoring |
| `ComparePanel.tsx` → `computeProgramDimensions()` | Dimension scoring |
| `ConfidenceEngine.tsx` → `computeConfidence()` | Confidence scoring |
| `DecisionDashboard.tsx` | Ad-hoc scoring per card |
| `GapAdvisoryPanel.tsx` | Gap / limiting factor detection |
| `OpportunityEngine.tsx` | Simulation + signal detection |

Duplicated logic means divergent results — the same student + program pair can
produce different dimension scores depending on which component renders first.
The Evidence Object eliminates this class of bug permanently.

---

## Canonical Field Reference

```
EvidenceObject
├── recommendation_id       "{university-slug}_{program-slug}"
├── schema_version          "1.0.0"
├── generated_at            ISO 8601 timestamp
├── rank                    1-based position in result set
│
├── overall_match_score     Backend score 0–100 (read-only, never re-derived)
├── confidence_score        Frontend score 0–80
├── confidence_level        "high" | "medium" | "low"
│
├── all_signals             MatchingSignal[] — all signals, sorted
├── strongest_matching_signals  MatchingSignal[] — top 5 positive
├── weakest_matching_signals    MatchingSignal[] — top 5 negative
├── confidence_signals      MatchingSignal[] — confidence-specific subset
│
├── matching_dimensions     Record<DimensionId, DimensionScore>
│   ├── career              RIASEC alignment
│   ├── academic            GPA + entry requirements
│   ├── language            CEFR vs. instruction language
│   ├── financial           Budget vs. total annual cost
│   ├── lifestyle           MPQ cultural score + living cost
│   ├── employability       Country market + prestige
│   ├── international       Dual-degree + country + language
│   └── admission           Remediation burden + prestige
│
├── limiting_factors        LimitingFactor[] — sorted: blocking→significant→minor
├── recommended_actions     RecommendedAction[] — sorted by priority
├── estimated_improvement_opportunities  ImprovementOpportunity[]
├── evidence_sources        EvidenceSource[] — every input field consumed
├── explanation_templates   Partial<Record<ExplanationContext, ExplanationTemplate>>
│
├── profile_snapshot        ProfileSnapshot — frozen at computation time
└── program_snapshot        ProgramSnapshot — frozen at computation time
```

### DimensionId enum

Eight canonical IDs — stable across all versions:

```
career | academic | language | financial | lifestyle | employability | international | admission
```

Dimension weights (sum to 1.0):

| Dimension | Weight |
|---|---|
| career | 0.22 |
| academic | 0.18 |
| admission | 0.18 |
| financial | 0.15 |
| language | 0.12 |
| lifestyle | 0.08 |
| employability | 0.04 |
| international | 0.03 |

### ExplanationContext enum

Pre-resolved strings for each rendering context:

```
why_matched | why_ranked_here | what_to_improve | confidence_reason | comparison_vs_top
```

`comparison_vs_top` is left unresolved by the builder — it requires two
EvidenceObjects to fill in. The consumer resolves it.

---

## Public API

```typescript
import { buildEvidence, buildEvidenceSet, getEvidence } from "@/lib/evidence";

// Single program
const ev = buildEvidence(result, vector, rank, allResults);

// Full result set — returns Map<recommendation_id, EvidenceObject>
const evSet = buildEvidenceSet(results, vector);

// Lookup by university + program name
const ev = getEvidence(evSet, "TU Munich", "MSc Computer Science");
```

### `buildEvidence(result, vector?, rank?, allResults?)`

| Param | Type | Required | Notes |
|---|---|---|---|
| `result` | `ProgramMatchResult` | ✅ | From the matching API |
| `vector` | `StudentVectorInput` | No | `undefined` = anonymous view |
| `rank` | `number` | No | 1-based; defaults to 0 (unknown) |
| `allResults` | `ProgramMatchResult[]` | No | Needed for `programs_affected_count` on limiting factors |

**Guarantees:**
- Pure function — same inputs → same output
- No network calls, no side effects
- Returns plain JSON — no functions or class instances
- Never reads `match_score` for confidence computation
- Assessment sentinel: all psychometric values === 50 → battery not taken

### `buildEvidenceSet(results, vector?)`

Builds one EvidenceObject per result in a single pass, passing the full
`allResults` array so `programs_affected_count` is computed correctly across
the set.

Returns `Map<string, EvidenceObject>` keyed by `recommendation_id` for O(1)
lookup.

---

## Invariants the Builder Guarantees

1. **confidence_score never reads match_score.** Confidence = certainty of
   recommendation. Match score = compatibility. They are strictly independent.

2. **Assessment sentinel is consistent.** All psychometric values === 50 means
   the battery was never taken. This drives both confidence penalties and
   improvement opportunity detection identically across the whole system.

3. **Dimension weights sum to 1.0.** Consumers building composite scores can
   use `weight` directly without normalisation.

4. **Signals are pre-sorted.** `all_signals`: positives (desc strength) then
   neutrals then negatives. `strongest_matching_signals` and
   `weakest_matching_signals` are already sliced to 5.

5. **Limiting factors are pre-sorted.** `blocking → significant → minor`.
   Consumers render in this order without re-sorting.

6. **recommended_actions map to limiting_factors.** Each `RecommendedAction`
   carries `resolves_factor_ids` pointing at the `LimitingFactor.id` values
   it resolves. Each `LimitingFactor` carries `resolved_by_action_id`.

7. **Snapshots are frozen.** `profile_snapshot` and `program_snapshot` reflect
   the exact input state at the moment of computation. Cache invalidation
   should compare these rather than re-running the builder on every render.

8. **Output is serializable.** Safe to pass through `JSON.stringify` and
   `JSON.parse`, store in Redis, or embed in a PDF report payload.

---

## Consumption Patterns

### React component (read dimension score)

```tsx
import { buildEvidence } from "@/lib/evidence";

function MyComponent({ result, vector, rank, allResults }) {
  const ev = buildEvidence(result, vector, rank, allResults);
  const financial = ev.matching_dimensions.financial;

  return (
    <div>
      <span>{financial.score}/100</span>
      <span>{financial.explanation}</span>
      <span className={financial.data_quality === "inferred" ? "text-amber-500" : ""}>
        {financial.data_quality === "inferred" ? "Tahmin" : ""}
      </span>
    </div>
  );
}
```

### Comparison panel (read all dimensions for two programs)

```tsx
const evA = buildEvidence(resultA, vector, rankA, allResults);
const evB = buildEvidence(resultB, vector, rankB, allResults);

const DIMENSION_IDS: DimensionId[] = ["career","academic","language","financial","lifestyle","employability","international","admission"];

const rows = DIMENSION_IDS.map(id => ({
  id,
  scoreA: evA.matching_dimensions[id].score,
  scoreB: evB.matching_dimensions[id].score,
  weight: evA.matching_dimensions[id].weight,
}));
```

### AI / LLM explanation (pass templates as grounding context)

```typescript
const ev = buildEvidence(result, vector, rank, allResults);
const tpl = ev.explanation_templates.why_matched;

// Use resolved string when no LLM available
const fallback = tpl?.resolved;

// Pass template + variables to LLM as grounding — prevents hallucination
const prompt = `
Fill in this explanation using ONLY the variables provided.
Template: ${tpl?.template}
Variables: ${JSON.stringify(tpl?.variables)}
Data sources: ${JSON.stringify(ev.evidence_sources.filter(s => s.data_quality !== "missing"))}
`;
```

### PDF report (serialize to JSON, embed in report payload)

```typescript
const evSet = buildEvidenceSet(results, vector);
const payload = {
  student: profileSnapshot,
  recommendations: [...evSet.values()].map(ev => ({
    id:              ev.recommendation_id,
    rank:            ev.rank,
    match_score:     ev.overall_match_score,
    confidence:      ev.confidence_level,
    dimensions:      ev.matching_dimensions,
    limiting:        ev.limiting_factors,
    actions:         ev.recommended_actions,
    explanations:    ev.explanation_templates,
  })),
};
```

---

## Migration Path for Existing Components

These components contain logic that should eventually be removed and replaced
by consumption of EvidenceObject. The migration is planned but not yet executed
— existing components continue to work independently while the object matures.

### `ConfidenceEngine.tsx` → `computeConfidence()`

**Current:** Standalone function that reads `ProgramMatchResult` and
`StudentVectorInput` directly.

**Migration:** Replace `computeConfidence(result, vector)` call with
`buildEvidence(result, vector)` and read `ev.confidence_score`,
`ev.confidence_level`, `ev.confidence_signals`.

`ConfidenceBadge` props change from `{ result, vector }` to
`{ level, score, signals }`.

### `page.tsx` → `computeBreakdown()`

**Current:** Computes per-dimension breakdown independently from the match
result for the "DNA" view.

**Migration:** Replace with `ev.matching_dimensions` — dimensions are already
scored and explained. The `computeBreakdown()` function can be deleted.

### `ComparePanel.tsx` → `computeProgramDimensions()`

**Current:** Re-derives dimension scores when two programs are selected for
comparison.

**Migration:** Accept `EvidenceObject[]` instead of `ProgramMatchResult[]`.
Read `ev.matching_dimensions[id].score` directly. The
`computeProgramDimensions()` function can be deleted.

### `DecisionDashboard.tsx` — ad-hoc card scoring

**Current:** Each card (Budget, Language, GPA, etc.) runs its own inline
scoring expression against `ProgramMatchResult`.

**Migration:** Map each card to its corresponding dimension:
- Budget card → `ev.matching_dimensions.financial`
- Language card → `ev.matching_dimensions.language`
- GPA / Academic card → `ev.matching_dimensions.academic`
- Admission card → `ev.matching_dimensions.admission`

### `GapAdvisoryPanel.tsx` — gap detection

**Current:** Re-derives gaps from `remediation_steps` patterns and profile
comparisons.

**Migration:** Consume `ev.limiting_factors` directly. The panel becomes a
pure renderer — no more signal detection logic inside it.

### `OpportunityEngine.tsx` — improvement simulation

**Current:** Runs simulations across `allResults` and student profile.

**Migration:** Consume `ev.estimated_improvement_opportunities` per program,
then aggregate across `evSet` for the panel-level view. The pattern-matching
simulation functions inside `OpportunityEngine.tsx` can be deleted.

---

## Signal Category Reference

| Category | What it covers |
|---|---|
| `assessment` | RIASEC / Big Five / MPQ-40 battery completion |
| `language` | CEFR level vs. program language requirement |
| `academic` | GPA, curriculum type, standardised tests |
| `financial` | Budget, tuition, living cost, scholarships |
| `cultural` | MPQ cultural-empathy + city/country traits |
| `career` | RIASEC → program career alignment |
| `program` | Program-specific features (dual-degree, portfolio, prestige) |
| `profile` | Profile completeness meta-signals |

## LimitingFactor severity levels

| Severity | Meaning |
|---|---|
| `blocking` | Student cannot apply until this is resolved |
| `significant` | Substantially reduces match quality |
| `minor` | Reduces confidence but does not prevent application |

---

## Versioning

`schema_version` is exported as `EVIDENCE_SCHEMA_VERSION = "1.0.0"`.

Bump the patch version for additive changes (new optional fields).  
Bump the minor version for new required fields.  
Bump the major version for renames, removals, or type changes.

Consumers that cache EvidenceObjects should check `schema_version` matches
before trusting cached data.
