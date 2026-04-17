# Author: Will Hughes
# Date: 4/16/2026
# Assignment: 2.2 Guided Practice
# Purpose: The program will open a connection to the MongoDb database,
# create a user, enter in confidential user information, then close the client

from pymongo import MongoClient
import os

# Connect to local administrative database
dbLink = "mongodb://localhost:27017/"
client = MongoClient(dbLink)
db = client.admin

# Set new user information
dbName = "SecureInformation"
username = "newAdminUser"
password = "secureDBPassword"

# Give the user read and write privileges
roles = [{"role":"readWrite", "db":dbName}]

# Run the command to create a new user
# db.command("dropUser", username) #Uncomment if user previously create
result = db.command("createUser", username, pwd=password, roles=roles)

# Check if the user was added
if result["ok"] == 1.0:
    print("Successfully added new database user!")
else:
    print("Failed to add new database user.")

# Close the administrative database
client.close()

# Connect to the secured database using the created user
auth = "SCRAM-SHA-256"
client = MongoClient(dbLink, username=username, password=password, authMechanism = auth)

# Create a new collection in the SecureInformation database
db = client[dbName]
ccCollection = db["ClientContacts"]

# Add confidential information to the collection
record = { "_id": "101", "name": os.getlogin(), "SSN": "333-22-4444" }
ccCollection.insert_one(record)

# Display the confidential information
query = {"_id": "101"}
data = ccCollection.find_one(query)
print("Displaying data for Client 101:")
print(data)

# Delete the record to avoid potential future duplicate keys
ccCollection.delete_one(query)

# Close the connection to the SecureInformation database
client.close()
