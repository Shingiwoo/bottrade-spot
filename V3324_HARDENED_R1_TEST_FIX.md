# v3.3.24 Hardened R1 — VPS Timedelta Test Fixture Fix

Tanggal: 2026-07-24

## Akar masalah

Verifikasi VPS menjalankan seluruh unit test dengan:

```text
PYTHONWARNINGS=error::DeprecationWarning
```

Lima konstruksi `pd.Timedelta(minutes=...)` pada fixture baru
`tests/test_patch_3324.py` memicu generic-unit `DeprecationWarning` pada
kombinasi Python 3.12, pandas 2.3.3, dan NumPy 2.5.1. Karena warning sengaja
diperlakukan sebagai error, tiga test berakhir `ERROR` dan
`verify_v3324.sh` mengembalikan exit code 1.

## Perbaikan

Seluruh lima konstruksi tersebut diganti dengan bentuk unit-explicit:

```python
pd.to_timedelta(value, unit="min")
```

## Scope

```text
RUNTIME_SOURCE_CHANGED=NO
STRATEGY_CHANGED=NO
TRIGGER_CHANGED=NO
PROMOTION_CHANGED=NO
TRADE_PLAN_CHANGED=NO
ACCEPTANCE_LOGIC_CHANGED=NO
TEST_FIXTURE_CHANGED=YES
```

Traceback `indicator failed` dan `ticker down` yang tercetak pada suite adalah
mocked fail-closed regression tests dan tetap berakhir `ok`.

## Acceptance

```text
VERSION=3.3.24
UNIT_TESTS=199/199 PASS
DEPRECATION_WARNING_AS_ERROR=PASS
PYTHON_COMPILE=PASS
BLOCKED_TRADE_PLAN_REASON_INVARIANT=PASS
NETWORK_ACCEPTANCE=NOT_RUN_BY_LOCAL_VERIFY
```

Artifact revision ini disebut **v3.3.24 Hardened R1**. Runtime version tetap
`3.3.24` karena tidak ada perubahan source atau perilaku domain.
