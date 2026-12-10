# CLAUDE.md

Personlig lärosajt: presentation, artiklar och öppna kurser, på svenska och engelska.
Byggd i Django. Innehållet är Markdown-filer i `content/`.

## Nuvarande fas

Fas 0–1. Uppdatera den här raden när en fas är klar.

Koden för fas 1 är byggd och testad: laddare, artiklar, kurser, om mig, kunskaper, lärresa, RSS,
sitemap, delningsmetadata, felsidor, Dockerfile och CI. Det som återstår:
- Eget innehåll. Allt i `content/` är exempeltext (märkt "exempel") som ska bytas ut.

Sajten är deployad på Render: <https://sebastianohmanpage.onrender.com>. Koden finns på GitHub
(`n1mro/SebastianOhmanPage`) och CI kör på push till `main` och på pull requests. HSTS är påslaget med en kort tid
(`DJANGO_HSTS_SECONDS=3600`, satt i Render).

Render-tjänsten är skapad för hand (Web Service, inte Blueprint, som krävde betaluppgifter), så inställningarna
finns bara i Renders gränssnitt. De ska vara:
- Docker, gren `main`, region Frankfurt
- Auto-Deploy: After CI Checks Pass
- Health Check Path: `/healthz/`
- Miljövariabler: `DJANGO_SECRET_KEY` (genererad i Render) och `DJANGO_HSTS_SECONDS`

Ingår INTE ännu, bygg inte utan att jag ber om det:
- konton, inloggning, sparade framsteg, quiz (fas 2)
- betalning och kunskapskontroller (fas 3)
- admin-gränssnitt för innehåll

## Stack

- Python, Django (senaste stabila version), Djangos mallspråk
- markdown-it-py, python-frontmatter, Pygments
- SQLite i fas 1, PostgreSQL från fas 2
- uv för paket, ruff för lint och format, pytest för tester
- WhiteNoise för statiska filer, gunicorn som produktionsserver
- pyyaml (YAML-filer) och pytest-django (tester)
- Docker, Render (EU) och GitHub Actions för drift
- Egen CSS med variabler, inget CSS- eller JavaScript-ramverk

Lägg inte till nya beroenden utan att fråga först.

## Kommandon

```bash
uv sync                          # installera beroenden
DJANGO_DEBUG=1 uv run python manage.py runserver   # utan DJANGO_DEBUG kräver appen DJANGO_SECRET_KEY
uv run pytest                    # tests/settings.py sätter debug själv
uv run ruff check . && uv run ruff format .
uv run python manage.py makemessages -l sv -l en --ignore=.venv --ignore=staticfiles
uv run python manage.py compilemessages --ignore=.venv
docker build -t my-own-page .
uv run python scripts/build_pygments_css.py        # efter ändrad --color-code-bg i site.css
```

- Designen: egen CSS med variabler i `static/css/site.css`, ljust och mörkt läge via `prefers-color-scheme`, systemtypsnitt.
  `static/css/pygments.css` är genererad, redigera den inte för hand. `tests/test_design.py` vaktar kontrasten (minst 4,5:1)
  i båda lägena, så definiera varje färgvariabel i båda blocken.

- `makemessages` och `compilemessages` behöver gettext (`msgfmt`, `xgettext`). På den här datorn ligger de i
  `C:\msys64\usr\bin`, som inte är i PATH.
- `.mo`-filerna är gitignorerade. Dockerfile och CI kompilerar dem själva.
- Nya texter i mallar och kod: lägg den svenska översättningen i `locale/sv/LC_MESSAGES/django.po` och kompilera. Annars visas engelska.
- Justera listan om kommandona ändras.

## Struktur

```text
config/            Django-inställningar och urls
apps/core/         bas-mallar, startsida, språkväljare
apps/content/      laddar, validerar och cachar Markdown och YAML
apps/pages/        om mig, kunskaper, lärresa
apps/articles/     artiklar, taggar, RSS
apps/courses/      kurser och lektioner
content/           allt innehåll (Markdown och YAML)
templates/  static/  locale/  tests/
Dockerfile  .github/workflows/ci.yml
```

- `apps/core/` har också sitemap, robots.txt, hälsokontroll (`/healthz/`) och mall-taggarna `share_meta` och `url_in_language`.
- `tests/settings.py` är inställningarna för pytest. `tests/fixtures/content_ok/` är giltigt exempelinnehåll för laddartester.

## Innehållsregler

- Varje artikel är en mapp: `content/articles/<slug>/index.sv.md` och `index.en.md`.
- Varje kurs: `content/courses/<slug>/course.<språk>.md` och `lessons/NN-<slug>.<språk>.md`.
- Mappnamnet (slug) är adressen och ett stabilt id. Byt aldrig namn på en publicerad slug.
- Metadata överst i varje fil: `title`, `date`, `tags`, `status` (`published` eller `draft`), `summary`.
- Utkast får aldrig visas publikt, inte heller i RSS eller sitemap.
- Ogiltig metadata ska stoppa starten med ett tydligt fel som namnger filen.
- Kunskaper och lärresa ligger i `content/skills.yaml` och `content/learning.yaml`.
- Okända metadatafält avvisas (stavfel ska synas). Lektioner kan ha `articles: [slug, ...]` för länkar till artiklar.
- Bilder ligger i artikelmappen och används med relativ sökväg: `![text](bild.png)`. Bara bildfiler serveras, aldrig `.md` eller utkast.
- Innehåll får finnas på bara ett språk. Det visas på sitt språk och märks i den andra språkversionens listor.
- Kurs: lektionsnumren (`NN`) måste vara unika och lika i båda språken. En kurs som är utkast på alla språk döljer sina lektioner.
- Skriv eller ändra inte mina artiklar och texter om jag inte ber om det. Kod och innehåll är olika uppgifter.

## Språk

- Adresser: `/sv/...` och `/en/...` via `i18n_patterns`. Standardspråk: svenska (bekräftat). `/` går alltid till `/sv/`, oavsett webbläsarens språk.
- Alla gränssnittstexter i mallar och kod går genom Djangos översättning (`{% trans %}`, `gettext`).
- Varje ny sida ska fungera på båda språken och ha länk till sin motsvarighet.
- Kod, kommentarer, commit-meddelanden och variabelnamn på engelska.

## Kodregler

- Serverrenderad HTML. Inget JavaScript i fas 1 om det inte behövs.
- Semantisk HTML, tangentbordsnavigering och god kontrast.
- Inga cookies som kräver samtycke i fas 1.
- Hemligheter och miljöinställningar läses från miljövariabler, aldrig från repot. Se `.env.example`.
- En egen användarmodell (`AUTH_USER_MODEL`) ska finnas från första migreringen.
- Innehållsladdaren ska vara ren Python utan Django-beroenden, så att den är lätt att testa.
- Varje ny vy får minst ett test. Innehållsladdaren testas med exempelfiler i `tests/fixtures/`.

## Arbetssätt

- Små steg: en funktion per ändring, kör `pytest` och `ruff` innan du säger att något är klart.
- Fråga när ett krav är oklart i stället för att gissa.
- Föreslå en plan innan större ändringar eller ändringar i mappstrukturen.
- Projektdokumentet (krav, arkitektur, fasplan) är källan. Säg till om koden behöver avvika från det.
