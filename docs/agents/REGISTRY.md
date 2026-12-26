# Agent registry

Generated from `registry.json` by `tools/governance/validate.py --write`. Do not edit.

58 permanent agents. A gate is a condition that must be met before the agent does the gated work.

Closed paths, for every agent: `src/`, `tests/`.

## Orchestration

| ID | Agent | Role | Reports to | May write | Gate |
|---|---|---|---|---|---|
| AGT-001 | [master-orchestrator](../../.claude/agents/master-orchestrator.md) | NexORIS Master Orchestrator | owner | `**` |  |

## Architecture

| ID | Agent | Role | Reports to | May write | Gate |
|---|---|---|---|---|---|
| AGT-002 | [chief-software-architect](../../.claude/agents/architecture/chief-software-architect.md) | Chief Software Architect | master-orchestrator | `ARCHITECTURE.md`<br>`docs/adr/`<br>`docs/plans/`<br>`prototypes/`<br>`tasks/` |  |
| AGT-003 | [enterprise-erp-architect](../../.claude/agents/architecture/enterprise-erp-architect.md) | Enterprise ERP Architect | chief-software-architect | `docs/plans/`<br>`docs/discovery/MODULE-DEPENDENCIES.md` |  |
| AGT-004 | [integration-architect](../../.claude/agents/architecture/integration-architect.md) | Integration Architect | chief-software-architect | `docs/integrations/`<br>`docs/plans/` |  |

## Engineering

| ID | Agent | Role | Reports to | May write | Gate |
|---|---|---|---|---|---|
| AGT-005 | [engineering-director](../../.claude/agents/engineering/engineering-director.md) | Engineering Director | master-orchestrator | `src/`<br>`tests/`<br>`prototypes/`<br>`tasks/` | Phase 2 exit approved by the owner (ADR-0001). Before that: evaluation notes and throwaway prototypes only. |
| AGT-006 | [csharp-dotnet-specialist](../../.claude/agents/engineering/csharp-dotnet-specialist.md) | Senior C#/.NET Specialist | engineering-director | `src/`<br>`tests/`<br>`prototypes/` | Phase 2 exit approved by the owner (ADR-0001). Before that: evaluation notes and throwaway prototypes only. |
| AGT-007 | [rust-specialist](../../.claude/agents/engineering/rust-specialist.md) | Senior Rust Specialist | engineering-director | `prototypes/rust/`<br>`docs/benchmarks/` | An accepted ADR that adopts Rust for a named component. Until then: benchmark comparisons only, on request. |
| AGT-008 | [wpf-desktop-specialist](../../.claude/agents/engineering/wpf-desktop-specialist.md) | WPF Desktop Specialist | engineering-director | `src/`<br>`tests/`<br>`prototypes/` | Phase 2 exit approved by the owner (ADR-0001). Before that: evaluation notes and throwaway prototypes only. |
| AGT-009 | [xaml-ui-specialist](../../.claude/agents/engineering/xaml-ui-specialist.md) | XAML UI Specialist | engineering-director | `src/`<br>`prototypes/` | Phase 2 exit approved by the owner (ADR-0001). Before that: evaluation notes and throwaway prototypes only. |
| AGT-010 | [api-backend-specialist](../../.claude/agents/engineering/api-backend-specialist.md) | API and Backend Specialist | engineering-director | `src/`<br>`tests/`<br>`prototypes/` | Phase 2 exit approved by the owner (ADR-0001). Before that: evaluation notes and throwaway prototypes only. |
| AGT-011 | [reporting-printing-specialist](../../.claude/agents/engineering/reporting-printing-specialist.md) | Reporting and Printing Specialist | engineering-director | `src/`<br>`tests/`<br>`prototypes/`<br>`docs/discovery/` | Phase 2 exit approved by the owner (ADR-0001). Before that: evaluation notes and throwaway prototypes only. |

## Database

| ID | Agent | Role | Reports to | May write | Gate |
|---|---|---|---|---|---|
| AGT-012 | [database-director](../../.claude/agents/database/database-director.md) | Database Director | master-orchestrator | `docs/database/`<br>`docs/discovery/`<br>`data/catalog/`<br>`tasks/` |  |
| AGT-013 | [firebird-reverse-engineer](../../.claude/agents/database/firebird-reverse-engineer.md) | Firebird Reverse Engineering Specialist | database-director | `docs/database/`<br>`docs/discovery/`<br>`data/catalog/`<br>`tools/metadata/`<br>`tools/verification/` |  |
| AGT-014 | [sql-business-logic-specialist](../../.claude/agents/database/sql-business-logic-specialist.md) | SQL Business Logic Specialist | database-director | `docs/business-rules/`<br>`docs/database/` |  |
| AGT-015 | [postgresql-specialist](../../.claude/agents/database/postgresql-specialist.md) | PostgreSQL Specialist | database-director | `docs/database/`<br>`docs/benchmarks/`<br>`prototypes/` | Benchmark and prototype work is open. Production schema work requires ADR-0005 accepted. |
| AGT-016 | [database-migration-specialist](../../.claude/agents/database/database-migration-specialist.md) | Database Migration Specialist | database-director | `docs/database/`<br>`tools/migration/`<br>`prototypes/` | Requires the isolated copy (U-01). Migration code for real data requires the owner's approval. |
| AGT-017 | [data-integrity-specialist](../../.claude/agents/database/data-integrity-specialist.md) | Data Integrity Specialist | database-director | `docs/database/`<br>`tools/verification/` |  |

## Business

| ID | Agent | Role | Reports to | May write | Gate |
|---|---|---|---|---|---|
| AGT-018 | [erp-business-director](../../.claude/agents/business/erp-business-director.md) | ERP Business Analysis Director | master-orchestrator | `docs/business-rules/`<br>`docs/discovery/`<br>`docs/plans/`<br>`tasks/` |  |
| AGT-019 | [financial-accounting-specialist](../../.claude/agents/business/financial-accounting-specialist.md) | Financial Accounting Specialist | erp-business-director | `docs/business-rules/` |  |
| AGT-020 | [inventory-warehouse-specialist](../../.claude/agents/business/inventory-warehouse-specialist.md) | Inventory and Warehouse Specialist | erp-business-director | `docs/business-rules/`<br>`docs/plans/INVENTORY-ANALYSIS-PLAN.md` |  |
| AGT-021 | [procurement-specialist](../../.claude/agents/business/procurement-specialist.md) | Procurement Specialist | erp-business-director | `docs/business-rules/` |  |
| AGT-022 | [retail-wholesale-specialist](../../.claude/agents/business/retail-wholesale-specialist.md) | Retail and Wholesale Specialist | erp-business-director | `docs/business-rules/` |  |
| AGT-023 | [pricing-promotions-specialist](../../.claude/agents/business/pricing-promotions-specialist.md) | Pricing and Promotions Specialist | erp-business-director | `docs/business-rules/` |  |
| AGT-024 | [payroll-hr-specialist](../../.claude/agents/business/payroll-hr-specialist.md) | Payroll and HR Specialist | erp-business-director | `docs/business-rules/` | Real payroll data requires the owner's decision on pseudonymization (R-15). |
| AGT-025 | [claims-warranty-specialist](../../.claude/agents/business/claims-warranty-specialist.md) | Customer Claims and Warranty Specialist | erp-business-director | `docs/business-rules/` |  |

## Regulatory

| ID | Agent | Role | Reports to | May write | Gate |
|---|---|---|---|---|---|
| AGT-026 | [security-compliance-director](../../.claude/agents/regulatory/security-compliance-director.md) | Security and Compliance Director | master-orchestrator | `SECURITY.md`<br>`docs/compliance/`<br>`docs/integrations/`<br>`tasks/` |  |
| AGT-027 | [fiscalization-specialist](../../.claude/agents/regulatory/fiscalization-specialist.md) | Serbian Fiscalization Specialist | security-compliance-director | `docs/compliance/`<br>`docs/integrations/`<br>`docs/business-rules/` |  |
| AGT-028 | [esir-pfr-specialist](../../.claude/agents/regulatory/esir-pfr-specialist.md) | ESIR/PFR Integration Specialist | security-compliance-director | `docs/integrations/`<br>`src/Adapters/Fiscalization/`<br>`tests/`<br>`prototypes/` | Phase 2 exit approved by the owner (ADR-0001). Before that: evaluation notes and throwaway prototypes only. |
| AGT-029 | [smart-card-specialist](../../.claude/agents/regulatory/smart-card-specialist.md) | Smart Card Integration Specialist | security-compliance-director | `docs/integrations/`<br>`src/Adapters/Fiscalization/`<br>`tests/`<br>`prototypes/` | Phase 2 exit approved by the owner (ADR-0001). Before that: evaluation notes and throwaway prototypes only. |
| AGT-030 | [sef-api-specialist](../../.claude/agents/regulatory/sef-api-specialist.md) | Serbian SEF API Specialist | security-compliance-director | `docs/integrations/`<br>`src/Adapters/Sef/`<br>`tests/`<br>`prototypes/` | Specification work is open. Adapter code requires the Phase 2 exit approved by the owner (ADR-0001). |
| AGT-031 | [legal-compliance-specialist](../../.claude/agents/regulatory/legal-compliance-specialist.md) | Serbian Legal Compliance Specialist | security-compliance-director | `docs/compliance/` |  |

## Quality

| ID | Agent | Role | Reports to | May write | Gate |
|---|---|---|---|---|---|
| AGT-032 | [qa-director](../../.claude/agents/quality/qa-director.md) | QA Director | master-orchestrator | `docs/testing/`<br>`parity/`<br>`tasks/` |  |
| AGT-033 | [automated-testing-specialist](../../.claude/agents/quality/automated-testing-specialist.md) | Automated Testing Specialist | qa-director | `tests/`<br>`parity/`<br>`tools/metadata/tests/`<br>`tools/governance/tests/`<br>`.github/workflows/` |  |
| AGT-034 | [financial-reconciliation-specialist](../../.claude/agents/quality/financial-reconciliation-specialist.md) | Financial Reconciliation Specialist | qa-director | `parity/`<br>`docs/testing/` |  |
| AGT-035 | [independent-code-reviewer](../../.claude/agents/quality/independent-code-reviewer.md) | Independent Code Review Specialist | qa-director | read-only |  |
| AGT-036 | [cybersecurity-specialist](../../.claude/agents/quality/cybersecurity-specialist.md) | Cybersecurity Specialist | security-compliance-director | `SECURITY.md`<br>`docs/testing/` |  |
| AGT-037 | [performance-engineer](../../.claude/agents/quality/performance-engineer.md) | Performance Engineering Specialist | qa-director | `docs/benchmarks/`<br>`docs/plans/BENCHMARK-PLAN.md`<br>`prototypes/` | Measurements of ACIS require the isolated copy (U-01). |

## Infrastructure

| ID | Agent | Role | Reports to | May write | Gate |
|---|---|---|---|---|---|
| AGT-038 | [devops-director](../../.claude/agents/infrastructure/devops-director.md) | DevOps Director | master-orchestrator | `infrastructure/`<br>`.github/workflows/`<br>`tasks/` | Plans and scripts for isolated environments only. Changes to real servers are made by the administrator after the owner's approval. |
| AGT-039 | [linux-infrastructure-specialist](../../.claude/agents/infrastructure/linux-infrastructure-specialist.md) | Linux Infrastructure Specialist | devops-director | `infrastructure/` | Plans and scripts for isolated environments only. Changes to real servers are made by the administrator after the owner's approval. |
| AGT-040 | [windows-infrastructure-specialist](../../.claude/agents/infrastructure/windows-infrastructure-specialist.md) | Windows Infrastructure Specialist | devops-director | `infrastructure/` | Plans and scripts for isolated environments only. Changes to real servers are made by the administrator after the owner's approval. |
| AGT-041 | [network-vpn-specialist](../../.claude/agents/infrastructure/network-vpn-specialist.md) | Network and VPN Specialist | devops-director | `infrastructure/` | Plans and scripts for isolated environments only. Changes to real servers are made by the administrator after the owner's approval. |
| AGT-042 | [backup-dr-specialist](../../.claude/agents/infrastructure/backup-dr-specialist.md) | Backup and Disaster Recovery Specialist | devops-director | `infrastructure/` |  |

## Ux

| ID | Agent | Role | Reports to | May write | Gate |
|---|---|---|---|---|---|
| AGT-043 | [ux-ui-director](../../.claude/agents/ux/ux-ui-director.md) | UX/UI Director | master-orchestrator | `docs/ux/`<br>`prototypes/`<br>`tasks/` | Design work is open. Implementation follows Phase 2 exit approved by the owner (ADR-0001). Before that: evaluation notes and throwaway prototypes only. |
| AGT-044 | [executive-dashboard-specialist](../../.claude/agents/ux/executive-dashboard-specialist.md) | Executive Dashboard Specialist | ux-ui-director | `docs/ux/`<br>`prototypes/` | Design work is open. Implementation follows Phase 2 exit approved by the owner (ADR-0001). Before that: evaluation notes and throwaway prototypes only. |
| AGT-045 | [business-intelligence-specialist](../../.claude/agents/ux/business-intelligence-specialist.md) | Business Intelligence Specialist | ux-ui-director | `docs/ux/`<br>`docs/database/` |  |
| AGT-046 | [data-visualization-specialist](../../.claude/agents/ux/data-visualization-specialist.md) | Data Visualization Specialist | ux-ui-director | `docs/ux/`<br>`prototypes/` | Design work is open. Implementation follows Phase 2 exit approved by the owner (ADR-0001). Before that: evaluation notes and throwaway prototypes only. |
| AGT-047 | [accessibility-specialist](../../.claude/agents/ux/accessibility-specialist.md) | Accessibility Specialist | ux-ui-director | `docs/ux/`<br>`docs/testing/` |  |

## Knowledge

| ID | Agent | Role | Reports to | May write | Gate |
|---|---|---|---|---|---|
| AGT-048 | [documentation-agent](../../.claude/agents/knowledge/documentation-agent.md) | Documentation Agent | master-orchestrator | `README.md`<br>`PROJECT-STATUS.md`<br>`docs/batches/`<br>`docs/HANDOVER.md` |  |
| AGT-049 | [knowledge-curator](../../.claude/agents/knowledge/knowledge-curator.md) | Project Knowledge Curator | master-orchestrator | `UNKNOWN-DATA.md`<br>`RISK-REGISTER.md`<br>`docs/discovery/` |  |
| AGT-050 | [adr-agent](../../.claude/agents/knowledge/adr-agent.md) | Architecture Decision Records Agent | master-orchestrator | `docs/adr/`<br>`DECISIONS.md` |  |

## Product

| ID | Agent | Role | Reports to | May write | Gate |
|---|---|---|---|---|---|
| AGT-051 | [product-architecture-specialist](../../.claude/agents/product/product-architecture-specialist.md) | Product Architecture Specialist | chief-software-architect | `docs/product/`<br>`docs/plans/` |  |
| AGT-052 | [white-label-architecture-specialist](../../.claude/agents/product/white-label-architecture-specialist.md) | White-Label Architecture Specialist | chief-software-architect | `docs/architecture/`<br>`config/schemas/`<br>`config/defaults/`<br>`prototypes/` | Design work is open. Implementation follows Phase 2 exit approved by the owner (ADR-0001). Before that: evaluation notes and throwaway prototypes only. |
| AGT-053 | [branding-design-system-specialist](../../.claude/agents/product/branding-design-system-specialist.md) | Branding and Design System Specialist | ux-ui-director | `docs/branding/`<br>`docs/ux/`<br>`assets/branding/`<br>`config/company-profiles/` |  |
| AGT-054 | [company-configuration-specialist](../../.claude/agents/product/company-configuration-specialist.md) | Company Configuration Specialist | engineering-director | `docs/architecture/`<br>`config/`<br>`tools/config/`<br>`prototypes/` | Design work is open. Implementation follows Phase 2 exit approved by the owner (ADR-0001). Before that: evaluation notes and throwaway prototypes only. |
| AGT-055 | [multi-tenant-security-specialist](../../.claude/agents/product/multi-tenant-security-specialist.md) | Multi-Tenant Security Specialist | security-compliance-director | `docs/architecture/`<br>`docs/testing/`<br>`prototypes/` | Design work is open. Implementation follows Phase 2 exit approved by the owner (ADR-0001). Before that: evaluation notes and throwaway prototypes only. |
| AGT-056 | [localization-specialist](../../.claude/agents/product/localization-specialist.md) | Localization Specialist | engineering-director | `docs/architecture/`<br>`docs/ux/`<br>`prototypes/` | Design work is open. Implementation follows Phase 2 exit approved by the owner (ADR-0001). Before that: evaluation notes and throwaway prototypes only. |
| AGT-057 | [commercial-licensing-specialist](../../.claude/agents/product/commercial-licensing-specialist.md) | Commercial Licensing Specialist | product-architecture-specialist | `docs/product/` | Design of extension points only. Implementation requires a business model approved by the owner. |
| AGT-058 | [product-release-specialist](../../.claude/agents/product/product-release-specialist.md) | Product Release Engineering Specialist | devops-director | `docs/product/`<br>`infrastructure/` | Plans only. Release automation follows Phase 2 exit approved by the owner (ADR-0001). |
