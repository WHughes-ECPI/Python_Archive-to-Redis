"""
Group #1
Members:
 - Will Hughes
 - Nicholas Higuera
 - Cody Ackerman
 - Sutan Tadese
Assignment: Week 1.6 Group Project Redis Integration
Purpose: This Python application reads JSON-formatted data from a local GitHub Archive dataset folder, stores it in a Redis database, and allows the user to perform CRUD operations on the stored data.

Dataset Folder Structure:
    GitHub
    └── SDC435Lab
        ├── app.py
        └── GitHubArchive-Dataset
            ├── Commits.json
            ├── Contents.json
            ├── Files.json
            ├── Languages.json
            ├── Licenses.json
            ├── Sample_Commits.json
            ├── Sample_Contents.json
            ├── Sample_Files.json
            └── Sample_Repos.json
"""

import os
import json
from collections import Counter
import matplotlib.pyplot as plt
import redis

# --------------------------
# Redis Connection Setup
# --------------------------
REDIS_HOST = 'localhost'
REDIS_PORT = 6379
REDIS_DB = 0


# --------------------------
# Dataset Folder Path
# --------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATASET_DIR = os.path.join(BASE_DIR, 'GitHubArchive-Dataset')


# --------------------------
# Redis Client Initialization
# --------------------------
def get_redis_connection():
    """Create and return a Redis connection."""
    return redis.Redis(host=REDIS_HOST, port=REDIS_PORT, db=REDIS_DB, decode_responses=True)


# --------------------------
# Display Header
# --------------------------
def print_header():
    """Print the application header."""
    print("=" * 50)
    print("Group: 1 Redis Integration Project")
    print("GitHub Archive Data Management with Redis")
    print("=" * 50)


# --------------------------
# Build Redis Key
# --------------------------
def redis_key(category, record_id):
    """Return a Redis key for a given category and record ID."""
    return f"{category}:{record_id}"

# --------------------------
# Load JSON Data into Redis
# --------------------------
def load_json_file(DATASET_DIR, filename):
    """Load one JSON file from the dataset directory into Redis."""
    file_path = os.path.join(DATASET_DIR, filename)

    try:
        with open(file_path, "r", encoding="utf-8") as file:
            data = json.load(file)
            print(f"Loaded {len(data)} records from {filename}")
            return data
    except FileNotFoundError:
        print(f"File not found: {filename}")
    except json.JSONDecodeError:
        print(f"Error decoding JSON in file: {filename}")
    except Exception as exc:
        print(f"Error loading {filename}: {exc}")
        
    return None


# --------------------------
# Create record
# --------------------------
def create_record(r, category, record_id, record_data):
    """ Store a record in Redis as a JSON string."""
    key = redis_key(category, record_id)

    if r.exists(key, json.dumps(record_data)):
        print("Record already exists.")
        return
    
    r.set(key, json.dumps(record_data))
    r.sadd(f"{category}:ids", record_id)
    print(f"Record created with ID: {record_id} in category: {category}")


# --------------------------
# Read record
# --------------------------
def read_record(r, category, record_id):
    """ Retrieve a record from Redis"""
    key = redis_key(category, record_id)
    value = r.get(key)

    if value is None:
        print(f"Record with ID: {record_id} not found in category: {category}")
        return None

    data = json.loads(value)
    print(json.dumps(data, indent=4))
    return data


# --------------------------
# Update record
# --------------------------
def update_record(r, category, record_id, updated_data):
    """ Update an existing record in Redis."""
    key = redis_key(category, record_id)
    value = r.get(key)

    if value is None:
        print(f"Record with ID: {record_id} not found in category: {category}")
        return
    
    data = json.loads(value)

    print("Current Record:")
    print(json.dumps(data, indent=4))

    field = input("Enter the field to update (or 'exit' to cancel): ")
    if field.lower() == 'exit':
        print("Update cancelled.")
        return
    if field not in data:
        print(f"Field '{field}' not found in the record.")
        return
    new_value = input(f"Enter the new value for '{field}': ")
    data[field] = new_value
    r.set(key, json.dumps(data))
    print(f"Record with ID: {record_id} updated successfully.")


# --------------------------
# Delete record
# --------------------------
def delete_record(r, category, record_id):
    """ Delete a record from Redis."""
    key = redis_key(category, record_id)

    if not r.exists(key):
        print(f"Record with ID: {record_id} not found in category: {category}")
        return
    
    r.delete(key)
    r.srem(f"{category}:ids", record_id)
    print(f"Record with ID: {record_id} deleted successfully.")


# --------------------------
# Delete all application data
# --------------------------
def delete_all_data(r):
    """Delete all data related to the application from Redis."""
    keys = r.keys("*")
    if keys:
        r.delete(*keys)
        print("All application data deleted from Redis.")
    else:
        print("No data found to delete.")


# --------------------------
# Import dataset file into Redis
# --------------------------
def import_dataset_file(r, filename):
    """Import a dataset file into Redis."""
    data = load_json_file(DATASET_DIR, filename)
    if data is None:
        return

    count = 0

    # Case 1: JSON file is a list
    if isinstance(data, list):
        for index, item in enumerate(data, start=1):
            record_id = str(item.get("id", index)) if isinstance(item, dict) else str(index)
            create_record(r, category, record_id, item)
            count += 1

    # Case 2: JSON file is a single object
    elif isinstance(data, dict):
        for key, value in data.items():
            create_record(r, category, str(key), value)
            count += 1

    else:
        print(f"Unsupported JSON structure in file: {filename}")
        return

    print(f"Imported {count} records from {filename}")


# --------------------------
# List stored IDs
# --------------------------
def list_ids(r, category):
    """Display all stored record IDs for a given category."""
    ids = sorted(r.smembers(f"{category}:ids"))

    if not ids:
        print(f"No records found in category: {category}")
        return

    print(f"\nStored Record IDs in category '{category}':")
    for record_id in ids:
        print(f"- {record_id}")


# --------------------------
# Feature 1: Count records by category
# --------------------------
def count_records_by_category(r, category):
    """Count and display the number of records in a given category."""
    categories = ["commits", 'contents', 'files', 'languages', 'licenses', 'repos']

    print("\nRecord Counts by Category:")
    for category in categories:
        count = r.scard(f"{category}:ids")
        print(f"{category.capitalize()}: {count}")


# --------------------------
# Feature 2: Most common languages
# --------------------------
def show_top_languages(r):
    """Analyze the languages dataset by showing the most common langauge names."""
    ids = r.smembers("gha:languages:ids")
    if not ids:
        print("No language records found.")
        return

    counter = Counter()

    for record_id in ids:
        value = r.get(redis_key("languages", record_id ))
        if value:
            data = json.loads(value)

            if isinstance(data, dict):
                for key in data.keys():
                    counter[key] += 1
            elif isinstance(data, str):
                counter[data] += 1

    print("\nTop 10 Most Common Languages:")
    for language, count in counter.most_common(10):
        print(f"{language}: {count} occurrences")


# --------------------------
# Feature 3: Visualize records by category
# --------------------------
def plot_category_counts(r):
    """Visualize the number of records in each category using a bar chart."""
    categories = ["commits", 'contents', 'files', 'languages', 'licenses', 'repos']
    counts = [r.scard(f"{category}:ids") for category in categories]

    plt.figure(figsize=(10, 6))
    plt.bar(categories, counts, color='skyblue')
    plt.xlabel('Category')
    plt.ylabel('Number of Records')
    plt.title('Number of Records by Category')
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.show()


# --------------------------
# Manual Create
# --------------------------
def manual_create():
    """Allow the user to manually create a record."""
    category = input("Enter the category for the new record: ")
    record_id = input("Enter the ID for the new record: ")
    record_data_input = input("Enter the record data as a JSON string: ")

    try:
        record_data = json.loads(record_data_input)
        create_record(r, category, record_id, record_data)
    except json.JSONDecodeError:
        print("Invalid JSON format. Record creation failed.")


# --------------------------
# Menu
# --------------------------
def display_menu():
    """Display the main menu options."""
    print("\nMain Menu")
    print("1. Import Commits.json")
    print("2. Import Contents.json")
    print("3. Import Files.json")
    print("4. Import Languages.json")
    print("5. Import Licenses.json")
    print("6. Import Sample_Repos.json")
    print("7. Create a new record manually")
    print("8. Read a record")
    print("9. Update a record")
    print("10. Delete a record")
    print("11. List IDs in a category")
    print("12. Show record counts by category")
    print("13. Show top language entries")
    print("14. Plot category counts")
    print("15. Delete all application data")
    print("16. Exit")


# --------------------------
# Main Program
# --------------------------
def main():
    """Main function to run the application."""
    print_header()

    try:
        r = get_redis_connection()
        r.ping()
        print("Connected to Redis successfully.")
    except Exception as exc:
        print(f"Could not connect to Redis: {exc}")
        print("Make sure Redis is running.")
        return

    while True:
        display_menu()
        choice = input("Enter your choice (1-16): ")

        if choice == '1':
            import_dataset_file(r, "Commits.json")
        elif choice == '2':
            import_dataset_file(r, "Contents.json")
        elif choice == '3':
            import_dataset_file(r, "Files.json")
        elif choice == '4':
            import_dataset_file(r, "Languages.json")
        elif choice == '5':
            import_dataset_file(r, "Licenses.json")
        elif choice == '6':
            import_dataset_file(r, "Sample_Repos.json")
        elif choice == '7':
            manual_create()
        elif choice == '8':
            category = input("Enter the category of the record to read: ")
            record_id = input("Enter the ID of the record to read: ")
            read_record(r, category, record_id)
        elif choice == '9':
            category = input("Enter the category of the record to update: ")
            record_id = input("Enter the ID of the record to update: ")
            update_record(r, category, record_id)
        elif choice == '10':
            category = input("Enter the category of the record to delete: ")
            record_id = input("Enter the ID of the record to delete: ")
            delete_record(r, category, record_id)
        elif choice == '11':
            category = input("Enter the category to list IDs from: ")
            list_ids(r, category)
        elif choice == '12':
            count_records_by_category(r)
        elif choice == '13':
            show_top_languages(r)
        elif choice == '14':
            plot_category_counts(r)
        elif choice == '15':
            confirm = input("Are you sure you want to delete all application data? (yes/no): ")
            if confirm.lower() == 'yes':
                delete_all_data(r)
                print("All application data deleted.")
            else:
                print("Delete operation cancelled.")
        elif choice == '16':
            print("Exiting application. Goodbye!")
            break
        else:
            print("Invalid choice. Please enter a number between 1 and 16.")

if __name__ == "__main__":
    main()