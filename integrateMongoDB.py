"""
Author: Will Hughes
Date: 4/19/2026
Assignment: MongoDB Integration
This program demonstrates how to integrate MongoDB into a Python application. It connects to a MongoDB database, 
performs basic CRUD operations, and retrieves data from the database. The program uses the PyMongo library to interact with MongoDB.
"""

import json
import pymongo
from collections import Counter


# ---------------------------------
# CONFIG SECTION
# ---------------------------------
DB_NAME = "GitHubArchiveDB"
COLLECTION_NAME = "events"
DATA_FILE = "github_events.json"  # Path to your JSON data file


# ---------------------------------
# CONNECT TO MONGODB
# ---------------------------------
def connect_db():
    client = pymongo.MongoClient("mongodb://localhost:27017/")
    db = client[DB_NAME]
    return db[COLLECTION_NAME]


# ---------------------------------
# LOAD DATA FROM JSON FILE
# ---------------------------------
def load_data(collection):
    print("\nLoading data from file...")

    inserted = 0
    skipped = 0

    try:
        with open(DATA_FILE, "r", encoding="utf-8") as file:
            for line in file:
                try:
                    doc = json.loads(line.strip())

                    event_id = doc.get("id")
                    if not event_id:
                        skipped += 1
                        continue

                    if collection.find_one({"id": event_id}):
                        skipped += 1
                        continue

                    collection.insert_one(doc)
                    inserted += 1

                except:
                    skipped += 1

        print(f"Inserted: {inserted}")
        print(f"Skipped: {skipped}\n")

    except FileNotFoundError:
        print("ERROR: Data file not found.\n")


# -----------------------------
# CREATE
# -----------------------------
def create_doc(collection):
    print("\nCreate Document")

    doc = {
        "id": input("Event ID: "),
        "type": input("Type: "),
        "repo": {"name": input("Repo Name: ")},
        "actor": {"login": input("Actor Login: ")},
        "created_at": input("Created At: "),
        "payload": {}
    }

    if collection.find_one({"id": doc["id"]}):
        print("Document already exists.\n")
        return

    collection.insert_one(doc)
    print("Document created.\n")


# -----------------------------
# READ ONE
# -----------------------------
def read_one(collection):
    event_id = input("\nEnter event ID: ")

    doc = collection.find_one({"id": event_id}, {"_id": 0})

    if doc:
        print(json.dumps(doc, indent=4))
    else:
        print("Not found.")
    print()


# -----------------------------
# READ MANY
# -----------------------------
def read_many(collection):
    print("\n1. By Type")
    print("2. By Actor")
    print("3. By Repo Keyword")

    choice = input("Choice: ")

    if choice == "1":
        value = input("Type: ")
        query = {"type": value}

    elif choice == "2":
        value = input("Actor: ")
        query = {"actor.login": value}

    elif choice == "3":
        value = input("Keyword: ")
        query = {"repo.name": {"$regex": value, "$options": "i"}}

    else:
        print("Invalid.\n")
        return

    results = collection.find(query, {"_id": 0}).limit(5)

    for doc in results:
        print(json.dumps(doc, indent=4))
        print("-" * 40)

    print()


# -----------------------------
# UPDATE
# -----------------------------
def update_doc(collection):
    event_id = input("\nEnter event ID: ")

    if not collection.find_one({"id": event_id}):
        print("Not found.\n")
        return

    new_type = input("New Type: ")

    result = collection.update_one(
        {"id": event_id},
        {"$set": {"type": new_type}}
    )

    print(f"Updated: {result.modified_count}\n")


# -----------------------------
# DELETE ONE
# -----------------------------
def delete_one(collection):
    event_id = input("\nEnter event ID to delete: ")

    before = collection.count_documents({})
    result = collection.delete_one({"id": event_id})
    after = collection.count_documents({})

    print(f"Before: {before}")
    print(f"Deleted: {result.deleted_count}")
    print(f"After: {after}\n")


# -----------------------------
# FEATURE 1: LONGEST / SHORTEST REPO
# -----------------------------
def repo_lengths(collection):
    print("\nRepo Name Lengths")

    docs = list(collection.find({"repo.name": {"$exists": True}}, {"repo.name": 1}))

    if not docs:
        print("No data.\n")
        return

    names = [d["repo"]["name"] for d in docs if "repo" in d]

    shortest = min(names, key=len)
    longest = max(names, key=len)

    print("Shortest:", shortest)
    print("Longest:", longest)
    print()


# -----------------------------
# FEATURE 2: EVENT DISTRIBUTION
# -----------------------------
def event_distribution(collection):
    print("\nEvent Distribution")

    pipeline = [
        {"$group": {"_id": "$type", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}},
        {"$limit": 5}
    ]

    for item in collection.aggregate(pipeline):
        print(item["_id"], ":", item["count"])

    print()


# -----------------------------
# FEATURE 3: COMMON WORDS
# -----------------------------
def common_words(collection):
    print("\nCommon Words in Commit Messages")

    words = []

    cursor = collection.find(
        {"payload.commits.message": {"$exists": True}},
        {"payload.commits.message": 1}
    )

    for doc in cursor:
        commits = doc.get("payload", {}).get("commits", [])
        for commit in commits:
            msg = commit.get("message", "").lower()
            parts = msg.split()

            for word in parts:
                if len(word) > 3:
                    words.append(word)

    if not words:
        print("No data.\n")
        return

    counts = Counter(words).most_common(5)

    for word, count in counts:
        print(word, ":", count)

    print()


# -----------------------------
# MENU
# -----------------------------
def menu(collection):
    while True:
        print("1. Load Data")
        print("2. Create")
        print("3. Read One")
        print("4. Read Many")
        print("5. Update")
        print("6. Delete One")
        print("7. Repo Lengths")
        print("8. Event Distribution")
        print("9. Common Words")
        print("10. Exit")

        choice = input("Choice: ")

        if choice == "1":
            load_data(collection)
        elif choice == "2":
            create_doc(collection)
        elif choice == "3":
            read_one(collection)
        elif choice == "4":
            read_many(collection)
        elif choice == "5":
            update_doc(collection)
        elif choice == "6":
            delete_one(collection)
        elif choice == "7":
            repo_lengths(collection)
        elif choice == "8":
            event_distribution(collection)
        elif choice == "9":
            common_words(collection)
        elif choice == "10":
            break
        else:
            print("Invalid.\n")


# -----------------------------
# MAIN
# -----------------------------
if __name__ == "__main__":
    col = connect_db()
    menu(col)
