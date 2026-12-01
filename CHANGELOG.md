# Changelog

## 0.1.0a2 (2026-12-01)

- Add an opt-in Overkiz audit profile for selected serial, network and HomeKit setup states.
- Keep generic and Tuya auditing unchanged; MAC placeholder exceptions cannot waive Overkiz semantic checks.
- Add ten unit tests and one installed-plugin test for the new profile.
- Document narrowly scoped Tuya and Overkiz compatibility pilots.

The profile is not a complete Overkiz schema validator or a privacy guarantee.
Use upstream masking and manual review before sharing. Independent security
review is pending.

## 0.1.0a1 (2026-12-01)

Initial experimental alpha: local fixture projection, heuristic auditing,
Tuya diagnostics conversion, pytest and pre-commit integration.
