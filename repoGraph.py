# Author: Will Hughes
# Date: 5/3/2026
# Assignment: Neo4j GitHub Archive Repository Graph Project
# Objective: This program imports JSON repository data from the GitHub Archive
# dataset and stores it in a Neo4j graph database. It creates Owner,
# Repository, and PopularityBand nodes, creates relationships between them,
# and allows the user to perform CRUD operations through a menu.

import json
import os
from neo4j import GraphDatabase


# Connection information for local Neo4j database
URI = "neo4j://localhost:7687"
AUTH = ("neo4j", "password1")


# File path for the local JSON file
# The GitHubArchive-Dataset folder should be in the same folder as this Python file.
DATA_FILE = os.path.join("GitHubArchive-Dataset", "Sample_Repos.json")


# Connect to the local Neo4j database
print("Connecting to local Neo4j database...")
driver = GraphDatabase.driver(URI, auth=AUTH)
session = driver.session()


# Lists to hold node and relationship data before importing into Neo4j
ownerList = []
repositoryList = []
popularityBandList = []

# Relationship lists
ownerRepositoryList = []       # Owner to Repository relationship list
repositoryBandList = []        # Repository to PopularityBand relationship list
similarWatchList = []          # Repository to Repository similar watch count relationship list


# This function places each repository into a popularity group based on watch count.
def getPopularityBand(watchCount):
    if watchCount >= 10000:
        return "Very Popular"
    elif watchCount >= 5000:
        return "Popular"
    elif watchCount >= 2000:
        return "Moderate"
    else:
        return "Low"


# This function safely changes a value into an integer.
def toInt(value):
    try:
        return int(value)
    except ValueError:
        return 0


# Import data from JSON file
print("Importing data from file...")

if not os.path.exists(DATA_FILE):
    print("ERROR: Could not find the data file.")
    print("Make sure GitHubArchive-Dataset/Sample_Repos.json is in the same folder as this program.")
    session.close()
    driver.close()
    exit()

# Read the JSON file line by line.
# The Sample_Repos.json file stores each repository as a JSON object on its own line.
recordCount = 0
MAX_RECORDS = 500 #Limiter to allow program to run without long load times

with open(DATA_FILE, "r", encoding="utf-8") as file:
    for line in file:
        line = line.strip()

        # Skip blank lines
        if line == "":
            continue

        dataSet = json.loads(line)

        repoName = dataSet["repo_name"]
        watchCount = toInt(dataSet["watch_count"])

        # Split owner and repository name from the GitHub repo_name field.
        # Example: facebook/react becomes owner = facebook and repository = react.
        if "/" in repoName:
            ownerName = repoName.split("/")[0]
            shortRepoName = repoName.split("/")[1]
        else:
            ownerName = "Unknown"
            shortRepoName = repoName

        bandName = getPopularityBand(watchCount)

        # Add data to node lists
        ownerList.append(ownerName)
        repositoryList.append([repoName, shortRepoName, watchCount])
        popularityBandList.append(bandName)

        # Add data to relationship lists
        ownerRepositoryList.append([ownerName, repoName])
        repositoryBandList.append([repoName, bandName])

        recordCount += 1

        # Show prograss so the program does not look frozen
        if recordCount % 100 == 0:
            print(str(recordCount) + " records imported...")

        # Stop after 500 records so Neo4j does not slow down
        if recordCount >= MAX_RECORDS:
            break

    print("Finished importing " + str(recordCount) + " records.")


# Remove duplicate owners and popularity bands
ownerList = [*set(ownerList)]
popularityBandList = [*set(popularityBandList)]

# Remove duplicate repositories by full repository name
uniqueRepositoryList = []
repoNames = []

for repo in repositoryList:
    if repo[0] not in repoNames:
        repoNames.append(repo[0])
        uniqueRepositoryList.append(repo)

repositoryList = uniqueRepositoryList


# Create uniqueness constraints so MERGE works cleanly
print("Creating constraints...")
session.run("CREATE CONSTRAINT owner_name IF NOT EXISTS FOR (owner:Owner) REQUIRE owner.name IS UNIQUE")
session.run("CREATE CONSTRAINT repo_full_name IF NOT EXISTS FOR (repo:Repository) REQUIRE repo.full_name IS UNIQUE")
session.run("CREATE CONSTRAINT band_name IF NOT EXISTS FOR (band:PopularityBand) REQUIRE band.name IS UNIQUE")


# Create a node for each owner
print("Creating Owner nodes...")
for owner in ownerList:
    query = """MERGE (node:Owner {name:$name})"""
    session.run(query, name=owner)


# Create a node for each repository
print("Creating Repository nodes...")
for repo in repositoryList:
    query = """
               MERGE (node:Repository {full_name:$fullName})
               SET node.name = $name,
                   node.watch_count = $watchCount
            """
    session.run(query, fullName=repo[0], name=repo[1], watchCount=repo[2])


# Create a node for each popularity band
print("Creating PopularityBand nodes...")
for band in popularityBandList:
    query = """MERGE (node:PopularityBand {name:$name})"""
    session.run(query, name=band)


# Connect each owner node to the repositories it owns
print("Connecting Owners to Repositories...")
for item in ownerRepositoryList:
    query = """
               MATCH (owner:Owner {name:$ownerName})
               MATCH (repo:Repository {full_name:$repoName})
               MERGE (owner)-[:OWNS]->(repo)
            """
    session.run(query, ownerName=item[0], repoName=item[1])


# Connect each repository node to its popularity band
print("Connecting Repositories to Popularity Bands...")
for item in repositoryBandList:
    query = """
               MATCH (repo:Repository {full_name:$repoName})
               MATCH (band:PopularityBand {name:$bandName})
               MERGE (repo)-[:HAS_POPULARITY_LEVEL]->(band)
            """
    session.run(query, repoName=item[0], bandName=item[1])


# Feature relationship:
# Connect repositories that have similar watch counts.
# This demonstrates graph relationships between repositories based on similar popularity.
print("Creating SIMILAR_WATCH_COUNT relationships...")

query = """
           MATCH (repo1:Repository)
           MATCH (repo2:Repository)
           WHERE repo1.full_name < repo2.full_name
           AND abs(repo1.watch_count - repo2.watch_count) <= 50
           MERGE (repo1)-[:SIMILAR_WATCH_COUNT]->(repo2)
        """
session.run(query)


# Main menu loop
while True:
    print("\nType in a number to execute the menu option:")
    print("1. Create a new repository")
    print("2. Search for a repository")
    print("3. Update repository watch count")
    print("4. Delete a repository")
    print("5. Show top watched repositories")
    print("6. Count repositories per owner")
    print("7. Show repositories by popularity band")
    print("8. Find repositories with similar watch counts")
    print("9. Delete all relationships")
    print("10. Delete all nodes")
    print("11. Exit the program")

    menuChoice = input("\nEnter menu option: ")

    # CREATE operation
    if menuChoice == "1":
        print("\nCreate a new repository node.")

        ownerName = input("Enter owner name: ")
        repoShortName = input("Enter repository name: ")
        watchCount = toInt(input("Enter watch count: "))

        fullRepoName = ownerName + "/" + repoShortName
        bandName = getPopularityBand(watchCount)

        query = """
                   MERGE (owner:Owner {name:$ownerName})
                   MERGE (repo:Repository {full_name:$fullRepoName})
                   SET repo.name = $repoShortName,
                       repo.watch_count = $watchCount
                   MERGE (band:PopularityBand {name:$bandName})
                   MERGE (owner)-[:OWNS]->(repo)
                   MERGE (repo)-[:HAS_POPULARITY_LEVEL]->(band)
                """
        session.run(
            query,
            ownerName=ownerName,
            fullRepoName=fullRepoName,
            repoShortName=repoShortName,
            watchCount=watchCount,
            bandName=bandName
        )

        print(fullRepoName + " repository created.")

    # READ operation
    elif menuChoice == "2":
        print("\nSome available repositories:")

        query = """
                   MATCH (repo:Repository)
                   RETURN repo.full_name AS repoName
                   ORDER BY repo.full_name
                   LIMIT 25
                """

        result = session.run(query)
        repos = result.value()

        for repo in repos:
            print("- " + repo)

        print("\nSearch for a repository.")

        repoName = input("Enter full repository name, such as facebook/react: ")

        query = """
                   MATCH (owner:Owner)-[:OWNS]->(repo:Repository {full_name:$repoName})
                   OPTIONAL MATCH (repo)-[:HAS_POPULARITY_LEVEL]->(band:PopularityBand)
                   RETURN owner.name AS owner,
                          repo.full_name AS full_name,
                          repo.name AS name,
                          repo.watch_count AS watch_count,
                          band.name AS popularity
                """

        result = session.run(query, repoName=repoName)
        record = result.single()

        if record:
            print("\nRepository Found:")
            print("Owner: " + str(record["owner"]))
            print("Repository: " + str(record["full_name"]))
            print("Name: " + str(record["name"]))
            print("Watch Count: " + str(record["watch_count"]))
            print("Popularity Band: " + str(record["popularity"]))
        else:
            print("Repository was not found.")

    # UPDATE operation
    elif menuChoice == "3":
        print("\nSome available repositories:")

        query = """
                   MATCH (repo:Repository)
                   RETURN repo.full_name AS repoName
                   ORDER BY repo.full_name
                   LIMIT 25
                """

        result = session.run(query)
        repos = result.value()

        for repo in repos:
            print("- " + repo)

        print("\nUpdate repository watch count.")

        repoName = input("Enter full repository name to update: ")
        newWatchCount = toInt(input("Enter new watch count: "))
        newBandName = getPopularityBand(newWatchCount)

        query = """
                   MATCH (repo:Repository {full_name:$repoName})
                   OPTIONAL MATCH (repo)-[oldRel:HAS_POPULARITY_LEVEL]->(:PopularityBand)
                   DELETE oldRel
                   WITH repo
                   SET repo.watch_count = $newWatchCount
                   MERGE (band:PopularityBand {name:$newBandName})
                   MERGE (repo)-[:HAS_POPULARITY_LEVEL]->(band)
                   RETURN repo.full_name AS updatedRepo
                """

        result = session.run(
            query,
            repoName=repoName,
            newWatchCount=newWatchCount,
            newBandName=newBandName
        )

        record = result.single()

        if record:
            print(repoName + " was updated.")
        else:
            print("Repository was not found.")

    # DELETE operation
    elif menuChoice == "4":
        print("\nSome available repositories:")

        query = """
                   MATCH (repo:Repository)
                   RETURN repo.full_name AS repoName
                   ORDER BY repo.full_name
                   LIMIT 25
                """

        result = session.run(query)
        repos = result.value()

        for repo in repos:
            print("- " + repo)

        print("\nDelete a repository.")

        repoName = input("Enter full repository name to delete: ")

        query = """
                   MATCH (repo:Repository {full_name:$repoName})
                   DETACH DELETE repo
                """
        session.run(query, repoName=repoName)

        print(repoName + " repository removed if it existed.")

    # Feature 1: Show top watched repositories
    elif menuChoice == "5":
        print("\nTop watched repositories:")

        query = """
                   MATCH (repo:Repository)
                   RETURN repo.full_name AS repoName,
                          repo.watch_count AS watchCount
                   ORDER BY repo.watch_count DESC
                   LIMIT 10
                """

        result = session.run(query)

        for record in result:
            print(str(record["repoName"]) + " - " + str(record["watchCount"]) + " watchers")

    # Feature 2: Count repositories per owner
    elif menuChoice == "6":
        print("\nAvailable owners:")

        query = """
                   MATCH (owner:Owner)
                   RETURN owner.name AS ownerName
                   ORDER BY owner.name
                   LIMIT 25
                """

        result = session.run(query)
        owners = result.value()

        for owner in owners:
            print("- " + owner)

        ownerName = input("\nEnter owner name: ")

        query = """
                   MATCH (owner:Owner {name:$ownerName})-[:OWNS]->(repo:Repository)
                   RETURN count(repo) AS repoCount
                """

        result = session.run(query, ownerName=ownerName)
        count = result.single()["repoCount"]

        print(ownerName + " owns " + str(count) + " repositories in the database.")

    # Feature 3: Show repositories by popularity band
    elif menuChoice == "7":
        print("\nAvailable popularity bands:")

        query = """
                   MATCH (band:PopularityBand)
                   RETURN band.name AS bandName
                   ORDER BY band.name
                """

        result = session.run(query)
        bands = result.value()

        for band in bands:
            print("- " + band)

        bandName = input("\nEnter popularity band: ")

        query = """
                   MATCH (repo:Repository)-[:HAS_POPULARITY_LEVEL]->(band:PopularityBand {name:$bandName})
                   RETURN repo.full_name AS repoName,
                          repo.watch_count AS watchCount
                   ORDER BY repo.watch_count DESC
                   LIMIT 20
                """

        result = session.run(query, bandName=bandName)

        print("\nRepositories in " + bandName + " band:")
        for record in result:
            print(str(record["repoName"]) + " - " + str(record["watchCount"]) + " watchers")

    # Feature 4: Find repositories with similar watch counts
    elif menuChoice == "8":
        print("\nFind repositories with similar watch counts.")

        repoName = input("Enter full repository name: ")

        query = """
                   MATCH (repo:Repository {full_name:$repoName})-[:SIMILAR_WATCH_COUNT]-(similar:Repository)
                   RETURN similar.full_name AS repoName,
                          similar.watch_count AS watchCount
                   ORDER BY similar.watch_count DESC
                   LIMIT 15
                """

        result = session.run(query, repoName=repoName)
        records = list(result)

        if len(records) > 0:
            print("\nRepositories with similar watch counts:")
            for record in records:
                print(str(record["repoName"]) + " - " + str(record["watchCount"]) + " watchers")
        else:
            print("No similar repositories found for this repository.")

    # Delete all relationships
    elif menuChoice == "9":
        query = """
                   MATCH ()-[r]-()
                   DELETE r
                """
        session.run(query)
        print("All relationships removed.")

    # Delete all nodes
    elif menuChoice == "10":
        query = """
                   MATCH (node)
                   DETACH DELETE node
                """
        session.run(query)
        print("All nodes removed.")

    # Exit the program
    elif menuChoice == "11":
        print("Exiting program.")
        break

    # Invalid menu option
    else:
        print("Invalid menu option. Please try again.")


# Close the session and driver
session.close()
driver.close()
