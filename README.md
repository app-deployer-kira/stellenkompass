# Stellenkompass einrichten

1. Auf github.com ein neues Repository anlegen, z. B. `stellenkompass`, Sichtbarkeit **Public**, ohne README.
2. Unter **Settings > Pages** bei **Source** die Option **GitHub Actions** wählen.
3. Im Repository **Add file > Upload files** wählen und `index.html`, `data.js`, `update.py` und `README.md` hochladen. **Commit changes**.
4. **Add file > Create new file**, als Namen genau `.github/workflows/update.yml` eintippen, den Inhalt der Datei `update.yml` hineinkopieren, **Commit changes**.
5. Unter **Actions** warten, bis der Lauf grün ist. Die Adresse lautet dann `https://DEINNAME.github.io/stellenkompass/`.
6. Test der Aktualisierung: **Actions > Stellen aktualisieren > Run workflow**. Danach zeigt die Seite das heutige Datum.

Status und Notizen bleiben im Browser der Person, die die Seite nutzt. Sie landen nicht auf GitHub.
Schlägt die Suche fehl, bleibt der letzte Stand online und der Lauf wird rot.
