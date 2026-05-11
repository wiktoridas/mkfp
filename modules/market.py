"""
Moduł analizy pozycji rynkowej.

Obejmuje:
- Dynamikę przychodów (rok do roku, CAGR)
- Dynamikę zysku netto i EBITDA
- Rotację aktywów (Total Asset Turnover)
- Produktywność kapitału własnego
- Stopę wzrostu zrównoważonego (SGR)
"""

import pandas as pd
import numpy as np


def compute(report):
    rev = report.revenue()
    ni = report.net_profit()
    ebitda = report.ebitda()
    ta = report.total_assets()
    eq = report.total_equity()

    # Dynamika rok do roku (lata posortowane: 2024, 2023, 2022, 2021, 2020 → liczymy 2024/2023 itd.)
    years = list(rev.index)
    rev_yoy = pd.Series(index=years, dtype=float)
    ni_yoy = pd.Series(index=years, dtype=float)
    ebitda_yoy = pd.Series(index=years, dtype=float)

    for i in range(len(years) - 1):
        cur, prev = years[i], years[i + 1]
        if rev[prev] and rev[prev] != 0:
            rev_yoy[cur] = rev[cur] / rev[prev] - 1
        if ni[prev] and ni[prev] != 0:
            ni_yoy[cur] = ni[cur] / ni[prev] - 1
        if ebitda[prev] and ebitda[prev] != 0:
            ebitda_yoy[cur] = ebitda[cur] / ebitda[prev] - 1

    # Rotacja aktywów i produktywność
    asset_turnover = rev / ta
    equity_turnover = rev / eq

    # CAGR przychodów dla całego okresu
    n = len(years) - 1
    first_year = years[-1]
    last_year = years[0]
    cagr_value = np.nan
    if rev[first_year] and rev[first_year] > 0 and rev[last_year] > 0:
        cagr_value = (rev[last_year] / rev[first_year]) ** (1 / n) - 1

    df = pd.DataFrame(
        {
            "Dynamika przychodów (YoY)": rev_yoy,
            "Dynamika EBITDA (YoY)": ebitda_yoy,
            "Dynamika zysku netto (YoY)": ni_yoy,
            "Rotacja aktywów (TAT)": asset_turnover,
            "Rotacja kapitału własnego": equity_turnover,
        }
    )
    df_T = df.T
    # Dodajemy CAGR jako osobny wiersz w pierwszej kolumnie (najnowszy rok)
    cagr_row = pd.Series([cagr_value] + [np.nan] * (len(years) - 1), index=years)
    df_T.loc[f"CAGR przychodów {first_year}–{last_year}"] = cagr_row
    return df_T


def compare(reports: dict):
    """Porównanie spółek – udział w przychodach łącznych grupy."""
    rows = []
    total_rev_by_year = None
    for name, r in reports.items():
        rev = r.revenue()
        if total_rev_by_year is None:
            total_rev_by_year = rev.copy() * 0
        total_rev_by_year = total_rev_by_year.add(rev, fill_value=0)

    for name, r in reports.items():
        share = r.revenue() / total_rev_by_year
        rows.append(share.rename(name))
    return pd.DataFrame(rows)


def assess(df_metrics):
    if df_metrics.empty:
        return []
    latest = df_metrics.columns[0]
    comments = []
    if "Dynamika przychodów (YoY)" in df_metrics.index:
        v = df_metrics.loc["Dynamika przychodów (YoY)", latest]
        if pd.notna(v):
            if v > 0.05:
                comments.append({"Wskaźnik": "Dynamika przychodów", "Wartość": f"{v*100:.1f}%",
                                 "Ocena": "✅", "Komentarz": "Solidny wzrost przychodów."})
            elif v > 0:
                comments.append({"Wskaźnik": "Dynamika przychodów", "Wartość": f"{v*100:.1f}%",
                                 "Ocena": "⚠️", "Komentarz": "Umiarkowany wzrost – warto monitorować."})
            else:
                comments.append({"Wskaźnik": "Dynamika przychodów", "Wartość": f"{v*100:.1f}%",
                                 "Ocena": "❌", "Komentarz": "Spadek przychodów rok do roku."})
    return comments
