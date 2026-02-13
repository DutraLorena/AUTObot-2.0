import streamlit as st
from core.auth import require_roles, current_user
from core.db import exec_sql, fetch_all

require_roles("LOJISTA","PESQUISADOR")  # pesquisador pode sugerir loja também

u = current_user()
st.title("Lojas • Cadastro")

st.info("Lojas cadastradas ficam PENDENTES até aprovação do Coordenador da região.")

with st.form("store_form"):
    name = st.text_input("Nome da loja")
    region = st.text_input("Região", value=u.get("region") or "")
    city = st.text_input("Cidade")
    address = st.text_input("Endereço")
    ok = st.form_submit_button("Enviar para aprovação")

if ok:
    if not name or not region:
        st.error("Informe nome e região.")
    else:
        exec_sql("""
          INSERT INTO stores(name, region, city, address, created_by_user_id, status)
          VALUES(?,?,?,?,?, 'PENDING')
        """, (name, region, city or None, address or None, u["id"]))
        st.success("Loja enviada para aprovação!")

st.divider()
st.subheader("Minhas lojas (e status)")
rows = fetch_all("""
  SELECT * FROM stores
  WHERE created_by_user_id=?
  ORDER BY created_at DESC
""", (u["id"],))
st.dataframe([dict(r) for r in rows], use_container_width=True)
