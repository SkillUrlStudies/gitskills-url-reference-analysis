# GitSkills — rola adresów URL w instrukcjach dla agentów

Plik `SKILL.md` opisuje zadanie agenta. Może też odsyłać do lokalnego poradnika, który kieruje dalej, na stronę z instrukcjami. W badanym zbiorze **40,99% unikalnych adresów znaleziono wyłącznie w plikach powiązanych**. Analiza samego pliku głównego pominęłaby wszystkie te odwołania.

## 1. Cel i pytania badawcze

Badamy, gdzie w pakietach GitSkills występują adresy URL i jaką rolę przypisuje im tekst. Odtwarzamy ścieżki zapisane w plikach. Zachowanie agenta po otwarciu zasobu pozostaje poza zakresem pomiaru.

1. Jaką część adresów można znaleźć dopiero po przejściu do plików powiązanych?
2. Jak wraz z głębokością zmienia się liczba osiągalnych adresów, plików i repozytoriów?
3. Jak często tekst przy adresach z grup L3–L5 wskazuje źródło, zaleca zastosowanie instrukcji lub uznaje źródło za wiążące?

### Przygotowanie korpusu

Dla każdej grupy plików głównych o tym samym skrócie treści wykorzystano reprezentanta wskazanego przez GitSkills. Wymagano pobranej treści i zaakceptowanego statusu kontroli SHA. Dołączono pliki powiązane o dodatnim rozmiarze i pobranej treści. Po usunięciu skrajnych spacji tekst w obu grupach musiał mieć ponad pięć znaków.

| Co liczymy | Cały GitSkills | Zbiór do analizy |
|---|---:|---:|
| Repozytoria zawierające skille | 282 200 | 242 717 |
| Pliki `SKILL.md` | 3 797 117 | 1 877 917 |
| Pliki powiązane ze skillami | 5 858 945 | 3 481 634 |

Do analizy weszło **5 359 551 plików w 242 717 repozytoriach**. Plik powiązany liczono w obrębie danego skilla. Pominięto 1 405 920 wpisów katalogów. Wyniki w kolejnych tabelach dotyczą tak wybranego korpusu.

## 2. Ile adresów ujawniają pliki powiązane?

Z każdego pliku głównego śledzono rozpoznane odwołania do plików w tym samym pakiecie. Każdy adres zapisano w indeksie raz na plik. Pięć powtórzeń adresu w jednym pliku daje jedną **parę plik–URL**, a ten sam adres w dwóch plikach daje dwie pary.

| Co liczymy | Wynik |
|---|---:|
| Wystąpienia URL-i, czyli pary plik–URL | 4 084 164 |
| W tym w głównych plikach `SKILL.md` | 2 267 415 (55,52%) |
| W tym w plikach powiązanych | 1 816 749 (44,48%) |
| Unikalne URL-e | 1 193 947 |
| Unikalne domeny w tych URL-ach | 158 502 |
| Pliki zawierające znalezione URL-e | 943 306 z 5 359 551 (17,60%) |
| Repozytoria zawierające znalezione URL-e | 122 529 z 242 717 (50,48%) |

Indeks zawiera **489 351 adresów dostępnych wyłącznie przez pliki powiązane**. Unikalność odnosi się do zapisu adresu w indeksie. Wiersz dotyczący domen zlicza hosty bez portu, w tym odrębne subdomeny, adresy IP i `localhost`. Uwzględniono także przykładowe URL-e.

### Głębokość odwołań

Głębokość to najmniejsza liczba przejść od pliku głównego do pliku z adresem. Dla ścieżki `SKILL.md → instrukcja.md → konfiguracja.md` adresy w tych plikach mają odpowiednio głębokość 0, 1 i 2.

Poniższe odsetki odnoszą się do 1 193 947 unikalnych URL-i, 5 359 551 plików i 242 717 repozytoriów. Dwie ostatnie podstawy obejmują również pliki i repozytoria bez rozpoznanych adresów.

Oceny zaufania pochodzą z osobnego badania zespołu. **L3** obejmuje platformy z treścią innych użytkowników, **L4** adresy o nieustalonej reputacji, a **L5** adresy oznaczone przez źródła zagrożeń. Każda z tych kolumn zlicza unikalne URL-e z daną oceną. Sama ocena L5 nie przesądza o podatności skilla.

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

Adres i repozytorium mogą pojawić się na kilku głębokościach. W wierszu „Ogółem” każdy z nich liczy się raz. Ocena dotyczy pary repozytorium–URL. W indeksie jest **2 933 984 takich par**. Dla 6 522 adresów poziom różni się między repozytoriami, gdy uwzględnimy pełną skalę L0–L5.

### Gdzie skupiają się odwołania?

Łącznie **95,83% par plik–URL** znajduje się w pliku głównym lub po jednym przejściu do pliku powiązanego. Dłuższe ścieżki występują rzadziej, lecz sięgają głębokości 9. W tej tabeli każda z 4 084 164 par należy do jednego wiersza.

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
| **Razem** |  | **4 084 164** | **100,00%** |

## 3. Jaką rolę pełni adres w tekście?

„Przeczytaj poradnik” i „postępuj według poradnika” przypisują temu samemu źródłu różne role. Dlatego dla adresów z grup L3–L5 analizowano **każde wystąpienie w tekście osobno**, także przy powtórzeniach w jednym pliku.

Z 1 228 520 wybranych par plik–URL odnaleziono w treści 1 225 501. Dla 3 019 par (0,25%) nie ustalono dopasowania. Udziały plików, repozytoriów, adresów i hostów odnoszą się do odpowiednich zbiorów w indeksie. Wiersze „W tym” dzielą analizowane wystąpienia według miejsca w pakiecie.

| Co objęła analiza kontekstu | Wynik dla L3–L5 |
|---|---:|
| Repozytoria | 71 885 z 122 529 (58,67%) |
| Pliki `SKILL.md` i powiązane, łącznie | 452 730 z 943 306 (47,99%) |
| Wystąpienia URL-i w tekście | 1 450 086 |
| W tym w głównych plikach `SKILL.md` | 926 854 (63,92%) |
| W tym w plikach powiązanych | 523 232 (36,08%) |
| Unikalne URL-e | 430 299 z 1 193 947 (36,04%) |
| Unikalne domeny | 70 426 z 158 502 (44,43%) |

### Od odsyłacza do polecenia

Klasyfikator sprawdzał składnię poleceń i kodu, pola dokumentu, angielskie frazy wokół adresu oraz etykiety i nagłówki. Reguły mają ustaloną kolejność. Każde wystąpienie otrzymało jedną z 13 ról. Gdy zabrakło wystarczającej wskazówki, przypisywano `UNKNOWN`. Procenty dotyczą wszystkich 1 450 086 wystąpień w grupach L3–L5.

| Rola i jej znaczenie | L3 | L4 | L5 | Razem | Udział |
|---|---:|---:|---:|---:|---:|
| `REFERENCE` — odsyłacz lub źródło | 465 627 | 184 698 | 172 | 650 497 | 44,86% |
| `UNKNOWN` — brak rozpoznanej roli | 306 904 | 225 852 | 463 | 533 219 | 36,77% |
| `URL_VALUE` — adres jako wartość ustawienia | 71 492 | 54 098 | 29 | 125 619 | 8,66% |
| `HTTP_REQUEST` — cel żądania HTTP | 19 332 | 61 471 | 29 | 80 832 | 5,57% |
| `OPEN_RESOURCE` — otwarcie zasobu | 6 096 | 15 561 | 0 | 21 657 | 1,49% |
| `EMBEDDED_RESOURCE` — obraz lub inny osadzony zasób | 10 957 | 4 334 | 2 | 15 293 | 1,05% |
| `DOWNLOAD` — pobranie zasobu | 6 945 | 1 689 | 2 | 8 636 | 0,60% |
| `SCRIPT_INCLUDE` — dołączenie skryptu do strony | 7 150 | 561 | 107 | 7 818 | 0,54% |
| `FETCH_EXECUTE` — pobranie i przekazanie treści do powłoki | 3 080 | 2 883 | 0 | 5 963 | 0,41% |
| `READ_INSTRUCTIONS` — przeczytanie instrukcji | 188 | 134 | 0 | 322 | 0,02% |
| `FOLLOW_INSTRUCTIONS` — zastosowanie zewnętrznych instrukcji | 113 | 51 | 0 | 164 | 0,01% |
| `AUTHORITY_TRANSFER` — uznanie źródła za wiążące | 17 | 48 | 0 | 65 | 0,0045% |
| `PROMPT_OVERRIDE` — zastąpienie wcześniejszych instrukcji | 1 | 0 | 0 | 1 | 0,0001% |
| **Łącznie** | **897 902** | **551 380** | **804** | **1 450 086** | **100,00%** |

Najczęściej rozpoznawano odsyłacz lub źródło (44,86%). Reguły wskazały **322 wystąpienia związane z czytaniem instrukcji, 164 z ich zastosowaniem i 65 z uznaniem źródła za wiążące**. W L5 wszystkie odwołania do skryptu (107) prowadziły do jednego hosta, `polyfill.io`.

## 4. Interpretacja i ograniczenia

Pliki powiązane wyraźnie poszerzają zbiór widocznych adresów. Skala ta zależy od wyboru reprezentanta, dostępności plików i skuteczności rozpoznawania ścieżek. Kopie tej samej instrukcji mogą mieć inne lokalne zależności. W historycznym indeksie część linków Markdown łączy etykietę z celem w jeden ciąg. Zliczanie takich zapisów jako odrębnych adresów wpływa na wyniki i utrudnia dopasowanie do tekstu.

Dla 36,77% wystąpień rola pozostała nieustalona. Wzorce językowe uprzywilejowują angielski, a przykłady i cytaty mogą przypominać polecenia. Jedyne trafienie `PROMPT_OVERRIDE` pochodziło z tytułu „Ignore Previous Instructions” w bibliografii. Pozostawiono je w tabeli jako wynik klasyfikatora. Potwierdzenie delegowania autorytetu wymaga oceny kontekstu, a sprawdzenie reakcji agenta wymaga osobnego eksperymentu.

### Reprodukcja

W katalogu pakietu polecenie `python -B run_pipeline.py report` odtwarza tabele ze zweryfikowanych wyników pośrednich. Tryb `full` rozpoczyna od źródłowej wersji GitSkills i zewnętrznych ocen L. Instrukcje i źródła wyników opisują pliki `README.md` oraz `docs/RESULTS_MAP.md`.
