# SDC435Lab
Group Lab Project Repo
Group Members
- Cody Ackerman
- Nicholas Higuera
- Will Hughes
- Sutan Tadese

## Overview

This project is a Python application that reads JSON-formatted data from the GitHub Archive dataset and stores it in a Redis database. The program allows users to perform CRUD (Create, Read, Update, Delete) operations on commit data and includes additional features for analyzing repository activity.

The goal of this project is to demonstrate understanding of Redis, Python programming, and working with real-world data.

## Features

### CRUD Operations
- Create new commit records
- Read commit data by ID
- Update commit messages
- Delete commit records

## Technologies Used
- Python 3
- Redis
- JSON

## Dependencies
Install required library:
pip install redis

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

