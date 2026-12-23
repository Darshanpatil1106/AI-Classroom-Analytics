import mysql.connector

def create_connection():
    try:
        connection = mysql.connector.connect(
            host="localhost",
            user="root",
            password="#DARSHAN1106",
            database="JobTracker"
        )

        return connection

    except mysql.connector.Error as error:
        print("Database connection error:", error)
        return None