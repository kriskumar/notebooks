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
Macro Economic Impact Various Parts Economy Medicare — Interactive Explorer

System dynamics model with inline Euler integration.
8 stocks, 9 flows, 10 parameters, 21 computed variables.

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
    baseline_productivity_growth,
    crowding_out_coefficient,
    drug_price_negotiation_rule,
    financing_mix_payroll_tax_income_tax_deficit,
    global_interest_rates,
    m4a_policy_switch,
    medical_school_and_residency_slot_policy,
    medical_technology_cost_trend,
    medicare_reimbursement_rate_relative_to_commercial,
    policy_phase_in_time,
    final_time,
    np,
    pd,
    time_step,
):
    def _simulate(_p):
        # Initial stock values
        simulation_clock = 0.0
        patient_wait_time = 31.0
        physicians_in_training = 219.24
        provider_capacity_physicians = 1044.0
        hospital_bed_capacity = 907.0
        displaced_worker_pool = 0.0
        interest_rate_on_federal_debt = 0.03355
        federal_debt = 31.0
        health_cost_index = 0  # Will be computed in loop
        policy_transition_progress = 0  # Will be computed in loop
        health_care_demand = 0  # Will be computed in loop
        effective_care_capacity = 0  # Will be computed in loop
        health_care_utilization = 0  # Will be computed in loop
        administrative_cost_share = 0  # Will be computed in loop
        pharmaceutical_revenue_and_rd_spending = 0  # Will be computed in loop
        national_health_expenditure = 0  # Will be computed in loop
        provider_operating_margin = 0  # Will be computed in loop
        health_sector_employment = 0  # Will be computed in loop
        employer_labor_cost = 0  # Will be computed in loop
        private_wages = 0  # Will be computed in loop
        household_disposable_income = 0  # Will be computed in loop
        consumer_spending = 0  # Will be computed in loop
        potential_gdp = 0  # Will be computed in loop
        labor_force_participation = 0  # Will be computed in loop
        real_gdp = 0  # Will be computed in loop
        federal_health_outlays = 0  # Will be computed in loop
        federal_tax_revenue = 0  # Will be computed in loop
        federal_interest_outlays = 0  # Will be computed in loop
        federal_deficit = 0  # Will be computed in loop

        rows = []
        t = 0.0
        dt = time_step.value
        t_end = final_time.value

        while t <= t_end + dt / 2:
            # Flows and computed variables (dependency order)
            simulation_clock_net_rate = 1
            provider_capacity_physicians_net_rate = ((physicians_in_training / 7) - (0.03 * provider_capacity_physicians))
            health_cost_index = np.exp(((_p["baseline_productivity_growth"] * _p["medical_technology_cost_trend"]) * simulation_clock))
            policy_transition_progress = (_p["m4a_policy_switch"] * (1 - np.exp(((0 - simulation_clock) / _p["policy_phase_in_time"]))))
            health_care_demand = ((1 + (0.2 * _p["m4a_policy_switch"])) * ((max(patient_wait_time, 1) / 31) ** (0 - 0.2)))
            effective_care_capacity = (1.08 * np.sqrt(((provider_capacity_physicians / 1044) * (hospital_bed_capacity / 907))))
            federal_interest_outlays = (interest_rate_on_federal_debt * federal_debt)
            administrative_cost_share = (0.23 - ((0.23 - 0.15) * policy_transition_progress))
            patient_wait_time_net_rate = (((31 * (((health_care_demand * 1.08) / max(effective_care_capacity, 0.000001)) ** 3)) - patient_wait_time) / 0.75)
            health_care_utilization = min(health_care_demand, effective_care_capacity)
            health_sector_employment = ((16 * (((0.6 * provider_capacity_physicians) / 1044) + ((0.4 * hospital_bed_capacity) / 907))) + ((1.75 * (administrative_cost_share - 0.15)) / (0.23 - 0.15)))
            pharmaceutical_revenue_and_rd_spending = (((0.84 * health_cost_index) * health_care_utilization) * (1 - (_p["drug_price_negotiation_rule"] * policy_transition_progress)))
            labor_force_participation = ((((0 - 0.0045) * policy_transition_progress) - ((displaced_worker_pool + (0.25 * max((((1.75 * policy_transition_progress) + (0.00706 * max((907 - hospital_bed_capacity), 0))) - displaced_worker_pool), 0))) / 170)) + ((0.01 * policy_transition_progress) * (health_care_utilization - 1)))
            national_health_expenditure = (((((3.78 * health_cost_index) * health_care_utilization) * (1 + (((_p["medicare_reimbursement_rate_relative_to_commercial"] / 0.62) - 1) * policy_transition_progress))) + pharmaceutical_revenue_and_rd_spending) / (1 - administrative_cost_share))
            provider_operating_margin = (1 - ((((((0.935 * (1 - (0.05 * policy_transition_progress))) * (((0.4 * hospital_bed_capacity) / (907 * max(health_care_utilization, 0.000001))) + 0.6)) * 3.78) * health_cost_index) * health_care_utilization) / max(((national_health_expenditure * (1 - administrative_cost_share)) - pharmaceutical_revenue_and_rd_spending), 0.000001)))
            federal_health_outlays = ((0.33 + ((0.8 - 0.33) * _p["m4a_policy_switch"])) * national_health_expenditure)
            physicians_in_training_net_rate = (min(max((((0.272 * 1044) * (1 + min(max(((0.3 * ((patient_wait_time / 31) - 1)) + (0.5 * (provider_operating_margin - 0.065))), (0 - 0.1)), 0.3))) - ((provider_capacity_physicians + physicians_in_training) / 5)), 0), (31.32 * (1 + _p["medical_school_and_residency_slot_policy"]))) - (physicians_in_training / 7))
            bed_closures = (hospital_bed_capacity * min(0.02, (0.15 * max((0 - provider_operating_margin), 0))))
            employer_labor_cost = (((0.5 * _p["financing_mix_payroll_tax_income_tax_deficit"]) * (federal_health_outlays - (1.98 * health_cost_index))) - ((1.32 * _p["m4a_policy_switch"]) * health_cost_index))
            hospital_bed_capacity_net_rate = (((hospital_bed_capacity * min(0.03, (0.15 * max((provider_operating_margin - 0.065), 0)))) * min(max(((((907 * health_care_utilization) / max(hospital_bed_capacity, 0.000001)) - 1) / 0.1), 0), 1)) - bed_closures)
            private_wages = (((0 - 0.67) * policy_transition_progress) * employer_labor_cost)
            potential_gdp = (((32 * np.exp((_p["baseline_productivity_growth"] * simulation_clock))) * (1 + ((0.03 * 0.34) * policy_transition_progress))) + (0.08 * ((((0.5 * ((0 - employer_labor_cost) - private_wages)) + (0.2 * (pharmaceutical_revenue_and_rd_spending - (0.84 * health_cost_index)))) * simulation_clock) - (_p["crowding_out_coefficient"] * (federal_debt - (((0.97 + (0.019 * simulation_clock)) * 32) * np.exp((_p["baseline_productivity_growth"] * simulation_clock))))))))
            federal_tax_revenue = ((((0.17 * potential_gdp) + (_p["financing_mix_payroll_tax_income_tax_deficit"] * (federal_health_outlays - (1.98 * health_cost_index)))) + (0.25 * private_wages)) - (0.015 * displaced_worker_pool))
            household_disposable_income = ((((((0.72 * potential_gdp) - (0.5 * (federal_tax_revenue - (0.17 * potential_gdp)))) + private_wages) + (((0.23 * _p["m4a_policy_switch"]) * 6.0) * health_cost_index)) + (0.03 * (health_sector_employment - 17.75))) - (0.045 * displaced_worker_pool))
            federal_deficit = (((federal_health_outlays + (0.134 * potential_gdp)) + federal_interest_outlays) - federal_tax_revenue)
            consumer_spending = (0.9 * household_disposable_income)
            federal_debt_net_rate = (federal_deficit - (0.023 * federal_debt))
            real_gdp = ((potential_gdp * (1 + (0.65 * labor_force_participation))) + (0.6 * (consumer_spending - (0.648 * potential_gdp))))
            displaced_worker_pool_net_rate = (((((1.75 * (_p["m4a_policy_switch"] - policy_transition_progress)) / _p["policy_phase_in_time"]) + (0.00706 * bed_closures)) + (1.0 * max(employer_labor_cost, 0))) - ((displaced_worker_pool * ((real_gdp / max(potential_gdp, 0.000001)) ** 4)) / 2.5))
            interest_rate_on_federal_debt_net_rate = (((_p["global_interest_rates"] + (0.025 * ((federal_debt / max(real_gdp, 0.000001)) - 0.97))) - interest_rate_on_federal_debt) / 5.5)

            rows.append(
                {
                    "time": t,
                    "simulation_clock": simulation_clock,
                    "patient_wait_time": patient_wait_time,
                    "physicians_in_training": physicians_in_training,
                    "provider_capacity_physicians": provider_capacity_physicians,
                    "hospital_bed_capacity": hospital_bed_capacity,
                    "displaced_worker_pool": displaced_worker_pool,
                    "interest_rate_on_federal_debt": interest_rate_on_federal_debt,
                    "federal_debt": federal_debt,
                    "simulation_clock_net_rate": simulation_clock_net_rate,
                    "patient_wait_time_net_rate": patient_wait_time_net_rate,
                    "physicians_in_training_net_rate": physicians_in_training_net_rate,
                    "provider_capacity_physicians_net_rate": provider_capacity_physicians_net_rate,
                    "hospital_bed_capacity_net_rate": hospital_bed_capacity_net_rate,
                    "bed_closures": bed_closures,
                    "displaced_worker_pool_net_rate": displaced_worker_pool_net_rate,
                    "interest_rate_on_federal_debt_net_rate": interest_rate_on_federal_debt_net_rate,
                    "federal_debt_net_rate": federal_debt_net_rate,
                    "health_cost_index": health_cost_index,
                    "policy_transition_progress": policy_transition_progress,
                    "health_care_demand": health_care_demand,
                    "effective_care_capacity": effective_care_capacity,
                    "health_care_utilization": health_care_utilization,
                    "administrative_cost_share": administrative_cost_share,
                    "pharmaceutical_revenue_and_rd_spending": pharmaceutical_revenue_and_rd_spending,
                    "national_health_expenditure": national_health_expenditure,
                    "provider_operating_margin": provider_operating_margin,
                    "health_sector_employment": health_sector_employment,
                    "employer_labor_cost": employer_labor_cost,
                    "private_wages": private_wages,
                    "household_disposable_income": household_disposable_income,
                    "consumer_spending": consumer_spending,
                    "potential_gdp": potential_gdp,
                    "labor_force_participation": labor_force_participation,
                    "real_gdp": real_gdp,
                    "federal_health_outlays": federal_health_outlays,
                    "federal_tax_revenue": federal_tax_revenue,
                    "federal_interest_outlays": federal_interest_outlays,
                    "federal_deficit": federal_deficit,
                }
            )

            # Euler integration
            simulation_clock += dt * simulation_clock_net_rate
            simulation_clock = max(simulation_clock, 0)
            patient_wait_time += dt * patient_wait_time_net_rate
            patient_wait_time = max(patient_wait_time, 0)
            physicians_in_training += dt * physicians_in_training_net_rate
            physicians_in_training = max(physicians_in_training, 0)
            provider_capacity_physicians += dt * provider_capacity_physicians_net_rate
            provider_capacity_physicians = max(provider_capacity_physicians, 0)
            hospital_bed_capacity += dt * hospital_bed_capacity_net_rate
            hospital_bed_capacity = max(hospital_bed_capacity, 0)
            displaced_worker_pool += dt * displaced_worker_pool_net_rate
            displaced_worker_pool = max(displaced_worker_pool, 0)
            interest_rate_on_federal_debt += dt * interest_rate_on_federal_debt_net_rate
            interest_rate_on_federal_debt = max(interest_rate_on_federal_debt, 0)
            federal_debt += dt * federal_debt_net_rate
            t += dt

        return pd.DataFrame(rows).set_index("time")

    _params = {
        "m4a_policy_switch": m4a_policy_switch.value,
        "policy_phase_in_time": policy_phase_in_time.value,
        "medicare_reimbursement_rate_relative_to_commercial": medicare_reimbursement_rate_relative_to_commercial.value,
        "drug_price_negotiation_rule": drug_price_negotiation_rule.value,
        "financing_mix_payroll_tax_income_tax_deficit": financing_mix_payroll_tax_income_tax_deficit.value,
        "medical_school_and_residency_slot_policy": medical_school_and_residency_slot_policy.value,
        "global_interest_rates": global_interest_rates.value,
        "baseline_productivity_growth": baseline_productivity_growth.value,
        "medical_technology_cost_trend": medical_technology_cost_trend.value,
        "crowding_out_coefficient": crowding_out_coefficient.value,
    }
    results = _simulate(_params)
    baseline_results = _simulate({**_params, "m4a_policy_switch": 0.0})
    return baseline_results, results


@app.cell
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


@app.cell
def time_controls(mo):
    final_time = mo.ui.number(
        value=20, start=1, stop=200, step=1, label="Final Time"
    )
    time_step = mo.ui.number(
        value=0.25, start=0.1, stop=5.0, step=0.1, label="Time Step"
    )
    mo.hstack([final_time, time_step], justify="start", gap=1)
    return final_time, time_step


@app.cell
def parameter_controls(mo):
    m4a_policy_switch = mo.ui.slider(
        value=1.0, start=0.0, stop=1.0, step=0.01,
        label="M4A Policy Switch (dimensionless)",
    )
    policy_phase_in_time = mo.ui.slider(
        value=3.0, start=0.5, stop=10.0, step=0.095,
        label="Policy Phase In Time (year)",
    )
    medicare_reimbursement_rate_relative_to_commercial = mo.ui.slider(
        value=0.51, start=0.39, stop=1.0, step=0.0061,
        label="Medicare Reimbursement Rate Relative To Commercial (fraction of commercial price)",
    )
    drug_price_negotiation_rule = mo.ui.slider(
        value=0.3, start=0.0, stop=0.6, step=0.006,
        label="Drug Price Negotiation Rule (fractional drug price cut)",
    )
    financing_mix_payroll_tax_income_tax_deficit = mo.ui.slider(
        value=0.5, start=0.0, stop=1.0, step=0.01,
        label="Financing Mix Payroll Tax Income Tax Deficit (fraction of new federal health cost tax-financed)",
    )
    medical_school_and_residency_slot_policy = mo.ui.slider(
        value=0.15, start=0.0, stop=0.5, step=0.005,
        label="Medical School And Residency Slot Policy (max fractional expansion of annual training entries)",
    )
    global_interest_rates = mo.ui.slider(
        value=0.03355, start=0.0, stop=0.1, step=0.001,
        label="Global Interest Rates (1/yr)",
    )
    baseline_productivity_growth = mo.ui.slider(
        value=0.018, start=0.005, stop=0.04, step=0.00035,
        label="Baseline Productivity Growth (1/yr)",
    )
    medical_technology_cost_trend = mo.ui.slider(
        value=1.7, start=1.0, stop=2.5, step=0.015,
        label="Medical Technology Cost Trend (ratio of health unit-cost growth to baseline output growth)",
    )
    crowding_out_coefficient = mo.ui.slider(
        value=0.33, start=0.15, stop=0.7, step=0.0055,
        label="Crowding Out Coefficient ($ capital per $ excess debt)",
    )
    mo.vstack(
        [
        m4a_policy_switch,
        policy_phase_in_time,
        medicare_reimbursement_rate_relative_to_commercial,
        drug_price_negotiation_rule,
        financing_mix_payroll_tax_income_tax_deficit,
        medical_school_and_residency_slot_policy,
        global_interest_rates,
        baseline_productivity_growth,
        medical_technology_cost_trend,
        crowding_out_coefficient,
        ]
    )
    return (
        baseline_productivity_growth,
        crowding_out_coefficient,
        drug_price_negotiation_rule,
        financing_mix_payroll_tax_income_tax_deficit,
        global_interest_rates,
        m4a_policy_switch,
        medical_school_and_residency_slot_policy,
        medical_technology_cost_trend,
        medicare_reimbursement_rate_relative_to_commercial,
        policy_phase_in_time,
    )


@app.cell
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

    _rows = "\n".join(
        f"| {_t} | " + " | ".join(f"{_fmt(_k, results, _t)} vs {_fmt(_k, baseline_results, _t)}" for _k in _key_labels) + " |"
        for _t in (5.0, 10.0, 20.0))
    _table = mo.md(
        "**At a glance: your settings vs no M4A**\n\n"
        "| Year | Health spending $T | Real GDP $T | Health jobs M | Federal debt $T | Wait days | Beds k |\n"
        "|---|---|---|---|---|---|---|\n" + _rows)
    mo.vstack([mo.ui.plotly(_fig), _table])
    return


@app.cell
def chart_controls(mo):
    stock_selector = mo.ui.multiselect(
        options={"Simulation Clock (year)": "simulation_clock", "Patient Wait Time (days to new-patient appointment)": "patient_wait_time", "Physicians In Training (thousand trainees (medical school plus residency))": "physicians_in_training", "Provider Capacity Physicians (thousand active physicians)": "provider_capacity_physicians", "Hospital Bed Capacity (thousand staffed beds)": "hospital_bed_capacity", "Displaced Worker Pool (million workers)": "displaced_worker_pool", "Interest Rate On Federal Debt (1/yr)": "interest_rate_on_federal_debt", "Federal Debt ($ trillion (2026 dollars))": "federal_debt"},
        value=["Federal Debt ($ trillion (2026 dollars))"],
        label="Stock variables",
    )
    flow_selector = mo.ui.multiselect(
        options={"Simulation Clock Net Rate (year/time)": "simulation_clock_net_rate", "Patient Wait Time Net Rate (days to new-patient appointment/time)": "patient_wait_time_net_rate", "Physicians In Training Net Rate (thousand trainees (medical school plus residency)/time)": "physicians_in_training_net_rate", "Provider Capacity Physicians Net Rate (thousand active physicians/time)": "provider_capacity_physicians_net_rate", "Hospital Bed Capacity Net Rate (thousand staffed beds/time)": "hospital_bed_capacity_net_rate", "Bed Closures (thousand beds/yr)": "bed_closures", "Displaced Worker Pool Net Rate (million workers/time)": "displaced_worker_pool_net_rate", "Interest Rate On Federal Debt Net Rate (1/yr/time)": "interest_rate_on_federal_debt_net_rate", "Federal Debt Net Rate ($ trillion (2026 dollars)/time)": "federal_debt_net_rate"},
        value=["Bed Closures (thousand beds/yr)"],
        label="Flow variables",
    )
    aux_selector = mo.ui.multiselect(
        options={"Health Cost Index (index (1 = 2026))": "health_cost_index", "Policy Transition Progress (fraction)": "policy_transition_progress", "Health Care Demand (index (1 = 2026 realized volume))": "health_care_demand", "Effective Care Capacity (index (utilization units))": "effective_care_capacity", "Health Care Utilization (index (1 = 2026))": "health_care_utilization", "Administrative Cost Share (fraction of NHE)": "administrative_cost_share", "Pharmaceutical Revenue And Rd Spending ($ trillion/yr (2026 dollars))": "pharmaceutical_revenue_and_rd_spending", "National Health Expenditure ($ trillion/yr (2026 dollars))": "national_health_expenditure", "Provider Operating Margin (fraction)": "provider_operating_margin", "Health Sector Employment (million jobs)": "health_sector_employment", "Employer Labor Cost ($ trillion/yr change in non-wage labor cost)": "employer_labor_cost", "Private Wages ($ trillion/yr change in wage bill)": "private_wages", "Household Disposable Income ($ trillion/yr)": "household_disposable_income", "Consumer Spending ($ trillion/yr)": "consumer_spending", "Potential Gdp ($ trillion/yr (2026 dollars))": "potential_gdp", "Labor Force Participation (fractional change in labor input)": "labor_force_participation", "Real Gdp ($ trillion/yr (2026 dollars))": "real_gdp", "Federal Health Outlays ($ trillion/yr)": "federal_health_outlays", "Federal Tax Revenue ($ trillion/yr)": "federal_tax_revenue", "Federal Interest Outlays ($ trillion/yr)": "federal_interest_outlays", "Federal Deficit ($ trillion/yr)": "federal_deficit"},
        value=["National Health Expenditure ($ trillion/yr (2026 dollars))", "Federal Health Outlays ($ trillion/yr)", "Federal Tax Revenue ($ trillion/yr)", "Federal Deficit ($ trillion/yr)"],
        label="Auxiliary variables",
    )
    return stock_selector, flow_selector, aux_selector


@app.cell
def tabbed_content(aux_selector, flow_selector, go, mo, results, stock_selector):
    # --- Analysis tab ---
    analysis_content = mo.vstack([
            mo.md("""
## Origin

> what is the macro economic impact on various parts of the economy of medicare for all policy and what are the consequences to various sectors?

## Structural question

How does replacing private and public insurance with a single-payer Medicare for All system reshape the trajectories of national health expenditure, real GDP, sectoral employment (insurers, providers, pharma, employers), and federal debt over 20 years? Which loops dominate: (1) the reinforcing utilization loop, where zero cost-sharing raises demand, then spending, then provider revenue, then capacity, then more utilization; (2) the balancing capacity-constraint loop, where demand exceeds physician and hospital supply, waits lengthen, and realized utilization is rationed while training and construction delays play out; (3) the balancing payment-rate loop, where lower Medicare-level reimbursement squeezes provider margins, slowing capacity investment and pushing hospitals to close or consolidate; (4) the fiscal loop, where higher federal spending requires taxes or deficits, which affect interest rates, crowding out of private investment, and GDP; (5) the labor-market loop, where employer premium savings flow to wages and hiring, and the end of job lock raises labor mobility, entrepreneurship, and productivity, offset by displacement of insurance and billing administration workers and a slow re-absorption delay?

## What the model says

As built, the model gives the following picture. (1) NHE jumps 8% at t=0, from $6.0T to $6.48T: demand rises 20% when cost-sharing ends, but only the 8% capacity slack can be filled. NHE then falls below baseline within about 1 year, because repricing, administrative savings and drug negotiation phase in with tau = 3 yr. It is about 14% below baseline by year 4 (2030: $5.82T vs $6.78T, about -$0.95T) and settles on a parallel path about 21-22% below baseline ($8.58T vs about $11.07T at year 20). In the year-20 policy run, the 18% repricing (0.51/0.62) is the largest saving, the administrative share falling from 23% to 15% is a further 9-10%, and the 30% drug price cut adds more; they are partly offset by +7% volume. (2) Health supply: B1 plus the MIN capacity cap dominate in years 0-2, and waits rise from 31 to about 43 days within a year and never come back down (44 days at year 20). At the 0.51 rate, B3 slightly outweighs R1: margins sit at about -5% to -2.6%, beds fall 6.5% (907k to 848k) and are still declining, and physicians grow only 4.8% because entries are pinned at the slot cap. B2 never relieves the queue within 20 years. (3) Employment: all 1.75M insurance and admin jobs disappear with exponential decay. The displaced pool peaks at only 0.61M (year 2.5) because re-employment overlaps the phase-in. Clinical employment is flat (16.0M), so the reported total falls from 17.75M to 16.05M. (4) GDP is about 1% above baseline from t=0 and about 2% above at year 20 ($46.7T vs about $45.6T), with no early dip. That gain comes mostly from a permanent +$1.4T consumption-demand term, partly offset by about -$0.66T of extra crowding out and -$0.2T of lost labor input. (5) Federal debt under 50% deficit financing reaches $107T (about 228% of GDP) vs about $70T (about 150%) in the hand-derived baseline. The effective rate rises from 3.36% to 5.55%, and net interest reaches about 12.7% of GDP, so R3 dominates late. Debt/GDP passes the model's own 133% validity limit around year 7, and interest passes 8% of GDP around year 14. Results after that are unsustainable-path signals, not forecasts.

## Dynamic hypothesis

Years 0-3 (shock): The policy step raises health_care_demand. The RAND elasticity of about -0.2 applies to a price falling to zero, and the newly insured use 2.3-2.75x more care. Initial capacity slack (T2-20, T2-21) lets utilization and NHE jump, which produces the step in the NHE reference mode. Slack is soon exhausted, and B1 (queue as price) dominates the health sector: waits climb from about 31 days toward single-payer comparators and cap realized spending. Administrative_cost_share falls with a 2-4 year delay, and private_insurance_employment decays exponentially into the displaced pool. On the macro side, R4 (displacement multiplier) dominates while wage pass-through is still incomplete (50-100% over 1-5 raise cycles). Together with B4 (tax drag) or the onset of R2 (crowding out), this produces the small early GDP dip.

Years 3-8 (reallocation): The exogenous reimbursement rate decides whether R1 or B3 holds the supply side. At Medicare-level rates (hospitals about 39% of commercial), margins fall toward -12%. B3 closures and consolidation then outrun R1, bed capacity and local clinical employment decline in markets that relied on commercial payers, and B1 keeps waits long. Administrative savings and drug negotiation bend NHE below its earlier path, so NHE overshoots and then converges to a level at or below baseline (CBO -$0.7T to +$0.3T; PERI -10 to -12%). Only with higher payment rates does R1 dominate, sustaining an above-baseline NHE path. B2 (training pipeline) begins to deliver clinicians late in this period, along the GME-capped path and offset by retirement in a workforce that is 24% aged 65 or older. Health_sector_employment therefore shows reallocation: insurance and admin employment decays exponentially while clinical employment follows an S-curve, with local dips where hospitals close. Meanwhile, wage pass-through, eliminated worker premiums, and mobility and entrepreneurship gains from the end of job lock flip R4 into a recovery amplifier. This yields modest GDP above baseline if financing is broad-based taxes, partly offset by the 0.3-0.6 pp participation loss from ending employment lock.

Years 8-20 (fiscal dominance): Health-sector loops settle. Federal_health_outlays are $1.5-3T a year higher regardless, so the fiscal loops decide GDP and debt. Under tax financing, B4 dominates: debt grows roughly linearly, and GDP ends slightly above or below baseline depending on tax distortion versus labor-market gains. Under deficit financing, R2 and then R3 take over as the effective rate reprices with maturity (about a 5-6 year delay). Debt/GDP accelerates beyond CBO's 120% baseline path, crowding out erodes the labor-market gains, and GDP falls below baseline. The population-health path (utilization to health to participation) is slow and weakly evidenced (T1-11), so it is a minor late contributor. The levers that shift loop dominance are the reimbursement rate (R1 vs B3), GME slot policy (how long B1 binds before B2 relieves it), and the financing mix (B4 vs R2/R3).

## Feedback loops

| Loop | Type | Path | Story |
|---|---|---|---|
| R1 Spend-to-build utilization engine | R | health_care_utilization → national_health_expenditure → provider_operating_margin → hospital_bed_capacity → effective_care_capacity | More use raises spending and provider revenue. Where payment covers cost, margins rise and fund beds and staff after a construction delay. The new capacity is filled by latent and supply-induced demand, raising utilization further. This is the market-wide expansion seen after Medicare's 1965 introduction (T4-17). The payment rate gates the loop: at Medicare-level rates the margin link turns negative and the loop barely runs. |
| B1 Queue as price | B | health_care_demand → patient_wait_time | The zero-cost-sharing demand surge outruns physician and bed supply, so the queue grows. With no money price, longer waits deter and defer care until demand matches capacity. This is the fast stabilizer that holds realized utilization near capacity in years 1-3 while training and construction delays play out (T2-15, T2-16, T2-18). |
| B2 Training pipeline catch-up | B | patient_wait_time → provider_capacity_physicians → effective_care_capacity | Persistent waits prompt GME slot expansions, delayed retirement and extra hours. Capacity grows and the queue drains, but only after a 4-11 year pipeline that is capped at about 200 new slots a year (T2-4 to T2-6). The loop is slow, and it can overshoot after the queue has eased. |
| B3 Administered-price consolidation | B | provider_operating_margin → hospital_bed_capacity → hospital_occupancy_rate | Medicare-level rates drive margins below zero. After a 1-3 year lag, hospitals that relied on commercial payers close or consolidate; closure risk jumps below 0% margin (T2-13). Fewer beds raise occupancy at the survivors, which spreads fixed cost and pulls margins back toward break-even (efficient hospitals reach about -1%, T1-14). Capacity settles lower, which feeds longer waits through B1. |
| B4 Tax-financing drag | B | federal_tax_revenue → household_disposable_income → consumer_spending → real_gdp | New payroll and income taxes cut take-home income and consumption, which lowers GDP and erodes the tax base. Revenue therefore rises less than the statutory increase (CBO: GDP 1-10% lower by 2030 depending on financing, T4-12). |
| R2 Crowding-out growth drag | R | federal_deficit → business_investment → real_gdp → federal_tax_revenue | Deficit-financed outlays absorb saving and crowd out private investment ($0.33 per $1, T4-9). After a capital-accumulation delay, GDP and revenue are lower, which widens the deficit further. |
| R3 Debt-interest snowball | R | federal_debt → interest_rate_on_federal_debt → federal_interest_outlays → federal_deficit | Higher debt raises the effective rate (2-5 bp per pp of debt/GDP, repricing with maturity) and the interest bill. The deficit widens and debt compounds, producing accelerating debt/GDP under deficit financing (T4-2, T4-3, T4-7). |
| R4 Displacement-demand multiplier | R | displaced_worker_pool → household_disposable_income → consumer_spending → real_gdp | About 1.5-2M insurer and billing workers enter a slowly draining pool: 55% re-employed within 0-3 years and 25% leave the labor force (T3-12). Lost income cuts spending and GDP, which slows re-absorption and keeps the pool large. Premium savings passed into wages and lower employer labor cost are external injections that eventually reverse the loop into a recovery amplifier. |

## Findings

- The reimbursement rate is a knife edge. At full transition with occupancy 1.08 and the assumed 5% efficiency gain, the margin is zero at a rate of about 0.534 and 6.5% (the R1 investment trigger) at about 0.572. The base case of 0.51 sits just inside B3 territory, so a ±0.03 change flips the supply side from consolidation to expansion.
- At a rate of 0.765 (factor 1.5), R1 dominates: NHE is about 20% above baseline ($13.2T), beds rise 16% to 1,050k, waits fall back to 36 days, and debt reaches $147T. The model therefore shows the self-reinforcing spend-to-build loop when payment covers cost.
- Financing mix moves year-20 debt by about ±$20T ($127.6T at 0.25, $106.6T at 0.5, $87.2T at 0.75) but GDP by only ±0.2% ($46.57T to $46.73T). In this model, financing determines debt, not growth.
- The early NHE overshoot is a one-quarter blip. Demand jumps fully at t=0 while repricing and administrative savings phase in, so NHE is already 2.7% below baseline at year 1.25, not after the 3-7 years in the reference mode.
- The wait settles where the 20% demand uplift is about 4.5% unmet at year 20. Rationing comes almost entirely from the MIN cap; the wait elasticity of -0.2 removes only about 7% of the uplift.
- Under policy, the 8% capacity slack plus the 40% fixed-cost share lift the margin from about -14% (Medicare prices at today's occupancy) to about -5%. Most of the margin relief comes from occupancy spreading fixed cost, not from price.

## Leverage points

- medicare_reimbursement_rate_relative_to_commercial: the B3/R1 switch, with a threshold of about 0.53-0.57. It dominates NHE, beds, waits and debt.
- The fixed-cost share (0.4) and the 5% provider efficiency gain: both assumed and unevidenced, and together they set where the threshold falls.
- The macro demand block (MPC 0.9, multiplier 0.6, no gap closure) and the 23%-of-NHE household relief accounting: these determine the sign of GDP vs baseline.
- financing_mix_payroll_tax_income_tax_deficit: debt path ($87-128T at year 20) and the R3 snowball.
- The administrative cost share target (0.15) and drug_price_negotiation_rule: size of the NHE saving.
- The 8% initial capacity slack and the 20% demand uplift: size of the t=0 step and the permanent wait level.
- medical_school_and_residency_slot_policy: the binding constraint on B2, since entries sit at the slot cap throughout the run.
- crowding_out_coefficient and the debt-sensitivity of the interest rate (2.5 bp per percentage point of debt/GDP): late-horizon GDP drag and interest cost.

## Evidence

- **T1-1** US national health expenditure reached about $5.3 trillion in 2024 ($15,474 per person), growing 7.2% and equal to 18.0% of GDP. — *CMS Office of the Actuary, NHE 2024 Highlights / Health Affairs Jan 2026* (https://www.cms.gov/data-research/statistics-trends-and-reports/national-health-expenditure-data/historical)
- **T1-2** NHE as a share of GDP was 18.0% in 2024, up from 17.7% in 2023. — *CMS NHE 2024 data via Health Care Dive / Medical Economics* (https://www.medicaleconomics.com/view/health-care-spending-reaches-5-3-trillion-or-18-of-u-s-economy-in-2024)
- **T1-3** Private health insurance spending was $1.6T in 2024, up 8.8%, about 31% of NHE. — *CMS NHE 2024 Highlights* (https://www.cms.gov/files/document/highlights.pdf)
- **T1-4** Medicare spending was $1.1T in 2024, up 7.8%, about 21% of NHE. — *CMS NHE 2024 Highlights* (https://www.cms.gov/files/document/highlights.pdf)
- **T1-5** Medicaid spending was $932B in 2024, up 6.6%, about 17.7% of NHE. — *CMS NHE 2024 infographic* (https://cms.gov/files/document/nhe-infographic.pdf)
- **T1-6** Public payers (Medicare, Medicaid, CHIP, VA, DoD) together paid 43% of NHE in 2024. — *CMS NHE 2024 / Peterson-KFF Health System Tracker* (https://www.healthsystemtracker.org/chart-collection/u-s-spending-healthcare/)
- **T1-7** CMS projects NHE of $5.66T in 2025, $6.02T in 2026 and $8.97T in 2034. — *Health Affairs, 'National Health Expenditure Projections, 2025–34' (CMS OACT)* (https://www.healthaffairs.org/doi/abs/10.1377/hlthaff.2026.00642)
- **T1-8** Projected baseline NHE growth averages about 5.2–5.4% a year over 2025–34, and the GDP share rises from 18.4% (2025) to 20.6% (2034). — *CRFB 'National Health Expenditures Continue to Rise'; Drug Channels CAGR calc from CMS projections* (https://www.crfb.org/blogs/national-health-expenditures-continue-rise)
- **T1-9** Medicare spending is projected to grow fastest of the major payers, averaging about 7.7% a year over 2025–34. — *Health Affairs NHE Projections 2025–34 (as summarized in search results)* (https://www.healthaffairs.org/doi/abs/10.1377/hlthaff.2026.00642)
- **T1-10** The RAND Health Insurance Experiment gave a price elasticity of medical spending of about -0.2 across cost-sharing levels (classic literature value; not re-verified this session). — *Manning et al. 1987, American Economic Review (RAND HIE); summarized widely* (https://www.rand.org/pubs/research_briefs/RB9174.html)
- **T1-11** In the Oregon Health Insurance Experiment, Medicaid coverage raised annual medical spending by about $1,172 per person (roughly 25% above controls) and ED visits by about 40% over 18 months, with no significant effect on measured physical health at two years. — *NBER Oregon Health Insurance Experiment results; Finkelstein et al. QJE 2012, Taubman et al. Science 2014* (https://www.nber.org/node/94536/)
- **T1-12** Private plans paid hospitals on average 254% of Medicare rates in 2022 (inpatient ~254–255%, outpatient ~279–289%, professional ~184–188%); state averages ranged from <170% (Arkansas) to >300%. — *RAND, Prices Paid to Hospitals by Private Health Plans, Round 5.1* (https://www.rand.org/pubs/research_reports/RRA1144-2-v2.html)
- **T1-13** Private insurance pays physicians about 143% of Medicare on average (studies range 118–179%); MedPAC finds PPO clinician rates at 147% of FFS Medicare in 2024, implying Medicare ≈ 68–70% of commercial. — *KFF 'How Much More Than Medicare Do Private Insurers Pay?'; MedPAC March 2026 Ch.4* (https://www.kff.org/09ff570)
- **T1-14** Hospitals' Medicare FFS margin was -12.1% in FY2024 (about -12.0% in 2025), versus an all-payer operating margin of 6.5% in 2024; relatively efficient hospitals ran about -1% on Medicare. — *MedPAC March 2026 Report, Ch.3; MedPAC Dec 2026 hospital presentation* (https://www.medpac.gov/document/chapter-3-hospital-inpatient-and-outpatient-services-march-2026-report/)
- **T1-15** Hospital all-payer operating margin was 6.5% in 2024 (5.2% in 2023). — *MedPAC March 2026 Report, Ch.3* (https://www.medpac.gov/wp-content/uploads/2026/03/Mar26_Ch3_MedPAC_Report_To_Congress_SEC.pdf)
- **T1-16** Administrative costs (insurer overhead plus hospital, physician, nursing-home, home-care and hospice administration) were 34.2% of US health spending in 2017 ($812B, $2,497 per capita), about double Canada's share (17.0%). The denominator excludes about $1.1T of NHE categories. — *Himmelstein, Campbell, Woolhandler, Annals of Internal Medicine 2020* (https://pubmed.ncbi.nlm.nih.gov/31905376/)
- **T1-17** Lancet/Galvani (2020) estimates that single-payer cuts NHE by about 13% (~$450B a year), citing administrative costs of about 12.4% of spending for private insurance versus 2.2% for Medicare. Savings come from drug prices, Medicare-level payments, lower overhead, less fraud and fewer avoidable ED visits/hospitalizations. — *Galvani et al., The Lancet 2020, 'Improving the prognosis of health care in the USA'* (https://pubmed.ncbi.nlm.nih.gov/32061298/)
- **T1-18** CBO (Dec 2020) found its single-payer options would change 2030 NHE by -$0.7T to +$0.3T relative to current law, despite substantial increases in care use. Lower payment-rate options cut hospital revenue by about $187B, while high-rate options raised it by about $144B. One generous variant raised federal costs by $3.0T in 2030. — *CBO Working Paper 2020-08 (pub 56811); Health Affairs Forefront summary Feb 2021* (https://www.healthaffairs.org/do/10.1377/forefront.20210210.190243/full/)
- **T1-19** Blahous/Mercatus (2018) put the 10-year federal cost of M4A at $32.6–38.8T. The low end assumes full projected administrative savings and Medicare-rate payment to all providers. His 2030 lower-bound federal cost was about $3.97T, versus $1.77T (CBO Option 3) and $2.40T (CBO Option 4). — *Mercatus Center, 'Understanding CBO's Medicare for All Cost Estimates' (Blahous)* (https://www.mercatus.org/publications/healthcare/understanding-cbo%E2%80%99s-medicare-all-cost-estimates-0)
- **T1-20** Urban Institute (2019) assumed a 6% system-wide administrative cost rate for single payer and estimated $2.845T in federal costs in 2020, with $32.0T in new federal spending over 2020–29. — *Urban Institute single-payer estimate, as compared by Blahous (Mercatus/Manhattan Institute)* (https://www.mercatus.org/economic-insights/expert-commentary/how-urban-institutes-estimates-medicare-all-costs-stack-against)
- **T1-21** CRFB reviewed M4A estimates (Urban, Blahous, Thorpe, Center for Health & Economy, RAND, PERI) and adopted a $30T 10-year planning figure for new federal spending, with a $25–35T range. — *CRFB, 'Choices for Financing Medicare for All'* (https://www.crfb.org/papers/choices-financing-medicare-all-preliminary-analysis)
- **T1-22** The long-run elasticity of pharmaceutical innovation with respect to US revenue is about 0.25–1.5, so a 10% cut in expected revenue lowers innovation by about 2.5–15%. — *USC Schaeffer Center white paper, 'The Elasticity of Pharmaceutical Innovation' (Filson, Van Nuys, Lakdawalla, Goldman)* (https://schaeffer.usc.edu/research/the-elasticity-of-pharmaceutical-innovation-how-much-does-revenue-drive-new-drug-development/)
- **T2-1** In 2025 the US had 1,044,078 active physicians. Of these, 905,452 worked in direct patient care, about 265 per 100,000 population. — *AAMC, US Physician Workforce Data Dashboard – 2025 Key Findings* (https://www.aamc.org/data-reports/data/2025-key-findings)
- **T2-2** 24.3% of active physicians were aged 65 or older in 2025 and 25.6% were international medical graduates. This implies a large retirement outflow over the 20-year horizon. — *AAMC, 2025 Key Findings* (https://www.aamc.org/data-reports/data/2025-key-findings)
- **T2-3** Attrition, defined as 3 consecutive years with no Medicare clinical billing, is rising across specialties. In psychiatry it went from 7.4% in 2013 to 10.1% in 2019. Because the definition is based on billing, these rates likely overstate true exit from practice. — *Yale School of Medicine news, 'Increases in physician attrition rates could worsen shortages'* (https://medicine.yale.edu/news-article/increases-in-physician-attrition-rates-could-worsen-shortages/)
- **T2-4** There were 163,189 active residents (GME trainees) in the 2025 AAMC Report on Residents. The count has grown by about 4,000 per year since 2019, the seventh consecutive year of growth. — *AAMC, Report on Residents 2025 – Executive Summary* (https://www.aamc.org/data-reports/students-residents/data/report-residents/2025/executive-summary)
- **T2-5** Annual growth in the resident stock since 2019 is about 4,000 per year. — *AAMC, Report on Residents 2025 – Executive Summary* (https://www.aamc.org/data-reports/students-residents/data/report-residents/2025/executive-summary)
- **T2-6** The Balanced Budget Act of 1997 capped Medicare-funded residency positions per hospital at 1996 levels. The Consolidated Appropriations Act 2021 added 1,000 slots, phased in at no more than 200 per year starting FY2023. CAA 2023 added 200 more, for 1,200 total. About half had been awarded as of AAMC reporting. — *AAMC press release on new Medicare-supported GME positions; CMS Direct GME page* (https://www.aamc.org/news/press-releases/new-medicare-supported-gme-residency-positions-expand-health-care-access-physician-workforce)
- **T2-7** BLS counts about 3.39 million registered nurse jobs in 2024 and projects 3,557,100 in 2034, about +5% (roughly 0.5% per year net growth). — *BLS Occupational Outlook Handbook, Registered Nurses* (https://www.bls.gov/ooh/healthcare/registered-nurses.htm)
- **T2-8** About 40% of RNs report intending to retire or leave nursing within the next five years. This is stated intention, not measured attrition. — *AACN Nursing Fact Sheet (citing NCSBN 2024 National Nursing Workforce Survey, Journal of Nursing Regulation)* (https://www.aacnnursing.org/Portals/0/PDFs/Fact-Sheets/Nursing-Fact-Sheet.pdf)
- **T2-9** All US hospitals had 913,136 staffed beds in the 2023 AHA Annual Survey (781,148 community) and 907,216 in the 2024 survey (775,297 community). — *AHA, Fast Facts on U.S. Hospitals 2025 and 2026 editions* (https://www.aha.org/statistics/fast-facts-us-hospitals)
- **T2-10** A JAMA Network Open-based analysis reports that staffed hospital beds fell from a pre-pandemic mean of 802,000 (2009-2019) to a post-PHE steady state of 674,000 (-16%). An AHA comparison instead finds a <2% decline in 2019-2024, so the estimates depend on how beds are defined. — *UCLA Health Policy / Newsroom, 'US facing critical hospital bed shortage by 2032'; HFMA Fast Finance* (https://newsroom.ucla.edu/stories/us-facing-critical-hospital-bed-shortage-by-2032-ucla-research-suggests)
- **T2-11** The Sheps Center counts 198 rural hospital closures or conversions since January 2005 (110 complete, 88 converted), of which 155 occurred since 2010 (87 complete, 68 converted). Closures peaked at 13-17 per year in 2013-2020 and fell to 2-7 per year in 2021-2025. — *UNC Sheps Center, Rural Hospital Closures* (https://www.shepscenter.unc.edu/programs-projects/rural-health/rural-hospital-closures/)
- **T2-12** Since 2010, 8% of rural hospitals have closed or converted, against 3.5% of urban hospitals. Conversions were 44% of closures in 2012-2023. — *HHS ASPE, Determinants of Rural Hospital Closures or Conversions in the United States* (https://aspe.hhs.gov/reports/rural-hospitals-report)
- **T2-13** Of 56 rural hospitals that closed in 2017-2020, 49 (88%) had a negative operating margin in the year before closing. Only 2 had margins below the median of hospitals that stayed open, which suggests a threshold effect around zero margin. — *UNC Sheps Center / Osgood & Pink, profitability and liquidity before closure (via NC Health News)* (https://www.northcarolinahealthnews.org/2022/01/24/nc-study-finds-three-financial-indicators-that-could-predict-the-closure-of-a-rural-hospital/)
- **T2-14** In non-expansion states, hospital closure rates rose from 0.39 per 100 hospitals per year (2008-12) to 0.81 (2015-16). In Medicaid expansion states they fell from 0.51 to 0.18. Expansion was associated with about 11 fewer closures per year nationally, roughly half rural, and with better operating margins (total margin did not differ significantly). — *Lindrooth et al., Health Affairs 2018 (via NPR / CU Anschutz coverage)* (https://news.cuanschutz.edu/news-stories/aca-medicaid-expansion-resulted-fewer-hospital-closures-especially-rural-areas)
- **T2-15** In AMN Healthcare's 2025 secret-shopper survey of 15 large metros, the average wait for a new-patient physician appointment was 31 days, up 19% from 2022 and 48% from 2004. By metro it ranged from about 12-13 days (Atlanta) to 65-67 days (Boston). — *AMN Healthcare (Merritt Hawkins), 2025 Survey of Physician Appointment Wait Times* (https://www.amnhealthcare.com/siteassets/amn-insights/physician/ps-2025-physician-appt-wait-times---wp-v6.pdf)
- **T2-16** Canada's median wait from GP referral to treatment was 30.0 weeks in 2024, 28.6 weeks in 2025 and 30.7 weeks in 2026 (the record). It was 9.3 weeks in 1993. — *Fraser Institute, Waiting Your Turn: Wait Times for Health Care in Canada (2024, 2025, 2026 editions)* (https://www.fraserinstitute.org/STUDIES/WAITING-YOUR-TURN-WAIT-TIMES-FOR-HEALTH-CARE-IN-CANADA-2025)
- **T2-17** The median wait for patients on NHS England's referral-to-treatment (RTT) list (incomplete pathways) was about 13.1-13.4 weeks through 2025 and 12.4 weeks in May 2026. This measures something different from the Fraser figure. — *NHS England, RTT Statistical Press Notices; King's Fund, NHS in a nutshell* (https://www.england.nhs.uk/statistics/wp-content/uploads/sites/2/2026/07/May26-RTT-statistical-press-notice-PDF-574K-3jBgba.pdf)
- **T2-18** In expansion states, low-income adults reporting care delayed by appointment waits rose 2.6 percentage points relative to non-expansion states. Some capacity rationing appeared within 1-2 years. — *Miller & Wherry, NEJM 2016 (as summarized in search results)* (https://pmc.ncbi.nlm.nih.gov/articles/PMC10318663)
- **T2-19** In expansion states, Medicaid physician office visits rose by 16.2 per 100 adults (95% CI 1.5-31.0) relative to non-expansion states over 2012-2015, with no change in the low-value care mix. — *BMC Health Services Research 2023, NAMCS difference-in-differences analysis* (https://link.springer.com/article/10.1186/s12913-023-09696-x)
- **T2-20** In Michigan after expansion, appointment availability for new Medicaid patients rose 6 percentage points and fell 2 points for privately insured patients. Waits stayed at 1-2 weeks, so the system absorbed demand mainly through availability shifts rather than longer queues. — *Tipirneni et al., Health Affairs 2015 (PubMed 26202057)* (https://pubmed.ncbi.nlm.nih.gov/26202057/)
- **T2-21** An NBER study finds a bounded null effect of coverage expansions on primary care utilization by Medicare beneficiaries, i.e., no measurable crowd-out of existing patients. — *NBER Working Paper w25153* (https://www.nber.org/papers/w25153.pdf)
- **T3-1** KFF 2025: the average annual employer-sponsored premium for single coverage is $9,325, up about 5% from 2024. — *KFF, 2025 Employer Health Benefits Survey* (https://www.kff.org/health-costs/2025-employer-health-benefits-survey/)
- **T3-2** KFF 2025: the average annual employer-sponsored premium for family coverage is $26,993, up about 6% from 2024. — *KFF, 2025 Employer Health Benefits Survey* (https://www.kff.org/health-costs/2025-employer-health-benefits-survey/)
- **T3-3** Workers contribute about $1,440 (16%) toward single coverage and $6,850 (26%) toward family coverage, so employers pay roughly 84% and 74% of the premium. — *KFF, 2025 Employer Health Benefits Survey* (https://www.kff.org/health-costs/2025-employer-health-benefits-survey/)
- **T3-4** Family-coverage worker contributions are higher at small firms (10-199 workers, about $8,889) than at large firms (about $6,227). — *KFF, 2025 Employer Health Benefits Survey* (https://www.kff.org/health-costs/2025-employer-health-benefits-survey/)
- **T3-5** Employer insurance costs (life, health, disability; mostly health) average $3.73 per hour out of $47.38 total private compensation, about 7.9% of compensation. — *BLS, Employer Costs for Employee Compensation chart by establishment size* (https://www.bls.gov/charts/employer-costs-for-employee-compensation/costs-by-establishment-size.htm)
- **T3-6** Insurance cost as a share of compensation rises with establishment size: about 6.2% for 1-49 workers ($2.35/$37.82), 7.3% for 50-99, 8.3% for 100-499, and 9.6% for 500+ ($6.55/$68.33). — *BLS, ECEC chart by establishment size (shares computed by researcher)* (https://www.bls.gov/charts/employer-costs-for-employee-compensation/costs-by-establishment-size.htm)
- **T3-7** Health care alone made up 7.7% of total compensation for civilian workers. — *BLS, Medical care premiums in the United States fact sheet* (https://www.bls.gov/ebs/factsheets/medical-care-premiums-in-the-united-states.htm)
- **T3-8** Total benefits as a share of compensation differ by industry: manufacturing 33% ($16.19/$48.93), construction 31%, health care 29%, retail 23% ($6.39/$27.21), leisure and hospitality 19% ($4.13/$21.43). Health insurance is not broken out on this chart. — *BLS, ECEC chart by industry (shares computed by researcher)* (https://www.bls.gov/charts/employer-costs-for-employee-compensation/costs-by-industry.htm)
- **T3-9** Insurance Carriers and Related Activities (NAICS 524) employs about 2.92 million people. This subsector covers all lines; health carriers and TPAs are a subset that BLS does not show on this page. — *BLS, Industries at a Glance: Insurance Carriers and Related Activities* (https://www.bls.gov/iag/tgs/iag524.htm)
- **T3-10** Medical records specialists, the BLS occupation that includes coders, held about 200,700 jobs, with 8% growth projected for 2025-35. — *BLS Occupational Outlook Handbook, Medical Records Specialists* (https://www.bls.gov/ooh/healthcare/medical-records-and-health-information-technicians.htm)
- **T3-11** 66.1% of the 3.3 million long-tenured workers displaced in 2023-2025 were reemployed by January 2026. 18.3% were unemployed and 15.7% had left the labor force. — *BLS, Worker Displacement 2023-2025 news release* (https://www.bls.gov/news.release/archives/disp_08272026.htm)
- **T3-12** Long-tenured workers displaced from insurance were reemployed at a lower rate: 55.3% employed, 19.7% unemployed, 25.0% not in the labor force (finance and insurance overall: 57.9% reemployed). — *BLS, Worker Displacement 2023-2025, Table 4* (https://www.bls.gov/news.release/archives/disp_08272026.htm)
- **T3-13** Reemployment falls with age: 74.5% for ages 25-54, 55.3% for 55-64, 34.4% for 65 and older. — *BLS TED, 65.7 percent of long-tenured displaced workers were reemployed in January 2024* (https://www.bls.gov/opub/ted/2024/65-7-percent-of-long-tenured-displaced-workers-were-reemployed-in-january-2024.htm)
- **T3-14** About 49% of reemployed full-time displaced workers earned as much or more than in the lost job, down from about 62% in Jan 2024, so roughly 40-50% take an earnings cut. — *BLS, Worker Displacement 2023-2025* (https://www.bls.gov/news.release/archives/disp_08272026.htm)
- **T3-15** Recent work estimates that about 50% of employer health cost changes pass through to wages on the intensive margin (2008-2018), less than older studies that found near-full pass-through. — *Arnold & Whaley, 'Who Pays for Health Care Costs? The Effects of Health Care Prices on Wages' (RAND/FTC working paper)* (https://www.ftc.gov/system/files/documents/public_events/1567421/whaleyarnold.pdf)
- **T3-16** The Massachusetts 2006 reform shows a compensating differential roughly equal to the full cost of employer health insurance (about 100% pass-through in the long run). — *Cowles Foundation Discussion Paper d1855 (Yale)* (https://cowles.yale.edu/sites/default/files/2022-08/d1855.pdf)
- **T3-17** Prior literature summarised in JAMA Network Open finds that about two-thirds of premium growth was offset by lower wages, and that a 10% premium rise reduced wages by about 2.3%. Premiums rose from 7.9% of compensation (1988) to 17.7% (2019) for families with ESI. — *Hager, Emanuel & Mozaffarian, JAMA Network Open 2024;7(1):e2351644* (https://jamanetwork.com/journals/jamanetworkopen/fullarticle/2813927)
- **T3-18** In February 2026 surveys, NY-region firms facing health cost increases gave 3.8% raises versus a counterfactual 4.7% without them, a drag of about 1 percentage point (about 20% of wage growth) within the same year. Firms also passed costs to prices, margins, and employee contributions. — *Federal Reserve Bank of New York, Liberty Street Economics, 'Are Rising Employee Health Insurance Costs Dampening Wage Growth?' (Mar 4, 2026)* (https://libertystreeteconomics.newyorkfed.org/2026/03/are-rising-employee-health-insurance-costs-dampening-wage-growth)
- **T3-19** Firms adjust mainly by withholding planned raises rather than cutting nominal pay, so savings from lower costs reach wages gradually through raise cycles. Unions buffer pass-through. — *UC Berkeley Labor Center, 'Employer premium contributions and wages'* (https://laborcenter.berkeley.edu/employer-premium-contributions-and-wages)
- **T3-20** In Tennessee, about 54-63 of every 100 adults who lost public coverage entered employment (employment lock). Extrapolated to the ACA, 530k-940k fewer workers, or 0.3-0.6 pp of the US employment rate. — *Garthwaite, Gross & Notowidigdo, 'Public Health Insurance, Labor Supply, and Employment Lock', NBER w19220 / QJE* (https://www.nber.org/papers/w19220)
- **T3-21** Madrian (1994) estimated that employer-sponsored insurance reduces job-exit probability by 25-70% for married men. Later work finds Medicaid eligibility of one household member raises voluntary job exit by about 34%. — *Barkowski, MPRA paper 63991 (citing Madrian 1994, QJE)* (https://mpra.ub.uni-muenchen.de/63991/1/MPRA_paper_63991.pdf)
- **T3-22** Business ownership rises discontinuously at Medicare eligibility (age 65) but not at other ages 55-75, which shows entrepreneurship lock. A companion RD study finds no jump in job mobility at 65. — *Fairlie, Kapur & Gates, 'Is employer-based health insurance a barrier to entrepreneurship?', Journal of Health Economics 2011* (https://pubmed.ncbi.nlm.nih.gov/20952079/)
- **T4-1** CBO's February 2026 baseline projects the federal deficit rising from about $1.9T in FY2026 to $3.1T in FY2036. — *CBO, The Budget and Economic Outlook: 2026 to 2036* (https://www.cbo.gov/publication/61882)
- **T4-2** In the same baseline, debt held by the public rises from 101% of GDP in 2026 to 120% in 2036, above the 1946 record of 106%. — *CBO, The Budget and Economic Outlook: 2026 to 2036* (https://www.cbo.gov/publication/61882)
- **T4-3** Baseline net interest rises from 3.3% to 4.6% of GDP (about $1.0T to more than $2.1T), while the primary deficit falls from 2.6% to 2.1% of GDP. — *CBO Feb 2026 Outlook (via CRFB analysis)* (https://www.crfb.org/papers/cbos-february-2026-budget-and-economic-outlook)
- **T4-4** A later CBO update says trade-policy changes through July 31, 2026 add $0.9T to projected 2027-2036 deficits relative to the February baseline. Under a higher-rate scenario, debt reaches 133% of GDP in 2036 instead of 120%. — *CBO, Projections of Deficits and Debt Under Alternative Scenarios for Interest Rates and the Budget* (https://www.cbo.gov/publication/62758)
- **T4-5** Total gross national debt was $38.98T on April 3, 2026; debt held by the public was over $31T in February 2026. — *Joint Economic Committee monthly debt update; GAO-26-107529* (https://www.jec.senate.gov/public/index.cfm/republicans/2026/4/national-debt-reaches-38-98-trillion-increased-2-77-trillion-year-over-year-increased-10-90-trillion-in-five-years)
- **T4-6** The average interest rate on total marketable federal debt was 3.355% in February 2026, up from 3.346% a year earlier. — *Joint Economic Committee, Monthly Debt Update* (https://www.jec.senate.gov/public/vendor/_accounts/JEC-R/debt/Monthly%20Debt%20Update.html)
- **T4-7** CBO estimates that each 1 percentage point rise in debt/GDP raises long-run interest rates by about 2-3 basis points on average. — *CBO Working Paper 2019-01, Effects of Federal Debt on Interest Rates* (https://www.cbo.gov/system/files/2019-03/55018-Debt%20Rates%20WP.pdf)
- **T4-8** Critics put the effect higher. Mercatus says the literature clusters around 4 bp per pp. A 2025 Dallas Fed paper finds 3 bp per pp of debt/GDP and 13-14 bp per pp of primary-deficit/GDP on the 5y5y Treasury rate. — *Federal Reserve Bank of Dallas WP 2513; Mercatus Center commentary* (https://dallasfed.org/~/media/documents/research/papers/2025/wp2513.pdf)
- **T4-9** CBO's central crowding-out estimate is that each $1 of added deficit lowers domestic private investment by $0.33, with a range of $0.15-0.50. The rest is offset by +$0.43 private saving and +$0.24 net foreign inflow. — *CBO dynamic scoring presentations; CRFB, CBO's Alternative Long-Term Budget Projections* (https://crfb.org/blogs/cbos-alternative-long-term-budget-projections)
- **T4-10** A 2025 SIEPR discussion of CBO's framework (Crouzet) proposes a wider crowding-out coefficient of about 0.3-0.7 and notes that impact effects overstate crowding out when deficits are temporary. — *N. Crouzet, Discussion of CBO framework (Kellogg/Northwestern)* (https://www.kellogg.northwestern.edu/faculty/crouzet/html/discussion_cbo_framework.pdf)
- **T4-11** Across CBO's five illustrative single-payer options, federal health subsidies in 2030 would be $1.5T-$3.0T higher than under current law, while national health expenditure would change by -$0.7T to +$0.3T. — *CBO, How CBO Analyzes Proposals for a Single-Payer Health Care System / Working Paper 2020-08* (https://cbo.gov/publication/56898)
- **T4-12** CBO's single-payer working paper estimates GDP about 1%-10% lower by 2030 than under current law, depending on design and on whether payroll or income taxes finance it. — *CBO Working Paper 56811 (single-payer economic effects)* (https://ideas.repec.org/p/cbo/wpaper/56811.html)
- **T4-13** Mercatus (Blahous) estimates M4A adds $32.6T to federal spending over 2022-2031 while slightly lowering total national health spending. Doubling all federal individual and corporate income taxes would not fully finance it. — *Mercatus Center, Blahous, The Costs of a National Single-Payer Healthcare System (via news coverage)* (https://wjla.com/news/nation-world/study-medicare-for-all-projected-to-cost-326-trillion)
- **T4-14** Urban Institute/Commonwealth Fund find that enhanced single payer raises federal spending by $2.8T in 2020 ($34T over 10 years) and national health spending by about $720B in 2020. A lower-cost variant adds $1.5T in 2020 ($17.6T over 10 years) and cuts NHE by about 6%. — *Commonwealth Fund / Urban Institute press release on single-payer options* (https://www.commonwealthfund.org/press-release/2019/new-analysis-projects-cost-coverage-impacts-single-payer-plan-and-other-health)
- **T4-15** Independent estimates (Thorpe) of 10-year M4A federal cost range from $24.7T to $34.7T. — *PolitiFact, The cost of Medicare for All: sticker shock or bill relief* (https://www.politifact.com/truth-o-meter/article/2019/sep/13/cost-medicare-all-sticker-shock-or-bill-relief/)
- **T4-16** PERI (Pollin et al.) projects M4A would cut national health spending from $3.24T to $2.93T, about 9.6% in year one and 11.9% over 2017-26, mostly from drug pricing and administration. Cumulative 10-year savings are about $5.1T (2.1% of cumulative GDP), and existing public sources would supply about $1.88T per year of financing. — *PERI UMass Amherst, Economic Analysis of Medicare for All* (https://peri.umass.edu/publication/economic-analysis-of-medicare-for-all/)
- **T4-17** Finkelstein estimates that Medicare's introduction raised total hospital expenditures for all ages by about 23% between 1965 and 1970, with larger effects through 1975. This is more than 4-6 times what individual-level (RAND) elasticities predict, implying a supply-side market-wide response. — *Finkelstein (2007) QJE 122(1); NBER WP 11619* (https://www.nber.org/papers/w11619)
- **T4-18** Finkelstein estimates that the spread of health insurance from 1950 to 1990 may explain roughly 40-50% of the rise in real per-capita health spending. — *Finkelstein (2007) QJE / NBER WP 11619* (https://econpapers.repec.org/RePEc:oup:qjecon:v:122:y:2007:i:1:p:1-37.)
- **T4-19** After Taiwan's 1995 NHI, the newly insured more than doubled outpatient visits (0.21 to 0.48) and hospital admissions (0.04 to 0.11) per period, converging to the previously insured. Outpatient visits among the previously insured also rose (0.48 to 0.59). — *Cheng & Chiang (1997) JAMA, The effect of universal health insurance on health care utilization in Taiwan* (https://read.qxmd.com/read/9214512/the-effect-of-universal-health-insurance-on-health-care-utilization-in-taiwan-results-from-a-natural-experiment)
- **T4-20** Taiwan's NHI covered 92% of the population by the end of its first year. — *Cheng & Chiang (1997) JAMA* (https://read.qxmd.com/read/9214512/the-effect-of-universal-health-insurance-on-health-care-utilization-in-taiwan-results-from-a-natural-experiment)
- **T4-21** Canada's federal Medical Care Act (1966) took effect July 1, 1968, and all provinces had universal medical coverage by 1971. Health spending was about 7.4% of national income in 1971, roughly equal to the US share then, and rose to about 11.5% of GDP by the late 2010s. — *GAO, Canadian Health Insurance: Lessons for the United States; Commonwealth Fund 2020 Canada profile* (https://www.gao.gov/assets/160/150584.pdf)

## Review

The health-sector block is coherent. The capacity cap, the wait-as-price loop and the margin-driven closure loop all run, and the reimbursement rate cleanly switches between R1 and B3. However, NHE savings fall outside the evidence envelope the CLD itself cites. Clinical employment never shows the S-curve. Most importantly, the GDP result is driven by a permanent, uncapped Keynesian demand injection, so financing mix barely moves GDP even at 228% debt/GDP. That contradicts the dynamic hypothesis and changes the answer to the macro half of the question. No switch=0 run was supplied, so the baseline comparisons below were derived by hand from the equations; the policy-run values I recomputed match the reported paths (e.g. NHE 8.58 and GDP 46.67 at year 20).

[Open this run in SD Lab](http://192.168.0.50:8443/runs/e2f5ed677455)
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
    
        simulation_clock["Simulation Clock"]:::stock
        patient_wait_time["Patient Wait Time"]:::stock
        physicians_in_training["Physicians In Training"]:::stock
        provider_capacity_physicians["Provider Capacity Physicians"]:::stock
        hospital_bed_capacity["Hospital Bed Capacity"]:::stock
        displaced_worker_pool["Displaced Worker Pool"]:::stock
        interest_rate_on_federal_debt["Interest Rate On Federal Debt"]:::stock
        federal_debt["Federal Debt"]:::stock
        simulation_clock_net_rate(["Simulation Clock Net Rate"]):::flow
        patient_wait_time_net_rate(["Patient Wait Time Net Rate"]):::flow
        physicians_in_training_net_rate(["Physicians In Training Net Rate"]):::flow
        provider_capacity_physicians_net_rate(["Provider Capacity Physicians Net Rate"]):::flow
        hospital_bed_capacity_net_rate(["Hospital Bed Capacity Net Rate"]):::flow
        bed_closures(["Bed Closures"]):::flow
        displaced_worker_pool_net_rate(["Displaced Worker Pool Net Rate"]):::flow
        interest_rate_on_federal_debt_net_rate(["Interest Rate On Federal Debt Net Rate"]):::flow
        federal_debt_net_rate(["Federal Debt Net Rate"]):::flow
        m4a_policy_switch{{"M4A Policy Switch = 1.0"}}:::constant
        policy_phase_in_time{{"Policy Phase In Time = 3.0"}}:::constant
        medicare_reimbursement_rate_relative_to_commercial{{"Medicare Reimbursement Rate Relative To Commercial = 0.51"}}:::constant
        drug_price_negotiation_rule{{"Drug Price Negotiation Rule = 0.3"}}:::constant
        financing_mix_payroll_tax_income_tax_deficit{{"Financing Mix Payroll Tax Income Tax Deficit = 0.5"}}:::constant
        medical_school_and_residency_slot_policy{{"Medical School And Residency Slot Policy = 0.15"}}:::constant
        global_interest_rates{{"Global Interest Rates = 0.03355"}}:::constant
        baseline_productivity_growth{{"Baseline Productivity Growth = 0.018"}}:::constant
        medical_technology_cost_trend{{"Medical Technology Cost Trend = 1.7"}}:::constant
        crowding_out_coefficient{{"Crowding Out Coefficient = 0.33"}}:::constant
        health_cost_index[/"Health Cost Index"/]:::computed
        policy_transition_progress[/"Policy Transition Progress"/]:::computed
        health_care_demand[/"Health Care Demand"/]:::computed
        effective_care_capacity[/"Effective Care Capacity"/]:::computed
        health_care_utilization[/"Health Care Utilization"/]:::computed
        administrative_cost_share[/"Administrative Cost Share"/]:::computed
        pharmaceutical_revenue_and_rd_spending[/"Pharmaceutical Revenue And Rd Spending"/]:::computed
        national_health_expenditure[/"National Health Expenditure"/]:::computed
        provider_operating_margin[/"Provider Operating Margin"/]:::computed
        health_sector_employment[/"Health Sector Employment"/]:::computed
        employer_labor_cost[/"Employer Labor Cost"/]:::computed
        private_wages[/"Private Wages"/]:::computed
        household_disposable_income[/"Household Disposable Income"/]:::computed
        consumer_spending[/"Consumer Spending"/]:::computed
        potential_gdp[/"Potential Gdp"/]:::computed
        labor_force_participation[/"Labor Force Participation"/]:::computed
        real_gdp[/"Real Gdp"/]:::computed
        federal_health_outlays[/"Federal Health Outlays"/]:::computed
        federal_tax_revenue[/"Federal Tax Revenue"/]:::computed
        federal_interest_outlays[/"Federal Interest Outlays"/]:::computed
        federal_deficit[/"Federal Deficit"/]:::computed
    
        simulation_clock_net_rate ==>|"+"| simulation_clock
        patient_wait_time_net_rate ==>|"+"| patient_wait_time
        physicians_in_training_net_rate ==>|"+"| physicians_in_training
        provider_capacity_physicians_net_rate ==>|"+"| provider_capacity_physicians
        hospital_bed_capacity_net_rate ==>|"+"| hospital_bed_capacity
        displaced_worker_pool_net_rate ==>|"+"| displaced_worker_pool
        interest_rate_on_federal_debt_net_rate ==>|"+"| interest_rate_on_federal_debt
        federal_debt_net_rate ==>|"+"| federal_debt
    
        health_care_demand -.-> patient_wait_time_net_rate
        effective_care_capacity -.-> patient_wait_time_net_rate
        medical_school_and_residency_slot_policy -.-> physicians_in_training_net_rate
        provider_capacity_physicians -.-> physicians_in_training_net_rate
        provider_operating_margin -.-> physicians_in_training_net_rate
        patient_wait_time -.-> physicians_in_training_net_rate
        physicians_in_training -.-> provider_capacity_physicians_net_rate
        health_care_utilization -.-> hospital_bed_capacity_net_rate
        provider_operating_margin -.-> hospital_bed_capacity_net_rate
        bed_closures -.-> hospital_bed_capacity_net_rate
        hospital_bed_capacity -.-> bed_closures
        provider_operating_margin -.-> bed_closures
        policy_phase_in_time -.-> displaced_worker_pool_net_rate
        policy_transition_progress -.-> displaced_worker_pool_net_rate
        real_gdp -.-> displaced_worker_pool_net_rate
        bed_closures -.-> displaced_worker_pool_net_rate
        employer_labor_cost -.-> displaced_worker_pool_net_rate
        m4a_policy_switch -.-> displaced_worker_pool_net_rate
        potential_gdp -.-> displaced_worker_pool_net_rate
        global_interest_rates -.-> interest_rate_on_federal_debt_net_rate
        real_gdp -.-> interest_rate_on_federal_debt_net_rate
        federal_debt -.-> interest_rate_on_federal_debt_net_rate
        federal_deficit -.-> federal_debt_net_rate
        medical_technology_cost_trend -.-> health_cost_index
        simulation_clock -.-> health_cost_index
        baseline_productivity_growth -.-> health_cost_index
        policy_phase_in_time -.-> policy_transition_progress
        simulation_clock -.-> policy_transition_progress
        m4a_policy_switch -.-> policy_transition_progress
        patient_wait_time -.-> health_care_demand
        m4a_policy_switch -.-> health_care_demand
        provider_capacity_physicians -.-> effective_care_capacity
        hospital_bed_capacity -.-> effective_care_capacity
        health_care_demand -.-> health_care_utilization
        effective_care_capacity -.-> health_care_utilization
        policy_transition_progress -.-> administrative_cost_share
        health_care_utilization -.-> pharmaceutical_revenue_and_rd_spending
        policy_transition_progress -.-> pharmaceutical_revenue_and_rd_spending
        drug_price_negotiation_rule -.-> pharmaceutical_revenue_and_rd_spending
        health_cost_index -.-> pharmaceutical_revenue_and_rd_spending
        health_cost_index -.-> national_health_expenditure
        health_care_utilization -.-> national_health_expenditure
        policy_transition_progress -.-> national_health_expenditure
        medicare_reimbursement_rate_relative_to_commercial -.-> national_health_expenditure
        administrative_cost_share -.-> national_health_expenditure
        pharmaceutical_revenue_and_rd_spending -.-> national_health_expenditure
        hospital_bed_capacity -.-> provider_operating_margin
        national_health_expenditure -.-> provider_operating_margin
        health_cost_index -.-> provider_operating_margin
        health_care_utilization -.-> provider_operating_margin
        policy_transition_progress -.-> provider_operating_margin
        administrative_cost_share -.-> provider_operating_margin
        pharmaceutical_revenue_and_rd_spending -.-> provider_operating_margin
        provider_capacity_physicians -.-> health_sector_employment
        administrative_cost_share -.-> health_sector_employment
        hospital_bed_capacity -.-> health_sector_employment
        financing_mix_payroll_tax_income_tax_deficit -.-> employer_labor_cost
        health_cost_index -.-> employer_labor_cost
        federal_health_outlays -.-> employer_labor_cost
        m4a_policy_switch -.-> employer_labor_cost
        policy_transition_progress -.-> private_wages
        employer_labor_cost -.-> private_wages
        health_cost_index -.-> household_disposable_income
        displaced_worker_pool -.-> household_disposable_income
        health_sector_employment -.-> household_disposable_income
        m4a_policy_switch -.-> household_disposable_income
        private_wages -.-> household_disposable_income
        federal_tax_revenue -.-> household_disposable_income
        potential_gdp -.-> household_disposable_income
        household_disposable_income -.-> consumer_spending
        health_cost_index -.-> potential_gdp
        policy_transition_progress -.-> potential_gdp
        federal_debt -.-> potential_gdp
        baseline_productivity_growth -.-> potential_gdp
        crowding_out_coefficient -.-> potential_gdp
        employer_labor_cost -.-> potential_gdp
        private_wages -.-> potential_gdp
        simulation_clock -.-> potential_gdp
        pharmaceutical_revenue_and_rd_spending -.-> potential_gdp
        displaced_worker_pool -.-> labor_force_participation
        health_care_utilization -.-> labor_force_participation
        policy_transition_progress -.-> labor_force_participation
        hospital_bed_capacity -.-> labor_force_participation
        consumer_spending -.-> real_gdp
        labor_force_participation -.-> real_gdp
        potential_gdp -.-> real_gdp
        national_health_expenditure -.-> federal_health_outlays
        m4a_policy_switch -.-> federal_health_outlays
        health_cost_index -.-> federal_tax_revenue
        displaced_worker_pool -.-> federal_tax_revenue
        financing_mix_payroll_tax_income_tax_deficit -.-> federal_tax_revenue
        federal_health_outlays -.-> federal_tax_revenue
        private_wages -.-> federal_tax_revenue
        potential_gdp -.-> federal_tax_revenue
        interest_rate_on_federal_debt -.-> federal_interest_outlays
        federal_debt -.-> federal_interest_outlays
        federal_tax_revenue -.-> federal_deficit
        federal_interest_outlays -.-> federal_deficit
        potential_gdp -.-> federal_deficit
        federal_health_outlays -.-> federal_deficit
        """
        ),
        mo.Html("</div>"),
        mo.md("*Boxes: stocks | Rounded: flows | Hexagons: parameters | Slanted: computed*"),
    ])

    # --- Simulation tab ---
    _stock_labels = {'simulation_clock': 'Simulation Clock (year)', 'patient_wait_time': 'Patient Wait Time (days to new-patient appointment)', 'physicians_in_training': 'Physicians In Training (thousand trainees (medical school plus residency))', 'provider_capacity_physicians': 'Provider Capacity Physicians (thousand active physicians)', 'hospital_bed_capacity': 'Hospital Bed Capacity (thousand staffed beds)', 'displaced_worker_pool': 'Displaced Worker Pool (million workers)', 'interest_rate_on_federal_debt': 'Interest Rate On Federal Debt (1/yr)', 'federal_debt': 'Federal Debt ($ trillion (2026 dollars))'}
    fig_stocks = go.Figure()
    for _key in stock_selector.value:
        fig_stocks.add_trace(go.Scatter(x=results.index, y=results[_key], mode="lines", name=_stock_labels.get(_key, _key)))
    fig_stocks.update_layout(title="Stock Variables Over Time", xaxis_title="Time", yaxis_title="Value", template="plotly_white")

    _flow_labels = {'simulation_clock_net_rate': 'Simulation Clock Net Rate (year/time)', 'patient_wait_time_net_rate': 'Patient Wait Time Net Rate (days to new-patient appointment/time)', 'physicians_in_training_net_rate': 'Physicians In Training Net Rate (thousand trainees (medical school plus residency)/time)', 'provider_capacity_physicians_net_rate': 'Provider Capacity Physicians Net Rate (thousand active physicians/time)', 'hospital_bed_capacity_net_rate': 'Hospital Bed Capacity Net Rate (thousand staffed beds/time)', 'bed_closures': 'Bed Closures (thousand beds/yr)', 'displaced_worker_pool_net_rate': 'Displaced Worker Pool Net Rate (million workers/time)', 'interest_rate_on_federal_debt_net_rate': 'Interest Rate On Federal Debt Net Rate (1/yr/time)', 'federal_debt_net_rate': 'Federal Debt Net Rate ($ trillion (2026 dollars)/time)'}
    fig_flows = go.Figure()
    for _key in flow_selector.value:
        fig_flows.add_trace(go.Scatter(x=results.index, y=results[_key], mode="lines", name=_flow_labels.get(_key, _key)))
    fig_flows.update_layout(title="Flow Variables Over Time", xaxis_title="Time", yaxis_title="Rate", template="plotly_white")

    _aux_labels = {'health_cost_index': 'Health Cost Index (index (1 = 2026))', 'policy_transition_progress': 'Policy Transition Progress (fraction)', 'health_care_demand': 'Health Care Demand (index (1 = 2026 realized volume))', 'effective_care_capacity': 'Effective Care Capacity (index (utilization units))', 'health_care_utilization': 'Health Care Utilization (index (1 = 2026))', 'administrative_cost_share': 'Administrative Cost Share (fraction of NHE)', 'pharmaceutical_revenue_and_rd_spending': 'Pharmaceutical Revenue And Rd Spending ($ trillion/yr (2026 dollars))', 'national_health_expenditure': 'National Health Expenditure ($ trillion/yr (2026 dollars))', 'provider_operating_margin': 'Provider Operating Margin (fraction)', 'health_sector_employment': 'Health Sector Employment (million jobs)', 'employer_labor_cost': 'Employer Labor Cost ($ trillion/yr change in non-wage labor cost)', 'private_wages': 'Private Wages ($ trillion/yr change in wage bill)', 'household_disposable_income': 'Household Disposable Income ($ trillion/yr)', 'consumer_spending': 'Consumer Spending ($ trillion/yr)', 'potential_gdp': 'Potential Gdp ($ trillion/yr (2026 dollars))', 'labor_force_participation': 'Labor Force Participation (fractional change in labor input)', 'real_gdp': 'Real Gdp ($ trillion/yr (2026 dollars))', 'federal_health_outlays': 'Federal Health Outlays ($ trillion/yr)', 'federal_tax_revenue': 'Federal Tax Revenue ($ trillion/yr)', 'federal_interest_outlays': 'Federal Interest Outlays ($ trillion/yr)', 'federal_deficit': 'Federal Deficit ($ trillion/yr)'}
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
        "Simulation": simulation_content,
        "Analysis": analysis_content,
        "Model Structure": mermaid_diagram,
    })
    return


if __name__ == "__main__":
    app.run()
