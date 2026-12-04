import mysql.connector

try:
    con = mysql.connector.connect(
        host="localhost",
        user="root",
        password="jojo1989",
        database="institution_db1"
    )

    cursor = con.cursor()

    cursor.execute(
        "SELECT * FROM users WHERE username = %s",
        ("admin",)
    )

    existing_user = cursor.fetchone()

    if existing_user:
        print("Admin user already exists!")
    else:
        cursor.execute("""
            INSERT INTO users (username, password)
            VALUES (%s, %s)
        """, ("admin", "admin123"))

        con.commit()
        print("Admin created successfully!")

    cursor.close()
    con.close()

except mysql.connector.Error as e:
    print("Error:", e)