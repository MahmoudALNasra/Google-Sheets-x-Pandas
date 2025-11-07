# --- 1. Installation and Imports ---
# Install the necessary libraries
!pip install gspread pandas gspread-dataframe

from google.colab import auth
import gspread
from google.auth import default
import pandas as pd
from gspread_dataframe import set_with_dataframe

# --- 2. Authentication and Configuration (Rerun if Colab session reset) ---
# Authenticate your Google account
# This will prompt you to follow a link, select your account, and copy/paste an authorization code.
auth.authenticate_user()

# Authorize gspread client
creds, _ = default()
gc = gspread.authorize(creds)

# --- Configuration Variables ---
spreadsheet_id = 'your Google sheet id'
source_worksheet_title = 'Name of the Tab'
website_column_name = 'Name of the Column'
email_column_name = 'Name of the column' # NEW COLUMN NAME
target_worksheet_title = 'Target sheet name'

# --- 3. Data Processing and Writing ---
try:
    # 3a. Open the spreadsheet
    spreadsheet = gc.open_by_key(spreadsheet_id)
    print(f"Successfully opened spreadsheet: {spreadsheet.title}")
    
    # 3b. Get and filter the data (HOTEL_filtered) - FIX FOR DUPLICATE HEADERS
    worksheet_source = spreadsheet.worksheet(source_worksheet_title)
    
    # Get ALL values to handle the blank/duplicate header issue
    all_values = worksheet_source.get_all_values()
    
    # Separate the headers (first row) from the data
    headers = all_values[0]
    data_rows = all_values[1:] 

    # Create the DataFrame
    df = pd.DataFrame(data_rows, columns=headers)
    
    # Clean up any columns that had a blank name in the header row
    df = df.drop(columns=[''], errors='ignore')
    print("Cleaned DataFrame by removing columns with blank headers.")
    
    # --- Check Required Column Names ---
    required_columns = [website_column_name, email_column_name]
    for col in required_columns:
        if col not in df.columns:
             raise KeyError(f"Column header '{col}' not found after cleaning. Available columns: {list(df.columns)}")

    # --- Combined Filtering Logic ---
    print(f"Original rows from '{source_worksheet_title}': {len(df)}")
    
    # 1. Filter Mask: Exclude rows where 'Website' column contains 'booking'
    filter_mask_booking = ~df[website_column_name].astype(str).str.contains('booking', case=False, na=False)
    
    # 2. Filter Mask: Exclude rows where 'Website' column is empty or contains only whitespace
    filter_mask_non_empty_website = df[website_column_name].astype(str).str.strip().astype(bool)

    # 3. Filter Mask (NEW): Exclude rows where 'Extracted Emails' column is "No email found"
    # We strip whitespace and convert to lowercase for a robust check.
    filter_mask_email = ~df[email_column_name].astype(str).str.strip().str.lower().eq('no email found')

    # Combine all three filters with an AND (&) operation
    combined_mask = filter_mask_booking & filter_mask_non_empty_website & filter_mask_email
    
    # Apply the filter
    df_filtered = df[combined_mask].copy() 

    print(f"Filtered rows to write: {len(df_filtered)}")
    
    # 3c. Find or Create the target worksheet
    try:
        # Try to find the target sheet
        worksheet_target = spreadsheet.worksheet(target_worksheet_title)
        print(f"Found existing tab: '{target_worksheet_title}'. Overwriting content...")
    except gspread.exceptions.WorksheetNotFound:
        # If not found, create a new one.
        worksheet_target = spreadsheet.add_worksheet(
            title=target_worksheet_title, 
            rows=len(df_filtered) + 1, 
            cols=len(df_filtered.columns)
        )
        print(f"Created new tab: '{target_worksheet_title}'.")
        
    # 3d. Write the filtered DataFrame to the target worksheet
    set_with_dataframe(
        worksheet_target, 
        df_filtered, 
        include_index=False, 
        resize=True
    )
    
    print(f"\n✅ Success: Data filtered by Website and Email pasted into the tab '{target_worksheet_title}'.")

except gspread.exceptions.SpreadsheetNotFound:
    print(f"Error: Spreadsheet with ID '{spreadsheet_id}' not found. Check the ID and sharing permissions.")
except gspread.exceptions.WorksheetNotFound:
    print(f"Error: Source worksheet '{source_worksheet_title}' not found in the spreadsheet. Please check the tab name.")
except KeyError as e:
    # This catches errors if the column names are incorrect
    print(e)
except Exception as e:
    print(f"An unexpected error occurred: {e}")
