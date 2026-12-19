# DEMO — dane syntetyczne

Zakres obejmuje poziomy L3, L4, L5. Konfigurację i ograniczenia populacji zapisano w pliku run.json. Tabele 1–4 opisują wybrany korpus i indeks. Tabele 5–6 obejmują wystąpienia tekstowe. Udziały wybranych ról odnoszą się do wszystkich wystąpień w analizowanej próbie. Kreska oznacza brak podstawy do obliczenia procentu.

## Korpus

| Co liczymy | Przed filtrowaniem | Zbiór do analizy |
|---|---:|---:|
| Repozytoria zawierające skille | 5 | 3 |
| Pliki `SKILL.md` | 7 | 3 |
| Pliki powiązane ze skillami | 7 | 5 |

## Indeks

| Co liczymy | Wynik |
|---|---:|
| Wystąpienia URL-i, czyli pary plik–URL | 13 |
| W tym w głównych plikach `SKILL.md` | 4 (30,77%) |
| W tym w plikach powiązanych | 9 (69,23%) |
| Unikalne URL-e | 11 |
| Unikalne domeny w tych URL-ach | 9 |
| Pliki zawierające znalezione URL-e | 6 z 8 (75,00%) |
| Repozytoria zawierające znalezione URL-e | 2 z 3 (66,67%) |

## Głębokość i poziomy

| Głębokość | Unikalne URL-e | Pliki z URL-ami | L3 | L4 | L5 | Repozytoria |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | 3 (27,27%) | 2 (25,00%) | 2 | 1 | 0 | 2 (66,67%) |
| 1 | 5 (45,45%) | 2 (25,00%) | 1 | 4 | 0 | 2 (66,67%) |
| 2 | 2 (18,18%) | 1 (12,50%) | 1 | 1 | 0 | 1 (33,33%) |
| 3 | 2 (18,18%) | 1 (12,50%) | 1 | 0 | 1 | 1 (33,33%) |
| **Ogółem** | **11 (100,00%)** | **6 (75,00%)** | **5** | **5** | **1** | **2 (66,67%)** |

## Pary plik–URL

| Głębokość | Gdzie znajduje się URL | Liczba par plik–URL | Udział |
|---:|---|---:|---:|
| 0 | W samym `SKILL.md` | 4 | 30,77% |
| 1 | W pliku osiąganym po 1 przejściu | 5 | 38,46% |
| 2 | W pliku osiąganym po 2 przejściach | 2 | 15,38% |
| 3 | W pliku osiąganym po 3 przejściach | 2 | 15,38% |
| **Razem** |  | **13** | **100,00%** |

## Konteksty

| Co objęła analiza kontekstu | Wynik dla L3–L5 |
|---|---:|
| Repozytoria | 2 z 2 (100,00%) |
| Pliki `SKILL.md` i powiązane, łącznie | 6 z 6 (100,00%) |
| Wystąpienia URL-i w tekście | 13 |
| W tym w głównych plikach `SKILL.md` | 4 (30,77%) |
| W tym w plikach powiązanych | 9 (69,23%) |
| Unikalne URL-e | 10 z 11 (90,91%) |
| Unikalne domeny | 9 z 9 (100,00%) |

## Role

| Rola i jej znaczenie | L3 | L4 | L5 | Razem | Udział |
|---|---:|---:|---:|---:|---:|
| `REFERENCE` — odsyłacz lub źródło | 0 | 0 | 0 | 0 | 0,00% |
| `UNKNOWN` — brak rozpoznanej roli | 1 | 2 | 0 | 3 | 23,08% |
| `URL_VALUE` — adres jako wartość ustawienia | 1 | 0 | 0 | 1 | 7,69% |
| `HTTP_REQUEST` — cel żądania HTTP | 0 | 1 | 0 | 1 | 7,69% |
| `OPEN_RESOURCE` — otwarcie zasobu | 0 | 1 | 0 | 1 | 7,69% |
| `EMBEDDED_RESOURCE` — obraz lub inny osadzony zasób | 1 | 0 | 0 | 1 | 7,69% |
| `DOWNLOAD` — pobranie zasobu | 0 | 1 | 0 | 1 | 7,69% |
| `SCRIPT_INCLUDE` — dołączenie skryptu do strony | 0 | 0 | 1 | 1 | 7,69% |
| `FETCH_EXECUTE` — pobranie i przekazanie treści do powłoki | 0 | 0 | 0 | 0 | 0,00% |
| `READ_INSTRUCTIONS` — przeczytanie instrukcji | 1 | 0 | 0 | 1 | 7,69% |
| `FOLLOW_INSTRUCTIONS` — zastosowanie zewnętrznych instrukcji | 1 | 0 | 0 | 1 | 7,69% |
| `AUTHORITY_TRANSFER` — uznanie źródła za wiążące | 0 | 1 | 0 | 1 | 7,69% |
| `PROMPT_OVERRIDE` — zastąpienie wcześniejszych instrukcji | 1 | 0 | 0 | 1 | 7,69% |
| **Łącznie** | **6** | **6** | **1** | **13** | **100,00%** |
