# NICO - Multi-Agent Product Data Processing System

NICO is a multi-agent system that analyzes and normalizes product data, defines family structure, and converts it to PIM input Excel files.

## Workflow

1. **Analyze Input Agent** - Validates and normalizes supplier CSV/XLSX files into structured product data
2. **Family Structure Agent** - Groups products into hierarchical families based on variants and relationships  
3. **Output Writer Agent** - Generates PIM-ready Excel files with product groups, parent SKUs, and comprehensive SEO-ready product texts.

## Agents

- `src/analyze_input_agent/`
  - Purpose: Validate, analyze, and normalize supplier CSV/XLSX into structured rows with unified brands and completeness status.
  - Docs: `src/analyze_input_agent/docs/`
    - `analyze_input_openapi.json`
    - `swagger-ui.html`
    - `serve.py` (start a local docs server)

- `src/family_structure_agent/`
  - Purpose: Build hierarchical product families from analyzed CSV rows.
  - Docs: `src/family_structure_agent/docs/`
    - `family_structure_openapi.json`
    - `swagger-ui.html`
    - `serve.py` (start a local docs server)

- `src/output_writer_agent/`
  - Purpose: Convert family structure data into PIM-ready Excel exports with product groups, parent SKUs, and SEO-ready product texts in different languages.
  - Docs: `src/output_writer_agent/docs/`
    - `output_writer_agent_openapi.json`
    - `swagger-ui.html`
    - `serve.py` (start a local docs server)

## Open Swagger locally

- Analyze Input Agent
  - `cd src/analyze_input_agent/docs && python serve.py`
  - Open `http://localhost:8080/swagger-ui.html`

- Family Structure Agent
  - `cd src/family_structure_agent/docs && python serve.py`
  - Open `http://localhost:8080/swagger-ui.html`

- Output Writer Agent
  - `cd src/output_writer_agent/docs && python serve.py`
  - Open `http://localhost:8080/swagger-ui.html`