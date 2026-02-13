import streamlit as st
from core.auth import require_roles, current_user
from core.db import fetch_all, exec_sql, fetch_one

require_roles("PESQUISADOR")

u = current_user()
st.title("Pesquisador • Pesquisas")

stores = fetch_all("""
  SELECT s.id, s.name, s.city
  FROM stores s
  WHERE s.status='APPROVED' AND s.region=?
  ORDER BY s.name
""", (u.get("region"),))

if not stores:
    st.warning("Nenhuma loja aprovada na sua região.")
    st.stop()

store_label = st.selectbox("Loja", [f'{s["name"]} ({s["city"] or "-"})' for s in stores])
store_id = stores[[f'{s["name"]} ({s["city"] or "-"})' for s in stores].index(store_label)]["id"]

if st.button("Iniciar nova pesquisa"):
    exec_sql("""
      INSERT INTO surveys(store_id, researcher_user_id, region)
      VALUES(?,?,?)
    """, (store_id, u["id"], u.get("region") or ""))
    st.success("Pesquisa criada (status PENDENTE). Atualize e adicione itens abaixo.")
    st.rerun()

surveys = fetch_all("""
  SELECT s.id, s.survey_date, st.name as store, s.status, s.created_at
  FROM surveys s
  JOIN stores st ON st.id=s.store_id
  WHERE s.researcher_user_id=?
  ORDER BY s.created_at DESC
""", (u["id"],))

st.subheader("Minhas pesquisas")
st.dataframe([dict(r) for r in surveys], use_container_width=True)

st.divider()
st.subheader("Adicionar itens em uma pesquisa")

if not surveys:
    st.info("Crie uma pesquisa para adicionar veículos.")
    st.stop()

survey_id = st.selectbox("Selecione a pesquisa", [r["id"] for r in surveys])

survey = fetch_one("SELECT * FROM surveys WHERE id=?", (survey_id,))
if survey["status"] != "PENDING":
    st.warning("Somente pesquisas PENDENTES podem receber itens.")
    st.stop()

with st.form("add_item"):
    brand = st.text_input("Marca")
    model = st.text_input("Modelo")
    price = st.number_input("Preço", min_value=0.0, step=100.0)
    year_model = st.number_input("Ano-modelo", min_value=1900, max_value=2100, step=1, value=2020)
    year_fab = st.number_input("Ano-fabricação", min_value=1900, max_value=2100, step=1, value=2019)
    optional = st.text_area("Opcionais (texto livre)")
    notes = st.text_area("Observações")
    ok = st.form_submit_button("Adicionar veículo")

if ok:
    if not brand or not model or price <= 0:
        st.error("Preencha marca, modelo e preço (>0).")
    else:
        exec_sql("""
          INSERT INTO survey_items(survey_id, brand, model, price, year_model, year_fabrication, optional_features, notes)
          VALUES(?,?,?,?,?,?,?,?)
        """, (survey_id, brand, model, float(price), int(year_model), int(year_fab), optional, notes))
        st.success("Item adicionado!")

items = fetch_all("SELECT * FROM survey_items WHERE survey_id=? ORDER BY created_at DESC", (survey_id,))
st.write("Itens desta pesquisa:")
st.dataframe([dict(x) for x in items], use_container_width=True)
