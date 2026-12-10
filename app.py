import streamlit as st
import pandas as pd
import folium
from folium.plugins import MarkerCluster, Fullscreen
from streamlit_folium import st_folium

# 1. Configuração da Página
st.set_page_config(
    page_title="Dashboard TEA - Grande Rio",
    page_icon="🧩",
    layout="wide",
    initial_sidebar_state="expanded"
)

# CSS customizado para melhorar a aparência dos cards e espaçamentos
st.markdown("""
    <style>
    .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
    }
    div[data-testid="metric-container"] {
        background-color: #f0f4f8;
        border-left: 5px solid #1f77b4;
        padding: 15px;
        border-radius: 8px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.05);
    }
    </style>
""", unsafe_allow_html=True)

# 2. Carregamento de Dados
@st.cache_data
def load_data():
    df = pd.read_csv("cnes_pronto_dashboard.csv")
    # Remove linhas sem coordenadas válidas para evitar erros no mapa
    df = df.dropna(subset=['Latitude', 'Longitude'])
    return df

df = load_data()

# 3. Barra Lateral (Filtros)
with st.sidebar:
    st.image("https://cdn-icons-png.flaticon.com/512/3062/3062634.png", width=60)
    st.title("Filtros de Busca")
    st.markdown("Refine a visualização da rede de atendimento.")
    
    municipios = sorted(df["MUNICIPIO"].dropna().unique().tolist())
    municipio_selecionado = st.multiselect(
        "Selecione o(s) Município(s):",
        options=municipios,
        default=municipios
    )
    
    busca_texto = st.text_input(
        "Buscar por Nome ou Bairro:",
        placeholder="Ex: CAPSi, Tijuca, Centro..."
    )
    
    st.divider()
    agrupar_pontos = st.toggle("Agrupar pontos próximos (Cluster)", value=True)
    st.caption("Fonte dos Dados: CNES / DATASUS")

# Aplicação dos filtros
df_filtrado = df[df["MUNICIPIO"].isin(municipio_selecionado)]

if busca_texto:
    termo = busca_texto.lower()
    df_filtrado = df_filtrado[
        df_filtrado["NOME_FANTASIA"].str.lower().str.contains(termo, na=False) |
        df_filtrado["BAIRRO"].str.lower().str.contains(termo, na=False)
    ]

# 4. Cabeçalho e Métricas (KPIs)
st.title("🗺️ Mapeamento de Centros de Atendimento TEA")
st.markdown("Visualização espacial da rede de suporte e identificação de vazios assistenciais no **Grande Rio**.")

m1, m2, m3 = st.columns(3)
with m1:
    st.metric("Unidades Localizadas", len(df_filtrado))
with m2:
    st.metric("Municípios Selecionados", df_filtrado["MUNICIPIO"].nunique())
with m3:
    bairro_top = df_filtrado["BAIRRO"].mode()[0] if not df_filtrado.empty else "-"
    st.metric("Bairro com Maior Concentração", bairro_top)

st.divider()

# 5. Área Principal: Mapa e Tabela
col1, col2 = st.columns([2.2, 1], gap="large")

with col1:
    st.subheader("Distribuição Espacial")
    
    if df_filtrado.empty:
        st.warning("Nenhum estabelecimento encontrado com os filtros atuais.")
    else:
        # Centraliza o mapa dinamicamente com base nos dados filtrados
        centro_lat = df_filtrado["Latitude"].mean()
        centro_lon = df_filtrado["Longitude"].mean()
        zoom_inicial = 10 if len(municipio_selecionado) > 1 else 12

        # Mapa base limpo (CartoDB Positron)
        mapa = folium.Map(
            location=[centro_lat, centro_lon],
            zoom_start=zoom_inicial,
            tiles="CartoDB positron"
        )
        
        # Adiciona outras opções de visualização no canto superior direito do mapa
        folium.TileLayer("OpenStreetMap", name="Mapa de Ruas").add_to(mapa)
        folium.TileLayer("CartoDB dark_matter", name="Modo Escuro").add_to(mapa)
        Fullscreen().add_to(mapa) # Botão de tela cheia

        # Define se os pontos serão agrupados ou individuais
        container_pontos = MarkerCluster(name="Centros TEA").add_to(mapa) if agrupar_pontos else mapa

        for _, row in df_filtrado.iterrows():
            popup_html = f"""
            <div style="font-family: Arial, sans-serif; width: 220px;">
                <h4 style="margin: 0 0 5px 0; color: #1f77b4;">{row['NOME_FANTASIA']}</h4>
                <p style="margin: 0; font-size: 12px; color: #333;">
                    <b>Endereço:</b> {row['RUA']}<br>
                    <b>Bairro:</b> {row['BAIRRO']}<br>
                    <b>Município:</b> {row['MUNICIPIO']}
                </p>
            </div>
            """
            
            folium.Marker(
                location=[row['Latitude'], row['Longitude']],
                popup=folium.Popup(popup_html, max_width=250),
                tooltip=f"<b>{row['NOME_FANTASIA']}</b> ({row['BAIRRO']})",
                icon=folium.Icon(color="cadetblue", icon="plus-sign")
            ).add_to(container_pontos)

        folium.LayerControl().add_to(mapa)

        # use_container_width=True faz o mapa se ajustar perfeitamente à coluna
        st_folium(mapa, use_container_width=True, height=550, returned_objects=[])

with col2:
    st.subheader("Lista de Unidades")
    
    # Tabela interativa com colunas renomeadas e barra de download
    df_exibicao = df_filtrado[['NOME_FANTASIA', 'BAIRRO', 'MUNICIPIO', 'RUA']].rename(columns={
        'NOME_FANTASIA': 'Estabelecimento',
        'BAIRRO': 'Bairro',
        'MUNICIPIO': 'Município',
        'RUA': 'Endereço'
    })
    
    st.dataframe(
        df_exibicao,
        use_container_width=True,
        height=480,
        hide_index=True
    )
    
    # Botão para exportar os dados filtrados
    csv = df_exibicao.to_csv(index=False).encode('utf-8')
    st.download_button(
        label="📥 Baixar lista filtrada (CSV)",
        data=csv,
        file_name="centros_tea_filtrados.csv",
        mime="text/csv",
        use_container_width=True
    )
