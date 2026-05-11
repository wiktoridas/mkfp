"""
Parser sprawozdań finansowych z formatu EMIS / ISI Markets.

Pliki EMIS mają stałą strukturę: w kolumnie A znajdują się nazwy pozycji
sprawozdania (RZiS, Bilans, Cash Flow), w kolumnach B-F dane dla pięciu
kolejnych lat (najnowszy rok = kolumna B).

Parser wyciąga dane po nazwie pozycji, dzięki czemu jest odporny na
ewentualne przesunięcia wierszy między różnymi eksportami.
"""

import pandas as pd
import re
import unicodedata


def _normalize(s: str) -> str:
    """Normalizacja stringa: lowercase, bez diakrytyków, bez wielokrotnych spacji."""
    if not isinstance(s, str):
        return ""
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = s.lower().strip()
    s = re.sub(r"\s+", " ", s)
    return s


class EMISReport:
    """Reprezentacja sprawozdania finansowego z pliku EMIS."""

    def __init__(self, file_or_path):
        self.raw = pd.read_excel(file_or_path, header=None, sheet_name=0)
        self.company_name = self._extract_company_name()
        self.years = self._extract_years()
        # Mapa: znormalizowana etykieta -> numer wiersza
        self._label_index = self._build_label_index()

    def _extract_company_name(self) -> str:
        """Nazwa spółki jest w kolumnie A, jednym z pierwszych niepustych wierszy."""
        for i in range(15):
            v = self.raw.iat[i, 0]
            if isinstance(v, str) and ("S.A." in v or "Sp. z o.o." in v or "(Polska)" in v):
                return v.strip()
        return "Nieznana spółka"

    def _extract_years(self) -> list:
        """Lata są w wierszu 'Rachunek zysków i strat' lub 'Koniec okresu'."""
        # Spróbuj wiersza 13 (RZiS header) – wartości typu 2024, 2023...
        for row_idx in [13, 8]:
            row = self.raw.iloc[row_idx, 1:6].tolist()
            years = []
            for v in row:
                if pd.notna(v):
                    if isinstance(v, (int, float)):
                        years.append(int(v))
                    else:
                        # 2024-12-31 -> 2024
                        m = re.match(r"(\d{4})", str(v))
                        if m:
                            years.append(int(m.group(1)))
            if len(years) >= 3:
                return years
        return []

    def _build_label_index(self) -> dict:
        """Mapa znormalizowanej etykiety na numer wiersza."""
        idx = {}
        for i, v in enumerate(self.raw.iloc[:, 0]):
            if isinstance(v, str):
                key = _normalize(v)
                if key and key not in idx:
                    idx[key] = i
        return idx

    def get(self, label: str, default=None) -> pd.Series:
        """
        Zwraca serię wartości dla danej pozycji indeksowaną latami.
        Wyszukiwanie po znormalizowanej nazwie (bez diakrytyków, case-insensitive).
        Obsługuje też dopasowanie częściowe.
        """
        key = _normalize(label)
        row_idx = self._label_index.get(key)

        # Dopasowanie częściowe, jeśli dokładne nie zadziałało
        if row_idx is None:
            for k, v in self._label_index.items():
                if key in k or k in key:
                    row_idx = v
                    break

        if row_idx is None:
            if default is not None:
                return pd.Series([default] * len(self.years), index=self.years, dtype=float)
            return pd.Series([float("nan")] * len(self.years), index=self.years, dtype=float)

        values = self.raw.iloc[row_idx, 1 : 1 + len(self.years)].tolist()
        cleaned = []
        for v in values:
            if pd.isna(v):
                cleaned.append(float("nan"))
            else:
                try:
                    cleaned.append(float(v))
                except (ValueError, TypeError):
                    cleaned.append(float("nan"))
        return pd.Series(cleaned, index=self.years, dtype=float)

    def has(self, label: str) -> bool:
        """Sprawdza, czy pozycja istnieje w raporcie."""
        key = _normalize(label)
        if key in self._label_index:
            return True
        return any(key in k or k in key for k in self._label_index)

    # ---------- Skróty do najważniejszych pozycji ----------

    # Rachunek zysków i strat
    def revenue(self):
        return self.get("Przychody netto ze sprzedaży")

    def revenue_total(self):
        return self.get("Przychody ogółem")

    def cogs(self):
        return self.get("Koszty sprzedanych produktów, towarów i materiałów")

    def gross_profit(self):
        return self.get("Zysk brutto ze sprzedaży")

    def operating_profit(self):
        return self.get("Zysk z działalności operacyjnej")

    def ebitda(self):
        return self.get("EBITDA")

    def depreciation(self):
        return self.get("Amortyzacja").abs()

    def net_profit(self):
        return self.get("Zysk netto (strata netto)")

    def pretax_profit(self):
        return self.get("Zysk brutto")

    def tax(self):
        return self.get("Podatek dochodowy")

    def financial_revenue(self):
        return self.get("Przychody finansowe")

    def financial_costs(self):
        return self.get("Wydatki finansowe").abs()

    # Bilans – aktywa
    def total_assets(self):
        return self.get("Aktywa ogółem")

    def fixed_assets(self):
        return self.get("Aktywa trwałe")

    def current_assets(self):
        return self.get("Aktywa obrotowe")

    def inventory(self):
        return self.get("Zapasy")

    def receivables_short(self):
        # Suma: handlowe + pozostałe krótkoterminowe
        return self.get("Należności Handlowe i Inne")

    def cash(self):
        return self.get("Gotówka i ekwiwalenty")

    def short_term_financial_assets(self):
        return self.get("Krótkoterminowe aktywa finansowe")

    # Bilans – pasywa
    def total_equity(self):
        return self.get("Kapitał własny ogółem")

    def total_liabilities(self):
        return self.get("Zobowiązania Ogółem")

    def long_term_liabilities(self):
        return self.get("Zobowiązania Długoterminowe")

    def short_term_liabilities(self):
        return self.get("Zobowiązania Krótkoterminowe")

    def trade_payables(self):
        return self.get("Zobowiązania Handlowe i Inne")

    def long_term_debt(self):
        return self.get("Długoterminowe Kredyty i Pożyczki")

    def short_term_debt(self):
        return self.get("Pożyczki Krótkoterminowe")

    # Cash flow
    def cf_operating(self):
        return self.get("Przepływy środków pieniężnych z działalności operacyjnej")

    def cf_investing(self):
        return self.get("Przepływy środków pieniężnych z działalności inwestycyjnej")

    def cf_financing(self):
        return self.get("Przepływy środków pieniężnych z działalności finansowej")

    def free_cash_flow(self):
        return self.get("Wolne przepływy pieniężne")

    def capex(self):
        return self.get("Nabycie składników aktywów trwałych").abs()

    # Łączne zadłużenie odsetkowe (przybliżenie)
    def total_debt(self):
        ltd = self.long_term_debt().fillna(0)
        std = self.short_term_debt().fillna(0)
        return ltd + std

    def working_capital(self):
        """Kapitał obrotowy netto = aktywa obrotowe – zobowiązania krótkoterminowe."""
        return self.current_assets() - self.short_term_liabilities()

    def to_summary_dict(self) -> dict:
        """Zwraca słownik kluczowych pozycji – do wyświetlenia w UI."""
        return {
            "Spółka": self.company_name,
            "Lata": self.years,
            "Przychody ogółem (tys. PLN)": self.revenue_total().to_dict(),
            "EBITDA (tys. PLN)": self.ebitda().to_dict(),
            "Zysk netto (tys. PLN)": self.net_profit().to_dict(),
            "Aktywa ogółem (tys. PLN)": self.total_assets().to_dict(),
            "Kapitał własny (tys. PLN)": self.total_equity().to_dict(),
        }
