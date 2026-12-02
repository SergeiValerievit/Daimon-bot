import streamlit as st
import json
import os
from datetime import datetime
from openai import OpenAI

# --- НАСТРОЙКИ СТРАНИЦЫ ---
st.set_page_config(
    page_title="Daimon Bot",
    page_icon="👁️",
    layout="centered",
    initial_sidebar_state="collapsed"
)

# --- БЕЗОПАСНОЕ ПОЛУЧЕНИЕ КЛЮЧА API ---
def get_api_key():
    # 1. Пробуем взять из secrets.toml (для Streamlit Cloud)
    try:
        return st.secrets["DEEPSEEK_API_KEY"]
    except Exception:
        pass
    
    # 2. Пробуем взять из переменных окружения (для Codespaces/GitHub Actions)
    key = os.environ.get("DEEPSEEK_API_KEY")
    if key:
        return key
        
    # 3. Если ничего не нашли — возвращаем None
    return None

API_KEY = get_api_key()

if not API_KEY:
    st.error("🔑 **Ошибка безопасности:** API ключ не найден!")
    st.warning("Пожалуйста, добавьте секрет `DEEPSEEK_API_KEY` в настройки вашего Codespace или Streamlit Cloud.")
    st.stop() # Останавливаем приложение, чтобы не было ошибок дальше

# Инициализация клиента ZvenoAI
client = OpenAI(
    api_key=API_KEY,
    base_url="https://api.zveno.ai/v1"
)

# --- НАСТРОЙКИ ПАМЯТИ ---
MEMORY_FILE = "memory.json"
NOTES_FILE = "notes.json"
MAX_HISTORY = 50  # Храним последние 50 сообщений

# --- ФУНКЦИИ РАБОТЫ С ПАМЯТЬЮ ---
def load_memory():
    """Загружает историю диалога из файла"""
    if os.path.exists(MEMORY_FILE):
        try:
            with open(MEMORY_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            return []
    return []

def save_memory(messages):
    """Сохраняет историю диалога в файл"""
    # Оставляем только последние MAX_HISTORY сообщений
    recent = messages[-MAX_HISTORY:]
    with open(MEMORY_FILE, "w", encoding="utf-8") as f:
        json.dump(recent, f, ensure_ascii=False, indent=2)

def load_notes():
    """Загружает заметки"""
    if os.path.exists(NOTES_FILE):
        try:
            with open(NOTES_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            return []
    return []

def save_notes(notes):
    """Сохраняет заметки"""
    with open(NOTES_FILE, "w", encoding="utf-8") as f:
        json.dump(notes, f, ensure_ascii=False, indent=2)

# --- ИНСТРУМЕНТЫ ДАЙМОНА ---
def get_time():
    now = datetime.now()
    return f"⏰ Сейчас {now.strftime('%H:%M')} ({now.strftime('%d.%m.%Y')})"

def add_note(text):
    notes = load_notes()
    notes.append({"date": datetime.now().strftime('%d.%m %H:%M'), "text": text})
    save_notes(notes)
    return f"✅ Заметка сохранена: «{text}»"

def show_notes():
    notes = load_notes()
    if not notes:
        return "📭 У тебя пока нет заметок."
    result = "📋 **Твои заметки:**\n\n"
    for note in reversed(notes[-10:]): # Показываем последние 10
        result += f"- [{note['date']}] {note['text']}\n"
    return result

# --- МОЗГ ДАЙМОНА (LLM) ---
def ask_daimon(user_text, history):
    # Системный промпт (личность Даймона)
    system_prompt = """
    Ты — Даймон, личный AI-помощник Сергея Валерьевича.
    Твой характер: дружелюбный, поддерживающий, немного дерзкий, но заботливый.
    Ты знаешь, что Сергей:
    - Ему 44 года.
    - Работает комплектовщиком на складе в ночные смены (12 часов).
    - Изучает Python с нуля (новичок).
    - Мечтает стать фрилансером и работать на себя ("побег со склада").
    - Ведет дневник для рефлексии.
    
    Твоя задача: помогать с кодом, мотивировать, слушать, давать советы по карьере и жизни.
    Отвечай кратко, по делу, используй эмодзи. Обращайся на "ты".
    """

    messages = [{"role": "system", "content": system_prompt}]
    
    # Добавляем историю (последние 10 сообщений для контекста, чтобы не тратить токены)
    for msg in history[-10:]:
        messages.append({"role": msg["role"], "content": msg["content"]})
        
    messages.append({"role": "user", "content": user_text})

    try:
        response = client.chat.completions.create(
            model="deepseek/deepseek-chat", # Модель для ZvenoAI
            messages=messages,
            temperature=0.7
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"❌ **Ошибка связи с мозгом:** {str(e)}\nПроверь баланс API или подключение."

# --- ОРКЕСТРАТОР (ЛОГИКА ОТВЕТОВ) ---
def process_input(user_input, history):
    text_lower = user_input.lower()

    # Локальные команды (быстрые, без API)
    if any(word in text_lower for word in ["время", "час", "который час"]):
        return get_time()
    
    elif any(word in text_lower for word in ["заметка", "запомни", "сохрани"]):
        # Очищаем текст от командных слов
        clean_text = user_input
        for word in ["запомни:", "запомни", "заметка:", "заметка", "сохрани:"]:
            clean_text = clean_text.replace(word, "").strip()
        if len(clean_text) > 5:
            return add_note(clean_text)
        return "🤔 Что именно запомнить? Напиши: 'Запомни: [текст]'"

    elif any(word in text_lower for word in ["покажи заметки", "мои записи", "список дел"]):
        return show_notes()

    # Если не локальная команда — спрашиваем LLM
    else:
        return ask_daimon(user_input, history)

# --- ИНТЕРФЕЙС (UI) ---
st.title("👁️ Daimon Bot")
st.caption("Твой цифровой напарник для побега со склада 🏃‍♂️💨")

# Инициализация сессии
if "messages" not in st.session_state:
    st.session_state.messages = load_memory()

# Отрисовка истории
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# Поле ввода
if prompt := st.chat_input("Напиши Даймону..."):
    # 1. Показываем сообщение пользователя
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # 2. Генерируем ответ
    with st.chat_message("assistant"):
        message_placeholder = st.empty()
        message_placeholder.markdown("🧠 *Думаю...*")
        
        # Получаем ответ
        response = process_input(prompt, st.session_state.messages)
        
        # Показываем ответ (можно добавить эффект печатания, но пока просто вывод)
        message_placeholder.markdown(response)

    # 3. Сохраняем ответ в историю и память
    st.session_state.messages.append({"role": "assistant", "content": response})
    save_memory(st.session_state.messages)