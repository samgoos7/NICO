## Changelog

### Sprint 14 — W29–W30
- Set up Analyze Input Agent end-to-end (LangGraph state machine): Input Validation → File Loading → Row Analysis → Cleaning → Brand Unification → Brand Inference → Overview Recompute → Completeness Check.
- Added OpenAPI spec, Swagger UI, and local docs server under `src/analyze_input_agent/docs/`.
- Unified brand names with optional brand catalogue; produced structured `analyzed_csv`, `missing_values`, and `brand_catalogue` outputs.

### Sprint 15 — W31–W32
- Introduced Family Structure Agent: accepts only `analyzed_csv`, validates via Pydantic, organizes products into hierarchical families, and returns normalized `family_structure`.
- Added OpenAPI spec, Swagger UI, and local docs server under `src/family_structure_agent/docs/`.
- Analyze Input Agent improvements: implemented batching for row/brand processing and removed `csv_overview` from the final output (kept internal for stats).

### Sprint 16 — W33–W34
- Introduced Output Writer Agent: converts family structure data into organized product catalogs with hierarchical product groups and parent SKUs, generating comprehensive Excel exports with product metadata, SEO content, and manufacturer details.
- Added OpenAPI spec, Swagger UI, and local docs server under `src/output_writer_agent/docs/`.
- Implemented SEO Writer sub-agent: generates multilingual SEO content including product names, descriptions, and bullet points across 9 supported languages (NL, ENG, FR, GER, ESP, ITA, POL, SWE, IRE).
- Enhanced parallelization in Input Writer: improved parallel processing efficiency for CSV/XLSX analysis and product data extraction.
- Implemented robust error handling with RaiseExcept: comprehensive error handling patterns for better failure recovery and debugging across all agents.
- Enhanced product attribute extraction: added comprehensive physical attributes including `size`, `color`, and `items_in_packaging` to both Analyze Input Agent and Family Structure Agent outputs.