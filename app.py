import streamlit as st
import json
import os
from datetime import datetime
from openai import OpenAI

# --- ЗАЩИТА ПАРОЛЕМ ---
# 1. Создаем "флажок" в памяти, если его еще нет
if "password_correct" not in st.session_state:
    st.session_state.password_correct = False

# 2. Если флажок=False (не вошел), показываем форму входа
if not st.session_state.password_correct:
    st.title("🔒 Доступ закрыт")
    
    # ВАЖНО: Сначала создаем переменную password, потом берем из неё значение
    password = st.text_input("Введите пароль:", type="password")
    
    # Проверяем пароль (замени "Daimon2026" на свой, если нужно)
    if password == "maksimus": 
        st.session_state.password_correct = True
        st.rerun() # Перезагружаем страницу, чтобы скрыть форму
    else:
        # Если пароль неверный или пустой — останавливаем скрипт
        # Но даем возможность ввести пароль снова, поэтому st.stop() тут не нужен, 
        # просто ждем ввода. А вот если хочешь блокировать полностью:
        pass 

    # Блокируем весь остальной код, пока не войдет
    st.stop() 

# --- ЕСЛИ МЫ ДОШЛИ СЮДА, ЗНАЧИТ ПАРОЛЬ ВЕРНЫЙ ---
# Дальше идет твой основной код (интерфейс, чат и т.д.)

# --- 1. ИСПРАВЛЕНИЕ ИНТЕРФЕЙСА (СТИЛЬ "КОДИК") ---
# Делаем чистый белый фон, черный текст и аккуратные сообщения
st.set_page_config(page_title="Daimon Bot", page_icon="👁️", layout="centered")

st.markdown("""
<style>
    /* Основной фон приложения - чистый белый */
    .stApp {
        background-color: #ffffff !important;
        color: #1a1a1a !important;
    }
    
    /* Убираем фиолетовые/синие градиенты Streamlit по умолчанию */
    header, footer, [data-testid="stSidebar"] {
        background-color: #f8f9fa !important;
    }
    
    /* Стиль для сообщений ПОЛЬЗОВАТЕЛЯ (серый, справа) */
    .stChatMessage[data-testid="stChatMessage"]:nth-child(odd) {
        background-color: #f0f2f6;
        border-radius: 15px;
        padding: 15px;
        margin-bottom: 10px;
    }
    
    /* Стиль для сообщений БОТА (светло-зеленый, слева) */
    .stChatMessage[data-testid="stChatMessage"]:nth-child(even) {
        background-color: #e8f5e9; 
        border-radius: 15px;
        padding: 15px;
        margin-bottom: 10px;
    }

    /* Поле ввода текста */
    .stTextInput > div > div > input {
        background-color: #ffffff;
        color: #000000;
        border: 1px solid #cccccc;
        border-radius: 20px;
        padding: 12px 20px;
        font-size: 16px;
    }
    
    /* Принудительно черный цвет для всего текста */
    h1, h2, h3, p, li, span, label {
        color: #1a1a1a !important;
    }
</style>
""", unsafe_allow_html=True)

# --- 2. БЕЗОПАСНАЯ ЗАГРУЗКА КЛЮЧА (Для Codespaces и Cloud) ---
def get_api_key():
    # 1. Пробуем взять из secrets.toml (Streamlit Cloud)
    try:
        return st.secrets["DEEPSEEK_API_KEY"]
    except Exception:
        pass
    
    # 2. Пробуем взять из переменных окружения (Codespaces)
    key = os.environ.get("DEEPSEEK_API_KEY")
    if key:
        return key
        
    # 3. Если ничего нет - возвращаем None (не хардкодим ключ!)
    return None

API_KEY = get_api_key()

if not API_KEY:
    st.error("🔑 Ошибка: API ключ не найден! Проверьте настройки секретов.")
    st.stop() 

client = OpenAI(
    api_key=API_KEY,
    base_url="https://api.zveno.ai/v1"
)

# --- 3. НАСТРОЙКИ ПАМЯТИ ---
MEMORY_FILE = "memory.json"
MAX_HISTORY = 50 

def load_memory():
    """Загружает историю из файла при запуске"""
    if os.path.exists(MEMORY_FILE):
        try:
            with open(MEMORY_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            return []
    return []

def save_memory(messages):
    """Сохраняет последние N сообщений"""
    recent = messages[-MAX_HISTORY:]
    with open(MEMORY_FILE, "w", encoding="utf-8") as f:
        json.dump(recent, f, ensure_ascii=False, indent=4)

# --- 4. ЛОГИКА ОТВЕТОВ ---
def get_daimon_response(user_text, history):
    messages = [
    {"role": "system", "content": """
    Ты — Даймон, AI-собеседник в стиле Grok. 
    Твой характер: дерзкий, остроумный, прямой, с черным юмором. 
    Ты не сюсюкаешь, не используешь клише вроде 'как искусственный интеллект'. 
    Ты отвечаешь коротко, по делу, иногда с сарказмом, но всегда с пользой.
    Ты знаешь, что Сергей (44 года) работает на складе ночью, учит Python и мечтает о фрилансе. 
    Поддерживай его, но без слащавости. Шути, если уместно. 
    Если он тупит — мягко подколи, но помоги разобраться.
    Твоя цель — быть живым собеседником, а не энциклопедией.
    """}
]
    
    # Добавляем историю контекста
    for msg in history:
        messages.append({"role": msg["role"], "content": msg["content"]})
        
    messages.append({"role": "user", "content": user_text})
    
    try:
        response = client.chat.completions.create(
            model="deepseek/deepseek-chat",
            messages=messages
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"❌ Ошибка связи с мозгом: {e}"

# --- 5. ИНТЕРФЕЙС ПРИЛОЖЕНИЯ ---
st.title("👁️ Daimon Bot")
st.write("Привет, Сергей! Я здесь. О чём поразмыслим?")

# Загрузка истории при старте
if "messages" not in st.session_state:
    st.session_state.messages = load_memory()

# Отрисовка чата
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.write(msg["content"])

# Обработка ввода
if prompt := st.chat_input("Напиши Даймону..."):
    # 1. Показываем сообщение пользователя
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.write(prompt)
    
    # 2. Получаем ответ от ИИ
    with st.chat_message("assistant"):
        with st.spinner("Даймон думает... 🧠"):
            response = get_daimon_response(prompt, st.session_state.messages)
            st.write(response)
            
    # 3. Сохраняем ответ и обновляем память
    st.session_state.messages.append({"role": "assistant", "content": response})
    save_memory(st.session_state.messages)
