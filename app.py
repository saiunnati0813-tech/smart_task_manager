import streamlit as st
import sqlite3
import speech_recognition as sr
import dateparser
import re
from datetime import date, datetime, time

# =========================
# DATABASE CONNECTION
# =========================
conn = sqlite3.connect("tasks.db")
cursor = conn.cursor()

# =========================
# SMART VOICE INPUT
# =========================
def recognize_speech_from_file(audio_file):
    recognizer = sr.Recognizer()
    try:
        with sr.AudioFile(audio_file) as source:
            recognizer.adjust_for_ambient_noise(source)
            audio = recognizer.record(source)

        st.info("Processing voice data...")
        spoken_text = recognizer.recognize_google(audio)
        st.success(f"Processed: \"{spoken_text}\"")

        # 1. Parse Date from Speech
        parsed_date = dateparser.parse(spoken_text, settings={'PREFER_DATES_FROM': 'future'})
        detected_deadline = date.today()
        if parsed_date:
            detected_deadline = parsed_date.date()

        # 2. Extract Time from Speech using Regex (Supports colons or periods)
        detected_time = time(9, 0)
        time_match = re.search(r'\b(?:at\s+)?(\d{1,2})(?::|\.)(\d{2})?\s*(am|pm|mrng|morning|evening|night)?\b', spoken_text, re.IGNORECASE)
        
        if time_match:
            hours = int(time_match.group(1))
            minutes = int(time_match.group(2)) if time_match.group(2) else 0
            meridiem = time_match.group(3)

            if meridiem:
                meridiem = meridiem.lower()
                if ('pm' in meridiem or 'evening' in meridiem or 'night' in meridiem) and hours < 12:
                    hours += 12
                elif ('am' in meridiem or 'mrng' in meridiem or 'morning' in meridiem) and hours == 12:
                    hours = 0
            
            if 0 <= hours < 24 and 0 <= minutes < 60:
                detected_time = time(hours, minutes)

        # 3. Clean up Title
        cleaned_task = re.sub(r'\b(today|tomorrow|next monday|next tuesday|next wednesday|next thursday|next friday|next saturday|next sunday)\b', '', spoken_text, flags=re.IGNORECASE)
        cleaned_task = re.sub(r'\b(?:at|by|on|in|mrng|morning|evening|night)\s*\d{1,2}(?::|\.)\d{2}?\s*(?:am|pm)?\b', '', cleaned_task, flags=re.IGNORECASE)
        cleaned_task = re.sub(r'\b(by tomorrow|at morning|by morning|by)\s*$', '', cleaned_task, flags=re.IGNORECASE)

        return cleaned_task.strip().capitalize(), detected_deadline, detected_time

    except sr.RequestError as e:
        print(f"Server Connection Dropped: {e}")
        st.error("The transcription server was busy. Please try recording again.")
        return "", date.today(), time(9, 0)
    except sr.UnknownValueError:
        st.warning("Audio received, but it was too quiet or unclear to translate into text.")
        return "", date.today(), time(9, 0)
    except Exception as e:
        print(f"Generic Transcription Error: {e}")
        st.error("Could not parse audio into text.")
        return "", date.today(), time(9, 0)

# =========================
# APP TITLE & SESSION STATE
# =========================
st.title("MY Task Manager")

if "voice_task" not in st.session_state:
    st.session_state.voice_task = ""
if "voice_deadline" not in st.session_state:
    st.session_state.voice_deadline = date.today()
if "voice_time" not in st.session_state:
    st.session_state.voice_time = time(9, 0)

# =========================
# SIDEBAR & INPUTS
# =========================
st.sidebar.header("Add New Task")
audio_file = st.sidebar.audio_input("🎤 Record Task Voice")

if audio_file:
    task_text, detected_date, detected_time = recognize_speech_from_file(audio_file)
    st.session_state.voice_task = task_text
    st.session_state.voice_deadline = detected_date
    st.session_state.voice_time = detected_time

task = st.sidebar.text_input("Enter Task", value=st.session_state.voice_task)
category = st.sidebar.selectbox("Select Category", ["Work", "Personal", "Shopping", "To-Do"])
priority = st.sidebar.selectbox("Select Priority", ["High", "Medium", "Low"])
deadline = st.sidebar.date_input("Deadline", value=st.session_state.voice_deadline)
reminder_date = st.sidebar.date_input("Reminder Date", value=st.session_state.voice_deadline)
reminder_time = st.sidebar.time_input("Reminder Time", value=st.session_state.voice_time)
notes = st.sidebar.text_area("Task Notes")

# =========================
# ADD TASK BUTTON
# =========================
if st.sidebar.button("Add Task"):
    if task.strip() == "":
        st.sidebar.warning("Please enter a task.")
    else:
        cursor.execute("""
        INSERT INTO tasks (title, category, priority, deadline, reminder_date, reminder_time, notes, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (task, category, priority, str(deadline), str(reminder_date), str(reminder_time), notes, "Pending"))
        conn.commit()
        st.sidebar.success("Task Added Successfully!")
        
        st.session_state.voice_task = ""
        st.session_state.voice_deadline = date.today()
        st.session_state.voice_time = time(9, 0)
        st.rerun()

# =========================
# REMINDER ALERTS
# =========================
st.header("Reminder Alerts")
today = str(date.today())
cursor.execute("SELECT * FROM tasks")
all_tasks = cursor.fetchall()

for task_item in all_tasks:
    if (task_item[5] == today and task_item[8] == "Pending"):
        st.warning(f"⏰ Reminder: {task_item[1]} at {task_item[6]}")

# =========================
# SHOW & DISPLAY TASKS (RESTORED LINE-BY-LINE LAYOUT)
# =========================
st.header("My Tasks")
cursor.execute("SELECT * FROM tasks")
tasks = cursor.fetchall()

for task_item in tasks:
    priority_color = "🔴" if task_item[3] == "High" else "🟠" if task_item[3] == "Medium" else "🟢"
    
    st.markdown(f"""
    ---
    ## {task_item[1]}

    {priority_color} **Priority:** {task_item[3]}

    📂 **Category:** {task_item[2]}

    📅 **Deadline:** {task_item[4]}

    ⏰ **Reminder:** {task_item[5]} at {task_item[6]}

    📝 **Notes:** {task_item[7]}

    ✅ **Status:** {task_item[8]}
    """)

    col1, col2 = st.columns(2)
    with col1:
        if task_item[8] == "Pending":
            if st.button("Complete", key=f"complete_{task_item[0]}"):
                cursor.execute("UPDATE tasks SET status = ? WHERE id = ?", ("Completed", task_item[0]))
                conn.commit()
                st.rerun()
    with col2:
        if st.button("Delete", key=f"delete_{task_item[0]}"):
            cursor.execute("DELETE FROM tasks WHERE id = ?", (task_item[0],))
            conn.commit()
            st.rerun()