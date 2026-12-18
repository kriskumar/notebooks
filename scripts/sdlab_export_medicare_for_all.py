"""Export SD Lab's Medicare for All notebook to apps/medicare_for_all.py.

SD Lab builds a generic explorer. This adds what the published explainer needs: every run is
paired with the same settings and the policy switched off, a six-panel key-outputs chart with an
at-a-glance table, a real header, and readable default chart selections.

    python scripts/sdlab_export_medicare_for_all.py [sdlab_notebook.py] [out.py]

Re-run it after SD Lab rebuilds the model, then re-verify the guide with the model-video skill
(--verify-only): the numbers in guides/medicare_for_all.json are checked against the model.
"""
import sys
from pathlib import Path

SDLAB = (Path.home() / "sdlab/models/macro_economic_impact_various_parts_economy_medicare"
         / "macro_economic_impact_various_parts_economy_medicare.py")
OUT = Path(__file__).resolve().parent.parent / "apps/medicare_for_all.py"

PARAMS = ["m4a_policy_switch", "policy_phase_in_time", "medicare_reimbursement_rate_relative_to_commercial",
          "drug_price_negotiation_rule", "financing_mix_payroll_tax_income_tax_deficit",
          "medical_school_and_residency_slot_policy", "global_interest_rates", "baseline_productivity_growth",
          "medical_technology_cost_trend", "crowding_out_coefficient"]

HEADER = '''@app.cell
def header(mo):
    mo.md(
        """
    # Medicare for All: what happens to health spending, jobs, GDP and the debt?

    A 20-year system dynamics model of a single-payer switch (year 0 = 2026). Ending cost-sharing
    raises demand, while lower payment rates, smaller administrative overhead and drug-price
    negotiation cut unit costs. Hospitals, insurers, workers and the federal budget respond
    through feedback loops. The **key outputs** below compare your settings (solid lines) with
    the same economy without the policy (dashed lines).

    *Built by SD Lab from a researched question: 40 elements, every constant tied to a cited
    source in the Analysis tab. It is an exploratory model, not a forecast.*
    """
    )
    return


'''

KEY_CELL = '''@app.cell
def key_outputs(baseline_results, go, mo, results):
    from plotly.subplots import make_subplots

    _key_labels = {
        "national_health_expenditure": "National Health Expenditure ($ trillion/yr (2026 dollars))",
        "real_gdp": "Real Gdp ($ trillion/yr (2026 dollars))",
        "health_sector_employment": "Health Sector Employment (million jobs)",
        "federal_debt": "Federal Debt ($ trillion (2026 dollars))",
        "patient_wait_time": "Patient Wait Time (days to new-patient appointment)",
        "hospital_bed_capacity": "Hospital Bed Capacity (thousand staffed beds)",
    }
    _titles = ["Health spending ($T/yr)", "Real GDP ($T/yr)", "Health-sector jobs (millions)",
               "Federal debt ($T)", "Wait for a new-patient visit (days)", "Staffed hospital beds (thousands)"]
    _fig = make_subplots(rows=2, cols=3, subplot_titles=_titles, horizontal_spacing=0.07, vertical_spacing=0.16)
    for _i, (_key, _name) in enumerate(_key_labels.items()):
        _r, _c = _i // 3 + 1, _i % 3 + 1
        _fig.add_trace(go.Scatter(x=baseline_results.index, y=baseline_results[_key], mode="lines",
                                  name=f"{_name} - no M4A", line=dict(color="#9ca3af", dash="dash"),
                                  showlegend=False), row=_r, col=_c)
        _fig.add_trace(go.Scatter(x=results.index, y=results[_key], mode="lines", name=_name,
                                  line=dict(color="#7c3aed", width=3), showlegend=False), row=_r, col=_c)
    _fig.update_layout(title="Key outputs: Medicare for All (solid) vs no Medicare for All (dashed)",
                       template="plotly_white", height=560, margin=dict(t=80, l=40, r=20, b=40))
    _fig.update_xaxes(title_text="Years from 2026", row=2)

    def _fmt(_key, _df, _t):
        _v = _df[_key].loc[_t]
        return f"{_v:,.0f}" if abs(_v) >= 100 else f"{_v:,.2f}"

    _rows = "\\n".join(
        f"| {_t} | " + " | ".join(f"{_fmt(_k, results, _t)} vs {_fmt(_k, baseline_results, _t)}" for _k in _key_labels) + " |"
        for _t in (5.0, 10.0, 20.0))
    _table = mo.md(
        "**At a glance: your settings vs no M4A**\\n\\n"
        "| Year | Health spending $T | Real GDP $T | Health jobs M | Federal debt $T | Wait days | Beds k |\\n"
        "|---|---|---|---|---|---|---|\\n" + _rows)
    mo.vstack([mo.ui.plotly(_fig), _table])
    return


'''


def _trim(src, var, keep):
    i = src.index(f"    {var} = mo.ui.multiselect(")
    j = src.index("        value=[", i); k = src.index("],\n", j)
    return src[:j] + "        value=[" + ", ".join(f'"{x}"' for x in keep) + src[k:]


def export(src: str) -> str:
    # 1. The run cell simulates twice: the user's settings, and the same settings with the policy off.
    start = src.index("    # Initial stock values")
    end_marker = '    results = pd.DataFrame(rows).set_index("time")\n    return (results,)\n'
    end = src.index(end_marker)
    body = src[start:end]
    for p in PARAMS:
        body = body.replace(f"{p}.value", f'_p["{p}"]')
    assert ".value" not in body.replace("time_step.value", "").replace("final_time.value", ""), "unconverted slider"
    body = "\n".join(("    " + l) if l.strip() else l for l in body.splitlines())
    new = ("    def _simulate(_p):\n" + body + '\n        return pd.DataFrame(rows).set_index("time")\n\n'
           "    _params = {\n" + "".join(f'        "{p}": {p}.value,\n' for p in PARAMS) + "    }\n"
           "    results = _simulate(_params)\n"
           '    baseline_results = _simulate({**_params, "m4a_policy_switch": 0.0})\n'
           "    return baseline_results, results\n")
    src = src[:start] + new + src[end + len(end_marker):]

    # 2. Header.
    h0 = src.index("@app.cell\ndef header(mo):"); h1 = src.index("@app.cell", h0 + 5)
    src = src[:h0] + HEADER + src[h1:]

    # 3. Key-outputs panel and an at-a-glance table, right after the sliders.
    cc = src.index("@app.cell\ndef chart_controls(mo):")
    src = src[:cc] + KEY_CELL + src[cc:]

    # 4. Explorer charts start with a readable selection; everything stays selectable.
    src = _trim(src, "stock_selector", ["Federal Debt ($ trillion (2026 dollars))"])
    src = _trim(src, "flow_selector", ["Bed Closures (thousand beds/yr)"])
    src = _trim(src, "aux_selector", ["National Health Expenditure ($ trillion/yr (2026 dollars))", "Federal Health Outlays ($ trillion/yr)",
                                      "Federal Tax Revenue ($ trillion/yr)", "Federal Deficit ($ trillion/yr)"])
    return src


if __name__ == "__main__":
    src_path = Path(sys.argv[1]) if len(sys.argv) > 1 else SDLAB
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else OUT
    out.write_text(export(src_path.read_text()))
    print("wrote", out)
