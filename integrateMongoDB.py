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


# -----------------------------
# CONFIG SECTION
# -----------------------------
DB_NAME = "GitHubArchive_Dataset"
COLLECTION_NAME = "events"   # change if your collection has a different name


# -----------------------------
# CONNECT TO MONGODB
# -----------------------------
def connect_db():
    client = pymongo.MongoClient("mongodb://localhost:27017/")
    db = client[DB_NAME]
    return db[COLLECTION_NAME]


# -----------------------------
# CREATE DOCUMENT
# -----------------------------
def create_doc(collection):
    print("\nCreate Document")

    commit_id = input("Enter commit hash: ")
    repo_name = input("Enter repository name: ")
    subject = input("Enter subject: ")
    message = input("Enter message: ")
    author_name = input("Enter author name: ")
    committer_name = input("Enter committer name: ")

    if collection.find_one({"commit": commit_id}):
        print("Document already exists.\n")
        return

    doc = {
        "commit": commit_id,
        "repo_name": repo_name,
        "subject": subject,
        "message": message,
        "author": {
            "name": author_name
        },
        "committer": {
            "name": committer_name
        },
        "difference": [],
        "parent": [],
        "tree": ""
    }

    collection.insert_one(doc)
    print("Document created successfully.\n")


# -----------------------------
# READ ONE DOCUMENT
# -----------------------------
def read_one(collection):
    print("\nRead One Document")
    commit_id = input("Enter commit hash to search: ")

    doc = collection.find_one({"commit": commit_id}, {"_id": 0})

    if doc:
        print(json.dumps(doc, indent=4))
    else:
        print("Document not found.")
    print()


# -----------------------------
# READ MULTIPLE DOCUMENTS
# -----------------------------
def read_many(collection):
    print("\nRead Multiple Documents")
    print("1. Search by repository name")
    print("2. Search by subject word")
    print("3. Search by message word")
    print("4. Search by commit hash")

    choice = input("Enter choice: ")

    if choice == "1":
        repo = input("Enter repository name keyword: ")
        query = {"repo_name": {"$regex": repo, "$options": "i"}}

    elif choice == "2":
        subject = input("Enter word in subject: ")
        query = {"subject": {"$regex": subject, "$options": "i"}}

    elif choice == "3":
        msg = input("Enter word in message: ")
        query = {"message": {"$regex": msg, "$options": "i"}}

    elif choice == "4":
        commit_id = input("Enter commit hash keyword: ")
        query = {"commit": {"$regex": commit_id, "$options": "i"}}

    else:
        print("Invalid choice.\n")
        return

    results = collection.find(query, {"_id": 0}).limit(5)

    found = False
    for doc in results:
        print(json.dumps(doc, indent=4))
        print("-" * 60)
        found = True

    if not found:
        print("No matching documents found.")

    print()


# -----------------------------
# UPDATE DOCUMENT
# -----------------------------
def update_doc(collection):
    print("\nUpdate Document")
    commit_id = input("Enter commit hash to update: ")

    if not collection.find_one({"commit": commit_id}):
        print("Document not found.\n")
        return

    print("1. Update subject")
    print("2. Update message")
    print("3. Update repository name")

    choice = input("Enter choice: ")

    if choice == "1":
        new_value = input("Enter new subject: ")
        result = collection.update_one(
            {"commit": commit_id},
            {"$set": {"subject": new_value}}
        )

    elif choice == "2":
        new_value = input("Enter new message: ")
        result = collection.update_one(
            {"commit": commit_id},
            {"$set": {"message": new_value}}
        )

    elif choice == "3":
        new_value = input("Enter new repository name: ")
        result = collection.update_one(
            {"commit": commit_id},
            {"$set": {"repo_name": new_value}}
        )

    else:
        print("Invalid choice.\n")
        return

    print(f"Matched documents: {result.matched_count}")
    print(f"Modified documents: {result.modified_count}\n")


# -----------------------------
# DELETE ONE DOCUMENT
# -----------------------------
def delete_one(collection):
    print("\nDelete One Document")
    commit_id = input("Enter commit hash to delete: ")

    before = collection.count_documents({})
    result = collection.delete_one({"commit": commit_id})
    after = collection.count_documents({})

    print(f"Before count: {before}")
    print(f"Deleted count: {result.deleted_count}")
    print(f"After count: {after}\n")


# -----------------------------
# FEATURE 1: LONGEST AND SHORTEST REPO NAMES
# -----------------------------
def repo_name_lengths(collection):
    print("\nLongest and Shortest Repository Names")

    docs = collection.find(
        {"repo_name": {"$exists": True}},
        {"repo_name": 1, "_id": 0}
    )

    names = []
    for doc in docs:
        name = doc.get("repo_name")
        if name:
            names.append(name)

    if not names:
        print("No repository names found.\n")
        return

    shortest = min(names, key=len)
    longest = max(names, key=len)

    print("Shortest repository name:", shortest)
    print("Longest repository name:", longest)
    print()


# -----------------------------
# FEATURE 2: TOP REPOSITORIES BY COMMIT COUNT
# -----------------------------
def top_repositories(collection):
    print("\nTop Repositories by Commit Count")

    pipeline = [
        {"$match": {"repo_name": {"$exists": True}}},
        {"$group": {"_id": "$repo_name", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}},
        {"$limit": 10}
    ]

    results = list(collection.aggregate(pipeline))

    if not results:
        print("No repository data found.\n")
        return

    for item in results:
        print(f"{item['_id']}: {item['count']}")
    print()


# -----------------------------
# FEATURE 3: MOST COMMON WORDS IN SUBJECTS
# -----------------------------
def common_subject_words(collection):
    print("\nMost Common Words in Commit Subjects")

    docs = collection.find(
        {"subject": {"$exists": True}},
        {"subject": 1, "_id": 0}
    )

    ignore_words = {
        "the", "and", "for", "with", "from", "this", "that",
        "into", "have", "has", "had", "was", "were", "fix",
        "add", "remove", "make", "use", "update"
    }

    words = []

    for doc in docs:
        subject = doc.get("subject", "").lower()

        for char in [".", ",", ":", ";", "!", "?", "(", ")", "[", "]", "{", "}", "/", "\\", "\"", "'"]:
            subject = subject.replace(char, "")

        parts = subject.split()

        for word in parts:
            if len(word) > 3 and word not in ignore_words:
                words.append(word)

    if not words:
        print("No subject data found.\n")
        return

    counts = Counter(words).most_common(10)

    for word, count in counts:
        print(f"{word}: {count}")
    print()


# -----------------------------
# SHOW TOTAL DOCUMENT COUNT
# -----------------------------
def show_count(collection):
    total = collection.count_documents({})
    print(f"\nTotal documents in collection: {total}\n")


# -----------------------------
# MENU
# -----------------------------
def menu(collection):
    while True:
        print("MongoDB GitHub Commit Menu")
        print("1. Create document")
        print("2. Read one document")
        print("3. Read multiple documents")
        print("4. Update document")
        print("5. Delete one document")
        print("6. Show longest and shortest repository names")
        print("7. Show top repositories by commit count")
        print("8. Show most common words in subjects")
        print("9. Show total document count")
        print("10. Exit")

        choice = input("Enter choice: ")
        print()

        if choice == "1":
            create_doc(collection)
        elif choice == "2":
            read_one(collection)
        elif choice == "3":
            read_many(collection)
        elif choice == "4":
            update_doc(collection)
        elif choice == "5":
            delete_one(collection)
        elif choice == "6":
            repo_name_lengths(collection)
        elif choice == "7":
            top_repositories(collection)
        elif choice == "8":
            common_subject_words(collection)
        elif choice == "9":
            show_count(collection)
        elif choice == "10":
            print("Exiting program.")
            break
        else:
            print("Invalid choice.\n")


# -----------------------------
# MAIN
# -----------------------------
if __name__ == "__main__":
    col = connect_db()
    menu(col)
