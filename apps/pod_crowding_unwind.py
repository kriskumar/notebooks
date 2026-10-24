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
app = marimo.App(width="medium", app_title="pod_crowding_unwind")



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
    PodCrowding ABM — multistrategy pod deleveraging under rising funding costs.

    Pods (agents) run long/short books with a common crowded component. When the
    financing spread on gross rises, pods cut net long and — to keep hitting the
    platform's return target — scale up gross: more longs AND more shorts. A slice
    `crowded_share_pct` of every book sits in the same crowded-long basket L and
    crowded-short basket S. Pods run hard drawdown rules (cut gross 50% at the cut
    level, stopped out at cut + gap). De-grossing sells L and buys back S, which
    moves prices (sqrt-law impact, capped participation), which hits every other
    pod holding the same names -> cascade.

    Index flow is the change in aggregate NET exposure, so low-net books unwind
    with little index impact but a violent L-S (factor) move.

    Canonical metrics: long_short_spread_pct, pods_stopped_pct.
    """

    import numpy as _np

    _TD = 252
    _Q0 = 0.25  # impact is linear below 25% of ADV, sqrt above (no blow-up at zero)


    class PodAgent(mesa.Agent):
        """One pod: equity, drawdown rules, four legs (crowded L/S, idio L/S)."""

        def __init__(self, model: "PodCrowdingModel", cut_dd: float, stop_dd: float):
            super().__init__(model)
            self.cut_dd, self.stop_dd = cut_dd, stop_dd
            self.equity = self.peak = 1.0
            self.mult = 1.0
            self.stopped = False
            self.pos = model.weights.copy()  # CL, CS, IL, IS; shorts as positive size
            self.trade = _np.zeros(4)

        def step(self):
            m = self.model
            r = m.leg_returns  # signed P&L per unit of each leg
            pnl = float(self.pos @ r)
            pnl += self.mult * self.equity * (
                (1 - m.rho) * m.gross * m.alpha_d + m.sigma_idio * m.rng.standard_normal())
            pnl -= m.funding / _TD * (self.pos[0] + self.pos[2])
            self.equity = max(self.equity + pnl, 0.0)
            self.pos = self.pos * (1 + r * m.leg_sign)

            self.peak = max(self.peak, self.equity)
            dd = 1 - self.equity / self.peak
            self.stopped = self.stopped or dd > self.stop_dd
            self.mult = 0.0 if self.stopped else (0.5 if dd > self.cut_dd else 1.0)

            trade = self.equity * self.mult * m.weights - self.pos
            trade[:2] = _np.clip(trade[:2], -m.pod_trade_cap, m.pod_trade_cap)
            self.pos = self.pos + trade
            self.trade = trade


    class PodCrowdingModel(BaseStepModel):
        def __init__(
            self,
            funding_pct: float = 2.0,           # annual financing spread on long gross
            n_pods: int = 40,
            crowded_share_pct: float = 25.0,    # share of each book in the crowded baskets
            target_return_pct: float = 12.0,    # platform return target on capital
            alpha_pct: float = 3.0,             # annual alpha per unit of gross
            equity_premium_pct: float = 6.0,    # earned on net long
            net_free_pct: float = 30.0,         # net long when funding is free
            funding_neutral_pct: float = 4.0,   # funding at which pods go fully neutral
            gross_cap: float = 10.0,            # prime-broker gross limit (x equity)
            cut_dd_pct: float = 4.0,            # mean drawdown that halves gross
            stop_gap_pct: float = 3.0,          # stop-out = cut + gap
            sigma_mkt_bp: float = 90.0,         # daily index vol
            sigma_spread_bp: float = 15.0,      # daily idio vol of each crowded basket
            sigma_idio_bp: float = 20.0,        # daily pod-specific P&L vol
            impact_kappa_pct: float = 3.0,      # move from trading 1x ADV
            adv_long: float = 0.5,              # crowded-long ADV / total pod capital
            adv_short: float = 0.3,             # crowded-short ADV / total pod capital
            adv_index: float = 20.0,            # index ADV / total pod capital
            impact_decay_pct: float = 5.0,      # daily decay of impact (liquidity provision)
            max_participation_pct: float = 20.0,  # max share of crowded ADV traded per day
            shock_rate: float = 3.0,            # random squeezes per year
            shock_mean_pct: float = 1.0,        # mean random squeeze size
            shock_size_pct: float = 2.0,        # deterministic squeeze (S up, L down half)
            shock_day: int = 20,
            seed: int | None = 42,
        ):
            super().__init__(seed=seed)
            self.rng = _np.random.default_rng(seed)
            self.funding = funding_pct / 100
            self.rho = crowded_share_pct / 100
            self.alpha_d = alpha_pct / 100 / _TD
            self.mu = equity_premium_pct / 100
            self.sigma_mkt = sigma_mkt_bp / 1e4
            self.sigma_spread = sigma_spread_bp / 1e4
            self.sigma_idio = sigma_idio_bp / 1e4
            self.kappa = impact_kappa_pct / 100
            self.adv = _np.array([adv_long, adv_short, adv_index]) * n_pods
            self.phi = impact_decay_pct / 100
            self.shock_rate, self.shock_mean = shock_rate, shock_mean_pct / 100
            self.shock_size, self.shock_day = shock_size_pct / 100, shock_day

            # pod book choice: net falls with funding, gross solves the return target
            f = self.funding
            self.net = net_free_pct / 100 * max(0.0, 1 - f / (funding_neutral_pct / 100))
            denom = alpha_pct / 100 - f / 2
            g = gross_cap if denom <= 0 else (
                target_return_pct / 100 - self.net * self.mu + f * self.net / 2) / denom
            self.gross = float(_np.clip(g, self.net, gross_cap))
            long_, short = (self.gross + self.net) / 2, (self.gross - self.net) / 2
            self.weights = _np.array([self.rho * long_, self.rho * short,
                                      (1 - self.rho) * long_, (1 - self.rho) * short])
            self.pod_trade_cap = max_participation_pct / 100 * self.adv[:2] / n_pods
            self.leg_sign = _np.array([1.0, -1.0, 1.0, -1.0])
            self.leg_returns = _np.zeros(4)

            for _ in range(n_pods):
                cut = (cut_dd_pct + self.rng.uniform(-1, 1)) / 100
                PodAgent(self, cut, cut + stop_gap_pct / 100)

            self.t = 0
            self.impact = _np.zeros(3)   # L, S, index
            self.pending = _np.zeros(3)
            self.log_px = _np.zeros(3)
            self.flow_L = 0.0
            self.ts = {k: [] for k in ("long_short_spread_pct", "index_pct", "pods_cut_pct",
                                       "pods_stopped_pct", "crowded_long_flow_pct_adv",
                                       "mean_pod_return_pct")}
            self._record()

        def _record(self):
            pods = list(self.agents)
            n = len(pods)
            self.ts["long_short_spread_pct"].append(100 * (self.log_px[0] - self.log_px[1]))
            self.ts["index_pct"].append(100 * self.log_px[2])
            self.ts["pods_cut_pct"].append(100 * sum(p.mult < 1 for p in pods) / n)
            self.ts["pods_stopped_pct"].append(100 * sum(p.stopped for p in pods) / n)
            self.ts["crowded_long_flow_pct_adv"].append(100 * self.flow_L / self.adv[0])
            self.ts["mean_pod_return_pct"].append(100 * (sum(p.equity for p in pods) / n - 1))

        def step(self):
            rng = self.rng
            r_m = self.mu / _TD + self.sigma_mkt * rng.standard_normal()
            r_L = r_m + self.alpha_d + self.sigma_spread * rng.standard_normal()
            r_S = r_m - self.alpha_d + self.sigma_spread * rng.standard_normal()
            sq = self.shock_size if (self.shock_size and self.t == self.shock_day) else 0.0
            if self.shock_rate and rng.random() < self.shock_rate / _TD:
                sq += rng.exponential(self.shock_mean)
            r_S, r_L = r_S + sq, r_L - sq / 2

            new = (1 - self.phi) * self.impact + self.pending
            d = new - self.impact
            self.impact = new
            r = _np.array([r_L, r_S, r_m]) + d
            self.log_px += r
            self.leg_returns = _np.array([r[0], -r[1], r[2], -r[2]])

            self.agents.do("step")

            tr = sum(p.trade for p in self.agents)
            flow = _np.array([tr[0], -tr[1], tr[0] + tr[2] - tr[1] - tr[3]])  # buy-side flow
            self.flow_L = flow[0]
            q = flow / self.adv
            self.pending = self.kappa * q / _np.sqrt(_np.maximum(_np.abs(q), _Q0))
            self.t += 1
            self._record()

        def run_simulation(self, steps: int = 252) -> dict:
            for _ in range(steps):
                self.step()
            sp = _np.array(self.ts["long_short_spread_pct"])
            ix = _np.array(self.ts["index_pct"])
            sp_dd = float((_np.maximum.accumulate(sp) - sp).max())
            ix_dd = float((_np.maximum.accumulate(ix) - ix).max())
            final = {k: round(float(v[-1]), 3) for k, v in self.ts.items()}
            summary = {
                "gross_x_equity": round(self.gross, 2),
                "net_pct": round(100 * self.net, 1),
                "crowded_long_days_adv": round(float(self.weights[0] * len(self.agents) / self.adv[0]), 2),
                "crowded_short_days_adv": round(float(self.weights[1] * len(self.agents) / self.adv[1]), 2),
                "spread_max_drawdown_pct": round(sp_dd, 2),
                "index_max_drawdown_pct": round(ix_dd, 2),
                "pods_stopped_pct": final["pods_stopped_pct"],
                "mean_pod_return_pct": final["mean_pod_return_pct"],
            }
            return {"time_series": self.ts, "final_state": final, "summary": summary}

        @classmethod
        def model_structure(cls) -> dict:
            """Intrinsic structure for the WASM notebook's Model Structure tab."""
            return {
                "kind": "state_machine",
                "topology": (
                    "No network: pods are linked only through shared positions. Every "
                    "pod holds the same crowded-long basket L and crowded-short basket "
                    "S, so one pod's forced trades move the prices every other pod is "
                    "marked at. A single index absorbs aggregate NET flow."
                ),
                "schedule": (
                    "Each day: fundamental returns (+ any squeeze) and yesterday's flow "
                    "impact hit prices; every pod marks to market, updates drawdown, "
                    "sets its gross multiplier and rebalances to constant leverage "
                    "(crowded trades capped at a participation rate of ADV); summed "
                    "flows set tomorrow's impact, which decays as liquidity providers "
                    "lean against it."
                ),
                "states": [
                    {"key": "full", "label": "Full gross",
                     "desc": "Running the book chosen for the funding level: net falls "
                             "and gross rises as financing gets more expensive."},
                    {"key": "cut", "label": "Gross cut 50%",
                     "desc": "Drawdown breached the cut level: half the book is "
                             "liquidated, selling L and covering S."},
                    {"key": "stopped", "label": "Stopped out",
                     "desc": "Drawdown breached cut + gap: the whole book is "
                             "liquidated over the following days. Absorbing."},
                ],
                "transitions": [
                    {"from": "full", "to": "cut", "rate": "cut_dd_pct",
                     "label": "drawdown > cut level",
                     "equation": "1 - equity/peak > cut_dd -> gross multiplier 0.5"},
                    {"from": "cut", "to": "full", "rate": "cut_dd_pct",
                     "label": "recovers inside cut level",
                     "equation": "1 - equity/peak <= cut_dd -> multiplier back to 1"},
                    {"from": "cut", "to": "stopped", "rate": "stop_gap_pct",
                     "label": "drawdown > stop level",
                     "equation": "1 - equity/peak > cut_dd + stop_gap -> multiplier 0"},
                    {"from": "full", "to": "stopped", "rate": "stop_gap_pct",
                     "label": "gap through both levels in one day",
                     "equation": "same stop rule; price impact = kappa*q/sqrt(max(|q|,0.25)), "
                                 "q = net crowded flow / ADV"},
                ],
                "param_labels": {
                    "funding_pct": "funding spread on long gross (%/yr)",
                    "n_pods": "number of pods",
                    "crowded_share_pct": "crowded share of each book (%)",
                    "target_return_pct": "platform return target (%/yr)",
                    "alpha_pct": "alpha per unit gross (%/yr)",
                    "equity_premium_pct": "equity premium on net (%/yr)",
                    "net_free_pct": "net long at zero funding (% of equity)",
                    "funding_neutral_pct": "funding at which pods go market-neutral (%)",
                    "gross_cap": "prime-broker gross cap (x equity)",
                    "cut_dd_pct": "drawdown that halves gross (%)",
                    "stop_gap_pct": "extra drawdown to stop-out (%)",
                    "sigma_mkt_bp": "index daily vol (bp)",
                    "sigma_spread_bp": "crowded basket daily idio vol (bp)",
                    "sigma_idio_bp": "pod-specific daily P&L vol (bp)",
                    "impact_kappa_pct": "price move for 1x ADV traded (%)",
                    "adv_long": "crowded-long ADV / pod capital",
                    "adv_short": "crowded-short ADV / pod capital",
                    "adv_index": "index ADV / pod capital",
                    "impact_decay_pct": "daily impact decay (%)",
                    "max_participation_pct": "max daily participation in crowded ADV (%)",
                    "shock_rate": "random squeezes per year",
                    "shock_mean_pct": "mean random squeeze (%)",
                    "shock_size_pct": "scheduled squeeze size (%)",
                    "shock_day": "scheduled squeeze day",
                    "steps": "trading days to simulate",
                },
                "metric_labels": {
                    "long_short_spread_pct": "crowded L-S spread (cum %)",
                    "index_pct": "index (cum %)",
                    "pods_cut_pct": "pods with gross cut (%)",
                    "pods_stopped_pct": "pods stopped out (%)",
                    "crowded_long_flow_pct_adv": "crowded-long net flow (% ADV)",
                    "mean_pod_return_pct": "mean pod return (%)",
                    "gross_x_equity": "gross (x equity)",
                    "net_pct": "net long (% equity)",
                    "crowded_long_days_adv": "crowded longs (days of ADV)",
                    "crowded_short_days_adv": "crowded shorts (days of ADV)",
                    "spread_max_drawdown_pct": "L-S spread max drawdown (%)",
                    "index_max_drawdown_pct": "index max drawdown (%)",
                },
                "note": (
                    "Higher funding -> lower net, higher gross. Pods' VaR barely rises "
                    "because L and S hedge each other, but crowded positions measured "
                    "in days of ADV rise with gross. Past a threshold a small squeeze "
                    "pushes enough pods through their stops that their liquidation "
                    "moves prices further than the squeeze did: a factor unwind. The "
                    "index barely moves, because unwinding a near-neutral book sells "
                    "and buys in equal size."
                ),
            }
    return (BaseStepModel, _TD, _Q0, PodAgent, PodCrowdingModel)



@app.cell
def __(mo):
    funding_pct_sl = mo.ui.slider(0.0, 6.0, value=2.0, step=0.1, label='funding spread on long gross (%/yr)')
    n_pods_sl = mo.ui.slider(1, 120, value=40, step=1, label='number of pods')
    crowded_share_pct_sl = mo.ui.slider(0.0, 75.0, value=25.0, step=1.25, label='crowded share of each book (%)')
    target_return_pct_sl = mo.ui.slider(0.0, 36.0, value=12.0, step=0.6, label='platform return target (%/yr)')
    alpha_pct_sl = mo.ui.slider(0.0, 9.0, value=3.0, step=0.15, label='alpha per unit gross (%/yr)')
    equity_premium_pct_sl = mo.ui.slider(0.0, 18.0, value=6.0, step=0.3, label='equity premium on net (%/yr)')
    net_free_pct_sl = mo.ui.slider(0.0, 90.0, value=30.0, step=1.5, label='net long at zero funding (% of equity)')
    funding_neutral_pct_sl = mo.ui.slider(0.0, 12.0, value=4.0, step=0.2, label='funding at which pods go market-neutral (%)')
    gross_cap_sl = mo.ui.slider(0.0, 30.0, value=10.0, step=0.5, label='prime-broker gross cap (x equity)')
    cut_dd_pct_sl = mo.ui.slider(0.0, 12.0, value=4.0, step=0.2, label='drawdown that halves gross (%)')
    stop_gap_pct_sl = mo.ui.slider(0.0, 9.0, value=3.0, step=0.15, label='extra drawdown to stop-out (%)')
    sigma_mkt_bp_sl = mo.ui.slider(0.0, 270.0, value=90.0, step=4.5, label='index daily vol (bp)')
    sigma_spread_bp_sl = mo.ui.slider(0.0, 45.0, value=15.0, step=0.75, label='crowded basket daily idio vol (bp)')
    sigma_idio_bp_sl = mo.ui.slider(0.0, 60.0, value=20.0, step=1.0, label='pod-specific daily P&L vol (bp)')
    impact_kappa_pct_sl = mo.ui.slider(0.0, 9.0, value=3.0, step=0.15, label='price move for 1x ADV traded (%)')
    adv_long_sl = mo.ui.slider(0.0, 1.0, value=0.5, step=0.01, label='crowded-long ADV / pod capital')
    adv_short_sl = mo.ui.slider(0.0, 1.0, value=0.3, step=0.01, label='crowded-short ADV / pod capital')
    adv_index_sl = mo.ui.slider(0.0, 60.0, value=20.0, step=1.0, label='index ADV / pod capital')
    impact_decay_pct_sl = mo.ui.slider(0.0, 15.0, value=5.0, step=0.25, label='daily impact decay (%)')
    max_participation_pct_sl = mo.ui.slider(0.0, 60.0, value=20.0, step=1.0, label='max daily participation in crowded ADV (%)')
    shock_rate_sl = mo.ui.slider(0.0, 9.0, value=3.0, step=0.15, label='random squeezes per year')
    shock_mean_pct_sl = mo.ui.slider(0.0, 1.0, value=1.0, step=0.01, label='mean random squeeze (%)')
    shock_size_pct_sl = mo.ui.slider(0.0, 6.0, value=2.0, step=0.1, label='scheduled squeeze size (%)')
    shock_day_sl = mo.ui.slider(1, 60, value=20, step=1, label='scheduled squeeze day')
    steps_sl = mo.ui.slider(10, 360, value=120, step=10, label='trading days to simulate')
    mo.vstack([funding_pct_sl, n_pods_sl, crowded_share_pct_sl, target_return_pct_sl, alpha_pct_sl, equity_premium_pct_sl, net_free_pct_sl, funding_neutral_pct_sl, gross_cap_sl, cut_dd_pct_sl, stop_gap_pct_sl, sigma_mkt_bp_sl, sigma_spread_bp_sl, sigma_idio_bp_sl, impact_kappa_pct_sl, adv_long_sl, adv_short_sl, adv_index_sl, impact_decay_pct_sl, max_participation_pct_sl, shock_rate_sl, shock_mean_pct_sl, shock_size_pct_sl, shock_day_sl, steps_sl])
    return (funding_pct_sl, n_pods_sl, crowded_share_pct_sl, target_return_pct_sl, alpha_pct_sl, equity_premium_pct_sl, net_free_pct_sl, funding_neutral_pct_sl, gross_cap_sl, cut_dd_pct_sl, stop_gap_pct_sl, sigma_mkt_bp_sl, sigma_spread_bp_sl, sigma_idio_bp_sl, impact_kappa_pct_sl, adv_long_sl, adv_short_sl, adv_index_sl, impact_decay_pct_sl, max_participation_pct_sl, shock_rate_sl, shock_mean_pct_sl, shock_size_pct_sl, shock_day_sl, steps_sl,)



@app.cell
def __(PodCrowdingModel, steps_sl, funding_pct_sl, n_pods_sl, crowded_share_pct_sl, target_return_pct_sl, alpha_pct_sl, equity_premium_pct_sl, net_free_pct_sl, funding_neutral_pct_sl, gross_cap_sl, cut_dd_pct_sl, stop_gap_pct_sl, sigma_mkt_bp_sl, sigma_spread_bp_sl, sigma_idio_bp_sl, impact_kappa_pct_sl, adv_long_sl, adv_short_sl, adv_index_sl, impact_decay_pct_sl, max_participation_pct_sl, shock_rate_sl, shock_mean_pct_sl, shock_size_pct_sl, shock_day_sl):
    model = PodCrowdingModel(funding_pct=funding_pct_sl.value, n_pods=n_pods_sl.value, crowded_share_pct=crowded_share_pct_sl.value, target_return_pct=target_return_pct_sl.value, alpha_pct=alpha_pct_sl.value, equity_premium_pct=equity_premium_pct_sl.value, net_free_pct=net_free_pct_sl.value, funding_neutral_pct=funding_neutral_pct_sl.value, gross_cap=gross_cap_sl.value, cut_dd_pct=cut_dd_pct_sl.value, stop_gap_pct=stop_gap_pct_sl.value, sigma_mkt_bp=sigma_mkt_bp_sl.value, sigma_spread_bp=sigma_spread_bp_sl.value, sigma_idio_bp=sigma_idio_bp_sl.value, impact_kappa_pct=impact_kappa_pct_sl.value, adv_long=adv_long_sl.value, adv_short=adv_short_sl.value, adv_index=adv_index_sl.value, impact_decay_pct=impact_decay_pct_sl.value, max_participation_pct=max_participation_pct_sl.value, shock_rate=shock_rate_sl.value, shock_mean_pct=shock_mean_pct_sl.value, shock_size_pct=shock_size_pct_sl.value, shock_day=shock_day_sl.value, seed=7)
    out = model.run_simulation(steps=steps_sl.value)
    return model, out



@app.cell
def __(mo):
    recipe_dd = mo.ui.dropdown(options=['Cheap funding absorbs the squeeze', 'Just below the tipping point (2.3%)', 'Just above the tipping point (2.5%)', 'Expensive funding (3%)', 'No squeeze, no cascade', 'Crowding alone tips it (1% funding, 40% crowded)', 'Gross cap as circuit breaker (3% funding, 6x cap)', 'Noisy market, 1% funding', 'Noisy market, 2% funding'], value='Cheap funding absorbs the squeeze', label='Recipe')
    return (recipe_dd,)



@app.cell
def __(PodCrowdingModel, recipe_dd):
    _RECIPES = {'Cheap funding absorbs the squeeze': ({'funding_pct': 1.0, 'n_pods': 40, 'crowded_share_pct': 25.0, 'target_return_pct': 12.0, 'alpha_pct': 3.0, 'equity_premium_pct': 6.0, 'net_free_pct': 30.0, 'funding_neutral_pct': 4.0, 'gross_cap': 10.0, 'cut_dd_pct': 4.0, 'stop_gap_pct': 3.0, 'sigma_mkt_bp': 0.0, 'sigma_spread_bp': 0.0, 'sigma_idio_bp': 0.0, 'impact_kappa_pct': 3.0, 'adv_long': 0.5, 'adv_short': 0.3, 'adv_index': 20.0, 'impact_decay_pct': 5.0, 'max_participation_pct': 20.0, 'shock_rate': 0.0, 'shock_mean_pct': 1.0, 'shock_size_pct': 2.0, 'shock_day': 20}, 7, 60), 'Just below the tipping point (2.3%)': ({'funding_pct': 2.3, 'n_pods': 40, 'crowded_share_pct': 25.0, 'target_return_pct': 12.0, 'alpha_pct': 3.0, 'equity_premium_pct': 6.0, 'net_free_pct': 30.0, 'funding_neutral_pct': 4.0, 'gross_cap': 10.0, 'cut_dd_pct': 4.0, 'stop_gap_pct': 3.0, 'sigma_mkt_bp': 0.0, 'sigma_spread_bp': 0.0, 'sigma_idio_bp': 0.0, 'impact_kappa_pct': 3.0, 'adv_long': 0.5, 'adv_short': 0.3, 'adv_index': 20.0, 'impact_decay_pct': 5.0, 'max_participation_pct': 20.0, 'shock_rate': 0.0, 'shock_mean_pct': 1.0, 'shock_size_pct': 2.0, 'shock_day': 20}, 7, 60), 'Just above the tipping point (2.5%)': ({'funding_pct': 2.5, 'n_pods': 40, 'crowded_share_pct': 25.0, 'target_return_pct': 12.0, 'alpha_pct': 3.0, 'equity_premium_pct': 6.0, 'net_free_pct': 30.0, 'funding_neutral_pct': 4.0, 'gross_cap': 10.0, 'cut_dd_pct': 4.0, 'stop_gap_pct': 3.0, 'sigma_mkt_bp': 0.0, 'sigma_spread_bp': 0.0, 'sigma_idio_bp': 0.0, 'impact_kappa_pct': 3.0, 'adv_long': 0.5, 'adv_short': 0.3, 'adv_index': 20.0, 'impact_decay_pct': 5.0, 'max_participation_pct': 20.0, 'shock_rate': 0.0, 'shock_mean_pct': 1.0, 'shock_size_pct': 2.0, 'shock_day': 20}, 7, 60), 'Expensive funding (3%)': ({'funding_pct': 3.0, 'n_pods': 40, 'crowded_share_pct': 25.0, 'target_return_pct': 12.0, 'alpha_pct': 3.0, 'equity_premium_pct': 6.0, 'net_free_pct': 30.0, 'funding_neutral_pct': 4.0, 'gross_cap': 10.0, 'cut_dd_pct': 4.0, 'stop_gap_pct': 3.0, 'sigma_mkt_bp': 0.0, 'sigma_spread_bp': 0.0, 'sigma_idio_bp': 0.0, 'impact_kappa_pct': 3.0, 'adv_long': 0.5, 'adv_short': 0.3, 'adv_index': 20.0, 'impact_decay_pct': 5.0, 'max_participation_pct': 20.0, 'shock_rate': 0.0, 'shock_mean_pct': 1.0, 'shock_size_pct': 2.0, 'shock_day': 20}, 7, 60), 'No squeeze, no cascade': ({'funding_pct': 3.0, 'n_pods': 40, 'crowded_share_pct': 25.0, 'target_return_pct': 12.0, 'alpha_pct': 3.0, 'equity_premium_pct': 6.0, 'net_free_pct': 30.0, 'funding_neutral_pct': 4.0, 'gross_cap': 10.0, 'cut_dd_pct': 4.0, 'stop_gap_pct': 3.0, 'sigma_mkt_bp': 0.0, 'sigma_spread_bp': 0.0, 'sigma_idio_bp': 0.0, 'impact_kappa_pct': 3.0, 'adv_long': 0.5, 'adv_short': 0.3, 'adv_index': 20.0, 'impact_decay_pct': 5.0, 'max_participation_pct': 20.0, 'shock_rate': 0.0, 'shock_mean_pct': 1.0, 'shock_size_pct': 0.0, 'shock_day': 20}, 7, 60), 'Crowding alone tips it (1% funding, 40% crowded)': ({'funding_pct': 1.0, 'n_pods': 40, 'crowded_share_pct': 40.0, 'target_return_pct': 12.0, 'alpha_pct': 3.0, 'equity_premium_pct': 6.0, 'net_free_pct': 30.0, 'funding_neutral_pct': 4.0, 'gross_cap': 10.0, 'cut_dd_pct': 4.0, 'stop_gap_pct': 3.0, 'sigma_mkt_bp': 0.0, 'sigma_spread_bp': 0.0, 'sigma_idio_bp': 0.0, 'impact_kappa_pct': 3.0, 'adv_long': 0.5, 'adv_short': 0.3, 'adv_index': 20.0, 'impact_decay_pct': 5.0, 'max_participation_pct': 20.0, 'shock_rate': 0.0, 'shock_mean_pct': 1.0, 'shock_size_pct': 2.0, 'shock_day': 20}, 7, 60), 'Gross cap as circuit breaker (3% funding, 6x cap)': ({'funding_pct': 3.0, 'n_pods': 40, 'crowded_share_pct': 25.0, 'target_return_pct': 12.0, 'alpha_pct': 3.0, 'equity_premium_pct': 6.0, 'net_free_pct': 30.0, 'funding_neutral_pct': 4.0, 'gross_cap': 6.0, 'cut_dd_pct': 4.0, 'stop_gap_pct': 3.0, 'sigma_mkt_bp': 0.0, 'sigma_spread_bp': 0.0, 'sigma_idio_bp': 0.0, 'impact_kappa_pct': 3.0, 'adv_long': 0.5, 'adv_short': 0.3, 'adv_index': 20.0, 'impact_decay_pct': 5.0, 'max_participation_pct': 20.0, 'shock_rate': 0.0, 'shock_mean_pct': 1.0, 'shock_size_pct': 2.0, 'shock_day': 20}, 7, 60), 'Noisy market, 1% funding': ({'funding_pct': 1.0, 'n_pods': 40, 'crowded_share_pct': 25.0, 'target_return_pct': 12.0, 'alpha_pct': 3.0, 'equity_premium_pct': 6.0, 'net_free_pct': 30.0, 'funding_neutral_pct': 4.0, 'gross_cap': 10.0, 'cut_dd_pct': 4.0, 'stop_gap_pct': 3.0, 'sigma_mkt_bp': 90.0, 'sigma_spread_bp': 15.0, 'sigma_idio_bp': 20.0, 'impact_kappa_pct': 3.0, 'adv_long': 0.5, 'adv_short': 0.3, 'adv_index': 20.0, 'impact_decay_pct': 5.0, 'max_participation_pct': 20.0, 'shock_rate': 3.0, 'shock_mean_pct': 1.0, 'shock_size_pct': 2.0, 'shock_day': 20}, 7, 120), 'Noisy market, 2% funding': ({'funding_pct': 2.0, 'n_pods': 40, 'crowded_share_pct': 25.0, 'target_return_pct': 12.0, 'alpha_pct': 3.0, 'equity_premium_pct': 6.0, 'net_free_pct': 30.0, 'funding_neutral_pct': 4.0, 'gross_cap': 10.0, 'cut_dd_pct': 4.0, 'stop_gap_pct': 3.0, 'sigma_mkt_bp': 90.0, 'sigma_spread_bp': 15.0, 'sigma_idio_bp': 20.0, 'impact_kappa_pct': 3.0, 'adv_long': 0.5, 'adv_short': 0.3, 'adv_index': 20.0, 'impact_decay_pct': 5.0, 'max_participation_pct': 20.0, 'shock_rate': 3.0, 'shock_mean_pct': 1.0, 'shock_size_pct': 2.0, 'shock_day': 20}, 7, 120)}
    _kw, _seed, _steps = _RECIPES[recipe_dd.value]
    guide_out = PodCrowdingModel(**_kw, seed=_seed).run_simulation(steps=_steps)
    return (guide_out,)



@app.cell
def __(go, mo, recipe_dd, guide_out):
    _LABELS = {'long_short_spread_pct': 'crowded L-S spread (cum %)', 'index_pct': 'index (cum %)', 'pods_cut_pct': 'pods with gross cut (%)', 'pods_stopped_pct': 'pods stopped out (%)', 'crowded_long_flow_pct_adv': 'crowded-long net flow (% ADV)', 'mean_pod_return_pct': 'mean pod return (%)', 'gross_x_equity': 'gross (x equity)', 'net_pct': 'net long (% equity)', 'crowded_long_days_adv': 'crowded longs (days of ADV)', 'crowded_short_days_adv': 'crowded shorts (days of ADV)', 'spread_max_drawdown_pct': 'L-S spread max drawdown (%)', 'index_max_drawdown_pct': 'index max drawdown (%)'}
    _BUILD = {'Cheap funding absorbs the squeeze': {'gross_x_equity': 4.31, 'net_pct': 22.5, 'crowded_long_days_adv': 1.13, 'crowded_short_days_adv': 1.7, 'spread_max_drawdown_pct': 3.38, 'index_max_drawdown_pct': 0.0, 'pods_stopped_pct': 0.0, 'mean_pod_return_pct': 1.288}, 'Just below the tipping point (2.3%)': {'gross_x_equity': 6.15, 'net_pct': 12.8, 'crowded_long_days_adv': 1.57, 'crowded_short_days_adv': 2.51, 'spread_max_drawdown_pct': 3.89, 'index_max_drawdown_pct': 0.0, 'pods_stopped_pct': 0.0, 'mean_pod_return_pct': 0.587}, 'Just above the tipping point (2.5%)': {'gross_x_equity': 6.55, 'net_pct': 11.2, 'crowded_long_days_adv': 1.67, 'crowded_short_days_adv': 2.68, 'spread_max_drawdown_pct': 20.79, 'index_max_drawdown_pct': 0.0, 'pods_stopped_pct': 100.0, 'mean_pod_return_pct': -9.987}, 'Expensive funding (3%)': {'gross_x_equity': 7.77, 'net_pct': 7.5, 'crowded_long_days_adv': 1.96, 'crowded_short_days_adv': 3.21, 'spread_max_drawdown_pct': 23.12, 'index_max_drawdown_pct': 0.0, 'pods_stopped_pct': 100.0, 'mean_pod_return_pct': -14.127}, 'No squeeze, no cascade': {'gross_x_equity': 7.77, 'net_pct': 7.5, 'crowded_long_days_adv': 1.96, 'crowded_short_days_adv': 3.21, 'spread_max_drawdown_pct': 0.0, 'index_max_drawdown_pct': 0.0, 'pods_stopped_pct': 0.0, 'mean_pod_return_pct': 3.066}, 'Crowding alone tips it (1% funding, 40% crowded)': {'gross_x_equity': 4.31, 'net_pct': 22.5, 'crowded_long_days_adv': 1.81, 'crowded_short_days_adv': 2.72, 'spread_max_drawdown_pct': 21.62, 'index_max_drawdown_pct': 0.0, 'pods_stopped_pct': 100.0, 'mean_pod_return_pct': -10.866}, 'Gross cap as circuit breaker (3% funding, 6x cap)': {'gross_x_equity': 6.0, 'net_pct': 7.5, 'crowded_long_days_adv': 1.52, 'crowded_short_days_adv': 2.47, 'spread_max_drawdown_pct': 3.85, 'index_max_drawdown_pct': 0.0, 'pods_stopped_pct': 0.0, 'mean_pod_return_pct': -0.036}, 'Noisy market, 1% funding': {'gross_x_equity': 4.31, 'net_pct': 22.5, 'crowded_long_days_adv': 1.13, 'crowded_short_days_adv': 1.7, 'spread_max_drawdown_pct': 4.29, 'index_max_drawdown_pct': 14.15, 'pods_stopped_pct': 0.0, 'mean_pod_return_pct': 2.312}, 'Noisy market, 2% funding': {'gross_x_equity': 5.63, 'net_pct': 15.0, 'crowded_long_days_adv': 1.44, 'crowded_short_days_adv': 2.28, 'spread_max_drawdown_pct': 18.51, 'index_max_drawdown_pct': 14.15, 'pods_stopped_pct': 100.0, 'mean_pod_return_pct': -7.887}}
    _EXPECT = {'Cheap funding absorbs the squeeze': 'Gross about 4.3x, crowded shorts about 1.7 days of ADV. The squeeze moves the L-S spread about 3.4% and no pod is stopped.', 'Just below the tipping point (2.3%)': 'Gross about 6.2x and crowded shorts about 2.5 days of ADV, yet still absorbed: spread drawdown under 5%, no stop-outs.', 'Just above the tipping point (2.5%)': 'The same 2% squeeze now cascades. Pods cut, then stop, over several days. The L-S spread falls about 21%, while the index drawdown stays at 0%.', 'Expensive funding (3%)': 'Gross about 7.8x, crowded shorts about 3.2 days of ADV. Spread drawdown about 23%, all pods stopped, index flat.', 'No squeeze, no cascade': 'The high-gross book is fragile but not self-igniting: with no squeeze, nothing happens. The trigger matters.', 'Crowding alone tips it (1% funding, 40% crowded)': 'Cheap funding no longer protects you once books overlap enough. At 35% crowded nothing happens; at 40%, every pod is stopped.', 'Gross cap as circuit breaker (3% funding, 6x cap)': 'Capping gross at 6x keeps crowded shorts at about 2.5 days of ADV, below the tipping point. The squeeze is absorbed even at 3% funding.', 'Noisy market, 1% funding': 'With all noise on (one path, seed 7): no stop-outs, spread drawdown about 4%, index drawdown about 14% from ordinary market volatility.', 'Noisy market, 2% funding': 'Same path, same index drawdown (about 14%), but the squeeze plus noise cascades: spread drawdown about 18%, all pods stopped. Try other seeds to see how often 2% tips; the Monte Carlo says about 60% of years.'}
    _PLOT = {'Cheap funding absorbs the squeeze': ['long_short_spread_pct', 'pods_stopped_pct'], 'Just below the tipping point (2.3%)': ['long_short_spread_pct', 'pods_cut_pct'], 'Just above the tipping point (2.5%)': ['long_short_spread_pct', 'pods_stopped_pct', 'crowded_long_flow_pct_adv'], 'Expensive funding (3%)': ['long_short_spread_pct', 'index_pct'], 'No squeeze, no cascade': ['pods_stopped_pct', 'spread_max_drawdown_pct'], 'Crowding alone tips it (1% funding, 40% crowded)': ['long_short_spread_pct', 'pods_stopped_pct'], 'Gross cap as circuit breaker (3% funding, 6x cap)': ['pods_stopped_pct', 'spread_max_drawdown_pct'], 'Noisy market, 1% funding': ['long_short_spread_pct', 'index_pct', 'pods_stopped_pct'], 'Noisy market, 2% funding': ['long_short_spread_pct', 'index_pct', 'pods_stopped_pct']}
    _name = recipe_dd.value
    _rows = [{"metric": _LABELS.get(_k, _k), "observed at build": _BUILD[_name].get(_k),
               "live run": _v} for _k, _v in guide_out.get("summary", {}).items()]
    _ts = guide_out.get("time_series", {})
    _figs = []
    for _m in (_PLOT[_name] or list(_ts)[:2]):
        if _m in _ts and not isinstance(_ts[_m], dict):
            _f = go.Figure()
            _f.add_scatter(y=_ts[_m], mode="lines", name=_LABELS.get(_m, _m))
            _f.update_layout(title=_LABELS.get(_m, _m), xaxis_title="step", height=280,
                             margin=dict(l=40, r=20, t=40, b=40))
            _figs.append(mo.ui.plotly(_f))
    guide_view = mo.vstack([
        mo.md("# Multistrat funding costs and crowded unwinds\n\n## Why this model\nMultistrategy platforms finance large gross books through prime brokers. As the financing spread on that leverage rises, pods are pushed to run **smaller net longs**. To keep hitting the platform's return target with less market beta, they run **more gross**: more longs *and* more shorts.\n\nThe question: does that shift create the conditions for **forced unwinds and large corrections**? Pods across platforms hold overlapping crowded longs and crowded shorts, and run hard drawdown stops. This toy model asks when a small shock in crowded names turns into a self-reinforcing de-grossing cascade, and *where* the correction shows up.\n\n## Assumptions\n\n- **Pod book choice.** Net long falls linearly with funding cost (30% of equity when funding is free, 0 at 4%). Gross solves `alpha*G + net*ERP - funding*(G+net)/2 = target` and is capped by the prime-broker limit. Higher funding therefore means lower net and higher gross.\n- **Crowding.** A fixed share (default 25%) of every pod's long book is the same crowded-long basket L, and the same share of its short book is the same crowded-short basket S. The rest is pod-specific and liquid.\n- **Risk rules.** Each pod halves gross when drawdown exceeds its cut level (about 4%, varying ±1% across pods) and is stopped out for good at cut + 3%. Between events, books are rebalanced to constant leverage, which is itself pro-cyclical.\n- **Liquidity.** Crowded shorts are less liquid than crowded longs (ADV of 0.3x versus 0.5x pod capital). Forced sellers can trade at most 20% of crowded ADV per day, so unwinds take days. Price impact is linear for small orders and square-root above 25% of ADV. It decays 5% a day as liquidity providers lean against it.\n- **Index.** The index absorbs aggregate *net* flow against very deep liquidity (20x pod capital). Unwinding a near-neutral book sells and buys in roughly equal size.\n- **Shocks.** One scheduled squeeze (S up 2%, L down 1% on day 20) plus random squeezes (3 a year, averaging 1%), on top of index, basket and pod-specific noise.\n\n## Results\n\n1. **It is a tipping point, not a gradual rise.** In a quiet market the 2% squeeze is absorbed (spread drawdown about 3.4-3.9%, no pod stopped) up to about 2.3% funding. At 2.5% the same squeeze is amplified to a **21% L-S drawdown** and every pod is stopped out. The tipping point sits where crowded shorts reach roughly 2.5-2.7 days of ADV.\n2. **The correction is in the crowded factor, not the index.** In every cascade below, the index drawdown is unchanged (0% in a quiet market, identical across funding levels with noise). Low-net books unwind as long/short pairs. This is a crowding or momentum crash (Aug 2007, Jan 2021, 2024-25 multistrat de-grossing), not a beta crash.\n3. **Crowding and funding substitute for each other.** At 1% funding, moving the crowded share from 35% to 40% flips the outcome from no stop-outs to all pods stopped.\n4. **Gross caps are the circuit breaker.** At 3% funding, a 6x prime-broker gross cap keeps crowded shorts below the tipping point and the squeeze is absorbed.\n5. **Monte Carlo (companion numpy model, same mechanics, 400 one-year paths).** P(more than 25% of pods stopped) rises from 4% at 0% funding to 31% at 1.5%, 60% at 2% and 99.5% at 3%. The worst-1% index drawdown is the same with and without pod flows.\n\n## Reproduce the results with the sliders\n\nStart from the default sliders, change only the ones listed, and compare with the **observed at build** numbers. They come from running this exact model when the notebook was generated. You can also pick a recipe from the dropdown below to re-run it live.\n\n### 1. Cheap funding absorbs the squeeze\n\n- Set **funding spread on long gross (%/yr)** to `1`\n- Set **index daily vol (bp)** to `0`\n- Set **crowded basket daily idio vol (bp)** to `0`\n- Set **pod-specific daily P&L vol (bp)** to `0`\n- Set **random squeezes per year** to `0`\n- Run **60** steps (seed 7)\n\n**Expect:** Gross about 4.3x, crowded shorts about 1.7 days of ADV. The squeeze moves the L-S spread about 3.4% and no pod is stopped.\n\n| metric | observed at build | check |\n|---|---|---|\n| gross (x equity) | 4.31 |  |\n| net long (% equity) | 22.5 |  |\n| crowded longs (days of ADV) | 1.13 |  |\n| crowded shorts (days of ADV) | 1.7 |  |\n| L-S spread max drawdown (%) | 3.38 | ✓ [2, 5] |\n| index max drawdown (%) | 0 |  |\n| pods stopped out (%) | 0 | ✓ [0, 0] |\n| mean pod return (%) | 1.288 |  |\n\n### 2. Just below the tipping point (2.3%)\n\n- Set **funding spread on long gross (%/yr)** to `2.3`\n- Set **index daily vol (bp)** to `0`\n- Set **crowded basket daily idio vol (bp)** to `0`\n- Set **pod-specific daily P&L vol (bp)** to `0`\n- Set **random squeezes per year** to `0`\n- Run **60** steps (seed 7)\n\n**Expect:** Gross about 6.2x and crowded shorts about 2.5 days of ADV, yet still absorbed: spread drawdown under 5%, no stop-outs.\n\n| metric | observed at build | check |\n|---|---|---|\n| gross (x equity) | 6.15 |  |\n| net long (% equity) | 12.8 |  |\n| crowded longs (days of ADV) | 1.57 |  |\n| crowded shorts (days of ADV) | 2.51 |  |\n| L-S spread max drawdown (%) | 3.89 | ✓ [2, 5] |\n| index max drawdown (%) | 0 |  |\n| pods stopped out (%) | 0 | ✓ [0, 0] |\n| mean pod return (%) | 0.587 |  |\n\n### 3. Just above the tipping point (2.5%)\n\n- Set **funding spread on long gross (%/yr)** to `2.5`\n- Set **index daily vol (bp)** to `0`\n- Set **crowded basket daily idio vol (bp)** to `0`\n- Set **pod-specific daily P&L vol (bp)** to `0`\n- Set **random squeezes per year** to `0`\n- Run **60** steps (seed 7)\n\n**Expect:** The same 2% squeeze now cascades. Pods cut, then stop, over several days. The L-S spread falls about 21%, while the index drawdown stays at 0%.\n\n| metric | observed at build | check |\n|---|---|---|\n| gross (x equity) | 6.55 |  |\n| net long (% equity) | 11.2 |  |\n| crowded longs (days of ADV) | 1.67 |  |\n| crowded shorts (days of ADV) | 2.68 |  |\n| L-S spread max drawdown (%) | 20.79 | ✓ [15, 30] |\n| index max drawdown (%) | 0 | ✓ [0, 0.5] |\n| pods stopped out (%) | 100 | ✓ [100, 100] |\n| mean pod return (%) | -9.987 |  |\n\n### 4. Expensive funding (3%)\n\n- Set **funding spread on long gross (%/yr)** to `3`\n- Set **index daily vol (bp)** to `0`\n- Set **crowded basket daily idio vol (bp)** to `0`\n- Set **pod-specific daily P&L vol (bp)** to `0`\n- Set **random squeezes per year** to `0`\n- Run **60** steps (seed 7)\n\n**Expect:** Gross about 7.8x, crowded shorts about 3.2 days of ADV. Spread drawdown about 23%, all pods stopped, index flat.\n\n| metric | observed at build | check |\n|---|---|---|\n| gross (x equity) | 7.77 |  |\n| net long (% equity) | 7.5 |  |\n| crowded longs (days of ADV) | 1.96 |  |\n| crowded shorts (days of ADV) | 3.21 |  |\n| L-S spread max drawdown (%) | 23.12 | ✓ [18, 30] |\n| index max drawdown (%) | 0 | ✓ [0, 0.5] |\n| pods stopped out (%) | 100 | ✓ [100, 100] |\n| mean pod return (%) | -14.127 |  |\n\n### 5. No squeeze, no cascade\n\n- Set **funding spread on long gross (%/yr)** to `3`\n- Set **scheduled squeeze size (%)** to `0`\n- Set **index daily vol (bp)** to `0`\n- Set **crowded basket daily idio vol (bp)** to `0`\n- Set **pod-specific daily P&L vol (bp)** to `0`\n- Set **random squeezes per year** to `0`\n- Run **60** steps (seed 7)\n\n**Expect:** The high-gross book is fragile but not self-igniting: with no squeeze, nothing happens. The trigger matters.\n\n| metric | observed at build | check |\n|---|---|---|\n| gross (x equity) | 7.77 |  |\n| net long (% equity) | 7.5 |  |\n| crowded longs (days of ADV) | 1.96 |  |\n| crowded shorts (days of ADV) | 3.21 |  |\n| L-S spread max drawdown (%) | 0 | ✓ [0, 0.5] |\n| index max drawdown (%) | 0 |  |\n| pods stopped out (%) | 0 | ✓ [0, 0] |\n| mean pod return (%) | 3.066 |  |\n\n### 6. Crowding alone tips it (1% funding, 40% crowded)\n\n- Set **funding spread on long gross (%/yr)** to `1`\n- Set **crowded share of each book (%)** to `40`\n- Set **index daily vol (bp)** to `0`\n- Set **crowded basket daily idio vol (bp)** to `0`\n- Set **pod-specific daily P&L vol (bp)** to `0`\n- Set **random squeezes per year** to `0`\n- Run **60** steps (seed 7)\n\n**Expect:** Cheap funding no longer protects you once books overlap enough. At 35% crowded nothing happens; at 40%, every pod is stopped.\n\n| metric | observed at build | check |\n|---|---|---|\n| gross (x equity) | 4.31 |  |\n| net long (% equity) | 22.5 |  |\n| crowded longs (days of ADV) | 1.81 |  |\n| crowded shorts (days of ADV) | 2.72 |  |\n| L-S spread max drawdown (%) | 21.62 | ✓ [15, 30] |\n| index max drawdown (%) | 0 |  |\n| pods stopped out (%) | 100 | ✓ [100, 100] |\n| mean pod return (%) | -10.866 |  |\n\n### 7. Gross cap as circuit breaker (3% funding, 6x cap)\n\n- Set **funding spread on long gross (%/yr)** to `3`\n- Set **prime-broker gross cap (x equity)** to `6`\n- Set **index daily vol (bp)** to `0`\n- Set **crowded basket daily idio vol (bp)** to `0`\n- Set **pod-specific daily P&L vol (bp)** to `0`\n- Set **random squeezes per year** to `0`\n- Run **60** steps (seed 7)\n\n**Expect:** Capping gross at 6x keeps crowded shorts at about 2.5 days of ADV, below the tipping point. The squeeze is absorbed even at 3% funding.\n\n| metric | observed at build | check |\n|---|---|---|\n| gross (x equity) | 6 |  |\n| net long (% equity) | 7.5 |  |\n| crowded longs (days of ADV) | 1.52 |  |\n| crowded shorts (days of ADV) | 2.47 |  |\n| L-S spread max drawdown (%) | 3.85 | ✓ [2, 5] |\n| index max drawdown (%) | 0 |  |\n| pods stopped out (%) | 0 | ✓ [0, 0] |\n| mean pod return (%) | -0.036 |  |\n\n### 8. Noisy market, 1% funding\n\n- Set **funding spread on long gross (%/yr)** to `1`\n- Run **120** steps (seed 7)\n\n**Expect:** With all noise on (one path, seed 7): no stop-outs, spread drawdown about 4%, index drawdown about 14% from ordinary market volatility.\n\n| metric | observed at build | check |\n|---|---|---|\n| gross (x equity) | 4.31 |  |\n| net long (% equity) | 22.5 |  |\n| crowded longs (days of ADV) | 1.13 |  |\n| crowded shorts (days of ADV) | 1.7 |  |\n| L-S spread max drawdown (%) | 4.29 |  |\n| index max drawdown (%) | 14.15 |  |\n| pods stopped out (%) | 0 | ✓ [0, 10] |\n| mean pod return (%) | 2.312 |  |\n\n### 9. Noisy market, 2% funding\n\n- Set **funding spread on long gross (%/yr)** to `2`\n- Run **120** steps (seed 7)\n\n**Expect:** Same path, same index drawdown (about 14%), but the squeeze plus noise cascades: spread drawdown about 18%, all pods stopped. Try other seeds to see how often 2% tips; the Monte Carlo says about 60% of years.\n\n| metric | observed at build | check |\n|---|---|---|\n| gross (x equity) | 5.63 |  |\n| net long (% equity) | 15 |  |\n| crowded longs (days of ADV) | 1.44 |  |\n| crowded shorts (days of ADV) | 2.28 |  |\n| L-S spread max drawdown (%) | 18.51 | ✓ [10, 35] |\n| index max drawdown (%) | 14.15 |  |\n| pods stopped out (%) | 100 | ✓ [50, 100] |\n| mean pod return (%) | -7.887 |  |\n\n## Limitations\n\n- Parameters are illustrative, not calibrated to any platform's books, ADV or stop rules. Read the tipping point as a mechanism, not a level.\n- Stopped pods never come back and capital is not re-allocated to new pods. Real platforms re-deploy, which shortens cascades.\n- There is one crowded long basket and one crowded short basket. Real crowding is spread over many overlapping names and factors.\n- Funding cost only sets the book. There is no margin call, haircut increase or prime-broker pull-back during the stress, all of which would make cascades worse.\n- Liquidity providers are passive (fixed impact decay). Opportunistic capital stepping in after large moves would dampen the tail.\n"),
        mo.md("## Re-run a recipe live"),
        recipe_dd,
        mo.md(f"**Expect:** {_EXPECT[_name]}"),
        mo.ui.table(_rows, selection=None),
        *_figs,
    ])
    return (guide_view,)



@app.cell
def __(go, mo, out, guide_view):
    _LABELS = {'long_short_spread_pct': 'crowded L-S spread (cum %)', 'index_pct': 'index (cum %)', 'pods_cut_pct': 'pods with gross cut (%)', 'pods_stopped_pct': 'pods stopped out (%)', 'crowded_long_flow_pct_adv': 'crowded-long net flow (% ADV)', 'mean_pod_return_pct': 'mean pod return (%)', 'gross_x_equity': 'gross (x equity)', 'net_pct': 'net long (% equity)', 'crowded_long_days_adv': 'crowded longs (days of ADV)', 'crowded_short_days_adv': 'crowded shorts (days of ADV)', 'spread_max_drawdown_pct': 'L-S spread max drawdown (%)', 'index_max_drawdown_pct': 'index max drawdown (%)'}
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
    _analysis = mo.md("""# Notes

The **Guide** tab holds the write-up and verified recipes. This tab records provenance.

* Model: `PodCrowdingModel` in text2simulate (`ABM/models/pod_crowding.py`).
* Companion vectorised Monte Carlo and phase map: `~/theanalyst/abm/pod_crowding_abm.py`,
  `run_experiments.py`, chart `pod_crowding_results.png`.
* Built 2026-10-24. Every recipe in the Guide was re-run at build time and its checks passed.""")
    _diagram = mo.vstack([mo.md('## Model structure'), mo.mermaid('graph LR\n    classDef st fill:#4a90d9,stroke:#2c5f8a,color:white,stroke-width:3px\n    full["Full gross"]:::st\n    cut["Gross cut 50%"]:::st\n    stopped["Stopped out"]:::st\n    full -->|"drawdown > cut level (cut_dd_pct)"| cut\n    cut -->|"recovers inside cut level (cut_dd_pct)"| full\n    cut -->|"drawdown > stop level (stop_gap_pct)"| stopped\n    full -->|"gap through both levels in one day (stop_gap_pct)"| stopped'), mo.md('*Boxes: agent states · Arrows: per-step transition rules*')])
    _structure = mo.vstack([_diagram, mo.md("### What this model is doing\n\nMultistrat pods: higher funding -> lower net, higher gross -> crowded-factor unwind risk\n\n**Topology.** No network: pods are linked only through shared positions. Every pod holds the same crowded-long basket L and crowded-short basket S, so one pod's forced trades move the prices every other pod is marked at. A single index absorbs aggregate NET flow.\n\n**Update schedule.** Each day: fundamental returns (+ any squeeze) and yesterday's flow impact hit prices; every pod marks to market, updates drawdown, sets its gross multiplier and rebalances to constant leverage (crowded trades capped at a participation rate of ADV); summed flows set tomorrow's impact, which decays as liquidity providers lean against it.\n\n**Agent states.**\n- **Full gross** — Running the book chosen for the funding level: net falls and gross rises as financing gets more expensive.\n- **Gross cut 50%** — Drawdown breached the cut level: half the book is liquidated, selling L and covering S.\n- **Stopped out** — Drawdown breached cut + gap: the whole book is liquidated over the following days. Absorbing.\n\n_Higher funding -> lower net, higher gross. Pods' VaR barely rises because L and S hedge each other, but crowded positions measured in days of ADV rise with gross. Past a threshold a small squeeze pushes enough pods through their stops that their liquidation moves prices further than the squeeze did: a factor unwind. The index barely moves, because unwinding a near-neutral book sells and buys in equal size._"), mo.md('### Transition rules & equations\n\n- **Full gross → Gross cut 50%** (drawdown > cut level):  \n  `1 - equity/peak > cut_dd -> gross multiplier 0.5`  \n  where `cut_dd_pct` = drawdown that halves gross (%)\n\n- **Gross cut 50% → Full gross** (recovers inside cut level):  \n  `1 - equity/peak <= cut_dd -> multiplier back to 1`  \n  where `cut_dd_pct` = drawdown that halves gross (%)\n\n- **Gross cut 50% → Stopped out** (drawdown > stop level):  \n  `1 - equity/peak > cut_dd + stop_gap -> multiplier 0`  \n  where `stop_gap_pct` = extra drawdown to stop-out (%)\n\n- **Full gross → Stopped out** (gap through both levels in one day):  \n  `same stop rule; price impact = kappa*q/sqrt(max(|q|,0.25)), q = net crowded flow / ADV`  \n  where `stop_gap_pct` = extra drawdown to stop-out (%)\n')])
    mo.ui.tabs({"Guide": guide_view, "Simulation": _sim, "Analysis": _analysis, "Model Structure": _structure})
    return



if __name__ == '__main__':
    app.run()
