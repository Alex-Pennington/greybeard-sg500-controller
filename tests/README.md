# Offline acceptance matrix

Run `python3 -m unittest discover -s tests -v` from the repository root.
Test method prefixes correspond to [T01–T16](../docs/VERIFICATION.md).

| SYS | Model evidence | Physical evidence still needed |
|---|---|---|
| 01–02 | T03 T06 T14 independent observations and ordered trace | B01 B04 |
| 03–04 | T01 T03 T08 T15 boot, release, fresh request | B02 |
| 05, 18 | T04 T05 T11 opaque filter IDs and elapsed time | B03 B05 |
| 06–09 | T02 T03 T05–T08 T11 T14–T16 inhibit, hold and recovery | B02 B05 B07 |
| 10–11 | T09 T10 T12 raw observations and protocol outcomes | B04 |
| 12–14 | T13 bypass inhibit, source review for absence of adapters | B01–B07 and owner approval |
| 15–17 | T01 T02 T12 T13 synthetic profile and instrument checks | B02 B04–B06 |

No test establishes physical isolation, operating authority or measured limits.
