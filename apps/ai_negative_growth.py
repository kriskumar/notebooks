# /// script
# requires-python = ">=3.12"
# dependencies = [
#     "marimo",
#     "plotly>=5.18.0",
#     "pandas>=2.0.0",
#     "numpy>=1.24.0",
# ]
# ///
"""
Ai Negative Growth — Interactive Explorer

System dynamics model with inline Euler integration.
3 stocks, 4 flows, 14 parameters, 13 computed variables.

No PySD required — runs in WASM/Pyodide.
"""

import marimo

app = marimo.App(width="medium")


@app.cell
def imports():
    import marimo as mo
    import plotly.graph_objects as go
    import pandas as pd
    import numpy as np

    return go, mo, np, pd


@app.cell
def run_simulation(
    ai_growth_rate,
    ai_productivity_gain,
    ai_productivity_max,
    base_consumption,
    consumption_gain,
    depreciation_fraction,
    displacement_speed,
    min_labor_share,
    mpc_owners,
    mpc_spread,
    mpc_workers,
    owner_reinvestment_rate,
    ubi_rate,
    worker_savings_rate,
    final_time,
    np,
    pd,
    time_step,
):
    # Initial stock values
    ai_adoption = 0.01
    labor_share = 0.6
    capital_stock = 100.0
    effective_mpc = 0  # Will be computed in loop
    ubi_boost = 0  # Will be computed in loop
    effective_mpc_with_ubi = 0  # Will be computed in loop
    multiplier_denom = 0  # Will be computed in loop
    keynesian_multiplier = 0  # Will be computed in loop
    autonomous_consumption = 0  # Will be computed in loop
    gdp = 0  # Will be computed in loop
    effective_savings_rate = 0  # Will be computed in loop
    worker_income = 0  # Will be computed in loop
    owner_income = 0  # Will be computed in loop
    ubi_transfer = 0  # Will be computed in loop
    real_gdp = 0  # Will be computed in loop
    supply_side_capacity = 0  # Will be computed in loop

    rows = []
    t = 0.0
    dt = time_step.value
    t_end = final_time.value

    while t <= t_end + dt / 2:
        # Flows and computed variables (dependency order)
        ai_adoption_growth = (ai_growth_rate.value * ai_adoption * (1 - ai_adoption))
        labor_displacement_flow = (displacement_speed.value * ai_adoption * (labor_share - min_labor_share.value))
        capital_depreciation = (depreciation_fraction.value * capital_stock)
        effective_mpc = ((mpc_workers.value * labor_share) + (mpc_owners.value * (1 - labor_share)))
        ubi_boost = (mpc_spread.value * ubi_rate.value * (1 - labor_share) * ai_adoption)
        autonomous_consumption = (base_consumption.value + (consumption_gain.value * ai_adoption))
        effective_savings_rate = ((worker_savings_rate.value * labor_share) + (owner_reinvestment_rate.value * (1 - labor_share)))
        supply_side_capacity = (capital_stock * (1 + (ai_productivity_max.value * ai_adoption)))
        effective_mpc_with_ubi = (effective_mpc + ubi_boost)
        multiplier_denom = max(0.05, (1 - effective_mpc_with_ubi))
        keynesian_multiplier = (1 / max(multiplier_denom, 1e-6))
        gdp = (autonomous_consumption * keynesian_multiplier)
        gross_investment = (effective_savings_rate * gdp)
        worker_income = (gdp * labor_share)
        owner_income = (gdp * (1 - labor_share))
        real_gdp = (gdp * (1 + (ai_productivity_gain.value * ai_adoption)))
        ubi_transfer = (ubi_rate.value * owner_income)

        rows.append(
            {
                "time": t,
                "ai_adoption": ai_adoption,
                "labor_share": labor_share,
                "capital_stock": capital_stock,
                "ai_adoption_growth": ai_adoption_growth,
                "labor_displacement_flow": labor_displacement_flow,
                "gross_investment": gross_investment,
                "capital_depreciation": capital_depreciation,
                "effective_mpc": effective_mpc,
                "ubi_boost": ubi_boost,
                "effective_mpc_with_ubi": effective_mpc_with_ubi,
                "multiplier_denom": multiplier_denom,
                "keynesian_multiplier": keynesian_multiplier,
                "autonomous_consumption": autonomous_consumption,
                "gdp": gdp,
                "effective_savings_rate": effective_savings_rate,
                "worker_income": worker_income,
                "owner_income": owner_income,
                "ubi_transfer": ubi_transfer,
                "real_gdp": real_gdp,
                "supply_side_capacity": supply_side_capacity,
            }
        )

        # Euler integration
        ai_adoption += dt * ai_adoption_growth
        ai_adoption = max(ai_adoption, 0)
        labor_share += dt * (0 - labor_displacement_flow)
        labor_share = max(labor_share, 0)
        capital_stock += dt * (gross_investment - capital_depreciation)
        capital_stock = max(capital_stock, 0)
        t += dt

    results = pd.DataFrame(rows).set_index("time")
    return (results,)


@app.cell
def header(mo):
    mo.md(
        """
    # Ai Negative Growth — Interactive Explorer

    **Stocks:** 3 | **Flows:** 4 | **Parameters:** 14 | **Computed:** 13

    Adjust the sliders below to change parameters and see how the model responds in real time.
    """
    )
    return


@app.cell
def time_controls(mo):
    final_time = mo.ui.number(
        value=60, start=1, stop=600, step=1, label="Final Time"
    )
    time_step = mo.ui.number(
        value=0.25, start=0.1, stop=5.0, step=0.1, label="Time Step"
    )
    mo.hstack([final_time, time_step], justify="start", gap=1)
    return final_time, time_step


@app.cell
def parameter_controls(mo):
    mpc_workers = mo.ui.slider(
        value=0.9, start=0.0, stop=1.0, step=0.01,
        label="Mpc Workers (fraction)",
    )
    mpc_owners = mo.ui.slider(
        value=0.2, start=0.0, stop=1.0, step=0.01,
        label="Mpc Owners (fraction)",
    )
    mpc_spread = mo.ui.slider(
        value=0.7, start=0.0, stop=1.0, step=0.01,
        label="Mpc Spread (fraction)",
    )
    base_consumption = mo.ui.slider(
        value=38.0, start=0.0, stop=190.0, step=1.9,
        label="Base Consumption (index)",
    )
    consumption_gain = mo.ui.slider(
        value=2.0, start=0.0, stop=10.0, step=0.1,
        label="Consumption Gain (index)",
    )
    ai_growth_rate = mo.ui.slider(
        value=0.4, start=0.1, stop=2.0, step=0.019,
        label="Ai Growth Rate (1/year)",
    )
    min_labor_share = mo.ui.slider(
        value=0.05, start=0.0, stop=0.3, step=0.003,
        label="Min Labor Share (fraction)",
    )
    displacement_speed = mo.ui.slider(
        value=0.1, start=0.01, stop=0.5, step=0.0049,
        label="Displacement Speed (1/year)",
    )
    worker_savings_rate = mo.ui.slider(
        value=0.07, start=0.0, stop=0.5, step=0.005,
        label="Worker Savings Rate (fraction)",
    )
    owner_reinvestment_rate = mo.ui.slider(
        value=0.03, start=0.0, stop=0.5, step=0.005,
        label="Owner Reinvestment Rate (fraction)",
    )
    depreciation_fraction = mo.ui.slider(
        value=0.05, start=0.01, stop=0.2, step=0.0019,
        label="Depreciation Fraction (1/year)",
    )
    ai_productivity_gain = mo.ui.slider(
        value=0.8, start=0.0, stop=5.0, step=0.05,
        label="Ai Productivity Gain (dimensionless)",
    )
    ai_productivity_max = mo.ui.slider(
        value=3.0, start=0.5, stop=10.0, step=0.095,
        label="Ai Productivity Max (dimensionless)",
    )
    ubi_rate = mo.ui.slider(
        value=0.0, start=0.0, stop=0.9, step=0.009,
        label="Ubi Rate (fraction)",
    )
    mo.vstack(
        [
        mpc_workers,
        mpc_owners,
        mpc_spread,
        base_consumption,
        consumption_gain,
        ai_growth_rate,
        min_labor_share,
        displacement_speed,
        worker_savings_rate,
        owner_reinvestment_rate,
        depreciation_fraction,
        ai_productivity_gain,
        ai_productivity_max,
        ubi_rate,
        ]
    )
    return (
        ai_growth_rate,
        ai_productivity_gain,
        ai_productivity_max,
        base_consumption,
        consumption_gain,
        depreciation_fraction,
        displacement_speed,
        min_labor_share,
        mpc_owners,
        mpc_spread,
        mpc_workers,
        owner_reinvestment_rate,
        ubi_rate,
        worker_savings_rate,
    )


@app.cell
def chart_controls(mo):
    stock_selector = mo.ui.multiselect(
        options={"Ai Adoption (fraction)": "ai_adoption", "Labor Share (fraction)": "labor_share", "Capital Stock (index)": "capital_stock"},
        value=["Ai Adoption (fraction)", "Labor Share (fraction)", "Capital Stock (index)"],
        label="Stock variables",
    )
    flow_selector = mo.ui.multiselect(
        options={"Ai Adoption Growth (fraction/year)": "ai_adoption_growth", "Labor Displacement Flow (fraction/year)": "labor_displacement_flow", "Gross Investment (index/year)": "gross_investment", "Capital Depreciation (index/year)": "capital_depreciation"},
        value=["Ai Adoption Growth (fraction/year)", "Labor Displacement Flow (fraction/year)", "Gross Investment (index/year)", "Capital Depreciation (index/year)"],
        label="Flow variables",
    )
    aux_selector = mo.ui.multiselect(
        options={"Effective Mpc (fraction)": "effective_mpc", "Ubi Boost (fraction)": "ubi_boost", "Effective Mpc With Ubi (fraction)": "effective_mpc_with_ubi", "Multiplier Denom (fraction)": "multiplier_denom", "Keynesian Multiplier (dimensionless)": "keynesian_multiplier", "Autonomous Consumption (index)": "autonomous_consumption", "Gdp (index)": "gdp", "Effective Savings Rate (fraction)": "effective_savings_rate", "Worker Income (index)": "worker_income", "Owner Income (index)": "owner_income", "Ubi Transfer (index)": "ubi_transfer", "Real Gdp (index)": "real_gdp", "Supply Side Capacity (index)": "supply_side_capacity"},
        value=["Effective Mpc (fraction)", "Ubi Boost (fraction)", "Effective Mpc With Ubi (fraction)", "Multiplier Denom (fraction)", "Keynesian Multiplier (dimensionless)", "Autonomous Consumption (index)", "Gdp (index)", "Effective Savings Rate (fraction)", "Worker Income (index)", "Owner Income (index)", "Ubi Transfer (index)", "Real Gdp (index)", "Supply Side Capacity (index)"],
        label="Auxiliary variables",
    )
    return stock_selector, flow_selector, aux_selector


# >>> guide-retrofit (generated by text2simulate; re-run the retrofit to update) >>>
@app.cell
def _():
    # [guide-retrofit]
    def guide_resolve(root, key):
        import re as _re
        _m = _re.match(r"^(.*?)(?::(final|max|min|mean)|@(-?[0-9.]+))?$", key)
        path, stat, at = _m.group(1), _m.group(2) or "final", _m.group(3)

        def _norm(x):
            return _re.sub(r"[^a-z0-9]+", "_", str(x).lower()).strip("_")

        cur = root
        parts = path.split(".")
        for i, p in enumerate(parts):
            if hasattr(cur, "columns"):
                cols = {_norm(c): c for c in cur.columns}
                cur = cur[cols[_norm(".".join(parts[i:]))]]
                break
            if isinstance(cur, dict):
                cur = cur[p]
            elif isinstance(cur, (list, tuple)):
                cur = cur[int(p)]
            else:
                cur = getattr(cur, p)
        return cur, stat, at


    def guide_metric(root, key):
        s, stat, at = guide_resolve(root, key)
        if isinstance(s, (int, float)):
            return float(s)
        if hasattr(s, "iloc"):
            if at is not None:
                idx = [float(i) for i in s.index]
                j = min(range(len(idx)), key=lambda k: abs(idx[k] - float(at)))
                return float(s.iloc[j])
            vals = [float(v) for v in s.values]
        else:
            vals = [float(v) for v in s]
            if at is not None:
                return vals[int(round(float(at)))]
        return {"final": vals[-1], "max": max(vals), "min": min(vals),
                "mean": sum(vals) / len(vals)}[stat]


    def guide_series(root, key):
        s, _, _ = guide_resolve(root, key)
        if isinstance(s, dict):
            return {str(k): (list(range(len(v))), [float(x) for x in v]) for k, v in s.items()}
        if hasattr(s, "iloc"):
            return {key: ([float(i) for i in s.index], [float(v) for v in s.values])}
        return {key: (list(range(len(s))), [float(v) for v in s])}
    return guide_metric, guide_series


@app.cell
def _(np, pd):
    # [guide-retrofit]
    def guide_rerun(_ui):
        class _V:
            def __init__(self, v):
                self.value = v
        ai_growth_rate = _V(_ui['ai_growth_rate'])
        ai_productivity_gain = _V(_ui['ai_productivity_gain'])
        ai_productivity_max = _V(_ui['ai_productivity_max'])
        base_consumption = _V(_ui['base_consumption'])
        consumption_gain = _V(_ui['consumption_gain'])
        depreciation_fraction = _V(_ui['depreciation_fraction'])
        displacement_speed = _V(_ui['displacement_speed'])
        min_labor_share = _V(_ui['min_labor_share'])
        mpc_owners = _V(_ui['mpc_owners'])
        mpc_spread = _V(_ui['mpc_spread'])
        mpc_workers = _V(_ui['mpc_workers'])
        owner_reinvestment_rate = _V(_ui['owner_reinvestment_rate'])
        ubi_rate = _V(_ui['ubi_rate'])
        worker_savings_rate = _V(_ui['worker_savings_rate'])
        final_time = _V(_ui['final_time'])
        time_step = _V(_ui['time_step'])
        ai_adoption = 0.01
        labor_share = 0.6
        capital_stock = 100.0
        effective_mpc = 0  # Will be computed in loop
        ubi_boost = 0  # Will be computed in loop
        effective_mpc_with_ubi = 0  # Will be computed in loop
        multiplier_denom = 0  # Will be computed in loop
        keynesian_multiplier = 0  # Will be computed in loop
        autonomous_consumption = 0  # Will be computed in loop
        gdp = 0  # Will be computed in loop
        effective_savings_rate = 0  # Will be computed in loop
        worker_income = 0  # Will be computed in loop
        owner_income = 0  # Will be computed in loop
        ubi_transfer = 0  # Will be computed in loop
        real_gdp = 0  # Will be computed in loop
        supply_side_capacity = 0  # Will be computed in loop

        rows = []
        t = 0.0
        dt = time_step.value
        t_end = final_time.value

        while t <= t_end + dt / 2:
            # Flows and computed variables (dependency order)
            ai_adoption_growth = (ai_growth_rate.value * ai_adoption * (1 - ai_adoption))
            labor_displacement_flow = (displacement_speed.value * ai_adoption * (labor_share - min_labor_share.value))
            capital_depreciation = (depreciation_fraction.value * capital_stock)
            effective_mpc = ((mpc_workers.value * labor_share) + (mpc_owners.value * (1 - labor_share)))
            ubi_boost = (mpc_spread.value * ubi_rate.value * (1 - labor_share) * ai_adoption)
            autonomous_consumption = (base_consumption.value + (consumption_gain.value * ai_adoption))
            effective_savings_rate = ((worker_savings_rate.value * labor_share) + (owner_reinvestment_rate.value * (1 - labor_share)))
            supply_side_capacity = (capital_stock * (1 + (ai_productivity_max.value * ai_adoption)))
            effective_mpc_with_ubi = (effective_mpc + ubi_boost)
            multiplier_denom = max(0.05, (1 - effective_mpc_with_ubi))
            keynesian_multiplier = (1 / max(multiplier_denom, 1e-6))
            gdp = (autonomous_consumption * keynesian_multiplier)
            gross_investment = (effective_savings_rate * gdp)
            worker_income = (gdp * labor_share)
            owner_income = (gdp * (1 - labor_share))
            real_gdp = (gdp * (1 + (ai_productivity_gain.value * ai_adoption)))
            ubi_transfer = (ubi_rate.value * owner_income)

            rows.append(
                {
                    "time": t,
                    "ai_adoption": ai_adoption,
                    "labor_share": labor_share,
                    "capital_stock": capital_stock,
                    "ai_adoption_growth": ai_adoption_growth,
                    "labor_displacement_flow": labor_displacement_flow,
                    "gross_investment": gross_investment,
                    "capital_depreciation": capital_depreciation,
                    "effective_mpc": effective_mpc,
                    "ubi_boost": ubi_boost,
                    "effective_mpc_with_ubi": effective_mpc_with_ubi,
                    "multiplier_denom": multiplier_denom,
                    "keynesian_multiplier": keynesian_multiplier,
                    "autonomous_consumption": autonomous_consumption,
                    "gdp": gdp,
                    "effective_savings_rate": effective_savings_rate,
                    "worker_income": worker_income,
                    "owner_income": owner_income,
                    "ubi_transfer": ubi_transfer,
                    "real_gdp": real_gdp,
                    "supply_side_capacity": supply_side_capacity,
                }
            )

            # Euler integration
            ai_adoption += dt * ai_adoption_growth
            ai_adoption = max(ai_adoption, 0)
            labor_share += dt * (0 - labor_displacement_flow)
            labor_share = max(labor_share, 0)
            capital_stock += dt * (gross_investment - capital_depreciation)
            capital_stock = max(capital_stock, 0)
            t += dt

        results = pd.DataFrame(rows).set_index("time")
        return results
    return (guide_rerun,)


@app.cell
def _(mo):
    # [guide-retrofit]
    recipe_dd = mo.ui.dropdown(options=['Baseline: AI displaces labour, no policy', 'UBI of 25% of owner income', 'UBI of 50%: near-full recovery', 'UBI of 75%: growth instead of decline', 'Partial automation (labour-share floor 0.30)', 'Slow AI adoption (0.2/yr)', 'Fast AGI adoption (0.8/yr)'], value='Baseline: AI displaces labour, no policy', label='Recipe')
    return (recipe_dd,)


@app.cell
def _(guide_metric, guide_rerun, guide_series, mo, recipe_dd):
    # [guide-retrofit]
    import plotly.graph_objects as _go
    _PLAN = {'Baseline: AI displaces labour, no policy': {'ai_growth_rate': 0.4, 'ai_productivity_gain': 0.8, 'ai_productivity_max': 3.0, 'base_consumption': 38.0, 'consumption_gain': 2.0, 'depreciation_fraction': 0.05, 'displacement_speed': 0.1, 'min_labor_share': 0.05, 'mpc_owners': 0.2, 'mpc_spread': 0.7, 'mpc_workers': 0.9, 'owner_reinvestment_rate': 0.03, 'ubi_rate': 0.0, 'worker_savings_rate': 0.07, 'final_time': 60, 'time_step': 0.25}, 'UBI of 25% of owner income': {'ai_growth_rate': 0.4, 'ai_productivity_gain': 0.8, 'ai_productivity_max': 3.0, 'base_consumption': 38.0, 'consumption_gain': 2.0, 'depreciation_fraction': 0.05, 'displacement_speed': 0.1, 'min_labor_share': 0.05, 'mpc_owners': 0.2, 'mpc_spread': 0.7, 'mpc_workers': 0.9, 'owner_reinvestment_rate': 0.03, 'ubi_rate': 0.25, 'worker_savings_rate': 0.07, 'final_time': 60, 'time_step': 0.25}, 'UBI of 50%: near-full recovery': {'ai_growth_rate': 0.4, 'ai_productivity_gain': 0.8, 'ai_productivity_max': 3.0, 'base_consumption': 38.0, 'consumption_gain': 2.0, 'depreciation_fraction': 0.05, 'displacement_speed': 0.1, 'min_labor_share': 0.05, 'mpc_owners': 0.2, 'mpc_spread': 0.7, 'mpc_workers': 0.9, 'owner_reinvestment_rate': 0.03, 'ubi_rate': 0.5, 'worker_savings_rate': 0.07, 'final_time': 60, 'time_step': 0.25}, 'UBI of 75%: growth instead of decline': {'ai_growth_rate': 0.4, 'ai_productivity_gain': 0.8, 'ai_productivity_max': 3.0, 'base_consumption': 38.0, 'consumption_gain': 2.0, 'depreciation_fraction': 0.05, 'displacement_speed': 0.1, 'min_labor_share': 0.05, 'mpc_owners': 0.2, 'mpc_spread': 0.7, 'mpc_workers': 0.9, 'owner_reinvestment_rate': 0.03, 'ubi_rate': 0.75, 'worker_savings_rate': 0.07, 'final_time': 60, 'time_step': 0.25}, 'Partial automation (labour-share floor 0.30)': {'ai_growth_rate': 0.4, 'ai_productivity_gain': 0.8, 'ai_productivity_max': 3.0, 'base_consumption': 38.0, 'consumption_gain': 2.0, 'depreciation_fraction': 0.05, 'displacement_speed': 0.1, 'min_labor_share': 0.3, 'mpc_owners': 0.2, 'mpc_spread': 0.7, 'mpc_workers': 0.9, 'owner_reinvestment_rate': 0.03, 'ubi_rate': 0.0, 'worker_savings_rate': 0.07, 'final_time': 60, 'time_step': 0.25}, 'Slow AI adoption (0.2/yr)': {'ai_growth_rate': 0.2, 'ai_productivity_gain': 0.8, 'ai_productivity_max': 3.0, 'base_consumption': 38.0, 'consumption_gain': 2.0, 'depreciation_fraction': 0.05, 'displacement_speed': 0.1, 'min_labor_share': 0.05, 'mpc_owners': 0.2, 'mpc_spread': 0.7, 'mpc_workers': 0.9, 'owner_reinvestment_rate': 0.03, 'ubi_rate': 0.0, 'worker_savings_rate': 0.07, 'final_time': 60, 'time_step': 0.25}, 'Fast AGI adoption (0.8/yr)': {'ai_growth_rate': 0.8, 'ai_productivity_gain': 0.8, 'ai_productivity_max': 3.0, 'base_consumption': 38.0, 'consumption_gain': 2.0, 'depreciation_fraction': 0.05, 'displacement_speed': 0.1, 'min_labor_share': 0.05, 'mpc_owners': 0.2, 'mpc_spread': 0.7, 'mpc_workers': 0.9, 'owner_reinvestment_rate': 0.03, 'ubi_rate': 0.0, 'worker_savings_rate': 0.07, 'final_time': 60, 'time_step': 0.25}}
    _BUILD = {'Baseline: AI displaces labour, no policy': {'results.gdp@0': 100.052632, 'results.gdp': 52.491973, 'results.keynesian_multiplier@0': 2.631579, 'results.keynesian_multiplier': 1.312299, 'results.capital_stock': 43.411725, 'results.real_gdp:max': 128.856993, 'results.real_gdp': 94.485552, 'results.labor_share': 0.054255, 'results.supply_side_capacity': 173.646901}, 'UBI of 25% of owner income': {'results.gdp': 67.056045, 'results.real_gdp': 120.70088, 'results.capital_stock': 52.750396}, 'UBI of 50%: near-full recovery': {'results.gdp': 92.805135, 'results.capital_stock': 68.954102, 'results.real_gdp': 167.049243}, 'UBI of 75%: growth instead of decline': {'results.gdp': 150.656117, 'results.gdp:min': 100.608627, 'results.real_gdp': 271.18101, 'results.capital_stock': 104.413973}, 'Partial automation (labour-share floor 0.30)': {'results.gdp': 67.983827, 'results.labor_share': 0.302321, 'results.real_gdp': 122.370888, 'results.capital_stock': 64.318523}, 'Slow AI adoption (0.2/yr)': {'results.gdp': 52.949716, 'results.real_gdp:max': 111.615649}, 'Fast AGI adoption (0.8/yr)': {'results.gdp': 52.401269, 'results.real_gdp:max': 145.815311}}
    _LABELS = {'results.gdp@0': 'GDP at start', 'results.gdp': 'GDP at year 60', 'results.keynesian_multiplier@0': 'multiplier at start', 'results.keynesian_multiplier': 'multiplier at year 60', 'results.capital_stock': 'capital stock at year 60 (start 100)', 'results.real_gdp:max': 'real GDP peak', 'results.real_gdp': 'real GDP at year 60', 'results.labor_share': 'labour share at year 60', 'results.supply_side_capacity': 'supply capacity at year 60', 'results.gdp:min': 'lowest GDP over the run'}
    _EXPECT = {'Baseline: AI displaces labour, no policy': 'GDP falls from 100 to about 52.5 and the multiplier from 2.63 to 1.31. Capital falls 57%. Real GDP peaks near 129, then ends below 100.', 'UBI of 25% of owner income': 'Not enough: GDP still falls to about 67.', 'UBI of 50%: near-full recovery': 'GDP ends at about 92.8, close to the starting level, and capital falls only to about 69.', 'UBI of 75%: growth instead of decline': 'GDP ends near 151, above the start. Redistribution turns the AI productivity gain into demand.', 'Partial automation (labour-share floor 0.30)': 'A softer collapse: GDP ends at about 68 with the labour share stuck at 0.30.', 'Slow AI adoption (0.2/yr)': 'The same destination (GDP about 53), but the real-GDP hump is much smaller (peak about 112).', 'Fast AGI adoption (0.8/yr)': 'The same destination again (GDP about 52.4), with a bigger, shorter boom (real GDP peak about 146).'}
    _PLOT = {'Baseline: AI displaces labour, no policy': ['results.gdp', 'results.real_gdp', 'results.capital_stock'], 'UBI of 25% of owner income': ['results.gdp', 'results.real_gdp'], 'UBI of 50%: near-full recovery': ['results.gdp', 'results.real_gdp'], 'UBI of 75%: growth instead of decline': ['results.gdp', 'results.real_gdp'], 'Partial automation (labour-share floor 0.30)': ['results.gdp', 'results.labor_share'], 'Slow AI adoption (0.2/yr)': ['results.gdp', 'results.real_gdp'], 'Fast AGI adoption (0.8/yr)': ['results.gdp', 'results.real_gdp']}
    _name = recipe_dd.value
    _root = {'results': guide_rerun(_PLAN[_name])}
    _rows = [{"metric": _LABELS.get(_k, _k), "observed at build": _v,
               "live run": round(guide_metric(_root, _k), 6)} for _k, _v in _BUILD[_name].items()]
    _fig = _go.Figure()
    for _key in _PLOT[_name]:
        for _lbl, (_x, _y) in guide_series(_root, _key).items():
            _fig.add_scatter(x=_x, y=_y, mode="lines", name=_LABELS.get(_lbl, _lbl))
    _fig.update_layout(height=340, template="plotly_white", margin=dict(l=40, r=20, t=30, b=40))
    guide_view = mo.vstack([
        mo.md("# Can advanced AI make the economy shrink?\n\n## Why this model\nIf AI replaces labour, income shifts from workers, who spend most of what they earn, to capital owners, who spend little of it. This model asks whether that shift alone can push **output down even while AI raises productive capacity**. It replicates the two mechanisms in *Will Advanced AI Lead to Negative Economic Growth?* (Aleximas, 2025):\n\n1. **Demand collapse.** As the labour share falls, the economy-wide propensity to consume falls, the Keynesian multiplier shrinks, and demand-determined GDP drops.\n2. **Capital decumulation.** Lower wages mean less saving, so investment falls below depreciation and the capital stock runs down.\n\nThe policy question is how much redistribution (a UBI funded from owner income) is needed to stop the decline.\n\n## Assumptions\n\n- **AI adoption** follows a logistic S-curve (`ai_growth_rate` 0.4/yr), starting at 1% of the economy.\n- **Labour share** starts at 0.60 and is displaced toward a floor (`min_labor_share` 0.05) at a speed proportional to AI adoption.\n- **Spending.** Workers spend 90% of income (`mpc_workers`) and owners spend 20% (`mpc_owners`). The effective MPC is the income-weighted mix, plus a UBI boost when `ubi_rate` is above 0.\n- **GDP is demand-determined:** autonomous consumption (38, rising slightly with AI) times the Keynesian multiplier `1 / (1 - MPC)`, with the denominator floored at 0.05.\n- **Real GDP** scales nominal GDP by an AI productivity gain (up to +80%). Supply capacity (capital × AI) is tracked separately and is never binding, so the economy is demand-constrained throughout.\n- **Capital** accumulates from a savings rate weighted by income shares (workers 7%, owners 3%) and depreciates at 5%/yr. Integration uses Euler steps of 0.25 years over 60 years.\n\n## Results\n\n1. **Demand collapses as AI displaces labour.** GDP falls from **100 to 52.5** (−48%) as the labour share drops from 0.60 to 0.05. The multiplier shrinks from **2.63 to 1.31**.\n2. **Capital runs down by 57%** (100 → 43.4). Supply capacity still ends at 174, far above the output demand can absorb: AI-era idle capacity.\n3. **Real GDP rises, then falls below where it started.** The productivity gain lifts real GDP to a peak of **128.9 (+28%)**, but the demand collapse wins and it ends at **94.5 (−5.5%)**.\n4. **Redistribution is the lever.** A UBI of 25% of owner income leaves GDP at 67. At 50% it recovers to **92.8**. At 75% it ends at **150.7**, above the starting level.\n5. **Partial automation softens but does not stop it.** With a labour-share floor of 0.30, GDP still falls to 68.0.\n6. **The speed of AI changes the path, not the destination.** With slow (0.2/yr) or fast (0.8/yr) adoption, GDP still ends near 52.5. Only the real-GDP hump changes: a peak of 111.6 when slow, 145.8 when fast.\n\n*Note:* the Analysis tab quotes an earlier calibration (a real-GDP hump of about +5% and a capital decline of about 65%). The numbers above come from the model as it is published now.\n\n## Reproduce the results with the sliders\n\nStart from the default sliders, change only the ones listed, and compare with the **observed at build** numbers. They come from running this exact model when the notebook was generated. You can also pick a recipe from the dropdown below to re-run it live.\n\n### 1. Baseline: AI displaces labour, no policy\n\n\n**Expect:** GDP falls from 100 to about 52.5 and the multiplier from 2.63 to 1.31. Capital falls 57%. Real GDP peaks near 129, then ends below 100.\n\n| metric | observed at build | check |\n|---|---|---|\n| GDP at start | 100.053 | ✓ [99.5, 100.5] |\n| GDP at year 60 | 52.492 | ✓ [51.5, 53.5] |\n| multiplier at start | 2.63158 | ✓ [2.6, 2.66] |\n| multiplier at year 60 | 1.3123 | ✓ [1.29, 1.33] |\n| capital stock at year 60 (start 100) | 43.4117 | ✓ [42, 45] |\n| real GDP peak | 128.857 | ✓ [127, 131] |\n| real GDP at year 60 | 94.4856 | ✓ [93, 96] |\n| labour share at year 60 | 0.054255 |  |\n| supply capacity at year 60 | 173.647 |  |\n\n### 2. UBI of 25% of owner income\n\n- Set **Ubi Rate (fraction)** to `0.25`\n\n**Expect:** Not enough: GDP still falls to about 67.\n\n| metric | observed at build | check |\n|---|---|---|\n| GDP at year 60 | 67.056 | ✓ [66, 68] |\n| real GDP at year 60 | 120.701 |  |\n| capital stock at year 60 (start 100) | 52.7504 |  |\n\n### 3. UBI of 50%: near-full recovery\n\n- Set **Ubi Rate (fraction)** to `0.5`\n\n**Expect:** GDP ends at about 92.8, close to the starting level, and capital falls only to about 69.\n\n| metric | observed at build | check |\n|---|---|---|\n| GDP at year 60 | 92.8051 | ✓ [92, 93.5] |\n| capital stock at year 60 (start 100) | 68.9541 | ✓ [67.5, 70.5] |\n| real GDP at year 60 | 167.049 |  |\n\n### 4. UBI of 75%: growth instead of decline\n\n- Set **Ubi Rate (fraction)** to `0.75`\n\n**Expect:** GDP ends near 151, above the start. Redistribution turns the AI productivity gain into demand.\n\n| metric | observed at build | check |\n|---|---|---|\n| GDP at year 60 | 150.656 | ✓ [148, 153] |\n| lowest GDP over the run | 100.609 | ✓ [100, 101] |\n| real GDP at year 60 | 271.181 |  |\n| capital stock at year 60 (start 100) | 104.414 |  |\n\n### 5. Partial automation (labour-share floor 0.30)\n\n- Set **Min Labor Share (fraction)** to `0.3`\n\n**Expect:** A softer collapse: GDP ends at about 68 with the labour share stuck at 0.30.\n\n| metric | observed at build | check |\n|---|---|---|\n| GDP at year 60 | 67.9838 | ✓ [67, 69] |\n| labour share at year 60 | 0.302321 | ✓ [0.29, 0.31] |\n| real GDP at year 60 | 122.371 |  |\n| capital stock at year 60 (start 100) | 64.3185 |  |\n\n### 6. Slow AI adoption (0.2/yr)\n\n- Set **Ai Growth Rate (1/year)** to `0.2`\n\n**Expect:** The same destination (GDP about 53), but the real-GDP hump is much smaller (peak about 112).\n\n| metric | observed at build | check |\n|---|---|---|\n| GDP at year 60 | 52.9497 | ✓ [52, 54] |\n| real GDP peak | 111.616 | ✓ [110, 113] |\n\n### 7. Fast AGI adoption (0.8/yr)\n\n- Set **Ai Growth Rate (1/year)** to `0.8`\n\n**Expect:** The same destination again (GDP about 52.4), with a bigger, shorter boom (real GDP peak about 146).\n\n| metric | observed at build | check |\n|---|---|---|\n| GDP at year 60 | 52.4013 | ✓ [51.5, 53.5] |\n| real GDP peak | 145.815 | ✓ [144, 148] |\n\n## Limitations\n\n- Demand-side only: prices, interest rates and monetary policy do not respond to the slump.\n- Owners' MPC is fixed. In reality, wealth effects and new AI-driven consumption could raise it.\n- No government budget constraint on the UBI, and no labour reallocation into new kinds of work.\n- The parameters are calibrated to reproduce the paper's illustrative paths, not estimated from data.\n"),
        mo.md("## Re-run a recipe live"),
        recipe_dd,
        mo.md(f"**Expect:** {_EXPECT[_name]}"),
        mo.ui.table(_rows, selection=None),
        *([mo.ui.plotly(_fig)] if _PLOT[_name] else []),
    ])
    return (guide_view,)
# <<< guide-retrofit <<<


@app.cell
def tabbed_content(guide_view, aux_selector, flow_selector, go, mo, results, stock_selector):
    # --- Analysis tab ---
    analysis_content = mo.vstack([
            mo.md("""
### Overview
Replicates and extends the two mechanisms from 'Will Advanced AI Lead to Negative Economic Growth?' (Aleximas, 2025). Mechanism 1 (Demand Collapse): calibrated to match GDP falling from 100 to 52.3 as labor_share drops from 0.60 to 0.05. Mechanism 2 (Capital Decumulation): calibrated for ~65% capital stock decline. Policy lever ubi_rate tests the sovereign wealth fund recommendation. Real GDP shows the initial inverted-U (rises ~5% before falling ~6%) matching the OLG model's +7.8%/-4.2% trajectory.

### Learning Objectives
- Understand how income redistribution between high-MPC and low-MPC agents collapses aggregate demand
- See how the Keynesian multiplier changes from 2.63 to 1.31 as labor share falls 0.60→0.05
- Trace the OLG capital decumulation: lower wages → less savings → capital falls 65%
- Explore why supply capacity (AI × capital) stays far above actual output (demand-constrained idle capacity)
- Test policy: how much redistribution via UBI is needed to prevent negative growth

### Customization Tips
- ubi_rate=0.5: near-full demand recovery (GDP~92.5); ubi_rate=0.75: GDP exceeds baseline
- min_labor_share=0.30 for partial automation (augmentation not full replacement)
- ai_growth_rate=0.8 for rapid AGI scenario; =0.2 for slow/gradual transition
- displacement_speed=0.3 for fast structural unemployment; =0.05 for slow adjustment
- mpc_owners=0.40 to test moderate owner consumption (less severe demand collapse)
"""),
    ])

    # --- Model Structure tab ---
    mermaid_diagram = mo.vstack([
        mo.md("## Model Structure"),
        mo.Html("""
            <style>
                .mermaid-container {
                    width: 100%;
                    height: 1200px;
                    overflow: auto;
                }
                .mermaid-container svg {
                    min-width: 1400px !important;
                    min-height: 1200px !important;
                }
            </style>
        """),
        mo.Html("<div class='mermaid-container'>"),
        mo.mermaid(
            """
    graph LR
        classDef stock fill:#4a90d9,stroke:#2c5f8a,color:white,stroke-width:3px
        classDef flow fill:#e8a838,stroke:#b8842c,color:white,stroke-width:2px
        classDef constant fill:#7bc67e,stroke:#5a9d5c,color:white
        classDef computed fill:#c084fc,stroke:#9333ea,color:white
    
        ai_adoption["Ai Adoption"]:::stock
        labor_share["Labor Share"]:::stock
        capital_stock["Capital Stock"]:::stock
        ai_adoption_growth(["Ai Adoption Growth"]):::flow
        labor_displacement_flow(["Labor Displacement Flow"]):::flow
        gross_investment(["Gross Investment"]):::flow
        capital_depreciation(["Capital Depreciation"]):::flow
        mpc_workers{{"Mpc Workers = 0.9"}}:::constant
        mpc_owners{{"Mpc Owners = 0.2"}}:::constant
        mpc_spread{{"Mpc Spread = 0.7"}}:::constant
        base_consumption{{"Base Consumption = 38.0"}}:::constant
        consumption_gain{{"Consumption Gain = 2.0"}}:::constant
        ai_growth_rate{{"Ai Growth Rate = 0.4"}}:::constant
        min_labor_share{{"Min Labor Share = 0.05"}}:::constant
        displacement_speed{{"Displacement Speed = 0.1"}}:::constant
        worker_savings_rate{{"Worker Savings Rate = 0.07"}}:::constant
        owner_reinvestment_rate{{"Owner Reinvestment Rate = 0.03"}}:::constant
        depreciation_fraction{{"Depreciation Fraction = 0.05"}}:::constant
        ai_productivity_gain{{"Ai Productivity Gain = 0.8"}}:::constant
        ai_productivity_max{{"Ai Productivity Max = 3.0"}}:::constant
        ubi_rate{{"Ubi Rate = 0.0"}}:::constant
        effective_mpc[/"Effective Mpc"/]:::computed
        ubi_boost[/"Ubi Boost"/]:::computed
        effective_mpc_with_ubi[/"Effective Mpc With Ubi"/]:::computed
        multiplier_denom[/"Multiplier Denom"/]:::computed
        keynesian_multiplier[/"Keynesian Multiplier"/]:::computed
        autonomous_consumption[/"Autonomous Consumption"/]:::computed
        gdp[/"Gdp"/]:::computed
        effective_savings_rate[/"Effective Savings Rate"/]:::computed
        worker_income[/"Worker Income"/]:::computed
        owner_income[/"Owner Income"/]:::computed
        ubi_transfer[/"Ubi Transfer"/]:::computed
        real_gdp[/"Real Gdp"/]:::computed
        supply_side_capacity[/"Supply Side Capacity"/]:::computed
    
        ai_adoption_growth ==>|"+"| ai_adoption
        labor_share ==>|"-"| labor_displacement_flow
        gross_investment ==>|"+"| capital_stock
        capital_stock ==>|"-"| capital_depreciation
    
        ai_growth_rate -.-> ai_adoption_growth
        ai_adoption -.-> labor_displacement_flow
        min_labor_share -.-> labor_displacement_flow
        displacement_speed -.-> labor_displacement_flow
        effective_savings_rate -.-> gross_investment
        gdp -.-> gross_investment
        depreciation_fraction -.-> capital_depreciation
        labor_share -.-> effective_mpc
        mpc_workers -.-> effective_mpc
        mpc_owners -.-> effective_mpc
        mpc_spread -.-> ubi_boost
        ubi_rate -.-> ubi_boost
        labor_share -.-> ubi_boost
        effective_mpc -.-> effective_mpc_with_ubi
        ubi_boost -.-> effective_mpc_with_ubi
        effective_mpc_with_ubi -.-> multiplier_denom
        multiplier_denom -.-> keynesian_multiplier
        ai_adoption -.-> autonomous_consumption
        consumption_gain -.-> autonomous_consumption
        base_consumption -.-> autonomous_consumption
        autonomous_consumption -.-> gdp
        keynesian_multiplier -.-> gdp
        worker_savings_rate -.-> effective_savings_rate
        labor_share -.-> effective_savings_rate
        owner_reinvestment_rate -.-> effective_savings_rate
        labor_share -.-> worker_income
        gdp -.-> worker_income
        labor_share -.-> owner_income
        gdp -.-> owner_income
        owner_income -.-> ubi_transfer
        ubi_rate -.-> ubi_transfer
        ai_adoption -.-> real_gdp
        ai_productivity_gain -.-> real_gdp
        gdp -.-> real_gdp
        ai_productivity_max -.-> supply_side_capacity
        ai_adoption -.-> supply_side_capacity
        capital_stock -.-> supply_side_capacity
        """
        ),
        mo.Html("</div>"),
        mo.md("*Boxes: stocks | Rounded: flows | Hexagons: parameters | Slanted: computed*"),
    ])

    # --- Simulation tab ---
    _stock_labels = {'ai_adoption': 'Ai Adoption (fraction)', 'labor_share': 'Labor Share (fraction)', 'capital_stock': 'Capital Stock (index)'}
    _CAPITAL_RIGHT = {'capital_stock'}
    fig_stocks = go.Figure()
    _has_left_s = _has_right_s = False
    for _key in stock_selector.value:
        if _key in _CAPITAL_RIGHT:
            fig_stocks.add_trace(go.Scatter(x=results.index, y=results[_key], mode="lines", name=_stock_labels.get(_key, _key), yaxis="y2"))
            _has_right_s = True
        else:
            fig_stocks.add_trace(go.Scatter(x=results.index, y=results[_key], mode="lines", name=_stock_labels.get(_key, _key)))
            _has_left_s = True
    _stocks_layout = dict(title="Stock Variables Over Time", xaxis_title="Time", template="plotly_white", legend=dict(x=0.01, y=0.99))
    if _has_left_s:
        _stocks_layout["yaxis"] = dict(title="Fraction (0–1)")
    if _has_right_s:
        _stocks_layout["yaxis2"] = dict(title="Capital Stock (index)", overlaying="y", side="right", showgrid=False)
    fig_stocks.update_layout(**_stocks_layout)

    _flow_labels = {'ai_adoption_growth': 'Ai Adoption Growth (fraction/year)', 'labor_displacement_flow': 'Labor Displacement Flow (fraction/year)', 'gross_investment': 'Gross Investment (index/year)', 'capital_depreciation': 'Capital Depreciation (index/year)'}
    _LEFT_FLOWS = {'ai_adoption_growth', 'labor_displacement_flow'}
    _RIGHT_FLOWS = {'gross_investment', 'capital_depreciation'}
    fig_flows = go.Figure()
    _has_left_f = _has_right_f = False
    for _key in flow_selector.value:
        if _key in _RIGHT_FLOWS:
            fig_flows.add_trace(go.Scatter(x=results.index, y=results[_key], mode="lines", name=_flow_labels.get(_key, _key), yaxis="y2"))
            _has_right_f = True
        else:
            fig_flows.add_trace(go.Scatter(x=results.index, y=results[_key], mode="lines", name=_flow_labels.get(_key, _key)))
            _has_left_f = True
    _flows_layout = dict(title="Flow Variables Over Time", xaxis_title="Time", template="plotly_white", legend=dict(x=0.01, y=0.99))
    if _has_left_f:
        _flows_layout["yaxis"] = dict(title="Rate — adoption/displacement (fraction/year)")
    if _has_right_f:
        _flows_layout["yaxis2"] = dict(title="Rate — investment/depreciation (index/year)", overlaying="y", side="right", showgrid=False)
    fig_flows.update_layout(**_flows_layout)

    _aux_labels = {'effective_mpc': 'Effective Mpc (fraction)', 'ubi_boost': 'Ubi Boost (fraction)', 'effective_mpc_with_ubi': 'Effective Mpc With Ubi (fraction)', 'multiplier_denom': 'Multiplier Denom (fraction)', 'keynesian_multiplier': 'Keynesian Multiplier (dimensionless)', 'autonomous_consumption': 'Autonomous Consumption (index)', 'gdp': 'Gdp (index)', 'effective_savings_rate': 'Effective Savings Rate (fraction)', 'worker_income': 'Worker Income (index)', 'owner_income': 'Owner Income (index)', 'ubi_transfer': 'Ubi Transfer (index)', 'real_gdp': 'Real Gdp (index)', 'supply_side_capacity': 'Supply Side Capacity (index)'}
    fig_aux = go.Figure()
    for _key in aux_selector.value:
        fig_aux.add_trace(go.Scatter(x=results.index, y=results[_key], mode="lines", name=_aux_labels.get(_key, _key)))
    fig_aux.update_layout(title="Computed Auxiliary Variables Over Time", xaxis_title="Time", yaxis_title="Value", template="plotly_white")

    simulation_content = mo.vstack([
        stock_selector,
        mo.ui.plotly(fig_stocks),
        flow_selector,
        mo.ui.plotly(fig_flows),
        aux_selector,
        mo.ui.plotly(fig_aux),
        mo.ui.table(results.reset_index().rename(columns={"time": "Time"})),
    ])

    mo.ui.tabs({
        "Guide": guide_view,  # guide-retrofit
        "Simulation": simulation_content,
        "Analysis": analysis_content,
        "Model Structure": mermaid_diagram,
    })
    return


if __name__ == "__main__":
    app.run()
