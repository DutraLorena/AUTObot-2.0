import streamlit as st
import requests
from core.db import init_db, seed_admin_if_needed
from core.auth import login, logout, current_user
from core.services import log_public_query

FIPE_BASE_V1 = "https://parallelum.com.br/fipe/api/v1"
TIPO_MAP = {"Carros": "carros", "Motos": "motos", "Caminhões": "caminhoes"}

def set_style():
    st.set_page_config(page_title="AUTObot", page_icon="🚗", layout="wide")
    st.markdown("""
    <style>
      .stApp {
        background: radial-gradient(1200px 600px at 50% 30%, rgba(255, 208, 0, 0.08), rgba(0,0,0,0) 55%),
                    radial-gradient(1200px 800px at 50% 80%, rgba(0, 160, 255, 0.06), rgba(0,0,0,0) 60%),
                    linear-gradient(180deg, #0b0f14 0%, #070a0e 100%);
        color: #e8eef7;
      }
      section.main > div { padding-top: 18px; }
      .autobot-topbar{display:flex;align-items:center;justify-content:space-between;padding:14px 18px;
        background:rgba(10,14,20,.55);border:1px solid rgba(255,255,255,.06);border-radius:14px;backdrop-filter:blur(10px);}
      .autobot-brand{display:flex;align-items:center;gap:12px;}
      .autobot-logo{width:44px;height:44px;border-radius:12px;background:#ffd000;display:flex;align-items:center;justify-content:center;
        box-shadow:0 10px 24px rgba(255,208,0,.18);color:#111;font-size:22px;}
      .autobot-title{font-weight:800;letter-spacing:.2px;font-size:18px;line-height:1.1;}
      .autobot-sub{font-size:12px;opacity:.75;margin-top:2px;}
      .autobot-btn{padding:10px 14px;border-radius:12px;border:1px solid rgba(255,255,255,.10);
        background:rgba(255,255,255,.04);color:#d7e2f2;font-weight:600;font-size:13px;}
      .autobot-card{max-width:760px;margin:34px auto 0 auto;padding:28px 26px;border-radius:18px;background:rgba(16,21,30,.72);
        border:1px solid rgba(255,255,255,.08);box-shadow:0 18px 60px rgba(0,0,0,.55);backdrop-filter:blur(14px);}
      .autobot-card h1{margin:0;font-size:26px;font-weight:800;text-align:center;}
      .autobot-card p{margin:6px 0 18px 0;text-align:center;opacity:.8;}
      div[data-baseweb="tab-list"]{gap:10px;background:rgba(255,255,255,.04);border:1px solid rgba(255,255,255,.08);
        border-radius:14px;padding:6px;justify-content:center;}
      button[data-baseweb="tab"]{border-radius:12px!important;padding:10px 14px!important;font-weight:700!important;}
      button[aria-selected="true"][data-baseweb="tab"]{background:#ffd000!important;color:#131313!important;}
      label{color:rgba(231,241,255,.75)!important;font-weight:700!important;}
      .stSelectbox > div > div, .stTextInput > div > div{
        background:rgba(255,255,255,.04)!important;border:1px solid rgba(255,255,255,.10)!important;border-radius:12px!important;}
      .stButton > button{width:100%;height:48px;border-radius:14px;background:#ffd000!important;color:#141414!important;font-weight:900!important;
        border:none!important;box-shadow:0 14px 36px rgba(255,208,0,.18);}
      .autobot-result{margin-top:16px;padding:16px;border-radius:14px;border:1px solid rgba(255,255,255,.10);background:rgba(255,255,255,.03);}
      .autobot-foot{text-align:center;margin-top:18px;font-size:12px;opacity:.65;}
      .autobot-mini{max-width:520px;}
    </style>
    """, unsafe_allow_html=True)

def topbar():
    u = current_user()
    right = f"👤 {u['full_name']} • {u['role']}" if u else "🔒 Área Restrita"
    st.markdown(f"""
      <div class="autobot-topbar">
        <div class="autobot-brand">
          <div class="autobot-logo">🚗</div>
          <div>
            <div class="autobot-title">AUTOBOT FIPE</div>
            <div class="autobot-sub">Tabela FIPE Oficial</div>
          </div>
        </div>
        <div><span class="autobot-btn">{right}</span></div>
      </div>
    """, unsafe_allow_html=True)

def http_json(url: str):
    r = requests.get(url, timeout=20)
    r.raise_for_status()
    return r.json()

@st.cache_data(show_spinner=False, ttl=3600)
def marcas(tipo_slug: str):
    return http_json(f"{FIPE_BASE_V1}/{tipo_slug}/marcas")

@st.cache_data(show_spinner=False, ttl=3600)
def modelos(tipo_slug: str, marca_id: str):
    return http_json(f"{FIPE_BASE_V1}/{tipo_slug}/marcas/{marca_id}/modelos")["modelos"]

@st.cache_data(show_spinner=False, ttl=3600)
def anos(tipo_slug: str, marca_id: str, modelo_id: str):
    return http_json(f"{FIPE_BASE_V1}/{tipo_slug}/marcas/{marca_id}/modelos/{modelo_id}/anos")

def valor(tipo_slug: str, marca_id: str, modelo_id: str, ano_id: str):
    return http_json(f"{FIPE_BASE_V1}/{tipo_slug}/marcas/{marca_id}/modelos/{modelo_id}/anos/{ano_id}")

def public_home():
    st.markdown('<div class="autobot-card">', unsafe_allow_html=True)
    st.markdown("<h1>Consulte a Tabela FIPE Oficial</h1>", unsafe_allow_html=True)
    st.markdown("<p>Selecione o tipo de veículo, marca, modelo e ano</p>", unsafe_allow_html=True)

    tabs = st.tabs(["🚗  Carros", "🏍️  Motos", "🚚  Caminhões"])
    for i, label in enumerate(["Carros","Motos","Caminhões"]):
        with tabs[i]:
            tipo_slug = TIPO_MAP[label]
            m = marcas(tipo_slug)
            marca_nome = st.selectbox("MARCA", ["Selecione a marca"] + [x["nome"] for x in m], key=f"{tipo_slug}_marca")
            marca_obj = next((x for x in m if x["nome"] == marca_nome), None)

            if not marca_obj:
                st.selectbox("MODELO", ["Selecione a marca primeiro"], disabled=True, key=f"{tipo_slug}_modelo_disabled")
                st.selectbox("ANO", ["Selecione o modelo primeiro"], disabled=True, key=f"{tipo_slug}_ano_disabled")
                st.button("🔎  CONSULTAR", disabled=True, key=f"{tipo_slug}_btn_dis")
                continue

            mods = modelos(tipo_slug, str(marca_obj["codigo"]))
            modelo_nome = st.selectbox("MODELO", ["Selecione o modelo"] + [x["nome"] for x in mods], key=f"{tipo_slug}_modelo")
            modelo_obj = next((x for x in mods if x["nome"] == modelo_nome), None)

            if not modelo_obj:
                st.selectbox("ANO", ["Selecione o modelo primeiro"], disabled=True, key=f"{tipo_slug}_ano_disabled2")
                if st.button("🔎  CONSULTAR", key=f"{tipo_slug}_btn0"):
                    st.warning("Preencha modelo e ano.")
                continue

            ys = anos(tipo_slug, str(marca_obj["codigo"]), str(modelo_obj["codigo"]))
            ano_nome = st.selectbox("ANO", ["Selecione o ano"] + [x["nome"] for x in ys], key=f"{tipo_slug}_ano")
            ano_obj = next((x for x in ys if x["nome"] == ano_nome), None)

            if st.button("🔎  CONSULTAR", key=f"{tipo_slug}_btn"):
                if not ano_obj:
                    st.warning("Preencha o ano.")
                else:
                    r = valor(tipo_slug, str(marca_obj["codigo"]), str(modelo_obj["codigo"]), str(ano_obj["codigo"]))
                    # log público (requisito)
                    log_public_query(
                        vehicle_type=label,
                        brand=marca_nome,
                        model=modelo_nome,
                        year=ano_nome,
                        fipe_code=r.get("CodigoFipe"),
                        result_value=r.get("Valor"),
                        reference_month=r.get("MesReferencia"),
                    )
                    st.markdown(f"""
                      <div class="autobot-result">
                        <div style="font-weight:900; font-size:18px; margin-bottom:6px;">{r.get("Valor","-")}</div>
                        <div style="opacity:.92; font-weight:800;">{r.get("Marca","-")} • {r.get("Modelo","-")}</div>
                        <div style="opacity:.70; margin-top:4px;">
                          Ano: <b>{r.get("AnoModelo","-")}</b> • Combustível: <b>{r.get("Combustivel","-")}</b> • Código FIPE: <b>{r.get("CodigoFipe","-")}</b>
                        </div>
                        <div style="opacity:.65; margin-top:6px;">Referência: {r.get("MesReferencia","-")}</div>
                      </div>
                    """, unsafe_allow_html=True)

    st.markdown('<div class="autobot-foot">Autora: <b>Lorena Dutra</b> • AUTObot</div>', unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)

def login_box():
    st.markdown('<div class="autobot-card autobot-mini">', unsafe_allow_html=True)
    st.markdown("<h1>Área Restrita</h1>", unsafe_allow_html=True)
    st.markdown("<p>Faça login para acessar o painel</p>", unsafe_allow_html=True)
    u = st.text_input("Usuário")
    p = st.text_input("Senha", type="password")
    if st.button("ENTRAR"):
        if login(u, p):
            st.success("Login ok!")
            st.rerun()
        else:
            st.error("Usuário ou senha inválidos.")
    st.markdown("</div>", unsafe_allow_html=True)

def main():
    init_db()
    seed_admin_if_needed()
    set_style()
    topbar()

    st.sidebar.title("AUTObot")
    if current_user():
        if st.sidebar.button("Sair"):
            logout()
            st.rerun()
        st.sidebar.success("Logado")
        st.sidebar.write("Abra as páginas em **pages/** no menu do Streamlit.")
        public_home()
    else:
        choice = st.sidebar.radio("Navegação", ["Consulta FIPE (Público)", "Login"])
        if choice == "Login":
            login_box()
        else:
            public_home()

if __name__ == "__main__":
    main()
