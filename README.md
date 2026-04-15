# Shopping Advisor

Lokale Webanwendung zum Erfassen von Lebensmittelpreisen und Vergleichen von Bio- gegenüber konventionellen Produkten.

## Was macht die App?

Du kannst Artikel aus dem Supermarkt erfassen – mit Preis, Menge, Zertifizierung (konventionell, EU-Bio, Demeter, …) und weiteren Merkmalen. Über **Vergleichsgruppen** lassen sich ähnliche Produkte direkt gegenüberstellen, z.B. Vollmilch von Aldi, Rewe und dem Biomarkt. Die App berechnet automatisch den **Preis pro 100g / 100ml** für einen fairen Vergleich.

## Starten

### Mit Docker (empfohlen)

```bash
docker compose up --build
```

Die App läuft dann unter [http://localhost:8000](http://localhost:8000).  
Die SQLite-Datenbank wird unter `./data/shopping_advisor.db` gespeichert und bleibt beim Neustart erhalten.

### Lokal ohne Docker

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/fastapi dev app/main.py
```

Entwicklungsserver mit Auto-Reload startet unter [http://localhost:8000](http://localhost:8000).

---

## Projektstruktur

```
shopping-advisor/
├── app/
│   ├── main.py           # FastAPI-App, Startseite, Jinja2-Globals
│   ├── models.py         # Datenbankmodelle (Product, ProductGroup)
│   ├── database.py       # SQLite-Engine, Session-Dependency
│   ├── utils.py          # Preisberechnung (Preis/100g, /100ml, /Stück)
│   ├── routes/
│   │   ├── products.py   # Routen: Artikel anlegen, bearbeiten, löschen
│   │   └── groups.py     # Routen: Vergleichsgruppen verwalten
│   └── templates/
│       ├── base.html     # Layout: Navigation, Flash-Meldungen, Footer
│       ├── index.html    # Übersicht: Statistiken, zuletzt hinzugefügt
│       ├── products/
│       │   ├── list.html    # Artikelliste mit Filterleiste
│       │   ├── form.html    # Formular (Neu / Bearbeiten) mit Live-Berechnung
│       │   └── detail.html  # Artikeldetail + Gruppenvergleich
│       └── groups/
│           ├── list.html    # Kachelübersicht aller Gruppen
│           ├── form.html    # Gruppe anlegen / bearbeiten
│           └── detail.html  # Vergleichstabelle + Balkengrafik
├── data/                 # SQLite-Datenbank (wird automatisch angelegt)
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── pyproject.toml
```

---

## Datenmodell

### Artikel (`Product`)

| Feld            | Typ         | Beschreibung                                          |
|-----------------|-------------|-------------------------------------------------------|
| name            | Text        | Artikelname, z.B. "Vollmilch 3,5%"                   |
| brand           | Text        | Marke / Hersteller, z.B. "Andechser"                  |
| category        | Text        | Kategorie, z.B. "Milchprodukte"                       |
| certification   | Auswahl     | konventionell, EU-Bio, Demeter, Bioland, Naturland, Fairtrade |
| quantity_amount | Zahl        | Menge, z.B. 1.0                                       |
| quantity_unit   | Auswahl     | g, kg, ml, L, Stück                                   |
| store           | Text        | Laden, z.B. "Rewe"                                    |
| price           | Zahl        | Preis in €                                            |
| price_per_100   | Zahl        | Automatisch berechnet: €/100g, €/100ml oder €/Stück   |
| purchase_date   | Datum       | Kaufdatum                                             |
| notes           | Freitext    | Eigene Anmerkungen                                    |
| group_id        | Referenz    | Zugehörige Vergleichsgruppe (optional)                |

### Vergleichsgruppe (`ProductGroup`)

| Feld        | Typ   | Beschreibung                              |
|-------------|-------|-------------------------------------------|
| name        | Text  | z.B. "Kuhmilch Vergleich"                 |
| description | Text  | Kurzbeschreibung (optional)               |

---

## Technologie

| Komponente   | Technologie                          |
|--------------|--------------------------------------|
| Backend      | Python 3.12+, FastAPI, SQLModel       |
| Datenbank    | SQLite (eine Datei, kein Server)      |
| Templates    | Jinja2 (serverseitig gerendert)       |
| CSS          | Tailwind CSS (via CDN)                |
| Interaktion  | Alpine.js (via CDN, nur Formular)     |
| Deployment   | Docker / Docker Compose               |

Kein Build-Schritt, kein Node.js, kein separater Datenbankserver – die App läuft mit einem einzigen Container.

---

## Nutzung

### Artikel erfassen

1. **Artikel → Artikel hinzufügen**
2. Name, Menge, Einheit und Preis eingeben – der Preis pro 100 wird live berechnet
3. Zertifizierung wählen (konventionell bis Demeter)
4. Optional: Laden, Kaufdatum, Marke, Kategorie, Notizen
5. Optional: einer Vergleichsgruppe zuordnen

### Produkte vergleichen

1. **Vergleichsgruppen → Neue Gruppe** anlegen (z.B. "Hafermilch")
2. Artikel über die Gruppendetailseite hinzufügen (oder beim Anlegen des Artikels direkt zuweisen)
3. Die Gruppendetailseite zeigt:
   - Vergleichstabelle mit Preis/100 für alle Produkte
   - Prozentualen Aufschlag gegenüber dem günstigsten Artikel
   - Balkengrafik zur schnellen Übersicht

### Startseite

Zeigt auf einen Blick:
- Anzahl erfasster Artikel und Vergleichsgruppen
- Durchschnittliche Preisdifferenz Bio vs. konventionell (über alle Artikel)
- Zuletzt hinzugefügte Artikel
