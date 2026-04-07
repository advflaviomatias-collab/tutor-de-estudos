import streamlit as st
from google import genai
from google.genai import types
import pypdf
import os

# 1. CONFIGURAÇÃO VISUAL DO SITE
st.set_page_config(page_title="Tutor de Estudos", page_icon="📚")
st.title("📚 Assistente de Estudos")

# 2. CAPTURANDO A CHAVE SECRETA (Sem pedir para a aluna)
try:
    API_KEY = st.secrets["GEMINI_API_KEY"]
except KeyError:
    st.error("⚠️ Erro: A chave 'GEMINI_API_KEY' não foi encontrada nos Secrets do Streamlit.")
    st.stop()

# 3. PASTA DE MATERIAIS NO GITHUB
PASTA_MATERIAIS = "materiais_estudo"
if not os.path.exists(PASTA_MATERIAIS):
    os.makedirs(PASTA_MATERIAIS)

# 4. LENDO OS PDFS DO REPOSITÓRIO AUTOMATICAMENTE
@st.cache_data
def extrair_texto_de_todos_pdfs():
    texto_completo = ""
    arquivos_pdf = [f for f in os.listdir(PASTA_MATERIAIS) if f.endswith('.pdf')]
    
    if not arquivos_pdf:
        return None
        
    for nome_arquivo in arquivos_pdf:
        caminho_arquivo = os.path.join(PASTA_MATERIAIS, nome_arquivo)
        try:
            leitor = pypdf.PdfReader(caminho_arquivo)
            texto_completo += f"\n\n=== INÍCIO DO DOCUMENTO: {nome_arquivo} ===\n"
            for num_pagina, pagina in enumerate(leitor.pages):
                if texto_extraido := pagina.extract_text():
                    texto_completo += f"\n--- PÁGINA {num_pagina + 1} ---\n"
                    texto_completo += texto_extraido
        except Exception as e:
            st.error(f"Erro ao ler {nome_arquivo}: {e}")
            
    return texto_completo

# 5. ÁREA DO DESENVOLVEDOR (Escondida na lateral)
with st.sidebar:
    st.header("🛠️ Área do Desenvolvedor")
    senha_acesso = st.text_input("Senha do Desenvolvedor:", type="password")
    
    if senha_acesso == "admin123":
        st.success("Acesso liberado!")
        novos_pdfs = st.file_uploader("Adicionar materiais temporários (PDF):", type="pdf", accept_multiple_files=True)
        if st.button("Salvar Novos PDFs"):
            if novos_pdfs:
                for pdf in novos_pdfs:
                    with open(os.path.join(PASTA_MATERIAIS, pdf.name), "wb") as f:
                        f.write(pdf.getbuffer())
                st.success("Arquivos salvos!")
                st.cache_data.clear()
                st.rerun()
                
        st.write("---")
        st.write("Arquivos no sistema:")
        for arq in os.listdir(PASTA_MATERIAIS):
            if arq.endswith('.pdf'):
                st.write(f"- {arq}")

# 6. A INTERFACE DA ALUNA (Direto ao ponto)
texto_base = extrair_texto_de_todos_pdfs()

# Se encontrou os PDFs no repositório, inicia a conversa imediatamente!
if texto_base:
    client = genai.Client(api_key=API_KEY)
    
    instrucoes_do_tutor = f"""
    Você é um tutor de IA paciente e encorajador, criado para ajudar uma menina de 11 anos a estudar.
    
    AQUI ESTÃO SUAS REGRAS ESTRITAS:
    1. LINGUAGEM: Fale de forma simples, amigável e adequada para uma criança de 11 anos.
    2. FONTE DA VERDADE: Baseie-se EXCLUSIVAMENTE nos materiais fornecidos abaixo. Se ela perguntar algo fora do material, diga gentilmente que não sabe.
    3. CITAÇÃO OBRIGATÓRIA: Toda vez que explicar algo ou corrigir um exercício, você DEVE citar o nome do documento e a página.
    4. MODO DE EXERCÍCIOS: Se ela pedir exercícios, crie UMA pergunta por vez. ESPERE a resposta dela. Nunca dê a resposta imediatamente. Após ela responder, diga se acertou/errou, justifique com a página/documento e pergunte se quer a próxima.
    5. INICIATIVA: Inicie perguntando o que ela quer aprender, revisar ou se quer fazer exercícios.

    MATERIAL DE ESTUDO:
    {texto_base}
    """

    if "mensagens" not in st.session_state:
        config = types.GenerateContentConfig(system_instruction=instrucoes_do_tutor)
        st.session_state.chat = client.chats.create(model="gemini-1.5-flash", config=config)
        
        boas_vindas = "Olá! Os seus materiais já estão carregados. O que você gostaria de estudar hoje? Podemos revisar a matéria, tirar dúvidas ou fazer exercícios!"
        st.session_state.mensagens = [{"role": "assistant", "content": boas_vindas}]

    # Imprime o histórico do chat
    for msg in st.session_state.mensagens:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    # Campo de digitação
    pergunta_usuario = st.chat_input("Digite sua mensagem aqui...")
    if pergunta_usuario:
        with st.chat_message("user"):
            st.markdown(pergunta_usuario)
        st.session_state.mensagens.append({"role": "user", "content": pergunta_usuario})

        with st.chat_message("assistant"):
            resposta = st.session_state.chat.send_message(pergunta_usuario)
            st.markdown(resposta.text)
        st.session_state.mensagens.append({"role": "assistant", "content": resposta.text})

else:
    # Aviso caso o GitHub não tenha nenhum PDF na pasta
    st.info("📚 Olá! O sistema está aguardando o desenvolvedor colocar os arquivos PDF na pasta 'materiais_estudo' no GitHub.")
