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
app = marimo.App(width="medium", app_title="search_query_fragmentation_bass")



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
    IncumbentDefection ABM — Bass defection from an incumbent, with a revenue floor.

    A Bass diffusion (The Model Thinker, ch. 11) read from the incumbent's side.
    Each agent owns a unit of volume and starts on the incumbent. Each step a
    non-defector leaves with probability `p + q * f`, where `f` is the current
    defector share — `p` is spontaneous (dissatisfaction, curiosity) and `q` is
    imitation (the alternatives' network effects).

    What plain Bass diffusion does not carry is the reason the question is asked:
    the incumbent's monetisation does not degrade linearly with lost volume. Below a
    viability floor of retained share, bid density evaporates and revenue falls
    faster than volume. `viability_threshold` is the defector share at which that
    happens; `ad_revenue` is the stylised consequence.

    The viability layer is strictly an observer — it reads the cascade and never
    feeds back into it, so the defection path is identical at any threshold.

    Canonical metrics: defector_share, incumbent_share, ad_revenue.
    """




    INCUMBENT = 0
    DEFECTOR = 1


    class DefectionAgent(mesa.Agent):
        def __init__(self, model: "IncumbentDefectionModel", state: int = INCUMBENT):
            super().__init__(model)
            self.state = state

        def step(self):
            if self.state == DEFECTOR:
                return
            prob = self.model.p + self.model.q * self.model.current_defector_share
            if self.model.rng.random() < prob:
                self.state = DEFECTOR


    class IncumbentDefectionModel(BaseStepModel):
        def __init__(
            self,
            n_agents: int = 2000,
            p: float = 0.008,
            q: float = 0.42,
            viability_threshold: float = 0.50,
            seed: int | None = 42,
        ):
            super().__init__(seed=seed)
            self.p = p
            self.q = q
            self.viability_threshold = viability_threshold
            self.current_defector_share = 0.0

            for _ in range(n_agents):
                DefectionAgent(self, INCUMBENT)

        def _ad_revenue(self, incumbent_share: float) -> float:
            """Stylised revenue: linear in retained share, cubic once below the floor.

            The cubic is a shape, not a calibration — it encodes "bid density falls
            with the square of retained volume once auctions thin out". Read the
            break step, not the revenue level.
            """
            floor = 1.0 - self.viability_threshold
            return incumbent_share if incumbent_share >= floor else incumbent_share ** 3

        def run_simulation(self, steps: int = 80) -> dict:
            n = self.num_agents

            defectors_ts = [0]
            defector_share_ts = [0.0]
            incumbent_share_ts = [1.0]
            revenue_ts = [self._ad_revenue(1.0)]

            for _ in range(steps):
                self.current_defector_share = defector_share_ts[-1]
                self.agents.do("step")

                defected = sum(1 for a in self.agents if a.state == DEFECTOR)
                share = defected / n
                defectors_ts.append(defected)
                defector_share_ts.append(share)
                incumbent_share_ts.append(1.0 - share)
                revenue_ts.append(self._ad_revenue(1.0 - share))

            new_per_step = [
                defector_share_ts[t] - defector_share_ts[t - 1]
                for t in range(1, len(defector_share_ts))
            ]
            peak_step = (new_per_step.index(max(new_per_step)) + 1) if new_per_step else 0

            break_step = next(
                (t for t, s in enumerate(defector_share_ts) if s >= self.viability_threshold),
                None,
            )

            return {
                "time_series": {
                    "defectors": defectors_ts,
                    "defector_share": defector_share_ts,
                    "incumbent_share": incumbent_share_ts,
                    "ad_revenue": revenue_ts,
                },
                "final_state": {
                    "defector_share": defector_share_ts[-1],
                    "incumbent_share": incumbent_share_ts[-1],
                    "ad_revenue": revenue_ts[-1],
                },
                "summary": {
                    "peak_defection_step": peak_step,
                    "ad_model_break_step": "never" if break_step is None else break_step,
                    "ad_model_survives": break_step is None,
                    "final_incumbent_share": incumbent_share_ts[-1],
                    "final_ad_revenue": revenue_ts[-1],
                },
            }

        @classmethod
        def model_structure(cls) -> dict:
            """Intrinsic, scenario-agnostic structure of this model.

            The WASM notebook generator reads this to draw the state-transition
            diagram, render the transition equations and write the "what it's
            doing" narrative in the Model Structure tab. State and parameter
            NAMING is per-scenario and comes from the deploy config's ``labels``
            block; this supplies the structure and neutral defaults only.
            """
            return {
                "kind": "state_machine",
                "topology": (
                    "Global mixing, no network: every agent still on the incumbent "
                    "observes the same defector share, which is what the imitation "
                    "term feeds on. Volume is homogeneous — one agent, one unit."
                ),
                "schedule": (
                    "The defector share is measured once at the start of each step "
                    "and every remaining incumbent user draws against that same "
                    "value, so no within-step ordering advantage exists. The "
                    "viability layer is evaluated after the step and never feeds "
                    "back — the defection path is identical at any threshold."
                ),
                "states": [
                    {"key": "incumbent", "label": "On the incumbent",
                     "desc": "Still sending its volume to the incumbent, and still "
                             "monetisable. Each step it defects with probability "
                             "p + q * (current defector share)."},
                    {"key": "defector", "label": "Defected to an alternative",
                     "desc": "Volume has moved to an alternative. Absorbing — nobody "
                             "returns, so this is the ceiling on fragmentation, not "
                             "a forecast of it."},
                ],
                "transitions": [
                    {"from": "incumbent", "to": "defector", "rate": "p",
                     "label": "spontaneous defection",
                     "equation": "leaves with probability p, independent of everyone else"},
                    {"from": "incumbent", "to": "defector", "rate": "q",
                     "label": "imitation (alternatives' network effect)",
                     "equation": "leaves with probability q * defector_share; the two "
                                 "channels combine as P = p + q * defector_share per step"},
                ],
                "param_labels": {
                    "n_agents": "volume owners (one unit of volume each)",
                    "p": "p — spontaneous defection rate",
                    "q": "q — imitation coefficient (alternatives' network effect)",
                    "viability_threshold": "defector share at which monetisation breaks",
                    "steps": "steps to simulate",
                },
                "metric_labels": {
                    "defectors": "defected volume owners",
                    "defector_share": "share of volume on alternatives",
                    "incumbent_share": "share of volume retained by the incumbent",
                    "ad_revenue": "incumbent revenue (normalised, baseline 1.0)",
                    "peak_defection_step": "step of peak defection",
                    "ad_model_break_step": "step monetisation breaks",
                    "ad_model_survives": "monetisation survives the run",
                    "final_incumbent_share": "final retained share",
                    "final_ad_revenue": "final incumbent revenue",
                },
                "note": (
                    "Two thresholds decide the answer and they are independent. q/p "
                    "sets WHEN volume fragments; viability_threshold sets whether "
                    "that fragmentation matters. Revenue falls faster than share "
                    "once retained volume drops below 1 - viability_threshold, so "
                    "the incumbent can lose the business well before it loses the "
                    "majority of queries."
                ),
            }
    return (BaseStepModel, INCUMBENT, DEFECTOR, DefectionAgent, IncumbentDefectionModel)



@app.cell
def __(mo):
    n_agents_sl = mo.ui.slider(1, 6000, value=2000, step=1, label='query-stream owners')
    p_sl = mo.ui.slider(0.0, 1.0, value=0.008, step=0.01, label='p — spontaneous defection (curiosity / dissatisfaction)')
    q_sl = mo.ui.slider(0.0, 1.0, value=0.42, step=0.01, label="q — imitation (alternatives' network effect)")
    viability_threshold_sl = mo.ui.slider(0.0, 1.0, value=0.5, step=0.01, label='ad-model viability threshold (defected share)')
    steps_sl = mo.ui.slider(10, 240, value=80, step=10, label='steps (quarters)')
    mo.vstack([n_agents_sl, p_sl, q_sl, viability_threshold_sl, steps_sl])
    return (n_agents_sl, p_sl, q_sl, viability_threshold_sl, steps_sl,)



@app.cell
def __(IncumbentDefectionModel, steps_sl, n_agents_sl, p_sl, q_sl, viability_threshold_sl):
    model = IncumbentDefectionModel(n_agents=n_agents_sl.value, p=p_sl.value, q=q_sl.value, viability_threshold=viability_threshold_sl.value, seed=42)
    out = model.run_simulation(steps=steps_sl.value)
    return model, out



@app.cell
def __(go, mo, out):
    _LABELS = {'defectors': 'defected query streams', 'defector_share': 'share of query volume on alternatives', 'incumbent_share': 'share of query volume retained by the incumbent', 'ad_revenue': 'incumbent ad revenue (normalised, baseline 1.0)', 'peak_defection_step': 'quarter of peak defection', 'ad_model_break_step': 'quarter the ad model breaks', 'ad_model_survives': 'ad model survives the run', 'final_incumbent_share': 'final incumbent query share', 'final_ad_revenue': 'final incumbent ad revenue'}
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

**Channel:** Odd Lots / 🤖ai
**Model type:** ABM — Bass defection with a monetisation floor
**Structural question:** How does query volume fragment across competing search
platforms when users defect from an incumbent ad-monetised model to alternative
engines, and at what threshold does the incumbent's ad revenue model break?

**Original question:**
> What is the realistic monetization path for Google's conversational search
> pivot, and does the ad model survive if query volume fragments to
> Kagi/SearXNG/ChatGPT?

## Core mechanism

Each query-stream owner starts on the incumbent. Each step it defects with
probability `p + q * f`, where `f` is the share of volume already on
alternatives. `p` is spontaneous — dissatisfaction, curiosity, a better answer
seen once. `q` is imitation, and it compounds: the more volume has already
moved, the faster the rest follows.

Defection is absorbing. Nobody comes back, so the trajectory is the **ceiling**
on fragmentation rather than a forecast of it — a deliberate choice, because the
question is whether the ad model survives the worst case, not what the base case
looks like.

The second layer is the one the plain diffusion curve misses. Ad revenue does
not degrade linearly with lost volume: below a floor of retained share, auction
bid density thins out and revenue per remaining query falls too.
`viability_threshold` is the defected share at which that starts, and
`ad_revenue` shows the consequence. This layer only observes — it never feeds
back into defection, so the cascade path is identical at any threshold.

## Reading the trajectory

**The two thresholds are independent, and that is the answer to the question.**
`q/p` (52 here — overwhelmingly social) sets *when* volume fragments.
`viability_threshold` sets *whether that fragmentation matters*.

Read three things:

1. **Peak defection quarter.** Near `ln(q/p) / (p+q)`. Before it, the incumbent's
   dashboards look fine — this is the phase where fragmentation is dismissed.
2. **Break quarter vs peak quarter.** At these settings they are the same
   quarter (11). The monetisation floor is breached at the exact moment
   defection is fastest — there is no interval in which the volume loss is
   visible but the revenue is still intact. Retained share is 48% at the break
   and normalised revenue is already 0.11.
3. **Revenue against share.** Revenue crosses below retained share the moment the
   floor is breached. The incumbent can lose the *business* well before it loses
   the *majority of queries* — which is the actual risk to the conversational
   pivot, and the reason "we still have most of search" is not a defence.

Push `viability_threshold` up toward 0.7 (a monetisation model resilient to
thinner auctions — subscriptions, commerce, first-party data) and the break
quarter moves out sharply on an unchanged defection path. That is the lever the
pivot is actually pulling, and this model separates it cleanly from the
fragmentation it cannot control.""")
    _diagram = mo.vstack([mo.md('## Model structure'), mo.mermaid('graph LR\n    classDef st fill:#4a90d9,stroke:#2c5f8a,color:white,stroke-width:3px\n    incumbent["queries Google"]:::st\n    defector["queries Kagi / SearXNG / ChatGPT"]:::st\n    incumbent -->|"spontaneous defection (p)"| defector\n    incumbent -->|"imitation (alternatives\' network effect) (q)"| defector'), mo.md('*Boxes: agent states · Arrows: per-step transition rules*')])
    _structure = mo.vstack([_diagram, mo.md("### What this model is doing\n\nQuery volume defecting from an ad-monetised incumbent to alternative engines, and the share at which the incumbent's ad model breaks.\n\n**Topology.** Global mixing, no network: every agent still on the incumbent observes the same defector share, which is what the imitation term feeds on. Volume is homogeneous — one agent, one unit.\n\n**Update schedule.** The defector share is measured once at the start of each step and every remaining incumbent user draws against that same value, so no within-step ordering advantage exists. The viability layer is evaluated after the step and never feeds back — the defection path is identical at any threshold.\n\n**Agent states.**\n- **queries Google** — Still sending its volume to the incumbent, and still monetisable. Each step it defects with probability p + q * (current defector share).\n- **queries Kagi / SearXNG / ChatGPT** — Volume has moved to an alternative. Absorbing — nobody returns, so this is the ceiling on fragmentation, not a forecast of it.\n\n_Two thresholds decide the answer and they are independent. q/p sets WHEN volume fragments; viability_threshold sets whether that fragmentation matters. Revenue falls faster than share once retained volume drops below 1 - viability_threshold, so the incumbent can lose the business well before it loses the majority of queries._"), mo.md("### Transition rules & equations\n\n- **queries Google → queries Kagi / SearXNG / ChatGPT** (spontaneous defection):  \n  `leaves with probability p, independent of everyone else`  \n  where `p` = p — spontaneous defection (curiosity / dissatisfaction)\n\n- **queries Google → queries Kagi / SearXNG / ChatGPT** (imitation (alternatives' network effect)):  \n  `leaves with probability q * defector_share; the two channels combine as P = p + q * defector_share per step`  \n  where `q` = q — imitation (alternatives' network effect)\n")])
    mo.ui.tabs({"Simulation": _sim, "Analysis": _analysis, "Model Structure": _structure})
    return



if __name__ == '__main__':
    app.run()
