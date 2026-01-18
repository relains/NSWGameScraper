# Przewodnik tworzenia Release

## Automatyczne tworzenie release (GitHub Actions)

### Krok 1: Przygotowanie kodu

1. Upewnij się, że wszystkie zmiany są zatwierdzone i wypchnięte do głównej gałęzi:
```bash
git add .
git commit -m "Przygotowanie do release v1.0.0"
git push origin main
```

### Krok 2: Utworzenie tagu

2. Utwórz tag wersji (zgodnie z Semantic Versioning):
```bash
git tag -a v1.0.0 -m "Release v1.0.0"
git push origin v1.0.0
```

### Krok 3: Automatyczny build

3. GitHub Actions automatycznie:
   - Zbuduje wersje dla Windows i Linux
   - Utworzy release na GitHub
   - Doda pliki do pobrania

4. Sprawdź postęp w zakładce "Actions" na GitHub

5. Po zakończeniu, release będzie dostępny w zakładce "Releases"

---

## Ręczne budowanie (lokalne)

### Windows

1. Otwórz PowerShell w katalogu projektu
2. Uruchom skrypt budowania:
```powershell
.\build_windows.bat
```
3. Po zakończeniu znajdziesz plik `NSWGameDownloader-Windows.zip` gotowy do dystrybucji

### Linux

1. Otwórz terminal w katalogu projektu
2. Nadaj uprawnienia wykonywania:
```bash
chmod +x build_linux.sh
```
3. Uruchom skrypt:
```bash
./build_linux.sh
```
4. Po zakończeniu znajdziesz plik `NSWGameDownloader-Linux.tar.gz` gotowy do dystrybucji

---

## Struktura wersji (Semantic Versioning)

Używamy formatu `vMAJOR.MINOR.PATCH`:

- **MAJOR** (v1.0.0 → v2.0.0): Znaczące zmiany, brak kompatybilności wstecznej
- **MINOR** (v1.0.0 → v1.1.0): Nowe funkcje, zachowana kompatybilność wsteczna
- **PATCH** (v1.0.0 → v1.0.1): Poprawki błędów

Przykłady:
- `v1.0.0` - Pierwsza stabilna wersja
- `v1.0.1` - Poprawka błędów
- `v1.1.0` - Nowe funkcje
- `v2.0.0` - Duża aktualizacja

---

## Ręczne tworzenie release na GitHub

Jeśli wolisz ręczne tworzenie release:

1. Zbuduj aplikacje lokalnie (użyj skryptów `build_windows.bat` i `build_linux.sh`)

2. Przejdź do repozytorium na GitHub

3. Kliknij "Releases" → "Draft a new release"

4. Wypełnij formularz:
   - **Tag**: np. `v1.0.0`
   - **Title**: np. `Release v1.0.0`
   - **Description**: Opisz zmiany w tej wersji

5. Dodaj pliki:
   - `NSWGameDownloader-Windows.zip`
   - `NSWGameDownloader-Linux.tar.gz`

6. Kliknij "Publish release"

---

## Testowanie przed release

Przed utworzeniem release zaleca się:

1. Przetestuj aplikację na obu platformach
2. Sprawdź, czy wszystkie zależności są zawarte
3. Upewnij się, że README.md i LICENSE są aktualne
4. Sprawdź, czy wersja w `setup.py` jest poprawna

---

## Rozwiązywanie problemów

### PyInstaller nie znajduje modułów

Dodaj brakujące moduły do listy `hiddenimports` w pliku `build_spec.spec`:
```python
hiddenimports = [
    'brakujący_moduł',
    # ... inne moduły
]
```

### Aplikacja nie uruchamia się na Linuxie

Upewnij się, że użytkownik zainstalował wymagane biblioteki systemowe:
```bash
sudo apt-get install libxcb-xinerama0 libxcb-cursor0 libxkbcommon-x11-0
```

### Zbyt duży rozmiar pliku wykonywalnego

Możesz zmniejszyć rozmiar poprzez:
- Wyłączenie UPX: Zmień `upx=True` na `upx=False` w `build_spec.spec`
- Wykluczenie niepotrzebnych modułów w sekcji `excludes`

---

## Aktualizacja wersji

Przed każdym release zaktualizuj wersję w [setup.py](setup.py):

```python
setup(
    name="nswgame-downloader",
    version="1.0.0",  # <-- Zmień tutaj
    # ...
)
```

---

## Checklist przed release

- [ ] Wszystkie testy przechodzą
- [ ] Dokumentacja jest aktualna
- [ ] Wersja zaktualizowana w `setup.py`
- [ ] CHANGELOG.md zaktualizowany (jeśli istnieje)
- [ ] Aplikacja przetestowana na Windows
- [ ] Aplikacja przetestowana na Linux
- [ ] Tag utworzony z odpowiednią wersją
- [ ] Release notes przygotowane

---

## Wsparcie

W razie problemów z budowaniem lub publikacją release:
1. Sprawdź logi w GitHub Actions
2. Upewnij się, że wszystkie zależności są zainstalowane
3. Sprawdź [dokumentację PyInstaller](https://pyinstaller.org/)
