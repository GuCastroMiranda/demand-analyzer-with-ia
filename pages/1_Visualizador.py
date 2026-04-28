import streamlit as st
import sqlite3
import pandas as pd
import math
from pathlib import Path
from st_copy_to_clipboard import st_copy_to_clipboard

# =====================================================================
# CONFIGURAÇÕES E SETUP DO BANCO
# =====================================================================

DB_FILE = "manifestacoes.db"

def setup_database():
    """Garante a integridade do banco de dados e as colunas necessárias para a IA."""
    if not Path(DB_FILE).exists():
        return
        
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    try:
        cursor.execute("PRAGMA table_info(manifestacoes)")
        columns = [info[1] for info in cursor.fetchall()]
        
        # Colunas de suporte à IA (caso não existam)
        novas_colunas = {
            'area_sugerida': 'TEXT',
            'resposta_sugerida': 'TEXT',
            'resumo_manifestacao': 'TEXT',
            'feedback_ia': 'TEXT DEFAULT "Não avaliado"',
            'feedback_comment': 'TEXT',
            'analista_responsavel': 'TEXT'
        }
        
        for col, tipo in novas_colunas.items():
            if col not in columns:
                cursor.execute(f'ALTER TABLE manifestacoes ADD COLUMN {col} {tipo}')
        
        conn.commit()
    except Exception as e:
        st.error(f"Erro na configuração do banco: {e}")
    finally:
        conn.close()

def update_feedback_and_comment(protocolo, feedback, comment):
    """Atualiza a avaliação da IA no banco de dados."""
    try:
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()
        if feedback != "IA Errou":
            comment = ""
        cursor.execute("UPDATE manifestacoes SET feedback_ia = ?, feedback_comment = ? WHERE nup = ?", (feedback, comment, protocolo))
        conn.commit()
        st.cache_data.clear()
    except Exception as e:
        st.error(f"Erro ao salvar feedback: {e}")
    finally:
        conn.close()

@st.cache_data
def load_data():
    """Carrega as demandas processadas."""
    if not Path(DB_FILE).exists():
        return pd.DataFrame()
        
    try:
        conn = sqlite3.connect(DB_FILE)
        # Selecionamos os dados renomeando nup para protocolo para fins de interface
        query = """
            SELECT 
                nup AS protocolo, 
                tipologia, 
                situacao, 
                conteudo_completo, 
                area_sugerida, 
                resposta_sugerida, 
                resumo_manifestacao, 
                feedback_ia, 
                feedback_comment 
            FROM manifestacoes 
            ORDER BY nup DESC
        """
        df = pd.read_sql_query(query, conn)
        conn.close()
        return df
    except Exception as e:
        st.error(f"Erro ao carregar dados: {e}")
        return pd.DataFrame()

# =====================================================================
# INTERFACE STREAMLIT
# =====================================================================

st.set_page_config(page_title="Visualizador de Demandas", page_icon="🔍", layout="wide")
st.title("🔍 Gestão e Validação de Demandas (IA)")

# Estilização básica
st.markdown("""
<style>
.stButton > button { font-size: 0.8em; }
.stInfo { font-size: 0.9em; }
</style>
""", unsafe_allow_html=True)

setup_database()

if st.button("Recarregar Base de Dados"):
    st.cache_data.clear()
    st.rerun()

df = load_data()

# --- ÁREA DE FILTROS ---
st.write("---")
col_f1, col_f2 = st.columns([1, 2])

with col_f1:
    feedback_filter = st.radio(
        "Status da Avaliação:",
        ("Todos", "Não avaliado", "Análise Útil", "IA Errou"),
        horizontal=True
    )

with col_f2:
    search_query = st.text_input("Buscar por Protocolo ou Palavras-chave:", "")

if not df.empty:
    # Lógica de Filtro
    df_filtered = df.copy()
    if feedback_filter != "Todos":
        df_filtered = df_filtered[df_filtered['feedback_ia'] == feedback_filter]
    
    if search_query:
        df_filtered = df_filtered[
            df_filtered['protocolo'].str.contains(search_query, case=False, na=False) |
            df_filtered['conteudo_completo'].str.contains(search_query, case=False, na=False)
        ]

    total_rows = len(df_filtered)
    st.write(f"Exibindo **{total_rows}** registros encontrados.")

    # Paginação
    rows_per_page = 10
    total_pages = math.ceil(total_rows / rows_per_page)
    if 'page_number' not in st.session_state: st.session_state.page_number = 1
    
    start_idx = (st.session_state.page_number - 1) * rows_per_page
    df_paginated = df_filtered.iloc[start_idx : start_idx + rows_per_page]

    # --- LISTAGEM DE CARDS ---
    for _, row in df_paginated.iterrows():
        with st.expander(f"📄 Protocolo: {row['protocolo']} | {row['situacao']}"):
            c1, c2 = st.columns([3, 1])
            
            with c1:
                st.markdown("**Conteúdo Original:**")
                st.info(row['conteudo_completo'])
                
                st.markdown("---")
                if pd.notna(row['area_sugerida']) and row['area_sugerida']:
                    st.success(f"🎯 **Área Sugerida pela IA:** {row['area_sugerida']}")
                    st.markdown("**Minuta de Resposta Sugerida:**")
                    st.code(row['resposta_sugerida'], language=None)
                    st_copy_to_clipboard(row['resposta_sugerida'], "Copiar Resposta")
                else:
                    st.warning("Este registro ainda não possui análise da IA disponível.")

            with c2:
                st.markdown("**Avaliação da IA**")
                options = ["Não avaliado", "Análise Útil", "IA Errou"]
                current_idx = options.index(row['feedback_ia']) if row['feedback_ia'] in options else 0
                
                new_feedback = st.radio("Resultado:", options, index=current_idx, key=f"f_{row['protocolo']}")
                
                new_comment = row['feedback_comment'] if pd.notna(row['feedback_comment']) else ""
                if new_feedback == "IA Errou":
                    new_comment = st.text_area("Descreva o erro:", value=new_comment, key=f"c_{row['protocolo']}")

                if new_feedback != row['feedback_ia'] or (new_feedback == "IA Errou" and new_comment != row['feedback_comment']):
                    update_feedback_and_comment(row['protocolo'], new_feedback, new_comment)
                    st.rerun()

    # Controles de Paginação
    if total_pages > 1:
        st.write("---")
        cp1, cp2, cp3 = st.columns([1, 2, 1])
        with cp1:
            if st.button("⬅️ Anterior") and st.session_state.page_number > 1:
                st.session_state.page_number -= 1
                st.rerun()
        with cp2:
            st.write(f"Página {st.session_state.page_number} de {total_pages}")
        with cp3:
            if st.button("Próxima ➡️") and st.session_state.page_number < total_pages:
                st.session_state.page_number += 1
                st.rerun()

else:
    st.info("💡 Nenhuma demanda encontrada no banco de dados local.")
    st.markdown("""
    **Como popular esta lista:**
    1. Configure suas credenciais no arquivo `.env`.
    2. Execute o motor de automação: `python analise.py`.
    3. Os dados processados aparecerão aqui automaticamente.
    """)

st.write("---")
st.caption("Sistema de Monitoramento de IA | Desenvolvido por Gustavo Miranda")