import streamlit as st
from core.auth import require_roles
from core.db import exec_sql, fetch_all
from core.auth import hash_password

require_roles("ADMIN")

st.title("Admin • Usuários")

with st.form("create_user"):
    st.subheader("Cadastrar usuário")
    username = st.text_input("Username (login)")
    full_name = st.text_input("Nome completo")
    role = st.selectbox("Perfil", ["ADMIN","GERENTE","COORDENADOR","PESQUISADOR","LOJISTA"])
    region = st.text_input("Região (para Coordenador/Pesquisador)", placeholder="ex.: Sul, SP-Capital, Norte...")
    pwd = st.text_input("Senha", type="password")
    active = st.checkbox("Ativo", value=True)
    ok = st.form_submit_button("Cadastrar")

if ok:
    if not username or not full_name or not pwd:
        st.error("Preencha username, nome e senha.")
    else:
        exec_sql("""
          INSERT INTO users(username, full_name, role, region, password_hash, active)
          VALUES(?,?,?,?,?,?)
        """, (username, full_name, role, region or None, hash_password(pwd), 1 if active else 0))
        st.success("Usuário cadastrado!")

st.divider()
st.subheader("Lista de usuários")
rows = fetch_all("SELECT id, username, full_name, role, region, active, created_at FROM users ORDER BY created_at DESC")
st.dataframe([dict(r) for r in rows], use_container_width=True)
