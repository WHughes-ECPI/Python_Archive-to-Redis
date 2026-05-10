# Author: Will Hughes
# Date: 5/9/2026
# Assignment: SDC435L 5.3 Project SQLite Integration
# Objective: This program will integrate with SQLite. It will allow the user to store and retrieve data from the program
# and allow the user to perform CRUD operations on the data.

import sqlite3
import json
import os
import datetime

# Database configuration
DB_NAME = "github_archive.db"
JSON_FILE = r"GitHubArchive-Dataset\Sample_Repos.json"

# Database connection
# Creates and returns a connection to the SQLite database
def get_connection():
    return sqlite3.connect(DB_NAME)


# Create database tables
# Creates the database tables if they do not already exist
def create_tables():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute('''
                      CREATE TABLE IF NOT EXISTS repositories(
                      repo_name TEXT PRIMARY KEY,
                      watch_count INTEGER NOT NULL
                      )
                   ''')

    conn.commit()
    conn.close()

    print("Database table created successfully!")


# Read JSON data
# Reads the JSON file
def read_json_data(filename):
    if not os.path.exists(filename):
        print(f"Error: Could not find {filename}.")
        print("Make sure the file/folder GitHubArchive-Dataset\Sample_Repos.json is in the same folder as this Python file.")
        return []

    records = []

    try:
        with open(filename, 'r') as file:
            first_char = file.read(1)
            file.seek(0)

            # Normal JSON array format
            if first_char == "[":
                records = json.load(file)

            # JSON Lines format
            else:
                for line in file:
                    line = line.strip()

                    if line:
                        records.append(json.loads(line))

    except Exception as e:
        print(f"Error reading JSON file: {e}")
        return []

    return records


# Import JSON data
# Imports repository data from Sample_Repos.json into SQLite.
def import_json_data():
    records = read_json_data(JSON_FILE)

    if not records:
        print("No records found to import.")
        return

    conn = get_connection()
    cursor = conn.cursor()

    inserted_count = 0
    skipped_count = 0

    for item in records:
        try:
            repo_name = item.get("repo_name")
            watch_count = item.get("watch_count")

            if not repo_name or watch_count is None:
                skipped_count += 1
                continue

            watch_count = int(watch_count)

            cursor.execute('''
                              INSERT OR IGNORE INTO repositories (repo_name, watch_count)
                              VALUES (?, ?)
                           ''', (repo_name, watch_count,))


            if cursor.rowcount > 0:
                inserted_count += 1
            else:
                skipped_count += 1

        except Exception:
            skipped_count += 1

    conn.commit()
    conn.close()


    print("JSON Data imported successfully!")
    print(f"Repositories inserted: {inserted_count}")
    print(f"Records skipped or already existed: {skipped_count}")


# Create repo operation
# Allows the user to create new repositories
def create_repository():
    conn = get_connection()
    cursor = conn.cursor()

    try:
        repo_name = input("Enter repository name following this format ('FreeCodeCamp/FreeCodeCamp'): ")
        watch_count = input("Enter watch count: ")

        cursor.execute('''
                          INSERT INTO repositories (repo_name, watch_count)
                          VALUES (?, ?)
                       ''', (repo_name, watch_count,))

        conn.commit()
        print("Repository added successfully!")

    except ValueError:
        print("Error: Watch count must be a whole number.")
    except sqlite3.IntegrityError:
        print("Error: That repository already exists.")
    finally:
        conn.close()


# Read repositories
# Allows the user to read repository by name
def read_repository():
    keyword = input("Enter repository name to read/search: ")
    
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute('''
                      SELECT repo_name, watch_count
                      FROM repositories
                      WHERE repo_name LIKE ?
                      ORDER BY watch_count DESC
                      LIMIT 25
                   ''', (f"%{keyword}%",))   

    rows = cursor.fetchall()
    conn.close()

    if not rows:
        print("No repositories found.")
        return

    print("\nRepositories found:")
    print("-" * 50)
    for row in rows:
        print(f"Repository: {row[0]} | Watch Count: {row[1]}")



# Update repositories
# Allows the user to update a repository's watch count
def update_repository():
    read_repository()

    conn = get.connection()
    cursor = conn.cursor()

    try:
        repo_name = input("\nEnter repository name to update: ")
        new_watch_count = int(input("Enter new watch count: "))

        cursor.execute('''
                          UPDATE repositories
                          SET watch_count = ?
                          WHERE repo_name = ?
                       ''', (new_watch_count, repo_name,))

        conn.commit()

        if cursor.rowcount > 0:
            print("Repository updated successfully.")
        else:
            print("Repository name not found.")

    except ValueError:
        print("Error: Watch count must be a whole number.")
    finally:
        conn.close()


# Delete repositories
# Allows the user to delete repositories
def delete_repository():
    read_repository()
    
    conn = get_connection()
    cursor = conn.cursor()

    repo_name = input("\nEnter Repository name to delete: ")

    cursor.execute('''
                      DELETE FROM repositories
                      WHERE repo_name = ?
                   ''', (repo_name,))

    conn.commit()

    if cursor.rowcount > 0:
        print("Repository deleted successfully.")
    else:
        print("Repository name not found.")

    conn.close()


# Search repository
# Allows the user to search repository by name
def search_repository():
    keyword = input("Enter repository keyword to search: ")

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute('''
                      SELECT repo_name, watch_count
                      FROM repositories
                      WHERE repo_name LIKE ?
                      ORDER BY watch_count DESC
                      LIMIT 25
                   ''', (f"%{keyword}%",))

    rows = cursor.fetchall()
    conn.close()

    print(f"\nSearch results for '{keyword}': ")
    print("-" * 70)

    if not rows:
        print("No matching repositories found.")
        return

    for repo_name, watch_count in rows:
        print(f"Repository: {repo_name} | Watch Count: {watch_count}")


# Special Function 1: Most Watched Repositories
# Allows the user to find the highest watch count repositories
def most_watched_repositories():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute('''
                      SELECT repo_name, watch_count
                      FROM repositories
                      ORDER BY watch_count DESC
                      LIMIT 10
                   ''')

    rows = cursor.fetchall()
    conn.close()

    print("\nTop 10 Most Watched Repositories: ")
    print("-" * 70)

    if not rows:
        print("No repository data found.")
        return

    for repo_name, watch_count in rows:
        print(f"{repo_name}: {watch_count} watches")


# Special Function 2: Least Watched Repositories
# Allows the user to find the least watched repositories
def least_watched_repositories():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute('''
                      SELECT repo_name, watch_count
                      FROM repositories
                      ORDER BY watch_count ASC
                      LIMIT 10
                   ''')

    rows = cursor.fetchall()
    conn.close()

    print("\nBottom 10 Least Watched Repositories: ")
    print("-" * 70)

    if not rows:
        print("No repository data found.")
        return

    for repo_name, watch_count in rows:
        print(f"{repo_name}: {watch_count} watches")


# Special Funtion 3: Watch Count Statistics
# Displays total, average, highest, and lowest watch counts
def watch_count_statistics():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute('''
                      SELECT
                          COUNT(*) AS total_repos,
                          SUM(watch_count) AS total_watches,
                          AVG(watch_count) AS average_watches,
                          Max(watch_count) AS highest_watch_count,
                          Min(watch_count) AS lowest_watch_count
                      FROM repositories
                   ''')

    result = cursor.fetchone()
    conn.close()

    total_repos = result[0]
    total_watches = result[1]
    average_watches = result[2]
    highest_watch_count = result[3]
    lowest_watch_count = result[4]

    print("\nWatch Count Statistics:")
    print("-" * 70)

    if total_repos == 0:
        print("No repository data found.")
        return

    print(f"Total repositories: {total_repos}")
    print(f"Total watches: {total_watches}")
    print(f"Average watches: {average_watches:.2f}")
    print(f"Highest watch count: {highest_watch_count}")
    print(f"Lowest watch count: {lowest_watch_count}")


# Special Function 4: Repositories above user specified watch count
# Displays repositories greater than an integer variable entered by the user
def repositories_above_watch_count():
    try:
        minimum_watch_count = int(input("Enter minimum watch count: "))
    except ValueError:
        print("Error: Watch count must be a whole number.")
        return


    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute('''
                      SELECT repo_name, watch_count
                      FROM repositories
                      WHERE watch_count >= ?
                      ORDER BY watch_count DESC
                      LIMIT 25
                   ''', (minimum_watch_count,))

    rows = cursor.fetchall()
    conn.close()

    print(f"\nRepositories with at least {minimum_watch_count} watches: ")
    print("-" * 70)

    if not rows:
        print("No repositories found above that watch count.")
        return

    for repo_name, watch_count in rows:
        print(f"{repo_name}: {watch_count} watches")


# Special Function 5: Owner Analysis
# Analyzes repository owners based on repo_name formatting.
def owner_analysis():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute('''
                      SELECT
                          substr(repo_name, 1, instr(repo_name, '/') -1) AS owner_name,
                          COUNT(*) AS repo_total
                          SUM(watch_count) AS total_watches,
                          AVG(watch_count) AS average_watches
                      FROM repositories
                      WHERE repo_name LIKE '%/%'
                      GROUP BY owner_name
                      ORDER BY total_watches DESC
                      LIMIT 10
                   ''')
    rows = cursor.fetchall()
    conn.close()

    print("\nTop 10 owners by total watch count: ")
    print("-" * 70)

    if not rows:
        print("No owner data found.")
        return

    for owner_name, repo_total, total_watches, average_watches in rows:
        print(
            f"Owner: {owner_name} | "
            f"Repos: {repo_total} | "
            f"Total Watches: {total_watches} | "
            f"Average Watches: {average_watches:.2f}"
            )


# Database Statistics
# Displays total number of repository records
def database_statistics():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute('''
                      SELECT COUNT(*)
                      FROM repositories
                   ''')
    total_repos = cursor.fetchone()[0]

    conn.close()

    print("\nDatabase statistics:")
    print("-" * 70)
    print(f"Total repository records: {total_repos}")


# Main Menu
# Displays the main menu and handles user choices
def main_menu():
    while True:
        print("\nSQLite Sample Repositories Application")
        print("-" * 70)
        print("1. Create database table")
        print("2. Import JSON data")
        print("3. Create repository")
        print("4. Read repository")
        print("5. Update repository watch count")
        print("6. Delete repository")
        print("7. Search repositories")
        print("8. Top 10 Most Watched repositories")
        print("9. Bottom 10 Least Watched repositories")
        print("10. Watch Count statistics")
        print("11. Repositories above a watch count")
        print("12. Owner analysis")
        print("13. Database statistics")
        print("14. Exit")

        choice = input("Enter your choice:")

        if choice == "1":
            create_tables()
        elif choice == "2":
            import_json_data()
        elif choice == "3":
            create_repository()
        elif choice == "4":
            read_repository()
        elif choice == "5":
            update_repository()
        elif choice == "6":
            delete_repository()
        elif choice == "7":
            search_repository()
        elif choice == "8":
            most_watched_repositories()
        elif choice == "9":
            least_watched_repositories()
        elif choice == "10":
            watch_count_statistics()
        elif choice == "11":
            repositories_above_watch_count()
        elif choice == "12":
            owner_analysis()
        elif choice == "13":
            database_statistics()
        elif choice == "14":
            print("Exiting program.")
            break
        else:
            print("Invalid choice. Please enter a number from 1 to 14.")


# Run program
if __name__ == "__main__":
    main_menu()
