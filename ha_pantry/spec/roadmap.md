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

## Open / ideas

- [ ] Automatically add to the shopping list when an item drops below minimum stock
      (currently one tap)
- [ ] Individual packages with their own dates instead of one quantity per entry
- [ ] HA sensors / notifications for expiring items
- [ ] Barcode scanning
- [ ] "Ins Lager" button directly in the Shopping List UI
