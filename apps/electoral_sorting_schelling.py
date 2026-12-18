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
app = marimo.App(width="medium", app_title="electoral_sorting_schelling")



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
    SchellingSegregation ABM — Chapter 15/19 of The Model Thinker.

    Agents of two types occupy a grid. An agent is "happy" if at least
    `similarity_threshold` fraction of its occupied neighbours share its type.
    Unhappy agents relocate to a random empty cell each step.

    Canonical metric: segregation_index (mean fraction of same-type neighbours).
    """



    class SchellingAgent(mesa.Agent):
        def __init__(self, model: "SchellingSegregationModel", agent_type: int):
            super().__init__(model)
            self.type = agent_type
            self.happy = False

        def step(self):
            neighbours = self.model.grid.get_neighbors(
                self.pos, moore=True, include_center=False
            )
            occupied = [n for n in neighbours if hasattr(n, "type")]
            if not occupied:
                self.happy = True
                return
            same = sum(1 for n in occupied if n.type == self.type)
            self.happy = same / len(occupied) >= self.model.similarity_threshold
            if not self.happy:
                empties = list(self.model.grid.empties)
                if empties:
                    idx = self.model.rng.integers(0, len(empties))
                    self.model.grid.move_agent(self, empties[idx])


    class SchellingSegregationModel(BaseStepModel):
        def __init__(
            self,
            width: int = 20,
            height: int = 20,
            density: float = 0.8,
            minority_pct: float = 0.4,
            similarity_threshold: float = 0.3,
            seed: int | None = 42,
        ):
            super().__init__(seed=seed)
            self.width = width
            self.height = height
            self.density = density
            self.minority_pct = minority_pct
            self.similarity_threshold = similarity_threshold

            self.grid = mesa.space.SingleGrid(width, height, torus=True)

            n_cells = width * height
            n_agents = int(n_cells * density)
            n_minority = int(n_agents * minority_pct)

            all_cells = [(x, y) for x in range(width) for y in range(height)]
            chosen_idx = self.rng.choice(len(all_cells), size=n_agents, replace=False)

            for i, idx in enumerate(chosen_idx):
                agent_type = 0 if i < (n_agents - n_minority) else 1
                agent = SchellingAgent(self, agent_type)
                self.grid.place_agent(agent, all_cells[idx])

        # ------------------------------------------------------------------
        def _segregation_index(self) -> float:
            fracs = []
            for agent in self.agents:
                neighbours = self.grid.get_neighbors(
                    agent.pos, moore=True, include_center=False
                )
                occupied = [n for n in neighbours if hasattr(n, "type")]
                if occupied:
                    same = sum(1 for n in occupied if n.type == agent.type)
                    fracs.append(same / len(occupied))
            return sum(fracs) / len(fracs) if fracs else 0.0

        def run_simulation(self, steps: int = 100) -> dict:
            seg_ts = [self._segregation_index()]
            happy_ts = [sum(1 for a in self.agents if a.happy) / max(self.num_agents, 1)]

            for _ in range(steps):
                self.agents.shuffle_do("step")
                seg_ts.append(self._segregation_index())
                happy_ts.append(
                    sum(1 for a in self.agents if a.happy) / max(self.num_agents, 1)
                )

            return {
                "time_series": {
                    "segregation_index": seg_ts,
                    "happy_fraction": happy_ts,
                },
                "final_state": {
                    "segregation_index": seg_ts[-1],
                    "happy_fraction": happy_ts[-1],
                },
                "summary": {
                    "mean_segregation_index": sum(seg_ts) / len(seg_ts),
                    "final_segregation_index": seg_ts[-1],
                    "final_happy_fraction": happy_ts[-1],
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
             'topology': 'Toroidal Moore-neighbourhood grid (width x height, wrapping at the '
                         'edges) occupied to `density`; the remaining cells stay empty and are '
                         'the only places a discontent agent can move to. Two agent types '
                         'split by `minority_pct`.',
             'schedule': 'Random sequential activation each step (agents.shuffle_do). An agent '
                         'evaluates its current neighbourhood and, if discontent, relocates '
                         'immediately — so a move is visible to every agent activated after it '
                         'within the same step.',
             'states': [{'key': 'content',
                         'label': 'Content',
                         'desc': 'At least `similarity_threshold` of its occupied neighbours '
                                 'share its type, so it stays put. An agent with no occupied '
                                 'neighbours counts as content.'},
                        {'key': 'discontent',
                         'label': 'Discontent',
                         'desc': 'Fewer same-type neighbours than its threshold; it relocates '
                                 'to a randomly chosen empty cell this step.'}],
             'transitions': [{'from': 'content',
                              'to': 'discontent',
                              'rate': 'similarity_threshold',
                              'label': 'neighbourhood turns over',
                              'equation': 'same_neighbours / occupied_neighbours < '
                                          'similarity_threshold'},
                             {'from': 'discontent',
                              'to': 'content',
                              'label': 'relocate',
                              'equation': 'move to a uniformly random empty cell; re-evaluated '
                                          'next step'}],
             'param_labels': {'width': 'grid width (cells)',
                              'height': 'grid height (cells)',
                              'density': 'share of cells occupied',
                              'minority_pct': 'minority share of agents',
                              'similarity_threshold': 'tolerance: same-type neighbours '
                                                      'required to stay',
                              'steps': 'steps to simulate'},
             'metric_labels': {'segregation_index': 'segregation index (mean same-type '
                                                    'neighbour share)',
                               'happy_fraction': 'content fraction',
                               'mean_segregation_index': 'mean segregation index over the run',
                               'final_segregation_index': 'final segregation index',
                               'final_happy_fraction': 'final content fraction'},
             'note': 'The point of the model: segregation index settles far above the '
                     'similarity_threshold that produced it. Mild individual preferences '
                     'aggregate into sorting nobody chose.'}
    return (BaseStepModel, SchellingAgent, SchellingSegregationModel)



@app.cell
def __(mo):
    width_sl = mo.ui.slider(1, 120, value=40, step=1, label='grid width (precincts)')
    height_sl = mo.ui.slider(1, 120, value=40, step=1, label='grid height (precincts)')
    density_sl = mo.ui.slider(0.0, 1.0, value=0.9, step=0.01, label='share of precincts occupied')
    minority_pct_sl = mo.ui.slider(0.0, 1.0, value=0.45, step=0.01, label='minority-party share of households')
    similarity_threshold_sl = mo.ui.slider(0.0, 1.0, value=0.35, step=0.01, label='co-partisan neighbours needed to stay put')
    steps_sl = mo.ui.slider(10, 240, value=80, step=10, label='steps (migration periods)')
    mo.vstack([width_sl, height_sl, density_sl, minority_pct_sl, similarity_threshold_sl, steps_sl])
    return (width_sl, height_sl, density_sl, minority_pct_sl, similarity_threshold_sl, steps_sl,)



@app.cell
def __(SchellingSegregationModel, steps_sl, width_sl, height_sl, density_sl, minority_pct_sl, similarity_threshold_sl):
    model = SchellingSegregationModel(width=width_sl.value, height=height_sl.value, density=density_sl.value, minority_pct=minority_pct_sl.value, similarity_threshold=similarity_threshold_sl.value, seed=42)
    out = model.run_simulation(steps=steps_sl.value)
    return model, out



@app.cell
def __(go, mo, out):
    _LABELS = {'segregation_index': 'partisan sorting index (mean co-partisan neighbour share)', 'happy_fraction': 'share content with their precinct', 'mean_segregation_index': 'mean sorting index over the run', 'final_segregation_index': 'final sorting index', 'final_happy_fraction': 'final share content'}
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

**Channel:** Odd Lots / 🗳elections
**Model type:** ABM — Schelling segregation (The Model Thinker, ch. 15/19)
**Structural question:** Does a mild household-level preference for co-partisan
neighbours aggregate into the county-level partisan sorting that migration-based
electoral forecasts assume — and how fast?

**Original question:**
> How does the "Virginiafication vs. Floridification" demographic framework hold
> up quantitatively — do migration patterns in Texas, Georgia, and Ohio actually
> predict electoral shifts, and on what timeline?

## Core mechanism

Each household checks the share of its occupied neighbours that share its party.
Below `similarity_threshold` it is discontent and relocates to a random empty
precinct; at or above it, it stays. Movement is the only channel — nobody
changes party, and no external force pushes anyone anywhere.

## Reading the trajectory

The result that matters is the **gap between the threshold and the outcome**.
Set `similarity_threshold` to 0.35 — households are content in a precinct where
they are a 35% minority — and the sorting index still settles far above 0.35.
Sorting emerges that no household preferred.

That is the caution the migration framework needs: observed county-level sorting
is *not* evidence of strong partisan preference, because weak preference produces
it too. Watch how many steps it takes to plateau — that plateau is the timeline
the question asks about, and it is short. Then raise `density` toward 1.0: with
few empty precincts to move to, sorting stalls regardless of preference. Housing
supply, not preference, becomes the binding constraint.""")
    _diagram = mo.vstack([mo.md('## Model structure'), mo.mermaid('graph LR\n    classDef st fill:#4a90d9,stroke:#2c5f8a,color:white,stroke-width:3px\n    content["stays put"]:::st\n    discontent["relocates"]:::st\n    content -->|"neighbourhood turns over (similarity_threshold)"| discontent\n    discontent -->|"relocate"| content'), mo.md('*Boxes: agent states · Arrows: per-step transition rules*')])
    _structure = mo.vstack([_diagram, mo.md("### What this model is doing\n\nPartisan residential sorting: do household-level moving preferences aggregate into the county-level electoral shifts the 'Virginiafication vs Floridification' framework describes?\n\n**Topology.** Toroidal Moore-neighbourhood grid (width x height, wrapping at the edges) occupied to `density`; the remaining cells stay empty and are the only places a discontent agent can move to. Two agent types split by `minority_pct`.\n\n**Update schedule.** Random sequential activation each step (agents.shuffle_do). An agent evaluates its current neighbourhood and, if discontent, relocates immediately — so a move is visible to every agent activated after it within the same step.\n\n**Agent states.**\n- **stays put** — At least `similarity_threshold` of its occupied neighbours share its type, so it stays put. An agent with no occupied neighbours counts as content.\n- **relocates** — Fewer same-type neighbours than its threshold; it relocates to a randomly chosen empty cell this step.\n\n_The point of the model: segregation index settles far above the similarity_threshold that produced it. Mild individual preferences aggregate into sorting nobody chose._"), mo.md('### Transition rules & equations\n\n- **stays put → relocates** (neighbourhood turns over):  \n  `same_neighbours / occupied_neighbours < similarity_threshold`  \n  where `similarity_threshold` = co-partisan neighbours needed to stay put\n\n- **relocates → stays put** (relocate):  \n  `move to a uniformly random empty cell; re-evaluated next step`  \n')])
    mo.ui.tabs({"Simulation": _sim, "Analysis": _analysis, "Model Structure": _structure})
    return



if __name__ == '__main__':
    app.run()
