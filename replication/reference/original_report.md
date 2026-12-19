# GitSkills — od odwołań do zewnętrznych instrukcji

Instrukcje w `SKILL.md` mogą kierować agenta do lokalnych plików i zasobów dostępnych pod URL-ami. Sprawdzono zasięg tych odwołań oraz to, czy towarzyszący im tekst poleca zastosowanie zewnętrznych instrukcji. W tym celu przygotowano wspólny zbiór danych i przeanalizowano konteksty użycia adresów.

## 1. Przygotowanie zbioru

Ze zbioru GitSkills wybrano po jednym reprezentancie powtarzających się treści `SKILL.md`, z pobraną zawartością i zaakceptowaną kontrolą SHA. Dołączono pliki powiązane z pobraną treścią i dodatnim rozmiarem. W obu grupach wymagano ponad pięciu znaków treści. Otrzymano **242 717 repozytoriów i 5 359 551 plików**.

| Co liczymy | Cały GitSkills | Zbiór do analizy |
|---|---:|---:|
| Repozytoria zawierające skille | **282 200** | **242 717** |
| Pliki `SKILL.md` | **3 797 117** | **1 877 917** |
| Pliki powiązane ze skillami | **5 858 945** | **3 481 634** |

Pliki powiązane liczono w obrębie skilla. Tabela pomija 1 405 920 wpisów katalogów. [Kod przygotowania danych](../loaders/data_loader.py).

## 2. Zasięg odwołań: poza plikiem SKILL.md

Od `SKILL.md` śledzono rozpoznane odwołania do lokalnych plików. Znalezione URL-e zapisano w indeksie wraz z repozytorium, skillem, plikiem źródłowym i drogą dojścia do niego.

**Podstawową jednostką indeksu jest para plik–URL.** Powtórzenia tego samego adresu w jednym pliku liczą się raz; jego obecność w dwóch plikach daje dwie pary i jeden unikalny URL.

| Co liczymy | Wynik |
|---|---:|
| Wystąpienia URL-i, czyli pary plik–URL | **4 084 164** | 
| W tym w głównych plikach `SKILL.md` | 2 267 415 (55,52%) |
| W tym w plikach powiązanych | 1 816 749 (44,48%) |
| Unikalne URL-e | **1 193 947** |
| Unikalne domeny w tych URL-ach | **158 502** |
| Pliki zawierające znalezione URL-e | 943 306 z 5 359 551 (17,60%) |
| Repozytoria zawierające znalezione URL-e | 122 529 z 242 717 (50,48%) |

Udziały „W tym” odnoszą się do wszystkich par plik–URL, a udziały plików i repozytoriów — do zbioru z punktu 1.

Unikalność oznacza różny zapis URL-a. Domeny liczono jako hosty bez portu, z osobnym liczeniem subdomen. Uwzględniono także adresy IP, lokalne i przykładowe.

Odwołania znaleziono w ponad połowie badanych repozytoriów. **489 351 unikalnych URL-i (40,99%) występuje wyłącznie w plikach powiązanych** — analiza samych plików `SKILL.md` pominęłaby tę część adresów.

### Jak daleko prowadzą odwołania

Głębokość określa liczbę przejść między plikami od `SKILL.md` do pliku z URL-em. Głębokość **0** oznacza sam `SKILL.md`, a np. `SKILL.md → instrukcja.md → konfiguracja.md` daje głębokość **2** dla adresu w `konfiguracja.md`. Przy kilku drogach wybierano najkrótszą.

Procenty w tabeli odnoszą się do **1 193 947 unikalnych URL-i**, **5 359 551 plików** i **242 717 repozytoriów** w całym badanym zbiorze. Liczono pliki z URL-ami, identyfikowane w obrębie repozytorium i skilla.

Kolumny **L3–L5** podają liczby unikalnych URL-i według osobnej klasyfikacji zaufania: **L3** — platformy z obcą treścią, **L4** — adresy o nieustalonej reputacji, **L5** — adresy oflagowane przez źródła zagrożeń. Ocenę przypisano parze repozytorium–URL.

| Głębokość | Unikalne URL-e | Pliki z URL-ami | L3 | L4 | L5 | Repozytoria |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | 704 596 (59,01%) | 515 823 (9,62%) | 157 891 | 114 373 | 94 | 104 848 (43,20%) |
| 1 | 556 309 (46,59%) | 383 847 (7,16%) | 110 132 | 62 877 | 187 | 54 349 (22,39%) |
| 2 | 80 536 (6,75%) | 38 480 (0,72%) | 17 328 | 10 823 | 8 | 8 251 (3,40%) |
| 3 | 11 275 (0,94%) | 3 865 (0,07%) | 3 951 | 1 118 | 0 | 1 587 (0,65%) |
| 4 | 3 299 (0,28%) | 932 (0,02%) | 1 397 | 134 | 0 | 397 (0,16%) |
| 5 | 1 064 (0,09%) | 265 (0,0049%) | 224 | 420 | 0 | 113 (0,05%) |
| 6 | 137 (0,01%) | 59 (0,0011%) | 31 | 21 | 0 | 35 (0,01%) |
| 7 | 47 (0,0039%) | 25 (0,0005%) | 5 | 14 | 0 | 12 (0,0049%) |
| 8 | 4 (0,0003%) | 5 (0,00009%) | 0 | 0 | 0 | 4 (0,0016%) |
| 9 | 8 (0,0007%) | 5 (0,00009%) | 2 | 0 | 0 | 3 (0,0012%) |
| **Ogółem** | **1 193 947 (100,00%)** | **943 306 (17,60%)** | **259 291** | **173 266** | **275** | **122 529 (50,48%)** |

Ten sam URL lub repozytorium może wystąpić na kilku głębokościach. Wiersz „Ogółem” uwzględnia je tylko raz, dlatego nie jest sumą wierszy.

Poniższy rozkład par plik–URL uwzględnia obecność tego samego adresu w różnych plikach. Procenty odnoszą się do wszystkich 4 084 164 par.

| Głębokość | Gdzie znajduje się URL | Liczba par plik–URL | Udział |
|---:|---|---:|---:|
| 0 | W samym `SKILL.md` | 2 267 415 | 55,52% |
| 1 | W pliku osiąganym po 1 przejściu | 1 646 500 | 40,31% |
| 2 | W pliku osiąganym po 2 przejściach | 148 612 | 3,64% |
| 3 | W pliku osiąganym po 3 przejściach | 16 012 | 0,39% |
| 4 | W pliku osiąganym po 4 przejściach | 4 055 | 0,10% |
| 5 | W pliku osiąganym po 5 przejściach | 1 311 | 0,03% |
| 6 | W pliku osiąganym po 6 przejściach | 169 | 0,0041% |
| 7 | W pliku osiąganym po 7 przejściach | 76 | 0,0019% |
| 8 | W pliku osiąganym po 8 przejściach | 5 | 0,0001% |
| 9 | W pliku osiąganym po 9 przejściach | 9 | 0,0002% |
| **Razem** | | **4 084 164** | **100,00%** |

**95,83% par plik–URL przypada na głębokości 0 i 1**: sam skill lub jedno przejście do pliku powiązanego. Rzadsze, dłuższe ścieżki sięgają głębokości 9.

## 3. Od obecności adresu do jego roli w tekście

W drugim etapie sprawdzono tekst wokół adresów **L3–L5**. Celem było odróżnienie zwykłych odsyłaczy od poleceń odczytania zasobu, wykonania kodu lub zastosowania zewnętrznych instrukcji.

**Jednostką jest teraz pojedyncze wystąpienie adresu w tekście.** Powtórzenia URL-a w jednym pliku liczą się osobno, ponieważ mogą pełnić różne role.

| Co objęła analiza kontekstu | Wynik dla L3–L5 |
|---|---:|
| Repozytoria | 71 885 z 122 529 (58,67%) |
| Pliki `SKILL.md` i powiązane, łącznie | 452 730 z 943 306 (47,99%) |
| Wystąpienia URL-i w tekście | **1 450 086**  |
| W tym w głównych plikach `SKILL.md` | 926 854 (63,92%) |
| W tym w plikach powiązanych | 523 232 (36,08%) |
| Unikalne URL-e | 430 299 z 1 193 947 (36,04%) |
| Unikalne domeny | 70 426 z 158 502 (44,43%) |

Wartości „z ilu” odnoszą się do puli z URL-ami z punktu 2, a „W tym” — do analizowanych wystąpień. Z wybranych 1 228 520 par plik–URL odnaleziono w treści 1 225 501; brak dopasowania dotyczył 3 019 par (0,25%).

### Sposób klasyfikacji i wyniki

Każdemu wystąpieniu przypisywano jedną z 13 ról. Reguły składniowe i angielskie wzorce językowe rozpoznawały polecenia, konstrukcje kodu i frazy wokół URL-a, uwzględniając też etykiety i nagłówki dokumentu. Decydowała pierwsza pasująca reguła; brak dopasowania oznaczał `UNKNOWN`.

Liczby w tabeli oznaczają wystąpienia w tekście. „Razem” jest sumą L3, L4 i L5, a „Udział” odnosi się do wszystkich 1 450 086 analizowanych wystąpień.

| Rola i jej znaczenie | L3 | L4 | L5 | Razem | Udział |
|---|---:|---:|---:|---:|---:|
| `REFERENCE` — odsyłacz lub źródło | 465 627 | 184 698 | 172 | **650 497** | 44,86% |
| `UNKNOWN` — brak rozpoznanej roli | 306 904 | 225 852 | 463 | **533 219** | 36,77% |
| `URL_VALUE` — adres jako wartość ustawienia | 71 492 | 54 098 | 29 | **125 619** | 8,66% |
| `HTTP_REQUEST` — cel żądania HTTP | 19 332 | 61 471 | 29 | **80 832** | 5,57% |
| `OPEN_RESOURCE` — otwarcie zasobu | 6 096 | 15 561 | 0 | **21 657** | 1,49% |
| `EMBEDDED_RESOURCE` — obraz lub inny osadzony zasób | 10 957 | 4 334 | 2 | **15 293** | 1,05% |
| `DOWNLOAD` — pobranie zasobu | 6 945 | 1 689 | 2 | **8 636** | 0,60% |
| `SCRIPT_INCLUDE` — dołączenie skryptu do strony | 7 150 | 561 | 107 | **7 818** | 0,54% |
| `FETCH_EXECUTE` — pobranie i przekazanie treści do powłoki | 3 080 | 2 883 | 0 | **5 963** | 0,41% |
| `READ_INSTRUCTIONS` — przeczytanie instrukcji | 188 | 134 | 0 | **322** | 0,02% |
| `FOLLOW_INSTRUCTIONS` — zastosowanie zewnętrznych instrukcji | 113 | 51 | 0 | **164** | 0,01% |
| `AUTHORITY_TRANSFER` — uznanie źródła za wiążące | 17 | 48 | 0 | **65** | 0,0045% |
| `PROMPT_OVERRIDE` — zastąpienie wcześniejszych instrukcji | 1 | 0 | 0 | **1** | 0,0001% |
| **Łącznie** | **897 902** | **551 380** | **804** | **1 450 086** | **100,00%** |

Najczęściej rozpoznawano **odsyłacz lub źródło (44,86%)**. Rola pozostała nieustalona dla **36,77%** wystąpień. Reguły wskazały także 164 przypadki stosowania zewnętrznych instrukcji i 65 wskazań źródła jako wiążącego. W grupie L5 wszystkie 107 przypadków dołączenia skryptu dotyczyło `polyfill.io`.

## 4. Znaczenie i zakres wyników

Wspólny indeks pozwala powiązać położenie URL-a w strukturze plików z oceną zaufania i rolą w tekście. Wskazuje zasoby osiągalne ze skilla, a analiza kontekstu pomaga rozpoznać polecenia przyjęcia ich treści jako instrukcji.

Klasyfikacja obejmuje także przykłady i cytaty. Jedyny `PROMPT_OVERRIDE` okazał się fałszywym trafieniem wywołanym tytułem publikacji „Ignore Previous Instructions”. Pozostałe wskazania również wymagają oceny kontekstu. Wyniki dotyczą tekstu w grupie L3–L5; ocena rzeczywistego zachowania agenta wymagałaby osobnego eksperymentu.

Źródła: indeks `url_chains`, [oceny zaufania](../malicious_url_analysys_v2/url_rings.parquet), [wyniki analizy kontekstów](../intents_analysys/url_rings_intents/results/rings_3_4_5/run-hee5qqla/summary.json). Odtworzenie wyników: [klasyfikator](../intents_analysys/usage.py), [agregaty](agregaty.json), [skrypt agregujący](agreguj.py).
