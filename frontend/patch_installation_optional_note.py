from pathlib import Path

p = Path("components/engineering/cable-sizing/installation-section.tsx")
s = p.read_text(encoding="utf-8", errors="ignore")

if "Informations complémentaires" not in s:
    marker = "{/* EARTHING"
    info = '''        <div className="md:col-span-2 mt-4 rounded-xl border border-slate-200 bg-slate-50 p-4">
          <h4 className="font-semibold text-slate-800">
            Informations complémentaires
          </h4>
          <p className="mt-2 text-xs text-slate-600">
            Régime de neutre et environnement sont optionnels.
            Ils servent aux recommandations techniques et aux rapports.
          </p>
          <p className="mt-1 text-xs text-slate-500">
            Ils n’influencent pas actuellement Iz, la section ou les coefficients K.
          </p>
        </div>

'''
    if marker in s:
        s = s.replace(marker, info + marker, 1)
    else:
        raise SystemExit("MARKER_EARTHING_NOT_FOUND")

p.write_text(s, encoding="utf-8")
print("INSTALLATION_OPTIONAL_RECOMMENDATION_NOTE_OK")
