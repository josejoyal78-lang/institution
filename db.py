
import mysql.connector
from mysql.connector import pooling

db_pool = pooling.MySQLConnectionPool(
    pool_name="institution_pool",
    pool_size=5,
    host="localhost",
    user="root",
    password="jojo1989",
    database="institution_db1"
)

def get_db_connection():
    return db_pool.get_connection()
