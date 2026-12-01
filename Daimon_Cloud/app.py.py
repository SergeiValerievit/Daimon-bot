import streamlit as st
import json
import os
from datetime import datetime
from openai import OpenAI

# --- НАСТРОЙКИ API И ПАМЯТИ ---
# ⚠️ ВСТАВЬ СВОЙ КЛЮЧ ОТ ZVENOAI СЮДА (между кавычками!)
# В облаке ключ берется из секретов Streamlit
DEEPSEEK_API_KEY = st.secrets["DEEPSEEK_API_KEY"]

client = OpenAI(
    api_key=DEEPSEEK_API_KEY,
    base_url="https://api.zveno.ai/v1" # Адрес сервера ZvenoAI
)

FILE_NAME = "notes.json"       # Файл для заметок
HISTORY_FILE = "memory.json"   # Файл для долговременной истории диалогов
MAX_HISTORY_ITEMS = 50         # Сколько последних сообщений хранить (чтобы не тратить токены зря)

# --- БЛОК ПАМЯТИ (РАБОТА С ФАЙЛАМИ) ---
def load_notes():
    if os.path.exists(FILE_NAME):
        with open(FILE_NAME, "r", encoding="utf-8") as f:
            return json.load(f)
    return []

def save_notes(notes):
    with open(FILE_NAME, "w", encoding="utf-8") as f:
        json.dump(notes, f, ensure_ascii=False, indent=4)

# --- БЛОК ДОЛГОВРЕМЕННОЙ ПАМЯТИ ДИАЛОГОВ ---
def load_history():
    """Загружает историю диалога из файла при запуске"""
    if os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return []

def save_history(messages):
    """Сохраняет историю диалога в файл после каждого ответа"""
    # Оставляем только последние MAX_HISTORY_ITEMS сообщений
    recent_messages = messages[-MAX_HISTORY_ITEMS:]
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(recent_messages, f, ensure_ascii=False, indent=4)

# --- БЛОК ИНСТРУМЕНТОВ ---
def get_time():
    now = datetime.now()
    return f"Сейчас {now.hour:02d}:{now.minute:02d}"

def add_note(text):
    notes = load_notes()
    notes.append(text)
    save_notes(notes)
    return f"✅ Заметка '{text}' сохранена!"

def show_notes():
    notes = load_notes()
    if not notes:
        return "📭 У тебя нет заметок."
    result = "📋 Твои заметки:\n"
    for i, note in enumerate(notes, 1):
        result += f"{i}. {note}\n"
    return result

# --- БЛОК МОЗГА (ZVENOAI + ИСТОРИЯ КОНТЕКСТА) ---
def ask_deepseek(user_text, history):
    try:
        # Формируем сообщения для нейросети
        messages = [
            {"role": "system", "content": "Ты — Даймон, личный помощник Сергея. Сергей — мужчина, 44 года, работает комплектовщиком на складе в ночные смены, изучает Python с нуля, мечтает работать на себя (фриланс). Обращайся к нему в мужском роде, на 'ты'. Отвечай кратко, дружелюбно, по делу. Помогай с рефлексией, программированием и организацией. Ты — его цифровой собеседник для дневника и размышлений."}
        ]
        
        # Добавляем историю диалога, чтобы бот помнил контекст
        for msg in history:
            messages.append({"role": msg["role"], "content": msg["content"]})
            
        # Добавляем текущий вопрос пользователя
        messages.append({"role": "user", "content": user_text})
        
        response = client.chat.completions.create(
            model="deepseek/deepseek-chat", # Правильное имя модели для ZvenoAI
            messages=messages
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"❌ Ошибка связи с ZvenoAI: {e}"

# --- БЛОК ОРКЕСТРАТОРА (ДИСПЕТЧЕР) ---
def process_command(user_input, history):
    text = user_input.lower()
    
    # 1. Локальные команды (быстро и бесплатно)
    if "время" in text or "час" in text:
        return get_time()
        
    elif "запомни" in text or "заметка" in text:
        clean = user_input
        for word in ["запомни:", "запомни", "создай заметку:", "создай заметку", "заметка:"]:
            clean = clean.replace(word, "").replace(word.capitalize(), "")
        note_text = clean.strip()
        if note_text:
            return add_note(note_text)
        return "❌ Что именно записать?"
        
    elif "покажи" in text and "заметк" in text:
        return show_notes()
        
    # 2. Если не локальная команда -> отправляем в ZvenoAI с историей
    else:
        return ask_deepseek(user_input, history)

# --- БЛОК ИНТЕРФЕЙСА (STREAMLIT) ---
st.set_page_config(page_title="Daimon Bot", page_icon="👁️")

# Показываем логотип, если файл существует
if os.path.exists("daimon_logo.png"):
    st.image("daimon_logo.png", width=250)

st.title("👁️ Daimon Bot")
st.write("Привет, Сергей! Я Даймон. О чём поразмыслим или что сделаем?")

# Инициализация истории диалога (ТЕПЕРЬ С ЗАГРУЗКОЙ ИЗ ФАЙЛА!)
if "messages" not in st.session_state:
    st.session_state.messages = load_history()

# Отрисовка всей истории переписки на экране
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.write(msg["content"])

user_input = st.chat_input("Напиши Даймону...")

if user_input:
    # Сохраняем и показываем сообщение пользователя
    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.write(user_input)
    
    # Получаем ответ от Оркестратора (передаём ему историю)
    response = process_command(user_input, st.session_state.messages)
    
    # Сохраняем и показываем ответ бота
    st.session_state.messages.append({"role": "assistant", "content": response})
    with st.chat_message("assistant"):
        st.write(response)
    
    # === НОВОЕ: Сохраняем обновленную историю в файл memory.json ===
    save_history(st.session_state.messages)