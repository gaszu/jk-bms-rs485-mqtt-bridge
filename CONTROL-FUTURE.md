# Przyszłe opcjonalne sterowanie / Future optional control

**Wyłączone: wyłącznie architektura i komentarze do dalszego rozwoju.** Nie ma
kodowania komend, subskrypcji MQTT poleceń, konfiguracji TX, ani aktywnego
odpytywania. Skompilowany firmware pozostaje wyłącznie odbiornikiem.
Komentarz w `reader.h` i zakomentowany, celowo nieimplementowany element YAML
nie umożliwiają wysłania czegokolwiek przez odkomentowanie jednej linii.

## Rozdzielenie fizyczne i programowe

- Obecny RS485-2/YamBMS: nadal jeden master, nasz mostek wyłącznie RX.
- Ewentualne sterowanie: osobny, sprawdzony fizycznie i protokołowo RS485-1
  lub inny niezależny transport (np. BLE), bez konfliktu z istniejącym masterem.
  Port i jego przeznaczenie zależą od konkretnego modelu/revizji BMS; nie
  zakładamy, że każdy ma niezależny port serwisowy. Przed implementacją trzeba
  potwierdzić dokumentację producenta i wyłączność transportu.
- Osobny komponent, odrębne opcje, domyślnie wyłączony. Żadnego automatycznego
  przełączenia receivera w tryb nadawania; obecny walidator odrzuca TX i
  `flow_control_pin`. Funkcje wymagające uprawnień pozostają poza aktualnym
  MQTT Discovery, które tworzy wyłącznie encje odczytu.

## Granica API (projekt, nie kod wykonawczy)

Przyszła warstwa przyjmie identyfikator magazynu i nazwaną nastawę, wartość
w jednostce jawnie opisanej w profilu, oraz unikalny identyfikator żądania.
Profil musi potwierdzić model, HW, FW, typ rejestru, jednostkę, skalę, zakres i
uprawnienie zapisu według pierwotnej dokumentacji oraz niezależnych testów.
Nie akceptuje surowych ramek, arbitralnych adresów ani dowolnego JSON do zapisu.
Każda zatwierdzona nastawa wymaga aktualnego odczytu, prezentacji starej i nowej
wartości, jawnego zezwolenia, jednej operacji naraz i zweryfikowanego odczytu
zwrotnego. Status wynikowy rozróżnia zapis potwierdzony, odrzucenie, przekroczenie
czasu i niepewność. Nie powtarzamy automatycznie niepewnej komendy; przed ponowną
próbą odczyt i ponowna decyzja użytkownika.

Potencjalne kategorie rozwoju: odczyt nastaw, udokumentowane ustawienia serwisowe
oraz jawnie uprawnione i przetestowane funkcje BMS. Dokładna lista zapisów jest
zależna od modelu i wersji firmware; dziś pusta. Nie ujawniamy zdalnych resetów,
awaryjnego wyłączania ani obejść zabezpieczeń baterii; nie implementujemy
nieudokumentowanych rejestrów na podstawie domysłów. Szczególnej weryfikacji
wymaga każda zmiana mająca wpływ na pomiar, ładowanie lub zabezpieczenia.

## Warunki osobnego etapu

Pierwotna specyfikacja producenta i zgodność modelu, niezależny transport,
oddzielna autoryzacja, testy na symulatorze i stanowisku, potwierdzony odczyt
po zapisie, zachowane zabezpieczenia BMS, rollback i osobna akceptacja operatora.
Żadne z powyższych nie zmienia funkcji obecnego sniffera. Na żywym sprzęcie
nie wykonano poleceń, nie otwarto kanału TX ani nie zmieniono parametrów BMS.

English: this is a disabled design boundary only. Any future write support
is a separate verified controller on an independently owned transport, with
explicit opt-in, model/FW whitelist, authorization, readback and timeout
reconciliation. The current component remains receive-only and cannot be
converted to a writer by uncommenting an example.

## Następny etap: pełny odczyt nastaw, przed osobnym zapisem

Najpierw pełny kontrakt 66 encji na magazyn. Następnie osobny katalog odczytu
konfiguracji: przechowywanie ustawień z pasywnie obserwowanych, zwalidowanych
ramek SETUP per adres, rozpoznanie modelu, rewizji sprzętowej i wersji firmware
wyłącznie z udokumentowanych ramek tożsamości albo niezależnej zatwierdzonej
konfiguracji. Każde pole opisuje nazwę, znaczenie, jednostkę, skalę, dozwolony
zakres i dostępność na konkretnym FW; brak potwierdzonego zakresu oznacza
„nieudokumentowany”, nie domyślną wartość. Identyfikatory prywatne pozostają
poza publicznymi próbkami. Stan i świeżość SETUP są niezależne od DATA.

Nie wolno generować aktywnych zapytań na RS485-2 mastera YamBMS. Jeżeli
magistrala nie dostarcza odpowiedniej ramki, pole pozostaje niedostępne i
wymaga dalszego niezależnego źródła. Dopiero po kompletnym odczycie, testach
modelu/FW/zakresu i osobnej zgodzie rozważamy odrębny, domyślnie wyłączony
moduł zapisu na potwierdzonym niezależnym transporcie. Nie ma go w tym kodzie.
