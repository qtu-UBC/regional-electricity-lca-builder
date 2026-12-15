"""No-install teaching interface for the deployed Regional Electricity LCA Builder.

Teaching simulation and instructor-entered openLCA results are separate modes.
No cloud access to licensed ecoinvent processes and no database relinking.
"""
from __future__ import annotations

import json

import pandas as pd
import streamlit as st

from classroom_core import (
    ELIGIBLE_UPSTREAM,
    ACTIVITIES,
    SCENARIO_LABELS,
    instructor_template,
    make_instructor_report,
    parse_instructor_report,
    percent_change,
    to_json,
    toy_comparison,
)


def _comparison_chart(values: dict[str, float], unit: str) -> None:
    chart = pd.DataFrame(
        [{"Scenario": SCENARIO_LABELS[key], unit: values[key]} for key in SCENARIO_LABELS]
    ).set_index("Scenario")
    st.bar_chart(chart)


def _show_totals(results: dict[str, float], unit: str) -> None:
    cols = st.columns(3)
    for col, (key, title) in zip(cols, SCENARIO_LABELS.items()):
        with col:
            st.metric(title, f"{results[key]:,.3f} {unit}")
    direct = percent_change(results["baseline"], results["foreground_only"])
    upstream = percent_change(results["foreground_only"], results["selective_background"])
    if direct is None or upstream is None:
        st.caption("Percent differences cannot be calculated relative to a zero reference.")
    else:
        st.caption(
            f"Foreground-only versus baseline: **{direct:+.1f}%**. "
            f"Adding the selected upstream changes versus foreground-only: **{upstream:+.1f}%**. "
            "A negative difference means a lower impact in this category."
        )
    _comparison_chart(results, unit)


def _toy_lab() -> None:
    st.info(
        "**Teaching simulation—not an LCA result.** The electricity intensities, "
        "kWh quantities and non-electric burden below are entirely invented. "
        "This tab performs transparent arithmetic; it does not calculate "
        "ecoinvent inventories or alter any openLCA process."
    )
    st.markdown("**1. Test a regional electricity assumption**")
    left, right = st.columns(2)
    with left:
        baseline_ci = st.slider(
            "Original electricity intensity (illustrative kg CO2e/kWh)",
            min_value=0.0, max_value=0.50, value=0.15, step=0.01,
            key="lab_baseline_ci",
        )
    with right:
        custom_ci = st.slider(
            "Custom regional electricity intensity (illustrative kg CO2e/kWh)",
            min_value=0.0, max_value=0.50, value=0.04, step=0.01,
            key="lab_custom_ci",
        )

    st.markdown("**2. Choose where the scenario should apply**")
    labels = {a["id"]: f'{a["name"]} ({a["region"]})' for a in ACTIVITIES}
    chosen = st.multiselect(
        "Select eligible upstream processes to use custom electricity",
        options=list(ELIGIBLE_UPSTREAM),
        format_func=lambda value: labels[value],
        default=[],
        key="lab_selected_upstream",
        help=(
            "The facility's direct electricity always changes in the custom cases. "
            "Processes outside the region are ineligible, even if they supply the facility."
        ),
    )
    st.caption(
        "Imported chemical production remains on its original electricity supply: "
        "the supplier is outside the modeled regional boundary. "
        "Only an explicit selection changes eligible local upstream inputs."
    )

    result = toy_comparison(baseline_ci, custom_ci, chosen)
    st.markdown("**3. Compare the three scenarios**")
    _show_totals(result.totals, "illustrative kg CO2e / hypothetical unit SAF")
    st.caption(
        "Calculation: fixed invented non-electric impact (30 kg CO2e) + "
        "sum of each process's invented electricity demand × its assumed electricity intensity. "
        "All original amounts remain unchanged. This arithmetic omits actual LCA "
        "multi-output modeling, electricity markets, upstream emissions and network details."
    )
    with st.expander("See exactly which processes changed and why", expanded=True):
        st.dataframe(pd.DataFrame(result.rows), use_container_width=True, hide_index=True)
        st.caption(
            "This is a teaching change manifest, NOT a record of modified "
            "ecoinvent processes or verified openLCA product-system links."
        )

    st.markdown("**4. Explain your modeling decision**")
    student_note = st.text_area(
        "What changed? What would you verify before making a real regional LCA claim?",
        placeholder="Compare foreground-only with selected-upstream results; discuss geography, consumption mix and linking.",
        key="lab_student_reflection",
    )
    scenario_desc = ", ".join(labels[item] for item in chosen) if chosen else "No upstream processes selected"
    rows = [
        "# Regional electricity scenario lab — student notes",
        "",
        "**Evidence:** Invented teaching calculation, NOT LCIA/openLCA results.",
        f"**Original illustrative CI:** {baseline_ci:.2f} kg CO2e/kWh",
        f"**Regional illustrative CI:** {custom_ci:.2f} kg CO2e/kWh",
        f"**Selected upstream activities:** {scenario_desc}",
        "",
        "## Hypothetical results",
        *[f"- {title}: {result.totals[key]:.3f} illustrative kg CO2e / hypothetical unit SAF"
          for key, title in SCENARIO_LABELS.items()],
        "",
        "## Decisions and exclusions",
        *[f"- {r['Activity']}: {r['Decision']}" for r in result.rows],
        "",
        "## Student interpretation",
        student_note.strip() or "(not yet entered)",
        "",
        "## Caution",
        "Invented parameters; no database relinking or real LCIA was performed. "
        "Verify source mix, delivered voltage, eligible production geography, "
        "provider links, functional unit and LCIA method before making a claim.",
        "",
    ]
    st.download_button(
        "Download my scenario notes",
        data="\n".join(rows),
        file_name="electricity_scenario_student_notes.md",
        mime="text/markdown",
        key="lab_download_notes",
    )


def _report_lab() -> None:
    st.info(
        "Use an **instructor-prepared comparison package** containing only aggregate "
        "LCIA totals and descriptive notes. The instructor runs openLCA once; "
        "students need only this browser and a small JSON file. "
        "Uploading does not rerun or independently verify LCIA."
    )
    upload = st.file_uploader(
        "Upload the instructor's three-scenario comparison (.json)",
        type=["json"],
        key="lab_instructor_report_upload",
        help="No licensed inventory exchanges, background datasets, process formulas or exchange-level coefficients.",
    )
    if upload is None:
        st.caption(
            "No report selected. Ask your instructor for their classroom comparison file, "
            "or explore the built-in teaching simulation without uploading anything."
        )
        st.download_button(
            "Download blank comparison template",
            data=to_json(instructor_template()),
            file_name="classroom_comparison_TEMPLATE.json",
            mime="application/json",
            key="lab_template_download",
        )
        return

    try:
        report = parse_instructor_report(upload.getvalue())
    except ValueError as exc:
        st.error(f"The comparison file cannot be used: {exc}")
        return

    st.subheader(report["title"])
    st.warning(report["evidence_notice"])
    st.caption(
        f'Functional unit: **{report["functional_unit"]}** · '
        f'Impact category: **{report["impact_category"]}** · '
        f'Method: **{report["lcia_method"]}** · '
        f'Database: **{report["database"]}**'
    )
    _show_totals(report["results"], report["impact_unit"])
    st.markdown("**Documented scenario scope**")
    st.write(report["model_boundary"])
    if report["changed_processes"]:
        st.markdown("**Reported background changes**")
        for change in report["changed_processes"]:
            st.markdown(f"- {change}")
    st.markdown("**Limitations and source**")
    st.write(report["limitations"])
    st.caption(
        f'Prepared by: {report["prepared_by"]} · '
        f'Date of calculation: {report["calculation_date"]}. '
        "Values are supplied by the instructor; they have not been calculated by this app."
    )
    student_note = st.text_area(
        "Your interpretation: how much did changing the background matter, and why?",
        key="lab_report_reflection",
    )
    notes = [
        f'# {report["title"]}',
        "",
        "## Instructor-entered aggregate LCIA",
        f'Functional unit: {report["functional_unit"]}',
        f'Impact: {report["impact_category"]} ({report["impact_unit"]})',
        f'Method: {report["lcia_method"]}',
        f'Database: {report["database"]}',
        *[f'- {title}: {report["results"][key]:.8g} {report["impact_unit"]}'
          for key, title in SCENARIO_LABELS.items()],
        "",
        "## Student interpretation",
        student_note.strip() or "(not yet entered)",
        "",
        "## Evidence warning",
        report["evidence_notice"],
        "## Limitations",
        report["limitations"],
        "",
    ]
    st.download_button(
        "Download my comparison notes",
        data="\n".join(notes),
        file_name="electricity_lcia_comparison_notes.md",
        mime="text/markdown",
        key="lab_report_notes_download",
    )


def _instructor_authoring() -> None:
    with st.expander("Instructor only · create a results package without coding"):
        st.caption(
            "First calculate three distinct product systems in openLCA with the SAME "
            "functional unit, LCIA method, system model and linking policy. "
            "Record and inspect all intended provider links. "
            "Enter only aggregate LCIA totals here, never licensed LCI data. "
            "This form assembles a file; it does not perform or verify LCA."
        )
        col1, col2 = st.columns(2)
        with col1:
            title = st.text_input("Case title", "Regional electricity scenario comparison", key="lab_author_title")
            functional_unit = st.text_input("Functional unit", "1 kg SAF", key="lab_author_fu")
            category = st.text_input("Impact category", "Climate change", key="lab_author_category")
            impact_unit = st.text_input("LCIA impact unit", "kg CO2-eq", key="lab_author_unit")
            method = st.text_input("LCIA method and version", "", key="lab_author_method")
            database = st.text_input("Database, version and system model", "", key="lab_author_database")
        with col2:
            author = st.text_input("Calculated / reviewed by", "", key="lab_author_person")
            date = st.text_input("Calculation date (YYYY-MM-DD)", "", key="lab_author_date")
            baseline = st.number_input("Original background result", value=0.0, key="lab_author_baseline")
            foreground = st.number_input("Foreground-only result", value=0.0, key="lab_author_foreground")
            relinked = st.number_input("Selected-background result", value=0.0, key="lab_author_relinked")
        boundary = st.text_area("What changed, and which upstream links were eligible?", "", key="lab_author_boundary")
        processes = st.text_area(
            "Changed upstream activities (one description per line)", "",
            key="lab_author_processes",
        )
        limitations = st.text_area(
            "Evidence, limitations and assumptions (including geography / voltage / source)", "",
            key="lab_author_limitations",
        )
        confirmed = st.checkbox(
            "I compared these three distinct product systems in openLCA and inspected their provider links.",
            key="lab_author_confirm",
        )
        try:
            report = make_instructor_report(
                title=title, functional_unit=functional_unit,
                impact_category=category, impact_unit=impact_unit,
                lcia_method=method, database=database, prepared_by=author,
                calculation_date=date, model_boundary=boundary,
                limitations=limitations,
                results={
                    "baseline": baseline,
                    "foreground_only": foreground,
                    "selective_background": relinked,
                },
                changed_processes=[line for line in processes.splitlines() if line.strip()],
            )
        except ValueError as exc:
            st.caption(f"Complete the required evidence fields to enable download: {exc}")
        else:
            st.download_button(
                "Download classroom comparison package",
                data=to_json(report),
                file_name="classroom_comparison_INSTRUCTOR.json",
                mime="application/json",
                disabled=not confirmed,
                key="lab_author_download",
            )
            st.caption(
                "Share the file through your course site; students load it in the "
                "same tab. The package contains instructor-entered results, not verified proof."
            )


def render_classroom_lab() -> None:
    st.subheader("⚡ Electricity Scenario Lab — no installation, no coding")
    st.caption(
        "Explore the modeling decision first. Stay in this browser tab for "
        "the scenario comparison, scope inspection and downloadable reflection."
    )
    mode = st.radio(
        "Choose the learning mode",
        ("Interactive teaching example", "Instructor-calculated openLCA comparison"),
        horizontal=True,
        key="lab_mode",
    )
    if mode == "Interactive teaching example":
        _toy_lab()
    else:
        _report_lab()
    _instructor_authoring()
    st.divider()
    st.caption(
        "Advanced path: the remaining tabs support building a generation mix, "
        "reviewing authorized provider metadata and exporting to openLCA. "
        "The no-install scenario lab is separate from those licensed-data workflows."
    )
