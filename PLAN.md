# Plan rozwoju aplikacji Textual Pokedex

## 1. Założenia produktu
- Aplikacja terminalowa oparta na bibliotece Textual.
- Styl wizualny inspirowany Pokedexem z gier Nintendo.
- Dane pobierane z PokéAPI.
- Skupiamy się na wysokiej jakości UX: czytelność, animacje, responsywność i wygodna nawigacja klawiaturą.

## 2. Etap 1 – fundament projektu
- Ustawienie środowiska Python.
- Dodanie zależności: textual, httpx, rich.
- Przygotowanie prostego szkieletu aplikacji z głównym ekranem.

## 3. Etap 2 – warstwa danych
- Integracja z PokéAPI.
- Pobieranie listy Pokémonów i szczegółów.
- Caching wyników, aby aplikacja działała płynnie.

## 4. Etap 3 – interfejs użytkownika
- Widok listy Pokémonów.
- Widok szczegółów wybranego Pokémona.
- Wyszukiwanie i filtrowanie.
- Motyw wizualny przypominający prawdziwy Pokedex.

## 5. Etap 4 – doświadczenie Textual
- Wykorzystanie ekranów, widżetów i komponentów Textual.
- Animacje przejść między ekranami.
- Obsługa klawiatury i skrótów.
- Efektowne layouty z podziałem na panel główny i panel szczegółów.

## 6. Etap 5 – dopracowanie
- Poprawa wyglądu i kontrastu.
- Obsługa błędów sieciowych i pustych wyników.
- Testy podstawowej funkcjonalności.
- Przygotowanie do dalszego rozwoju.

## 7. Krok startowy
Na początek zbudujemy:
1. szkic aplikacji,
2. pierwszy ekran z listą Pokémonów,
3. połączenie z API,
4. podstawowy wygląd inspirowany Pokedexem.

## Pytania do ustalenia
1. Czy aplikacja ma być wyłącznie terminalowa, czy chcesz też mieć wersję z bardziej „desktopowym” stylem?
2. Czy preferujesz pełną listę Pokémonów z wyszukiwaniem, czy wersję MVP z kilkoma przykładowymi postaciami?
3. Czy chcesz, aby w pierwszej wersji były widoczne również typy, statystyki i sprite Pokémonów?
4. Czy styl ma być bardziej klasyczny, jak Pokedex z gier Game Boy / Nintendo, czy bardziej nowoczesny i „futurystyczny”?
