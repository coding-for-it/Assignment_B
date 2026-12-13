import streamlit as st
import requests

st.set_page_config(
    page_title="SpecWise AI",
    page_icon="💻",
    layout="centered"
)

st.title("💻 SpecWise AI")
st.caption("Know Your Hardware. No Guesswork.")

API_URL = "http://127.0.0.1:8000/ask"

if "messages" not in st.session_state:
    st.session_state.messages = []

# Display previous messages
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.write(message["content"])

# Chat input
question = st.chat_input("Ask about your hardware...")

if question:
    st.session_state.messages.append(
        {"role": "user", "content": question}
    )

    with st.chat_message("user"):
        st.write(question)

    answer = ""

    try:
        response = requests.post(
            API_URL,
            json={"question": question},
            timeout=15
        )

        response.raise_for_status()

        data = response.json()

        if isinstance(data, dict) and "answer" in data:
            answer = data["answer"]
        else:
            answer = (
                "The API returned an unexpected response. "
                "Please check the FastAPI server."
            )

    except requests.exceptions.ConnectionError:
        answer = (
            "Cannot connect to the hardware API. "
            "Please make sure FastAPI is running."
        )

    except requests.exceptions.Timeout:
        answer = "The request timed out. Please try again."

    except requests.exceptions.HTTPError as error:
        answer = f"API error: {error}"

    except ValueError:
        answer = "The API returned invalid JSON."

    except Exception as error:
        answer = f"Unexpected error: {error}"

    st.session_state.messages.append(
        {"role": "assistant", "content": answer}
    )

    with st.chat_message("assistant"):
        st.write(answer)
