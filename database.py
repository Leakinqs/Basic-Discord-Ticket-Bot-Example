import sqlite3
import os

class Database:
    def __init__(self):
        # Create database directory if it doesn't exist
        os.makedirs("database", exist_ok=True)
        
        self.conn = sqlite3.connect("database/tickets.db")
        self.cursor = self.conn.cursor()
        self.create_tables()
    
    def create_tables(self):
        self.cursor.execute('''
        CREATE TABLE IF NOT EXISTS tickets (
            ticket_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            channel_id INTEGER NOT NULL,
            status TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        ''')
        self.conn.commit()
    
    def create_ticket(self, user_id, channel_id):
        self.cursor.execute(
            "INSERT INTO tickets (user_id, channel_id, status) VALUES (?, ?, ?)",
            (user_id, channel_id, "open")
        )
        self.conn.commit()
        return self.cursor.lastrowid
    
    def close_ticket(self, channel_id):
        self.cursor.execute(
            "UPDATE tickets SET status = 'closed' WHERE channel_id = ?",
            (channel_id,)
        )
        self.conn.commit()
        return self.cursor.rowcount > 0
    
    def get_ticket(self, channel_id):
        self.cursor.execute(
            "SELECT * FROM tickets WHERE channel_id = ?",
            (channel_id,)
        )
        return self.cursor.fetchone()
