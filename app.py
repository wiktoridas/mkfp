"""
MKFP – System Monitorowania Kondycji Finansowej Przedsiębiorstwa
================================================================

Aplikacja webowa Streamlit do analizy sprawozdań finansowych
w formacie EMIS / ISI Markets.

Uruchomienie:
    pip install streamlit pandas openpyxl plotly
    streamlit run app.py

Autor: Projekt MKFP 2025/2026
Spółki-wzorce: VRG S.A., Wittchen S.A.
"""

import io
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from modules.parser import EMISReport
from modules import liquidity, profitability, capital_structure, market, bankruptcy


# ============================================================================
# KONFIGURACJA STRONY
# ============================================================================

st.set_page_config(
    page_title="MKFP – Monitor Kondycji Finansowej",
    page_icon="📊",
    layout="wide",
)

st.markdown(
    """
    <style>
    .main-header {
        font-size: 2.2rem;
        font-weight: 700;
        color: #1f3a93;
        margin-bottom: 0;
    }
    .subtitle {
        font-size: 0.95rem;
        color: #666;
        margin-top: 0;
    }
    div[data-testid="stMetricValue"] { font-size: 1.4rem; }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown('<p class="main-header">📊 MKFP – Monitor Kondycji Finansowej</p>', unsafe_allow_html=True)
st.markdown(
    '<p class="subtitle">System monitorowania kondycji finansowej przedsiębiorstwa | '
    "Projekt MKFP 2025/2026 | Spółki-wzorce: VRG S.A., Wittchen S.A.</p>",
    unsafe_allow_html=True,
)

# ============================================================================
# SIDEBAR – wgrywanie plików
# ============================================================================

with st.sidebar:
    st.header("📁 Dane wejściowe")
    st.markdown("Wgraj plik(i) ze sprawozdaniem w formacie **EMIS / ISI Markets** (.xlsx).")
    uploaded_files = st.file_uploader(
        "Sprawozdania finansowe",
        type=["xlsx"],
        accept_multiple_files=True,
        help="Możesz wgrać 1 lub więcej plików – wtedy będą porównywane.",
    )

    st.markdown("---")
    st.markdown("**Modele predykcji upadłości:**")
    st.markdown(
        "- Altman Z'' (Emerging Markets, 1995)\n"
        "- Mączyńska (INE PAN, 2004)\n"
        "- Hołda (2001)"
    )
    st.markdown("---")
    st.caption("Aby ponownie uruchomić analizę, wgraj inne pliki lub odśwież stronę.")

# ============================================================================
# WCZYTYWANIE DANYCH
# ============================================================================

if not uploaded_files:
    st.info(
        "👈 Wgraj jeden lub więcej plików ze sprawozdaniami finansowymi w formacie EMIS, "
        "aby rozpocząć analizę."
    )
    st.markdown("### Co potrafi to narzędzie?")
    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown("**💧 Płynność**")
        st.caption("CR, QR, Cash Ratio, KON, cykl konwersji gotówki (DSO/DIO/DPO/CCC)")
        st.markdown("**💰 Rentowność**")
        st.caption("Marże, ROA, ROE + dekompozycja DuPont")
    with c2:
        st.markdown("**🏛️ Majątek-kapitał**")
        st.caption("Struktura aktywów i pasywów, reguły bilansowe, zadłużenie, pokrycie odsetek")
        st.markdown("**📈 Pozycja rynkowa**")
        st.caption("Dynamika YoY, CAGR, rotacja aktywów, porównanie udziałów")
    with c3:
        st.markdown("**⚠️ Predykcja upadłości**")
        st.caption("Trzy modele dyskryminacyjne: Altman Z'', Mączyńska, Hołda")
        st.markdown("**📑 Raport zbiorczy**")
        st.caption("Eksport do Excela ze wszystkimi wynikami")
    st.stop()

# Wczytaj raporty
reports = {}
errors = []
for uf in uploaded_files:
    try:
        r = EMISReport(uf)
        reports[r.company_name] = r
    except Exception as e:
        errors.append(f"❌ {uf.name}: {e}")

if errors:
    for e in errors:
        st.error(e)

if not reports:
    st.stop()

# ============================================================================
# NAGŁÓWEK Z PODSUMOWANIEM
# ============================================================================

st.success(f"✅ Wczytano {len(reports)} spółek: " + ", ".join(reports.keys()))

# Karty podsumowujące – najnowszy rok
if len(reports) > 0:
    cols = st.columns(len(reports))
    for col, (name, r) in zip(cols, reports.items()):
        with col:
            y = r.years[0]
            rev = r.revenue()[y]
            ni = r.net_profit()[y]
            ta = r.total_assets()[y]
            st.markdown(f"#### {name}")
            st.caption(f"Stan na koniec {y} | dane w tys. PLN")
            m1, m2, m3 = st.columns(3)
            m1.metric("Przychody", f"{rev:,.0f}".replace(",", " "))
            m2.metric("Zysk netto", f"{ni:,.0f}".replace(",", " "))
            m3.metric("Aktywa", f"{ta:,.0f}".replace(",", " "))

st.markdown("---")

# ============================================================================
# WYBÓR SPÓŁKI DO SZCZEGÓŁOWEJ ANALIZY
# ============================================================================

company_names = list(reports.keys())
if len(company_names) > 1:
    selected = st.selectbox("Wybierz spółkę do szczegółowej analizy:", company_names)
else:
    selected = company_names[0]

r = reports[selected]

# ============================================================================
# ZAKŁADKI MODUŁOWE
# ============================================================================

tab_liq, tab_prof, tab_cap, tab_mkt, tab_bank, tab_cmp, tab_export = st.tabs(
    ["💧 Płynność", "💰 Rentowność", "🏛️ Majątek-kapitał",
     "📈 Pozycja rynkowa", "⚠️ Predykcja upadłości",
     "🆚 Porównanie spółek", "📑 Eksport raportu"]
)


def render_metrics_table(df, fmt=None):
    """Renderuje tabelę wskaźników z odpowiednim formatowaniem."""
    if fmt == "pct":
        styled = df.style.format("{:.2%}", na_rep="—")
    elif fmt == "int":
        styled = df.style.format("{:,.0f}", na_rep="—")
    else:
        styled = df.style.format("{:.2f}", na_rep="—")
    st.dataframe(styled, use_container_width=True)


def render_line_chart(df, title, percentage=False):
    """Wykres liniowy dla wybranych wskaźników (lata na osi X)."""
    years = sorted(df.columns)
    fig = go.Figure()
    for metric in df.index:
        values = [df.loc[metric, y] for y in years]
        fig.add_trace(go.Scatter(
            x=years, y=values, mode="lines+markers",
            name=str(metric),
            hovertemplate="%{x}: %{y:.2%}<extra>%{fullData.name}</extra>" if percentage
            else "%{x}: %{y:.2f}<extra>%{fullData.name}</extra>",
        ))
    fig.update_layout(title=title, hovermode="x unified", height=400,
                      yaxis_tickformat=".0%" if percentage else None)
    st.plotly_chart(fig, use_container_width=True)


def render_assessment(comments):
    """Renderuje listę ocen w postaci tabeli."""
    if not comments:
        return
    st.markdown("**Ocena dla najnowszego okresu:**")
    st.dataframe(pd.DataFrame(comments), use_container_width=True, hide_index=True)


# ---------- PŁYNNOŚĆ ----------
with tab_liq:
    st.subheader(f"💧 Analiza płynności – {selected}")
    df_liq = liquidity.compute(r)

    c1, c2 = st.columns([2, 1])
    with c1:
        st.markdown("**Tabela wskaźników**")
        render_metrics_table(df_liq)
    with c2:
        render_assessment(liquidity.assess(df_liq))

    st.markdown("---")
    st.markdown("**Wykres podstawowych wskaźników płynności**")
    render_line_chart(df_liq.iloc[:3], "Wskaźniki płynności w czasie")

    st.markdown("**Cykl konwersji gotówki**")
    render_line_chart(df_liq.iloc[4:8], "Cykl konwersji gotówki [dni]")


# ---------- RENTOWNOŚĆ ----------
with tab_prof:
    st.subheader(f"💰 Analiza rentowności – {selected}")
    df_prof = profitability.compute(r)

    c1, c2 = st.columns([2, 1])
    with c1:
        st.markdown("**Wskaźniki rentowności (w %)**")
        render_metrics_table(df_prof.iloc[:6], fmt="pct")
        st.markdown("**Dekompozycja DuPont**")
        render_metrics_table(df_prof.iloc[6:])
    with c2:
        render_assessment(profitability.assess(df_prof))

    st.markdown("---")
    render_line_chart(df_prof.iloc[:6], "Marże i wskaźniki rentowności", percentage=True)


# ---------- MAJĄTEK – KAPITAŁ ----------
with tab_cap:
    st.subheader(f"🏛️ Sytuacja majątkowo-kapitałowa – {selected}")
    df_cap = capital_structure.compute(r)

    c1, c2 = st.columns([2, 1])
    with c1:
        st.markdown("**Struktura i zadłużenie**")
        render_metrics_table(df_cap)
    with c2:
        render_assessment(capital_structure.assess(df_cap))

    st.markdown("---")
    # Wykres struktury aktywów
    years_sorted = sorted(r.years)
    fa_share = [df_cap.loc["Udział aktywów trwałych w aktywach", y] for y in years_sorted]
    ca_share = [df_cap.loc["Udział aktywów obrotowych w aktywach", y] for y in years_sorted]

    fig = go.Figure()
    fig.add_trace(go.Bar(name="Aktywa trwałe", x=years_sorted, y=fa_share, marker_color="#1f3a93"))
    fig.add_trace(go.Bar(name="Aktywa obrotowe", x=years_sorted, y=ca_share, marker_color="#6ec6ff"))
    fig.update_layout(barmode="stack", title="Struktura aktywów (udziały)", height=400,
                      yaxis_tickformat=".0%")
    st.plotly_chart(fig, use_container_width=True)


# ---------- POZYCJA RYNKOWA ----------
with tab_mkt:
    st.subheader(f"📈 Pozycja rynkowa – {selected}")
    df_mkt = market.compute(r)

    c1, c2 = st.columns([2, 1])
    with c1:
        render_metrics_table(df_mkt.iloc[:3], fmt="pct")
        st.markdown("**Rotacja i aktywność**")
        render_metrics_table(df_mkt.iloc[3:5])
        st.markdown("**CAGR**")
        render_metrics_table(df_mkt.iloc[5:], fmt="pct")
    with c2:
        render_assessment(market.assess(df_mkt))

    st.markdown("---")
    render_line_chart(df_mkt.iloc[:3], "Dynamika rok do roku", percentage=True)


# ---------- PREDYKCJA UPADŁOŚCI ----------
with tab_bank:
    st.subheader(f"⚠️ Predykcja upadłości – {selected}")
    df_sum = bankruptcy.summary(r)
    st.markdown("**Wyniki trzech modeli dyskryminacyjnych**")
    st.dataframe(df_sum, use_container_width=True, hide_index=True)

    st.markdown("---")
    st.markdown("**Wykres porównawczy Z-score dla wszystkich modeli**")
    years_sorted = sorted(r.years)
    fig = make_subplots(rows=1, cols=3, subplot_titles=("Altman Z''", "Mączyńska Z", "Hołda Z"))

    altman = bankruptcy.altman_z_double_prime(r).loc["Z'' (Altman)"]
    macz = bankruptcy.maczynska(r).loc["Z (Mączyńska)"]
    holda = bankruptcy.holda(r).loc["Z (Hołda)"]

    fig.add_trace(go.Scatter(x=years_sorted, y=[altman[y] for y in years_sorted],
                             mode="lines+markers", name="Z'' Altman", line=dict(color="#1f3a93")), row=1, col=1)
    fig.add_hline(y=2.6, line_dash="dash", line_color="green", row=1, col=1)
    fig.add_hline(y=1.1, line_dash="dash", line_color="red", row=1, col=1)

    fig.add_trace(go.Scatter(x=years_sorted, y=[macz[y] for y in years_sorted],
                             mode="lines+markers", name="Z Mączyńska", line=dict(color="#27ae60")), row=1, col=2)
    fig.add_hline(y=0, line_dash="dash", line_color="red", row=1, col=2)

    fig.add_trace(go.Scatter(x=years_sorted, y=[holda[y] for y in years_sorted],
                             mode="lines+markers", name="Z Hołda", line=dict(color="#e67e22")), row=1, col=3)
    fig.add_hline(y=0, line_dash="dash", line_color="red", row=1, col=3)

    fig.update_layout(height=400, showlegend=False, title_text="Z-score w czasie (linie progowe = strefy zagrożenia)")
    st.plotly_chart(fig, use_container_width=True)

    with st.expander("🔍 Szczegółowe komponenty modeli (zmienne X1...Xn)"):
        all_models = bankruptcy.compute_all(r)
        for model_name, df in all_models.items():
            st.markdown(f"**{model_name}**")
            render_metrics_table(df)


# ---------- PORÓWNANIE SPÓŁEK ----------
with tab_cmp:
    if len(reports) < 2:
        st.info("Wgraj co najmniej dwie spółki, aby zobaczyć porównanie.")
    else:
        st.subheader("🆚 Porównanie spółek")

        # Tabela porównawcza – kluczowe wskaźniki dla najnowszego roku
        st.markdown("**Kluczowe wskaźniki – najnowszy rok**")
        rows = []
        for name, rep in reports.items():
            y = rep.years[0]
            liq = liquidity.compute(rep)
            prof = profitability.compute(rep)
            cap = capital_structure.compute(rep)
            bnk = bankruptcy.summary(rep)
            latest_bnk = bnk[bnk["Rok"] == y].iloc[0]
            altman_col = "Altman Z''"
            altman_val = latest_bnk[altman_col]
            altman_display = f"{altman_val:.2f}" if pd.notna(altman_val) else "—"
            rows.append({
                "Spółka": name,
                "Rok": y,
                "Przychody (tys. PLN)": f"{rep.revenue()[y]:,.0f}".replace(",", " "),
                "ROE": f"{prof.loc['ROE – rentowność kapitału własnego', y]*100:.1f}%",
                "ROA": f"{prof.loc['ROA – rentowność aktywów', y]*100:.1f}%",
                "Marża netto": f"{prof.loc['Marża netto (ROS)', y]*100:.1f}%",
                "CR": f"{liq.loc['Wskaźnik bieżącej płynności (CR)', y]:.2f}",
                "Zadłużenie og.": f"{cap.loc['Wskaźnik ogólnego zadłużenia', y]*100:.1f}%",
                "Altman Z''": altman_display,
            })
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

        st.markdown("---")
        # Wykres porównawczy: przychody w czasie
        st.markdown("**Przychody w czasie**")
        fig = go.Figure()
        for name, rep in reports.items():
            ys = sorted(rep.years)
            vals = [rep.revenue()[y] for y in ys]
            fig.add_trace(go.Scatter(x=ys, y=vals, mode="lines+markers", name=name))
        fig.update_layout(height=400, hovermode="x unified",
                          yaxis_title="Przychody (tys. PLN)")
        st.plotly_chart(fig, use_container_width=True)

        # Udział w przychodach łącznych
        st.markdown("**Udział w przychodach łącznych**")
        df_share = market.compare(reports)
        fig = go.Figure()
        years_sorted = sorted(df_share.columns)
        for name in df_share.index:
            fig.add_trace(go.Bar(name=name, x=years_sorted,
                                 y=[df_share.loc[name, y] for y in years_sorted]))
        fig.update_layout(barmode="stack", height=400, yaxis_tickformat=".0%")
        st.plotly_chart(fig, use_container_width=True)


# ---------- EKSPORT RAPORTU ----------
with tab_export:
    st.subheader("📑 Eksport raportu do Excela")
    st.markdown(
        "Wygeneruj jeden plik Excel ze wszystkimi modułami analizy dla wybranej spółki "
        "lub dla wszystkich wgranych spółek."
    )

    if st.button("📥 Generuj raport Excel", type="primary"):
        buf = io.BytesIO()
        with pd.ExcelWriter(buf, engine="openpyxl") as writer:
            for name, rep in reports.items():
                short = name[:25]
                liquidity.compute(rep).to_excel(writer, sheet_name=f"{short}_Płynność"[:31])
                profitability.compute(rep).to_excel(writer, sheet_name=f"{short}_Rent."[:31])
                capital_structure.compute(rep).to_excel(writer, sheet_name=f"{short}_Majątek"[:31])
                market.compute(rep).to_excel(writer, sheet_name=f"{short}_Rynek"[:31])
                bankruptcy.summary(rep).to_excel(writer, sheet_name=f"{short}_Upadłość"[:31], index=False)
        buf.seek(0)
        st.download_button(
            label="⬇️ Pobierz raport.xlsx",
            data=buf,
            file_name="raport_MKFP.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        st.success("Raport gotowy – kliknij przycisk powyżej, aby pobrać.")
