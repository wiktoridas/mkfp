"""
Moduł analizy sytuacji majątkowo-kapitałowej.

Obejmuje:
- Strukturę aktywów (udział aktywów trwałych i obrotowych)
- Strukturę pasywów (udział kapitału własnego i zobowiązań)
- Złotą i srebrną regułę bilansową
- Wskaźniki zadłużenia: ogólnego, kapitału własnego, D/E
- Pokrycie odsetek (Interest Coverage)
"""

import pandas as pd


def compute(report):
    ta = report.total_assets()
    fa = report.fixed_assets()
    ca = report.current_assets()
    eq = report.total_equity()
    tl = report.total_liabilities()
    ltl = report.long_term_liabilities()
    stl = report.short_term_liabilities()
    op = report.operating_profit()
    int_cost = report.financial_costs()

    # Struktura
    fa_share = fa / ta
    ca_share = ca / ta
    eq_share = eq / ta
    liab_share = tl / ta

    # Reguły bilansowe
    # Złota: kapitał własny powinien pokrywać aktywa trwałe (KW / AT >= 1)
    golden_rule = eq / fa
    # Srebrna: kapitał stały (KW + zob. długoterminowe) powinien pokrywać aktywa trwałe
    silver_rule = (eq + ltl) / fa

    # Zadłużenie
    debt_ratio = tl / ta  # ogólne zadłużenie
    debt_to_equity = tl / eq
    lt_debt_share = ltl / tl

    # Pokrycie odsetek
    interest_coverage = op / int_cost.replace(0, pd.NA)

    df = pd.DataFrame(
        {
            "Udział aktywów trwałych w aktywach": fa_share,
            "Udział aktywów obrotowych w aktywach": ca_share,
            "Udział kapitału własnego w pasywach": eq_share,
            "Udział zobowiązań w pasywach": liab_share,
            "Złota reguła bilansowa (KW / AT)": golden_rule,
            "Srebrna reguła bilansowa ((KW + ZD) / AT)": silver_rule,
            "Wskaźnik ogólnego zadłużenia": debt_ratio,
            "Wskaźnik zadłużenia kapitału własnego (D/E)": debt_to_equity,
            "Udział zob. długoterminowych w zobow.": lt_debt_share,
            "Wskaźnik pokrycia odsetek (EBIT / odsetki)": interest_coverage,
        }
    )
    return df.T


THRESHOLDS = {
    "Złota reguła bilansowa (KW / AT)": {
        "low": 1.0, "high": None,
        "comment_ok": "Złota reguła spełniona – kapitał własny pokrywa aktywa trwałe.",
        "comment_low": "Złota reguła niespełniona – aktywa trwałe nie są w pełni finansowane kapitałem własnym.",
        "comment_high": "",
    },
    "Srebrna reguła bilansowa ((KW + ZD) / AT)": {
        "low": 1.0, "high": None,
        "comment_ok": "Srebrna reguła spełniona – kapitał stały pokrywa aktywa trwałe.",
        "comment_low": "Srebrna reguła NIE spełniona – aktywa trwałe finansowane częściowo zob. krótkoterminowymi (ryzyko!).",
        "comment_high": "",
    },
    "Wskaźnik ogólnego zadłużenia": {
        "low": 0.3, "high": 0.6,
        "comment_ok": "Poziom zadłużenia w bezpiecznym przedziale (30–60%).",
        "comment_low": "Bardzo niskie zadłużenie – możliwe niewykorzystanie efektu dźwigni finansowej.",
        "comment_high": "Wysokie zadłużenie – wzrost ryzyka finansowego.",
    },
}


def assess(df_metrics):
    if df_metrics.empty:
        return []
    latest_year = df_metrics.columns[0]
    comments = []
    for name, thr in THRESHOLDS.items():
        if name not in df_metrics.index:
            continue
        v = df_metrics.loc[name, latest_year]
        if pd.isna(v):
            continue
        if v < thr["low"]:
            status = "❌"
            comment = thr["comment_low"]
        elif thr["high"] is not None and v > thr["high"]:
            status = "⚠️"
            comment = thr["comment_high"]
        else:
            status = "✅"
            comment = thr["comment_ok"]
        comments.append({"Wskaźnik": name, "Wartość": round(float(v), 2), "Ocena": status, "Komentarz": comment})
    return comments
