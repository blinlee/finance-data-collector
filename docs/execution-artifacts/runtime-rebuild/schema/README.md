# Runtime rebuild execution-artifact schema family

Canonical storage root: `docs/execution-artifacts/runtime-rebuild/`

Stable filename convention:
- task artifacts: `task-XX-<artifact-name>.json`
- task manifests: `task-XX-manifest.json`
- shared schema: `schema/artifact-envelope.schema.json`
- shared template: `schema/templates/artifact-envelope.template.json`

Validation command target:
- `scripts/runtime-rebuild-artifacts validate-artifact-root`

Every JSON artifact under the root must follow the shared envelope fields from the schema/template.
