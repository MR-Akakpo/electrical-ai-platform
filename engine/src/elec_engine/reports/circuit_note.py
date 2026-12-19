"""Calculation note for one low-voltage circuit (IEC 60364).

Chains the engine's checks, keeps every traced value, and renders a note a
design office can file: each line states the value, the requirement, the
verdict and the sources. Nothing is computed here that the checks themselves
do not compute.

Checks, in order:

1. IB ≤ In (design current within the device rating);
2. cross-section by current-carrying capacity (Iz ≥ In, or 1.6 In / 1.45 for
   gG fuses), with every correction factor;
3. voltage drop from the origin (upstream drop + this circuit) against
   Table G.52.1;
4. thermal withstand under short circuit, k²S² ≥ I²t (if fault data given);
5. protection against indirect contact in TN, L ≤ Lmax (if a trip current
   and PE section are given).
"""

from __future__ import annotations

from dataclasses import dataclass, field

from elec_engine.calculations.design_current import SystemType
from elec_engine.calculations.fault_protection import tn_max_length
from elec_engine.core.citation import Source, Traced
from elec_engine.core.errors import InvalidInputError
from elec_engine.standards.iec.cable_sizing import Installation, ProtectiveDevice, select_section
from elec_engine.standards.iec.thermal_withstand import thermal_withstand
from elec_engine.standards.iec.voltage_drop import check_voltage_drop


@dataclass(frozen=True, slots=True)
class Circuit:
    name: str
    design_current_a: float  # IB
    rated_current_a: float  # In
    installation: Installation
    length_m: float
    nominal_voltage_v: float
    system: SystemType
    power_factor: float
    installation_type: str  # Table G.52.1 row
    use: str  # "lighting" or "other uses"
    device: ProtectiveDevice = ProtectiveDevice.CIRCUIT_BREAKER
    upstream_drop_percent: float = 0.0
    let_through_energy_a2s: float | None = None
    fault_current_a: float | None = None
    clearing_time_s: float | None = None
    trip_current_a: float | None = None  # Ia for TN (instantaneous trip)
    pe_section_mm2: float | None = None
    u0_v: float = 230.0


@dataclass(frozen=True, slots=True)
class Check:
    key: str
    value: str
    requirement: str
    compliant: bool
    traces: tuple[Traced[float], ...] = ()


@dataclass(frozen=True, slots=True)
class CircuitNote:
    circuit: Circuit
    cross_section_mm2: float
    checks: tuple[Check, ...]
    compliant: bool = field(init=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, "compliant", all(c.compliant for c in self.checks))


def circuit_note(circuit: Circuit) -> CircuitNote:
    c = circuit
    if c.design_current_a <= 0 or c.upstream_drop_percent < 0:
        raise InvalidInputError("IB must be positive and the upstream drop not negative")
    checks: list[Check] = [
        Check(
            "ib_le_in",
            f"IB = {c.design_current_a:g} A",
            f"≤ In = {c.rated_current_a:g} A",
            c.design_current_a <= c.rated_current_a,
        )
    ]
    choice = select_section(c.rated_current_a, c.installation, c.device)
    section = choice.cross_section_mm2
    checks.append(
        Check(
            "section",
            f"S = {section:g} mm², Iz = {choice.capacity.value:.1f} A",
            "Iz ≥ " + dict(choice.capacity.inputs)["Iz required"].split(" (")[0],
            True,
            (choice.capacity, *choice.factors),
        )
    )
    vd = check_voltage_drop(
        c.design_current_a,
        c.length_m,
        c.nominal_voltage_v,
        c.system,
        c.installation.conductor_material,
        section,
        c.power_factor,
        c.installation_type,
        c.use,
    )
    total = c.upstream_drop_percent + vd.drop.percent.value
    checks.append(
        Check(
            "voltage_drop",
            f"ΔU = {c.upstream_drop_percent:.2f} + {vd.drop.percent.value:.2f} = {total:.2f} %",
            f"≤ {vd.limit.value:g} %",
            total <= vd.limit.value,
            (vd.drop.percent, vd.limit),
        )
    )
    if c.let_through_energy_a2s is not None or c.fault_current_a is not None:
        withstand = thermal_withstand(
            section,
            c.installation.conductor_material,
            c.installation.insulation,
            fault_current_a=c.fault_current_a,
            clearing_time_s=c.clearing_time_s,
            let_through_energy_a2s=c.let_through_energy_a2s,
        )
        checks.append(
            Check(
                "thermal_withstand",
                f"I²t = {withstand.let_through_energy_a2s:.3g} A²s",
                f"≤ k²S² = {withstand.allowed_energy.value:.3g} A²s",
                withstand.compliant,
                (withstand.allowed_energy,),
            )
        )
    if c.trip_current_a is not None:
        if c.pe_section_mm2 is None:
            raise InvalidInputError("The TN check needs the PE section")
        lmax = tn_max_length(
            section,
            c.pe_section_mm2,
            c.trip_current_a,
            c.installation.conductor_material,
            c.u0_v,
        )
        checks.append(
            Check(
                "tn_length",
                f"L = {c.length_m:g} m",
                f"≤ Lmax = {lmax.value:.0f} m",
                c.length_m <= lmax.value,
                (lmax,),
            )
        )
    return CircuitNote(circuit=c, cross_section_mm2=section, checks=tuple(checks))


LABELS = {
    "fr": {
        "title": "Note de calcul",
        "check": "Vérification",
        "value": "Valeur",
        "requirement": "Exigence",
        "verdict": "Résultat",
        "ok": "conforme",
        "ko": "NON CONFORME",
        "sources": "Sources",
        "ib_le_in": "Courant d'emploi et calibre",
        "section": "Section (courant admissible)",
        "voltage_drop": "Chute de tension",
        "thermal_withstand": "Contrainte thermique en court-circuit",
        "tn_length": "Protection des personnes (TN)",
        "overall": "Conclusion",
        "data": "Données",
    },
    "en": {
        "title": "Calculation note",
        "check": "Check",
        "value": "Value",
        "requirement": "Requirement",
        "verdict": "Result",
        "ok": "compliant",
        "ko": "NOT COMPLIANT",
        "sources": "Sources",
        "ib_le_in": "Design current and rating",
        "section": "Cross-section (current-carrying capacity)",
        "voltage_drop": "Voltage drop",
        "thermal_withstand": "Short-circuit thermal withstand",
        "tn_length": "Fault protection (TN)",
        "overall": "Conclusion",
        "data": "Data",
    },
    "es": {
        "title": "Nota de cálculo",
        "check": "Verificación",
        "value": "Valor",
        "requirement": "Exigencia",
        "verdict": "Resultado",
        "ok": "conforme",
        "ko": "NO CONFORME",
        "sources": "Fuentes",
        "ib_le_in": "Corriente de empleo y calibre",
        "section": "Sección (corriente admisible)",
        "voltage_drop": "Caída de tensión",
        "thermal_withstand": "Esfuerzo térmico en cortocircuito",
        "tn_length": "Protección de las personas (TN)",
        "overall": "Conclusión",
        "data": "Datos",
    },
}


def to_markdown(note: CircuitNote, language: str = "fr") -> str:
    if language not in LABELS:
        raise InvalidInputError(f"Language {language!r} not available (fr, en, es)")
    t = LABELS[language]
    c = note.circuit
    inst = c.installation
    lines = [
        f"# {t['title']} : {c.name}" if language == "fr" else f"# {t['title']}: {c.name}",
        "",
        f"## {t['data']}",
        "",
        f"- IB = {c.design_current_a:g} A, In = {c.rated_current_a:g} A ({c.device.value})",
        f"- {inst.method}, {inst.conductor_material}, {inst.insulation}, "
        f"{inst.loaded_conductors} loaded, L = {c.length_m:g} m",
        f"- U = {c.nominal_voltage_v:g} V, {c.system.value}, cos φ = {c.power_factor}",
        "",
        f"| {t['check']} | {t['value']} | {t['requirement']} | {t['verdict']} |",
        "| --- | --- | --- | --- |",
    ]
    for check in note.checks:
        verdict = t["ok"] if check.compliant else f"**{t['ko']}**"
        lines.append(f"| {t[check.key]} | {check.value} | {check.requirement} | {verdict} |")
    lines += ["", f"**{t['overall']}** : {t['ok'] if note.compliant else t['ko']}", ""]
    sources: list[Source] = []
    for check in note.checks:
        for trace in check.traces:
            for source in trace.sources:
                if source not in sources:
                    sources.append(source)
    if sources:
        lines += [f"## {t['sources']}", ""]
        lines += [f"- {s.document}, {s.edition}, {s.locator}" for s in sources]
        lines.append("")
    return "\n".join(lines)
