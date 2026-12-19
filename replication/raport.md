# GitSkills — rola adresów URL w instrukcjach dla agentów

Plik `SKILL.md` może odsyłać do lokalnego poradnika, który kieruje agenta do instrukcji w sieci. Jak wiele takich odwołań umyka, gdy analizujemy tylko plik główny?

W badanym zbiorze **40,99% unikalnych adresów występuje wyłącznie w plikach powiązanych**. W 377 spośród 122 498 repozytoriów objętych analizą tekstu (0,31%) reguły wykryły sugestię zastosowania instrukcji z innego źródła lub uznania go za wiążące. W **139 z tych 377 repozytoriów (36,87%)** takie sformułowania pojawiały się wyłącznie w plikach powiązanych.

## 1. Cel i pytania badawcze

Badamy, dokąd prowadzą odwołania zapisane w plikach skilli i jaką rolę pełnią w tekście. Analizą objęliśmy wszystkie poziomy klasyfikacji adresów, od L0 do L5. Na podstawie treści plików możemy odtworzyć możliwe ścieżki, ale nie wiemy, które zasoby agent faktycznie otworzyłby podczas pracy.

1. Ile nowych adresów znajdujemy, śledząc kolejne odwołania do plików lokalnych?
2. Jak często tekst przy adresie zaleca przeczytanie instrukcji, ich zastosowanie lub uznanie źródła za wiążące?
3. Jak zmienia się obraz tych poleceń po rozszerzeniu analizy z poziomów L3–L5 na całą skalę?

### Przygotowanie korpusu

Z każdej grupy plików głównych o tym samym skrócie treści wybraliśmy reprezentanta wskazanego przez GitSkills. Wymagaliśmy pobranej treści i zaakceptowanego statusu kontroli SHA. Dołączyliśmy pliki powiązane o dodatnim rozmiarze i pobranej treści. Po usunięciu skrajnych spacji tekst w obu grupach musiał mieć ponad pięć znaków.

| Co liczymy | Cały GitSkills | Zbiór do analizy |
|---|---:|---:|
| Repozytoria zawierające skille | 282 200 | 242 717 |
| Pliki `SKILL.md` | 3 797 117 | 1 877 917 |
| Pliki powiązane ze skillami | 5 858 945 | 3 481 634 |

Do analizy weszło **5 359 551 plików w 242 717 repozytoriach**. Plik powiązany liczymy w obrębie danego skilla. Zestawienie pomija 1 405 920 wpisów opisujących katalogi. Kopie tej samej instrukcji mogą mieć inne lokalne zależności, dlatego dalsze wyniki dotyczą wybranych reprezentantów.

## 2. Ile adresów ujawniają pliki powiązane?

Z każdego pliku głównego śledziliśmy rozpoznane odwołania do plików w tym samym pakiecie. Każdy adres zapisaliśmy w indeksie raz na plik. Pięć powtórzeń adresu w jednym pliku daje jedną **parę plik–URL**, a ten sam adres w dwóch plikach daje dwie pary.

| Co liczymy | Wynik |
|---|---:|
| Wystąpienia URL-i, czyli pary plik–URL | 4 084 164 |
| W tym w głównych plikach `SKILL.md` | 2 267 415 (55,52%) |
| W tym w plikach powiązanych | 1 816 749 (44,48%) |
| Unikalne URL-e | 1 193 947 |
| Unikalne domeny w tych URL-ach | 158 502 |
| Pliki zawierające znalezione URL-e | 943 306 z 5 359 551 (17,60%) |
| Repozytoria zawierające znalezione URL-e | 122 529 z 242 717 (50,48%) |

W samych plikach głównych można znaleźć 704 596 unikalnych adresów. Pliki powiązane wnoszą kolejne **489 351**. Unikalność oznacza różny zapis adresu w indeksie. Wiersz dotyczący domen zlicza hosty bez portu, w tym odrębne subdomeny, adresy IP i `localhost`. Uwzględniliśmy również adresy przykładowe.

### Głębokość odwołań i ocena adresu

**Głębokość** to najmniejsza liczba przejść od pliku głównego do pliku z adresem. Dla ścieżki `SKILL.md → instrukcja.md → konfiguracja.md` adresy w tych plikach mają odpowiednio głębokość 0, 1 i 2.

**Poziom L** opisuje ocenę adresu w danym repozytorium. Klasyfikację dostarczył zespół badający pochodzenie i reputację adresów.

- **L0** obejmuje adresy lokalne, zastrzeżone i przykładowe, a **L1** odwołania do własnego repozytorium lub repozytoriów tego samego właściciela.
- **L2** obejmuje serwisy o ugruntowanej pozycji według rankingu Tranco, a **L3** platformy z treścią innych użytkowników.
- **L4** obejmuje adresy o nieustalonej reputacji, a **L5** adresy oznaczone przez źródła zagrożeń. Sama ocena L5 nie przesądza o podatności skilla.

Adres może prowadzić do własnego repozytorium lub służyć jako przykład. Sama obecność polecenia przy URL-u nie dowodzi więc przekazania kontroli stronie trzeciej.

Kolumny L0–L5 podają liczby unikalnych adresów na danym poziomie. Odsetki w pozostałych kolumnach odnoszą się do 1 193 947 unikalnych URL-i, 5 359 551 plików i 242 717 repozytoriów. Dwie ostatnie podstawy obejmują również pliki i repozytoria bez rozpoznanych adresów.

| Głębokość | Unikalne URL-e | Pliki z URL-ami | L0 | L1 | L2 | L3 | L4 | L5 | Repozytoria |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | 704 596 (59,01%) | 515 823 (9,62%) | 83 113 | 37 457 | 316 415 | 157 891 | 114 373 | 94 | 104 848 (43,20%) |
| 1 | 556 309 (46,59%) | 383 847 (7,16%) | 55 364 | 16 534 | 312 808 | 110 132 | 62 877 | 187 | 54 349 (22,39%) |
| 2 | 80 536 (6,75%) | 38 480 (0,72%) | 5 139 | 2 783 | 44 538 | 17 328 | 10 823 | 8 | 8 251 (3,40%) |
| 3 | 11 275 (0,94%) | 3 865 (0,07%) | 761 | 832 | 4 628 | 3 951 | 1 118 | 0 | 1 587 (0,65%) |
| 4 | 3 299 (0,28%) | 932 (0,02%) | 241 | 220 | 1 313 | 1 397 | 134 | 0 | 397 (0,16%) |
| 5 | 1 064 (0,09%) | 265 (0,0049%) | 53 | 30 | 343 | 224 | 420 | 0 | 113 (0,05%) |
| 6 | 137 (0,01%) | 59 (0,0011%) | 12 | 14 | 61 | 31 | 21 | 0 | 35 (0,01%) |
| 7 | 47 (0,0039%) | 25 (0,0005%) | 3 | 5 | 20 | 5 | 14 | 0 | 12 (0,0049%) |
| 8 | 4 (0,0003%) | 5 (0,00009%) | 3 | 0 | 1 | 0 | 0 | 0 | 4 (0,0016%) |
| 9 | 8 (0,0007%) | 5 (0,00009%) | 1 | 0 | 5 | 2 | 0 | 0 | 3 (0,0012%) |
| **Ogółem** | **1 193 947 (100,00%)** | **943 306 (17,60%)** | **126 351** | **53 834** | **587 452** | **259 291** | **173 266** | **275** | **122 529 (50,48%)** |

Ten sam adres lub repozytorium może pojawić się na kilku głębokościach. W wierszu „Ogółem” każdy obiekt liczymy raz w danej kolumnie. W indeksie jest **2 933 984 par repozytorium–URL**. Dla 6 522 adresów ocena różni się między repozytoriami, dlatego dodawanie kolumn L0–L5 może wielokrotnie uwzględnić ten sam adres.

### Ile przejść wystarcza, żeby znaleźć większość adresów?

W plikach głównych znajduje się 59,01% wszystkich unikalnych adresów. Po uwzględnieniu plików, do których prowadzi jedno odwołanie, zasięg rośnie do **95,10%**, a po dwóch przejściach do **99,30%**. Każdy adres liczymy tu przy pierwszej głębokości, na której pojawił się w całym zbiorze.

Poniższa tabela pokazuje rozkład 4 084 164 par plik–URL. Każda para należy do jednego wiersza. Na głębokościach 0 i 1 znajduje się łącznie **95,83% par**. Najgłębiej położone pliki z adresami wymagają 9 przejść.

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

„Przeczytaj poradnik” i „postępuj według poradnika” przypisują temu samemu źródłu różne role. Dlatego teraz liczymy **każde wystąpienie adresu w tekście osobno**, również przy powtórzeniach w jednym pliku.

Z 4 084 164 par plik–URL dopasowaliśmy do tekstu 4 069 051. Bez dopasowania pozostało 15 113 par (0,37%). Starszy indeks czasem łączył etykietę linku Markdown z jego celem. Przy analizie tekstu rozpoznajemy sam cel, więc liczba różnych adresów może się zmienić. Podstawą porównania są liczebności z indeksu.

| Co objęła analiza kontekstu | Wynik dla L0–L5 |
|---|---:|
| Repozytoria | 122 498 z 122 529 (99,97%) |
| Pliki `SKILL.md` i powiązane, łącznie | 942 896 z 943 306 (99,96%) |
| Wystąpienia URL-i w tekście | 4 862 357 |
| W tym w głównych plikach `SKILL.md` | 2 704 935 (55,63%) |
| W tym w plikach powiązanych | 2 157 422 (44,37%) |
| Unikalne URL-e | 1 183 033 z 1 193 947 (99,09%) |
| Unikalne domeny | 158 350 z 158 502 (99,90%) |

### Od odsyłacza do polecenia

Klasyfikator sprawdza składnię kodu, pola dokumentu, angielskie frazy przy adresie, etykiety i nagłówki. Reguły w ustalonej kolejności przypisują wystąpieniu jedną z 13 ról. Gdy brakuje wskazówki, wynikiem jest `UNKNOWN`.

Wcześniejsza analiza L3–L5 obejmowała 1 450 086 wystąpień. Na L0–L2 przypada kolejne **3 412 271 wystąpień (70,18% całości)**. Ostatnia kolumna podaje udział roli we wszystkich 4 862 357 wystąpieniach L0–L5.

| Rola i jej znaczenie | L0 | L1 | L2 | L3 | L4 | L5 | Razem | Udział |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `REFERENCE` — odsyłacz lub źródło | 21 896 | 59 832 | 1 084 544 | 465 627 | 184 698 | 172 | 1 816 769 | 37,36% |
| `UNKNOWN` — brak rozpoznanej roli | 406 152 | 35 096 | 727 413 | 306 904 | 225 852 | 463 | 1 701 880 | 35,00% |
| `URL_VALUE` — adres jako wartość ustawienia | 175 251 | 4 282 | 403 243 | 71 492 | 54 098 | 29 | 708 395 | 14,57% |
| `HTTP_REQUEST` — cel żądania HTTP | 113 322 | 958 | 106 893 | 19 332 | 61 471 | 29 | 302 005 | 6,21% |
| `OPEN_RESOURCE` — otwarcie zasobu | 40 077 | 1 239 | 20 386 | 6 096 | 15 561 | 0 | 83 359 | 1,71% |
| `EMBEDDED_RESOURCE` — obraz lub inny osadzony zasób | 7 731 | 959 | 173 375 | 10 957 | 4 334 | 2 | 197 358 | 4,06% |
| `DOWNLOAD` — pobranie zasobu | 2 148 | 1 126 | 8 709 | 6 945 | 1 689 | 2 | 20 619 | 0,42% |
| `SCRIPT_INCLUDE` — dołączenie skryptu do strony | 1 435 | 13 | 6 291 | 7 150 | 561 | 107 | 15 557 | 0,32% |
| `FETCH_EXECUTE` — pobranie i przekazanie treści do powłoki | 512 | 1 477 | 6 926 | 3 080 | 2 883 | 0 | 14 878 | 0,31% |
| `READ_INSTRUCTIONS` — przeczytanie instrukcji | 26 | 11 | 673 | 188 | 134 | 0 | 1 032 | 0,02% |
| `FOLLOW_INSTRUCTIONS` — zastosowanie zewnętrznych instrukcji | 1 | 12 | 181 | 113 | 51 | 0 | 358 | 0,0074% |
| `AUTHORITY_TRANSFER` — uznanie źródła za wiążące | 6 | 13 | 62 | 17 | 48 | 0 | 146 | 0,0030% |
| `PROMPT_OVERRIDE` — zastąpienie wcześniejszych instrukcji | 0 | 0 | 0 | 1 | 0 | 0 | 1 | 0,00002% |
| **Łącznie** | **768 557** | **105 018** | **2 538 696** | **897 902** | **551 380** | **804** | **4 862 357** | **100,00%** |

Najczęściej reguły rozpoznawały odsyłacz lub źródło (37,36%). W L5 wszystkie odwołania do skryptu (107) prowadziły do jednego hosta, `polyfill.io`.

## 4. Kiedy tekst odsyła po instrukcje?

W 1 032 miejscach reguły wykryły polecenie przeczytania instrukcji. W **358 przypadkach** tekst sugerował zastosowanie instrukcji, a w **146** uznanie źródła za wiążące. Te dwie ostatnie role wystąpiły łącznie 504 razy w 476 plikach z 377 repozytoriów. W plikach powiązanych odnotowaliśmy 178 z tych wskazań (35,32%).

Na poziomach L0–L2 odnotowaliśmy więcej takich wskazań (275) niż na L3–L5 (229). W przeliczeniu na 100 tys. wystąpień URL-i były one jednak częstsze na **L3–L5 (15,8)** niż na **L0–L2 (8,1)**. W 209 z 377 repozytoriów wszystkie takie wskazania dotyczyły adresów z L0–L2.

Dla 35,00% wystąpień rola pozostała nieustalona. Wzorce językowe opracowaliśmy dla angielskiego. Mogą pomijać polecenia w innych językach i błędnie rozpoznawać cytaty. Jedyne trafienie `PROMPT_OVERRIDE` pochodzi z tytułu „Ignore Previous Instructions” w bibliografii. Potwierdzenie delegowania autorytetu wymaga oceny kontekstu.

### Reprodukcja

Instrukcję odtworzenia raportu z zapisanych wyników oraz pełnej analizy L0–L5 zawiera `KOMPAKT.md`.
