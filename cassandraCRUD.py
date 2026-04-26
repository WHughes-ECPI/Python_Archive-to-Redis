# ------------------------------------------------------------
# Name: William Hughes
# Date: April 26, 2026
# Assignment: Cassandra GitHub Archive CRUD Application
# Purpose:
# This program connects to a local Cassandra database and reads
# GitHub Archive JSON files from a local folder. It imports the
# data into Cassandra, allows CRUD operations, and provides
# basic analysis features.
# ------------------------------------------------------------


import json
import uuid
import os
from collections import Counter
from cassandra.cluster import Cluster


# ------------------------------------------------------------
# Connect to the local Cassandra database
# ------------------------------------------------------------
def connect_to_cassandra():
    # Establishes a connection to the local Cassandra database and returns the cluster and session objects.
    try:
        cluster = Cluster()
        session = cluster.connect()
        print("Connected to local Cassandra database.")
        return cluster, session
    except Exception as error:
        print("Error connecting to Cassandra:", error)
        return None, None



# ------------------------------------------------------------
# Create keyspace and tables
# ------------------------------------------------------------
def setup_database(session):
    # Creates the keyspace and tables needed for the application if they do not already exist.
    # SimpleStrategy with replication factor 1 is used for local development. In production, a more robust strategy should be considered.
    session.execute("""
        CREATE KEYSPACE IF NOT EXISTS githubarchive
        WITH replication = {
            'class': 'SimpleStrategy',
            'replication_factor': 1
        };
    """)

    session.set_keyspace("githubarchive")

    # Main table for repository data
    # repo_name is the primary key, which allows for efficient lookups by repository name. Watch count is stored as an integer.
    session.execute("""
        CREATE TABLE IF NOT EXISTS repositories (
            repo_name TEXT PRIMARY KEY,
            watch_count INT
        );
    """)

    # Table used for grouping repositories by owner/organization
    session.execute("""
        CREATE TABLE IF NOT EXISTS repositories_by_owner (
            owner_name TEXT,
            repo_name TEXT,
            watch_count INT,
            PRIMARY KEY (owner_name, repo_name)
        );
    """)

    print("Keyspace and tables are ready.")


# ------------------------------------------------------------
# Insert one repository record into Cassandra
# ------------------------------------------------------------
def insert_repository_record(session, data):
    # This function takes a session and a data dictionary, extracts the repository name and watch count, and inserts the record into both tables. It returns True if the record was successfully inserted, or False if the repository name was missing.
    # The function also handles cases where the watch count is not a valid number and defaults it to 0. It extracts the owner name from the repository name for the repositories_by_owner table.
    repo_name = data.get("repo_name", "").strip()
    watch_count = data.get("watch_count", "0")

    if repo_name == "":
        return False

    # Validates that the watch count is a number and converts it to an integer. If the watch count is not a valid number, it defaults to 0.
    try:
        watch_count = int(watch_count)
    except ValueError:
        watch_count = 0

    if "/" in repo_name:
        owner_name = repo_name.split("/")[0]
    else:
        owner_name = "Unknown"

    session.execute("""
        INSERT INTO repositories
        (repo_name, watch_count)
        VALUES (%s, %s)
    """, (repo_name, watch_count))

    session.execute("""
        INSERT INTO repositories_by_owner
        (owner_name, repo_name, watch_count)
        VALUES (%s, %s, %s)
    """, (owner_name, repo_name, watch_count))

    return True


# ------------------------------------------------------------
# Import JSON files from the local GitHubArchive folder
# ------------------------------------------------------------
def import_json_folder(session):
    # This function prompts the user for the local folder path containing GitHub Archive JSON files, reads each file, and imports the repository data into Cassandra. It handles both JSON array files and line-by-line JSON files. The function also counts the total number of records added and provides feedback on the import process.
    # It checks if the folder exists and if it contains any JSON files before attempting to read them. It also handles JSON decoding errors gracefully, allowing the import process to continue even if some files or lines are invalid
    folder_path = input("Enter the local GitHubArchive folder path: ")

    if not os.path.isdir(folder_path):
        print("Folder was not found. Please check the folder path.")
        return

    json_files = []

    # Iterates through the files in the specified folder and collects the names of those that end with the .json extension. This allows the function to identify which files to read and import into Cassandra.
    for file_name in os.listdir(folder_path):
        if file_name.lower().endswith(".json"):
            json_files.append(file_name)

    if not json_files:
        print("No JSON files were found in the GitHubArchive folder.")
        return

    total_records_added = 0

    for file_name in json_files:
        file_path = os.path.join(folder_path, file_name)

        print(f"\nImporting file: {file_name}")

        try:
            with open(file_path, "r", encoding="utf-8") as file:
                content = file.read().strip()

                # Handles JSON array files:
                # [
                #   {"repo_name": "facebook/react", "watch_count": "10458"}
                # ]
                if content.startswith("["):
                    try:
                        data_list = json.loads(content)

                        for data in data_list:
                            if insert_repository_record(session, data):
                                total_records_added += 1

                    except json.JSONDecodeError:
                        print(f"Could not read JSON array in {file_name}.")

                # Handles line-by-line JSON files:
                # {"repo_name":"facebook/react","watch_count":"10458"}
                # {"repo_name":"vuejs/vue","watch_count":"8822"}
                else:
                    file.seek(0)

                    for line in file:
                        line = line.strip()

                        if line:
                            try:
                                data = json.loads(line)

                                if insert_repository_record(session, data):
                                    total_records_added += 1

                            except json.JSONDecodeError:
                                print(f"Skipping invalid JSON line in {file_name}.")

        except Exception as error:
            print(f"Error reading {file_name}:", error)

    print("\nImport complete.")
    print(f"JSON files processed: {len(json_files)}")
    print(f"Repository records added: {total_records_added}")


# ------------------------------------------------------------
# CREATE: Add a new repository manually
# ------------------------------------------------------------
def create_repository(session):
    # This function prompts the user to enter a repository name and watch count, validates the input, and inserts the new repository record into both tables in Cassandra. It also extracts the owner name from the repository name for the repositories_by_owner table. The function provides feedback on whether the record was created successfully or if there were any input errors.
    # The repository name should be in the format "owner/repo", such as "facebook/react". If the watch count is not a valid number, the function will display an error message and will not attempt to insert the record.
    repo_name = input("Enter repository name, such as facebook/react: ")
    watch_count_input = input("Enter watch count: ")

    # Validates that the input is a number and converts it to an integer. If the input is not a valid number, it displays an error message and exits the function without attempting to insert the record.
    try:
        watch_count = int(watch_count_input)
    except ValueError:
        print("Watch count must be a number.")
        return

    if "/" in repo_name:
        owner_name = repo_name.split("/")[0]
    else:
        owner_name = "Unknown"

    session.execute("""
        INSERT INTO repositories
        (repo_name, watch_count)
        VALUES (%s, %s)
    """, (repo_name, watch_count))

    session.execute("""
        INSERT INTO repositories_by_owner
        (owner_name, repo_name, watch_count)
        VALUES (%s, %s, %s)
    """, (owner_name, repo_name, watch_count))

    print("Repository record created successfully.")


# ------------------------------------------------------------
# READ: Search for a repository by name
# ------------------------------------------------------------
def read_repository(session):
    # This function prompts the user to enter a repository name, queries the repositories table in Cassandra for that name, and displays the repository information if found. If the repository is not found, it informs the user accordingly. The function also handles cases where the input is empty or invalid.
    # The repository name should be in the format "owner/repo", such as "facebook/react". The function uses a parameterized query to prevent SQL injection and ensure safe querying of the database.
    repo_name = input("Enter repository name to search: ")

    row = session.execute("""
        SELECT repo_name, watch_count
        FROM repositories
        WHERE repo_name = %s
    """, (repo_name,)).one()

    # Displays the repository information if found, including the repository name and watch count. If the repository is not found, it informs the user accordingly.
    if row:
        print("\nRepository Found")
        print("----------------")
        print("Repository Name:", row.repo_name)
        print("Watch Count:", row.watch_count)
    else:
        print("Repository was not found.")


# ------------------------------------------------------------
# READ: Display repositories by owner/organization
# ------------------------------------------------------------
def read_repositories_by_owner(session):
    # This function prompts the user to enter an owner or organization name, queries the repositories_by_owner table in Cassandra for all repositories owned by that name, and displays the repository names and watch counts. If no repositories are found for that owner, it informs the user accordingly. The function also handles cases where the input is empty or invalid.
    # The owner name should be the part of the repository name before the "/", such as "facebook" for "facebook/react". The function uses a parameterized query to safely query the database and prevent SQL injection.
    owner_name = input("Enter owner or organization name, such as facebook: ")

    rows = session.execute("""
        SELECT repo_name, watch_count
        FROM repositories_by_owner
        WHERE owner_name = %s
    """, (owner_name,))

    found = False

    print(f"\nRepositories Owned by {owner_name}")
    print("--------------------------------")

    # Iterates through the query results and displays the repository names and watch counts for the specified owner. If no records are found, it will indicate that no repositories were found for that owner.
    for row in rows:
        found = True
        print(f"{row.repo_name}: {row.watch_count} watchers")

    if not found:
        print("No repositories found for that owner.")


# ------------------------------------------------------------
# UPDATE: Update a repository watch count
# ------------------------------------------------------------
def update_watch_count(session):
    # This function prompts the user to enter a repository name and a new watch count, validates the input, and updates the watch count for that repository in both tables in Cassandra. It also extracts the owner name from the repository name for the repositories_by_owner table. The function provides feedback on whether the update was successful or if there were any input errors or if the repository was not found.
    # The repository name should be in the format "owner/repo", such as "facebook/react". The function uses parameterized queries to safely update the database and prevent SQL injection. If the repository is not found, it informs the user and does not attempt to perform the update.
    repo_name = input("Enter repository name to update: ")

    row = session.execute("""
        SELECT repo_name, watch_count
        FROM repositories
        WHERE repo_name = %s
    """, (repo_name,)).one()

    if not row:
        print("Repository was not found.")
        return

    watch_count_input = input("Enter the new watch count: ")

    # Validates that the input is a number and converts it to an integer. If the input is not a valid number, it displays an error message and exits the function without attempting to update the database.
    try:
        new_watch_count = int(watch_count_input)
    except ValueError:
        print("Watch count must be a number.")
        return

    if "/" in repo_name:
        owner_name = repo_name.split("/")[0]
    else:
        owner_name = "Unknown"

    session.execute("""
        UPDATE repositories
        SET watch_count = %s
        WHERE repo_name = %s
    """, (new_watch_count, repo_name))

    session.execute("""
        UPDATE repositories_by_owner
        SET watch_count = %s
        WHERE owner_name = %s AND repo_name = %s
    """, (new_watch_count, owner_name, repo_name))

    print("Watch count updated successfully.")


# ------------------------------------------------------------
# DELETE: Delete a repository record
# ------------------------------------------------------------
def delete_repository(session):
    # This function prompts the user to enter a repository name, checks if that repository exists in the repositories table in Cassandra, and if it does, deletes the record from both tables. It also extracts the owner name from the repository name for the repositories_by_owner table. The function provides feedback on whether the deletion was successful or if the repository was not found.
    # The repository name should be in the format "owner/repo", such as "facebook/react". The function uses parameterized queries to safely delete records from the database and prevent SQL injection. If the repository is not found, it informs the user and does not attempt to perform the deletion.
    repo_name = input("Enter repository name to delete: ")

    # Checks if the repository exists before attempting to delete it. If the repository is not found, it informs the user and exits the function without performing any deletion.
    row = session.execute("""
        SELECT repo_name
        FROM repositories
        WHERE repo_name = %s
    """, (repo_name,)).one()

    if not row:
        print("Repository was not found.")
        return

    # Extracts the owner name from the repository name for the repositories_by_owner table. This is necessary to ensure that the correct record is deleted from that table, as it uses a composite primary key of owner_name and repo_name.
    if "/" in repo_name:
        owner_name = repo_name.split("/")[0]
    else:
        owner_name = "Unknown"

    session.execute("""
        DELETE FROM repositories
        WHERE repo_name = %s
    """, (repo_name,))

    session.execute("""
        DELETE FROM repositories_by_owner
        WHERE owner_name = %s AND repo_name = %s
    """, (owner_name, repo_name))

    print("Repository record deleted successfully.")


# ------------------------------------------------------------
# FEATURE 1:
# Display top repositories by watch count
# ------------------------------------------------------------
def show_top_repositories(session):
    # This function queries the repositories table in Cassandra for all repository records, sorts them by watch count in descending order, and displays the top 10 repositories with their watch counts. If no repository data is found, it informs the user accordingly.
    # The function retrieves all records from the repositories table, stores them in a list, and then sorts that list by the watch count before displaying the results. This allows for efficient retrieval and sorting of the data to show the most popular repositories based on watch count.
    rows = session.execute("""
        SELECT repo_name, watch_count
        FROM repositories
    """)

    repo_list = []

    # Stores the repository name and watch count for each record in a list for sorting and display. Each item in the list is a tuple containing the repository name and its corresponding watch count.
    for row in rows:
        repo_list.append((row.repo_name, row.watch_count))

    repo_list.sort(key=lambda item: item[1], reverse=True)

    print("\nTop 10 Repositories by Watch Count")
    print("----------------------------------")

    if not repo_list:
        print("No repository data found.")
        return

    for repo_name, watch_count in repo_list[:10]:
        print(f"{repo_name}: {watch_count} watchers")


# ------------------------------------------------------------
# FEATURE 2:
# Display repositories above a user-entered watch count
# ------------------------------------------------------------
def show_repositories_above_watch_count(session):
    # This function prompts the user to enter a minimum watch count, validates the input, and then queries the repositories table in Cassandra for all repository records. It filters the records to find those with a watch count greater than or equal to the user-entered value, sorts them by watch count in descending order, and displays the matching repositories with their watch counts. If no repositories match the criteria, it informs the user accordingly.
    # The function retrieves all records from the repositories table, checks each record against the minimum watch count, and stores the matching records in a list. It then sorts that list by watch count before displaying the results. This allows users to easily find repositories that meet or exceed their specified popularity threshold based on watch count.
    watch_count_input = input("Show repositories with watch count greater than or equal to: ")

    # Validates that the input is a number and converts it to an integer. If the input is not a valid number, it displays an error message and exits the function without attempting to query the database.
    try:
        minimum_watch_count = int(watch_count_input)
    except ValueError:
        print("Watch count must be a number.")
        return

    rows = session.execute("""
        SELECT repo_name, watch_count
        FROM repositories
    """)

    results = []

    # Filters the records to find those with a watch count greater than or equal to the minimum watch count entered by the user. It stores the matching records in a list for sorting and display.
    for row in rows:
        if row.watch_count >= minimum_watch_count:
            results.append((row.repo_name, row.watch_count))

    results.sort(key=lambda item: item[1], reverse=True)

    print(f"\nRepositories with at Least {minimum_watch_count} Watchers")
    print("------------------------------------------------")

    if not results:
        print("No repositories matched that watch count.")
        return

    for repo_name, watch_count in results:
        print(f"{repo_name}: {watch_count} watchers")


# ------------------------------------------------------------
# FEATURE 3:
# Display owner/organization distribution
# ------------------------------------------------------------
def show_owner_distribution(session):
    # This function queries the repositories table in Cassandra for all repository records, extracts the owner names from the repository names, counts the number of repositories owned by each owner/organization, and displays the distribution of repositories by owner. It shows the top 10 owners/organizations with the most repositories. If no repository data is found, it informs the user accordingly.
    # The function retrieves all records from the repositories table, extracts the owner name from each repository name (the part before the "/"), and uses a Counter to count how many repositories each owner has. It then displays the top owners based on the number of repositories they own, providing insight into which owners or organizations have the most repositories in the dataset.
    rows = session.execute("""
        SELECT repo_name
        FROM repositories
    """)

    owner_counter = Counter()

    # Iterates through the query results, extracts the owner name from each repository name, and counts how many repositories each owner has using a Counter. The owner name is determined by taking the part of the repository name before the "/" character. If there is no "/" in the repository name, it defaults to "Unknown".
    for row in rows:
        if "/" in row.repo_name:
            owner_name = row.repo_name.split("/")[0]
        else:
            owner_name = "Unknown"

        owner_counter[owner_name] += 1

    print("\nOwner / Organization Repository Distribution")
    print("--------------------------------------------")

    if not owner_counter:
        print("No repository data found.")
        return

    for owner_name, count in owner_counter.most_common(10):
        print(f"{owner_name}: {count} repositories")


# ------------------------------------------------------------
# Display menu
# ------------------------------------------------------------
def display_menu():
    # This function displays the main menu of the application, listing the available options for the user to choose from. It provides a clear and organized interface for users to interact with the application and perform various CRUD operations and analysis features related to the GitHub Archive data stored in Cassandra.
    # The menu includes options for importing JSON files, creating new repository records, reading repository information, updating watch counts, deleting records, and accessing additional features such as showing top repositories and owner distribution. It also includes an option to exit the program.
    print("\nLocal Cassandra GitHub Archive CRUD Application")
    print("-----------------------------------------------")
    print("1. Import Repository JSON Files from GitHubArchive Folder")
    print("2. Create a New Repository Record")
    print("3. Read Repository by Name")
    print("4. Read Repositories by Owner")
    print("5. Update Repository Watch Count")
    print("6. Delete Repository Record")
    print("7. Feature: Show Top Repositories by Watch Count")
    print("8. Feature: Show Repositories Above a Watch Count")
    print("9. Feature: Show Owner Distribution")
    print("10. Exit")


# ------------------------------------------------------------
# Main program
# ------------------------------------------------------------
def main():
    # Connects to the local Cassandra database and sets up the keyspace and tables. If the connection fails, it informs the user and stops the program. If the connection is successful, it displays the menu and allows the user to perform various operations until they choose to exit. Finally, it shuts down the Cassandra cluster connection before exiting.
    # The main function serves as the entry point of the application, orchestrating the flow of the program and ensuring that the database connection is established before allowing the user to interact with the menu options. It also ensures that resources are properly cleaned up by shutting down the Cassandra cluster connection when the program exits.
    cluster, session = connect_to_cassandra()

    if session is None:
        print("Program stopped because Cassandra connection failed.")
        return

    setup_database(session)

    # The program enters a loop where it continuously displays the menu and prompts the user for their choice. Based on the user's input, it calls the corresponding function to perform the desired operation. The loop continues until the user chooses to exit by entering "10". If the user enters an invalid choice, it informs them and prompts them again.
    while True:
        display_menu()
        choice = input("Enter your choice: ")

        if choice == "1":
            import_json_folder(session)
        elif choice == "2":
            create_repository(session)
        elif choice == "3":
            read_repository(session)
        elif choice == "4":
            read_repositories_by_owner(session)
        elif choice == "5":
            update_watch_count(session)
        elif choice == "6":
            delete_repository(session)
        elif choice == "7":
            show_top_repositories(session)
        elif choice == "8":
            show_repositories_above_watch_count(session)
        elif choice == "9":
            show_owner_distribution(session)
        elif choice == "10":
            print("Exiting program.")
            break
        else:
            print("Invalid choice. Please choose a number from 1 to 10.")

    cluster.shutdown()

# ------------------------------------------------------------
# Run the main program
# ------------------------------------------------------------
# The main function is called when the script is executed, starting the application and allowing the user to interact with the menu and perform CRUD operations and analysis on the GitHub Archive data stored in Cassandra.
if __name__ == "__main__":
    main()
