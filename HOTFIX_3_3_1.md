# Hotfix v3.3.1 untuk instalasi v3.3.0

Error:

```text
TypeError: EvaluationContext() takes no arguments
```

Penyebab:

- `EvaluationContext` belum diberi `@dataclass`.
- `client.py` memakai `VERSION` tanpa mengimpornya.

Disarankan mengganti paket dengan archive v3.3.1 penuh. Setelah ekstraksi:

```bash
rm -rf __pycache__ screener_v33/__pycache__ tests/__pycache__
python -m compileall -q .
python -m unittest discover -s tests -v
python coin_screener_v3_3.py --max-symbols 10 --output-dir output
```
