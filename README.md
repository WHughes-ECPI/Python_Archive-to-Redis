# SDC435Lab
Group Lab Project Repo
<<<<<<< HEAD
Group Members
- Cody Ackerman
- Nicholas Higuera
- Will Hughes
- Sutan Tadese

## Overview

This project is a Python application that reads JSON-formatted data from the GitHub Archive dataset and stores it in a Redis database. The program allows users to perform CRUD (Create, Read, Update, Delete) operations on commit data and includes additional features for analyzing repository activity.

The goal of this project is to demonstrate understanding of Redis, Python programming, and working with real-world data.

# GitHub Archive Redis CRUD Application

## Overview
This Python application reads JSON-formatted data from a local GitHub Archive dataset folder, stores it in Redis, and allows the user to perform CRUD operations on the data.

## Folder Structure
GitHub
└── SDC435Lab
    ├── secureRedisApp.py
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

## Features
- Import JSON data from the local dataset folder
- Create records manually
- Read stored records
- Update stored records
- Delete stored records
- Delete all application data
- Count records by category
- Show top language entries
- Plot category counts

## Requirements
- Python 3
- Redis
- redis-py
- matplotlib

## Install Dependencies
```bash
pip install redis matplotlib

## Requirements
- Python 3 installed
- Redis server running locally (127.0.0.1:6379)

Start Redis server:
redis-server

## How to Run

Run the program with your dataset:
python3 github_archive_redis_crud.py Commits(1).json

## How It Works
- The program reads JSON data line by line
- Each commit is stored in Redis using a key like:
  commit:<commit_id>
- A menu lets the user perform CRUD operations and run queries

## Documentation
The README file explains how to install and run the program in a clear, easy-to-follow way. It covers things like installing the required libraries, starting Redis, and running the script with the dataset.

The code also has comments throughout to explain what each part does, so it’s easier to understand how the program works and how the data is handled.

# Challenges & Learning
One challenge was understanding how Redis stores data using key-value pairs instead of tables. Another challenge was working with JSON data and making sure it was stored and retrieved correctly.

## Future Improvements
- Add charts or visualizations
- Create a web interface
- Improve error handling
- Optimize performance for larger datasets

## Summary
This project demonstrates how to use Redis with Python to store and manage real-world data. It also shows how CRUD operations and basic data analysis can be combined into one application.

<<<<<<< Updated upstream
=======
=======
>>>>>>> parent of ae3e40b (Add group members to README)
>>>>>>> Stashed changes

```
# WEEK #2
 - MongoDB GitHub Commit CRUD Application
Overview

This project is a Python application that integrates with MongoDB to perform CRUD (Create, Read, Update, Delete) operations on GitHub commit data. The data was imported from the Commits.json file within the GitHubArchive dataset and stored in a MongoDB collection.

The application allows users to interact with the database through a menu-driven interface and includes analysis features to demonstrate understanding of MongoDB queries and Python data processing.

Using the Commits.json from the GitHubArchive_Dataset imported to a MongoDB called GitHubArchive_Dataset in a collection called events.


# WEEK #3
 - Cassandra CRUD GitHubArchive Application
Overview:
This project is a Python application that connectos to a locally hosted Apache Cassandra database. The application imports repository watch-count data from the `Sample-Repo` JSON file located inside the local `GitHubArchive-Dataset` folder.

The program allows users to perform basic CRUD operations on repository data, including creating, reading, updating, and deleting repository records. It also includes analysis features that demonstrate how Cassandra can store and retrieve repository watch-count information.

The program is named cassandraCRUD.py.

The GitHubArchive-Dataset must be located in the same folder as the program.

The program will import the Sample-Repo.json file into the Cassandra database.

This data is formatted as repo-name and watch counts. 

---
# WEEK #4
- Neo4j GitHub Archive Repository Graph Project
 Overview

This project is a Python application that connects to a local Neo4j graph database and imports a JSON file from the GitHubArchive-Dataset.

The program uses a simple text based menu system to allow the user to perform CRUD operations on teh data within the database.

The program also has preset features to show top watched repositories, count repositories by owner, show repositories by popularity, and find repositories with matching watch counts.

The program uses:

GitHubArchive-Dataset/Sample_Repos.json

The GitHubArchive-Dataset folder must be housed in the same folder as the repoGraph.py file.

---
# WEEK #5
- SQLite Sample Repositories Final Project
Overview:

This Python program integrates with SQLite to store and retrieve repository data from a JSON formatted file.

The dataset contains repository names and watch count. Each repository name is formatted as 'Owner/Repository' such as: FreeCodeCamp/FreeCodeCamp

The program uses:

GitHubArchive-Dataset/Sample_Repos.json
