"""
Moduł analizy płynności finansowej.

Wskaźniki:
- Wskaźnik bieżącej płynności (Current Ratio)
- Wskaźnik szybkiej płynności (Quick Ratio)
- Wskaźnik gotówkowy (Cash Ratio)
- Kapitał obrotowy netto (PLN)
- Cykl konwersji gotówki: DSO, DIO, DPO, CCC
"""

import pandas as pd


def compute(report):
    """Liczy wskaźniki płynności dla obiektu EMISReport."""
    ca = report.current_assets()
    inv = report.inventory().fillna(0)
    rec = report.receivables_short().fillna(0)
    cash = report.cash().fillna(0) + report.short_term_financial_assets().fillna(0)
    stl = report.short_term_liabilities()
    rev = report.revenue()
    cogs = report.cogs().abs()
    payables = report.trade_payables().fillna(0)
    wc = report.working_capital()

    # Wskaźniki podstawowe
    current_ratio = ca / stl
    quick_ratio = (ca - inv) / stl
    cash_ratio = cash / stl

    # Cykl konwersji gotówki (w dniach)
    dso = (rec / rev) * 365  # Days Sales Outstanding
    dio = (inv / cogs) * 365  # Days Inventory Outstanding
    dpo = (payables / cogs) * 365  # Days Payables Outstanding
    ccc = dso + dio - dpo  # Cash Conversion Cycle

    df = pd.DataFrame(
        {
            "Wskaźnik bieżącej płynności (CR)": current_ratio,
            "Wskaźnik szybkiej płynności (QR)": quick_ratio,
            "Wskaźnik gotówkowy (Cash Ratio)": cash_ratio,
            "Kapitał obrotowy netto (tys. PLN)": wc,
            "DSO – cykl należności (dni)": dso,
            "DIO – cykl zapasów (dni)": dio,
            "DPO – cykl zobowiązań (dni)": dpo,
            "CCC – cykl konwersji gotówki (dni)": ccc,
        }
    )
    return df.T  # wskaźniki w wierszach, lata w kolumnach


# Progi referencyjne według literatury (Sierpińska, Wędzki, Bednarski)
THRESHOLDS = {
    "Wskaźnik bieżącej płynności (CR)": {
        "low": 1.2, "high": 2.0,
        "comment_ok": "Płynność bieżąca w normie (1,2–2,0).",
        "comment_low": "CR poniżej 1,2 – zagrożenie płynności krótkoterminowej.",
        "comment_high": "CR powyżej 2,0 – nadpłynność, możliwe nieefektywne zarządzanie aktywami obrotowymi.",
    },
    "Wskaźnik szybkiej płynności (QR)": {
        "low": 0.8, "high": 1.2,
        "comment_ok": "Płynność szybka w normie (0,8–1,2).",
        "comment_low": "QR poniżej 0,8 – ryzyko trudności z bieżącą obsługą zobowiązań.",
        "comment_high": "QR powyżej 1,2 – wysokie rezerwy płynnych aktywów.",
    },
    "Wskaźnik gotówkowy (Cash Ratio)": {
        "low": 0.1, "high": 0.2,
        "comment_ok": "Wskaźnik gotówkowy w normie (0,1–0,2).",
        "comment_low": "Niski poziom gotówki względem zobowiązań krótkoterminowych.",
        "comment_high": "Bardzo wysoki poziom gotówki – warto rozważyć inwestowanie nadwyżek.",
    },
}


def assess(df_metrics):
    """Generuje ocenę słowną najnowszego roku."""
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
        elif v > thr["high"]:
            status = "⚠️"
            comment = thr["comment_high"]
        else:
            status = "✅"
            comment = thr["comment_ok"]
        comments.append({"Wskaźnik": name, "Wartość": round(v, 2), "Ocena": status, "Komentarz": comment})
    return comments
