from pathlib import Path

p = Path("components/engineering/cable-sizing/result-summary.tsx")
s = p.read_text(encoding="utf-8")

s = s.replace(" mm2", " mm²")

if "Temps de coupure retenu" not in s:
    s = s.replace(
        '<Line label="Marge" value={show(breaking.margin_ka, " kA")} />',
        '<Line label="Marge" value={show(breaking.margin_ka, " kA")} />\n'
        '                  <Line label="Temps de coupure retenu" value={show(selected.effective_fault_duration_s, " s")} />\n'
        '                  <Line label="Contrainte dominante" value={show(selected.dominant_constraint)} />'
    )

if "Alertes techniques" not in s:
    s = s.replace(
        '{alternatives.length > 0 && (',
        '{arr(results.engineering_alerts).length > 0 && (\n'
        '        <div className="rounded-3xl border border-amber-300 bg-amber-50 p-6 text-amber-950">\n'
        '          <h3 className="text-xl font-black">Alertes techniques</h3>\n'
        '          <div className="mt-3 space-y-2 text-sm font-semibold">\n'
        '            {arr(results.engineering_alerts).map((alert, index) => (\n'
        '              <p key={index}>⚠ {String(alert)}</p>\n'
        '            ))}\n'
        '          </div>\n'
        '        </div>\n'
        '      )}\n\n'
        '      {alternatives.length > 0 && ('
    )

if "Méthode de calcul appliquée" not in s:
    s = s.replace(
        '{references.length > 0 && (',
        '{Object.keys(obj(results.calculation_method_notes)).length > 0 && (\n'
        '        <div className="rounded-3xl border border-emerald-200 bg-emerald-50 p-6">\n'
        '          <h3 className="text-xl font-black text-emerald-950">Méthode de calcul appliquée</h3>\n'
        '          <div className="mt-4 space-y-2 text-sm text-emerald-900">\n'
        '            {Object.entries(obj(results.calculation_method_notes)).map(([key, value]) => (\n'
        '              <p key={key}><span className="font-black">{key}</span> : {String(value)}</p>\n'
        '            ))}\n'
        '          </div>\n'
        '        </div>\n'
        '      )}\n\n'
        '      {references.length > 0 && ('
    )

p.write_text(s, encoding="utf-8")
print("FRONTEND_SYNC_OK")
