"""
Moduł analizy rentowności.

Wskaźniki:
- Marża brutto (Gross Margin)
- Marża operacyjna (Operating Margin)
- Marża EBITDA
- Marża netto (ROS)
- ROA (Return on Assets)
- ROE (Return on Equity)
- Dekompozycja DuPont: ROE = marża netto × rotacja aktywów × dźwignia
"""

import pandas as pd


def compute(report):
    rev = report.revenue()
    gp = report.gross_profit()
    op = report.operating_profit()
    ebitda = report.ebitda()
    ni = report.net_profit()
    ta = report.total_assets()
    eq = report.total_equity()

    gross_margin = gp / rev
    operating_margin = op / rev
    ebitda_margin = ebitda / rev
    net_margin = ni / rev  # = ROS
    roa = ni / ta
    roe = ni / eq

    # DuPont – trzyczynnikowy
    asset_turnover = rev / ta
    equity_multiplier = ta / eq
    roe_dupont = net_margin * asset_turnover * equity_multiplier

    df = pd.DataFrame(
        {
            "Marża brutto ze sprzedaży": gross_margin,
            "Marża operacyjna": operating_margin,
            "Marża EBITDA": ebitda_margin,
            "Marża netto (ROS)": net_margin,
            "ROA – rentowność aktywów": roa,
            "ROE – rentowność kapitału własnego": roe,
            "DuPont: rotacja aktywów (TAT)": asset_turnover,
            "DuPont: mnożnik kapitałowy (EM)": equity_multiplier,
            "DuPont: ROE (kontrola)": roe_dupont,
        }
    )
    return df.T


THRESHOLDS = {
    "Marża netto (ROS)": {
        "low": 0.02, "high": None,
        "comment_ok": "Dodatnia marża netto – spółka generuje zysk.",
        "comment_low": "Marża netto poniżej 2% – niska rentowność sprzedaży lub strata.",
        "comment_high": "",
    },
    "ROA – rentowność aktywów": {
        "low": 0.03, "high": None,
        "comment_ok": "ROA powyżej 3% – aktywa pracują efektywnie.",
        "comment_low": "ROA poniżej 3% – niska efektywność wykorzystania aktywów.",
        "comment_high": "",
    },
    "ROE – rentowność kapitału własnego": {
        "low": 0.05, "high": None,
        "comment_ok": "ROE powyżej 5% – satysfakcjonujący zwrot dla akcjonariuszy.",
        "comment_low": "ROE poniżej 5% – niska atrakcyjność dla inwestorów kapitałowych.",
        "comment_high": "",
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
        else:
            status = "✅"
            comment = thr["comment_ok"]
        comments.append({"Wskaźnik": name, "Wartość": f"{v*100:.2f}%", "Ocena": status, "Komentarz": comment})
    return comments
