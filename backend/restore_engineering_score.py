from pathlib import Path

p = Path("app/engineering/cable_sizing_premium/cable_sizing_premium_engine.py")
s = p.read_text(encoding="utf-8")

if "def engineering_score(" not in s:
    marker = "\ndef determine_dominant_constraint"
    insert = r'''

def engineering_score(parallel_count, section_mm2, total_copper_mm2):
    """
    Score simple d'optimisation :
    plus le score est faible, plus la solution est économiquement/constructivement favorable.
    """
    return round(
        float(total_copper_mm2)
        + (float(parallel_count) - 1) * 1000
        + float(section_mm2) * 0.01,
        3
    )

'''
    if marker not in s:
        raise SystemExit("MARKER_DETERMINE_CONSTRAINT_NOT_FOUND")
    s = s.replace(marker, insert + marker, 1)
    p.write_text(s, encoding="utf-8")
    print("ENGINEERING_SCORE_RESTORED_OK")
else:
    print("ENGINEERING_SCORE_ALREADY_EXISTS")
