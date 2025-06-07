import pandas as pd
import json
import requests
import argparse
from pathlib import Path
from typing import List, Optional, Dict, Any


def make_google_address_validation_api_call(address: str, api_key: str) -> Optional[Dict[Any, Any]]:
    """
    Make real Google Address Validation API call
    
    Args:
        address (str): The address to validate
        api_key (str): Google API key
        
    Returns:
        Optional[Dict]: API response as dictionary, None if error
    """
    url = "https://addressvalidation.googleapis.com/v1:validateAddress"
    
    headers = {
        "Content-Type": "application/json",
    }
    
    payload = {
        "address": {
            "addressLines": [address]
        }
    }
    
    params = {
        "key": api_key
    }
    
    try:
        response = requests.post(url, headers=headers, json=payload, params=params)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        print(f"API call failed: {e}")
        return None


def mock_google_api_call(csv_file_path: str) -> Optional[Dict[Any, Any]]:
    """
    Mock Google API call by reading corresponding JSON file
    
    Args:
        csv_file_path (str): Path to the CSV file
        
    Returns:
        Optional[Dict]: JSON response as dictionary, None if error
    """
    try:
        # Generate JSON file path based on CSV file path
        csv_path = Path(csv_file_path)
        json_file_path = csv_path.parent / f"{csv_path.stem}.json"
        
        with open(json_file_path, 'r', encoding='utf-8') as file:
            return json.load(file)
    except FileNotFoundError:
        print(f"Mock JSON file not found: {json_file_path}")
        return None
    except json.JSONDecodeError as e:
        print(f"Error parsing JSON file: {e}")
        return None
    except Exception as e:
        print(f"Error reading mock API response: {e}")
        return None


def parse_google_address_response(api_response: Dict[Any, Any]) -> List[str]:
    """
    Parse Google Address Validation API response to extract main address components
    
    Args:
        api_response (Dict): Google API response
        
    Returns:
        List[str]: [name, full_street, city, postcode, country_code]
    """
    # Initialize default values
    name = ""
    full_street = ""
    city = ""
    postcode = ""
    country_code = ""
    
    try:
        # Check if there's an error in the response
        if "error" in api_response:
            print(f"API Error: {api_response['error'].get('message', 'Unknown error')}")
            return [name, full_street, city, postcode, country_code]
        
        # Extract address components
        if "result" in api_response and "address" in api_response["result"]:
            address_data = api_response["result"]["address"]
            
            # Get postal address data
            if "postalAddress" in address_data:
                postal_addr = address_data["postalAddress"]
                city = postal_addr.get("locality", "")
                postcode = postal_addr.get("postalCode", "")
                country_code = postal_addr.get("regionCode", "")
            
            # Parse address components for name and street
            if "addressComponents" in address_data:
                street_number = ""
                route = ""
                
                for component in address_data["addressComponents"]:
                    comp_type = component.get("componentType", "")
                    confirmation_level = component.get('confirmationLevel')
                    comp_name = component.get("componentName", {}).get("text", "")
                    
                    # Only use confirmed or plausible components
                    if confirmation_level in ['CONFIRMED', 'UNCONFIRMED_BUT_PLAUSIBLE']:
                        if comp_type == "point_of_interest":
                            name = comp_name
                        elif comp_type == "route":
                            route = comp_name
                        elif comp_type == "street_number":
                            street_number = comp_name
                
                # Construct full street address
                if route and street_number:
                    full_street = f"{route} {street_number}"
                elif route:
                    full_street = route
                elif street_number:
                    full_street = street_number
            
            # If no components found, try to extract from addressLines
            if not full_street and "postalAddress" in address_data:
                address_lines = address_data["postalAddress"].get("addressLines", [])
                if len(address_lines) > 1:
                    full_street = address_lines[1]
                elif len(address_lines) == 1 and not name:
                    # If only one line and no name found, it might be the street
                    full_street = address_lines[0]
                
                # Extract name from first address line if not found
                if not name and address_lines:
                    name = address_lines[0]
    
    except Exception as e:
        print(f"Error parsing API response: {e}")
    
    return [name, full_street, city, postcode, country_code]


def process_csv(input_csv: str, output_csv: str, columns: List[str], api_key: Optional[str] = None) -> None:
    """
    Read CSV file and process the Address Fields (on certain criteria) using Google Address Validation API
    
    Args:
        input_csv (str): Path to the CSV file
        output_csv (str): Path for the output CSV file
        columns (List[str]): List of column names containing addresses
        api_key (Optional[str]): Google API key. If None, uses mock API call
    """

    # Parameter validation
    # Validate input_csv parameter
    if not input_csv:
        print("Error: input_csv parameter cannot be empty or None")
        return
 
    # Validate output_csv parameter
    if not output_csv:
        print("Error: output_csv parameter cannot be empty or None")
        return
    
    # Validate columns parameter
    if not columns:
        print("Error: columns parameter cannot be empty or None")
        return
    if not isinstance(columns, list):
        print("Error: columns must be a list")
        return
    if not all(isinstance(col, str) for col in columns):
        print("Error: all items in columns list must be strings")
        return
    if not all(col.strip() for col in columns):
        print("Error: column names cannot be empty or contain only whitespace")
        return
    if len(columns) != len(set(columns)):
        print("Error: Duplicate column names found in columns list")
        return
    
    # Validate api_key parameter (optional)
    # if api_key is not None:
    #     if not isinstance(api_key, str):
    #         print("Error: api_key must be a string when provided")
    #         return
    #     if not api_key.strip():
    #         print("Error: api_key cannot be empty or contain only whitespace when provided")
    #         return

    try:
        df = pd.read_csv(input_csv, sep=';', on_bad_lines='skip', engine='python')
    except Exception as e:
        print(f"Error reading CSV file: {e}")
        return
    
    # Check only the first row
    if len(df) == 0:
        print("CSV file is empty")
        return
    
    # Process each available column
    for column in columns:
        addr_total_column = f"{column}ADDRTOTAL"        
        print(f"-----------{addr_total_column}-----------------")

        first_row = df.iloc[0]
        address = first_row[addr_total_column]
        
        # Check if value is not None and not empty string
        if address is None or address == "" or pd.isna(address):
            print("Address is empty")
            continue
        
        address = address.replace("", ",")

        print("Original Address: ")
        print(address)
        
        print("\nGoogle API called...")
        
        # Call Google API 
        if api_key:
            api_response = make_google_address_validation_api_call(address, api_key)
        else:
            api_response = mock_google_api_call(input_csv) # later comment this part
            # print("Please provide the API key.")
        
        if api_response is None:
            print("Failed to get API response")
            continue # here 
        
        # Parse the response
        parsed_address = parse_google_address_response(api_response)

        # Check if all elements are empty/None
        if all(not component or component.strip() == "" for component in parsed_address):
            print("\nError occurred. Can't parse the address")

        else:
            # Extract individual components
            name = parsed_address[0]
            street = parsed_address[1]
            city = parsed_address[2]
            postcode = parsed_address[3]
            country_code = parsed_address[4]
            
            # Check if essential components (name, postcode, country_code) are not empty
            if (name and name.strip() != "" and 
                postcode and postcode.strip() != "" and 
                country_code and country_code.strip() != ""):
                
                # Count data rows in CSV
                # total_rows = len(df)

                # Define target columns and corresponding data
                target_columns = [f"{column}NAME1", f"{column}STREET1", f"{column}POSTCODE", f"{column}CITY", f"{column}COUNTRYID"]
                address_data = [name, street, postcode, city, country_code]
                
                # Create columns if they don't exist and populate with parsed data
                for col, data in zip(target_columns, address_data):
                    if col not in df.columns:
                        df[col] = ""
                    # Fill all rows with the same parsed data
                    df[col] = data
                
                # Empty the original address column
                df[addr_total_column] = ""
                
                print("\nParsed Address Components:")
                print(f"Name: {parsed_address[0]}")
                print(f"Street: {parsed_address[1]}")
                print(f"City: {parsed_address[2]}")
                print(f"Postcode: {parsed_address[3]}")
                print(f"Country Code: {parsed_address[4]}")
            
            else:
                print("\nSkipping CSV update: Essential components (name, postcode, country_code) are missing")

    # Save the updated CSV 
    df.to_csv(output_csv, sep=';', index=False)
    print(f"\nNew CSV file created successfully: {output_csv}")

if __name__ == "__main__":

    parser = argparse.ArgumentParser(description="Process addresses from a CSV file using Google Address Validation API.")
    parser.add_argument("--input_csv", type=str, required=True, help="Path to the input CSV file.")
    parser.add_argument("--output_csv", type=str, help="Desired path for the output CSV file. Defaults to input_csv_gav.csv if not provided.")    
    args = parser.parse_args()
    input_csv_path = args.input_csv
    output_csv_path = args.output_csv

    api_key = "" # Set your Google API key here

    process_csv(input_csv_path, output_csv_path, ["SELLER", "BUYER", "SHIPTO", "INVOICEE"], api_key)
