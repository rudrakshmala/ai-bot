import os
import webbrowser
import google.generativeai as genai
import datetime
from flask import Flask, render_template, request, url_for, redirect
import sqlite3

# --- CONFIGURATION ---

# Configure Gemini API
# IMPORTANT: Replace "YOUR_GEMINI_API_KEY" with your actual key
try:
    # --- IMPORTANT ---
    # It is strongly recommended to use environment variables or a secrets management
    # system instead of hardcoding your API key directly in the code.
    genai.configure(api_key="AIzaSyAo6W9nOCYYHUwtJb3AuXZUODNRXBifynM")  # <--- REPLACE WITH YOUR KEY
    GEMINI_MODEL = genai.GenerativeModel('gemini-1.5-flash')
    print("Gemini API configured successfully.")
except Exception as e:
    print(f"Error configuring Gemini API: {e}")
    GEMINI_MODEL = None

# NEW: --- DATABASE SETUP ---
DATABASE = 'chat_history.db'


def get_db_connection():
    """Creates a database connection."""
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row  # This allows accessing columns by name
    return conn


def init_db():
    """Initializes the database and creates the table if it doesn't exist."""
    with app.app_context():
        db = get_db_connection()
        with open('schema.sql', 'rb') as f:
            db.executescript(f.read().decode('utf8'))
        db.close()
        print("Database has been initialized.")


# --- CORE FUNCTIONS ---

def ask_gemini(question):
    """Sends a query to the Gemini API and gets a response."""
    if not GEMINI_MODEL:
        return "Sorry, my connection to the Gemini brain is currently unavailable."

    if not question:
        return "I didn't receive a question."

    try:
        print("\nThinking...")
        response = GEMINI_MODEL.generate_content(question)
        return response.text
    except Exception as e:
        print(f"Gemini API Error: {e}")
        return "Sorry, I am having trouble thinking right now. Please try again later."


def handle_command(command):
    """Processes the recognized command and performs the appropriate action."""
    command = command.lower()  # Normalize command to lowercase

    if 'open google' in command:
        webbrowser.open("https://www.google.com")
        return "Opening Google in a new tab."

    elif 'open youtube' in command:
        webbrowser.open("https://www.youtube.com")
        return "Opening YouTube in a new tab."

    elif 'open stack overflow' in command:
        webbrowser.open("https://stackoverflow.com")
        return "Opening Stack Overflow in a new tab."

    elif 'the time' in command:
        strTime = datetime.datetime.now().strftime("%I:%M %p")
        return f"Sir, the time is {strTime}"

    elif 'what is' in command or 'who is' in command or 'tell me about' in command:
        return ask_gemini(command)

    else:
        # Default to Gemini for any other query
        return ask_gemini(command)


# --- FLASK APP ---

app = Flask(__name__)
# Configuration for file uploads
UPLOAD_FOLDER = 'uploads'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# Ensure the upload folder exists
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


@app.route('/', methods=['GET', 'POST'])
def index():
    response_text = ""
    if request.method == 'POST':
        # Handle file upload
        if 'document' in request.files:
            file = request.files['document']
            if file.filename != '':
                filename = os.path.join(app.config['UPLOAD_FOLDER'], file.filename)
                file.save(filename)
                response_text = f"File '{file.filename}' uploaded successfully."

        # Handle text command
        if 'command' in request.form:
            command = request.form['command']
            if command:
                response_text = handle_command(command)

                # NEW: Save the interaction to the database
                if response_text:
                    conn = get_db_connection()
                    conn.execute('INSERT INTO history (command, response) VALUES (?, ?)',
                                 (command, response_text))
                    conn.commit()
                    conn.close()

    return render_template('index.html', response=response_text)


# NEW: Add a new route to view the history
@app.route('/history')
def history():
    """Renders the chat history page."""
    conn = get_db_connection()
    # Fetch history, ordering by the most recent first
    db_history = conn.execute('SELECT * FROM history ORDER BY timestamp DESC').fetchall()
    conn.close()
    return render_template('history.html', history=db_history)


if __name__ == '__main__':
    # NEW: Initialize the database before running the app
    # This will create the db file and table on first run
    db_conn = get_db_connection()
    cursor = db_conn.cursor()
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
        command TEXT NOT NULL,
        response TEXT NOT NULL
    );
    ''')
    db_conn.commit()
    db_conn.close()
    print("Database checked and ready.")

    # Setting debug=True allows for live reloading during development
    app.run(debug=True)