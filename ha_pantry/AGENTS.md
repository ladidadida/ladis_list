# AGENTS.md – ha-pantry (`ha_pantry`)

Lager / pantry add-on. See the root [AGENTS.md](../AGENTS.md) for repository-wide
conventions; stack and tooling are identical to `ha_shopping_list`.

## Specifics

- Ingress only (port `8101`), no direct port and no API key middleware.
- DB: `/data/pantry.db`, tables `area` and `stock_item`.
- Integration with `ha_shopping_list` goes exclusively through its REST API
  (`services/shopping.py`, `ShoppingListClient`). The pantry never touches the Shopping
  List's database.
- Address of the Shopping List: `shopping_list_url` option, else derived from the
  container hostname (`<repo-hash>-ha-pantry` → `<repo-hash>-ha-shopping-list:8099`),
  else `http://127.0.0.1:8099` for local development (`services/parsing.py`).
- Routes needing the Shopping List depend on `get_shopping_client`; tests override it
  with `FakeShoppingList` from `tests/conftest.py` (an `httpx.MockTransport`).
- Shopping List unreachable → `502` on bridge routes; stock features keep working.
- Barcodes: `services/barcodes.py` (saved mappings, lookup) and `services/products.py`
  (Open Food Facts via `ProductLookup`, dependency `get_product_lookup`, `None` when the
  `product_lookup` option is off; tests override it with `FakeOpenFoodFacts`). The
  frontend's `lib/scanner.ts` must keep the zxing `.wasm` served from the add-on's own
  assets (`locateFile` override) – the library's default is a CDN.

See `spec/roadmap.md` for scope and open items.
