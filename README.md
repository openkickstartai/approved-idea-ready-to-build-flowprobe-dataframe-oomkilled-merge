# FlowProbe 🔬

**DataFrame pipeline profiler** — tracks row count × memory × time per operation.  
Catches cardinality explosions (e.g. a bad merge turning 100K rows into 100M) **before** OOMKilled.

## Install

```bash
pip install -r requirements.txt
```

## Usage

### As a context manager (zero-config)

```python
import pandas as pd
from flowprobe import FlowProbe

with FlowProbe(threshold=3.0) as fp:
    orders = pd.DataFrame({"uid": [1,1,2], "item": ["a","b","c"]})
    users  = pd.DataFrame({"uid": [1,1,2], "name": ["x","y","z"]})
    result = orders.merge(users, on="uid")  # 3→5 rows tracked

print(fp.report())
if fp.has_explosions():
    print("Cardinality explosion detected!")
```

### CLI — profile any script

```bash
python cli.py my_pipeline.py --threshold 5.0
python cli.py my_pipeline.py --json          # machine-readable
```

Exit code `1` when explosions detected → plug straight into CI.

## Output

```
Op       Before     After   Ratio      ΔMB  Time(s) Alert
--------------------------------------------------------------
merge         3         5     1.7     0.01   0.0012
merge       100    100000  1000.0    12.34   0.5678   💥
```

## CI Integration

```yaml
- run: python cli.py etl/pipeline.py --threshold 10
```

## Tests

```bash
pytest test_flowprobe.py -v
```

## License

MIT
