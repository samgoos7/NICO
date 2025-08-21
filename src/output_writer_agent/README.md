# Output Writer Agent - API Documentation

## Overview

The **Output Writer Agent** converts family structure data into organized product catalogs with hierarchical product groups and parent SKUs. It processes family structures from the Family Structure Agent and generates Excel exports with comprehensive product metadata, SEO content, and manufacturer details.

## Workflow Integration

The Output Writer Agent is designed to be integrated after the Family Structure Agent. Based on the diagram below, here's how to implement the different status responses in your application flow:

```
[Family Structure Agent] → [Output Writer Agent] → [Decision Logic] → [Next Steps]
```

### Integration Flow Logic

After calling the Output Writer Agent, implement the following decision logic based on the returned status:

#### 1. Status: "complete" ✅
**Next Step:** Download and process the generated Excel file
- Excel file is available in `file_dict` with base64 content
- Contains organized product groups, parent SKUs, and variant products
- Ready for downstream processing or direct use

```javascript
if (response.status === "complete") {
  const excelFile = response.file_dict;
  // Process the Excel file (base64 decode and save)
  const fileContent = atob(excelFile.content_base64);
  downloadFile(fileContent, excelFile.file_name);
  notifyUser("Product catalog generated successfully");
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

The agent processes family structure data through a comprehensive pipeline:

1. **Input Validation** - Validates family structure, supplier name, and optional brand catalogue
2. **Product Group Generation** - Creates high-level product groups from grandparent families using LLM-powered naming
3. **Parent SKU Creation** - Generates parent SKUs from main parent products with supplier prefixes
4. **Subcategory Classification** - Batched vertical classification for product categorization
5. **Catalog Reorganization** - Restructures products under parent SKUs with variants
6. **SEO Content Generation** (Optional) - Generates multilingual SEO content when languages are specified
7. **Excel Export** - Creates comprehensive Excel file with multiple sheets for different data types

## API Endpoint

**URL:** `https://nlockd-production-42d651f2d89458039ab4f08b6e85f6fe.eu.langgraph.app/runs/wait`  
**Method:** `POST`  
**Authentication:** API Key via `x-api-key` header

## Request Format

```json
{
  "assistant_id": "output-writer-agent-id",
  "input": {
    "family_structure": [
      {
        "grandparent_family": {"id": 1000, "name": "BrandX"},
        "products": [
          {
            "main_product": {
              "row_id": 0,
              "product_name": "Phone X Pro Blue",
              "brand_name": "BrandX",
              "sku": "X-PRO-BLU",
              "price": 999.99,
              "ean": "123456789012",
              "images": []
            },
            "variants": [
              {
                "row_id": 1,
                "product_name": "Phone X Pro Black",
                "brand_name": "BrandX",
                "sku": "X-PRO-BLK",
                "price": 999.99,
                "ean": "123456789013",
                "images": []
              }
            ],
            "total_products": 2
          }
        ],
        "total_products": 2
      }
    ],
    "supplier": "TechSupplier Inc"
  }
}
```

## Status-Based Responses

The workflow returns a status that determines next steps:

### ✅ "complete" 
Processing successful, Excel file generated
- `file_dict` contains the generated Excel file with base64 content
- File includes product groups, parent SKUs, variants, and metadata
- Ready for download and use

### 🚫 "error" 
Processing failed, cannot continue
- Invalid inputs (missing family_structure or supplier)
- LLM processing failures
- File generation errors

## Input Validation

The workflow validates that the input contains:

### Required Fields
- **`family_structure`**: Array of family objects from Family Structure Agent
- **`supplier`**: String identifying the supplier name

### Optional Fields
- **`brand_catalogue`**: Array of brand objects with manufacturer details
- **`languages`**: Array of language codes for SEO content generation (NL, ENG, FR, GER, ESP, ITA, POL, SWE, IRE)

## Response Examples

### Complete Success
```json
{
  "status": "complete",
  "message": "Processing finished successfully. Generated Excel file with 2 product groups and 5 parent SKUs.",
  "file_dict": {
    "file_name": "TECHSUPPLIER_output.xlsx",
    "file_type": "xlsx",
    "content_base64": "UEsDBBQAAAAIAA0ACwBQSwECHgAUAAAACAANAAsAUEsFBgAAAA..."
  }
}
```

### Error Response
```json
{
  "status": "error",
  "message": "Invalid input: family_structure is required and cannot be empty",
  "file_dict": {
    "file_name": "",
    "file_type": "",
    "content_base64": ""
  }
}
```

## Input Methods

### Method 1: Basic Family Structure
```json
{
  "assistant_id": "output-writer-agent-id",
  "input": {
    "family_structure": [...],
    "supplier": "ACME Corp"
  }
}
```

### Method 2: With Brand Catalogue
```json
{
  "assistant_id": "output-writer-agent-id",
  "input": {
    "family_structure": [...],
    "supplier": "Electronics Co",
    "brand_catalogue": [
      {
        "name": "Apple Inc.",
        "manufacturer_details": {
          "manufacturer_country": "United States",
          "manufacturer_city": "Cupertino",
          "manufacturer_name": "Apple Inc."
        }
      }
    ]
  }
}
```

### Method 3: With SEO Content Generation
```json
{
  "assistant_id": "output-writer-agent-id",
  "input": {
    "family_structure": [...],
    "supplier": "Global Supplier",
    "languages": ["NL", "ENG", "FR"]
  }
}
```

## Optional Parameters

- **`brand_catalogue`**: Existing brand database with manufacturer details for enhanced product metadata
- **`languages`**: Language codes for multilingual SEO content generation
  - Supported: NL, ENG, FR, GER, ESP, ITA, POL, SWE, IRE
  - Generates product names, descriptions, and bullet points for each language

### Testing Recommendations

For testing purposes, use smaller family structures to reduce processing time:

```json
{
  "assistant_id": "output-writer-agent-id",
  "input": {
    "family_structure": [
      {
        "grandparent_family": {"id": 1000, "name": "TestBrand"},
        "products": [
          {
            "main_product": {"row_id": 0, "product_name": "Test Product", "brand_name": "TestBrand", "sku": "TEST-001"},
            "variants": [],
            "total_products": 1
          }
        ],
        "total_products": 1
      }
    ],
    "supplier": "TestSupplier"
  }
}
```

**Recommended testing limits:**
- **Development/Testing**: 1-2 families with 2-5 products each
- **Staging/Preview**: 5-10 families with 10-20 products each  
- **Production**: Full family structure datasets

## Excel Output Structure

The generated Excel file contains multiple sheets:

### Sheet 1: Product Groups
- Product group names derived from grandparent families
- Supplier prefixes and metadata
- Vertical classifications

### Sheet 2: Parent Products  
- Parent SKUs with comprehensive metadata
- Brand and manufacturer information
- Pricing and specification data

### Sheet 3: Variant Products
- Individual product variants under parent SKUs
- Color, size, and other variant attributes
- EAN codes and pricing information

### Sheet 4: SEO Content (if languages specified)
- Multilingual product names and descriptions
- SEO-optimized bullet points
- Meta descriptions for each product

## Performance Features

- **Batched LLM Processing**: Processes products in batches to optimize token usage
- **Parallel Subcategory Classification**: Fan-out processing for vertical classification
- **Sequential Pipeline**: Ensures data consistency through ordered processing steps
- **Memory Efficient**: Streams large datasets without loading entire structures
- **Structured Output**: Deterministic schemas improve reliability and consistency

## Error Handling

The API provides detailed error messages for:
- Invalid or missing family structure data
- Missing supplier information
- LLM processing failures
- Excel file generation errors
- Authentication issues

## cURL Examples

### Basic Request
```bash
curl https://nlockd-production-42d651f2d89458039ab4f08b6e85f6fe.eu.langgraph.app/runs/wait \
  --request POST \
  --header 'Content-Type: application/json' \
  --header 'x-api-key: YOUR_SECRET_TOKEN' \
  --data '{
    "assistant_id": "output-writer-agent-id",
    "input": {
      "family_structure": [
        {
          "grandparent_family": {"id": 1000, "name": "TestBrand"},
          "products": [
            {
              "main_product": {"row_id": 0, "product_name": "Test Product", "brand_name": "TestBrand", "sku": "TEST-001"},
              "variants": [],
              "total_products": 1
            }
          ],
          "total_products": 1
        }
      ],
      "supplier": "ACME Corp"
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
    "assistant_id": "output-writer-agent-id",
    "input": {
      "family_structure": [
        {
          "grandparent_family": {"id": 1000, "name": "TestBrand"},
          "products": [
            {
              "main_product": {"row_id": 0, "product_name": "Test Product", "brand_name": "TestBrand", "sku": "TEST-001"},
              "variants": [],
              "total_products": 1
            }
          ],
          "total_products": 1
        }
      ],
      "supplier": "TestSupplier"
    }
  }'
```

### With SEO Content Generation
```bash
curl https://nlockd-production-42d651f2d89458039ab4f08b6e85f6fe.eu.langgraph.app/runs/wait \
  --request POST \
  --header 'Content-Type: application/json' \
  --header 'x-api-key: YOUR_SECRET_TOKEN' \
  --data '{
    "assistant_id": "output-writer-agent-id",
    "input": {
      "family_structure": [...],
      "supplier": "Global Supplier",
      "languages": ["NL", "ENG"]
    }
  }'
```
