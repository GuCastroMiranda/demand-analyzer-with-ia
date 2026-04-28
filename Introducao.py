import streamlit as st

st.set_page_config(
    page_title="Introdução - Assistente Inteligente de Ouvidoria",
    page_icon="🏠",
    layout="wide",
)

st.title("🤖 Sistema de Triagem e Análise Inteligente de Demandas")

st.markdown("""
**Seja bem-vindo(a) ao seu novo painel de gestão de demandas.**

Esta ferramenta foi desenvolvida para otimizar fluxos de atendimento ao cidadão/cliente, utilizando **Inteligência Artificial (IA)** de ponta para automatizar a triagem e a sugestão de respostas de manifestações recebidas em plataformas oficiais.

O objetivo é simples: **aumentar a produtividade** ao automatizar tarefas repetitivas e permitir que a equipe foque na análise de casos complexos e na garantia de um serviço de excelência.
""")

st.write("---")

# Seção: Como Funciona?
with st.container(border=True):
    st.header("⚙️ Processo de Automação e Inteligência")
    st.markdown("""
    O sistema combina uma engine de automação (Web Scraping) com a inteligência do modelo de linguagem de larga escala (LLM) **Gemini**.
    """)

    st.markdown("#### 1. Extração Inteligente de Dados")
    st.markdown("""
    - O motor de automação (`analise.py`) interage com o portal de atendimento de forma segura.
    - Ele percorre a lista de solicitações pendentes e extrai informações cruciais para a análise:
        - O **texto completo** da demanda.
        - O **identificador único** (Protocolo) para rastreabilidade.
        - O **nome do solicitante**, permitindo uma comunicação personalizada e humanizada.
    - O sistema é resiliente, utilizando técnicas de *retry* e tratamento de exceções para lidar com instabilidades do portal alvo.
    """)

    st.markdown("#### 2. Análise e Sugestão via GenAI")
    st.markdown("""
    - O texto é processado pelo **modelo Gemini**, configurado com instruções de negócio específicas para análise de contexto.
    - **Busca Ativa (Function Calling)**: Caso a IA necessite de informações complementares sobre normas ou competências, ela realiza automaticamente pesquisas em bases oficiais para garantir precisão técnica.
    - O sistema gera um output estruturado contendo:
        - **Classificação por Área**: Sugestão do setor responsável pelo tratamento.
        - **Minuta de Resposta**: Texto base elaborado com linguagem cidadã e saudação personalizada.
        - **Sumarização**: Resumo executivo da demanda para leitura rápida.
    """)

    st.markdown("#### 3. Persistência e Monitoramento")
    st.markdown("""
    - Todos os dados (originais e gerados pela IA) são armazenados em um **banco de dados relacional local** (`manifestacoes.db`).
    - Este painel interativo consome os dados em tempo real, permitindo que a equipe acompanhe o processamento e valide as sugestões da IA instantaneamente.
    """)

st.write("") # Espaçamento

# Seção: Navegando pelo Painel
with st.container(border=True):
    st.header("🗺️ Guia de Navegação")
    st.markdown("""
    Utilize o menu lateral para explorar as funcionalidades:

    - **🏠 Introdução:** Visão geral do fluxo e arquitetura do sistema.
    - **1️⃣ Visualizador:** Módulo de operação. Permite revisar as análises, copiar respostas sugeridas e validar os encaminhamentos.
    - **2️⃣ Análise:** Painel gerencial com indicadores de distribuição de demandas e métricas de eficiência.
    """)

st.info("""
**Como Iniciar o Processo?**
1. Certifique-se de que o sistema alvo está acessível no navegador.
2. Execute o motor de processamento (`analise.py`).
3. Acompanhe a evolução do banco de dados através deste painel nas abas laterais.
""", icon="💡")

st.write("---")

# Seção: Créditos
with st.container(border=True):
    st.markdown("""
    <div style="text-align:center;">
        <p><b>Projeto de Automação e Inteligência Artificial</b></p>
        <p>Desenvolvedor: Gustavo de Castro Miranda</p>
        <p>Status: Protótipo Funcional / Portfólio</p>
    </div>
    """, unsafe_allow_html=True)