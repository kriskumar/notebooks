# /// script
# requires-python = ">=3.12"
# dependencies = [
#     "marimo",
# ]
# ///


import marimo

__generated_with = "0.10.0"
app = marimo.App(width="full", app_title='Quantum Cryptography Market Impact — Briefing')


@app.cell
def cell_imports():
    import marimo as mo
    import json
    return (mo, json)



@app.cell
def cell_header(mo):
    mo.md("# Quantum Cryptography Market Impact\n**Model Briefing** · v3.0.0 · **Cybersecurity** · Generated 2026-05-05 13:29\n\nSD model of quantum computing's impact on cryptographic security, investment flows, and digital trust. Models four interacting feedback loops: R1 Arms Race (quantum capability -> perceived threat -> investment -> capability), B1 Migration Cost Brake (PQC adoption slowed by legacy tech debt, reduced by crypto_agility_level), R4 Harvest-Now-Decrypt-Later Spiral (HNDL stockpile accumulation amplifies urgency), R6 Breach Amplifier (breach events erode trust, driving emergency capital rotation). Seve…\n\n---")
    return



@app.cell
def cell_overview(mo):
    mo.md('## Model Overview\n\n| Stocks | Flows | Parameters | Computed | Time Horizon | Time Step |\n|--------|-------|------------|----------|-------------|-----------|\n| 7 | 10 | 14 | 5 | t=0→35 | Δt=1 |\n\n**Stocks:** `quantum_capability`, `pqc_adoption`, `hndl_stockpile`, `digital_trust`, `quantum_investment`, `crypto_agility_level`, `regulatory_mandate_strength`\n**Policy levers:** `breach_sensitivity`, `rd_efficiency`, `migration_speed`, `migration_cost_factor`\n\n\n**Tags:** `quantum computing` · `cryptography` · `PQC` · `HNDL` · `cybersecurity` · `digital trust` · `investment` · `market impact` · `Q-Day` · `post-quantum`')
    return



@app.cell
def cell_structure(mo):
    mo.vstack([
        mo.md('## Model Structure'),
        mo.mermaid('flowchart LR\n    classDef stock fill:#dbeafe,stroke:#2563eb,color:#1e3a8a\n    classDef flow fill:#f0fdf4,stroke:#16a34a,color:#14532d\n    quantum_capability["quantum_capability"]:::stock\n    capability_growth_fl(("capability_growth")):::flow\n    capability_growth_fl --> quantum_capability\n    pqc_adoption["pqc_adoption"]:::stock\n    migration_rate_fl(("migration_rate")):::flow\n    migration_rate_fl --> pqc_adoption\n    hndl_stockpile["hndl_stockpile"]:::stock\n    data_capture_rate_fl(("data_capture_rate")):::flow\n    data_capture_rate_fl --> hndl_stockpile\n    hndl_decay_fl(("hndl_decay")):::flow\n    hndl_stockpile --> hndl_decay_fl\n    digital_trust["digital_trust"]:::stock\n    trust_restoration_fl(("trust_restoration")):::flow\n    trust_restoration_fl --> digital_trust\n    trust_erosion_fl(("trust_erosion")):::flow\n    digital_trust --> trust_erosion_fl\n    quantum_investment["quantum_investment"]:::stock\n    investment_inflow_fl(("investment_inflow")):::flow\n    investment_inflow_fl --> quantum_investment\n    investment_depreciation_fl(("investment_depreciation")):::flow\n    quantum_investment --> investment_depreciation_fl\n    crypto_agility_level["crypto_agility_level"]:::stock\n    agility_growth_rate_fl(("agility_growth_rate")):::flow\n    agility_growth_rate_fl --> crypto_agility_level\n    regulatory_mandate_strength["regulatory_mandate_strength"]:::stock\n    mandate_growth_rate_fl(("mandate_growth_rate")):::flow\n    mandate_growth_rate_fl --> regulatory_mandate_strength'),
    ])
    return



@app.cell
def cell_feedback_loops(mo):
    mo.md('## Feedback Loops\n\n### R1 Breach-Investment Amplifier - Reinforcing (R)\n\nBreaches erode trust, which drives emergency investment, which temporarily amplifies market attention.\n\n\n**Causal chain:** breach_rate -> market_trust -> migration_rate -> investment_flow -> breach_rate...\n\n\n### B1 Migration Saturation - Balancing (B)\n\nAs PQC adoption grows, the remaining vulnerable population shrinks, slowing further migration.\n\n\n**Causal chain:** pqc_adoption -> migration_rate -> pqc_adoption -> pqc_adoption...\n\n\n### R2 Agility Flywheel - Reinforcing (R)\n\nCrypto agility investment reduces friction, making further migration faster and cheaper.\n\n\n**Causal chain:** crypto_agility_level -> migration_rate -> pqc_adoption -> crypto_agility_level -> crypto_agility_level...\n\n')
    return



@app.cell
def cell_assumptions(mo):
    mo.md('## Assumptions & Parameters\n\n_[LEVER] = policy lever (scenario variable)_\n\n| Category | Variable | Value | Units | Rationale |\n|----------|----------|-------|-------|-----------|\n| Stock | `quantum_capability` | init: 0.05 | index | Quantum computing capability index 0=none, 1=cryptographically relevant (can break RSA/ECC). R1 stock. |\n| Stock | `pqc_adoption` | init: 0.0003 | fraction | Fraction of enterprise systems migrated to post-quantum cryptography. Init=0.0003 per Sowa et al. (2024) real-world measurement. B1 stock. |\n| Stock | `hndl_stockpile` | init: 15.0 | index | Harvest-Now-Decrypt-Later stockpile index. Adversarially captured encrypted data awaiting future quantum decryption. R4 stock. |\n| Stock | `digital_trust` | init: 80.0 | index | Market and public confidence in encrypted digital infrastructure (0-100). R6 stock. Erodes on breach events, restores with PQC adoption. |\n| Stock | `quantum_investment` | init: 25.0 | billion USD | Cumulative quantum security investment pool ($B). Drives capability growth via R1 and crypto_agility_level accumulation. Initial ~$25B reflects 2025 baseline. |\n| Stock | `crypto_agility_level` | init: 0.1 | index | Organizational crypto-agility capability (0=rigid legacy, 1=fully agile). Reduces B1 migration cost drag. Grows with investment. Ref: Lohmiller (2025), Mosca & Piani (2023). |\n| Stock | `regulatory_mandate_strength` | init: 0.1 | index | Cumulative regulatory mandate strength (0=voluntary, 1=fully mandated). Linear ramp from 0.1 (2025) to 1.0 (2045) via NIST PQC 2024, CISA 2030, NSA 2035 milestones. |\n| Flow | `capability_growth` | f(vars) | index/year | Rate of quantum capability growth. Logistic ceiling (1-quantum_capability) ensures saturation at cryptographic relevance threshold. |\n| Flow | `migration_rate` | f(vars) | fraction/year | PQC adoption rate. Numerator: urgency * speed * regulatory_mandate * (1-adoption). B1 denominator: (1 + cost_factor*(1-agility)*classical_vuln). Crypto_agility eliminates cost drag… |\n| Flow | `agility_growth_rate` | f(vars) | index/year | Rate of crypto-agility capability accumulation. Logistic growth: investment * fraction * (1-agility). Saturates at 1.0 as organizations become fully agile. |\n| Flow | `mandate_growth_rate` | f(vars) | index/year | Rate of regulatory mandate ramp-up. Constant at mandate_growth_cap (0.045/yr) until regulatory_mandate_strength saturates at 1.0. Reaches full mandate at t=20 (2045). |\n| Flow | `data_capture_rate` | f(vars) | index/year | Rate of adversarial encrypted data collection. Two components: active (breach-driven) + passive (bulk collection proportional to classical_vulnerability). |\n| Flow | `hndl_decay` | f(vars) | index/year | Rate at which harvested data loses sensitivity - old records become less strategically valuable over time. |\n| Flow | `trust_erosion` | f(vars) | index/year | Rate of digital trust erosion driven by cryptographic breach events. R6 flow. |\n| Flow | `trust_restoration` | f(vars) | index/year | Trust restoration rate from PQC adoption. Logistic ceiling: MAX(0,(100-digital_trust)/100) ensures trust cannot exceed 100. |\n| Flow | `investment_inflow` | f(vars) | billion USD/year | Annual quantum security investment inflow. Floored at base_investment via MAX to prevent negative inflows. Driven by investment_pressure (threat + trust deficit). |\n| Flow | `investment_depreciation` | f(vars) | billion USD/year | Investment pool depreciation - reflects obsolescence of deployed quantum security capital. |\n| Parameter | `[LEVER] breach_sensitivity` | 0.25 | dimensionless | POLICY LEVER. Sensitivity of breach rate to quantum capability and classical vulnerability. 0.25=baseline. 0.50=aggressive adversary (nation-state scenario). |\n| Parameter | `[LEVER] rd_efficiency` | 0.003 | index/billion USD/year | POLICY LEVER. R&D efficiency converting investment to capability. 0.003=Q-Day ~2038-40 (baseline). 0.008=Q-Day ~2032 (bull). 0.001=Q-Day ~2055 (bear). |\n| Parameter | `base_investment` | 3.0 | billion USD/year | Floor level of annual quantum security investment ($3B/yr baseline). |\n| Parameter | `inv_sensitivity` | 1.2 | billion USD/index | Sensitivity of investment inflow to investment_pressure signal. |\n| Parameter | `inv_depreciation_rate` | 0.04 | 1/year | Annual depreciation rate of quantum investment pool (4%/yr). |\n| Parameter | `[LEVER] migration_speed` | 0.08 | 1/year | POLICY LEVER. Base PQC migration speed per unit urgency. 0.08=baseline. 0.20=strong regulatory mandate (S2 scenario). 0.04=voluntary-only. |\n| Parameter | `[LEVER] migration_cost_factor` | 3.0 | dimensionless | POLICY LEVER. B1 loop drag multiplier (reduced by crypto_agility_level). 3=baseline. 1=cloud-native. 6=heavy legacy (banking/healthcare mainframes). |\n| Parameter | `passive_capture_rate` | 0.4 | index/year | Rate of passive HNDL collection per unit classical_vulnerability. Represents bulk interception of encrypted traffic. |\n| Parameter | `data_per_breach` | 1.5 | index/event | HNDL stockpile index units added per breach event. |\n| Parameter | `data_obsolescence_rate` | 0.02 | 1/year | Annual rate at which harvested data loses strategic sensitivity (2%/yr = 50yr half-life for long-lived secrets). |\n| Parameter | `trust_damage_per_breach` | 3.0 | index/event | Digital trust index points eroded per breach event. Higher for public-facing sectors (finance, healthcare). |\n| Parameter | `trust_recovery_speed` | 8.0 | index/year | Maximum trust restoration rate at full PQC adoption. Actual rate scaled by adoption level and remaining trust headroom. |\n| Parameter | `agility_investment_fraction` | 0.003 | 1/billion USD/year | Fraction of quantum investment that builds crypto-agility capability. 0.003=baseline (each $1B invested adds 0.003 units of agility at full headroom). |\n| Parameter | `mandate_growth_cap` | 0.045 | index/year | Annual ramp rate for regulatory_mandate_strength (0.045 = 0.9 total rise over 20yr, reaching full mandate at t=20/2045). Caps mandate_growth_rate via MIN. |\n| Auxiliary | `classical_vulnerability` | f(vars) | fraction | Fraction of infrastructure still using classical (RSA/ECC) encryption. Drives passive HNDL collection and B1 migration cost drag. |\n| Auxiliary | `perceived_threat` | f(vars) | index | Perceived quantum threat level. Amplified by HNDL stockpile: capability * (1 + stockpile/100). Drives R1 investment feedback. |\n| Auxiliary | `breach_rate` | f(vars) | events/year | Rate of cryptographic breach events. Product of capability, remaining vulnerability, and breach_sensitivity parameter. Peaks near Q-Day before PQC adoption reduces classical_vulner… |\n| Auxiliary | `urgency_signal` | f(vars) | index | Enterprise urgency to migrate to PQC. Driven by HNDL stockpile * quantum_capability; dampened by digital_trust (high trust reduces urgency). Feeds migration_rate. |\n| Auxiliary | `investment_pressure` | f(vars) | index | Total investment pressure = perceived_threat + (100-digital_trust)/10. Combines R1 (capability fear) and R6 (trust deficit) signals. |')
    return



@app.cell
def cell_references(mo):
    mo.md('## References\n\n**[1]** National Academies of Sciences, Engineering, and Medicine (2019). *Quantum Computing: Progress and Prospects*. [[DOI: 10.17226/25196]](https://doi.org/10.17226/25196)\n> Foundational reference for quantum threat timeline estimates\n\n**[2]** NIST (2024). *Post-Quantum Cryptography: Current State and Quantum Mitigation*. [[Link]](https://csrc.nist.gov/projects/post-quantum-cryptography)\n> PQC standardization and migration timelines\n\n**[3]** Mosca, M. & Piani, M. (2023). *Quantum threat timeline report*. [[Link]](https://globalriskinstitute.org/publication/2023-quantum-threat-timeline-report/)\n> Cryptographically relevant quantum computer probability by 2033\n')
    return



@app.cell
def cell_metadata(mo, json):
    _meta = {'model_name': 'quantum_cryptography_market_impact', 'version': '3.0.0', 'domain': 'cybersecurity', 'stocks': ['quantum_capability', 'pqc_adoption', 'hndl_stockpile', 'digital_trust', 'quantum_investment', 'crypto_agility_level', 'regulatory_mandate_strength'], 'flows': ['capability_growth', 'migration_rate', 'agility_growth_rate', 'mandate_growth_rate', 'data_capture_rate', 'hndl_decay', 'trust_erosion', 'trust_restoration', 'investment_inflow', 'investment_depreciation'], 'parameters': {'breach_sensitivity': 0.25, 'rd_efficiency': 0.003, 'base_investment': 3.0, 'inv_sensitivity': 1.2, 'inv_depreciation_rate': 0.04, 'migration_speed': 0.08, 'migration_cost_factor': 3.0, 'passive_capture_rate': 0.4, 'data_per_breach': 1.5, 'data_obsolescence_rate': 0.02, 'trust_damage_per_breach': 3.0, 'trust_recovery_speed': 8.0, 'agility_investment_fraction': 0.003, 'mandate_growth_cap': 0.045}, 'time_settings': {'initial_time': 0, 'final_time': 35, 'time_step': 1}, 'generated_at': '2026-05-05 13:29', 'papers_count': 3, 'feedback_loops_count': 3}
    mo.accordion({
        "Model Metadata (JSON)": mo.md(
            "```json\n" + json.dumps(_meta, indent=2) + "\n```"
        )
    })
    return



if __name__ == '__main__':
    app.run()