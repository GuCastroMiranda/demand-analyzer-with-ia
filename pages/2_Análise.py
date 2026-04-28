import streamlit as st
import sqlite3
import pandas as pd
import plotly.express as px
from pathlib import Path

# --- CONFIGURAÇÃO DA INTERFACE ---
st.set_page_config(
    page_title="Analytics - Gestão de Demandas",
    page_icon="📊",
    layout="wide"
)

# --- FUNÇÃO PARA CARREGAR OS DADOS ---
@st.cache_data
def load_data(db_file):
    """
    Carrega os dados consolidados para análise de performance.
    """
    if not Path(db_file).exists():
        return pd.DataFrame()
        
    try:
        conn = sqlite3.connect(db_file)
        # Usando nomes de colunas genéricos para o portfólio
        query = """
            SELECT 
                nup AS protocolo, 
                tipologia, 
                situacao, 
                area_sugerida, 
                feedback_ia 
            FROM manifestacoes
        """
        df = pd.read_sql_query(query, conn)
        conn.close()
        return df
    except Exception as e:
        st.error(f"Erro ao carregar indicadores: {e}")
        return pd.DataFrame()

st.title("📊 Dashboard de Performance e Distribuição")

if st.button("Atualizar Indicadores"):
    st.cache_data.clear()
    st.rerun()

st.write("---")

# O banco de dados não vai para o GitHub, então o código deve ser resiliente
DB_FILE = "manifestacoes.db"
df = load_data(DB_FILE)

if df.empty:
    st.info("💡 Os dados para análise serão exibidos aqui assim que o motor de automação processar as primeiras demandas.")
    st.warning("Nota: O banco de dados local (.db) está no .gitignore e não é enviado ao repositório público.")
else:
    # --- MÉTRICAS GERAIS ---
    st.header("📈 Visão Geral da Operação")
    col1, col2 = st.columns(2)

    with col1:
        # --- QUALIDADE DA IA ---
        st.subheader("Performance da Inteligência Artificial")
        # Tratamento para caso o feedback esteja vazio
        df['feedback_ia'] = df['feedback_ia'].fillna('Não avaliado')
        feedback_counts = df['feedback_ia'].value_counts().reset_index()
        feedback_counts.columns = ['status', 'total']
        
        fig_feedback = px.pie(
            feedback_counts,
            values='total',
            names='status',
            hole=0.4,
            color='status',
            color_discrete_map={
                'Análise Útil': '#2ca02c',
                'IA Errou': '#d62728',
                'Não avaliado': '#7f7f7f'
            }
        )
        fig_feedback.update_traces(textinfo='percent+label')
        st.plotly_chart(fig_feedback, use_container_width=True)

    with col2:
        # --- DISTRIBUIÇÃO POR STATUS ---
        st.subheader("Status das Solicitações")
        status_counts = df['situacao'].value_counts().reset_index()
        status_counts.columns = ['situacao', 'total']
        
        fig_situacao = px.pie(
            status_counts,
            values='total',
            names='situacao',
            color_discrete_sequence=px.colors.qualitative.Safe
        )
        fig_situacao.update_traces(textinfo='percent+label')
        st.plotly_chart(fig_situacao, use_container_width=True)

    st.markdown("---")

    # --- ANÁLISE DE VOLUMETRIA POR ÁREA ---
    st.header("📋 Distribuição por Áreas Responsáveis")
    
    # Limpeza de dados para o gráfico
    df_areas = df.dropna(subset=['area_sugerida'])
    erros_ia = ['ERRO', 'Falha na Análise', '', 'Falha na Extração', 'Falha na Busca Web']
    df_areas = df_areas[~df_areas['area_sugerida'].isin(erros_ia)]

    if not df_areas.empty:
        # Em vez de filtrar por secretarias fixas, mostramos o Top 10 áreas
        area_counts = df_areas['area_sugerida'].value_counts().reset_index().head(10)
        area_counts.columns = ['area', 'quantidade']

        fig_volume = px.bar(
            area_counts,
            x='quantidade',
            y='area',
            orientation='h',
            title='Top 10 Áreas com Maior Volume de Demandas',
            labels={'area': 'Área Destinatária', 'quantidade': 'Total de Demandas'},
            color='quantidade',
            color_continuous_scale='Blues',
            text_auto=True
        )
        fig_volume.update_layout(yaxis={'categoryorder':'total ascending'})
        st.plotly_chart(fig_volume, use_container_width=True)
    else:
        st.warning("Aguardando processamento de áreas pela IA para gerar volumetria.")

st.write("---")
st.caption("Dashboard gerado automaticamente com base nos dados processados pelo Gemini AI.")