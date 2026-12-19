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
- **Importieren** (menu ⋯) – paste text or load a `.txt`/`.csv` file, check the
  editable preview, then import. Text: one item per line, leading quantities ("2x",
  "500 g") and a trailing date as best-before ("Reis 31.03.2027"); a line ending in a
  colon ("Gefrierschrank:") selects the area for the following lines. CSV: columns
  detected by header (Artikel, Menge, Einheit, Bereich, MHD, Eingefroren,
  Mindestbestand, Notiz). Unknown areas can be created from the preview. Equal entries
  are merged.
- Name suggestions while typing, from your stock and from the Shopping List's history
- **🛒 Auf die Einkaufsliste** – adds the item to the first shopping list (with the
  amount missing to reach the minimum stock); nothing is added twice
- **Einkauf einräumen** (menu ⋯) – shows the checked-off items of a shopping list;
  choose area and best-before date per item, and they move into the stock and are
  removed from the shopping list. Equal items (same name, area, unit and dates) are
  merged by adding up the quantity.

## Configuration

| Option | Default | Description |
|---|---|---|
| `log_level` | `info` | Logging verbosity |
| `shopping_list_url` | `""` | Base URL of the Shopping List add-on. Leave empty: it is found automatically when both add-ons are installed from this repository. |
| `shopping_list_api_key` | `""` | Only needed if `api_key` is set in the Shopping List add-on. |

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
```
