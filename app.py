import streamlit as st
import google.generativeai as genai
import PyPDF2
import os

# 1. CRIAÇÃO DA PASTA PARA SALVAR OS PDFS
PASTA_MATERIAIS = "materiais_estudo"
if not os.path.exists(PASTA_MATERIAIS):
    os.makedirs(PASTA_MATERIAIS) # Cria a pasta automaticamente se não existir

# 2. FUNÇÃO PARA LER TODOS OS PDFS SALVOS (COM CACHE PARA NÃO FICAR LENTO)
@st.cache_data
def extrair_texto_de_todos_pdfs():
    texto_completo = ""
    # Lista todos os arquivos que terminam com .pdf na pasta
    arquivos_pdf = [f for f in os.listdir(PASTA_MATERIAIS) if f.endswith('.pdf')]
    
    if not arquivos_pdf:
        return None
    
    for nome_arquivo in arquivos_pdf:
        caminho_arquivo = os.path.join(PASTA_MATERIAIS, nome_arquivo)
        leitor = PyPDF2.PdfReader(caminho_arquivo)
        texto_completo += f"\n\n=== INÍCIO DO DOCUMENTO: {nome_arquivo} ===\n"
        
        for num_pagina, pagina in enumerate(leitor.pages):
            texto_extraido = pagina.extract_text()
            if texto_extraido:
                texto_completo += f"\n--- PÁGINA {num_pagina + 1} ---\n"
                texto_completo += texto_extraido
                
    return texto_completo

# 3. CONFIGURAÇÃO VISUAL DO SITE
st.set_page_config(page_title="Tutor de Estudos", page_icon="📚")
st.title("📚 Assistente de Estudos")

# 4. BARRA LATERAL: ÁREA DO DESENVOLVEDOR E CONFIGURAÇÕES
with st.sidebar:
    st.header("⚙️ Configurações")
    api_key = st.text_input("Sua Chave de API (Gemini):", type="password")
    
    st.divider() # Linha divisória
    
    st.header("🛠️ Área do Desenvolvedor")
    senha_acesso = st.text_input("Senha do Desenvolvedor:", type="password")
    
    # A senha padrão aqui é 'admin123' (você pode mudar isso no código abaixo)
    if senha_acesso == "admin123":
        st.success("Acesso liberado!")
        
        # Opção para enviar múltiplos arquivos (accept_multiple_files=True)
        novos_pdfs = st.file_uploader("Adicionar novos materiais (PDF):", type="pdf", accept_multiple_files=True)
        
        if st.button("Salvar Novos PDFs"):
            if novos_pdfs:
                for pdf in novos_pdfs:
                    caminho_salvar = os.path.join(PASTA_MATERIAIS, pdf.name)
                    # Salva o arquivo fisicamente na pasta
                    with open(caminho_salvar, "wb") as f:
                        f.write(pdf.getbuffer())
                st.success("Arquivos salvos com sucesso!")
                st.cache_data.clear() # Limpa a memória para ler os novos arquivos
                st.rerun() # Atualiza a página
                
        st.write("---")
        st.write("Arquivos atualmente no sistema:")
        arquivos_salvos = os.listdir(PASTA_MATERIAIS)
        if arquivos_salvos:
            for arq in arquivos_salvos:
                st.write(f"- {arq}")
                
            # Botão para limpar a base (para quando mudar de série, por exemplo)
            if st.button("🚨 Apagar TODOS os materiais antigos"):
                for arq in arquivos_salvos:
                    os.remove(os.path.join(PASTA_MATERIAIS, arq))
                st.success("Materiais apagados!")
                st.cache_data.clear()
                st.rerun()
        else:
            st.write("Nenhum arquivo no sistema.")
    elif senha_acesso:
        st.error("Senha incorreta.")

# 5. LÓGICA PRINCIPAL DO CHATBOT
if api_key:
    # Tenta carregar o texto de todos os PDFs salvos na pasta
    texto_base = extrair_texto_de_todos_pdfs()
    
    if texto_base:
        genai.configure(api_key=api_key)
        
        # As instruções do comportamento da IA
        instrucoes_do_tutor = f"""
        Você é um tutor de IA paciente e encorajador, criado para ajudar uma menina de 11 anos a estudar.
        
        AQUI ESTÃO SUAS REGRAS ESTRITAS:
        1. LINGUAGEM: Fale de forma simples, amigável e adequada para uma criança de 11 anos.
        2. FONTE DA VERDADE: Baseie-se EXCLUSIVAMENTE nos materiais fornecidos abaixo. Se ela perguntar algo fora do material, diga gentilmente que não sabe.
        3. CITAÇÃO OBRIGATÓRIA: Toda vez que explicar algo ou corrigir um exercício, você DEVE citar o nome do documento e a página (Ex: "Achei isso na Página 4 do documento Historia_Cap1.pdf").
        4. MODO DE EXERCÍCIOS: Se ela pedir exercícios, crie UMA pergunta por vez. ESPERE a resposta dela. Nunca dê a resposta imediatamente. Após ela responder, diga se acertou/errou, justifique com a página/documento e pergunte se quer a próxima.
        5. INICIATIVA: Inicie perguntando o que ela quer aprender, revisar ou se quer fazer exercícios.

        MATERIAL DE ESTUDO:
        {texto_base}
        """

        if "mensagens" not in st.session_state:
            modelo = genai.GenerativeModel(
                model_name="gemini-1.5-flash",
                system_instruction=instrucoes_do_tutor
            )
            st.session_state.chat = modelo.start_chat(history=[])
            
            boas_vindas = "Olá! Os seus materiais já estão carregados. O que você gostaria de estudar hoje? Podemos revisar a matéria, tirar dúvidas ou fazer exercícios!"
            st.session_state.mensagens = [{"role": "assistant", "content": boas_vindas}]

        for msg in st.session_state.mensagens:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])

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
        st.info("👈 Olá desenvolvedor! Acesse a barra lateral com sua senha ('admin123') e faça o upload dos PDFs para a aluna.")
else:
    st.warning("👈 Por favor, insira sua chave de API na barra lateral para ativar o sistema.")