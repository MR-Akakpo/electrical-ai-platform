from pathlib import Path
import shutil

p = Path("app/schemas/premium_cable_sizing_schema.py")
backup = Path("app/schemas/premium_cable_sizing_schema.backup_before_icc_source_mode.py")
shutil.copyfile(p, backup)

s = p.read_text(encoding="utf-8", errors="ignore")

if "icc_source_mode" not in s:
    s = s.replace(
        'fault_current_ka: float = Field(default=10, ge=0)',
        '''# Icc amont :
    # auto = calculé depuis la source si possible
    # manual = saisi par l'utilisateur expert
    icc_source_mode: str = "auto"
    source_type: str = "transformer"
    fault_current_ka: float = Field(default=10, ge=0)
    transformer_kva: float | None = None
    transformer_uk_percent: float | None = None
    upstream_network_scc_mva: float | None = None'''
    )

p.write_text(s, encoding="utf-8")
print("SCHEMA_ICC_SOURCE_MODE_OK")
print("Backup:", backup)
