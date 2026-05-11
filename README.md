# MKFP – Monitor Kondycji Finansowej Przedsiębiorstwa

> Projekt zaliczeniowy: **Metody komputerowe w finansach przedsiębiorstwa** (MKFP), 2025/2026
> Prowadzący: dr Sebastian Tomczak
> Spółki-wzorce: **VRG S.A.**, **Wittchen S.A.**

System monitorowania kondycji finansowej w postaci **aplikacji webowej** (Streamlit). Użytkownik wgrywa plik(i) ze sprawozdaniami finansowymi (eksport z EMIS / ISI Markets), a narzędzie automatycznie generuje pełną analizę w pięciu obszarach.

## Obszary analizy

| Moduł | Wskaźniki |
|---|---|
| 💧 **Płynność** | CR, QR, Cash Ratio, KON, cykl konwersji gotówki (DSO/DIO/DPO/CCC) |
| 💰 **Rentowność** | Marże (brutto/operacyjna/EBITDA/netto), ROA, ROE + dekompozycja DuPont |
| 🏛️ **Majątek–kapitał** | Struktura aktywów/pasywów, złota i srebrna reguła bilansowa, zadłużenie, pokrycie odsetek |
| 📈 **Pozycja rynkowa** | Dynamika YoY, CAGR, rotacja aktywów, udział w przychodach grupy |
| ⚠️ **Predykcja upadłości** | Altman Z'' (EM), Mączyńska (INE PAN, 2004), Hołda (2001) |

Plus: **porównanie międzyfirmowe** i **eksport zbiorczego raportu do Excela**.

## Instalacja i uruchomienie

```bash
cd mkfp
pip install -r requirements.txt
streamlit run app.py
```

Aplikacja otworzy się w przeglądarce pod adresem `http://localhost:8501`.

## Struktura projektu

```
mkfp/
├── app.py                          # Aplikacja Streamlit (UI)
├── requirements.txt                # Zależności
├── README.md                       # Ten plik
└── modules/
    ├── __init__.py
    ├── parser.py                   # Parser plików EMIS / ISI Markets
    ├── liquidity.py                # Moduł płynności
    ├── profitability.py            # Moduł rentowności
    ├── capital_structure.py        # Moduł majątkowo-kapitałowy
    ├── market.py                   # Moduł pozycji rynkowej
    └── bankruptcy.py               # Modele predykcji upadłości
```

## Format danych wejściowych

Narzędzie obsługuje pliki Excel w formacie używanym przez **EMIS / ISI Markets** (eksport sprawozdań finansowych spółek):
- Wiersze: pozycje sprawozdań (RZiS, Bilans, Cash Flow)
- Kolumny: B–F to kolejne lata (najnowszy pierwszy)
- Dane w tysiącach PLN

Parser jest oparty na **mapowaniu po nazwie pozycji** (nie po numerze wiersza), dzięki czemu jest odporny na drobne różnice w eksportach z różnych okresów.

## Stosowane normy i progi

Progi referencyjne dla wskaźników zostały dobrane na podstawie literatury:
- M. Sierpińska, T. Jachna, *Ocena przedsiębiorstwa według standardów światowych*
- D. Wędzki, *Analiza wskaźnikowa sprawozdania finansowego*
- L. Bednarski, *Analiza finansowa w przedsiębiorstwie*

## Źródła modeli predykcji upadłości

- **Altman Z''**: Altman E.I., Hartzell J., Peck M. (1995), *Emerging Markets Corporate Bonds: A Scoring System*
- **Mączyńska**: Mączyńska E. (2004), *Globalizacja ryzyka a systemy wczesnego ostrzegania przed upadłością przedsiębiorstw*, INE PAN
- **Hołda**: Hołda A. (2001), *Prognozowanie bankructwa jednostki w warunkach gospodarki polskiej z wykorzystaniem funkcji dyskryminacyjnej Z_H*, Rachunkowość

## Plan rozwoju (zgodny z harmonogramem zajęć)

- ✅ **Płynność** (16.III) – ukończone
- ✅ **Rentowność** (23.III) – ukończone
- ✅ **Majątek–kapitał** (13.IV) – ukończone
- ✅ **Pozycja rynkowa** (20.IV) – ukończone
- ✅ **Predykcja upadłości** (27.IV) – ukończone
- 📅 **Sesja plenarna I** (4–11.V) – prezentacja prototypu
- 🔜 **Finalna kalibracja** (18.V, 25.V) – po feedbacku
- 🔜 **Moduł raportu końcowego** (1.VI) – rozbudowa eksportu
- 🔜 **Sesja plenarna II** (8–15.VI) – obrona projektu
