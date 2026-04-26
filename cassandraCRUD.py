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
# Create the keyspace and tables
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

    session.execute("""
        CREATE TABLE IF NOT EXISTS commits (
            commit_id UUID PRIMARY KEY,
            repo_name TEXT,
            actor_login TEXT,
            commit_message TEXT,
            event_type TEXT,
            created_at TEXT
        );
    """)

    session.execute("""
        CREATE TABLE IF NOT EXISTS commits_by_repo (
            repo_name TEXT,
            commit_id UUID,
            actor_login TEXT,
            commit_message TEXT,
            event_type TEXT,
            created_at TEXT,
            PRIMARY KEY (repo_name, commit_id)
        );
    """)

    session.execute("""
        CREATE TABLE IF NOT EXISTS repo_commit_counts (
            repo_name TEXT PRIMARY KEY,
            commit_count INT
        );
    """)

    print("Keyspace and tables are ready.")


# ------------------------------------------------------------
# Read one JSON object and insert commit data into Cassandra
# ------------------------------------------------------------
def insert_github_record(session, data, repo_counter):
    repo_name = data.get("repo", {}).get("name", "Unknown Repository")
    actor_login = data.get("actor", {}).get("login", "Unknown User")
    event_type = data.get("type", "Unknown Event")
    created_at = data.get("created_at", "Unknown Date")

    commits = data.get("payload", {}).get("commits", [])

    # Some GitHub Archive records may not contain commits.
    if not commits:
        return 0

    records_added = 0

    for commit in commits:
        commit_id = uuid.uuid4()
        commit_message = commit.get("message", "No commit message")

        session.execute("""
            INSERT INTO commits
            (commit_id, repo_name, actor_login, commit_message, event_type, created_at)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (
            commit_id,
            repo_name,
            actor_login,
            commit_message,
            event_type,
            created_at
        ))

        session.execute("""
            INSERT INTO commits_by_repo
            (repo_name, commit_id, actor_login, commit_message, event_type, created_at)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (
            repo_name,
            commit_id,
            actor_login,
            commit_message,
            event_type,
            created_at
        ))

        repo_counter[repo_name] += 1
        records_added += 1

    return records_added


# ------------------------------------------------------------
# Import all JSON files from a local folder
# ------------------------------------------------------------
def import_json_folder(session):
    folder_path = input("Enter the local GitHub Archive folder name: ") # Call for user input to determine the name of the Archive folder

    if not os.path.isdir(folder_path):
        print("Folder was not found. Please check the folder location and name. Must be in same folder as program.")
        return

    json_files = []

    for file_name in os.listdir(folder_path):
        if file_name.lower().endswith(".json"):
            json_files.append(file_name)

    if not json_files:
        print("No JSON files were found in that folder.")
        return

    repo_counter = Counter()
    total_records_added = 0

    for file_name in json_files:
        file_path = os.path.join(folder_path, file_name)

        print(f"\nImporting file: {file_name}")

        try:
            with open(file_path, "r", encoding="utf-8") as file:
                content = file.read().strip()

                # Handles a file formatted as a JSON array.
                if content.startswith("["):
                    try:
                        data_list = json.loads(content)

                        for data in data_list:
                            total_records_added += insert_github_record(
                                session,
                                data,
                                repo_counter
                            )

                    except json.JSONDecodeError:
                        print(f"Could not read JSON array in {file_name}.")

                # Handles line-by-line JSON records.
                else:
                    file.seek(0)

                    for line in file:
                        line = line.strip()

                        if line:
                            try:
                                data = json.loads(line)
                                total_records_added += insert_github_record(
                                    session,
                                    data,
                                    repo_counter
                                )

                            except json.JSONDecodeError:
                                print(f"Skipping invalid JSON line in {file_name}.")

        except Exception as error:
            print(f"Error reading {file_name}:", error)

    # Update commit count totals for each repository.
    for repo_name, count in repo_counter.items():
        existing = session.execute("""
            SELECT commit_count FROM repo_commit_counts
            WHERE repo_name = %s
        """, (repo_name,)).one()

        if existing:
            new_count = existing.commit_count + count
        else:
            new_count = count

        session.execute("""
            INSERT INTO repo_commit_counts
            (repo_name, commit_count)
            VALUES (%s, %s)
        """, (repo_name, new_count))

    print("\nImport complete.")
    print(f"JSON files processed: {len(json_files)}")
    print(f"Commit records added: {total_records_added}")


# ------------------------------------------------------------
# CREATE: Add a new commit manually
# ------------------------------------------------------------
def create_commit(session):
    commit_id = uuid.uuid4()

    repo_name = input("Enter repository name: ")
    actor_login = input("Enter GitHub username: ")
    commit_message = input("Enter commit message: ")
    event_type = input("Enter event type, such as PushEvent: ")
    created_at = input("Enter created date/time: ")

    session.execute("""
        INSERT INTO commits
        (commit_id, repo_name, actor_login, commit_message, event_type, created_at)
        VALUES (%s, %s, %s, %s, %s, %s)
    """, (
        commit_id,
        repo_name,
        actor_login,
        commit_message,
        event_type,
        created_at
    ))

    session.execute("""
        INSERT INTO commits_by_repo
        (repo_name, commit_id, actor_login, commit_message, event_type, created_at)
        VALUES (%s, %s, %s, %s, %s, %s)
    """, (
        repo_name,
        commit_id,
        actor_login,
        commit_message,
        event_type,
        created_at
    ))

    existing = session.execute("""
        SELECT commit_count FROM repo_commit_counts
        WHERE repo_name = %s
    """, (repo_name,)).one()

    if existing:
        new_count = existing.commit_count + 1
    else:
        new_count = 1

    session.execute("""
        INSERT INTO repo_commit_counts
        (repo_name, commit_count)
        VALUES (%s, %s)
    """, (repo_name, new_count))

    print("Commit created successfully.")
    print("Commit ID:", commit_id)


# ------------------------------------------------------------
# READ: Display commits by repository name
# ------------------------------------------------------------
def read_commits_by_repo(session):
    repo_name = input("Enter repository name to search: ")

    rows = session.execute("""
        SELECT commit_id, actor_login, commit_message, event_type, created_at
        FROM commits_by_repo
        WHERE repo_name = %s
    """, (repo_name,))

    found = False

    for row in rows:
        found = True
        print("\nCommit ID:", row.commit_id)
        print("Repository:", repo_name)
        print("User:", row.actor_login)
        print("Message:", row.commit_message)
        print("Event Type:", row.event_type)
        print("Created At:", row.created_at)

    if not found:
        print("No commits found for that repository.")


# ------------------------------------------------------------
# UPDATE: Update a commit message by commit ID
# ------------------------------------------------------------
def update_commit_message(session):
    commit_id_input = input("Enter commit ID to update: ")

    try:
        commit_id = uuid.UUID(commit_id_input)
    except ValueError:
        print("Invalid commit ID format.")
        return

    row = session.execute("""
        SELECT repo_name FROM commits
        WHERE commit_id = %s
    """, (commit_id,)).one()

    if not row:
        print("Commit ID was not found.")
        return

    new_message = input("Enter the new commit message: ")

    session.execute("""
        UPDATE commits
        SET commit_message = %s
        WHERE commit_id = %s
    """, (new_message, commit_id))

    session.execute("""
        UPDATE commits_by_repo
        SET commit_message = %s
        WHERE repo_name = %s AND commit_id = %s
    """, (new_message, row.repo_name, commit_id))

    print("Commit message updated successfully.")


# ------------------------------------------------------------
# DELETE: Delete a commit by commit ID
# ------------------------------------------------------------
def delete_commit(session):
    commit_id_input = input("Enter commit ID to delete: ")

    try:
        commit_id = uuid.UUID(commit_id_input)
    except ValueError:
        print("Invalid commit ID format.")
        return

    row = session.execute("""
        SELECT repo_name FROM commits
        WHERE commit_id = %s
    """, (commit_id,)).one()

    if not row:
        print("Commit ID was not found.")
        return

    repo_name = row.repo_name

    session.execute("""
        DELETE FROM commits
        WHERE commit_id = %s
    """, (commit_id,))

    session.execute("""
        DELETE FROM commits_by_repo
        WHERE repo_name = %s AND commit_id = %s
    """, (repo_name, commit_id))

    count_row = session.execute("""
        SELECT commit_count FROM repo_commit_counts
        WHERE repo_name = %s
    """, (repo_name,)).one()

    if count_row and count_row.commit_count > 0:
        updated_count = count_row.commit_count - 1

        session.execute("""
            INSERT INTO repo_commit_counts
            (repo_name, commit_count)
            VALUES (%s, %s)
        """, (repo_name, updated_count))

    print("Commit deleted successfully.")


# ------------------------------------------------------------
# FEATURE 1:
# Display trending repositories based on commit count
# ------------------------------------------------------------
def show_trending_repositories(session):
    rows = session.execute("""
        SELECT repo_name, commit_count
        FROM repo_commit_counts
    """)

    repo_list = []

    for row in rows:
        repo_list.append((row.repo_name, row.commit_count))

    repo_list.sort(key=lambda item: item[1], reverse=True)

    print("\nTop Trending Repositories by Commit Count")
    print("-----------------------------------------")

    if not repo_list:
        print("No repository data found.")
        return

    for repo_name, commit_count in repo_list[:10]:
        print(f"{repo_name}: {commit_count} commits")


# ------------------------------------------------------------
# FEATURE 2:
# Display event type distribution
# ------------------------------------------------------------
def show_event_type_distribution(session):
    rows = session.execute("""
        SELECT event_type FROM commits
    """)

    event_counter = Counter()

    # loop to run through listed events and count each instance of variance
    for row in rows:
        event_counter[row.event_type] += 1

    print("\nEvent Type Distribution")
    print("-----------------------")

    if not event_counter:
        print("No event data found.")
        return

    for event_type, count in event_counter.items():
        print(f"{event_type}: {count}")


# ------------------------------------------------------------
# FEATURE 3:
# Display most common words in commit messages
# ------------------------------------------------------------
def show_common_commit_words(session):
    rows = session.execute("""
        SELECT commit_message FROM commits
    """)

    word_counter = Counter()

    # Array of words to skip over in the search process due to their high frequency of use in the English language
    ignored_words = {
        "the", "and", "for", "with", "from", "this",
        "that", "you", "are", "was", "have", "has",
        "fix", "add", "update", "added", "updated"
    }

    # Stacking for loops to run through message, separate each word, strip clean of non-letter characters, and store in array with counter increment for display
    for row in rows:
        words = row.commit_message.lower().split()

        for word in words:
            cleaned_word = word.strip(".,!?;:()[]{}\"'") # Stripping the pulled word from the commit message to remove punctuation and non-letter characters

            if len(cleaned_word) > 2 and cleaned_word not in ignored_words:
                word_counter[cleaned_word] += 1

    print("\nMost Common Words in Commit Messages")
    print("------------------------------------")

    if not word_counter:
        print("No commit message data found.")
        return

    for word, count in word_counter.most_common(10):
        print(f"{word}: {count}")


# ------------------------------------------------------------
# Display the menu
# ------------------------------------------------------------
def display_menu():
    print("\nLocal Cassandra GitHub Archive CRUD Application")
    print("-----------------------------------------------")
    print("1. Import GitHub Archive JSON Files from Local Folder")
    print("2. Create a New Commit Record")
    print("3. Read Commits by Repository")
    print("4. Update a Commit Message")
    print("5. Delete a Commit Record")
    print("6. Feature: Show Trending Repositories")
    print("7. Feature: Show Event Type Distribution")
    print("8. Feature: Show Common Commit Message Words")
    print("9. Exit")


# ------------------------------------------------------------
# Main program
# ------------------------------------------------------------
def main():
    cluster, session = connect_to_cassandra()

    if session is None:  # Error catch to prevent program lockup
        print("Program stopped because Cassandra connection failed.")
        return

    setup_database(session) # Command call for the setup function to establish the local connection to the Cassandra database instance

    while True:
        display_menu()
        choice = input("Enter your choice: ")

        if choice == "1":
            import_json_folder(session)  # Command call to the import function to import the JSON data from the GitHub Archive folder to the Cassandra database
        elif choice == "2":
            create_commit(session)
        elif choice == "3":
            read_commits_by_repo(session)
        elif choice == "4":
            update_commit_message(session)
        elif choice == "5":
            delete_commit(session)
        elif choice == "6":
            show_trending_repositories(session)
        elif choice == "7":
            show_event_type_distribution(session)
        elif choice == "8":
            show_common_commit_words(session)
        elif choice == "9":
            print("Exiting program.")
            break
        else:
            print("Invalid choice. Please choose a number from 1 to 9.")

    cluster.shutdown()


if __name__ == "__main__":
    main()