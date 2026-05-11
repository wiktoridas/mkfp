"""
Moduł predykcji upadłości – wielomodelowa analiza dyskryminacyjna.

Zaimplementowane modele:
1. Altman Z'' (1995) – dla rynków wschodzących, dla firm nienotowanych na NYSE
2. Model Mączyńskiej (INE PAN, 2004) – polski model 7-zmiennowy
3. Model Hołdy (2001) – polski model 5-zmiennowy

UWAGA: We wzorach przyjęto powszechnie stosowaną w literaturze interpretację
zmiennych – w pracy projektowej należy w dokumentacji podać dokładne źródło
(Sierpińska, Wędzki, Mączyńska 2004, Hołda 2001) i ewentualnie zaktualizować
konkretne wartości progowe / współczynniki, jeśli prowadzący wymaga innej
publikacji jako referencji.
"""

import pandas as pd


# ============================================================================
# ALTMAN Z'' SCORE (Emerging Markets, dla firm nienotowanych)
# ============================================================================
# Z'' = 6,56*X1 + 3,26*X2 + 6,72*X3 + 1,05*X4
# X1 = kapitał obrotowy netto / aktywa ogółem
# X2 = zyski zatrzymane / aktywa ogółem
# X3 = EBIT / aktywa ogółem
# X4 = kapitał własny / zobowiązania ogółem
#
# Strefy:
# Z'' > 2,60 – „bezpieczna" (safe zone)
# 1,10 < Z'' <= 2,60 – „szara" (grey zone)
# Z'' <= 1,10 – „zagrożenia" (distress zone)

def altman_z_double_prime(report):
    wc = report.working_capital()
    ta = report.total_assets()
    # Zyski zatrzymane – jeśli pozycja niedostępna, używamy aproksymacji
    # (kapitał własny – wyemitowany kapitał) jako proxy
    re = report.get("Zyski Zatrzymane")
    if re.isna().all():
        issued = report.get("Wyemitowany Kapitał").fillna(0)
        re = report.total_equity() - issued
    ebit = report.operating_profit()
    eq = report.total_equity()
    tl = report.total_liabilities()

    x1 = wc / ta
    x2 = re / ta
    x3 = ebit / ta
    x4 = eq / tl

    z = 6.56 * x1 + 3.26 * x2 + 6.72 * x3 + 1.05 * x4

    df = pd.DataFrame({
        "X1 (KON / A)": x1,
        "X2 (Zatrz. zysk / A)": x2,
        "X3 (EBIT / A)": x3,
        "X4 (KW / Zob.)": x4,
        "Z'' (Altman)": z,
    }).T
    return df


def altman_interpret(z):
    if pd.isna(z):
        return ("brak danych", "—")
    if z > 2.60:
        return ("bezpieczna", "✅")
    if z > 1.10:
        return ("szara (niepewność)", "⚠️")
    return ("zagrożenia upadłością", "❌")


# ============================================================================
# MODEL MĄCZYŃSKIEJ (INE PAN, 2004) – siedmiozmiennowy
# ============================================================================
# Z = 9,498*X1 + 3,566*X2 + 2,903*X3 + 0,452*X4 - 1,498
# X1 = wynik operacyjny / aktywa
# X2 = kapitał własny / aktywa
# X3 = (wynik finansowy netto + amortyzacja) / zobowiązania
# X4 = aktywa obrotowe / zobowiązania krótkoterminowe
#
# Z > 0 – brak zagrożenia
# Z <= 0 – zagrożenie upadłością

def maczynska(report):
    op = report.operating_profit()
    ta = report.total_assets()
    eq = report.total_equity()
    ni = report.net_profit()
    da = report.depreciation()
    tl = report.total_liabilities()
    ca = report.current_assets()
    stl = report.short_term_liabilities()

    x1 = op / ta
    x2 = eq / ta
    x3 = (ni + da) / tl
    x4 = ca / stl

    z = 9.498 * x1 + 3.566 * x2 + 2.903 * x3 + 0.452 * x4 - 1.498

    df = pd.DataFrame({
        "X1 (EBIT / A)": x1,
        "X2 (KW / A)": x2,
        "X3 ((NI + Am) / Zob.)": x3,
        "X4 (AO / ZK)": x4,
        "Z (Mączyńska)": z,
    }).T
    return df


def maczynska_interpret(z):
    if pd.isna(z):
        return ("brak danych", "—")
    if z > 0:
        return ("brak zagrożenia", "✅")
    return ("zagrożenie upadłością", "❌")


# ============================================================================
# MODEL HOŁDY (2001) – pięciozmiennowy
# ============================================================================
# Z = 0,605 + 0,681*X1 - 0,0196*X2 + 0,00969*X3 + 0,000672*X4 + 0,157*X5
# X1 = aktywa obrotowe / zobowiązania krótkoterminowe (CR)
# X2 = (zobowiązania / aktywa) * 100
# X3 = (przychody / aktywa) * 100
# X4 = (zysk netto / aktywa) * 100
# X5 = zobowiązania / koszty (operacyjne) – proxy
#
# Z >= 0 – brak zagrożenia
# Z < 0 – zagrożenie upadłością

def holda(report):
    ca = report.current_assets()
    stl = report.short_term_liabilities()
    tl = report.total_liabilities()
    ta = report.total_assets()
    rev = report.revenue()
    ni = report.net_profit()
    cogs = report.cogs().abs()
    sell = report.get("Koszty sprzedaży").abs().fillna(0)
    adm = report.get("Koszty administracyjne").abs().fillna(0)
    op_costs = cogs + sell + adm

    x1 = ca / stl
    x2 = (tl / ta) * 100
    x3 = (rev / ta) * 100
    x4 = (ni / ta) * 100
    x5 = tl / op_costs.replace(0, pd.NA)

    z = 0.605 + 0.681 * x1 - 0.0196 * x2 + 0.00969 * x3 + 0.000672 * x4 + 0.157 * x5

    df = pd.DataFrame({
        "X1 (CR)": x1,
        "X2 (Zob./A × 100)": x2,
        "X3 (Sprz./A × 100)": x3,
        "X4 (NI/A × 100)": x4,
        "X5 (Zob./Koszty op.)": x5,
        "Z (Hołda)": z,
    }).T
    return df


def holda_interpret(z):
    if pd.isna(z):
        return ("brak danych", "—")
    if z >= 0:
        return ("brak zagrożenia", "✅")
    return ("zagrożenie upadłością", "❌")


# ============================================================================
# AGREGATOR
# ============================================================================

def compute_all(report):
    """Liczy wszystkie trzy modele i zwraca słownik DataFrame'ów."""
    return {
        "Altman Z''": altman_z_double_prime(report),
        "Mączyńska": maczynska(report),
        "Hołda": holda(report),
    }


def summary(report):
    """Zwraca tabelę zbiorczą: rok × model × wartość × ocena."""
    years = report.years
    rows = []
    a = altman_z_double_prime(report).loc["Z'' (Altman)"]
    m = maczynska(report).loc["Z (Mączyńska)"]
    h = holda(report).loc["Z (Hołda)"]

    for y in years:
        a_zone, a_icon = altman_interpret(a[y])
        m_zone, m_icon = maczynska_interpret(m[y])
        h_zone, h_icon = holda_interpret(h[y])
        rows.append({
            "Rok": y,
            "Altman Z''": round(float(a[y]), 3) if pd.notna(a[y]) else None,
            "Altman – ocena": f"{a_icon} {a_zone}",
            "Mączyńska Z": round(float(m[y]), 3) if pd.notna(m[y]) else None,
            "Mączyńska – ocena": f"{m_icon} {m_zone}",
            "Hołda Z": round(float(h[y]), 3) if pd.notna(h[y]) else None,
            "Hołda – ocena": f"{h_icon} {h_zone}",
        })
    return pd.DataFrame(rows)
