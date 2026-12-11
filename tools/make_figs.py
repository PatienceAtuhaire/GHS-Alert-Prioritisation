"""Regenerates the architecture and case-workflow figures used in the report (python tools/make_figs.py)."""
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

HERE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs", "report")     # figures are written to docs/report/fig
TEAL, DARK, INK = "#0E6B6B", "#094B4F", "#16292B"
FILLS = {"ui": (DARK, "#fff"), "svc": ("#E0F2F1", INK), "core": ("#EAF1FB", INK), "dom": ("#FFF7DD", INK), "gov": ("#E8F5E9", INK)}
EDGES = {"ui": DARK, "svc": TEAL, "core": "#1B6CA8", "dom": "#F9A825", "gov": "#2E7D32"}


def box(ax, x, y, w, h, text, kind, size=10.5, bold=False):
    """Draw a labelled rounded box on the diagram."""
    fc, tc = FILLS[kind]
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08", fc=fc, ec=EDGES[kind], lw=2))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", color=tc, fontsize=size, fontweight="bold" if bold else "normal")


def arrow(ax, a, b, dashed=False):
    """Draw an arrow (dashed for 'depends on') between two points."""
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=14, lw=1.8, color="#444",
                                 linestyle="--" if dashed else "-"))


def canvas(w, h):
    """Create an empty drawing area of the given size."""
    fig, ax = plt.subplots(figsize=(w, h))
    ax.set_xlim(0, w)
    ax.set_ylim(0, h)
    ax.axis("off")
    return fig, ax


# ---------------------------------------------------------------- architecture
fig, ax = canvas(14.4, 8.2)
box(ax, 0.3, 7.0, 13.8, 0.95, "PRESENTATION: Streamlit multipage app (grouped top navigation)\n"
    "Public: Home | How to use | Report | Check my report     Staff: first-run admin setup > sign-in > own screen", "ui", 11, True)
box(ax, 0.3, 5.35, 4.4, 1.25, "ACCOUNTS\nAdministrator created first (setup)\nAuthService: sign-in, lock-out, admin adds staff\nPBKDF2 hashes | UserRepository (ABC) | SQLite", "gov", 9.5)
box(ax, 4.9, 5.35, 4.4, 1.25, "CASE SERVICE LAYER\nCaseService (submit, perform, track)\nPermissionPolicy + CaseAction commands\nPrivacyGuard", "svc", 9.5)
box(ax, 9.5, 5.35, 4.6, 1.25, "CASE STORE\nCaseRepository (ABC)\nSqlite (default) | Json | InMemory\nAlertCase + CaseEvent history", "svc", 9.5)
box(ax, 0.3, 3.7, 6.6, 1.25, "BRIDGE\nAlertRepository (ABC)\nCsvAlertRepository (demo data) | CaseAlertRepository (live cases)", "core", 10)
box(ax, 7.5, 3.7, 6.6, 1.25, "PrioritizationEngine\ncoordinates scoring, classification, 7-1-7, ranking, audit", "core", 10.5, True)
box(ax, 0.3, 2.05, 3.3, 1.25, "AlertScoringStrategy (ABC)\nWeighted | Urgency |\nTimeliness717 (composition)", "core", 9.5)
box(ax, 3.9, 2.05, 3.0, 1.25, "PriorityClassifier\nTimeliness717 / Target717", "core", 9.5)
box(ax, 7.5, 2.05, 3.3, 1.25, "AlertAnalytics\nsummary, district, 7-1-7,\nbottlenecks, stages", "core", 9.5)
box(ax, 11.1, 2.05, 3.0, 1.25, "AuditLog\nappend-only JSONL", "gov", 9.5)
box(ax, 0.3, 0.3, 13.8, 1.2, "DOMAIN: Alert (frozen, validated) | Stage + AlertWorkflow (state machine) | Result717 | Bottleneck", "dom", 10.5, True)
arrow(ax, (2.5, 7.0), (2.5, 6.6))
arrow(ax, (7.1, 7.0), (7.1, 6.6))
arrow(ax, (9.3, 5.95), (9.5, 5.95))
arrow(ax, (5.6, 5.35), (5.6, 4.95))
arrow(ax, (6.9, 4.3), (7.5, 4.3))
arrow(ax, (10.8, 3.7), (10.8, 3.3))
arrow(ax, (9.0, 3.7), (5.2, 3.3))
arrow(ax, (12.6, 3.7), (12.6, 3.3))
arrow(ax, (7.0, 2.05), (7.0, 1.5), True)
fig.savefig(os.path.join(HERE, "fig", "arch.png"), dpi=150, bbox_inches="tight", facecolor="white")

# ---------------------------------------------------------------- case workflow
fig, ax = canvas(14.4, 5.2)
box(ax, 4.6, 3.9, 5.2, 1.0, "<<abstract>> CaseAction\nkey, label, roles, from_stages, to_stage, requires_note\navailable(role, case)  apply(...)", "dom", 10)
names = ["DeskVerify\nCALL_DESK", "DeskDismiss\nCALL_DESK", "DistrictVerify\nDISTRICT", "Escalate\nDISTRICT", "StartResponse\nDISTRICT, PHEOC", "CloseCase\nDISTRICT, PHEOC", "RecordLabResult\nLAB"]
for i, t in enumerate(names):
    x = 0.2 + i * 2.0
    box(ax, x, 2.2, 1.85, 0.95, t, "core", 9)
    arrow(ax, (x + 0.92, 3.15), (7.2, 3.9))
box(ax, 0.2, 0.3, 6.6, 1.1, "PermissionPolicy\nactions_for(role, case)  inbox(role, cases)\nthe only place that decides who may do what", "svc", 10)
box(ax, 7.6, 0.3, 6.6, 1.1, "CaseService.perform(case_id, role, action_key, note, ...)\nvalidates, applies the command, saves, audits", "svc", 10)
arrow(ax, (6.8, 0.85), (7.6, 0.85))
fig.savefig(os.path.join(HERE, "fig", "cases.png"), dpi=150, bbox_inches="tight", facecolor="white")
print("figures written")
