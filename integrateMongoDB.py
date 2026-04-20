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
    client = MongoClient("mongodb://localhost:27017/")
    db = client[DB_NAME]
    return db[COLLECTION_NAME]


# ---------------------------------
# LOAD DATA FROM JSON FILE
# ---------------------------------