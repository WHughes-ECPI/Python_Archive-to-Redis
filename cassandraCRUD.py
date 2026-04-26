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
    try:
        cluster = Cluster(["127.0.0.1"])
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
    session.execute("""
        CREATE KEYSPACE IF NOT EXISTS githubarchive
        WITH replication = {
            'class': 'SimpleStrategy',
            'replication_factor': 1
        };
    """)

    session.set_keyspace("githubarchive")

    # Main table for repository data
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
    repo_name = data.get("repo_name", "").strip()
    watch_count = data.get("watch_count", "0")

    if repo_name == "":
        return False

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
    folder_path = input("Enter the local GitHubArchive folder path: ")

    if not os.path.isdir(folder_path):
        print("Folder was not found. Please check the folder path.")
        return

    json_files = []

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
    repo_name = input("Enter repository name, such as facebook/react: ")
    watch_count_input = input("Enter watch count: ")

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
    repo_name = input("Enter repository name to search: ")

    row = session.execute("""
        SELECT repo_name, watch_count
        FROM repositories
        WHERE repo_name = %s
    """, (repo_name,)).one()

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
    owner_name = input("Enter owner or organization name, such as facebook: ")

    rows = session.execute("""
        SELECT repo_name, watch_count
        FROM repositories_by_owner
        WHERE owner_name = %s
    """, (owner_name,))

    found = False

    print(f"\nRepositories Owned by {owner_name}")
    print("--------------------------------")

    for row in rows:
        found = True
        print(f"{row.repo_name}: {row.watch_count} watchers")

    if not found:
        print("No repositories found for that owner.")


# ------------------------------------------------------------
# UPDATE: Update a repository watch count
# ------------------------------------------------------------
def update_watch_count(session):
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
    repo_name = input("Enter repository name to delete: ")

    row = session.execute("""
        SELECT repo_name
        FROM repositories
        WHERE repo_name = %s
    """, (repo_name,)).one()

    if not row:
        print("Repository was not found.")
        return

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
    rows = session.execute("""
        SELECT repo_name, watch_count
        FROM repositories
    """)

    repo_list = []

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
    watch_count_input = input("Show repositories with watch count greater than or equal to: ")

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
    rows = session.execute("""
        SELECT repo_name
        FROM repositories
    """)

    owner_counter = Counter()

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
    cluster, session = connect_to_cassandra()

    if session is None:
        print("Program stopped because Cassandra connection failed.")
        return

    setup_database(session)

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


if __name__ == "__main__":
    main()