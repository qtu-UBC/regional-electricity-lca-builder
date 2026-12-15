# Implementation plan: selective background electricity relinking

**Status: proposal — no relinking implementation yet.**  
**Target:** openLCA 2 + a licensed, matching ecoinvent 3.12 cut-off database.  
**Design rule:** keep the existing Regional Electricity LCA Builder and its tested HV/MV exporter intact. Implement the smallest local-only extension that produces a correct, auditable comparison. Reuse `olca-ipc` / `olca-schema` where they fit; **do not require Wurst or premise** to complete the initial use case.

## 1. User problem

The current tool builds a four-process custom HV→MV supply chain and exports a customized **1 kWh MV electricity** foreground provider. A user can link a foreground SAF plant's direct electricity input to this provider. **Nothing automatically changes the original electricity providers inside upstream ecoinvent processes**, such as a regional hydrogen process or a chemicals process.

A useful extension is not "replace electricity everywhere." It is **replace eligible electricity inputs in selected upstream processes that are actually part of a chosen product system, then reconnect that system to the modified copies**, leaving the licensed baseline intact.

### Scope for the first working example

Use a *synthetic* foreground SAF-like process consuming a synthetic upstream hydrogen-like process. Only the upstream process's compatible MV electricity input is eligible for substitution. The system must demonstrate:

- Baseline: `SAF process → hydrogen process → original MV electricity`; direct foreground electricity may also use custom MV.
- Scenario: `SAF process (scenario copy) → hydrogen process (scenario copy) → custom MV electricity`.
- Original SAF and hydrogen processes must remain unchanged.
- The chosen electricity input's **flow UUID, flow property, unit and amount stay unchanged**; only the provider reference is replaced where validated.
- Unrelated upstream materials and electricity in excluded regions are unaffected.

Only after this passes synthetic and licensed-local tests should the feature be offered for real SAF projects.

## 2. What the existing code gives us

| Current module | Reusable capability | Do not assume |
|---|---|---|
| `app.py` | Supply scenario, approved provider selections, export/download UX | Public Streamlit Cloud can safely host licensed background inventories |
| `mv_market.py` | Four-process custom HV/MV chain; deterministic UUIDs; topology/replication checks | Current MV template copier preserves all ecoinvent parameters and uncertainty metadata |
| `openlca_jsonld.py` | Minimal foreground JSON-LD process and ZIP export; stable reference-link construction | Minimal exchange serialization is sufficient for cloning arbitrary background processes |
| `instructor/extract_mv_adapter.py` | Authorized local IPC access to a matching `.zolca` | Three-process extraction covers other upstream manufacturing activities |
| `tests/` and GitHub Actions | Synthetic regression tests and Streamlit startup checks | They validate behavior in a licensed live openLCA database |

**Important engineering choice:** For upstream background process cloning, favor **full `olca-schema` model read/copy through local IPC** over the existing reduced MV-exchange extractor. Parameterized formulas, uncertainty data, process documentation and exchange identifiers must not be silently lost.

### Conceptual process graph

```mermaid
flowchart LR
    C["Custom regional MV electricity<br/>(already built)"]
    E["Original regional MV electricity"]
    H["Original hydrogen<br/>(ecoinvent background)"]
    F["Original SAF foreground"]
    H2["Scenario-copy hydrogen"]
    F2["Scenario-copy SAF foreground"]
    E --> H --> F
    C --> F
    C --> H2 --> F2
    C --> F2
    H -. "original unchanged" .-> H2
    F -. "original unchanged" .-> F2
```

**The arrows are provider-to-consumer supply relationships, not a claim that the original and modified process graphs are simultaneously used in one product system.** The reference product system and the scenario product system must be calculated separately.

## 3. Minimal workflow

The first release is a **local instructor/practitioner feature**, not a public Streamlit Cloud feature.

1. **Select target:** On a machine with openLCA IPC running, select a foreground root process and the imported custom HV/MV electricity provider. Confirm the exact background database.
2. **Discover:** Traverse the actual upstream links (with a configurable small hop cap), and list electricity exchanges in eligible *unit processes*. Show original supplier, process geography, voltage, flow UUID, amount and source process UUID. Differentiate **existing product-system links** from a process's merely suggested **default provider**.
3. **Review / dry run:** The user explicitly checks which upstream activities and specific electricity exchanges should change. Default selection is **none**. Filter by process geography, compatible electricity product flow/voltage, and scenario intent. Show a clear exclusion reason for ineligible inputs.
4. **Clone and relink locally:** Create fresh process UUIDs for the selected upstream processes. Change only the selected electricity default-provider references. Also clone and relink **every required downstream parent on the path back to the chosen foreground root**, or construct a new product system with equivalent explicit links. Preserve the original process names/IDs/data unchanged.
5. **Build scenario product system:** Re-create the product system with explicit, inspected links to the scenario copies, not just the original background processes. Report any ambiguous, missing, unmatched, duplicated or overridden links. Fail closed if critical links are unresolved.
6. **Compare:** Calculate baseline and scenario with an identical functional unit, linking policy, LCIA method and database. Output a process/exchange change manifest and a comparison report.

**MVP path:** one selected upstream unit process one hop from a foreground root. A second upstream depth, multiple branches, existing manually customized product systems, and arbitrary database-wide changes are later extensions—not hidden MVP dependencies.

## 4. Required functional boundaries and safeguards

**Eligibility rules**

- Match provider to input using the **exact electricity product-flow UUID**, compatible flow property/unit, and verified voltage. Similar names are not enough.
- Verify custom provider has a compatible quantitative reference **output**, and that the replaced exchange is an actual **product input**, not elementary electricity, a waste flow or a production exchange.
- Filter **process geography** deliberately. Do not replace imported hydrogen or chemicals made in another region merely because their purchaser is in Northwest Ontario.
- Protect against extra electricity loss multipliers: the new custom MV market already includes the selected HV/MV network burdens and self-consumption.
- Support direct **medium-voltage** electricity first. High voltage is optional when the existing exporter produces a compatible HV provider. Do not silently use MV to replace low-voltage/high-voltage input.
- Leave input quantities, units, prices, allocation, non-electric exchanges, and process reference outputs unchanged; a changed provider is **not** proof of unchanged model results.

**Graph consistency**

- Keep a visited set when traversing upstream, because self-supply and cyclic dependencies occur in ecoinvent.
- Use stable **scenario-specific UUIDs** derived from source ID + source fingerprint + new-provider ID + the exact approved exchange changes. Do not reuse original process UUIDs or overwrite them.
- Build a mapping from each original process ID to its scenario-copy ID and rewrite **downstream links** to point to copies. Include self-references and shared upstream nodes when applicable.
- Crucially, an openLCA exchange's `defaultProvider` is only a *candidate* for a product-system link: existing product-system links can override it. **Do not declare success until the scenario product system actually references the modified activities.** See [openLCA Exchange schema](https://greendelta.github.io/olca-schema/classes/Exchange.html) and [product-system creation](https://greendelta.github.io/openLCA2-manual/prod_sys/Creating.html).
- The initial implementation should **rebuild fresh product systems from the chosen root** with a controlled linking configuration. Migration of users' pre-existing manually connected product systems requires a separate later design.

**Data fidelity and licensing**

- Copy full local process models where supported; never silently discard parameters/formulas, exchange uncertainty, allocation factors, reference products, or existing process metadata. If lossless copying cannot be demonstrated for a process type, **block its modification** and explain why.
- Run only in a **licensed local** openLCA environment. Never upload ecoinvent-derived process contents, coefficients, or modified databases to public Streamlit Cloud or GitHub. Public tests must use synthetic fixtures.
- Use a **test copy of the database** and create-only operations. No update/delete/overwrite of original ecoinvent process UUIDs; if a would-be copy UUID already exists with different content, stop.
- Scenario metadata and public README examples can use source titles/IDs and conceptual diagrams, but treat detailed source inventories and change manifests as local licensed working files.

## 5. Proposed modules (no need to refactor the current exporter)

| Proposed path | Responsibility |
|---|---|
| `instructor/relink_discovery.py` | Local IPC reads, target discovery and bounded upstream link traversal |
| `background_relink.py` | Pure-Python eligibility rules, planning, graph mapping, immutable change-set / audit records |
| `instructor/relink_apply.py` | Clone complete process models in authorized openLCA, write local copies, verify created references |
| `instructor/relink_cli.py` | Initial local command-line entrypoint with **preview** and explicit **apply** |
| `tests/test_background_relink.py` | Fully synthetic graph, provider, safety and idempotency tests |
| `docs/BACKGROUND_RELINKING_TUTORIAL.md` (later) | Practitioner instructions after licensed-local validation |

Prefer a **pure core** and a narrow IPC adapter. Do not put licensed database access in `app.py` or deploy the relinking engine to Streamlit Cloud in v1. A local UI can follow once the CLI is correct and tested.

### Suggested preview output

The first test should show a human-readable table and a machine-readable JSON manifest:

| Process | Original electricity provider | Proposed replacement | Reason / result |
|---|---|---|---|
| Eligible local hydrogen unit process | Original Ontario MV | Imported custom Northwest MV | Eligible, awaiting explicit approval |
| Imported chemicals from a different region | Its original electricity market | **Unchanged** | Geography outside scenario |
| Local low-voltage process | Original LV | **Unchanged** | Voltage/product flow not compatible |

Manifest: source database and fingerprint, reference root UUID, selected exchange internal IDs and flow UUIDs, original/new provider UUIDs, parent process paths, destination copy UUIDs, reviewer approval, software version, validation status. Store full local inventory information only on the authorized workstation.

## 6. Build sequence and acceptance gates

### Gate A — Technical proof of cloning (first implementation task)

- In synthetic and disposable local openLCA data, **read a complete upstream unit process**, clone it with a new UUID and name, and change only one compatible electricity default provider.
- Check the original process remains byte-for-byte or schema-equivalent unchanged; check the scenario clone retains all other exchanges, parameters and metadata.
- Re-read the created copy via IPC; confirm exact expected provider ID, source electricity input flow, and amount. If fidelity fails, **stop and adjust the approach before writing a larger engine**.

**Acceptance:** Copy is structurally valid, traceable and non-destructive.

### Gate B — Graph-safe linking

- Start from a synthetic SAF→hydrogen→electricity chain.
- Clone modified hydrogen **and the required foreground parent**, or prove a freshly built product system explicitly links to the clone.
- Include tests with: unrelated upstream process; wrong region; wrong voltage/flow ID; multiple electricity exchanges; shared supplier; self-loop; an existing contradictory product-system provider link.
- A dry-run must produce a plan without mutating the database. Apply must require explicit user confirmation.

**Acceptance:** Both original and scenario product systems link to the *intended* electricity provider at every tested path; no original process is altered.

### Gate C — Licensed-local openLCA comparison

- Test on the authorized ecoinvent 3.12 cut-off workstation using **one deliberately chosen upstream process**, with a clear regional eligibility rationale.
- Calculate baseline and scenario with matching 1 kWh or product-level functional unit and identical LCIA method.
- Inspect all changed links in openLCA and compare numerical results with a **manual local clone** as a control. Record which results are actually expected to change.
- Re-run the same change set to verify deterministic identity, duplicate handling and no accidental modification of original datasets.

**Acceptance:** Deterministic local reproduction + auditable manifest + no unexplained inventory changes. This does not verify regional representativeness.

### Gate D — Usability and distribution

- Add an **Instructor/Advanced — Background relinking** interface only after Gates A–C pass. Keep it separate from the deployed student cloud app.
- Show **Preview → Exclusions → Approve → Apply → Verify** states and a clear "local licensed data" warning.
- Provide a report comparing *baseline*, *foreground-only custom MV* and *foreground + selected upstream relinking*. Update the instructor tutorial and README when these results have actually been reproduced.

**Acceptance:** A new instructor can complete the workflow using the written guide without editing process UUIDs or JSON by hand.

### Later, only if needed

- More upstream hops/branches and saved custom product-system link maps.
- Multi-voltage electricity relinking and explicit geographic trade/transfers.
- Batch-processing or large background transformations; **evaluate Wurst / premise here**, rather than rebuilding their full functionality by default.
- Alternative source-database versions/system models and uncertainty/Monte Carlo comparisons after separate validation.

## 7. Done / not done definition

**MVP done** means: a user can choose a compatible upstream activity in a known foreground product system, preview the change, create local scenario copies without touching ecoinvent originals, produce a new correctly linked product system, calculate LCIA and inspect an auditable difference report.

**MVP not done** if it only changes an input's default provider while the product system still uses the old upstream activity; if it uses MV electricity for an incompatible input; if metadata/uncertainty are silently dropped; or if it silently replaces suppliers in unrelated regions.

## 8. Immediate next task

**Implement Gate A only:** a local proof-of-concept that clones a **synthetic unit process via openLCA IPC** with an electricity-provider substitution, then reads it back to check fidelity. This is the lowest-risk test of whether the extension can stay within our existing lightweight architecture.

**Research references:** [openLCA IPC get descriptors](https://greendelta.github.io/openLCA-ApiDoc/data/get_descriptors.html), [insert or update](https://greendelta.github.io/openLCA-ApiDoc/data/put.html), [create product system](https://greendelta.github.io/openLCA-ApiDoc/data/create-system.html), and [Exchange/default-provider semantics](https://greendelta.github.io/olca-schema/classes/Exchange.html).
