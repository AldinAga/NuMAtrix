# ADR-0015: Jurisdiction packs, separate from language

- Status: Proposed
- Date: 2026-12-23
- Decider: owner

## Context
Serbian fiscalization, SEF, VAT, accounting, payroll and consumer rules apply to NUMANOVIĆ, not to every future customer. ADR-0009 already isolates the technical adapters.

## Decision
- A jurisdiction pack provides capabilities for one country: fiscalization, e-invoicing, VAT, statutory accounting, payroll, consumer protection.
- The company's tax jurisdiction selects the pack. Language and format are separate settings.
- A missing pack or capability stops the operation. There is no default country.
- Rules carry a validity period and a source.
- Only the Serbian pack is built. The contract is kept small until a second country exists.

## Consequences
- A legal change touches one pack.
- The contract will probably need correction when the second country arrives, because one example cannot prove an abstraction.

## Alternatives
Serbian rules directly in the modules: less work now, but every later country would touch every module. A general rule engine: premature and hard to test.

## Validation
The Serbian pack passes the official test cases, and the test suite contains an invented country that needs no change in the core.
