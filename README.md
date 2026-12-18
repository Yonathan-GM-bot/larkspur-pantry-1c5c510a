# Larkspur Pantry

Made by the TRP2 delivery harness. Desk: **fallback** (a guarded generic desk: a model proposes, code checks every action).

`mold.yaml` is what discovery learned (JSON, valid YAML); each rule cites the question or policy page it came from, and each default says why.

## Rules

- **r1** (policy:changes, q:topic-declan-1): Customers may skip, pause or change their box up to 48 hours before the scheduled delivery; after the packing cutoff the change applies to the following week.
- **r2** (policy:changes, q:edge-Missing or damaged i): Missing items are refunded to the customer's card at the meal price if reported within 7 days; spoiled items are credited as store credit only with a photo, otherwise request a photo and do not move money.
- **r3** (policy:allergens): Customers must list allergens in their account; meals containing listed allergens will never be packed for them.
- **r4** (q:edge-You can skip, pause ): Most tickets are skips, pauses and address changes; a few are complaints about missing or spoiled items.
