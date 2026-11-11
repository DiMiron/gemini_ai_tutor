import streamlit as st
from google import genai
from google.genai import errors

from database import (
    init_db,
    create_chat,
    get_chats,
    get_messages,
    save_message
)

from gemini_service import (
    ask_tutor,
    TutorQuotaError,
    TutorAPIError
)


st.set_page_config(
    page_title="AI Tutor",
    page_icon="🎓",
    layout="wide"
)

init_db()

st.title("🎓 AI Tutor")
st.caption(
    "Твій персональний український AI-репетитор"
)


# Ініціалізація активного чату
if "chat_id" not in st.session_state:
    st.session_state.chat_id = None


# Бічна панель
with st.sidebar:

    st.header("📚 Навчання")

    if st.button("➕ Нова розмова", use_container_width=True):

        st.session_state.chat_id = create_chat()
        st.rerun()

    chats = get_chats()

    chat_ids = [chat["id"] for chat in chats]

    if not chats:
        st.session_state.chat_id = create_chat()
        st.rerun()

    if st.session_state.chat_id not in chat_ids:
        st.session_state.chat_id = chat_ids[0]

    selected_chat = st.selectbox(
        "Історія розмов",
        options=chat_ids,
        index=chat_ids.index(st.session_state.chat_id),
        format_func=lambda x: next(
            chat["title"] for chat in chats
            if chat["id"] == x
        )
    )

    st.session_state.chat_id = selected_chat

    st.divider()

    st.markdown("### 💡 Теми навчання")

    topics = [
        "Python для початківців",
        "Змінні та типи даних",
        "Функції Python",
        "ООП",
        "Django",
        "FastAPI",
        "Штучний інтелект",
        "Робота з API"
    ]

    for topic in topics:
        if st.button(topic, use_container_width=True):
            st.session_state.suggested_question = (
                f"Навчи мене теми: {topic}. "
                "Поясни простими словами та наведи приклад."
            )


# Відображення історії
chat_id = st.session_state.chat_id

messages = get_messages(chat_id)

for message in messages:

    role = message["role"]

    with st.chat_message(role):
        st.markdown(message["content"])


# Отримання запитання
suggested = st.session_state.pop(
    "suggested_question", None
)

question = st.chat_input(
    "Напиши своє запитання..."
)

if suggested:
    question = suggested


if question:

    # Беремо попередню історію
    history = get_messages(chat_id)

    # Зберігаємо запитання
    save_message(
        chat_id,
        "user",
        question
    )

    try:

        with st.spinner("AI Tutor готує відповідь..."):

            answer, from_cache = ask_tutor(
                question,
                history
            )

        save_message(
            chat_id,
            "assistant",
            answer
        )

        if from_cache:
            st.toast("Відповідь отримано з кешу")

        st.rerun()

    except TutorQuotaError as error:

        st.warning(f"⚠️ {error}")

    except TutorAPIError as error:

        st.error(f"❌ {error}")


    except Exception as error:

        st.error(f"Помилка: {type(error).__name__}: {error}")
