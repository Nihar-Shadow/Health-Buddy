from flask import Flask, render_template, request, jsonify, session
from groq import Groq
import os
import json
import sqlite3
from datetime import datetime, timedelta
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

app = Flask(__name__)
app.secret_key = "medimatechatbot"  # Secret key for session management

# Initialize SQLite database
def init_db():
    conn = sqlite3.connect('chatbot.db')
    cursor = conn.cursor()
    
    # Create chat history table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS chat_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id TEXT,
        message TEXT,
        sender TEXT,
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    
    # Create vaccination reminders table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS vaccination_reminders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        age INTEGER,
        contact TEXT,
        vaccine_type TEXT,
        due_date TEXT
    )
    ''')
    
    conn.commit()
    conn.close()

# Initialize database on startup
init_db()

# Initialize SQLite database
def init_db():
    conn = sqlite3.connect('chatbot.db')
    cursor = conn.cursor()
    
    # Create chat history table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS chat_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id TEXT,
        message TEXT,
        sender TEXT,
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    
    # Create vaccination reminders table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS vaccination_reminders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        age INTEGER,
        contact TEXT,
        vaccine_type TEXT,
        due_date TEXT,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    
    conn.commit()
    conn.close()

# Initialize database on startup
init_db()

# Initialize Groq client
api_key = os.getenv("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")
client = Groq(api_key=api_key)

# Health disclaimer
health_disclaimer = {
    "en": "This is general health information. Please consult a doctor for personalized medical advice.",
    "hi": "यह सामान्य स्वास्थ्य जानकारी है। कृपया व्यक्तिगत चिकित्सा सलाह के लिए डॉक्टर से परामर्श करें।",
    "or": "ଏହା ସାଧାରଣ ସ୍ୱାସ୍ଥ୍ୟ ସୂଚନା। ବ୍ୟକ୍ତିଗତ ଚିକିତ୍ସା ପରାମର୍ଶ ପାଇଁ ଦୟାକରି ଡାକ୍ତରଙ୍କ ସହ ପରାମର୍ଶ କରନ୍ତୁ।"
}

# FAQ for common diseases
disease_faqs = {
    "flu": {
        "symptoms": "Common flu symptoms include fever, cough, sore throat, body aches, headache, chills, and fatigue.",
        "prevention": "Prevent flu by getting vaccinated annually, washing hands frequently, avoiding close contact with sick people, and covering your mouth when coughing or sneezing."
    },
    "dengue": {
        "symptoms": "Dengue symptoms include high fever, severe headache, pain behind the eyes, joint and muscle pain, rash, and mild bleeding.",
        "prevention": "Prevent dengue by eliminating mosquito breeding sites, using mosquito repellents, wearing long-sleeved clothing, and using bed nets."
    },
    "malaria": {
        "symptoms": "Malaria symptoms include fever, chills, sweating, headache, nausea, vomiting, and body aches.",
        "prevention": "Prevent malaria by using insecticide-treated bed nets, applying insect repellent, wearing protective clothing, and taking antimalarial drugs when traveling to high-risk areas."
    },
    "covid-19": {
        "symptoms": "COVID-19 symptoms include fever, cough, shortness of breath, fatigue, body aches, headache, loss of taste or smell, sore throat, and congestion.",
        "prevention": "Prevent COVID-19 by getting vaccinated, washing hands frequently, wearing masks in crowded places, maintaining physical distance, and avoiding crowded indoor spaces with poor ventilation."
    }
}

# Vaccination reminder storage (in a real app, this would be a database)
vaccination_reminders = []

# Language-specific system messages
system_messages = {
    "en": "You are Health Buddy, a helpful medical assistant chatbot. You provide health advice, information about common conditions, medications, and preventive care. Keep responses concise, informative, and focused on health topics. Always remind users to consult with a qualified healthcare professional for personalized medical advice. Respond in English.",
    "hi": "आप हेल्थ बडी हैं, एक सहायक चिकित्सा सहायक चैटबॉट। आप स्वास्थ्य सलाह, सामान्य स्थितियों, दवाओं और निवारक देखभाल के बारे में जानकारी प्रदान करते हैं। जवाब संक्षिप्त, जानकारीपूर्ण और स्वास्थ्य विषयों पर केंद्रित रखें। हमेशा उपयोगकर्ताओं को व्यक्तिगत चिकित्सा सलाह के लिए योग्य स्वास्थ्य देखभाल पेशेवर से परामर्श करने के लिए याद दिलाएं। हिंदी में जवाब दें।",
    "or": "ଆପଣ ହେଲ୍ଥ ବଡି, ଏକ ସହାୟକ ମେଡିକାଲ ଆସିଷ୍ଟାଣ୍ଟ ଚାଟବଟ୍। ଆପଣ ସ୍ୱାସ୍ଥ୍ୟ ପରାମର୍ଶ, ସାଧାରଣ ଅବସ୍ଥା, ଔଷଧ ଏବଂ ପ୍ରତିରୋଧାତ୍ମକ ଯତ୍ନ ବିଷୟରେ ସୂଚନା ପ୍ରଦାନ କରନ୍ତି। ଉତ୍ତରଗୁଡ଼ିକ ସଂକ୍ଷିପ୍ତ, ସୂଚନାତ୍ମକ ଏବଂ ସ୍ୱାସ୍ଥ୍ୟ ବିଷୟଗୁଡ଼ିକରେ କେନ୍ଦ୍ରିତ ରଖନ୍ତୁ। ସର୍ବଦା ବ୍ୟବହାରକାରୀମାନଙ୍କୁ ବ୍ୟକ୍ତିଗତ ଚିକିତ୍ସା ପରାମର୍ଶ ପାଇଁ ଯୋଗ୍ୟ ସ୍ୱାସ୍ଥ୍ୟସେବା ପେଶାଦାରଙ୍କ ସହିତ ପରାମର୍ଶ କରିବାକୁ ମନେ ପକାନ୍ତୁ। ଓଡ଼ିଆରେ ଉତ୍ତର ଦିଅନ୍ତୁ।"
}

# Default language
current_language = "en"

conversation = [
    {"role": "system", "content": system_messages["en"]}
]

@app.route("/")
def home():
    # Set default language if not in session
    if 'language' not in session:
        session['language'] = current_language
    return render_template("index.html")

@app.route("/set_language", methods=["POST"])
def set_language():
    global conversation
    
    # Get language from request
    language = request.json.get("language")
    
    # Validate language
    if language not in system_messages:
        return jsonify({"status": "error", "message": "Invalid language"}), 400
    
    # Update session and conversation
    session['language'] = language
    
    # Reset conversation with new language system message
    conversation = [
        {"role": "system", "content": system_messages[language]}
    ]
    
    return jsonify({"status": "success"})

@app.route("/chat-history", methods=["GET"])
def get_chat_history():
    # Get user ID from session
    user_id = session.get('user_id')
    
    if not user_id:
        return jsonify({"messages": []})
    
    conn = sqlite3.connect('chatbot.db')
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM chat_history WHERE user_id = ? ORDER BY timestamp", (user_id,))
    messages = [dict(row) for row in cursor.fetchall()]
    conn.close()
    
    return jsonify({"messages": messages})

@app.route("/chat", methods=["POST"])
def chat():
    global conversation
    user_input = request.json.get("message")
    
    # Get current language from session or use default
    language = session.get('language', current_language)
    
    # If conversation is empty or language changed, initialize with system message
    if not conversation or conversation[0]["content"] != system_messages[language]:
        conversation = [
            {"role": "system", "content": system_messages[language]}
        ]

    # Check if the message is a FAQ about a disease
    bot_reply = check_disease_faq(user_input, language)
    
    # If not a FAQ, use the AI model
    if not bot_reply:
        # Add user input
        conversation.append({"role": "user", "content": user_input})

        try:
            response = client.chat.completions.create(
                model="llama-3.1-8b-instant",
                messages=conversation,
                max_tokens=500,
                temperature=0.7
            )
            bot_reply = response.choices[0].message.content
            
            # Add health disclaimer for health-related questions
            if is_health_related(user_input):
                bot_reply += f"\n\n{health_disclaimer[language]}"
                
        except Exception as e:
            bot_reply = f"Error: {e}"

        # Add bot reply
        conversation.append({"role": "assistant", "content": bot_reply})
    
    # Store messages in database
    conn = sqlite3.connect('chatbot.db')
    cursor = conn.cursor()
    
    # Generate a user ID from session if not exists
    if 'user_id' not in session:
        session['user_id'] = f"user_{datetime.now().strftime('%Y%m%d%H%M%S')}"
    user_id = session['user_id']
    
    # Store user message
    cursor.execute(
        "INSERT INTO chat_history (user_id, message, sender) VALUES (?, ?, ?)",
        (user_id, user_input, "user")
    )
    
    # Store bot reply
    cursor.execute(
        "INSERT INTO chat_history (user_id, message, sender) VALUES (?, ?, ?)",
        (user_id, bot_reply, "bot")
    )
    
    conn.commit()
    conn.close()
    
    return jsonify({"reply": bot_reply})

@app.route("/vaccination-reminder", methods=["POST"])
def add_vaccination_reminder():
    data = request.json
    
    # Validate required fields
    required_fields = ["name", "age", "contact", "vaccine_type", "due_date"]
    for field in required_fields:
        if field not in data:
            return jsonify({"status": "error", "message": f"Missing required field: {field}"}), 400
    
    # Store in database
    conn = sqlite3.connect('chatbot.db')
    cursor = conn.cursor()
    
    cursor.execute(
        "INSERT INTO vaccination_reminders (name, age, contact, vaccine_type, due_date) VALUES (?, ?, ?, ?, ?)",
        (data["name"], data["age"], data["contact"], data["vaccine_type"], data["due_date"])
    )
    
    reminder_id = cursor.lastrowid
    conn.commit()
    conn.close()
    
    # Create reminder object for response
    reminder = {
        "id": reminder_id,
        "name": data["name"],
        "age": data["age"],
        "contact": data["contact"],
        "vaccine_type": data["vaccine_type"],
        "due_date": data["due_date"],
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }
    
    return jsonify({"status": "success", "message": "Vaccination reminder added successfully", "reminder": reminder})

@app.route("/vaccination-reminder/<int:reminder_id>", methods=["PUT"])
def update_vaccination_reminder(reminder_id):
    data = request.json
    
    # Find reminder
    for i, reminder in enumerate(vaccination_reminders):
        if reminder["id"] == reminder_id:
            # Update fields
            for key, value in data.items():
                if key in reminder:
                    vaccination_reminders[i][key] = value
            
            return jsonify({"status": "success", "message": "Reminder updated successfully", "reminder": vaccination_reminders[i]})
    
    return jsonify({"status": "error", "message": "Reminder not found"}), 404

@app.route("/vaccination-reminder/<int:reminder_id>", methods=["DELETE"])
def delete_vaccination_reminder(reminder_id):
    global vaccination_reminders
    
    # Find and remove reminder
    for i, reminder in enumerate(vaccination_reminders):
        if reminder["id"] == reminder_id:
            del vaccination_reminders[i]
            return jsonify({"status": "success", "message": "Reminder deleted successfully"})
    
    return jsonify({"status": "error", "message": "Reminder not found"}), 404

@app.route("/vaccination-reminders", methods=["GET"])
def get_vaccination_reminders():
    return jsonify({"reminders": vaccination_reminders})

# Helper function to check if a message is related to a disease FAQ
def check_disease_faq(message, language):
    message = message.lower()
    
    # Check for disease keywords
    for disease, info in disease_faqs.items():
        if disease in message:
            # Check if asking about symptoms or prevention or both
            if "symptom" in message and "prevent" in message:
                reply = f"{info['symptoms']}\n\n{info['prevention']}"
            elif "symptom" in message:
                reply = info['symptoms']
            elif "prevent" in message:
                reply = info['prevention']
            else:
                reply = f"{info['symptoms']}\n\n{info['prevention']}"
            
            # Add disclaimer
            reply += f"\n\n{health_disclaimer[language]}"
            return reply
    
    return None

# Helper function to check if a message is health-related
def is_health_related(message):
    health_keywords = [
        "health", "disease", "symptom", "pain", "doctor", "medicine", "treatment",
        "hospital", "clinic", "medical", "sick", "illness", "vaccine", "vaccination",
        "fever", "cough", "headache", "allergy", "infection", "prescription", "diagnosis"
    ]
    
    message = message.lower()
    for keyword in health_keywords:
        if keyword in message:
            return True
    
    return False

if __name__ == "__main__":
    app.run(debug=True)
