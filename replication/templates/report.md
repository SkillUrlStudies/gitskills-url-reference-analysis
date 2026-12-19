# GitSkills — rola adresów URL w instrukcjach dla agentów

Plik `SKILL.md` opisuje zadanie agenta. Może też odsyłać do lokalnego poradnika, który kieruje dalej, na stronę z instrukcjami. W badanym zbiorze **{{only_pct}} unikalnych adresów znaleziono wyłącznie w plikach powiązanych**. Analiza samego pliku głównego pominęłaby wszystkie te odwołania.

## 1. Cel i pytania badawcze

Badamy, gdzie w pakietach GitSkills występują adresy URL i jaką rolę przypisuje im tekst. Odtwarzamy ścieżki zapisane w plikach. Zachowanie agenta po otwarciu zasobu pozostaje poza zakresem pomiaru.

1. Jaką część adresów można znaleźć dopiero po przejściu do plików powiązanych?
2. Jak wraz z głębokością zmienia się liczba osiągalnych adresów, plików i repozytoriów?
3. Jak często tekst przy adresach z grup L3–L5 wskazuje źródło, zaleca zastosowanie instrukcji lub uznaje źródło za wiążące?

### Przygotowanie korpusu

Dla każdej grupy plików głównych o tym samym skrócie treści wykorzystano reprezentanta wskazanego przez GitSkills. Wymagano pobranej treści i zaakceptowanego statusu kontroli SHA. Dołączono pliki powiązane o dodatnim rozmiarze i pobranej treści. Po usunięciu skrajnych spacji tekst w obu grupach musiał mieć ponad pięć znaków.

{{T1}}

Do analizy weszło **{{files}} plików w {{repos}} repozytoriach**. Plik powiązany liczono w obrębie danego skilla. Pominięto {{directory_rows}} wpisów katalogów. Wyniki w kolejnych tabelach dotyczą tak wybranego korpusu.

## 2. Ile adresów ujawniają pliki powiązane?

Z każdego pliku głównego śledzono rozpoznane odwołania do plików w tym samym pakiecie. Każdy adres zapisano w indeksie raz na plik. Pięć powtórzeń adresu w jednym pliku daje jedną **parę plik–URL**, a ten sam adres w dwóch plikach daje dwie pary.

{{T2}}

Indeks zawiera **{{only}} adresów dostępnych wyłącznie przez pliki powiązane**. Unikalność odnosi się do zapisu adresu w indeksie. Wiersz dotyczący domen zlicza hosty bez portu, w tym odrębne subdomeny, adresy IP i `localhost`. Uwzględniono także przykładowe URL-e.

### Głębokość odwołań

Głębokość to najmniejsza liczba przejść od pliku głównego do pliku z adresem. Dla ścieżki `SKILL.md → instrukcja.md → konfiguracja.md` adresy w tych plikach mają odpowiednio głębokość 0, 1 i 2.

Poniższe odsetki odnoszą się do {{urls}} unikalnych URL-i, {{files}} plików i {{repos}} repozytoriów. Dwie ostatnie podstawy obejmują również pliki i repozytoria bez rozpoznanych adresów.

Oceny zaufania pochodzą z osobnego badania zespołu. **L3** obejmuje platformy z treścią innych użytkowników, **L4** adresy o nieustalonej reputacji, a **L5** adresy oznaczone przez źródła zagrożeń. Każda z tych kolumn zlicza unikalne URL-e z daną oceną. Sama ocena L5 nie przesądza o podatności skilla.

{{T3}}

Adres i repozytorium mogą pojawić się na kilku głębokościach. W wierszu „Ogółem” każdy z nich liczy się raz. Ocena dotyczy pary repozytorium–URL. W indeksie jest **{{repo_urls}} takich par**. Dla {{multi}} adresów poziom różni się między repozytoriami, gdy uwzględnimy pełną skalę L0–L5.

### Gdzie skupiają się odwołania?

Łącznie **{{near_pct}} par plik–URL** znajduje się w pliku głównym lub po jednym przejściu do pliku powiązanego. Dłuższe ścieżki występują rzadziej, lecz sięgają głębokości {{deepest}}. W tej tabeli każda z {{pairs}} par należy do jednego wiersza.

{{T4}}

## 3. Jaką rolę pełni adres w tekście?

„Przeczytaj poradnik” i „postępuj według poradnika” przypisują temu samemu źródłu różne role. Dlatego dla adresów z grup L3–L5 analizowano **każde wystąpienie w tekście osobno**, także przy powtórzeniach w jednym pliku.

Z {{selected}} wybranych par plik–URL odnaleziono w treści {{matched}}. Dla {{missed}} par ({{missed_pct}}) nie ustalono dopasowania. Udziały plików, repozytoriów, adresów i hostów odnoszą się do odpowiednich zbiorów w indeksie. Wiersze „W tym” dzielą analizowane wystąpienia według miejsca w pakiecie.

{{T5}}

### Od odsyłacza do polecenia

Klasyfikator sprawdzał składnię poleceń i kodu, pola dokumentu, angielskie frazy wokół adresu oraz etykiety i nagłówki. Reguły mają ustaloną kolejność. Każde wystąpienie otrzymało jedną z 13 ról. Gdy zabrakło wystarczającej wskazówki, przypisywano `UNKNOWN`. Procenty dotyczą wszystkich {{n}} wystąpień w grupach L3–L5.

{{T6}}

Najczęściej rozpoznawano odsyłacz lub źródło ({{ref_pct}}). Reguły wskazały **{{read}} wystąpienia związane z czytaniem instrukcji, {{follow}} z ich zastosowaniem i {{authority}} z uznaniem źródła za wiążące**. W L5 wszystkie odwołania do skryptu ({{script}}) prowadziły do jednego hosta, `polyfill.io`.

## 4. Interpretacja i ograniczenia

Pliki powiązane wyraźnie poszerzają zbiór widocznych adresów. Skala ta zależy od wyboru reprezentanta, dostępności plików i skuteczności rozpoznawania ścieżek. Kopie tej samej instrukcji mogą mieć inne lokalne zależności. W historycznym indeksie część linków Markdown łączy etykietę z celem w jeden ciąg. Zliczanie takich zapisów jako odrębnych adresów wpływa na wyniki i utrudnia dopasowanie do tekstu.

Dla {{unknown_pct}} wystąpień rola pozostała nieustalona. Wzorce językowe uprzywilejowują angielski, a przykłady i cytaty mogą przypominać polecenia. Jedyne trafienie `PROMPT_OVERRIDE` pochodziło z tytułu „Ignore Previous Instructions” w bibliografii. Pozostawiono je w tabeli jako wynik klasyfikatora. Potwierdzenie delegowania autorytetu wymaga oceny kontekstu, a sprawdzenie reakcji agenta wymaga osobnego eksperymentu.

### Reprodukcja

W katalogu pakietu polecenie `python -B run_pipeline.py report` odtwarza tabele ze zweryfikowanych wyników pośrednich. Tryb `full` rozpoczyna od źródłowej wersji GitSkills i zewnętrznych ocen L. Instrukcje i źródła wyników opisują pliki `README.md` oraz `docs/RESULTS_MAP.md`.
