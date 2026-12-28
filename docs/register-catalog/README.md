# JK-PB 16S: katalog rejestrów i parametrów (wersja 1, offline)

## Granice weryfikacji

Katalog odtwarza **mapy producenta Chengdu Jikong Technology: RS485 Modbus Generic Protocol V1.0 i V1.1**, osobno, bez kopiowania jakiegokolwiek kodu dodatku Jean-Luca. Nie jest sterownikiem. Nie wykonano żadnych połączeń z HA, BMS, bramką ani magistralą. Podczas tworzenia katalogu nie wysłano żadnych ramek, nie przewidziano automatycznych zapisów, OTA ani produkcyjnego wydania. Katalog dokumentuje również W-only w celu rozpoznania i wykluczenia tych adresów z odczytu; nie zawiera komend zapisu.

**Nie znaleziono pierwotnego dokumentu przypisującego każdą pozycję mapy do HW15/FW15.41 lub HW19 konkretnej instalacji.** V1.1 jest ogólną specyfikacją, a oznaczenie wersji protokołu nie jest wersją sprzętu ani FW. Dlatego wszystkie wpisy mają status zgodności z oboma celami „unverified”. Różnice sprzętowe i firmware wymagają testów osobno. Nie należy traktować faktu, że adres występuje w instrukcji, jako zezwolenia na jego zapis.

Dane:
- `catalog.json`: pełny katalog wraz z metadanymi źródeł i SHA256.
- `catalog.csv`: te same pola, łatwe do filtrowania/porównań.
- `build_catalog.py`: odtwarzalne, jawne zestawienie faktów.
- `test_catalog.py`: testy bez sieci, `python -m unittest -v test_catalog.py`.
- `empirical-evidence.json`: oddzielny wykaz dodatkowych obserwacji, **nie** oficjalnych rejestrów.

321 wierszy V1.1 (219 R, 94 RW, 8 W), 297 V1.0 (213 R, 76 RW, 8 W), razem 618. Wiersz = osobne pole/składowa bitowa; nie oznacza osobnego rejestru ani encji HA. Pozycje 16–31 tablic dotyczą ogólnego protokołu 32S, nie fizycznych cel PB16S. Numery cel w dokumentacji są zero-based, a praktyczna numeracja UI może być 1–16. R = odczyt, RW = ustawienie możliwe do odczytu wg dokumentu, W = akcja nieodczytywalna. W całym katalogu `write_enabled=false`.

## Dokumentacja pierwotna

| Dokument | Strony PDF | Identyfikacja |
|---|---|---|
| [Jikong RS485 Modbus V1.0](https://cdn.shopify.com/s/files/1/0709/3338/1309/files/RS485_Modbus_V1.0.pdf?v=1780727237) | 4–10 mapa; 1–3 transport | SHA256 6caa200a925cdb67d01c816112052775ec7b41c35c98582c048ea0e1eba030dd |
| [Jikong RS485 Modbus V1.1](https://cdn.shopify.com/s/files/1/0709/3338/1309/files/BMS_RS485_Modbus_V1.1_7dda8b75-5c6e-4ddb-99ff-fb4b4cd1e1cc.pdf?v=1784955711) | 6–13 mapa; 3–5 transport; 14–15 przykłady | SHA256 b9b3f1e417017cff32ec112b6238663204133bb551a1a4a88c9d139c16d22739 |
| [Jikong instrukcja PB2A16S-20P V19.0.2](https://cdn-files.myshopline.com/file/store/1766475866488/JK-PB2A16S-20P-Specification-document-V19-0-2.pdf) | 15–16 komunikacja, 17–19 parametry, 24 złącza | SHA256 072c68ad9acf922b2e01f9650ba669d9f1946d01386e636a1116cb9647fb6734 |
| [Jikong oficjalny indeks dokumentacji](https://www.jkbms.com.cn/pages/files) i [JKVOLT indeks pobrań](https://jkvolt.com/pages/download-center) | — | Źródła lokalizacji dokumentów |

Protokół ogólny używa master/slave, 115200 8N1, adresacji 1–247; instrukcja urządzenia PB opisuje DIP 0–15 w topologii równoległej. Nie są to zamienne zakresy. RS485-1 jest przewidziane do komunikacji z falownikiem według wybranego protokołu; dwa równoległe gniazda RS485-2 służą komunikacji magazynów i monitorowaniu. Nie jest to dowód, że można dołączyć drugiego mastera do działającej instalacji. Instrukcja PB podaje 8–16 cel oraz parametry sprzętowe wariantu urządzenia i tabelę nastaw domyślnych; nie traktujemy domyślnych nastaw ani parametrów granicznych sprzętu jako zakresu dopuszczalnych wartości rejestru.

### Interpretacja mapy

- Adres = baza + offset drukowany; offset jest wyrażony w bajtach. Przykłady V1.1 wykorzystują adres bez dzielenia offsetu przez 2. Zwykła liczba rejestrów w protokole RTU oznacza jednostki 16-bit. Dla składowych 8-bit wiersze z tym samym adresem określają kolejność w tabeli, a nie samodzielny adres wire. Kolejność bajtów w pakowanych polach nie jest oddzielnie potwierdzona na docelowych urządzeniach.
- Klasyczny Modbus przykładowo przesyła wielobajtowe liczby całkowite BE. FLOAT: producent daje typ i 4 bajty, bez jednoznacznego formatu/kolejności słów. ASCII: sekwencja znaków; tablice protokołów pozostają tablicami, nie domyślamy się ich indeksów znaczeniowych.
- `scale` to mnożnik do jednostki `unit`. Puste wartości nie znaczą 0; dokument nie podaje skali/jednostki. `documented_range=null` oznacza brak zakresu w mapie; enumy są w `values`. Nie zastępujemy braku zakresu granicami typu ani domyślną nastawą.
- **CellWireRes** (pomiar rezystancji przewodu) to 16-bit mΩ w DATA, a **CellConWireRes** (nastawa kompensacji) to 32-bit µΩ w SETUP. Nie są tym samym parametrem. Nie należy mylić obu z DCIR ogniwa. Do HA normalizacja opcjonalnie do mΩ po identyfikacji transportu.
- W V1.0 i V1.1 nie ma jednakowej listy: V1.1 dodaje RCV/RFV, trzy bity funkcji, czujnik temp. 3 w masce i rozbudowany blok konfiguracji 0x1400. V1.0 deklaruje błędne UINT33..UINT63 przy czterobajtowych rezystancjach, podczas gdy V1.1 poprawia na UINT32. V1.0 ma temperaturę alarmu i powrotu 0x1116 oraz PWM i timestamp PVD, które V1.1 pomija. HeatCurrent zmienia UINT16 na INT16. Dwa dodatkowe alarmy V1.1 nie mają numeru bitu; nie przypisujemy im numerów. Procent SoC jest w V1.1 wydrukowany przy sąsiednim BalanSta; skala procentowa wynika z V1.0, a nie z jednoznacznego wiersza V1.1.
- Niejasne/skonfliktowane wpisy pozostają w katalogu z uwagami, nie w gotowym dekoderze.

## Pasmo RS485-2 z YamBMS jako jedynym masterem: osobny kontrakt

Ogólny Modbus jest protokołem request/response, w tym producent nie podaje mapy pasywnych ramek 55 AA EB 90. W otwartych dokumentach nie znaleziono pierwotnej specyfikacji producenta, która potwierdzałaby pełne mapowanie DATA/SETUP dla FW15.41 i FW19. Dokumentacja producenta wyświetlacza z 2021 [LCD V1.0](https://jkbmstech.com/wp-content/uploads/2026/11/JK-BMS-Display-Communication-Protocol-V1.0.pdf) używa innej rodziny nagłówków i nie stanowi dowodu kompatybilności. Instrukcja [LCD 7.0 TTL-P](https://www.jkbms.net/downloads/files/manuals-2026.07/LCD-7.0-TTL-P-User-Manual-V1.0.pdf#page=11) osobno wymienia protokół PB LCD oraz Modbus.

| Grupa | Pasywny status na podstawie niezależnych obserwacji | Co dalej |
|---|---|---|
| Bieżące wartości: cele, napięcie/prąd/moc, SoC, SoH, temperatury, balans, alarmy, rezystancje przewodów, liczniki | kandydaci DATA; raport z PB1A16S10P FW19, brak potwierdzenia dla docelowych FW | porównać już zapisane surowe ramki z telemetrią każdego konkretnego urządzenia |
| Nastawy napięcia/prądu/temperatury, progi, włączniki, kompensacja przewodów | kandydaci SETUP; raport z PB1A16S10P FW19 | tylko pasywny odczyt, oddzielić flagi nieudokumentowane lub nieodczytane |
| Identyfikacja sprzęt/FW i dodatkowa konfiguracja | urządzenia mogą nie nadawać typu 03 w podsłuchiwanym ruchu; YamBMS w swoim trybie master może to pobierać | odczyt tylko gdy już występuje w istniejącym ruchu, w przeciwnym razie osobny, sprawdzony transport i zgoda |
| Akcje i ustawienia zapisujące | niedostępne w naszym pasywnym trybie TX-off | nie wdrażać sterowania na współdzielonym RS485-2 |
| Rozszerzenia FW19.30, 0x1310/0x1312 | udokumentowana niezależna obserwacja na jednym modelu, nie oficjalna V1.1, brak dowodu pasywnej ramki na naszej magistrali | rozdzielić profile; brak danych = stan nieznany |

Własny projekt nie może utożsamić kodowania BE standardowego Modbus z LE ramki innego protokołu. Nie wymuszamy typu 03, nie dodajemy pseudo-mastera, nie otwieramy dodatkowego klienta TCP, nie uruchamiamy aktywnego skanowania. Brak wiadomości nie oznacza zera. Zarządzanie przyszłe tylko przez zweryfikowany osobny transport (np. BLE), bez ingerencji w YamBMS / RS485-2 i domyślnie wyłączone. Rozdzielamy odczyt, telemetrię MQTT, ustawienia i akcje.

### Uzupełniające źródła empiryczne — oddzielna warstwa dowodów

- [YamBMS JK-PB, tryby 1/2](https://github.com/Sleeper85/esphome-yambms/blob/main/documents/README/BMS_JK-PB.md#mode-1-vs-mode-2): dokumentacja autora rozróżnia zwykłe podsłuchiwanie od pracy mastera; część identyfikacji nie występuje w samym podsłuchu. Nie jest źródłem oficjalnej mapy rejestrów.
- [Syssi BLE protocol design](https://github.com/syssi/esphome-jk-bms/blob/main/docs/protocol-design-ble.md): niezależna dokumentacja reverse engineering, odrębny transport BLE; jej offsetów nie kopiujemy do dekodera RS485.
- [thebitrock, testy JK-PB2A16S20P V19.30](https://github.com/thebitrock/jkbms/blob/main/docs/charging-and-soc.md#25-how-to-read-the-stage): pomiar dwóch dodatkowych pól statusu ładowania, porównany z BLE. Wyłącznie ta wersja potwierdzona przez autora; nie rozszerzamy na 15.41 ani 19.27. 
- [fancyui, własne ramki V19](https://github.com/fancyui/Gobel-Battery-HA-Integration/blob/main/JK-BMS-55AA-Protocol_EN.md): opis pomiarów innego modelu PB1A16S10P, z kandydatami grup DATA/SETUP, LE i rodzajem końcówki. Materiał zawiera niespójność w etykietach przykładu nagłówka i różną długość końcówek, więc nie uznajemy go za uniwersalną definicję. Nie kopiujemy ramek ani komend.

## Dalsza weryfikacja offline

Potrzebujemy istniejących zapisów rzeczywistych typów DATA/SETUP/ewentualnego INFO z każdego HW/FW, z potwierdzonym adresem magazynu i znacznikiem czasu; porównań tych samych pól z istniejącą telemetrią HA (bez tajemnic i danych identyfikujących sieć). Dopiero wtedy powstanie tabela `observed` dla konkretnego modelu i firmware. Zewnętrzni autorzy nie potwierdzają naszej konfiguracji. Nie konstruować brakujących wartości z sąsiednich pól.

### Test pokrycia adresów źródłowych

Opcjonalny `verify_sources.py` weryfikuje sumy SHA256 obu PDF i porównuje każdy drukowany adres na fizycznych stronach map. Uruchomiono z pobranymi egzemplarzami: **15 stron, brak pominiętych adresów**, trzy kontynuacje wierszy między stronami (maski alarmów i grzanie) uwzględnione jawnie. To kontrola pokrycia adresów, a nie potwierdzenie poprawności firmware ani pełnego znaczenia każdego pola.
