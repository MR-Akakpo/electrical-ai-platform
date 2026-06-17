from pathlib import Path

p = Path("test_engine_schneider_reference_examples.py")
s = p.read_text(encoding="utf-8", errors="ignore")

s = s.replace("            buried_circuits=2,\n", "")
s = s.replace("            buried_circuits=2,\r\n", "")

p.write_text(s, encoding="utf-8")

print("BURIED_CIRCUITS_REMOVED_FROM_TEST_OK")
