# Lager – Documentation

Keep track of your stock (freezers, pantry, cans) and move items between the stock and
the **Shopping List** add-on from this repository.

## Features

- Areas, pre-filled with "Gefrierschrank", "Kühlschrank" and "Vorratsschrank" on first
  start; rename, reorder, delete or add your own via menu ⋯ → Bereiche. Areas marked as
  freezer (❄) pre-fill the freeze date with today
- Per item: name, quantity, unit, best-before date (MHD), freeze date, minimum stock,
  note
- −/+ buttons to take items out or add more; at 0 the item stays as "leer"
- Filters "Läuft bald ab" (MHD within 7 days or past) and "Nachkaufen" (below minimum
  stock), plus search
- **Barcode scanning** (button above +) – camera, photo or a USB/Bluetooth scanner,
  see [Scanning](#scanning)
- **Importieren** (menu ⋯) – text or CSV with an editable preview, see
  [Import](#import)
- Name suggestions while typing, from your stock and from the Shopping List's history
- **🛒 Auf die Einkaufsliste** – adds the item to the first shopping list (with the
  amount missing to reach the minimum stock); nothing is added twice
- **Einkauf einräumen** (menu ⋯) – shows the checked-off items of a shopping list;
  choose area and best-before date per item, and they move into the stock and are
  removed from the shopping list. Equal items (same name, area, unit and dates) are
  merged by adding up the quantity.

## Scanning

Tap the barcode button above **+**. EAN/UPC barcodes, Code 128/39, ITF, QR and
DataMatrix codes are recognised.

- **Live camera** – needs Home Assistant to be opened via **HTTPS** (e.g. Nabu Casa or
  your own certificate); browsers and the companion app only allow camera access on
  secure pages. Allow camera access when asked.
- **📷 Foto vom Barcode aufnehmen** – works without HTTPS: take a photo, the code is
  read from it.
- **Code eintippen** – type the number below the barcode.
- **Hand scanner** – USB or Bluetooth scanners that act as a keyboard work on the main
  screen without opening anything: just scan.

After a scan you see which entries of that product are in stock, with −/+ to take one
out or add one. **Einlagern…** opens the usual form, pre-filled with name, unit and
area. Unknown codes: enter a name once – the pantry remembers the code with name, unit
and area, so the next scan finds it right away.

For codes it doesn't know yet, the pantry asks [Open Food Facts](https://world.openfoodfacts.org)
for the product name (only the barcode number is sent). Turn this off with
`product_lookup: false`.

## Import

Menu **⋯** → **📥 Importieren**: paste text or choose a `.txt` / `.csv` file, pick the
area for lines that don't name one, press **Vorschau**, adjust or untick rows, then
import. Areas that don't exist yet are flagged in the preview and can be created with
**Anlegen**. Items with the same name, area, unit and dates are added up instead of
duplicated.

**Text** – one item per line; a line ending in `:` selects the area for the lines
below it:

```
Gefrierschrank:
2x Erbsen
500 g Hackfleisch 31.03.2027
4 Portionen Bolognese

Vorratsschrank:
- Reis 2027-06-30
- 3 Dosen Tomaten
Nudeln 03/2027
```

- Bullets (`-`, `*`, `•`, `[ ]`, `1.`) and empty lines are ignored.
- A leading number becomes the quantity, with a unit if one follows: `2x`, `3`,
  `500 g`, `1,5 kg`, `3 Dosen`, `4 Portionen`, …
- A date at the end becomes the best-before date (MHD): `31.03.2027`, `31.03.27`,
  `2027-03-31`, or `03/2027` (= end of that month). `MHD 31.03.2027` works too.
- Lines before the first area line go to the area chosen in the dialog.

**CSV** – comma, semicolon or tab separated; columns are found by their header, all
except the name are optional:

```
Artikel;Menge;Einheit;Bereich;MHD;Eingefroren;Mindestbestand;Notiz
Bolognese;4;Portionen;Gefrierschrank;31.12.2027;01.12.2026;2;vom Sonntag
Erbsen;2;Beutel;Gefrierschrank;03/2027;;1;
Reis;1;kg;Vorratsschrank;2027-06-30;;;Basmati
```

| Column | Accepted headers |
|---|---|
| Name (required) | `Artikel`, `Name`, `Produkt`, `Bezeichnung`, `Item`, `Was` |
| Quantity | `Menge`, `Anzahl`, `Stück`, `Quantity`, `Qty` |
| Unit | `Einheit`, `Unit` |
| Area | `Bereich`, `Lagerort`, `Lager`, `Ort`, `Fach`, `Area` (matched by name) |
| Best-before | `MHD`, `Haltbar bis`, `Haltbarkeit`, `Ablaufdatum`, `Best before` |
| Freeze date | `Eingefroren`, `Eingefroren am`, `Einfrierdatum`, `Frozen` |
| Minimum stock | `Mindestbestand`, `Min`, `Minimum` |
| Note | `Notiz`, `Bemerkung`, `Kommentar`, `Note` |

Dates accept the same formats as in text. Without a recognised header row, the first
column is the name and the second the quantity. Values containing the separator must
be quoted, e.g. `"Kaffee, gemahlen"`.

## Configuration

| Option | Default | Description |
|---|---|---|
| `log_level` | `info` | Logging verbosity |
| `shopping_list_url` | `""` | Base URL of the Shopping List add-on. Leave empty: it is found automatically when both add-ons are installed from this repository. |
| `shopping_list_api_key` | `""` | Only needed if `api_key` is set in the Shopping List add-on. |
| `product_lookup` | `true` | Look up unknown barcodes in Open Food Facts. |

Without a reachable Shopping List the pantry works on its own; the integration buttons
are disabled.

## API

The add-on is reachable through HA Ingress only. Full schemas are in the OpenAPI docs at
`/docs`.

```
GET/POST      /api/v1/areas
PATCH/DELETE  /api/v1/areas/{id}          (delete only when the area is empty)
PATCH         /api/v1/areas/reorder
GET/POST      /api/v1/stock?area_id=&expiring_within_days=&needs_restock=
PATCH/DELETE  /api/v1/stock/{id}
POST          /api/v1/stock/{id}/adjust        (body: {"delta": -1})
POST          /api/v1/stock/{id}/to-shopping   (body: {"list_id": null, "quantity": "2x"})
GET           /api/v1/shopping/status | /lists | /items?list_id=&checked=
POST          /api/v1/import/preview     (body: {"format": "text"|"csv", "content": "...", "default_area_id": 1})
POST          /api/v1/stock/bulk         (body: {"items": [{"name": "Reis", "area_id": 1}, ...]})
POST          /api/v1/shopping/put-away
GET           /api/v1/suggestions?q=
GET           /api/v1/barcodes/lookup?code=   (saved product, else Open Food Facts, plus matching stock)
GET/PUT       /api/v1/barcodes           (PUT body: {"code": "4006381333931", "name": "Haferflocken", "unit": null, "area_id": 3})
DELETE        /api/v1/barcodes/{id}
```
