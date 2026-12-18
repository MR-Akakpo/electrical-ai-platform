from pathlib import Path
import shutil

p = Path("components/engineering/forms/premium-cable-sizing-form.tsx")
backup = Path("components/engineering/forms/premium-cable-sizing-form.backup_before_k_preview_render.tsx")
shutil.copyfile(p, backup)

s = p.read_text(encoding="utf-8", errors="ignore")

old = '''{results && (
        <div className="space-y-8">
          <ResultSummary results={results} />'''

new = '''{results && (
        <div className="space-y-8">
          <KFactorPreview results={results} />

          <ResultSummary results={results} />'''

if old not in s:
    raise SystemExit("BLOC_RESULTS_RESULTSUMMARY_NON_TROUVE")

s = s.replace(old, new, 1)

p.write_text(s, encoding="utf-8")
print("K_PREVIEW_RENDER_INSERTED_OK")
print("Backup:", backup)
