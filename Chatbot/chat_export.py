import sqlite3
import json
import os
from datetime import datetime

def export_chat_history(user_id=None):
    """
    Export chat history to a JSON file
    If user_id is provided, export only that user's chat history
    Otherwise, export all chat history
    """
    conn = sqlite3.connect('chatbot.db')
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    if user_id:
        cursor.execute("SELECT * FROM chat_history WHERE user_id = ? ORDER BY timestamp", (user_id,))
    else:
        cursor.execute("SELECT * FROM chat_history ORDER BY user_id, timestamp")
    
    messages = [dict(row) for row in cursor.fetchall()]
    conn.close()
    
    # Group messages by user_id
    chat_history = {}
    for message in messages:
        user_id = message['user_id']
        if user_id not in chat_history:
            chat_history[user_id] = []
        
        chat_history[user_id].append({
            'message': message['message'],
            'sender': message['sender'],
            'timestamp': message['timestamp']
        })
    
    # Create exports directory if it doesn't exist
    if not os.path.exists('exports'):
        os.makedirs('exports')
    
    # Generate filename with current timestamp
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"exports/chat_history_{timestamp}.json"
    
    # Write to JSON file
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(chat_history, f, indent=4, ensure_ascii=False)
    
    return filename

if __name__ == "__main__":
    # Export all chat history when run directly
    filename = export_chat_history()
    print(f"Chat history exported to {filename}")