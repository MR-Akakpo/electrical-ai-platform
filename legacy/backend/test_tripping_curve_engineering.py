import json

from app.engineering.cable_sizing_premium.cable_sizing_premium_engine import analyze_tripping_curve

cases = [
    {
        "name": "IEC60898_C63_MAGNETIC_GUARANTEED",
        "payload": dict(
            breaker_curve_profile="iec60898_ac",
            breaker_curve="C",
            rated_current_a=63,
            fault_current_ka=0.70,
            design_fault_duration_s=0.10,
            current_type="AC",
        ),
        "expected_status": "MAGNETIC_TRIP_GUARANTEED",
    },
    {
        "name": "IEC60898_B63_TOLERANCE_ZONE",
        "payload": dict(
            breaker_curve_profile="iec60898_ac",
            breaker_curve="B",
            rated_current_a=63,
            fault_current_ka=0.25,
            design_fault_duration_s=0.10,
            current_type="AC",
        ),
        "expected_status": "MAGNETIC_TOLERANCE_ZONE",
    },
    {
        "name": "IEC60947_MA_HAS_NO_THERMAL_OVERLOAD",
        "payload": dict(
            breaker_curve_profile="iec60947_ma",
            breaker_curve="MA",
            rated_current_a=100,
            fault_current_ka=1.50,
            design_fault_duration_s=0.10,
            current_type="AC",
        ),
        "expected_status": "MAGNETIC_TRIP_GUARANTEED",
        "thermal": False,
    },
    {
        "name": "HIGH_FAULT_REQUIRES_I2T",
        "payload": dict(
            breaker_curve_profile="iec60898_ac",
            breaker_curve="C",
            rated_current_a=32,
            fault_current_ka=10,
            design_fault_duration_s=0.01,
            current_type="AC",
        ),
        "expected_status": "MAGNETIC_TRIP_GUARANTEED",
        "duration_assessment": "USE_I2T_AND_CURRENT_LIMITING_DATA",
    },
]

report = []
for case in cases:
    result = analyze_tripping_curve(**case["payload"])
    checks = {
        "status": result["status"] == case["expected_status"],
    }
    if "thermal" in case:
        checks["thermal"] = result["thermal_overload_protection"] is case["thermal"]
    if "duration_assessment" in case:
        checks["duration_assessment"] = result["duration_assessment"] == case["duration_assessment"]
    report.append({"test": case["name"], "result": result, "checks": checks, "status": "PASS" if all(checks.values()) else "FAIL"})

print(json.dumps(report, indent=2, ensure_ascii=False))
if not all(item["status"] == "PASS" for item in report):
    raise SystemExit("TRIPPING_CURVE_ENGINEERING_TESTS_FAILED")
print("ALL_TRIPPING_CURVE_ENGINEERING_TESTS_PASS")
