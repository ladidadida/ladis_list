# ha-pantry

Lager / pantry add-on for Home Assistant: keep track of what is in your freezers,
cupboards and cans, and move things between your stock and the Shopping List add-on.

## Features

- **Areas** – split your stock into your own areas (freezers, cupboards, cellar
  shelves, …); mark freezers so the freeze date is filled in automatically
- **Per item** – name, quantity and unit, best-before date (MHD), freeze date, minimum
  stock and a note
- **Quick take-out** – −/+ buttons on every item; empty items stay visible until deleted
- **Filters** – "Läuft bald ab" (best-before within 7 days) and "Nachkaufen" (below
  minimum stock), plus a search box
- **Shopping List integration** – send an item to the shopping list with one tap, and
  put away checked-off shopping items into the pantry ("Einkauf einräumen")
- **Barcode scanning** – camera, photo or hand scanner; remembers your products and
  looks up unknown ones in Open Food Facts
- **Import** – paste text or load a CSV file, with an editable preview (examples in
  [DOCS.md](DOCS.md#import))
- **Persistent storage** – all data lives in `/data/pantry.db` (SQLite), included in HA
  backups

See [DOCS.md](DOCS.md) for configuration and details.
