"""Pure-Python teaching model and aggregated instructor-result contract.

This module NEVER reads or transforms licensed ecoinvent inventories.
The toy calculation is illustrative arithmetic, NOT LCA/LCIA.
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass
from typing import Any


REPORT_FORMAT = "regional-electricity-classroom-v1"
SCENARIOS = (
    ("baseline", "Original background"),
    ("foreground_only", "Foreground only"),
    ("selective_background", "Selected upstream"),
)
SCENARIO_LABELS = dict(SCENARIOS)

# Entirely invented teaching quantities, not extracted from any LCI database.
NON_ELECTRIC_IMPACT = 30.0  # kg CO2e per hypothetical unit of SAF
ACTIVITIES = (
    {
        "id": "saf",
        "name": "SAF facility (foreground)",
        "region": "Northwest Ontario (hypothetical)",
        "electricity_kwh": 100.0,
        "scope": "foreground",
        "eligible": True,
    },
    {
        "id": "hydrogen",
        "name": "Local hydrogen production",
        "region": "Northwest Ontario (hypothetical)",
        "electricity_kwh": 60.0,
        "scope": "upstream",
        "eligible": True,
    },
    {
        "id": "water",
        "name": "Local water treatment",
        "region": "Northwest Ontario (hypothetical)",
        "electricity_kwh": 20.0,
        "scope": "upstream",
        "eligible": True,
    },
    {
        "id": "chemicals",
        "name": "Imported chemical production",
        "region": "Outside the scenario region",
        "electricity_kwh": 20.0,
        "scope": "upstream",
        "eligible": False,
    },
)
ELIGIBLE_UPSTREAM = tuple(a["id"] for a in ACTIVITIES if a["scope"] == "upstream" and a["eligible"])


@dataclass(frozen=True)
class ToyResult:
    totals: dict[str, float]
    rows: tuple[dict[str, Any], ...]
    baseline_ci: float
    custom_ci: float


def _finite_number(value: Any, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a number.")
    answer = float(value)
    if not math.isfinite(answer):
        raise ValueError(f"{name} must be finite.")
    return answer


def toy_comparison(
    baseline_ci: float = 0.15,
    custom_ci: float = 0.04,
    selected_upstream: tuple[str, ...] | list[str] = (),
) -> ToyResult:
    """Three scenario totals, tracing each invented electricity input explicitly.

    No database edit, product-system relinking or LCIA calculation is performed.
    Units: kg CO2e per *hypothetical* unit of SAF.
    """
    baseline = _finite_number(baseline_ci, "Baseline intensity")
    custom = _finite_number(custom_ci, "Custom intensity")
    if not (0 <= baseline <= 5 and 0 <= custom <= 5):
        raise ValueError("Illustrative electricity intensity must be between 0 and 5 kg CO2e/kWh.")
    selected = set(selected_upstream)
    if len(selected) != len(selected_upstream) or not selected.issubset(ELIGIBLE_UPSTREAM):
        raise ValueError("Only unique, explicitly eligible upstream activity IDs can be selected.")

    totals = {key: NON_ELECTRIC_IMPACT for key, _ in SCENARIOS}
    rows = []
    for activity in ACTIVITIES:
        direct = activity["scope"] == "foreground"
        relinked = direct or activity["id"] in selected
        intensities = {
            "baseline": baseline,
            "foreground_only": custom if direct else baseline,
            "selective_background": custom if relinked else baseline,
        }
        kwh = activity["electricity_kwh"]
        for scenario, ci in intensities.items():
            totals[scenario] += kwh * ci
        if direct:
            decision = "Direct facility electricity: changed in both custom scenarios."
        elif not activity["eligible"]:
            decision = "Excluded: production is outside the scenario geography."
        elif activity["id"] in selected:
            decision = "Included: explicitly selected eligible local upstream activity."
        else:
            decision = "Not selected: original upstream electricity remains."
        rows.append(
            {
                "Activity": activity["name"],
                "Geography": activity["region"],
                "Electricity (kWh)": kwh,
                "Baseline provider": "Original",
                "Foreground-only provider": "Custom" if direct else "Original",
                "Selected-upstream provider": "Custom" if relinked else "Original",
                "Decision": decision,
            }
        )
    return ToyResult(totals=totals, rows=tuple(rows), baseline_ci=baseline, custom_ci=custom)


def percent_change(old: float, new: float) -> float | None:
    if old == 0:
        return None
    return (new / old - 1.0) * 100.0


_REQUIRED_TEXT = (
    "title", "functional_unit", "impact_category", "impact_unit",
    "lcia_method", "database", "prepared_by", "calculation_date",
    "model_boundary", "limitations",
)


def validate_instructor_report(raw: dict[str, Any]) -> dict[str, Any]:
    """Validate an aggregate result package; do not treat assertions as verification."""
    if not isinstance(raw, dict) or raw.get("format") != REPORT_FORMAT:
        raise ValueError(f"Expected format: {REPORT_FORMAT}.")
    cleaned = {"format": REPORT_FORMAT}
    for name in _REQUIRED_TEXT:
        value = raw.get(name)
        if not isinstance(value, str) or not value.strip() or len(value) > 3000:
            raise ValueError(f"'{name}' requires non-empty text (maximum 3000 characters).")
        cleaned[name] = value.strip()
    results = raw.get("results")
    if not isinstance(results, dict) or set(results) != set(SCENARIO_LABELS):
        raise ValueError("Results must contain baseline, foreground_only, and selective_background.")
    cleaned["results"] = {
        key: _finite_number(results[key], f"Results: {key}") for key in SCENARIO_LABELS
    }
    changes = raw.get("changed_processes")
    if not isinstance(changes, list) or len(changes) > 50:
        raise ValueError("'changed_processes' must be a list of at most 50 descriptions.")
    if any(not isinstance(item, str) or not item.strip() or len(item) > 500 for item in changes):
        raise ValueError("Each changed-process description must be non-empty text under 500 characters.")
    cleaned["changed_processes"] = [s.strip() for s in changes]
    cleaned["evidence_notice"] = (
        "Instructor-entered aggregate values; the web app has not independently "
        "verified openLCA settings, provider links, or scientific representativeness."
    )
    return cleaned


def parse_instructor_report(data: bytes, max_bytes: int = 65536) -> dict[str, Any]:
    if len(data) > max_bytes:
        raise ValueError("The report is too large. Upload aggregate LCIA results only.")
    try:
        raw = json.loads(data.decode("utf-8-sig"))
    except (UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError("Invalid UTF-8 JSON report.") from exc
    return validate_instructor_report(raw)


def make_instructor_report(
    *,
    title: str,
    functional_unit: str,
    impact_category: str,
    impact_unit: str,
    lcia_method: str,
    database: str,
    prepared_by: str,
    calculation_date: str,
    model_boundary: str,
    limitations: str,
    results: dict[str, float],
    changed_processes: list[str],
) -> dict[str, Any]:
    return validate_instructor_report(
        {
            "format": REPORT_FORMAT,
            "title": title,
            "functional_unit": functional_unit,
            "impact_category": impact_category,
            "impact_unit": impact_unit,
            "lcia_method": lcia_method,
            "database": database,
            "prepared_by": prepared_by,
            "calculation_date": calculation_date,
            "model_boundary": model_boundary,
            "limitations": limitations,
            "results": results,
            "changed_processes": changed_processes,
        }
    )


def instructor_template() -> dict[str, Any]:
    """Blank numeric fields prevent accidental presentation as measured results."""
    return {
        "format": REPORT_FORMAT,
        "title": "Instructor-calculated electricity scenario comparison",
        "functional_unit": "Enter functional unit",
        "impact_category": "Climate change",
        "impact_unit": "kg CO2-eq",
        "lcia_method": "Enter method and version",
        "database": "Enter background database and system model",
        "prepared_by": "Enter instructor",
        "calculation_date": "YYYY-MM-DD",
        "model_boundary": "Describe direct and eligible upstream substitutions",
        "limitations": "Describe geographic, voltage, source and verification limitations",
        "results": {key: None for key in SCENARIO_LABELS},
        "changed_processes": ["Describe an inspected upstream provider link"],
    }


def to_json(report: dict[str, Any]) -> str:
    return json.dumps(report, indent=2, ensure_ascii=False) + "\n"
