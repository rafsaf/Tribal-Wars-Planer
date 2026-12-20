# Polityka prywatności i regulamin Serwisu Plemiona Planer

## 1. Informacje ogólne

Niniejszy dokument określa, jak przetwarzane i chronione są dane osobowe Użytkowników w serwisie https://plemiona-planer.pl, zwanym dalej Serwisem, określa ich prawa i obowiązki oraz wyjaśnia zasady przechowywania wszelkich wprowadzonych danych. Serwis jest narzędziem do planowania akcji w grze Plemiona / Tribal Wars (InnoGames) i nie jest powiązany z jej wydawcą. Założenie Konta i korzystanie ze strony jest darmowe.

Administratorem danych osobowych jest Właściciel Serwisu (zob. punkt 10).

## 2. Jakie dane przetwarzamy i dlaczego

Serwis nie korzysta z Google Analytics ani innych narzędzi śledzących Użytkowników opartych o cookies.

Przetwarzamy następujące dane:

- **Dane konta** – adres e-mail, nazwa użytkownika, hasło (wyłącznie w postaci haszowanej), data rejestracji i ostatniego logowania, wybrany język interfejsu oraz ustawienia logowania dwuetapowego (2FA). Adres e-mail wykorzystujemy do aktywacji konta, resetu hasła, kodów logowania, potwierdzeń płatności, informacji o planowanym usunięciu nieaktywnego konta oraz w bardzo istotnych sprawach dotyczących Serwisu. Podstawa prawna: art. 6 ust. 1 lit. b RODO (świadczenie usługi).
- **Dane wprowadzane do Serwisu** – rozpiski, cele, zbiórki wojsk i inne dane z gry. Podstawa prawna: art. 6 ust. 1 lit. b RODO.
- **Historia płatności** – kwota, waluta, data i okres Konta Premium. Podstawa prawna: art. 6 ust. 1 lit. c RODO (obowiązki księgowe i podatkowe).
- **Logi serwera** – adres IP, data, żądany adres URL i user-agent przeglądarki. Wykorzystywane wyłącznie w celu zapewnienia bezpieczeństwa i ochrony przed nadużyciami (np. limit prób logowania i wysyłki e-maili). Podstawa prawna: art. 6 ust. 1 lit. f RODO (prawnie uzasadniony interes).
- **Raporty błędów** – w przypadku błędu aplikacji do usługi Sentry wysyłany jest raport techniczny, z którego usuwane są adres IP, dane Użytkownika i cookies. Podstawa prawna: art. 6 ust. 1 lit. f RODO.

## 3. Cookies, statystyki i ochrona przed botami

Serwis używa wyłącznie niezbędnych cookies:

- `django_language` – zapamiętuje wybrany język (ok. 1 rok),
- `csrftoken` – ochrona przed atakami CSRF,
- `sessionid` – sesja zalogowanego Użytkownika.

Do anonimowych statystyk odwiedzin używamy Plausible Analytics utrzymywanego na naszej własnej infrastrukturze. Plausible nie używa cookies, nie przechowuje adresów IP i nie pozwala na identyfikację Użytkownika.

Formularze rejestracji, logowania, resetu hasła i ponownego wysłania linku aktywacyjnego są chronione mechanizmem ALTCHA (proof-of-work). Weryfikacja odbywa się w przeglądarce i na serwerze Serwisu, bez cookies.

## 4. Nie udostępniamy wprowadzonych danych

Celem tego Serwisu jest świadczenie usług szeroko pojętego Planera Akcji do gry Plemiona / Tribal Wars, uwzględniając wprowadzanie wrażliwych danych z tej gry przy okazji każdej rozpiski, tworzenie celów do ataku i rozkazów, wreszcie rozsyłanie ich graczom.

Z tego powodu kluczowym celem jest NIEDOPUSZCZENIE z jakiegokolwiek powodu do udostępnienia danych dowolnego Użytkownika innemu Użytkownikowi lub osobie trzeciej. Możliwy wgląd przez Właściciela Serwisu (zob. punkt 10) w ich treść następuje JEDYNIE w następujących przypadkach:

- na prośbę właściciela danych (po zweryfikowaniu jego tożsamości), np. celem pomocy w obsłudze niezrozumiałej funkcji, ale też w przypadku niektórych zgłoszonych błędów, które tego wymagają,
- w celu ułatwienia lub umożliwienia dalszej pracy przy rozwoju strony (niektóre funkcje wymagają jak najrealniejszych danych),
- w ramach współpracy z instytucjami państwowymi, np. sądami, w przypadkach, gdy jest to prawnym obowiązkiem Właściciela.

## 5. Dostawcy usług

Korzystamy z usług zewnętrznych dostawców, którzy przetwarzają dane w naszym imieniu. Zmiana dostawców może nastąpić bez zmiany niniejszego dokumentu, z zachowaniem tego samego poziomu ochrony danych. Aktualnie są to:

- **Oracle Cloud** (https://www.oracle.com/pl/cloud/) – serwery i baza danych,
- **Google Cloud** (https://cloud.google.com/) – zaszyfrowane kopie zapasowe bazy danych,
- **Amazon Web Services** (https://aws.amazon.com/) – wysyłka e-maili (Amazon SES), w tym informacje o doręczeniu, odbiciu i zgłoszeniu wiadomości jako spam; adresy, na które doręczenie trwale się nie powiodło lub które zgłosiły spam, są zapisywane,
- **OVHcloud** (https://www.ovhcloud.com/pl/) – usługi DNS,
- **Sentry** (https://sentry.io/, region UE) – raporty błędów (zob. punkt 2),
- **Stripe** (https://stripe.com/) – obsługa płatności (zob. punkt 7),
- **Yubico** (https://www.yubico.com/) – weryfikacja kodów YubiKey, wyłącznie jeśli Użytkownik wybierze tę metodę logowania dwuetapowego,
- **CDN** – biblioteki JavaScript, style i czcionki są ładowane z cdnjs.cloudflare.com, cdn.jsdelivr.net, unpkg.com, cdn.datatables.net oraz fonts.googleapis.com; dostawcy ci otrzymują adres IP przeglądarki w momencie pobierania plików.

Niektórzy dostawcy (np. Stripe, dostawcy CDN) mogą przetwarzać dane poza Europejskim Obszarem Gospodarczym na podstawie standardowych klauzul umownych lub EU-US Data Privacy Framework.

Staramy się ograniczyć do minimum ryzyko wycieku danych, postępując zgodnie z rekomendacjami dostawców w sprawach bezpieczeństwa.

## 6. Przechowywanie i usuwanie danych

- Konta nieaktywowane są usuwane po 24 godzinach od rejestracji.
- Rozpiski są usuwane po 35 dniach od utworzenia, a strony z rozkazami dla graczy po 30 dniach.
- Konta nieużywane od 2 lat są usuwane wraz z wszystkimi danymi. Na 7 dni przed usunięciem Użytkownik otrzymuje e-mail z ostrzeżeniem; zalogowanie się w tym czasie wstrzymuje usunięcie.
- Użytkownik może w każdej chwili samodzielnie usunąć konto w ustawieniach profilu. Konto jest trwale usuwane po 7 dniach, a do tego czasu usunięcie można anulować linkiem z e-maila.
- Po usunięciu konta statystyki są anonimizowane, a historia płatności jest przechowywana bez powiązania z kontem przez okres wymagany przepisami podatkowymi.
- Logi serwera są przechowywane maksymalnie 3 tygodnie.
- Zaszyfrowane kopie zapasowe bazy danych są nadpisywane zgodnie z cyklem tworzenia kopii, więc usunięte dane znikają również z nich po pewnym czasie.

## 7. Konto Premium

Na stronie istnieje możliwość kupna Konta Premium na czas podany w zakładce Premium. Należy przeczytać opis dostępny bezpośrednio w zakładce Premium i skorzystać z usługi natychmiastowego zakupu przy wykorzystaniu strony obsługującej płatności https://stripe.com/ (zachęcamy do przeczytania jej polityki prywatności, zasad przetwarzania danych i regulaminu przed dokonaniem płatności). Po dokonaniu płatności na skrzynkę pocztową Użytkownika wysyłane jest automatyczne potwierdzenie płatności. Aby dokonać zwrotu lub złożyć reklamację, należy skontaktować się z Właścicielem Serwisu (zob. punkt 10). Wszelkie wnioski zostaną rozpatrzone w jak najkrótszym czasie, jednak z racji możliwości wystąpienia sytuacji losowych rezerwujemy sobie czas wynoszący 2 tygodnie.

## 8. Prawa Użytkownika

Użytkownik ma prawo do:

- dostępu do swoich danych i otrzymania ich kopii,
- sprostowania danych,
- usunięcia danych i konta (samodzielnie w ustawieniach profilu, zob. punkt 6),
- ograniczenia przetwarzania,
- przenoszenia danych,
- sprzeciwu wobec przetwarzania opartego na prawnie uzasadnionym interesie,
- wniesienia skargi do Prezesa Urzędu Ochrony Danych Osobowych (https://uodo.gov.pl/).

W sprawie realizacji powyższych praw należy kontaktować się z Właścicielem Serwisu (zob. punkt 10).

Użytkownik Serwisu:

- ma obowiązek samemu zapewnić sobie możliwość korzystania ze strony, tzn. posiadać dostęp do internetu, komputer lub telefon, przeglądarkę itp.,
- powinien zgłaszać błędy i nadużycia.

## 9. Prawa i obowiązki Właściciela

Właściciel Serwisu (zob. punkt 10):

- Ma prawo do usunięcia lub zmiany konta Użytkownika, np. w przypadku bezpośredniej prośby zainteresowanego (po zweryfikowaniu tożsamości), ale także w przypadku wszelkich nadużyć, łamania prawa lub niewłaściwego wykorzystywania strony.
- Nie ponosi odpowiedzialności za straty materialne i niematerialne poniesione przez Użytkownika w przypadku korzystania z narzędzi dostępnych na stronie, błędów w oprogramowaniu, wchodzenia w linki na niej dostępne czy instalowania skryptów dostępnych w dokumentacji, nie odpowiada za niewłaściwe korzystanie ze strony ani za straty wynikające z udostępniania konta Użytkownika innym osobom, nie oferuje także wsparcia technicznego. Użytkownik jednocześnie oświadcza, że nie będzie rościł sobie z tego tytułu żadnych praw.
- W najszerszym dopuszczalnym przez prawo zakresie nie ponosi odpowiedzialności za zakłócenia, w tym przerwy w funkcjonowaniu strony, spowodowane siłą wyższą, niedozwolonym działaniem osób trzecich lub niekompatybilnością Serwisu z infrastrukturą techniczną Użytkownika.
- Ma prawo do zmiany niniejszego dokumentu z ważnych przyczyn, w szczególności zmian przepisów prawa, zmian dostawców usług lub zmian funkcjonalności Serwisu. O zmianie Użytkownicy są informowani komunikatem wyświetlanym w Serwisie co najmniej 7 dni przed jej wejściem w życie. Zmiany wymagane przepisami prawa mogą wejść w życie wcześniej.

## 10. Właściciel Serwisu

Rafał Safin

Adres: Rozalin 45, 39-460 Nowa Dęba

E-mail: rafal.safin@rafsaf.pl

Istnieje też możliwość kontaktu we wszelkich sprawach poprzez Discord (nick Rafsaf).

---

Obowiązuje od 27.12.2026.

Wersja obowiązująca 04.02.2023 – 27.12.2026: https://plemiona-planer.pl/static/privacy-policy-04-02-2023.pdf

Wersja obowiązująca 08.06.2021 – 04.02.2023: https://plemiona-planer.pl/static/privacy-policy-08.06.2021.pdf
