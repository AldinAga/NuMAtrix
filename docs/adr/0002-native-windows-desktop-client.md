# ADR-0002: Native Windows desktop client

- Status: Accepted
- Date: 2026-12-23
- Decider: owner (project requirement)

## Context
The owner requires a native Windows application and excludes a browser-based ERP. The inherited Masterplan v1.1 proposed a web client, which contradicts this.

## Decision
The primary client is a native Windows desktop application. Web surfaces are limited to integrations such as WooCommerce.

## Consequences
- Direct access to printers, scanners, scales and smart card readers, and keyboard-first data entry.
- Client deployment and version compatibility must be managed: signed packages, automatic update, and a backend that supports the current and the previous client version.

## Alternatives
Browser client or a browser shell such as Electron: excluded by the requirement.

## Validation
Not applicable; owner requirement. The UI framework is decided in ADR-0004.
