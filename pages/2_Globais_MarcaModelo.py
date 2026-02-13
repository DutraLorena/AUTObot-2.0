import streamlit as st
from core.auth import require_roles
from core.db import exec_sql, fetch_all, fetch_one

require_roles("GERENTE")

st.title("Gerência • Marca/Modelo e Dados Globais")

tab1, tab2 = st.tabs(["Marca/Modelo", "Globais"])

with tab1:
    st.subheader("Cadastrar marca")
    brand = st.text_input("Marca")
    if st.button("Adicionar marca"):
        if brand:
            exec_sql("INSERT OR IGNORE INTO brands(name) VALUES(?)", (brand.strip(),))
            st.success("Marca salva.")
        else:
            st.warning("Informe a marca.")

    brands = fetch_all("SELECT * FROM brands ORDER BY name")
    brand_name = st.selectbox("Selecione uma marca", ["-"] + [b["name"] for b in brands])

    st.subheader("Cadastrar modelo")
    model = st.text_input("Modelo")
    if st.button("Adicionar modelo"):
        if brand_name == "-" or not model:
            st.warning("Selecione uma marca e informe o modelo.")
        else:
            b = fetch_one("SELECT id FROM brands WHERE name=?", (brand_name,))
            exec_sql("INSERT OR IGNORE INTO models(brand_id, name) VALUES(?,?)", (b["id"], model.strip()))
            st.success("Modelo salvo.")

    st.divider()
    st.write("Marcas:")
    st.dataframe([dict(b) for b in brands], use_container_width=True)
    st.write("Modelos:")
    ms = fetch_all("""
        SELECT m.id, b.name as brand, m.name as model
        FROM models m JOIN brands b ON b.id=m.brand_id
        ORDER BY b.name, m.name
    """)
    st.dataframe([dict(x) for x in ms], use_container_width=True)

with tab2:
    st.subheader("Dados globais (key/value)")
    key = st.text_input("Chave", placeholder="ex.: parametro_x")
    value = st.text_input("Valor", placeholder="ex.: 10")
    if st.button("Salvar global"):
        if key and value:
            exec_sql("""
              INSERT INTO globals(key, value) VALUES(?,?)
              ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=datetime('now')
            """, (key.strip(), value.strip()))
            st.success("Global salvo.")
        else:
            st.warning("Preencha chave e valor.")

    gl = fetch_all("SELECT * FROM globals ORDER BY updated_at DESC")
    st.dataframe([dict(x) for x in gl], use_container_width=True)
