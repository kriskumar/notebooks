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
app = marimo.App(width="medium", app_title="drought_millet_diffusion")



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
    BassAdoption ABM — Chapter 11 of The Model Thinker.

    Agents start as "potential adopters".  Each step:
    - Innovators: adopt spontaneously with probability p.
    - Imitators: adopt with probability q * (current adoption rate).

    Once adopted, agents stay adopted (absorbing state).

    Canonical result: produces the classic S-curve of cumulative adoption.
    Canonical metrics: adopters count, adoption_rate (cumulative S-curve).
    """


    POTENTIAL = 0
    ADOPTER = 1


    class BassAgent(mesa.Agent):
        def __init__(self, model: "BassAdoptionModel", state: int = POTENTIAL):
            super().__init__(model)
            self.state = state

        def step(self):
            if self.state == ADOPTER:
                return
            adoption_rate = self.model.current_adoption_rate
            prob = self.model.p + self.model.q * adoption_rate
            if self.model.rng.random() < prob:
                self.state = ADOPTER


    class BassAdoptionModel(BaseStepModel):
        def __init__(
            self,
            n_agents: int = 1000,
            p: float = 0.03,
            q: float = 0.38,
            seed: int | None = 42,
        ):
            super().__init__(seed=seed)
            self.p = p
            self.q = q
            self.current_adoption_rate = 0.0

            for _ in range(n_agents):
                BassAgent(self, POTENTIAL)

        def run_simulation(self, steps: int = 50) -> dict:
            n = self.num_agents
            adopters_ts = [0]
            rate_ts = [0.0]

            for _ in range(steps):
                self.current_adoption_rate = sum(
                    1 for a in self.agents if a.state == ADOPTER
                ) / n
                self.agents.do("step")
                n_adopted = sum(1 for a in self.agents if a.state == ADOPTER)
                adopters_ts.append(n_adopted)
                rate_ts.append(n_adopted / n)

            # Peak new-adoption step
            new_per_step = [adopters_ts[t] - adopters_ts[t - 1] for t in range(1, len(adopters_ts))]
            peak_step = int(new_per_step.index(max(new_per_step))) + 1 if new_per_step else 0

            return {
                "time_series": {
                    "adopters": adopters_ts,
                    "adoption_rate": rate_ts,
                },
                "final_state": {
                    "adopters": adopters_ts[-1],
                    "adoption_rate": rate_ts[-1],
                },
                "summary": {
                    "peak_adoption_step": peak_step,
                    "saturation_rate": rate_ts[-1],
                    "total_adopters": adopters_ts[-1],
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
             'topology': 'Mixing is global, not networked: every potential adopter sees the '
                         'same cumulative adoption rate, which is what drives the imitation '
                         'term.',
             'schedule': 'Each step the current adoption rate is measured once, then every '
                         'potential adopter draws against it — so all adoptions within a step '
                         'respond to the same population state.',
             'states': [{'key': 'potential',
                         'label': 'Potential adopter',
                         'desc': 'Has not adopted. Each step it adopts spontaneously with '
                                 'probability p, plus q times the share who already have.'},
                        {'key': 'adopter',
                         'label': 'Adopter',
                         'desc': 'Has adopted. Absorbing — adoption is never reversed, which '
                                 'is why the curve saturates rather than cycling.'}],
             'transitions': [{'from': 'potential',
                              'to': 'adopter',
                              'rate': 'p',
                              'label': 'innovation (external influence)',
                              'equation': 'adopt with probability p, independent of everyone '
                                          'else'},
                             {'from': 'potential',
                              'to': 'adopter',
                              'rate': 'q',
                              'label': 'imitation (internal influence)',
                              'equation': 'adopt with probability q * adoption_rate; the two '
                                          'channels combine as P = p + q * adoption_rate per '
                                          'step'}],
             'param_labels': {'n_agents': 'population size',
                              'p': 'p — coefficient of innovation (spontaneous adoption)',
                              'q': 'q — coefficient of imitation (word-of-mouth)',
                              'steps': 'steps to simulate'},
             'metric_labels': {'adopters': 'cumulative adopters',
                               'adoption_rate': 'cumulative adoption rate',
                               'peak_adoption_step': 'step of peak new adoptions',
                               'saturation_rate': 'final adoption rate',
                               'total_adopters': 'total adopters'},
             'note': 'q/p is the shape control: p alone gives exponential decay to saturation, '
                     'while a large q/p ratio produces the slow start, steep middle and long '
                     'tail of the classic S-curve. Peak new adoptions land near t = ln(q/p) / '
                     '(p+q).'}
    return (BaseStepModel, POTENTIAL, ADOPTER, BassAgent, BassAdoptionModel)



@app.cell
def __(mo):
    n_agents_sl = mo.ui.slider(1, 3600, value=1200, step=1, label='cultivator households')
    p_sl = mo.ui.slider(0.0, 1.0, value=0.02, step=0.01, label='p — independent switching (own drought experience)')
    q_sl = mo.ui.slider(0.0, 1.0, value=0.45, step=0.01, label='q — imitation from neighbouring cultivators')
    steps_sl = mo.ui.slider(10, 240, value=80, step=10, label='steps (growing seasons)')
    mo.vstack([n_agents_sl, p_sl, q_sl, steps_sl])
    return (n_agents_sl, p_sl, q_sl, steps_sl,)



@app.cell
def __(BassAdoptionModel, steps_sl, n_agents_sl, p_sl, q_sl):
    model = BassAdoptionModel(n_agents=n_agents_sl.value, p=p_sl.value, q=q_sl.value, seed=42)
    out = model.run_simulation(steps=steps_sl.value)
    return model, out



@app.cell
def __(go, mo, out):
    _LABELS = {'adopters': 'households cultivating millet', 'adoption_rate': 'share cultivating millet', 'peak_adoption_step': 'season of peak switching', 'saturation_rate': 'final share cultivating millet', 'total_adopters': 'total households switched'}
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
**Model type:** ABM — Bass diffusion (The Model Thinker, ch. 11)
**Structural question:** Historical crop adaptation spreads through two distinct
channels — a household's own drought experience, and copying neighbours who
already switched. Which channel sets the shape and the speed of the transition?

**Original question:**
> What is the cultivation and diffusion history of drought-resistant millets
> (particularly broomtail/proso millet) and how does it relate to historical
> climate adaptation strategies?

## Core mechanism

Each season a household still growing the established staple switches with
probability `p + q * (share already switched)`. The `p` term is independent —
the household's own failed harvest. The `q` term is social — it scales with how
many neighbours have already made the switch. Adoption is absorbing: nobody
switches back, which is why the curve saturates instead of cycling.

## Reading the trajectory

`q/p ≈ 22` here, and that ratio is the whole story. A high ratio produces the
classic S-curve: years of near-nothing, then a steep transition, then a long
tail — which is exactly the pattern the archaeological record shows for millet,
and exactly why an adaptation looks like it "suddenly" appeared.

Peak switching lands near `ln(q/p) / (p+q)`. Push `p` up — a harsher, more
widely-experienced drought — and the slow phase collapses: adoption goes broad
and shallow instead of late and steep. Push `q` down — fragmented communities,
weak agricultural extension — and the transition stalls part-way regardless of
how bad conditions get. The social channel, not the climate signal, governs
whether diffusion completes.""")
    _diagram = mo.vstack([mo.md('## Model structure'), mo.mermaid('graph LR\n    classDef st fill:#4a90d9,stroke:#2c5f8a,color:white,stroke-width:3px\n    potential["growing the established staple"]:::st\n    adopter["cultivating drought-resistant millet"]:::st\n    potential -->|"innovation (external influence) (p)"| adopter\n    potential -->|"imitation (internal influence) (q)"| adopter'), mo.md('*Boxes: agent states · Arrows: per-step transition rules*')])
    _structure = mo.vstack([_diagram, mo.md('### What this model is doing\n\nDiffusion of drought-resistant millet cultivation through a farming population under climate stress.\n\n**Topology.** Mixing is global, not networked: every potential adopter sees the same cumulative adoption rate, which is what drives the imitation term.\n\n**Update schedule.** Each step the current adoption rate is measured once, then every potential adopter draws against it — so all adoptions within a step respond to the same population state.\n\n**Agent states.**\n- **growing the established staple** — Has not adopted. Each step it adopts spontaneously with probability p, plus q times the share who already have.\n- **cultivating drought-resistant millet** — Has adopted. Absorbing — adoption is never reversed, which is why the curve saturates rather than cycling.\n\n_q/p is the shape control: p alone gives exponential decay to saturation, while a large q/p ratio produces the slow start, steep middle and long tail of the classic S-curve. Peak new adoptions land near t = ln(q/p) / (p+q)._'), mo.md('### Transition rules & equations\n\n- **growing the established staple → cultivating drought-resistant millet** (innovation (external influence)):  \n  `adopt with probability p, independent of everyone else`  \n  where `p` = p — independent switching (own drought experience)\n\n- **growing the established staple → cultivating drought-resistant millet** (imitation (internal influence)):  \n  `adopt with probability q * adoption_rate; the two channels combine as P = p + q * adoption_rate per step`  \n  where `q` = q — imitation from neighbouring cultivators\n')])
    mo.ui.tabs({"Simulation": _sim, "Analysis": _analysis, "Model Structure": _structure})
    return



if __name__ == '__main__':
    app.run()
