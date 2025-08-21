# Analyze Input Agent - API Documentation

## Overview

The **Analyze Input Agent** is a streamlined product data processing pipeline that validates, analyzes, and restructures CSV/Excel supplier data using LLM-powered extraction with clear status-based outputs.

## Workflow Integration

The Analyze Input Agent is designed to be integrated into a larger onboarding workflow. Based on the diagram below, here's how to implement the different status responses in your application flow:

```
[User Upload] → [Analyze Input Agent] → [Decision Logic] → [Next Steps]
```

### Integration Flow Logic

After calling the Analyze Input Agent, implement the following decision logic based on the returned status:

#### 1. Status: "complete" ✅
**Next Step:** Proceed directly to data submission to NLOCKD
- All critical fields are populated
- No user intervention required
- Continue to the next stage of your onboarding workflow

```javascript
if (response.status === "complete") {
  // Submit data directly to NLOCKD
  await submitToNLOCKD(response.analyzed_csv);
  notifyUser("Data processed successfully and submitted to NLOCKD");
}
```

#### 2. Status: "missing" ⚠️
**Next Step:** Present missing data form to user
- Some data is missing but can be completed (<10 rows)
- Show user a form with the specific missing fields
- Use `response.missing_values` to determine what to request
- After user completes data, resubmit to NLOCKD

```javascript
if (response.status === "missing") {
  // Present form to user for missing data completion
  const missingData = response.missing_values;
  showMissingDataForm(missingData, response.analyzed_csv);
  
  // After user completes the form:
  // const completedData = await getUserCompletedData();
  // await submitToNLOCKD(completedData);
}
```

#### 3. Status: "incomplete" ❌
**Next Step:** Stop processing and request new file upload
- Too much data is missing (≥10 rows)
- Manual data preparation required
- Ask user to upload a new, more complete file

```javascript
if (response.status === "incomplete") {
  // Stop the workflow and ask for new file
  showError("Too much data missing. Please prepare your data manually and upload a new file.");
  redirectToFileUpload();
}
```

#### 4. Status: "error" 🚫
**Next Step:** Show error and allow retry
- Processing failed due to invalid input or system error
- Display error message to user
- Allow user to fix issues and retry

```javascript
if (response.status === "error") {
  // Show error and allow retry
  showError(`Processing failed: ${response.message}`);
  enableRetryOption();
}
```

## Workflow Process

The agent processes supplier product data through a linear pipeline:

1. **Input Validation** - Validates file format, required fields, and file accessibility
2. **File Loading** - Parses CSV/XLSX files with automatic delimiter detection
3. **Parallel LLM Extraction** - Fan-out single-node extraction (structured output, plain text; HTML stripped) returning comprehensive product attributes including:
   - Basic product information (name, description, specifications)
   - Commercial identifiers (EAN, SKU, price, brand)
   - Physical attributes (size, color, items_in_packaging)
   - Images and metadata
4. **Image Processing** - Detects and merges image-only rows into product data
5. **Brand Unification** - Unifies variants; prioritizes catalogue names when provided
6. **Brand Inference (Missing)** - Fan-out to infer missing brands from unified canonical list
7. **Overview Recompute** - Recalculate stats internally after brand fixes (not part of output)
8. **Completeness Check** - Validates critical field presence and returns status

## API Endpoint

**URL:** `https://nlockd-production-42d651f2d89458039ab4f08b6e85f6fe.eu.langgraph.app/runs/wait`  
**Method:** `POST`  
**Authentication:** API Key via `x-api-key` header

## Request Format

```json
{
  "assistant_id": "26cd3e12-3609-5c42-beb3-d7550b71a06f",
  "input": {
    "file_path": "/data/products.xlsx",
    "supplier_name": "ACME Corp"
  }
}
```

## Status-Based Responses

The workflow returns one of four status values that determine next steps:

### ✅ "complete" 
All data present and ready for downstream processing
- All critical fields (ean, price, brand_name, sku) populated
- No manual intervention required

### ⚠️ "missing" 
Some data missing but can be completed (<10 rows)
- User can provide missing values to complete the dataset
- `missing_values` array shows exactly what's needed per row

### ❌ "incomplete" 
Too much data missing (≥10 rows)
- Manual data preparation required, cannot be completed by user input
- Dataset needs significant rework before processing

### 🚫 "error" 
Processing failed, cannot continue
- Invalid inputs (missing file_path/file_dict or supplier_name)
- Unsupported file types (only CSV/XLSX supported)
- File read/parse errors
- LLM analysis failures

## Critical Fields Validation

The workflow validates presence of these key product identifiers:

- **EAN**: ean, EAN, barcode, upc, gtin
- **Price**: price, rrp, msrp, retail_price, wholesale_price, cost  
- **Brand**: brand_name, brand, manufacturer, supplier
- **SKU**: parent_sku, child_sku, sku, SKU, article_number, product_code

## Enhanced Product Attributes

In addition to critical fields, the agent now extracts comprehensive product attributes:

### Physical Attributes
- **`size`**: Dimensions, clothing sizes, volume, weight, or other size-related information
  - Examples: "30x40x120cm", "5.6kg", "8m cable", "Size L", "128GB"
  - Format: Consistent formatting with semicolons separating multiple values
- **`color`**: Standardized color detection from predefined color palette
  - Supported colors: Blue, Yellow, Green, Black, White, Orange, Purple, Pink, Grey, Brown, Beige, Turquoise, Mint green, Navy blue, Olive green, Gold, Silver, Bronze, Multicolored, Anthracite, Chrome
  - Returns `null` if no color information is detected
- **`items_in_packaging`**: Number of items included in the product packaging
  - Examples: 1 (single item), 6 (pack of 6), 2 (pair)
  - Helps identify bulk products and multi-item packages

## Input Methods

### Method 1: File Path
```json
{
  "assistant_id": "26cd3e12-3609-5c42-beb3-d7550b71a06f",
  "input": {
    "file_path": "/data/products.xlsx",
    "supplier_name": "ACME Corp"
  }
}
```

### Method 2: File Dictionary (Base64)
```json
{
  "assistant_id": "26cd3e12-3609-5c42-beb3-d7550b71a06f",
  "input": {
    "file_dict": {
      "file_type": "csv",
      "content_base64": "cHJvZHVjdF9uYW1lLGJyYW5kLHByaWNlLGVhbg=="
    },
    "supplier_name": "Tech Supplier Inc"
  }
}
```

### Method 3: With Brand Catalogue
```json
{
  "assistant_id": "26cd3e12-3609-5c42-beb3-d7550b71a06f",
  "input": {
    "file_path": "/data/products.csv",
    "supplier_name": "Electronics Co",
    "brand_catalogue": [
      {
        "name": "Apple Inc.",
        "manufacturer_details": {
          "manufacturer_country": "United States",
          "manufacturer_city": "Cupertino"
        }
      }
    ]
  }
}
```

## Response Examples

### Complete Success
```json
{
  "status": "complete",
  "message": "All rows are complete and ready for processing.",
  "analyzed_csv": [
    {
      "product_name": "Apple iPhone 14 Pro",
      "product_description": "Latest iPhone with Pro camera system",
      "ean": "123456789012",
      "sku": "IPH14PRO-128",
      "price": 999.99,
      "brand_name": "Apple Inc.",
      "images": ["https://example.com/iphone14pro.jpg"],
      "items_in_packaging": 1,
      "color": "Purple",
      "size": "128GB",
      "row_id": 0
    }
  ]
}
```

### Missing Data
```json
{
  "status": "missing",
  "message": "3 row(s) have missing data that can be completed by user input.",
  "missing_values": [
    {
      "row_id": 0,
      "missing": ["price", "ean"]
    }
  ]
}
```

### Error Response
```json
{
  "status": "error",
  "message": "Unsupported file type 'pdf'. Only CSV and Excel (xlsx) files are supported",
  "analyzed_csv": [],
  "missing_values": null,
  "brand_catalogue": null
}
```

## Optional Parameters

- **`number_of_rows`**: Limit processing to first N rows
- **`delimiter`**: Override CSV delimiter (auto-detected if not provided)
- **`brand_catalogue`**: Existing brand database for unification

### Testing Recommendations

For testing purposes, it's recommended to limit the number of rows processed to avoid excessive token usage and waiting times:

```json
{
  "assistant_id": "26cd3e12-3609-5c42-beb3-d7550b71a06f",
  "input": {
    "file_path": "/data/products.xlsx",
    "supplier_name": "ACME Corp",
    "number_of_rows": 10
  }
}
```

**Recommended testing limits:**
- **Development/Testing**: 10-20 rows
- **Staging/Preview**: 50-100 rows
- **Production**: Full dataset (omit `number_of_rows` parameter)

## Brand Unification

The workflow includes intelligent brand name unification:
- Detects variant spellings of the same brand
- Prioritizes existing brand catalogue entries
- Returns mapping of canonical names to variants
- Updates all product data with unified brand names

## Performance Features

- **Parallel fan-out**: All rows processed concurrently (single-node Send)
- **Structured output**: Deterministic schemas improve reliability
- **Plain text guarantee**: HTML/Markdown stripped from text fields
- **Memory efficient**: Streams large files without loading entire dataset

## Error Handling

The API provides detailed error messages for:
- Invalid file formats
- Missing required fields
- File processing errors
- LLM analysis failures
- Authentication issues

## cURL Examples

### Basic Request
```bash
curl https://nlockd-production-42d651f2d89458039ab4f08b6e85f6fe.eu.langgraph.app/runs/wait \
  --request POST \
  --header 'Content-Type: application/json' \
  --header 'x-api-key: YOUR_SECRET_TOKEN' \
  --data '{
    "assistant_id": "26cd3e12-3609-5c42-beb3-d7550b71a06f",
    "input": {
      "file_path": "/data/products.xlsx",
      "supplier_name": "ACME Corp"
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
    "assistant_id": "26cd3e12-3609-5c42-beb3-d7550b71a06f",
    "input": {
      "file_path": "/data/products.xlsx",
      "supplier_name": "ACME Corp",
      "number_of_rows": 10
    }
  }'
```

### With File Dictionary
```bash
curl https://nlockd-production-42d651f2d89458039ab4f08b6e85f6fe.eu.langgraph.app/runs/wait \
  --request POST \
  --header 'Content-Type: application/json' \
  --header 'x-api-key: YOUR_SECRET_TOKEN' \
  --data '{
    "assistant_id": "26cd3e12-3609-5c42-beb3-d7550b71a06f",
    "input": {
      "file_dict": {
        "file_type": "csv",
        "content_base64": "cHJvZHVjdF9uYW1lLGJyYW5kLHByaWNlLGVhbgpBcHBsZSBpUGhvbmUgMTQsQXBwbGUsOTk5LDEyMzQ1Njc4OTAxMg=="
      },
      "supplier_name": "Tech Supplier Inc"
    }
  }'
```