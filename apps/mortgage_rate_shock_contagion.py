# /// script
# requires-python = ">=3.12"
# dependencies = [
#     "marimo",
#     "mesa==3.5.1",
#     "networkx",
#     "plotly>=5.18.0",
#     "pandas>=2.0.0",
#     "numpy>=1.24.0",
# ]
# ///


import marimo

__generated_with = "0.10.0"
app = marimo.App(width="medium", app_title="mortgage_rate_shock_contagion")



@app.cell
def __():
    import marimo as mo
    import numpy as np
    import plotly.graph_objects as go
    return go, mo, np



@app.cell
def __():
    import sys, types
    try:
        import sqlite3  # present locally; often absent in Pyodide
    except ModuleNotFoundError:
        sys.modules["sqlite3"] = types.ModuleType("sqlite3")
    import mesa
    from abc import abstractmethod

    """
    BaseStepModel — abstract base class for step-based (non-RL) ABM models.

    All new Model Thinker model types inherit from this class and implement
    run_simulation(steps) returning a standard output dict.
    """



    class BaseStepModel(mesa.Model):
        """
        Base for step-driven ABM models that are observed, not policy-trained.

        Subclasses must implement:
            run_simulation(steps: int) -> dict

        The returned dict must contain at minimum:
            {
                "time_series": { metric_name: [v0, v1, ..., vT] },
                "final_state": { metric_name: value },
                "summary":    { key_stat: value },
            }
        """

        def __init__(self, seed: int | None = None, **kwargs):
            super().__init__(rng=seed, **kwargs)

        @property
        def num_agents(self) -> int:
            """Mesa 3.x compatibility: number of active agents."""
            return len(self.agents)

        @abstractmethod
        def run_simulation(self, steps: int) -> dict:
            """Run for `steps` ticks and return standard output dict."""

    """
    NetworkContagion (SIR ABM) — Chapter 11 of The Model Thinker.

    Agents sit on a Barabási–Albert scale-free network.  Each step:
    - Each infected agent infects each susceptible neighbour with prob beta.
    - Each infected agent recovers with prob gamma.

    Canonical metrics: S, I, R counts; peak_infected; total_recovered.
    """

    import networkx as nx

    _STATE_S = "S"
    _STATE_I = "I"
    _STATE_R = "R"


    class ContagionAgent(mesa.Agent):
        def __init__(self, model: "NetworkContagionModel", state: str):
            super().__init__(model)
            self.state = state
            self.next_state = state

        def step(self):
            if self.state == _STATE_I:
                # Try to infect neighbours (use pos = node_id in NetworkGrid)
                for neighbour in self.model.grid.get_neighbors(self.pos, include_center=False):
                    if neighbour.state == _STATE_S:
                        if self.model.rng.random() < self.model.beta:
                            neighbour.next_state = _STATE_I
                # Recover
                if self.model.rng.random() < self.model.gamma:
                    self.next_state = _STATE_R

        def advance(self):
            self.state = self.next_state


    class NetworkContagionModel(BaseStepModel):
        def __init__(
            self,
            n_agents: int = 200,
            avg_degree: int = 4,
            beta: float = 0.3,
            gamma: float = 0.05,
            initial_infected: int = 5,
            seed: int | None = 42,
        ):
            super().__init__(seed=seed)
            self.beta = beta
            self.gamma = gamma

            # Build Barabási–Albert network
            m = max(1, avg_degree // 2)
            G = nx.barabasi_albert_graph(n=n_agents, m=m, seed=int(seed or 42))
            self.grid = mesa.space.NetworkGrid(G)

            infected_nodes = self.rng.choice(n_agents, size=initial_infected, replace=False).tolist()

            for node in G.nodes():
                state = _STATE_I if node in infected_nodes else _STATE_S
                agent = ContagionAgent(self, state)
                self.grid.place_agent(agent, node)

        @classmethod
        def model_structure(cls) -> dict:
            """Intrinsic, scenario-agnostic structure of the SIR cascade.

            The generic WASM generator reads this to draw a state-transition diagram,
            render the transition equations, and write the "what it's doing" narrative.
            State *naming* is per-scenario and supplied via the deploy config's
            ``labels`` block; this provides only the structure and neutral defaults.
            """
            return {
                "kind": "state_machine",
                "topology": (
                    "Barabási–Albert scale-free network (preferential attachment): a few "
                    "hub agents have many neighbours, most have few — so a shock that reaches "
                    "a hub propagates far faster than one that reaches the periphery."
                ),
                "schedule": (
                    "Synchronous two-phase update each step: every agent first computes its "
                    "next state from current neighbour states, then all agents advance together, "
                    "so there is no within-step ordering bias."
                ),
                "states": [
                    {"key": "S", "label": "Susceptible",
                     "desc": "Exposed to neighbours but not yet stressed/infected."},
                    {"key": "I", "label": "Infected",
                     "desc": "Actively transmitting stress to susceptible neighbours."},
                    {"key": "R", "label": "Recovered",
                     "desc": "Cured/absorbed — no longer transmits."},
                ],
                "transitions": [
                    {"from": "S", "to": "I", "rate": "beta", "label": "transmission",
                     "equation": "P(S→I) = 1 - (1 - beta) ** (number of infected neighbours), per step"},
                    {"from": "I", "to": "R", "rate": "gamma", "label": "recovery",
                     "equation": "P(I→R) = gamma, per step"},
                ],
                "param_labels": {
                    "n_agents": "number of agents (network nodes)",
                    "avg_degree": "average links per node",
                    "beta": "transmission probability β (per infected contact)",
                    "gamma": "recovery probability γ (per step)",
                    "initial_infected": "initially infected seeds",
                },
                "metric_labels": {
                    "susceptible": "susceptible",
                    "infected": "infected",
                    "recovered": "recovered",
                    "peak_infected": "peak infected",
                    "total_recovered": "total recovered",
                    "attack_rate": "attack rate (share ever infected)",
                },
                "note": "beta / gamma is the basic reproduction number R₀ of the cascade.",
            }

        def _counts(self):
            s = i = r = 0
            for a in self.agents:
                if a.state == _STATE_S:
                    s += 1
                elif a.state == _STATE_I:
                    i += 1
                else:
                    r += 1
            return s, i, r

        def run_simulation(self, steps: int = 100) -> dict:
            s0, i0, r0 = self._counts()
            s_ts, i_ts, r_ts = [s0], [i0], [r0]
            peak_infected = i0

            for _ in range(steps):
                # Two-phase: step then advance
                for a in self.agents:
                    a.step()
                for a in self.agents:
                    a.advance()
                s, i, r = self._counts()
                s_ts.append(s)
                i_ts.append(i)
                r_ts.append(r)
                if i > peak_infected:
                    peak_infected = i

            return {
                "time_series": {
                    "susceptible": s_ts,
                    "infected": i_ts,
                    "recovered": r_ts,
                },
                "final_state": {
                    "susceptible": s_ts[-1],
                    "infected": i_ts[-1],
                    "recovered": r_ts[-1],
                },
                "summary": {
                    "peak_infected": peak_infected,
                    "total_recovered": r_ts[-1],
                    "attack_rate": r_ts[-1] / self.num_agents,
                },
            }
    return (BaseStepModel, _STATE_S, _STATE_I, _STATE_R, ContagionAgent, NetworkContagionModel)



@app.cell
def __(mo):
    n_agents_sl = mo.ui.slider(1, 2400, value=800, step=1, label='households')
    avg_degree_sl = mo.ui.slider(1, 24, value=8, step=1, label='average financial links per household')
    beta_sl = mo.ui.slider(0.0, 1.0, value=0.18, step=0.01, label='variable-rate prevalence (stress transmission)')
    gamma_sl = mo.ui.slider(0.0, 1.0, value=0.06, step=0.01, label='cure rate (refi / forbearance)')
    initial_infected_sl = mo.ui.slider(1, 24, value=8, step=1, label='initially stressed households')
    steps_sl = mo.ui.slider(10, 360, value=120, step=10, label='steps (months into the rate cycle)')
    mo.vstack([n_agents_sl, avg_degree_sl, beta_sl, gamma_sl, initial_infected_sl, steps_sl])
    return (n_agents_sl, avg_degree_sl, beta_sl, gamma_sl, initial_infected_sl, steps_sl,)



@app.cell
def __(NetworkContagionModel, steps_sl, n_agents_sl, avg_degree_sl, beta_sl, gamma_sl, initial_infected_sl):
    model = NetworkContagionModel(n_agents=n_agents_sl.value, avg_degree=avg_degree_sl.value, beta=beta_sl.value, gamma=gamma_sl.value, initial_infected=initial_infected_sl.value, seed=42)
    out = model.run_simulation(steps=steps_sl.value)
    return model, out



@app.cell
def __(go, mo, out):
    _LABELS = {'susceptible': 'current (no stress)', 'infected': 'in payment stress / default', 'recovered': 'cured', 'peak_infected': 'peak households in stress', 'total_recovered': 'total households cured', 'attack_rate': 'share of households ever stressed'}
    ts = out.get("time_series", {})
    _figs = []
    for _name, _series in ts.items():
        _title = _LABELS.get(_name, _name)
        _fig = go.Figure()
        if isinstance(_series, dict):
            for _lbl, _sub in _series.items():
                _fig.add_scatter(y=_sub, mode="lines", name=_LABELS.get(str(_lbl), str(_lbl)))
        elif _series and isinstance(_series[0], (list, tuple)):
            for _j in range(len(_series[0])):
                _fig.add_scatter(y=[_r[_j] for _r in _series], mode="lines",
                                 name=f"{_title}[{_j}]")
        else:
            _fig.add_scatter(y=_series, mode="lines", name=_title)
        _fig.update_layout(title=_title, xaxis_title="step",
                           margin=dict(l=40, r=20, t=40, b=40), height=320)
        _figs.append(mo.ui.plotly(_fig))

    _summary = out.get("summary", {})
    _srows = "\n".join(f"| {_LABELS.get(_k, _k)} | {_v} |" for _k, _v in _summary.items())
    _summary_md = mo.md(f"### Summary\n\n| metric | value |\n|---|---|\n{_srows}") \
        if _summary else mo.md("_no summary in result_")

    # Flat scalar series become one table, so the run is readable as numbers and
    # not only as a line. The SD notebooks have this; the ABM ones did not.
    _flat = {_k: _v for _k, _v in ts.items()
             if isinstance(_v, list) and (not _v or not isinstance(_v[0], (list, tuple, dict)))}
    _n = max((len(_v) for _v in _flat.values()), default=0)
    _table_rows = [
        dict({"step": _i},
             **{_LABELS.get(_k, _k): (_v[_i] if _i < len(_v) else None)
                for _k, _v in _flat.items()})
        for _i in range(_n)
    ]
    _sim = mo.vstack(_figs + [_summary_md, mo.ui.table(_table_rows)]) if _figs \
        else mo.md("_no time_series in result_")
    _analysis = mo.md("""# Origin

**Channel:** Odd Lots / 🏘real-estate
**Model type:** ABM — SIR contagion on a scale-free network (The Model Thinker, ch. 19)
**Structural question:** A fixed-rate system does not remove rate risk, it changes
the *transmission rate* of payment stress between linked households. Does that
alter the peak, the total, or only the timing of a housing stress episode?

**Original question:**
> How do fixed-rate mortgage systems compare to variable-rate systems in terms of
> housing market stability during interest rate cycles?

## Core mechanism

Households sit on a Barabási–Albert scale-free network — a few hubs with many
links, most with few. A stressed household transmits to each current neighbour
with probability `beta` per step; a stressed household cures with probability
`gamma`. `beta` is the regime variable: under variable rates, a rate rise hits
every linked household at once, so effective transmission is high. Under fixed
rates it only reaches households at reset or refinancing, so `beta` is low.

## Reading the trajectory

`beta/gamma` is the reproduction number of the cascade — 3.0 at these settings.
Read three things, in order:

1. **Does it clear R₀ = 1?** Below it there is no cascade at all, only the seeds
   burning out. Fixed-rate systems work by pushing `beta` under this line, not by
   making anyone individually safer.
2. **Peak vs total.** Halving `beta` cuts the *peak* far more than the *attack
   rate*. A fixed-rate regime that still clears R₀ = 1 mostly buys a flatter,
   longer episode — the same households end up stressed, spread over more months.
   That extra time is what makes forbearance policy feasible, and it is the real
   argument for the regime.
3. **`gamma` is policy.** Refi access and forbearance raise the cure rate and are
   the fastest way under R₀ = 1 when `beta` is already fixed by the mortgage
   regime you have.

The hub structure is why: raising `avg_degree` toward a well-mixed population
removes the shelter that sparsely-linked households get, and the attack rate
jumps for an unchanged `beta`.""")
    _diagram = mo.vstack([mo.md('## Model structure'), mo.mermaid('graph LR\n    classDef st fill:#4a90d9,stroke:#2c5f8a,color:white,stroke-width:3px\n    S["current (no stress)"]:::st\n    I["in payment stress / default"]:::st\n    R["cured"]:::st\n    S -->|"transmission (beta)"| I\n    I -->|"recovery (gamma)"| R'), mo.md('*Boxes: agent states · Arrows: per-step transition rules*')])
    _structure = mo.vstack([_diagram, mo.md('### What this model is doing\n\nDefault-cascade contagion across mortgage-holding households under a rate shock, comparing fixed- and variable-rate regimes.\n\n**Topology.** Barabási–Albert scale-free network (preferential attachment): a few hub agents have many neighbours, most have few — so a shock that reaches a hub propagates far faster than one that reaches the periphery.\n\n**Update schedule.** Synchronous two-phase update each step: every agent first computes its next state from current neighbour states, then all agents advance together, so there is no within-step ordering bias.\n\n**Agent states.**\n- **current (no stress)** — Exposed to neighbours but not yet stressed/infected.\n- **in payment stress / default** — Actively transmitting stress to susceptible neighbours.\n- **cured** — Cured/absorbed — no longer transmits.\n\n_beta / gamma is the basic reproduction number R₀ of the cascade._'), mo.md('### Transition rules & equations\n\n- **current (no stress) → in payment stress / default** (transmission):  \n  `P(S→I) = 1 - (1 - beta) ** (number of infected neighbours), per step`  \n  where `beta` = variable-rate prevalence (stress transmission)\n\n- **in payment stress / default → cured** (recovery):  \n  `P(I→R) = gamma, per step`  \n  where `gamma` = cure rate (refi / forbearance)\n')])
    mo.ui.tabs({"Simulation": _sim, "Analysis": _analysis, "Model Structure": _structure})
    return



if __name__ == '__main__':
    app.run()
