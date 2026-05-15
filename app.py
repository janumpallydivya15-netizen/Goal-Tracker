from flask import Flask, render_template, redirect, url_for, request, flash, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from flask_mail import Mail, Message
from dotenv import load_dotenv
from datetime import datetime, timedelta
import os
import random
import secrets
import threading
from twilio.rest import Client
import logging

# ======================================================
# LOAD ENV VARIABLES
# ======================================================
from dotenv import load_dotenv
from pathlib import Path
import os

env_path = Path(__file__).resolve().parent / '.env'

load_dotenv(dotenv_path=env_path, override=True)

os.environ["MAIL_USERNAME"] = "janumpallydivya51@gmail.com"
os.environ["MAIL_PASSWORD"] = "sgvcsykytqcufdwa"

print("ENV FILE:", env_path)
print("MAIL USER:", os.getenv('MAIL_USERNAME'))
print("MAIL PASS:", os.getenv('MAIL_PASSWORD'))
# ======================================================
# FLASK APP CONFIGURATION
# ======================================================

app = Flask(__name__)

app.config['SECRET_KEY'] = secrets.token_hex(32)

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# ======================================================
# MAIL CONFIGURATION
# ======================================================

app.config['MAIL_SERVER'] = os.getenv('MAIL_SERVER')

app.config['MAIL_PORT'] = int(os.getenv('MAIL_PORT'))

app.config['MAIL_USE_TLS'] = os.getenv('MAIL_USE_TLS') == 'True'

app.config['MAIL_USERNAME'] = os.getenv('MAIL_USERNAME')

app.config['MAIL_PASSWORD'] = os.getenv('MAIL_PASSWORD')
# ======================================================
# INITIALIZE EXTENSIONS
# ======================================================

db = SQLAlchemy(app)

mail = Mail(app)

login_manager = LoginManager()
login_manager.login_view = 'login'
login_manager.init_app(app)

# ======================================================
# DATABASE MODELS
# ======================================================

class User(UserMixin, db.Model):

    id = db.Column(db.Integer, primary_key=True)

    username = db.Column(db.String(100), unique=True, nullable=False)

    email = db.Column(db.String(120), unique=True, nullable=False)

    password = db.Column(db.String(200), nullable=False)

    goals = db.relationship('Goal', backref='owner', lazy=True)

    reminders = db.relationship('Reminder', backref='owner', lazy=True)


class Goal(db.Model):

    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

    title = db.Column(db.String(200), nullable=False)

    description = db.Column(db.Text)

    deadline = db.Column(db.DateTime, nullable=False)

    priority = db.Column(db.String(50), default='Medium')

    progress = db.Column(db.Integer, default=0)

    status = db.Column(db.String(50), default='Pending')

    category = db.Column(db.String(50), default='Personal')

    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    updates = db.relationship(
        'ProgressUpdate',
        backref='goal',
        lazy=True,
        cascade="all, delete-orphan"
    )


class ProgressUpdate(db.Model):

    id = db.Column(db.Integer, primary_key=True)

    goal_id = db.Column(db.Integer, db.ForeignKey('goal.id'), nullable=False)

    update_text = db.Column(db.String(500))

    progress_percentage = db.Column(db.Integer)

    date = db.Column(db.DateTime, default=datetime.utcnow)


class Reminder(db.Model):

    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

    reminder_time = db.Column(db.DateTime, nullable=False)

    message = db.Column(db.String(500), nullable=False)

    is_sent = db.Column(db.Boolean, default=False)

# ======================================================
# LOGIN MANAGER
# ======================================================

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))

# ======================================================
# HOME ROUTE
# ======================================================

@app.route('/')
def index():

    if current_user.is_authenticated:
        return redirect(url_for('goals'))

    return render_template('index.html')

# ======================================================
# REGISTER ROUTE
# ======================================================

@app.route('/register', methods=['GET', 'POST'])
def register():

    if request.method == 'POST':

        username = request.form.get('username')

        email = request.form.get('email')

        password = request.form.get('password')

        existing_user = User.query.filter_by(email=email).first()

        if existing_user:
            flash('Email already exists!', 'danger')
            return redirect(url_for('register'))

        hashed_password = generate_password_hash(password)

        new_user = User(
            username=username,
            email=email,
            password=hashed_password
        )

        db.session.add(new_user)
        db.session.commit()

        send_welcome_message(email, username)

        flash('Registration successful!', 'success')

        return redirect(url_for('login'))

    return render_template('register.html')

# ======================================================
# LOGIN ROUTE
# ======================================================

@app.route('/login', methods=['GET', 'POST'])
def login():

    if request.method == 'POST':

        email = request.form.get('email')

        password = request.form.get('password')

        remember = True if request.form.get('remember') else False

        user = User.query.filter_by(email=email).first()

        if user and check_password_hash(user.password, password):

            login_user(user, remember=remember)

            flash('Login successful!', 'success')

            return redirect(url_for('goals'))

        else:
            flash('Invalid email or password!', 'danger')

    return render_template('login.html')

# ======================================================
# LOGOUT ROUTE
# ======================================================

@app.route('/logout')
@login_required
def logout():

    logout_user()

    flash('Logged out successfully!', 'info')

    return redirect(url_for('index'))

# ======================================================
# GOALS PAGE
# ======================================================

@app.route('/goals')
@login_required
def goals():

    goals_list = Goal.query.filter_by(
        user_id=current_user.id
    ).order_by(Goal.deadline).all()

    return render_template('goals.html', goals=goals_list)

# ======================================================
# ADD GOAL
# ======================================================

@app.route('/add_goal', methods=['GET', 'POST'])
@login_required
def add_goal():

    if request.method == 'POST':

        title = request.form.get('title')

        description = request.form.get('description')

        deadline = datetime.strptime(
            request.form.get('deadline'),
            '%Y-%m-%d'
        )

        priority = request.form.get('priority')

        category = request.form.get('category')

        new_goal = Goal(
            user_id=current_user.id,
            title=title,
            description=description,
            deadline=deadline,
            priority=priority,
            category=category
        )

        db.session.add(new_goal)
        db.session.commit()

        flash('Goal added successfully!', 'success')

        return redirect(url_for('goals'))

    return render_template('add_goal.html')

# ======================================================
# UPDATE PROGRESS
# ======================================================

@app.route('/update_progress/<int:id>', methods=['POST'])
@login_required
def update_progress(id):

    goal = Goal.query.get_or_404(id)

    if goal.user_id != current_user.id:
        return redirect(url_for('goals'))

    progress_value = int(request.form.get('progress'))

    update_note = request.form.get('update_text')

    goal.progress = progress_value

    if progress_value == 100:
        goal.status = 'Completed'

    elif progress_value > 0:
        goal.status = 'In Progress'

    else:
        goal.status = 'Pending'

    update = ProgressUpdate(
        goal_id=goal.id,
        update_text=update_note,
        progress_percentage=progress_value
    )

    db.session.add(update)
    db.session.commit()

    flash('Progress updated successfully!', 'success')

    return redirect(url_for('progress'))

# ======================================================
# PROGRESS PAGE
# ======================================================

@app.route('/progress')
@login_required
def progress():

    goals = Goal.query.filter_by(user_id=current_user.id).all()

    return render_template('progress.html', goals=goals)

# ======================================================
# REMINDERS PAGE
# ======================================================

@app.route('/reminders')
@login_required
def reminders():

    reminders_list = Reminder.query.filter_by(
        user_id=current_user.id
    ).all()

    return render_template('reminders.html', reminders=reminders_list)

# ======================================================
# ADD REMINDER
# ======================================================

@app.route('/add_reminder', methods=['POST'])
@login_required
def add_reminder():

    message = request.form.get('message')

    time_str = request.form.get('reminder_time')

    reminder_time = datetime.strptime(
        time_str,
        '%Y-%m-%dT%H:%M'
    )

    new_reminder = Reminder(
        user_id=current_user.id,
        reminder_time=reminder_time,
        message=message
    )

    db.session.add(new_reminder)
    db.session.commit()

    delay = (reminder_time - datetime.now()).total_seconds()

    if delay > 0:

        threading.Timer(
            delay,
            send_reminder_message,
            args=[
                current_user.email,
                current_user.username,
                message,
                current_user.id
            ]
        ).start()

    flash('Reminder scheduled successfully!', 'success')

    return redirect(url_for('reminders'))



# ======================================================
# DELETE REMINDER
# ======================================================

@app.route('/delete_reminder/<int:reminder_id>')
@login_required
def delete_reminder(reminder_id):
    reminder = db.session.get(Reminder, reminder_id)
    if reminder and reminder.user_id == current_user.id:
        db.session.delete(reminder)
        db.session.commit()
        flash('Reminder deleted successfully!', 'success')
    else:
        flash('Reminder not found or unauthorized.', 'danger')
    return redirect(url_for('reminders'))

# ======================================================
# MESSAGE ROUTING (SMS & EMAIL)
# ======================================================

def send_sms(phone_number, body):
    try:
        twilio_sid = os.getenv('TWILIO_ACCOUNT_SID')
        twilio_token = os.getenv('TWILIO_AUTH_TOKEN')
        twilio_from = os.getenv('TWILIO_PHONE_NUMBER')

        if not all([twilio_sid, twilio_token, twilio_from]):
            print(f"\n[MOCK SMS SENT] TO: {phone_number}\nBODY:\n{body}\n(Add TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, and TWILIO_PHONE_NUMBER to .env to send real SMS)")
            return

        client = Client(twilio_sid, twilio_token)
        message = client.messages.create(
            body=body,
            from_=twilio_from,
            to=phone_number
        )
        print(f"SMS correctly triggered and sent to {phone_number}. SID: {message.sid}")
    except Exception as e:
        print(f"Failed to send SMS to {phone_number}: {e}")

def send_reminder_message(contact_info, username, message, user_id):
    if '@' in contact_info:
        send_reminder_email(contact_info, username, message, user_id)
    else:
        with app.app_context():
            goals = Goal.query.filter_by(user_id=user_id).all()
            if goals:
                avg_progress = sum(g.progress for g in goals) / len(goals)
            else:
                avg_progress = 0
            
            body = f"Hello {username},\n\nReminder: {message}\nGoal Progress Update: {int(avg_progress)}%\n- Goal Tracker AI"
            send_sms(contact_info, body)

def send_welcome_message(contact_info, username):
    if '@' in contact_info:
        send_welcome_email(contact_info, username)
    else:
        body = f"Hello {username}, Welcome to Goal Tracker! Start managing your goals and stay productive."
        send_sms(contact_info, body)

# ======================================================
# SEND REMINDER EMAIL
# ======================================================

def send_reminder_email(to_email, username, message, user_id):

    try:

        with app.app_context():
            goals = Goal.query.filter_by(user_id=user_id).all()
            if goals:
                avg_progress = sum(g.progress for g in goals) / len(goals)
            else:
                avg_progress = 0
            
            if avg_progress >= 100:
                motivation = "Incredible work! You've achieved your goals. Time to set new horizons!"
            elif avg_progress >= 75:
                motivation = "You're so close to the finish line! Keep up the amazing momentum!"
            elif avg_progress >= 40:
                motivation = "You're making solid progress. Stay focused and keep pushing forward!"
            elif avg_progress > 0:
                motivation = "Every great journey begins with small steps. Keep building that consistency!"
            else:
                motivation = "A new beginning! Take that first step today and start building your future."

            msg = Message(
                subject='Goal Tracker Reminder',
                sender=app.config['MAIL_USERNAME'],
                recipients=[to_email]
            )

            msg.body = f"""
Hello {username},

Reminder: {message}

---
Goal Progress Update: {int(avg_progress)}% Average
💡 Motivation: {motivation}
---

- Goal Tracker AI
"""

            mail.send(msg)

            print(f"Reminder mail sent to {to_email}")

    except Exception as e:

        print("Mail Error:", e)

# ======================================================
# WELCOME EMAIL
# ======================================================

def send_welcome_email(to_email, username):

    try:

        msg = Message(
            subject='Welcome to Goal Tracker',
            sender=app.config['MAIL_USERNAME'],
            recipients=[to_email]
        )

        msg.body = f"""
Hello {username},

Welcome to Goal Tracker!

Start managing your goals and stay productive.

Best Regards,
Goal Tracker Team
"""

        mail.send(msg)

    except Exception as e:

        print("Welcome Mail Error:", e)

# ======================================================
# MOTIVATION PAGE
# ======================================================

@app.route('/motivation')
@login_required
def motivation():

    return render_template('motivation.html')

# ======================================================
# GENERATE MOTIVATION
# ======================================================

@app.route('/generate_motivation', methods=['POST'])
@login_required
def generate_motivation():

    quotes = [

        "Believe you can and you're halfway there.",

        "Your consistency creates your success.",

        "Small progress is still progress.",

        "Discipline beats motivation.",

        "Success starts with daily effort."
    ]

    return jsonify({
        "message": random.choice(quotes)
    })

# ======================================================
# ANALYTICS PAGE
# ======================================================

@app.route('/analytics')
@login_required
def analytics():

    goals = Goal.query.filter_by(user_id=current_user.id).all()

    categories = {}

    for goal in goals:

        categories[goal.category] = categories.get(
            goal.category,
            0
        ) + 1

    labels = list(categories.keys())

    data = list(categories.values())

    return render_template(
        'analytics.html',
        labels=labels,
        data=data
    )

# ======================================================
# PROFILE PAGE
# ======================================================

@app.route('/profile')
@login_required
def profile():

    return render_template(
        'profile.html',
        user=current_user
    )

# ======================================================
# SETTINGS PAGE
# ======================================================

@app.route('/settings')
@login_required
def settings():

    return render_template('settings.html')

# ======================================================
# AI SUGGESTIONS
# ======================================================

@app.route('/ai_suggest_goal', methods=['POST'])
@login_required
def ai_suggest_goal():
    data = request.get_json() or {}
    title = data.get('title', '').strip()
    
    if not title:
        return jsonify({"suggestion": "Please enter a goal title first!"})
        
    suggestions = [
        f"Break down '{title}' into actionable weekly milestones. Track your progress consistently to stay motivated.",
        f"Set aside 30 minutes daily to focus exclusively on '{title}'. Remove distractions.",
        f"Research best practices and create a structured, step-by-step plan for '{title}'.",
        f"Find a mentor or accountability partner to share your progress on '{title}'."
    ]
    return jsonify({"suggestion": random.choice(suggestions)})

@app.route('/ai_suggest_reminder', methods=['POST'])
@login_required
def ai_suggest_reminder():
    suggestions = [
        "Time to make some progress on your goals! Just 15 minutes can make a difference.",
        "Don't forget to review your pending tasks for today.",
        "Consistency is key! Have you updated your progress today?",
        "Quick check-in: Are you on track with your highest priorities?",
        "A small step forward is still a step! What's next on your to-do list?",
        "Keep the momentum going! Dedicate time to your goals today."
    ]
    return jsonify({"suggestion": random.choice(suggestions)})

# ======================================================
# CREATE DATABASE
# ======================================================

with app.app_context():

    db.create_all()

@app.route('/test-mail')
def test_mail():

    try:

        msg = Message(
            subject='Goal Tracker Test Mail',
            sender=app.config['MAIL_USERNAME'],
            recipients=['divyachikki6@gmail.com']
        )

        msg.body = 'Your Flask Mail system is working successfully.'

        mail.send(msg)

        print("MAIL SENT SUCCESSFULLY")

        return "MAIL SENT SUCCESSFULLY"

    except Exception as e:

        print("MAIL ERROR:", e)

        return str(e)
# ======================================================
# RUN APP
# ======================================================

if __name__ == '__main__':

    app.run(debug=False)