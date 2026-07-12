from __future__ import annotations

import os

import streamlit as st

from database.connection import session_scope
from database.initialization import initialize_database
from pages.add_expense import render_add_expense
from pages.dashboard import render_dashboard
from pages.group_details import render_group_details
from pages.groups import render_groups
from pages.receipt_scanner import render_receipt_scanner
from pages.settlements import render_settlements
from pages.transaction_history import render_transaction_history
from services import auth_service
from utils.session_manager import current_user, init_state, set_user


st.set_page_config(page_title="Splitwise Streamlit", page_icon="INR", layout="wide")
init_state()


def render_login() -> None:
    st.title("Splitwise OCR")
    st.write("Track shared expenses, scan receipts, and simplify who owes whom.")
    with session_scope() as session:
        try:
            user = auth_service.consume_google_callback(session)
            if user:
                set_user(user)
                st.rerun()
        except Exception as exc:
            st.error(str(exc))

    if auth_service.oauth_configured():
        st.link_button("Continue with Google", auth_service.google_login_url(), type="primary")
    else:
        st.warning("Google OAuth is not configured. Add the values from `.env.example`.")

    if os.getenv("ALLOW_DEV_LOGIN", "").lower() == "true":
        with st.expander("Local development login"):
            with st.form("dev_login"):
                email = st.text_input("Email")
                name = st.text_input("Name", value="Local User")
                if st.form_submit_button("Use local demo user"):
                    with session_scope() as session:
                        set_user(auth_service.dev_login(session, email, name))
                    st.rerun()


def sidebar() -> str:
    user = current_user()
    with st.sidebar:
        st.header("Splitwise OCR")
        st.caption(f"Signed in as {user['name']}")
        page = st.radio(
            "Navigation",
            [
                "Dashboard",
                "Groups",
                "Group Details",
                "Add Expense",
                "Receipt Scanner",
                "Settlements",
                "Transaction History",
            ],
            label_visibility="collapsed",
        )
        if st.button("Log out"):
            set_user(None)
            st.session_state["current_group_id"] = None
            st.rerun()
    return page


def render_startup_error(error: Exception) -> None:
    st.title("Splitwise OCR")
    st.error(str(error))
    st.write("Check `splitwise-streamlit/.env`, then restart Streamlit.")
    st.code(
        "DATABASE_URL=postgresql+psycopg://postgres:password@localhost:5432/splitwise\n"
        "GOOGLE_REDIRECT_URI=http://localhost:8501",
        language="dotenv",
    )


def main() -> None:
    try:
        initialize_database()
    except Exception as exc:
        render_startup_error(exc)
        return

    if not current_user():
        render_login()
        return

    page = sidebar()
    if page == "Dashboard":
        render_dashboard()
    elif page == "Groups":
        render_groups()
    elif page == "Group Details":
        render_group_details()
    elif page == "Add Expense":
        render_add_expense()
    elif page == "Receipt Scanner":
        render_receipt_scanner()
    elif page == "Settlements":
        render_settlements()
    else:
        render_transaction_history()


if __name__ == "__main__":
    main()
