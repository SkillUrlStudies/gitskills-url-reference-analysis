# GitSkills — rola adresów URL w instrukcjach dla agentów

Plik `SKILL.md` może odsyłać do lokalnego poradnika, który kieruje agenta do instrukcji w sieci. Jak wiele takich odwołań umyka, gdy analizujemy tylko plik główny?

W badanym zbiorze **{{only_pct}} unikalnych adresów występuje wyłącznie w plikach powiązanych**. W 377 spośród 122 498 repozytoriów objętych analizą tekstu (0,31%) reguły wykryły sugestię zastosowania instrukcji z innego źródła lub uznania go za wiążące. W **139 z tych 377 repozytoriów (36,87%)** takie sformułowania pojawiały się wyłącznie w plikach powiązanych.

## 1. Cel i pytania badawcze

Badamy, dokąd prowadzą odwołania zapisane w plikach skilli i jaką rolę pełnią w tekście. Analizą objęliśmy wszystkie poziomy klasyfikacji adresów, od L0 do L5. Na podstawie treści plików możemy odtworzyć możliwe ścieżki, ale nie wiemy, które zasoby agent faktycznie otworzyłby podczas pracy.

1. Ile nowych adresów znajdujemy, śledząc kolejne odwołania do plików lokalnych?
2. Jak często tekst przy adresie zaleca przeczytanie instrukcji, ich zastosowanie lub uznanie źródła za wiążące?
3. Jak zmienia się obraz tych poleceń po rozszerzeniu analizy z poziomów L3–L5 na całą skalę?

### Przygotowanie korpusu

Z każdej grupy plików głównych o tym samym skrócie treści wybraliśmy reprezentanta wskazanego przez GitSkills. Wymagaliśmy pobranej treści i zaakceptowanego statusu kontroli SHA. Dołączyliśmy pliki powiązane o dodatnim rozmiarze i pobranej treści. Po usunięciu skrajnych spacji tekst w obu grupach musiał mieć ponad pięć znaków.

{{T1}}

Do analizy weszło **{{files}} plików w {{repos}} repozytoriach**. Plik powiązany liczymy w obrębie danego skilla. Zestawienie pomija {{directory_rows}} wpisów opisujących katalogi. Kopie tej samej instrukcji mogą mieć inne lokalne zależności, dlatego dalsze wyniki dotyczą wybranych reprezentantów.

## 2. Ile adresów ujawniają pliki powiązane?

Z każdego pliku głównego śledziliśmy rozpoznane odwołania do plików w tym samym pakiecie. Każdy adres zapisaliśmy w indeksie raz na plik. Pięć powtórzeń adresu w jednym pliku daje jedną **parę plik–URL**, a ten sam adres w dwóch plikach daje dwie pary.

{{T2}}

W samych plikach głównych można znaleźć 704 596 unikalnych adresów. Pliki powiązane wnoszą kolejne **{{only}}**. Unikalność oznacza różny zapis adresu w indeksie. Wiersz dotyczący domen zlicza hosty bez portu, w tym odrębne subdomeny, adresy IP i `localhost`. Uwzględniliśmy również adresy przykładowe.

### Głębokość odwołań i ocena adresu

**Głębokość** to najmniejsza liczba przejść od pliku głównego do pliku z adresem. Dla ścieżki `SKILL.md → instrukcja.md → konfiguracja.md` adresy w tych plikach mają odpowiednio głębokość 0, 1 i 2.

**Poziom L** opisuje ocenę adresu w danym repozytorium. Klasyfikację dostarczył zespół badający pochodzenie i reputację adresów.

- **L0** obejmuje adresy lokalne, zastrzeżone i przykładowe, a **L1** odwołania do własnego repozytorium lub repozytoriów tego samego właściciela.
- **L2** obejmuje serwisy o ugruntowanej pozycji według rankingu Tranco, a **L3** platformy z treścią innych użytkowników.
- **L4** obejmuje adresy o nieustalonej reputacji, a **L5** adresy oznaczone przez źródła zagrożeń. Sama ocena L5 nie przesądza o podatności skilla.

Adres może prowadzić do własnego repozytorium lub służyć jako przykład. Sama obecność polecenia przy URL-u nie dowodzi więc przekazania kontroli stronie trzeciej.

Kolumny L0–L5 podają liczby unikalnych adresów na danym poziomie. Odsetki w pozostałych kolumnach odnoszą się do {{urls}} unikalnych URL-i, {{files}} plików i {{repos}} repozytoriów. Dwie ostatnie podstawy obejmują również pliki i repozytoria bez rozpoznanych adresów.

{{T3}}

Ten sam adres lub repozytorium może pojawić się na kilku głębokościach. W wierszu „Ogółem” każdy obiekt liczymy raz w danej kolumnie. W indeksie jest **{{repo_urls}} par repozytorium–URL**. Dla {{multi}} adresów ocena różni się między repozytoriami, dlatego dodawanie kolumn L0–L5 może wielokrotnie uwzględnić ten sam adres.

### Ile przejść wystarcza, żeby znaleźć większość adresów?

W plikach głównych znajduje się 59,01% wszystkich unikalnych adresów. Po uwzględnieniu plików, do których prowadzi jedno odwołanie, zasięg rośnie do **95,10%**, a po dwóch przejściach do **99,30%**. Każdy adres liczymy tu przy pierwszej głębokości, na której pojawił się w całym zbiorze.

Poniższa tabela pokazuje rozkład {{pairs}} par plik–URL. Każda para należy do jednego wiersza. Na głębokościach 0 i 1 znajduje się łącznie **{{near_pct}} par**. Najgłębiej położone pliki z adresami wymagają {{deepest}} przejść.

{{T4}}

## 3. Jaką rolę pełni adres w tekście?

„Przeczytaj poradnik” i „postępuj według poradnika” przypisują temu samemu źródłu różne role. Dlatego teraz liczymy **każde wystąpienie adresu w tekście osobno**, również przy powtórzeniach w jednym pliku.

Z {{selected}} par plik–URL dopasowaliśmy do tekstu {{matched}}. Bez dopasowania pozostało {{missed}} par ({{missed_pct}}). Starszy indeks czasem łączył etykietę linku Markdown z jego celem. Przy analizie tekstu rozpoznajemy sam cel, więc liczba różnych adresów może się zmienić. Podstawą porównania są liczebności z indeksu.

{{T5}}

### Od odsyłacza do polecenia

Klasyfikator sprawdza składnię kodu, pola dokumentu, angielskie frazy przy adresie, etykiety i nagłówki. Reguły w ustalonej kolejności przypisują wystąpieniu jedną z 13 ról. Gdy brakuje wskazówki, wynikiem jest `UNKNOWN`.

Wcześniejsza analiza L3–L5 obejmowała 1 450 086 wystąpień. Na L0–L2 przypada kolejne **{{added}} wystąpień ({{added_pct}} całości)**. Ostatnia kolumna podaje udział roli we wszystkich {{n}} wystąpieniach L0–L5.

{{T6}}

Najczęściej reguły rozpoznawały odsyłacz lub źródło ({{ref_pct}}). W L5 wszystkie odwołania do skryptu ({{script}}) prowadziły do jednego hosta, `polyfill.io`.

## 4. Kiedy tekst odsyła po instrukcje?

W {{read}} miejscach reguły wykryły polecenie przeczytania instrukcji. W **{{follow}} przypadkach** tekst sugerował zastosowanie instrukcji, a w **{{authority}}** uznanie źródła za wiążące. Te dwie ostatnie role wystąpiły łącznie 504 razy w 476 plikach z 377 repozytoriów. W plikach powiązanych odnotowaliśmy 178 z tych wskazań (35,32%).

Na poziomach L0–L2 odnotowaliśmy więcej takich wskazań (275) niż na L3–L5 (229). W przeliczeniu na 100 tys. wystąpień URL-i były one jednak częstsze na **L3–L5 (15,8)** niż na **L0–L2 (8,1)**. W 209 z 377 repozytoriów wszystkie takie wskazania dotyczyły adresów z L0–L2.

Dla {{unknown_pct}} wystąpień rola pozostała nieustalona. Wzorce językowe opracowaliśmy dla angielskiego. Mogą pomijać polecenia w innych językach i błędnie rozpoznawać cytaty. Jedyne trafienie `PROMPT_OVERRIDE` pochodzi z tytułu „Ignore Previous Instructions” w bibliografii. Potwierdzenie delegowania autorytetu wymaga oceny kontekstu.

### Reprodukcja

Instrukcję odtworzenia raportu z zapisanych wyników oraz pełnej analizy L0–L5 zawiera `KOMPAKT.md`.
