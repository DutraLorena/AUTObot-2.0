import bcrypt
import streamlit as st
from core.db import fetch_one

def hash_password(plain: str) -> bytes:
    return bcrypt.hashpw(plain.encode("utf-8"), bcrypt.gensalt())

def verify_password(plain: str, hashed: bytes) -> bool:
    return bcrypt.checkpw(plain.encode("utf-8"), hashed)

def login(username: str, password: str) -> bool:
    row = fetch_one("SELECT * FROM users WHERE username=? AND active=1", (username,))
    if not row:
        return False
    if not verify_password(password, row["password_hash"]):
        return False
    st.session_state["user"] = {
        "id": row["id"],
        "username": row["username"],
        "full_name": row["full_name"],
        "role": row["role"],
        "region": row["region"],
    }
    return True

def logout():
    st.session_state.pop("user", None)

def current_user():
    return st.session_state.get("user")

def require_login():
    if not current_user():
        st.error("Você precisa estar logado.")
        st.stop()

def require_roles(*roles: str):
    require_login()
    u = current_user()
    if u["role"] not in roles:
        st.error("Acesso negado para seu perfil.")
        st.stop()
