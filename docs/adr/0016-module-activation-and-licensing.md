# ADR-0016: Module activation on the server, licensing as an extension point

- Status: Proposed
- Date: 2026-12-23
- Decider: owner

## Context
Companies use different modules, and the product may be sold by module, user or location. The business model is not approved, and the owner forbids any mechanism that makes customer data inaccessible.

## Decision
- An operation is allowed when the user has the permission. A new entry also needs an active module and an entitlement. The server checks all three.
- The product has one interface for entitlements. Its only implementation answers "yes".
- A missing entitlement or an inactive module never blocks reading or export, and never changes data.
- Module dependencies are data, checked at activation.

## Consequences
- Licensing can be added later in one place.
- An expired licence protects less than a full stop would. This is intended.
- The rule for corrections that the law requires after expiry must be designed together with licensing.

## Alternatives
Hiding menu items only: not a protection. A purchased licensing component now: cost and dependency without a business model.

## Validation
Prototype tests for inactive module, missing permission and missing entitlement. The business model is decided by the owner (U-32).
