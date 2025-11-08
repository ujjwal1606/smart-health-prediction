from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
import numpy as np
import pandas as pd
import pickle
from datetime import timedelta

app = Flask(__name__)
app.secret_key = "ujjwal_secret"
app.permanent_session_lifetime = timedelta(minutes=10)

# Load model and dataset
model = pickle.load(open("disease_model.pkl", "rb"))
data = pd.read_csv("disease_dataset.csv")
SYMPTOM_COLUMNS = [col for col in data.columns if col != "disease"]

# Disease → Doctor mapping
doctor_map = {
    "Flu": "General Physician",
    "Typhoid": "Infectious Disease Specialist",
    "Migraine": "Neurologist",
    "Common Cold": "ENT Specialist",
    "Dengue": "Internal Medicine",
    "COVID-19": "Pulmonologist",
    "Pneumonia": "Respiratory Specialist",
    "Body Pain": "Physiotherapist",
    "Sinus Infection": "ENT Specialist",
    "Food Poisoning": "Gastroenterologist",
    "Malaria": "Infectious Disease Specialist",
    "Cough": "General Physician",
    "Fever": "General Physician",
    "Headache": "Neurologist",
    "Chikungunya": "Infectious Disease Specialist",
    "Asthma": "Pulmonologist",
    "Bronchitis": "Chest Specialist",
    "Influenza": "General Physician",
    "Chickenpox": "Dermatologist"
}

# Disease → Health tip mapping
tips = {
    "Flu": "Take rest, drink fluids, and avoid cold exposure.",
    "Typhoid": "Eat light food, stay hydrated, and maintain hygiene.",
    "Migraine": "Rest in a dark room and avoid stress or loud noises.",
    "Common Cold": "Drink warm fluids and rest well.",
    "Dengue": "Drink plenty of water and consult a doctor if fever persists.",
    "COVID-19": "Isolate yourself, rest, and consult a physician.",
    "Pneumonia": "Take antibiotics as prescribed and stay warm.",
    "Body Pain": "Stretch and avoid physical strain.",
    "Sinus Infection": "Inhale steam and avoid cold environments.",
    "Food Poisoning": "Drink ORS and rest your stomach for a day.",
    "Malaria": "Avoid mosquito bites and take antimalarial medicines.",
    "Cough": "Avoid cold drinks and take honey with warm water.",
    "Fever": "Rest and stay hydrated.",
    "Headache": "Drink water and relax; avoid screen time.",
    "Chikungunya": "Stay hydrated and avoid mosquito bites.",
    "Asthma": "Use inhalers regularly and avoid dust.",
    "Bronchitis": "Avoid smoking and take rest.",
    "Influenza": "Get proper rest and stay hydrated.",
    "Chickenpox": "Avoid scratching and stay isolated until recovery."
}

# -----------------------
# ROUTES
# -----------------------

@app.route('/')
def home():
    if 'username' in session:
        return render_template("index.html", symptoms=SYMPTOM_COLUMNS)
    else:
        return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == "POST":
        username = request.form['username']
        password = request.form['password']

        conn = sqlite3.connect("users.db")
        c = conn.cursor()
        c.execute("SELECT * FROM users WHERE username=? AND password=?", (username, password))
        user = c.fetchone()
        conn.close()

        if user:
            session['username'] = username
            flash("Login successful!", "success")
            return redirect(url_for('home'))
        else:
            flash("Invalid username or password.", "error")

    return render_template("login.html")

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == "POST":
        username = request.form['username']
        password = request.form['password']

        conn = sqlite3.connect("users.db")
        c = conn.cursor()
        c.execute("SELECT * FROM users WHERE username=?", (username,))
        if c.fetchone():
            flash("Username already exists.", "error")
        else:
            c.execute("INSERT INTO users (username, password) VALUES (?, ?)", (username, password))
            conn.commit()
            flash("Registration successful! Please log in.", "success")
        conn.close()
        return redirect(url_for('login'))

    return render_template("register.html")

@app.route('/logout')
def logout():
    session.pop('username', None)
    flash("Logged out successfully.", "success")
    return redirect(url_for('login'))

@app.route('/predict', methods=['POST'])
def predict():
    if 'username' not in session:
        flash("Please log in first.", "error")
        return redirect(url_for('login'))

    # Collect symptom inputs
    symptoms = []
    for s in SYMPTOM_COLUMNS:
        symptoms.append(int(request.form.get(s, 0)))

    input_data = np.array(symptoms).reshape(1, -1)
    prediction = model.predict(input_data)[0]

    # BMI Calculation
    weight = float(request.form['weight'])
    height = float(request.form['height']) / 100
    bmi = round(weight / (height ** 2), 2)

    if bmi < 18.5:
        category = "Underweight"
    elif 18.5 <= bmi < 25:
        category = "Normal weight"
    elif 25 <= bmi < 30:
        category = "Overweight"
    else:
        category = "Obese"

    doctor = doctor_map.get(prediction, "General Physician")
    tip = tips.get(prediction, "Maintain healthy habits.")

    # Save to history
    conn = sqlite3.connect("users.db")
    c = conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT, disease TEXT, bmi REAL, category TEXT, date TEXT)""")
    c.execute("INSERT INTO history (username, disease, bmi, category, date) VALUES (?, ?, ?, ?, datetime('now'))",
              (session['username'], prediction, bmi, category))
    conn.commit()
    conn.close()

    return render_template("result.html",
                           disease=prediction,
                           bmi=bmi,
                           category=category,
                           doctor=doctor,
                           tip=tip)

@app.route('/history')
def history():
    if 'username' not in session:
        flash("Please log in first.", "error")
        return redirect(url_for('login'))

    conn = sqlite3.connect("users.db")
    c = conn.cursor()
    c.execute("SELECT disease, bmi, category, date FROM history WHERE username=?", (session['username'],))
    records = c.fetchall()
    conn.close()

    return render_template("history.html", records=records)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
