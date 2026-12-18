from pathlib import Path

p = Path("components/engineering/cable-sizing/result-summary.tsx")
s = p.read_text(encoding="utf-8", errors="replace")

s = s.replace(
'  const optimized = obj(results.optimized_cable)\n  const selected = obj(results.selected_cable || optimized.selected)',
'  const optimized = obj(results.optimized_cable)\n  const comparative = obj(results.comparative_analysis)\n  const recommended = obj(comparative.recommended_solution)\n  const selectedRaw = obj(results.selected_cable || optimized.selected)\n  const selected = Object.keys(recommended).length > 0 ? recommended : selectedRaw'
)

s = s.replace(
'selected.solution_label || `${selected.parallel_count || 1} x ${selected.section_mm2} mm▓`',
'selected.solution || selected.solution_label || `${selected.parallel_count || 1} x ${selected.section_mm2} mm²`'
)

s = s.replace(' mm▓', ' mm²')
s = s.replace('cÔble', 'câble')
s = s.replace('Non calculÚ', 'Non calculé')

p.write_text(s, encoding="utf-8")
print("FRONTEND_RECOMMENDED_SOLUTION_PATCH_OK")
