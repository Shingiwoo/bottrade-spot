# SPOT V4 MTF Target-Aware Entry Geometry V1 — Implementation Note

This change is scoped to `MTF_LIFECYCLE_V2` `ENTRY_CANDIDATE` requalification only.

The bridge schema moves to `1.1.0` and couples TP1 and room coherently:

```text
risk_pct = (entry - invalid_below) / entry * 100
TP1 edge = risk_pct * 2R
finite room must be >= TP1 edge
```

Legacy non-MTF continuation keeps the fixed 4% contract. Other safety gates are unchanged. The MTF bridge records actual room, required room, structural risk, TP1 and whether the legacy downstream 4%-numeric adapter was needed. Canonical READY remains the only Signal Entry authority.
