from pathlib import Path

patterns = [
    "correction",
    "correction_factor",
    "global_correction_factor",
    "K1", "K2", "K3", "K4", "K5", "K6", "K7", "Kn", "Ks",
    "manual_k",
    "k_factor",
    "environment",
    "ambient_temperature",
    "grouped_circuits",
]

files = []
for root in ["frontend", "backend/app"]:
    for p in Path(root).rglob("*"):
        if p.is_file() and p.suffix in [".tsx", ".ts", ".py"]:
            txt = p.read_text(encoding="utf-8", errors="ignore")
            if any(x in txt for x in patterns):
                files.append(p)

for p in files:
    print("\n" + "="*100)
    print(p)
    print("="*100)
    lines = p.read_text(encoding="utf-8", errors="ignore").splitlines()
    for i, line in enumerate(lines, 1):
        if any(x in line for x in patterns):
            print(f"{i}: {line[:220]}")
