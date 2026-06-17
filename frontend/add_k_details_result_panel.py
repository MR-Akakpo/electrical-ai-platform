from pathlib import Path

p = Path("components/engineering/cable-sizing/result-summary.tsx")
s = p.read_text(encoding="utf-8", errors="ignore")

if "Détail des facteurs K" not in s:
    marker = '''            <Card
              title="Facteur de correction global"
              value={show(results.global_correction_factor)}
              note={`Facteur global K = ${show(results.global_correction_factor)} · Lettre de sélection ${show(factors.selection_letter)}`}
            />'''

    replacement = marker + r'''

            <div className="rounded-3xl border border-slate-200 bg-white p-5 shadow-sm">
              <h3 className="text-sm font-black text-slate-900">Détail des facteurs K</h3>
              <div className="mt-3 grid grid-cols-2 gap-3 text-sm">
                <Line label="Lettre de sélection" value={show(factors.selection_letter)} />
                <Line label="K final" value={show(factors.K_final || results.global_correction_factor)} />
                <Line label="K1 - mode de pose" value={show(factors.K1)} />
                <Line label="K2 - groupement" value={show(factors.K2)} />
                <Line label="K3 - température air" value={show(factors.K3)} />
                <Line label="K4 - pose enterrée" value={show(factors.K4)} />
                <Line label="K5 - groupement enterré" value={show(factors.K5)} />
                <Line label="K6 - nature du sol" value={show(factors.K6)} />
                <Line label="K7 - température sol" value={show(factors.K7)} />
                <Line label="Kn - harmoniques neutre" value={show(factors.Kn)} />
                <Line label="Ks - parallèles/symétrie" value={show(factors.Ks)} />
                <Line label="Formule" value={show(factors.formula)} />
              </div>
            </div>'''

    if marker not in s:
        print("MARKER_NOT_FOUND_RESULT_SUMMARY")
    else:
        s = s.replace(marker, replacement, 1)
        p.write_text(s, encoding="utf-8")
        print("K_DETAILS_PANEL_ADDED_OK")
else:
    print("K_DETAILS_PANEL_ALREADY_EXISTS")
