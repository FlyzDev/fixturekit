# Mixed-event projection (alpha 5 candidate)

A single bounded array policy now handles synthetic click, rotation and
unknown event records with optional params and rotate_deg fields.
The event names are an explicit synthetic allowlist; unknown fields
are dropped. Missing optional fields are not synthesized. A present
invalid value fails the whole projection. A numeric string remains
a string and will be rejected by an integer rule.

The motivating internal Tapo consumer parser was tested against integer
rotation values, not a live device. Real timestamp and identity semantics
need separate review. This is not a complete Tapo schema or independent
adoption. Published alpha 4 does not support optional_fields.
