# elec-engine

Calculation engine of the platform. Pure Python, no runtime dependency.

- `core/`: traceability (`Source`, `Traced`), errors, units.
- `regional/`: frequency, voltages, unit system, locale.
- `standards/`: the IEC core and the national modules (NF C 15-100, BS 7671, NEC).
- `data/`: loader for normative tables. A table is refused unless it cites its source and has been entered and checked by two different people.
- `calculations/`: calculations. Each result carries its formula and its sources.

See [docs/architecture.md](../docs/architecture.md).
