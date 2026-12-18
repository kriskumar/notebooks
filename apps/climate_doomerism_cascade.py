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
app = marimo.App(width="medium", app_title="climate_doomerism_cascade")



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
    GranovetterThreshold ABM — Chapter 19 of The Model Thinker.

    Each agent has a personal activation threshold.  An agent joins the
    "riot" (activates) when the current number of active agents meets or
    exceeds its threshold.  The threshold distribution drives whether a
    cascade occurs or fizzles.

    Canonical metric: active_fraction over time.
    """



    class ThresholdAgent(mesa.Agent):
        def __init__(self, model: "GranovetterThresholdModel", threshold: float):
            super().__init__(model)
            self.threshold = threshold
            self.active = False

        def step(self):
            if not self.active:
                frac = self.model.active_count / self.model.num_agents
                if frac >= self.threshold:
                    self.active = True


    class GranovetterThresholdModel(BaseStepModel):
        def __init__(
            self,
            n_agents: int = 100,
            threshold_dist: str = "uniform",   # "uniform" | "normal" | "constant"
            threshold_value: float = 0.5,      # used when dist="constant"
            threshold_mean: float = 0.5,       # used when dist="normal"
            threshold_std: float = 0.2,        # used when dist="normal"
            initial_active: int = 1,
            seed: int | None = 42,
        ):
            super().__init__(seed=seed)

            if threshold_dist == "uniform":
                thresholds = self.rng.uniform(0.0, 1.0, n_agents).tolist()
            elif threshold_dist == "normal":
                thresholds = self.rng.normal(threshold_mean, threshold_std, n_agents).clip(0, 1).tolist()
            else:  # constant
                thresholds = [float(threshold_value)] * n_agents

            for i, thr in enumerate(thresholds):
                agent = ThresholdAgent(self, thr)
                if i < initial_active:
                    agent.active = True

            self.active_count = initial_active

        def _update_count(self):
            self.active_count = sum(1 for a in self.agents if a.active)

        def run_simulation(self, steps: int = 50) -> dict:
            self._update_count()
            active_ts = [self.active_count / self.num_agents]

            for _ in range(steps):
                self.agents.do("step")
                self._update_count()
                active_ts.append(self.active_count / self.num_agents)

            return {
                "time_series": {
                    "active_fraction": active_ts,
                },
                "final_state": {
                    "active_fraction": active_ts[-1],
                    "active_count": self.active_count,
                },
                "summary": {
                    "equilibrium_fraction": active_ts[-1],
                    "max_active_fraction": max(active_ts),
                    "cascade_occurred": active_ts[-1] > 0.5,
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
            return {'kind': 'state_machine',
             'topology': 'No spatial structure — every agent observes the global active '
                         'fraction. Heterogeneity lives entirely in the threshold distribution '
                         '(`threshold_dist`: uniform, normal, or constant).',
             'schedule': 'Synchronous-in-effect sequential activation: all agents act against '
                         'the active count measured at the start of the step, then the count '
                         'is recomputed.',
             'states': [{'key': 'inactive',
                         'label': 'Inactive',
                         'desc': 'Has not joined; watching the active fraction against its own '
                                 'personal threshold.'},
                        {'key': 'active',
                         'label': 'Active',
                         'desc': 'Has joined. Absorbing — nobody ever leaves.'}],
             'transitions': [{'from': 'inactive',
                              'to': 'active',
                              'rate': 'threshold',
                              'label': 'threshold crossed',
                              'equation': 'active_count / n_agents >= agent.threshold'}],
             'param_labels': {'n_agents': 'population size',
                              'threshold_dist': 'threshold distribution (uniform | normal | '
                                                'constant)',
                              'threshold_value': 'threshold (constant distribution)',
                              'threshold_mean': 'mean threshold (normal distribution)',
                              'threshold_std': 'threshold dispersion (normal distribution)',
                              'initial_active': 'initially active seeds',
                              'steps': 'steps to simulate'},
             'metric_labels': {'active_fraction': 'active fraction',
                               'active_count': 'active count',
                               'equilibrium_fraction': 'equilibrium active fraction',
                               'max_active_fraction': 'peak active fraction',
                               'cascade_occurred': 'cascade occurred (>50% active)'},
             'note': 'Whether a cascade runs depends on the DISPERSION of thresholds, not '
                     'their mean: one missing threshold value breaks the chain and the cascade '
                     'stalls at that gap.'}
    return (BaseStepModel, ThresholdAgent, GranovetterThresholdModel)



@app.cell
def __(mo):
    n_agents_sl = mo.ui.slider(1, 1500, value=500, step=1, label='audience size')
    threshold_dist_sl = mo.ui.text(value="normal", label='threshold distribution (uniform | normal | constant)', disabled=True)
    threshold_mean_sl = mo.ui.slider(0.0, 1.0, value=0.2, step=0.01, label='mean threshold to adopt the doom frame')
    threshold_std_sl = mo.ui.slider(0.0, 1.0, value=0.25, step=0.01, label='dispersion of thresholds (audience heterogeneity)')
    initial_active_sl = mo.ui.slider(1, 30, value=10, step=1, label='initial doom-framing communicators')
    steps_sl = mo.ui.slider(10, 150, value=50, step=10, label='steps (news cycles)')
    mo.vstack([n_agents_sl, threshold_dist_sl, threshold_mean_sl, threshold_std_sl, initial_active_sl, steps_sl])
    return (n_agents_sl, threshold_dist_sl, threshold_mean_sl, threshold_std_sl, initial_active_sl, steps_sl,)



@app.cell
def __(GranovetterThresholdModel, steps_sl, n_agents_sl, threshold_dist_sl, threshold_mean_sl, threshold_std_sl, initial_active_sl):
    model = GranovetterThresholdModel(n_agents=n_agents_sl.value, threshold_dist=threshold_dist_sl.value, threshold_mean=threshold_mean_sl.value, threshold_std=threshold_std_sl.value, initial_active=initial_active_sl.value, seed=42)
    out = model.run_simulation(steps=steps_sl.value)
    return model, out



@app.cell
def __(go, mo, out):
    _LABELS = {'active_fraction': 'share holding the doom frame', 'active_count': 'active count', 'equilibrium_fraction': 'equilibrium share holding the doom frame', 'max_active_fraction': 'peak share holding the doom frame', 'cascade_occurred': 'cascade occurred (>50% adopted)'}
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

**Channel:** Odd Lots / 🌲climate
**Model type:** ABM — Granovetter threshold cascade (The Model Thinker, ch. 19)
**Structural question:** Framing choices are not read in isolation — each person's
willingness to adopt a collapse frame depends on how many others already have.
When does careful threshold communication tip into a doomerism cascade, and what
controls it?

**Original question:**
> What is the academic consensus on the probability distribution between
> "civilizational disruption" and "true uninhabitability" under various SSP
> pathways — and how do communicators navigate framing these thresholds without
> inducing either apathy or doomerism?

## Core mechanism

Every member of the audience carries a personal threshold: the share of others
already framing the situation as collapse that would make them adopt that frame
too. Each step, anyone whose threshold is met by the current active share
switches, and never switches back. The frame spreads by social proof, not by
evidence — the SSP pathway itself never enters the model.

## Reading the trajectory

The lever is `threshold_std`, **not** `threshold_mean`. Hold the mean at 0.2 and
shrink the dispersion toward 0.05: the cascade dies, because a homogeneous
audience has no low-threshold bridge to carry it. Widen it and the cascade runs
even though the average person is no more receptive than before.

This is the communicator's actual problem. Apathy and doomerism are the two
absorbing outcomes of the same distribution, and which one you get is set by the
shape of the audience rather than by the accuracy of the framing. `initial_active`
matters only near the tipping point — below it, seeding more communicators
changes nothing; above it, the cascade was going to run anyway.""")
    _diagram = mo.vstack([mo.md('## Model structure'), mo.mermaid('graph LR\n    classDef st fill:#4a90d9,stroke:#2c5f8a,color:white,stroke-width:3px\n    inactive["has not adopted the doom frame"]:::st\n    active["framing the threshold as collapse"]:::st\n    inactive -->|"threshold crossed (threshold)"| active'), mo.md('*Boxes: agent states · Arrows: per-step transition rules*')])
    _structure = mo.vstack([_diagram, mo.md("### What this model is doing\n\nAdoption of the 'civilizational collapse' frame as a threshold cascade through an audience with heterogeneous scepticism.\n\n**Topology.** No spatial structure — every agent observes the global active fraction. Heterogeneity lives entirely in the threshold distribution (`threshold_dist`: uniform, normal, or constant).\n\n**Update schedule.** Synchronous-in-effect sequential activation: all agents act against the active count measured at the start of the step, then the count is recomputed.\n\n**Agent states.**\n- **has not adopted the doom frame** — Has not joined; watching the active fraction against its own personal threshold.\n- **framing the threshold as collapse** — Has joined. Absorbing — nobody ever leaves.\n\n_Whether a cascade runs depends on the DISPERSION of thresholds, not their mean: one missing threshold value breaks the chain and the cascade stalls at that gap._"), mo.md('### Transition rules & equations\n\n- **has not adopted the doom frame → framing the threshold as collapse** (threshold crossed):  \n  `active_count / n_agents >= agent.threshold`  \n  where `threshold` = threshold\n')])
    mo.ui.tabs({"Simulation": _sim, "Analysis": _analysis, "Model Structure": _structure})
    return



if __name__ == '__main__':
    app.run()
