import streamlit as st
from core.auth import require_roles, current_user
from core.db import fetch_all
from core.services import approve_store, reject_store, approve_survey, reject_survey

require_roles("COORDENADOR")

u = current_user()
st.title("Coordenação • Aprovações")

tab1, tab2 = st.tabs(["Aprovar lojas", "Aprovar pesquisas"])

with tab1:
    st.subheader("Lojas pendentes (minha região)")
    rows = fetch_all("SELECT * FROM stores WHERE status='PENDING' AND region=? ORDER BY created_at ASC", (u.get("region"),))
    if not rows:
        st.info("Nenhuma loja pendente.")
    else:
        for r in rows:
            with st.expander(f'🏪 {r["name"]} • {r["city"] or "-"}'):
                st.write(dict(r))
                notes = st.text_area("Notas", key=f"store_notes_{r['id']}")
                c1, c2 = st.columns(2)
                if c1.button("✅ Aprovar", key=f"store_ok_{r['id']}"):
                    approve_store(r["id"], u["id"], notes)
                    st.success("Aprovada!")
                    st.rerun()
                if c2.button("❌ Reprovar", key=f"store_no_{r['id']}"):
                    if not notes:
                        st.warning("Informe um motivo nas notas para reprovar.")
                    else:
                        reject_store(r["id"], u["id"], notes)
                        st.success("Reprovada!")
                        st.rerun()

with tab2:
    st.subheader("Pesquisas pendentes (minha região)")
    rows = fetch_all("""
      SELECT s.*, st.name as store_name, u.full_name as researcher_name
      FROM surveys s
      JOIN stores st ON st.id=s.store_id
      JOIN users u ON u.id=s.researcher_user_id
      WHERE s.status='PENDING' AND s.region=?
      ORDER BY s.created_at ASC
    """, (u.get("region"),))
    if not rows:
        st.info("Nenhuma pesquisa pendente.")
    else:
        for r in rows:
            with st.expander(f'📝 Pesquisa #{r["id"]} • {r["store_name"]} • {r["researcher_name"]}'):
                st.write({k: r[k] for k in r.keys() if k not in ["password_hash"]})
                notes = st.text_area("Notas", key=f"survey_notes_{r['id']}")
                c1, c2 = st.columns(2)
                if c1.button("✅ Aprovar", key=f"survey_ok_{r['id']}"):
                    approve_survey(r["id"], u["id"], notes)
                    st.success("Aprovada!")
                    st.rerun()
                if c2.button("❌ Reprovar", key=f"survey_no_{r['id']}"):
                    if not notes:
                        st.warning("Informe um motivo nas notas para reprovar.")
                    else:
                        reject_survey(r["id"], u["id"], notes)
                        st.success("Reprovada!")
                        st.rerun()
