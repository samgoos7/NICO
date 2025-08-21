# Family Structure Agent - API Documentation

## Overview

The Family Structure Agent organizes analyzed product rows into hierarchical families. It accepts only an `analyzed_csv` array (as produced by the Analyze Input Agent) and outputs a normalized `family_structure` along with a status and message.

## Workflow Integration

The Family Structure Agent is designed to be integrated after the Analyze Input Agent. Based on the diagram below, here's how to implement the different status responses in your application flow:

```
[Analyze Input Agent] → [Family Structure Agent] → [Decision Logic] → [Next Steps]
```

### Integration Flow Logic

After calling the Family Structure Agent, implement the following decision logic based on the returned status:

#### 1. Status: "complete" ✅
**Next Step:** Proceed to downstream processing (e.g., write to output, continue onboarding)
- Family groupings are available in `family_structure`
- No user intervention required
- Continue to the next stage of your onboarding workflow

```javascript
if (response.status === "complete") {
  const families = response.family_structure;
  // Use families for downstream processing
}
```

#### 2. Status: "error" 🚫
**Next Step:** Show error and allow retry
- Processing failed due to invalid input or system error
- Display error message to user
- Allow user to fix issues and retry

```javascript
if (response.status === "error") {
  showError(`Processing failed: ${response.message}`);
  enableRetryOption();
}
```

## Workflow Process

The agent processes analyzed product data through a linear pipeline:

1. **Input Validation** - Validates that `analyzed_csv` exists and rows conform to the expected schema (via Pydantic)
2. **Structure Generation** - Groups products into families using either a stub (test mode) or an LLM/tooling pipeline
3. **Postprocess** - Normalizes accumulated structure into a list of families with product/variant entries
4. **Finish** - Returns final `family_structure`, `status`, and `message`

## API Endpoint

**URL:** `https://nlockd-production-42d651f2d89458039ab4f08b6e85f6fe.eu.langgraph.app/runs/wait`  
**Method:** `POST`  
**Authentication:** API Key via `x-api-key` header

## Request Format

```json
{
  "assistant_id": "87bb6fdd-b187-513d-8901-b89c5ee0919f",
  "input": {
    "analyzed_csv": [
      {
        "row_id": 0,
        "product_name": "Phone X Pro Blue",
        "brand_name": "BrandX",
        "sku": "X-PRO-BLU",
        "images": []
      },
      {
        "row_id": 1,
        "product_name": "Phone X Pro Black",
        "brand_name": "BrandX",
        "sku": "X-PRO-BLK",
        "images": []
      }
    ]
  }
}
```

## Status-Based Responses

The workflow returns a status that determines next steps:

### ✅ "complete" 
Families were built successfully
- `family_structure` contains normalized families

### 🚫 "error" 
Processing failed, cannot continue
- Invalid inputs (missing or malformed `analyzed_csv`)
- LLM/tooling failures

## Input Validation

The workflow validates that the `analyzed_csv` conforms to the expected row shape (key fields shown below). Only `row_id` is required; all others are optional:

- `row_id` (integer, required)
- `product_name` (string, optional)
- `product_description` (string, optional)
- `product_specifications` (string, optional)
- `ean` (string, optional)
- `sku` (string, optional)
- `price` (number, optional)
- `brand_name` (string, optional)
- `images` (array of strings, optional)

## Response Examples

### Complete Success
```json
{
  "status": "complete",
  "message": "Built 1 families.",
  "family_structure": [
    {
      "grandparent_family": {"id": 1000, "name": "BrandX"},
      "products": [
        {
          "main_product": {"row_id": 0, "product_name": "Phone X Pro Blue", "brand_name": "BrandX", "sku": "X-PRO-BLU", "images": []},
          "variants": [
            {"row_id": 1, "product_name": "Phone X Pro Black", "brand_name": "BrandX", "sku": "X-PRO-BLK", "images": []}
          ],
          "total_products": 2
        }
      ],
      "total_products": 2
    }
  ]
}
```

### Error Response
```json
{
  "status": "error",
  "message": "Invalid input: expected analyzed_csv with proper row schema",
  "family_structure": []
}
```

## Optional Parameters

None. The agent accepts only `analyzed_csv` as input.

### Testing Recommendations

For testing purposes, it is recommended to use a small `analyzed_csv` (2–10 rows) to get quick feedback:

```json
{
  "assistant_id": "87bb6fdd-b187-513d-8901-b89c5ee0919f",
  "input": {
    "analyzed_csv": [
      {"row_id": 0, "product_name": "Phone X", "brand_name": "BrandX", "sku": "X-BASE"},
      {"row_id": 1, "product_name": "Phone X Pro", "brand_name": "BrandX", "sku": "X-PRO"}
    ]
  }
}
```

## Performance Features

- **Batch processing**: Processes rows in batches to manage token usage
- **Structured output**: Deterministic schemas improve reliability
- **Plain text guarantee**: Works with text fields as provided by Analyze Input Agent

## Error Handling

The API provides detailed error messages for:
- Invalid or missing `analyzed_csv`
- Input schema violations
- Tooling/LLM failures
- Authentication issues

## cURL Examples

### Basic Request
```bash
curl https://nlockd-production-42d651f2d89458039ab4f08b6e85f6fe.eu.langgraph.app/runs/wait \
  --request POST \
  --header 'Content-Type: application/json' \
  --header 'x-api-key: YOUR_SECRET_TOKEN' \
  --data '{
    "assistant_id": "87bb6fdd-b187-513d-8901-b89c5ee0919f",
    "input": {
      "analyzed_csv": [
        {"row_id": 0, "product_name": "Phone X", "brand_name": "BrandX", "sku": "X-BASE"},
        {"row_id": 1, "product_name": "Phone X Pro", "brand_name": "BrandX", "sku": "X-PRO"}
      ]
    }
  }'
```

### Testing Request (Recommended)
```bash
curl https://nlockd-production-42d651f2d89458039ab4f08b6e85f6fe.eu.langgraph.app/runs/wait \
  --request POST \
  --header 'Content-Type: application/json' \
  --header 'x-api-key: YOUR_SECRET_TOKEN' \
  --data '{
    "assistant_id": "87bb6fdd-b187-513d-8901-b89c5ee0919f",
    "input": {
      "analyzed_csv": [
        {"row_id": 0, "product_name": "Phone X", "brand_name": "BrandX", "sku": "X-BASE"}
      ]
    }
  }'
```