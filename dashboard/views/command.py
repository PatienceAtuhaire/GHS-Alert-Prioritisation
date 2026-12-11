"""Command centre: ranked alerts, 7-1-7 timeliness and score explanations (for analysts and managers).

The settings panel at the top chooses the data and the scoring method; four tabs then show the results."""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from ghs.cases import CaseAlertRepository, CaseService, Role
from ghs.domain import PIPELINE, Target717, Timeliness717
from ghs.governance import AuditLog
from ghs.prioritisation import LEVELS, AlertAnalytics, PrioritizationEngine
from ghs.repository import CsvAlertRepository
from ghs.scoring import DEFAULT_WEIGHTS, STRATEGIES, Timeliness717Scorer, WeightedRiskScorer
from ui import (
    AMBER,
    BAR_COL,
    BRAND,
    COMPONENT_HELP,
    COMPONENT_ICON,
    CRIT,
    DELAY_PLAIN,
    GREEN,
    MUTED,
    ORANGE,
    PRI,
    SOFT,
    STAGE_HELP,
    STAGE_ICON,
    TINT,
    badge,
    callout,
    chip,
    ic,
    kpi,
    plot,
    section,
    signal_icon,
    tile,
    topbar,
)

ROOT = Path(__file__).resolve().parents[2]      # project root (holds data/)


def render(service: CaseService, demo: bool = True) -> None:
    """Draw the command centre: a settings panel, then the four tabs."""
    header = st.container()          # filled once data is loaded, but drawn first so the page opens with its title
    # ------------------------------------------------------------------ sidebar (plain language)
    def sb_head(icon: str, text: str) -> None:
        """A small heading for a sidebar section."""
        st.markdown(f'<div class="sb-h">{ic(icon, 18, BRAND)}{text}</div>', unsafe_allow_html=True)


    with st.expander(":material/tune:  Settings: data source, scoring method, 7-1-7 targets, filters", expanded=False):
        sb_head("upload", "1. Your alerts")
        if demo:
            source = st.radio("Where do the alerts come from?", ["Demo data", "Live reports"], label_visibility="collapsed",
                              help="Demo data = 12 synthetic alerts. Live reports = alerts created by the community form and the work desks.")
        else:
            source = "Live reports"                                  # open mode: only what the community and staff have reported
            st.caption("Showing live reports from the community and the work desks.")
        up = st.file_uploader("Upload a CSV file", type="csv", label_visibility="collapsed",
                              help="Needs columns: alert_id, district, signal_type, cases, notification_hours, severity, spread, vulnerability, "
                                   "verification, days_to_detect. Optional: days_to_respond, stage, region. Bad rows are listed, never silently dropped. "
                                   "Leave empty to use the live reports.")
        if demo:
            st.caption("No file? The demo data (12 synthetic alerts) is used.")
        sb_head("gauge", "2. How to score")
        name = st.selectbox("Scoring method", list(STRATEGIES), label_visibility="collapsed",
                            help="Weighted = balanced risk. Urgency = quick triage by severity, cases and delay. "
                                 "Risk + 7-1-7 = adds points for every missed target.")
        st.caption(STRATEGIES[name]().describe())
        # start with the standard weights; the user may change them below
        weights = dict(DEFAULT_WEIGHTS)
        if name in ("Weighted Risk Score", "Risk + 7-1-7 Escalation"):
            if st.toggle("Change how much each factor counts"):
                raw = {k: st.slider(k, 0, 100, int(v * 100), 5) for k, v in DEFAULT_WEIGHTS.items()}
                tot = sum(raw.values())
                # the weights must add up to exactly 100%
                if tot == 100:
                    weights = {k: v / 100 for k, v in raw.items()}
                else:
                    st.error(f"The factors add up to {tot}%. They must add up to 100%. Using the standard values.")
        sb_head("target", "3. 7-1-7 targets")
        t_det = st.number_input("Find it within (days)", 1, 30, 7, help="Time from the threat starting to detecting it. Global target: 7 days.")
        t_not = st.number_input("Report it within (hours)", 1, 168, 24, help="Time from detection to telling health authorities. Global target: 1 day (24 hours).")
        t_res = st.number_input("Respond within (days)", 1, 30, 7, help="Time from reporting to finishing the early response. Global target: 7 days.")
        sb_head("funnel", "4. What to show")
        levels = st.multiselect("Priority levels", LEVELS, default=list(LEVELS), label_visibility="collapsed",
                                help="Choose which priority levels appear in the queue and charts.")

    # ------------------------------------------------------------------ logic wiring
    audit = AuditLog(str(ROOT / "data" / "audit_log.jsonl"))
    try:
        # choose where the alerts come from: an uploaded file, live reports, or the demo file
        if up:
            report = CsvAlertRepository(up).load()
        elif source == "Live reports":
            report = CaseAlertRepository(service).load()
        else:
            report = CsvAlertRepository(str(ROOT / "data" / "alerts.csv")).load()
    except Exception as exc:
        st.error(f"Could not load alerts: {exc}")
        st.stop()

    if not report.alerts:
        with header:
            topbar("Command centre", "Which health alerts need attention first, and are we fast enough?", active=Role.ANALYST)
        callout("info", "No scored alerts yet", "Live reports appear here after the call desk has checked them and given a first assessment. "
                "Start with Public > Report a concern." + (" Or choose Demo data in the settings." if demo else ""))
        return

    # pick the scoring strategy by name; the engine below works with any of them
    strategy = (WeightedRiskScorer(weights) if name == "Weighted Risk Score"
                else Timeliness717Scorer(WeightedRiskScorer(weights)) if name == "Risk + 7-1-7 Escalation"
                else STRATEGIES[name]())
    # the engine scores, classifies and checks 7-1-7 for every alert
    engine = PrioritizationEngine(strategy, timeliness=Timeliness717(Target717(t_det, t_not, t_res)), audit=audit)
    # one table of all alerts, most urgent first
    ranked = engine.rank(report.alerts)
    # the user's filter hides some priority levels in the lists and charts
    view = ranked[ranked["priority"].isin(levels)]
    # summary numbers and 7-1-7 percentages are worked out from the ranked table
    an = AlertAnalytics(ranked)
    S, C = an.summary(), an.compliance_717()

    # ------------------------------------------------------------------ header
    with header:
        topbar("Command centre", "Which health alerts need attention first, and are we fast enough?",
               [("gauge", strategy.name()), ("bell", f"{S['total']} alerts"), ("globe", "Live reports" if source == "Live reports" else "Demo data")],
               active=Role.ANALYST)

    # rows that could not be used are listed, never silently dropped
    if report.errors:
        with st.expander(f"{report.rejected} row(s) could not be used (click to see why)"):
            for e in report.errors:
                st.write("•", e)

    tabs = st.tabs([":material/dashboard:  Overview", ":material/format_list_numbered:  Alert queue", ":material/timer:  7-1-7 timeliness", ":material/query_stats:  Why this score?"])

    # ================================================================== OVERVIEW
    with tabs[0]:
        section("globe", "Overview", "The big picture at a glance")
        cols = st.columns(3) + st.columns(3)
        items =[("bell", "All alerts", S["total"], "received", None, BRAND),
                 ("alert", "Critical", S["critical"], "act now", "Critical", CRIT),
                 ("arrow-up", "High", S["high"], "review soon", "High", ORANGE),
                 ("gauge", "Average score", f'{S["mean_score"]:.1f}', "out of 100", None, "#1565C0"),
                 ("clock", "Average delay", f'{S["mean_delay"]:.0f} h', f"to report (goal: {t_not} h)", None, "#6A1B9A"),
                 ("check-circle", "All 3 targets met", f'{C["all"]:.0f}%', f'of {C["closed"]} finished alerts', None, GREEN)]
        for col, (i_, l_, v_, s_, lv_, ac_) in zip(cols, items, strict=False):
            col.markdown(kpi(i_, l_, str(v_), s_, lv_, ac_), unsafe_allow_html=True)

        st.markdown('<div style="height:10px"></div>', unsafe_allow_html=True)
        lg = "".join(f'<div class="lg" style="background:{PRI[lvl][1]};border-color:{PRI[lvl][2]};color:{PRI[lvl][0]}">{ic(PRI[lvl][3], 22, PRI[lvl][0], 2.4)}'
                     f'<div><b>{lvl}: {rng}</b><span>{PRI[lvl][4]}</span></div></div>'
                     for lvl, rng in (("Critical", "80-100"), ("High", "60-79"), ("Moderate", "40-59"), ("Low", "below 40")))
        st.markdown(f'<div class="legend">{lg}</div>', unsafe_allow_html=True)

        a, b = st.columns([1, 1.5])
        with a:
            section("bar", "How urgent are the alerts?", "Number of alerts at each priority", "#FFF3E0", ORANGE)
            d = an.priority_distribution()
            fig = go.Figure(go.Bar(x=d["priority"], y=d["alerts"], marker_color=[BAR_COL[p] for p in d["priority"]],
                                   text=d["alerts"], textposition="outside"))
            fig.update_yaxes(title="", dtick=1); fig.update_xaxes(title="")
            st.plotly_chart(plot(fig, 300), width="stretch")
        with b:
            section("pin", "Which districts are most at risk?", "Average score per district (higher = more urgent)", "#E3F2FD", "#1565C0")
            dd = an.by_district().sort_values("mean_score")
            colr = [BAR_COL["Critical"] if s >= 80 else BAR_COL["High"] if s >= 60 else BAR_COL["Moderate"] if s >= 40 else BAR_COL["Low"]
                    for s in dd["mean_score"]]
            fig = go.Figure(go.Bar(x=dd["mean_score"], y=dd["district"], orientation="h", text=dd["mean_score"].round(1),
                                   textposition="outside", marker_color=colr))
            fig.update_xaxes(range=[0, 105], title=""); fig.update_yaxes(title="")
            st.plotly_chart(plot(fig, 300), width="stretch")

        section("siren", "Where is each alert in the response?", "Alerts move from left to right until they are closed", "#F3E5F5", "#6A1B9A")
        sc_ = an.stage_counts().set_index("stage")["alerts"]
        html = "".join(
            f'<div class="step{" on" if sc_[s_.value] else ""}">'
            f'{tile(STAGE_ICON[s_.value], TINT if sc_[s_.value] else SOFT, BRAND if sc_[s_.value] else MUTED, 38)}'
            f'<div class="n">{sc_[s_.value]}</div><div class="t">{s_.value}</div><div class="h">{STAGE_HELP[s_.value]}</div></div>'
            for s_ in PIPELINE)
        st.markdown(f'<div class="steps">{html}</div>', unsafe_allow_html=True)
        wl = an.open_critical()
        if len(wl):
            items_ = ", ".join(f"<b>{r.alert_id}</b> {r.district} ({r.priority})" for r in wl.itertuples())
            st.markdown(f'<div class="watch">{ic("alert", 22, "#C62828")}<div><b>Needs escalation:</b> {len(wl)} urgent alert(s) '
                        f'have not reached the regional emergency centre yet: {items_}</div></div>', unsafe_allow_html=True)
        else:
            st.markdown(f'<div class="ok-note">{ic("check-circle", 22, GREEN)}<div><b>Nothing waiting:</b> every Critical or High alert '
                        f'has already been escalated.</div></div>', unsafe_allow_html=True)
        st.markdown(f'<div class="disc">{ic("info", 22, "#8A6100")}<div>This tool <b>helps people decide</b>. A score is not a diagnosis, '
                    f'and it must not by itself trigger an outbreak declaration or medical action. Demo data are synthetic.</div></div>',
                    unsafe_allow_html=True)

    # ================================================================== QUEUE
    with tabs[1]:
        section("list", "Alert queue", "Most urgent first. Work from the top down.")
        if view.empty:
            st.info("No alerts match the chosen priority levels.")
        rows = ""
        for _, r in view.iterrows():
            col = BAR_COL[r["priority"]]
            dl, dc = DELAY_PLAIN.get(r["bottleneck"], (r["bottleneck"], MUTED))
            region = f' <span style="color:{MUTED}">({r["region"]})</span>' if r["region"] else ""
            rows += (f'<tr><td><span class="rank">{r["rank"]}</span></td>'
                     f'<td><div class="sig">{tile(signal_icon(r["signal_type"]), TINT, BRAND, 34)}<div><b>{r["signal_type"]}</b>'
                     f'<div style="color:{MUTED};font-size:.76rem">{r["alert_id"]} · {r["cases"]} cases</div></div></div></td>'
                     f'<td>{r["district"]}{region}</td><td>{chip(r["stage"], MUTED)}</td>'
                     f'<td><span class="bar"><i style="width:{r["score"]}%;background:{col}"></i></span><b>{r["score"]:.1f}</b></td>'
                     f'<td>{badge(r["priority"])}</td><td>{chip(dl, dc)}</td></tr>')
        st.markdown(f'<div class="card"><table class="queue"><tr><th>#</th><th>Alert</th><th>District</th><th>Stage</th><th>Score</th>'
                    f'<th>Priority</th><th>Speed</th></tr>{rows}</table></div>', unsafe_allow_html=True)
        st.write("")
        st.download_button("Download this list (CSV)", view.to_csv(index=False).encode(), "ranked_alerts.csv", "text/csv",
                           icon=":material/download:")

    # ================================================================== 7-1-7
    with tabs[2]:
        section("target", "7-1-7: are we fast enough?", "A global yardstick for stopping outbreaks early. Each step has a time limit.")

        def ring(p: float) -> str:
            """A circular gauge for a percentage, green when good, amber or red when low."""
            c = GREEN if p >= 80 else AMBER if p >= 50 else "#C62828"
            return f'<div class="ring" style="--p:{p};--c:{c}"><span>{p:.0f}%</span></div>'

        gates = [("1", "Find it", f"within {t_det} days", "of the threat starting", C["detect"], "of alerts found in time"),
                 ("2", "Report it", f"within {t_not} hours", "of finding it", C["notify"], "of alerts reported in time"),
                 ("3", "Respond to it", f"within {t_res} days", "of reporting it", C["respond"],
                  f'of finished responses on time ({C["closed"]} finished)')]
        html = "".join(f'<div class="gate">{ring(p)}<div><div class="gn">Step {n}</div><div class="gt">{t} {w}</div>'
                       f'<div class="gs">{u}</div><div class="gs"><b>{p:.0f}%</b> {lab}</div></div></div>'
                       for n, t, w, u, p, lab in gates)
        st.markdown(f'<div class="gates">{html}</div>', unsafe_allow_html=True)

        bn = an.bottlenecks()
        late = bn[~bn["bottleneck"].isin(["None - all targets met", "Response pending"])]
        if len(late):
            top = late.iloc[0]; nm = DELAY_PLAIN.get(top["bottleneck"], (top["bottleneck"],))[0]
            n_ = int(top["alerts"])
            st.markdown(f'<div class="watch" style="background:#FFF3E0;border-color:#FFD3A1;border-left-color:{ORANGE};color:#7a4300">'
                        f'{ic("clock", 22, ORANGE)}<div><b>Biggest slowdown:</b> {nm.lower()} ({n_} alert{"s" if n_ != 1 else ""}). '
                        f'That is the best place to improve first.</div></div>', unsafe_allow_html=True)

        a, b = st.columns(2)
        with a:
            section("activity", "What slows us down?", "How the alerts did on speed", "#FFF3E0", ORANGE)
            labs = [DELAY_PLAIN.get(x, (x, MUTED))[0] for x in bn["bottleneck"]]
            cols_ = [DELAY_PLAIN.get(x, (x, MUTED))[1] for x in bn["bottleneck"]]
            fig = go.Figure(go.Pie(labels=labs, values=bn["alerts"], hole=.6, marker=dict(colors=cols_), textinfo="value"))
            st.plotly_chart(plot(fig, 290), width="stretch")
        with b:
            section("clock", "Time taken, alert by alert", "Days spent at each step", "#E3F2FD", "#1565C0")
            d = ranked.sort_values("days_to_detect")
            fig = go.Figure()
            fig.add_bar(x=d["alert_id"], y=d["days_to_detect"], name="Finding it", marker_color="#1565C0")
            fig.add_bar(x=d["alert_id"], y=d["notification_hours"] / 24, name="Reporting it", marker_color=ORANGE)
            fig.add_bar(x=d["alert_id"], y=d["days_to_respond"].fillna(0), name="Responding", marker_color=GREEN)
            fig.update_layout(barmode="stack"); fig.update_yaxes(title="days")
            st.plotly_chart(plot(fig, 290), width="stretch")

        section("list", "Scorecard", "Green tick = on time. Red cross = too slow.", "#E8F5E9", GREEN)

        def mark(v) -> str:
            """A tick, cross or 'waiting' marker for one 7-1-7 result."""
            if v is None or pd.isna(v):
                return '<span class="ico-wait">waiting…</span>'
            if v:
                return f'<span class="ico-ok">{ic("check", 15, GREEN, 3)}on time</span>'
            return f'<span class="ico-no">{ic("x", 15, "#C62828", 3)}late</span>'

        rows = "".join(
            f'<tr><td><b>{r.alert_id}</b></td><td>{r.district}</td><td>{r.days_to_detect:.0f} d &nbsp;{mark(r.detect_met)}</td>'
            f'<td>{r.notification_hours:.0f} h &nbsp;{mark(r.notify_met)}</td>'
            f'<td>{"-" if pd.isna(r.days_to_respond) else format(r.days_to_respond, ".0f") + " d"} &nbsp;{mark(r.respond_met)}</td></tr>'
            for r in ranked.sort_values("alert_id").itertuples())
        st.markdown(f'<div class="card"><table class="queue"><tr><th>Alert</th><th>District</th><th>1. Find it</th><th>2. Report it</th>'
                    f'<th>3. Respond</th></tr>{rows}</table></div>', unsafe_allow_html=True)

    # ================================================================== EXPLAINER
    with tabs[3]:
        section("search", "Why did this alert get its score?", "Pick an alert to see what pushed the score up")
        pick = st.selectbox("Choose an alert", [a.alert_id for a in report.alerts] or ["-"], label_visibility="collapsed")
        al = next((a for a in report.alerts if a.alert_id == pick), None)
        if al:
            parts = engine.explain(al)
            sc = strategy.score(al)
            row = ranked.loc[ranked.alert_id == pick].iloc[0]
            lv = row["priority"]; c_, bg_, bd_, _, meaning = PRI[lv]
            where = f"{al.district}" + (f" · {al.region}" if al.region else "")
            st.markdown(
                f'<div class="score-card" style="background:{bg_};border-color:{bd_}">{tile(signal_icon(al.signal_type), "#fff", c_, 64)}'
                f'<div style="flex:1;min-width:200px"><div style="font-weight:900;font-size:1.25rem">{al.signal_type}</div>'
                f'<div style="color:{MUTED}">{where} · {al.cases} cases · stage: <b>{row["stage"]}</b></div>'
                f'<div style="margin-top:8px">{badge(lv)} &nbsp; <b style="color:{c_}">{meaning}</b></div></div>'
                f'<div style="text-align:center"><div class="big" style="color:{c_}">{sc:.1f}</div>'
                f'<div style="color:{MUTED};font-size:.8rem">score out of 100</div>'
                f'<div style="color:{MUTED};font-size:.8rem">Rank #{row["rank"]} of {len(ranked)}</div></div></div>', unsafe_allow_html=True)
            total = sum(parts.values()) or 1
            cards = ""
            for k, v in parts.items():
                cards += (f'<div class="comp">{tile(COMPONENT_ICON.get(k, "gauge"), TINT, BRAND, 38)}<div class="ct">{k}</div>'
                          f'<div class="ch">{COMPONENT_HELP.get(k, "")}</div>'
                          f'<div class="cp">+{v:.1f} <span style="font-size:.8rem;color:{MUTED};font-weight:700">points</span></div>'
                          f'<div class="pbar"><i style="width:{min(100, v / total * 100):.0f}%"></i></div>'
                          f'<div style="font-size:.72rem;color:{MUTED};margin-top:3px">{v / total * 100:.0f}% of the score</div></div>')
            st.markdown('<div style="height:12px"></div>', unsafe_allow_html=True)
            st.markdown(f'<div class="comp-grid">{cards}</div>', unsafe_allow_html=True)
            st.caption(strategy.describe())
