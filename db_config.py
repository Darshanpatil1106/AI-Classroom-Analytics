
import mysql.connector

def get_connection():
    try:
        conn = mysql.connector.connect(
            host="localhost",
            user="root",
            password="#DARSHAN1106",
            database="classroom_ai"
        )
        return conn

    except mysql.connector.Error as err:
        print(f"Database Error: {err}")
        return None


if __name__ == "__main__":
    conn = get_connection()

    if conn:
        print("Database Connection Successful!")
        conn.close()
