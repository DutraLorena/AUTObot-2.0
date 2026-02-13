import streamlit as st
from core.auth import require_roles, current_user
from core.db import fetch_all, exec_sql

require_roles("COORDENADOR")

u = current_user()
st.title("Coordenação • Atribuições Semanais")

st.write(f"Região do Coordenador: **{u.get('region') or '-'}**")

week_start = st.date_input("Semana (segunda-feira)", help="Escolha a data de início da semana (segunda).").isoformat()

researchers = fetch_all("SELECT id, full_name FROM users WHERE role='PESQUISADOR' AND active=1 AND (region=? OR ? IS NULL)",
                        (u.get("region"), u.get("region")))
stores = fetch_all("SELECT id, name, city FROM stores WHERE status='APPROVED' AND region=? ORDER BY name", (u.get("region"),))

if not researchers:
    st.warning("Nenhum pesquisador ativo na sua região.")
    st.stop()
if not stores:
    st.warning("Nenhuma loja aprovada na sua região.")
    st.stop()

researcher_name = st.selectbox("Pesquisador", [r["full_name"] for r in researchers])
researcher_id = next(r["id"] for r in researchers if r["full_name"] == researcher_name)

store_labels = [f'{s["name"]} ({s["city"] or "-"})' for s in stores]
selected = st.multiselect("Lojas para pesquisar nesta semana", store_labels)

if st.button("Salvar atribuições"):
    for label in selected:
        s = stores[store_labels.index(label)]
        exec_sql("""
          INSERT OR IGNORE INTO weekly_assignments(week_start_date, coordinator_user_id, researcher_user_id, store_id)
          VALUES(?,?,?,?)
        """, (week_start, u["id"], researcher_id, s["id"]))
    st.success("Atribuições salvas!")

st.divider()
st.subheader("Atribuições cadastradas (minha região)")
rows = fetch_all("""
  SELECT wa.week_start_date, u.full_name as researcher, s.name as store, wa.status, wa.created_at
  FROM weekly_assignments wa
  JOIN users u ON u.id=wa.researcher_user_id
  JOIN stores s ON s.id=wa.store_id
  WHERE wa.coordinator_user_id=?
  ORDER BY wa.week_start_date DESC, researcher, store
""", (u["id"],))
st.dataframe([dict(r) for r in rows], use_container_width=True)
