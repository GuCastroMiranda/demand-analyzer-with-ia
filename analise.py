# =====================================================================
# ANALISADOR INTELIGENTE DE DEMANDAS
# Descrição: Automação de triagem e análise de manifestações via IA.
# Desenvolvido por: Gustavo de Castro Miranda
# =====================================================================

import os
import json
import requests
import sqlite3
import time
import re
from pathlib import Path
from dotenv import load_dotenv
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    TimeoutException,
    NoSuchElementException,
    WebDriverException,
    StaleElementReferenceException,
)
import vertexai
from vertexai.generative_models import GenerativeModel, Tool, FunctionDeclaration

# --- Configuração de Caminhos Relativos ---
BASE_DIR = Path(__file__).parent
LOGS_DIR = BASE_DIR / "logs_debug"
LOGS_DIR.mkdir(exist_ok=True)  # Cria a pasta de logs se ela não existir

# =====================================================================
# CACHE E UTILITÁRIOS
# =====================================================================
_cache = {}

def carregar_prompt(nome_arquivo):
    if nome_arquivo in _cache:
        return _cache[nome_arquivo]
    try:
        with open(nome_arquivo, "r", encoding="utf-8") as f:
            prompt = f.read()
        _cache[nome_arquivo] = prompt
        return prompt
    except FileNotFoundError:
        print(f"  - ERRO CRÍTICO: Arquivo '{nome_arquivo}' não encontrado.")
        return None

# =====================================================================
# INTELIGÊNCIA ARTIFICIAL (VERTEX AI + GEMINI)
# =====================================================================

def executar_busca_web(query: str):
    print(f"  -> IA solicitou busca: '{query}'")
    api_key = os.getenv("GOOGLE_SEARCH_API_KEY")
    search_engine_id = os.getenv("CUSTOM_SEARCH_ENGINE_ID")

    if not api_key or not search_engine_id:
        return {"status": "erro de configuração de API de busca"}

    url = "https://www.googleapis.com/customsearch/v1"
    params = {"q": query, "key": api_key, "cx": search_engine_id, "num": 5}

    try:
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()
        links = [item["link"] for item in data.get("items", [])]
        if not links: return {"status": "sem resultados"}
        return {"resultados": "\n".join(f"- {link}" for link in links)}
    except Exception as e:
        return {"status": f"erro na busca: {e}"}

def inicializar_modelo_gemini():
    if 'gemini_model' in _cache: return _cache['gemini_model']
    prompt_sistema = carregar_prompt('prompt-sistema.txt')
    if not prompt_sistema: return None

    try:
        vertexai.init(project=os.getenv("GCP_PROJECT_ID"), location=os.getenv("GCP_LOCATION", "us-central1"))
        
        search_tool = Tool.from_function_declarations([
            FunctionDeclaration(
                name="search",
                description="Busca órgãos ou áreas competentes em sites governamentais (gov.br).",
                parameters={
                    "type": "OBJECT",
                    "properties": {"query": {"type": "STRING", "description": "Termo de busca"}},
                    "required": ["query"]
                }
            )
        ])
        
        model = GenerativeModel('gemini-1.5-flash', system_instruction=prompt_sistema, tools=[search_tool])
        _cache['gemini_model'] = model
        print("  - Modelo Gemini inicializado com sucesso.")
        return model
    except Exception as e:
        print(f"  - ERRO Vertex AI: {e}"); return None

def analisar_manifestacao_com_gemini(texto_manifestacao, nome_cidadao="Cidadão(ã)"):
    model = inicializar_modelo_gemini()
    prompt_tarefa = carregar_prompt("prompt-tarefa.txt")
    if not model or not prompt_tarefa: return {"area_sugerida": "Erro_Config"}

    prompt_final = prompt_tarefa.replace("[TEXTO_DA_MANIFESTACAO]", texto_manifestacao)
    max_tentativas = 5
    espera_inicial = 10

    for tentativa in range(max_tentativas):
        try:
            chat = model.start_chat()
            response = chat.send_message(prompt_final, generation_config={"temperature": 0.1})
            
            while response.candidates and response.candidates[0].content.parts[0].function_call:
                fc = response.candidates[0].content.parts[0].function_call
                search_results = executar_busca_web(fc.args.get("query", ""))
                response = chat.send_message(json.dumps(search_results))
            
            match = re.search(r"```json\s*(\{.*?\})\s*```", response.text, re.DOTALL)
            dados = json.loads(match.group(1) if match else response.text)
            
            corpo_resposta = dados.get("corpo_da_resposta", "").replace("Prezado(a) cidadão(ã),", f"Olá {nome_cidadao},")
            
            # --- Generalização da Assinatura ---
            nome_orgao = os.getenv("NOME_ORGAO", "Ouvidoria Geral")
            assinatura = f"\n\nAtenciosamente,\n{nome_orgao}"

            return {
                "area_sugerida": dados.get("orgao_responsavel", "Falha na Extração"),
                "resposta_sugerida": corpo_resposta.strip() + assinatura,
                "resumo_manifestacao": "Análise realizada via Gemini"
            }
        except Exception as e:
            if "429" in str(e): time.sleep(espera_inicial * (2 ** tentativa))
            else: break
    return {"area_sugerida": "Falha na Análise"}

# =====================================================================
# CÓDIGO DO SCRAPER (SELENIUM)
# =====================================================================

load_dotenv()
options = webdriver.ChromeOptions()
options.add_experimental_option("debuggerAddress", "127.0.0.1:9222")
driver = webdriver.Chrome(options=options)
wait = WebDriverWait(driver, 15)

conn = sqlite3.connect('manifestacoes.db')
cursor = conn.cursor()
cursor.execute('''CREATE TABLE IF NOT EXISTS manifestacoes (
    nup TEXT PRIMARY KEY, tipologia TEXT, situacao TEXT, conteudo_completo TEXT,
    area_sugerida TEXT, resposta_sugerida TEXT, resumo_manifestacao TEXT
)''')
conn.commit()

def clicar_botao_sem_interceptar(driver, wait, elemento, seletor_carregamento=None):
    wait.until(EC.element_to_be_clickable(elemento))
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", elemento)
    time.sleep(0.3)
    if seletor_carregamento: wait.until(EC.invisibility_of_element_located(seletor_carregamento))
    elemento.click()

print("--- INICIANDO PROCESSO DE AUTOMAÇÃO ---")

try:
    driver.maximize_window()
    wait.until(EC.presence_of_element_located((By.XPATH, "XPATH_de_onde_esta_as_demandas")))

    while True:
        try:
            ref_pag = wait.until(EC.presence_of_element_located((By.ID, "ID_Salvando_primeiro_protocolo_para_referencia")))
        except: break

        i = 0
        while True:
            try:
                nup_elem = driver.find_element(By.ID, f"ID_Extraindo_numero_protocolo{i}")
                nup = nup_elem.text.strip()
                
                cursor.execute("SELECT nup FROM manifestacoes WHERE nup = ?", (nup,))
                if cursor.fetchone(): i += 1; continue

                print(f"\nProcessando NUP: {nup}")
                
                for tentativa in range(1, 4):
                    try:
                        tipologia = driver.find_element(By.ID, f"ID_Extraindo_tipologia{i}").text.strip()
                        situacao = driver.find_element(By.ID, f"ID_Extraindo_situacao_demanda{i}").text.strip()
                        btn_detalhe = driver.find_element(By.ID, f"ID_Extraindo_detalhes_demanda{i}")
                        
                        aba_original = driver.current_window_handle
                        janelas_antes = driver.window_handles
                        clicar_botao_sem_interceptar(driver, wait, btn_detalhe, (By.ID, "ID_Click_detalhes"))

                        wait.until(lambda d: len(d.window_handles) > len(janelas_antes))
                        driver.switch_to.window(driver.window_handles[-1])

                        # Captura de Texto
                        wait.until(EC.presence_of_element_located((By.XPATH, "XPATH_Procura_por_teor_manifestacao")))
                        texto_id = "ID_Extrai_texto_manifestaao"
                        texto_manifestacao = driver.find_element(By.ID, texto_id).text.strip()

                        # Extração do Nome
                        nome_cidadao = "Cidadão(ã)"
                        try:
                            driver.find_element(By.XPATH, "XPATH_manifestante").click()
                            nome_raw = wait.until(EC.visibility_of_element_located((By.XPATH, "XPATH_nome"))).text
                            nome_cidadao = nome_raw.split()[0].lower().capitalize()
                        except: pass

                        # --- Tratamento de Texto Vazio (Uso de PATHLIB aqui) ---
                        if not texto_manifestacao:
                            safe_nup = re.sub(r'[^\w\-]', '_', nup)
                            # Salva na pasta de logs dentro do projeto
                            path_erro = LOGS_DIR / f"empty_{safe_nup}_t{tentativa}.html"
                            with open(path_erro, "w", encoding="utf-8") as f:
                                f.write(driver.page_source)
                            
                            driver.close(); driver.switch_to.window(aba_original)
                            continue

                        # Análise IA e Banco
                        analise = analisar_manifestacao_com_gemini(texto_manifestacao, nome_cidadao)
                        cursor.execute("INSERT INTO manifestacoes VALUES (?, ?, ?, ?, ?, ?, ?)",
                            (nup, tipologia, situacao, texto_manifestacao, analise['area_sugerida'], analise['resposta_sugerida'], analise['resumo_manifestacao']))
                        conn.commit()

                        driver.close(); driver.switch_to.window(aba_original)
                        break

                    except Exception as e:
                        print(f"Erro tentativa {tentativa}: {e}")
                        if len(driver.window_handles) > 1: driver.close()
                        driver.switch_to.window(aba_original); time.sleep(5)
                i += 1
            except NoSuchElementException: break
        
        # Paginação
        try:
            btn_prox = driver.find_elements(By.LINK_TEXT, "Próximo")
            if btn_prox and "disabled" not in btn_prox[0].get_attribute("class"):
                clicar_botao_sem_interceptar(driver, wait, btn_prox[0])
                wait.until(EC.staleness_of(ref_pag))
            else: break
        except: break

except KeyboardInterrupt: print("\nInterrompido.")
finally:
    driver.quit()
    conn.close()