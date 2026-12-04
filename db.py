import mysql.connector

def get_db_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="jojo1989",
        database="institution_db1",
        port=3306
    )