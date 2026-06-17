from app.engineering.standards.schneider_nfc.cable_reference_tables import (
    validate_non_buried_example,
    validate_buried_example,
)

if __name__ == "__main__":
    results = [
        validate_non_buried_example(),
        validate_buried_example(),
    ]

    for result in results:
        print(result)

    if not all(r["passed"] for r in results):
        raise SystemExit("SCHNEIDER/NF C validation failed")

    print("SCHNEIDER/NF C reference validation PASSED")
