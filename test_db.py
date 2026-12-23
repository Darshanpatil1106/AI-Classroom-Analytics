from db_connection import create_connection

conn = create_connection()

if conn:
    print("MySQL Connected Successfully!")
    conn.close()
else:
    print("Connection Failed!")