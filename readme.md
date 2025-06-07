# Address Validation Script Documentation

## Overview

This Python script processes CSV files containing address data and validates/standardizes addresses using Google's Address Validation API. The script extracts address information from specific columns, validates them through the API, and fills structured address components into new CSV columns.

## Execution Model

**Synchronous Processing**: The script processes only the first row of the CSV file for each address column. It validates the address from the first row and then populates all rows in the dataset with the same parsed address components, ensuring data consistency across the entire dataset.

## Usage and Script Execution

### Command Line
```bash
python main.py --input_csv 623357.csv --output_csv formatted_address.csv
```

### Arguments:
`--input_csv`: Input CSV file path (required)

`--output_csv`: Output CSV file path (optional, defaults to input_filename_gav.csv)

### Programmic Usage
```python
from main import process_csv

# With API key
process_csv("623357.csv", "formatted_address.csv", ["SELLER", "BUYER", "SHIPTO", "INVOICEE"], "your_api_key")

# Mock mode (no API key)
process_csv("623357.csv", "formatted_address.csv", ["SELLER", "BUYER", "SHIPTO", "INVOICEE"])
```

## Logical Flow

### 1. **Initialization & Setup**
- Load CSV file using pandas with semicolon (`;`) separator
- Validate file existence and readability
- Check for empty datasets

### 2. **Column Processing Loop**
- Iterate through predefined column prefixes: `["SELLER", "BUYER", "SHIPTO", "INVOICEE"]`
- For each prefix, construct the address column name as `{PREFIX}ADDRTOTAL`
- Process only the first row of data for each column, then populate all rows with the parsed results (as the address is common for all the rows of a table in the invoice)

### 3. **Address Validation**
- Extract address from the target column
- Validate address is not empty, null, or NaN
- Clean address data (replace special characters)
- Make API call to Google Address Validation service

### 4. **Response Processing**
- Parse Google API JSON response
- Extract five key components: Name, Street, City, Postcode, Country Code
- Validate essential components (Name, Postcode, Country Code) are present

### 5. **Data Population**
- Validate that essential components (Name, Postcode, Country Code) are present and non-empty
- Create new columns for structured address data
- Populate all rows with the parsed address components
- Clear the original address column

### 6. **File Generation**
- Save processed data to new CSV file with `_gav` suffix
- Preserve original file integrity

## Column Structure

### Input Columns
The script expects columns with the naming pattern: `{PREFIX}ADDRTOTAL`
- `SELLERADDRTOTAL` - Seller address information
- `BUYERADDRTOTAL` - Buyer address information
- `SHIPTOADDRTOTAL` - Shipping address information  
- `INVOICEEADDRTOTAL` - Invoice recipient address information

### Output Columns
For each processed prefix, the script creates five new columns:
- `{PREFIX}NAME1` - Company/organization name
- `{PREFIX}STREET1` - Street address with number
- `{PREFIX}CITY` - City name
- `{PREFIX}POSTCODE` - Postal/ZIP code
- `{PREFIX}COUNTRYID` - Country code (ISO format)

**Example**: For `BUYER` prefix:
- `BUYERNAME1`, `BUYERSTREET1`, `BUYERCITY`, `BUYERPOSTCODE`, `BUYERCOUNTRYID`

## API Integration

### Google Address Validation API
- **Endpoint**: `https://addressvalidation.googleapis.com/v1:validateAddress`
- **Method**: POST
- **Authentication**: API key via query parameter
- **Rate Limiting**: Subject to Google's API quotas
- **Fallback**: Mock API using local JSON files for testing

### API Response Handling
- Processes `addressComponents` for detailed parsing
- Falls back to `addressLines` if components unavailable
- Filters components by confirmation level (`CONFIRMED`, `UNCONFIRMED_BUT_PLAUSIBLE`)
- Handles API errors gracefully with empty results

## Core Functions

### 1. `make_google_address_validation_api_call(address, api_key)`
**Purpose**: Executes real Google API calls for address validation

**Process**:
- Constructs HTTP POST request with proper headers
- Sends address as `addressLines` in request payload
- Returns parsed JSON response or None on failure
- Handles network errors and HTTP status codes

### 2. `mock_google_api_call(csv_file_path)`
**Purpose**: Provides offline testing capability using local JSON files

**Process**:
- Derives JSON filename from CSV filename (same base name)
- Loads and parses local JSON file
- Returns mock response in Google API format
- Enables development and testing without API costs

### 3. `parse_google_address_response(api_response)`
**Purpose**: Extracts structured address components from Google API response

**Process**:
- Parses nested JSON structure from Google API
- Extracts postal address data (city, postcode, country)
- Processes address components by type (POI, route, street number)
- Constructs full street address from components
- Returns standardized 5-element list: `[name, street, city, postcode, country_code]`

### 4. `process_csv(input_csv, output_csv, columns, api_key=None)`
**Purpose**: Main orchestration function that coordinates the entire validation process

**Parameters**:
- `input_csv`: Path to the input CSV file
- `output_csv`: Path for the output CSV file
- `columns`: List of column prefixes to process (for eg ["SELLER", "BUYER", "SHIPTO", "INVOICEE"])
- `api_key`: Optional Google API key. If None, uses mock API calls

**Process**:
- Loads CSV file and validates structure
- Iterates through specified column prefixes
- Calls address validation for each non-empty address
- Populates new columns with parsed components
- Saves results to new CSV file with `_gav` suffix
- Provides progress feedback and error reporting

## Data Validation & Error Handling

### Parameter Validation

- input_csv: Cannot be empty or None
- output_csv: Cannot be empty or None
- columns: Must be a non-empty list of strings without duplicates

### Input Validation
- **Empty Check**: Validates addresses are not None, empty string, or NaN
- **Column Existence**: Verifies required columns exist before processing
- **Essential Components**: Ensures Name, Postcode, and Country Code are present

### Error Recovery
- **API Failures**: Continues processing remaining addresses
- **Parsing Errors**: Logs errors and skips problematic addresses
- **File Errors**: Graceful handling of CSV read/write issues

## File Output

### Naming Convention
- **Original**: `filename.csv`
- **Processed**: `filename_gav.csv`
- **Purpose**: `_gav` suffix indicates "Google Address Validated"

### Data Preservation
- Original CSV file remains untouched
- All rows retain original data except processed address columns
- New columns added for structured address components
- Original address columns cleared after successful processing

## Usage Requirements

### Dependencies
- `pandas` - CSV file processing
- `requests` - HTTP API calls
- `pathlib` - File path handling
- `json` - JSON response parsing

### Configuration
- Valid Google API key for production use
- CSV files with semicolon separator
- Address data in `{PREFIX}ADDRTOTAL` columns
- Corresponding JSON files for mock mode testing

