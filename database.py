import sqlite3

DB_NAME = "gramrakshak.db"

def connect():
    return sqlite3.connect(DB_NAME)


def create_tables():

    conn = connect()

    cur = conn.cursor()

    # Contact Messages

    cur.execute("""

    CREATE TABLE IF NOT EXISTS contact_messages(

        id INTEGER PRIMARY KEY AUTOINCREMENT,

        name TEXT,

        email TEXT,

        message TEXT,

        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP

    )

    """)

    # Crop History

    cur.execute("""

    CREATE TABLE IF NOT EXISTS crop_history(

        id INTEGER PRIMARY KEY AUTOINCREMENT,

        disease TEXT,

        confidence TEXT,

        severity TEXT,

        advice TEXT,

        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP

    )

    """)

    # Water History

    cur.execute("""

    CREATE TABLE IF NOT EXISTS water_history(

        id INTEGER PRIMARY KEY AUTOINCREMENT,

        ph REAL,

        tds REAL,

        turbidity REAL,

        chlorine REAL,

        status TEXT,

        score INTEGER,

        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP

    )

    """)

    # Health History

    cur.execute("""

    CREATE TABLE IF NOT EXISTS health_history(

        id INTEGER PRIMARY KEY AUTOINCREMENT,

        prediction TEXT,

        advice TEXT,

        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP

    )

    """)

    # Disaster History

    cur.execute("""

    CREATE TABLE IF NOT EXISTS disaster_history(

        id INTEGER PRIMARY KEY AUTOINCREMENT,

        city TEXT,

        temperature TEXT,

        humidity TEXT,

        wind TEXT,

        risk TEXT,

        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP

    )

    """)

    conn.commit()

    conn.close()