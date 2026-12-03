# gedenkbot
VS Insta

## Täglicher Lauf

„Posten“ läuft jeden Tag um 8:01 Uhr Berliner Zeit. Ausgelöst wird er von cron-job.org über
`POST https://api.github.com/repos/kulturarbeiten/gedenkbot/actions/workflows/posten.yml/dispatches`
mit dem Body `{"ref":"main"}` und denselben Headern wie beim nestkino-Wecker. Der GitHub-Zeitplan (8:05 und 9:05) dient nur als Rückfall.
Geplante und von außen ausgelöste Läufe nutzen die Variable `STANDARD_MODUS`. Bereits Gepostetes steht in `gepostet.txt` und wird nie doppelt veröffentlicht.
