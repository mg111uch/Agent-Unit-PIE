# Vault export note (H02)

New note only; no existing `digital_twins/` file was edited.

`modules.data_vault.export` exports vault rows into the frozen `city_state`
shape read-only:

- `anchor_rows(store, city_id, fields=None, allow_non_city=False)` returns the
  latest observation per field, only when its truth tier may anchor.
- Non-city scopes are refused by default because frozen `city_state` has no
  `scope` attribute; the override is explicit.
- `city_state_fields()` calls `city_state.field(...)` and adds
  `vault_observation_id` and `geography.scope` as extra keys.
- Imputed/placeholder rows never become anchors; calibration must keep using
  `city_state.is_placeholder()` on exported data.

The vault is additive: `city_state`, `city_series` and `city_adapters` stay
frozen and remain the TWN contract. No reverse sync (vault -> series) exists.
