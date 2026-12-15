# Browser-first Electricity Scenario Lab (student guide)

**Audience:** BEST 402 / BEST 502 students. **Installations:** none. **Coding:** none. **Switching software:** none for the browser exercise.

## Start here

Open the course's deployed Regional Electricity LCA Builder Streamlit link and choose **Start · Scenario Lab** (the first tab). You do not need ecoinvent, openLCA, Python, a provider library, or an uploaded file for the first activity.

### Part A — Explore with invented teaching numbers (15–25 minutes)

1. Keep the default **Interactive teaching example** mode.
2. Look at the two electricity intensities. Both are **illustrative input assumptions**, not measured Northwest Ontario factors, ecoinvent factors, or LCIA outputs.
3. Observe the three impact totals. The artificial model holds non-electric impact fixed at 30 kg CO2e, then adds four invented electricity demands multiplied by the chosen electricity-intensity assumptions.
4. Select **Local hydrogen production** in the upstream selector. What changes from the foreground-only case? Why does the original baseline stay unchanged?
5. Select **Local water treatment** too. Compare all three scenarios again.
6. Open the built-in **See exactly which processes changed and why** table. Explain why **Imported chemical production** is excluded. Why should purchasing a product locally *not* automatically change the electricity used to manufacture it elsewhere?
7. Set the original and custom illustrative intensity to the same value. What happens? What does this show about scenario sensitivity?
8. Write 3–5 sentences in the interpretation field and choose **Download my scenario notes**.

**Deliverable:** one Markdown reflection file; no calculations or file conversions outside the browser.

**Questions to answer:**

- What does changing *only* direct electricity leave unchanged?
- Which upstream process may legitimately use the regional scenario, and what evidence would be needed to justify it?
- What is the distinction between a regional **generation** mix, a delivered **consumption** mix, and the life-cycle intensity of a specific electricity market?
- Does a lower electricity-intensity assumption guarantee lower impact in every LCIA category?
- Why is a change in a toy arithmetic model NOT evidence of an actual ecoinvent background transformation?

### Part B — Optional instructor-calculated comparison (10–20 minutes)

If your instructor shares a file named `classroom_comparison_INSTRUCTOR.json`, remain on the **same first tab**, change the mode to **Instructor-calculated openLCA comparison**, and upload it.

Read the provenance: functional unit, LCIA category, method/version, background database, calculation date, model boundary and known limitations. Compare baseline, foreground-only and selectively relinked results, then download your second reflection. You do **not** have to open openLCA or install Python.

**Important:** These values were **entered** by the instructor, not calculated or independently verified by the Streamlit app. Do not treat the report as a validated emissions factor or proof that relinking occurred. Discuss the source/model assumptions before using the results.

## For the instructor: preparing one small report without writing code

Use **Instructor only · create a results package without coding** at the bottom of the Scenario Lab.

1. On an authorized licensed workstation, build and verify **three distinct openLCA product systems**:
   - Baseline (original supply throughout).
   - Foreground-only custom electricity (direct facility electricity changed).
   - Foreground plus selected upstream (verified eligible suppliers changed; original source activities unchanged).
2. Keep the functional unit, LCIA category, method/version, database, linking policy, and impact units identical.
3. Inspect product-system provider links; changing `defaultProvider` metadata alone does **not** prove a product system actually uses the modified process.
4. In the first tab's instructor expander, enter the three aggregate LCIA totals, scope, provenance, limitations and changed-activity **descriptions**. Confirm the provider-link check and download the JSON file.
5. Distribute only this **aggregate** classroom result package through the course site. It should contain **no licensed process exchanges, LCI matrices, modified ecoinvent datasets, formulas, or sensitive detailed inventory**.
6. Students upload the file in the browser on the first tab. They need no separate application.

The report form is a handoff convenience, **not** the background-relinking engine or an assurance mechanism. Do not enter made-up LCIA results in it. If no three-scenario comparison is actually available, use Part A only and leave the report unpublished.

## What the Scenario Lab does / does not do

| Does | Does not |
|---|---|
| Run immediately on hosted Streamlit with no account-specific data | Calculate LCI/LCIA on ecoinvent |
| Illustrate scope-sensitive electricity substitution | Automatically relink live openLCA product systems |
| Explain eligible, excluded and selected process choices | Establish that Northwest generation is equivalent to local consumption |
| Compare instructor-supplied aggregate results | Verify those results or reproduce their openLCA provider links |
| Export student reflections for assessment | Redistribute licensed background inventory data |

## Later advanced workflow

The original app tabs **Build supply mix → Select providers → Export to openLCA** remain available for students/instructors conducting actual licensed LCA modeling. Those advanced tasks still require an authorized local openLCA setup and instructor-reviewed data.

The planned local upstream relinking engine is documented separately in [the implementation plan](../docs/BACKGROUND_ELECTRICITY_RELINKING_PLAN.md). A no-install cloud lab should never pretend it can access or transform restricted licensed background databases.
