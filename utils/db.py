# ─────────────────────────────────────────────
# BizPulse — Database Connection
# This file handles ALL connections to MySQL
# Every other file imports from here
# ─────────────────────────────────────────────

import streamlit as st          # Streamlit framework
import pymysql                  # connects Python to MySQL
from pymysql import Error       # handles connection errors

# ── Database Configuration ──────────────────
# st.secrets reads from .streamlit/secrets.toml
# This keeps passwords out of your code
# Same pattern we used in Winner's Circle

DB_CONFIG = {
    "host":     st.secrets["mysql"]["host"],
    "user":     st.secrets["mysql"]["user"],
    "password": st.secrets["mysql"]["password"],
    "database": st.secrets["mysql"]["database"],
    "port":     st.secrets["mysql"]["port"],
}

# ── Connection Function ──────────────────────
# @st.cache_resource means:
# → Streamlit remembers this connection
# → Doesn't reconnect every time page refreshes
# → Saves time and database resources

@st.cache_resource
def get_connection():
    """
    Creates and returns a MySQL database connection.
    Called by every other function that needs the database.
    """
    try:
        # Try to connect using our config above
        conn = pymysql.connect(
            host=DB_CONFIG["host"],
            user=DB_CONFIG["user"],
            password=DB_CONFIG["password"],
            database=DB_CONFIG["database"],
            port=DB_CONFIG["port"],
        )
        return conn                    # return the connection if successful

    except Error as e:
        # If connection fails show error in the app
        st.error(f"Could not connect to database: {e}")
        return None                    # return nothing if failed


# ── Query Function ───────────────────────────
# This runs SELECT queries that READ data
# Returns rows and column names

def query(sql: str, params: tuple = None):
    """
    Runs a SQL SELECT query and returns results.
    
    sql    → the SQL query to run
    params → values to insert safely into query
    
    Example:
    query("SELECT * FROM orders WHERE region = %s", ("West",))
    """
    conn = get_connection()            # get our database connection
    if conn is None:                   # if connection failed stop here
        return [], []
    try:
        if not conn.open:              # if connection dropped reconnect
            conn.ping(reconnect=True)
        cur = conn.cursor()            # create a cursor (like a pointer)
        cur.execute(sql, params)       # run the SQL query
        rows = cur.fetchall()          # get all results
        cols = [d[0] for d in cur.description]  # get column names
        cur.close()                    # close cursor to free memory
        return rows, cols              # return data and column names
    except Error as e:
        st.error(f"Query error: {e}")
        return [], []


# ── Write Function ───────────────────────────
# This runs INSERT, UPDATE, DELETE queries
# Returns True if successful

def write(sql: str, params: tuple = ()):
    """
    Runs a SQL write query (INSERT, UPDATE, DELETE).
    
    sql    → the SQL query to run
    params → values to insert safely into query
    
    Example:
    write("INSERT INTO orders (region, sales) VALUES (%s, %s)", ("West", 500))
    """
    conn = get_connection()            # get our database connection
    if conn is None:                   # if connection failed stop here
        return None
    try:
        if not conn.open:              # if connection dropped reconnect
            conn.ping(reconnect=True)
        cur = conn.cursor()            # create a cursor
        cur.execute(sql, params)       # run the SQL query
        conn.commit()                  # save the changes permanently
        last = cur.lastrowid           # get ID of last inserted row
        cur.close()                    # close cursor
        return last or True            # return ID or True if successful
    except Error as e:
        conn.rollback()                # undo changes if error
        st.error(f"Write error: {e}")
        return None