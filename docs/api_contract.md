# API Contract

The lab exposes a versioned logical contract for downstream clients:

- request: `SupportTicket`
- response: `TicketResolution`
- schema version: `v1`

The Python workflow owns AI reasoning and safety gates. A .NET desktop integration should consume only schema-validated DTOs from a versioned REST or gRPC boundary and should never consume unstructured model text directly.

Breaking response changes require a new major schema version. Additive optional fields may remain in `v1` if clients can ignore unknown fields.
