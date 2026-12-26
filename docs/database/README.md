# Database

Object maps, difference lists, data profiles and the defect register. General findings from BATCH-0001 are in [docs/discovery](../discovery/CENTRAL-OBJECTS.md); the machine-readable catalogue is in `data/catalog`. Routine bodies do not belong here (ADR-0007).

| Document | Content |
|---|---|
| [rm-twins.md](rm-twins.md) | differences between initial (`RM_`) and final tables and routines |
| [document-numbering.md](document-numbering.md) | how document numbers are assigned, with the concurrency test |
| [err-views.md](err-views.md) | meaning and limits of the 93 `ERR_*` check views |
| [hard-coded-ids.md](hard-coded-ids.md) | parameter, kind and type IDs in the code, and the export request |
| [regulatory-schema.md](regulatory-schema.md) | what the schema holds for fiscal, SEF and dispatch data |
| [new-model/](new-model/DATA-MODEL.md) | proposed core model, [mapping from ACIS](new-model/MIGRATION-MAPPING.md), [reconciliation](new-model/RECONCILIATION.md), [opening state](new-model/OPENING-STATE.md) and [questions](new-model/PITANJA-BATCH-0012.md) |
