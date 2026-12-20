# Roadmap – ha-pantry

## v0.1 ✅ (2026-12-19)

- [x] User-defined areas with freezer flag; generic defaults on first start
      ("Gefrierschrank", "Kühlschrank", "Vorratsschrank")
- [x] Stock items: name, quantity, unit, best-before, freeze date, minimum stock, note
- [x] −/+ adjust, filters (expiring within 7 days, needs restock), search
- [x] Stock → Shopping List (one item, duplicate check, missing amount as quantity)
- [x] Shopping List → stock ("Einkauf einräumen", merges equal entries, removes the
      items from the list)
- [x] Name suggestions from stock and Shopping List history
- [x] Import from text (area headers, quantities, trailing best-before date) and CSV,
      with editable preview and creation of missing areas

## v0.2 – Barcode scanning (2026-12-20)

- [x] Scan in the UI: live camera (`barcode-detector` / zxing-wasm, wasm served by the
      add-on itself; native `BarcodeDetector` where available), photo fallback for
      non-HTTPS setups, manual entry
- [x] Keyboard-wedge hand scanners on the main screen
- [x] Remembered code → name/unit/area (`barcode` table); unknown EAN/UPC looked up in
      Open Food Facts (option `product_lookup`)
- [x] Scan result: matching stock with −/+, "Einlagern…" with pre-filled form

## Open / ideas

- [ ] Scanner satellite (e.g. Raspberry Pi with a hand scanner in the pantry): needs a
      way in from outside Ingress – optional direct port with API key, like the
      Shopping List – and a `POST /scan` endpoint with a mode (take out / put in) that
      works without UI interaction

- [ ] Automatically add to the shopping list when an item drops below minimum stock
      (currently one tap)
- [ ] Individual packages with their own dates instead of one quantity per entry
- [ ] HA sensors / notifications for expiring items
- [ ] "Ins Lager" button directly in the Shopping List UI
