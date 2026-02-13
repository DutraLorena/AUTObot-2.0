import streamlit as st
from core.auth import require_roles
from core.db import fetch_all
from core.services import run_monthly_average_batch

require_roles("GERENTE","COORDENADOR","ADMIN")

st.title("Relatórios • Logs e Médias")

tab1, tab2, tab3 = st.tabs(["Consultas públicas (logs)", "Médias mensais", "Rodar batch"])

with tab1:
    st.subheader("Logs de consulta pública")
    rows = fetch_all("SELECT * FROM public_query_logs ORDER BY created_at DESC LIMIT 500")
    st.dataframe([dict(r) for r in rows], use_container_width=True)

with tab2:
    st.subheader("Médias mensais (a partir de pesquisas aprovadas)")
    rows = fetch_all("SELECT * FROM monthly_averages ORDER BY year_month DESC, brand, model LIMIT 1000")
    st.dataframe([dict(r) for r in rows], use_container_width=True)

with tab3:
    st.subheader("Executar batch de média mensal")
    ym = st.text_input("Ano-mês (YYYY-MM)", placeholder="2026-02")
    if st.button("Rodar batch"):
        if not ym or len(ym) != 7 or ym[4] != "-":
            st.error("Informe no formato YYYY-MM.")
        else:
            n = run_monthly_average_batch(ym)
            st.success(f"Batch executado. Linhas calculadas/atualizadas: {n}")
