import streamlit as st
import pandas as pd
import plotly.express as px
import json
import os

# Definir as configurações da Página
st.set_page_config(page_title="Aplicativo de Finanças", page_icon="💸", layout="wide")

category_file = "categories.json"

if "categories" not in st.session_state:
    # Se Categories não existir, cria Categories como um dicionário
    st.session_state.categories = {
        "Uncategorized": []
    }

# Verifica se o dicionário categories existe
if os.path.exists(category_file):
    # Se ele existe, será direcionado para F como leitura
    with open(category_file, "r") as f:
        # Em seguida, carregaremos os dados no arquivo F
        st.session_state.categories = json.load(f)

#
def save_categories():
    # Abre Categories para escrita e direciona para f
    with open(category_file, "w") as f:
        # envia as inserções feitas sem session state para a variável f 
        json.dump(st.session_state.categories, f)

def categorize_transactions(df):
    # Atribui como não categorizados como valor Default até que a transação seja categorizada
    df["Category"] = "Uncategorized"

    # São passados Category e keywords para trabalhar tanto com a categoria como com a transação dentro da quantidade de categorias no dicionário
    for category, keywords in st.session_state.categories.items():
        # Se não tiver nada em keyword, não tem o que adicionar e se a categoria for sem categoria, não há o que mudar.
        if category == "Uncategorized" or not keywords:
            continue

        # nova lista com letras minúsculas e removendo os espaços
        lowered_keywords = [keyword.lower().strip() for keyword in keywords]

        for idx, row in df.iterrows():
            details = row["Details"].lower().strip()
            if details in lowered_keywords:
                df.at[idx, "Category"] = category
    return df

# Criando a função que será chamada para transformar o arquivo CSV em um DataFrame
def load_transactions(file):
    try:
        # Primeiro tenta ler o CSV, caso de tudo certo, o código continua
        df = pd.read_csv(file)
        # Cria uma laço de repetição com o For que percorre cada coluna do Dataframe em busca de espaços e os remove
        df.columns = [col.strip() for col in df.columns]
        # Ajustar os valores da coluna Amount, primeiro converte em String, remove as vírgulas e depois converte em float
        df["Amount"] = df["Amount"].str.replace(",", "").astype(float)
        # Ajustar a Data
        df["Date"] = pd.to_datetime(df["Date"], format="%d %b %Y")

    
        return categorize_transactions(df)
    except Exception as e:
        # Caso dê algum erro, emite o aviso na tela
        st.error(f"Erro ao processar o arquivo: {str(e)}")
        return None

def add_keyword_to_category(category, keyword):
    keyword = keyword.strip()
    # Primeiro verifica se tem uma palavra e depois se não está entre as que já foram adicionadas
    if keyword and keyword not in st.session_state.categories[category]:
        # Em seguida adiciona às categorias de estado da sessão
        st.session_state.categories[category].append(keyword)
        save_categories()
        return True
    
    return False

def main():
    st.title("💸 Aplicativo de Gestão de Finanças 💸")

    # Upload do arquivo de finanças
    uploaded_file = st.file_uploader("Faça upload o seu arquivo de transações CSV", type=["csv"])

    # Verificar se o arquivo que foi enviado não é vazio
    if uploaded_file is not None:
        # Chamar uma função para criar um Dataframe que recebe o arquivo que foi enviado
        df = load_transactions(uploaded_file)

        # Verificar se o DataFrame não está vazio.
        if df is not None:
            # Cria um DataFrame filtrando apenas operações com Débito e depois Crédito
            debits_df = df[df["Debit/Credit"] == "Debit"].copy()
            credits_df = df[df["Debit/Credit"] == "Credit"].copy()

            # Criar tabelas para separar as operações bancárias
            tab1, tab2 = st.tabs(["Função Débito", "Função Crédito"])

            with tab1:
                # Adicionar novas categorias para as transações
                new_category = st.text_input("Insira a Categoria desejada:")
                add_button = st.button("Adicionar")

                # Salvar cópias do DF em Status de Sessão
                st.session_state.debits_df = debits_df.copy()

                # Verifica se add foi clicado e se foi digitado uma nova categoria
                if add_button and new_category:
                    # Verifica se a categoria digitada já foi adicionada no dicionário
                    if new_category not in st.session_state.categories:
                        # adiciona a categoria vazia no dicioánrio
                        st.session_state.categories[new_category] = []
                        # Chama a função para salvar a nova categoria 
                        save_categories()
                        # Para atualizar a página
                        st.rerun() 
                
                st.subheader("Suas Despesas")
                # Editar o DF de débitos
                edited_df = st.data_editor(
                    # Exibir apenas as colunas que desejamos exibir
                    st.session_state.debits_df[["Date", "Details", "Amount", "Category"]],
                    # Configurar a exibição das colunas
                    column_config={
                        # Mostra apenas a Data e no formato DD/MM/YYYY 
                        "Date": st.column_config.DateColumn("Date", format="DD/MM/YYYY"),
                        # Mostra os valores com apenas duas casas decimais e no formato da moeda utilizada
                        "Amount": st.column_config.NumberColumn("Amount", format="%.2f AED"),
                        # Cria um selectbox para os valores de Categoria
                        "Category": st.column_config.SelectboxColumn(
                            "Category",
                            # Trás os valores em Status de Sessão como opção para cotegorias
                            options=list(st.session_state.categories.keys())
                        )
                    },
                    hide_index=True,
                    use_container_width=True,
                    key="category editor"

                )

                save_button = st.button("Salvar Alterações", type="primary")
                if save_button:
                    for idx, row in edited_df.iterrows():
                        new_category = row["Category"]
                        if new_category == st.session_state.debits_df.at[idx, "Category"]:
                            continue

                        details = row["Details"]
                        st.session_state.debits_df.at[idx, "Category"] = new_category
                        add_keyword_to_category(new_category, details)

                st.subheader('Despesas Totais')
                # Faz um agrupamento de Categorias somando os valores e por fim cria um novo DataFrame
                category_totals = st.session_state.debits_df.groupby("Category")["Amount"].sum().reset_index()
                # Muda a ordem com que os valores aparecem fazendo com que seja do maior pro menor.
                category_totals = category_totals.sort_values("Amount", ascending=False)

                st.dataframe(
                    category_totals,
                    column_config={
                        "Amount": st.column_config.NumberColumn("Amount", format="%.2f AED")
                    },
                    use_container_width=True,
                    hide_index=True
                )

                fig = px.pie(
                    category_totals,
                    values="Amount",
                    names="Category",
                    title="Despesas por Categoria"
                )
                st.plotly_chart(fig, use_container_width=True)

            with tab2:
                st.subheader("Resumo de Pagamentos")
                total_payments = credits_df["Amount"].sum()
                st.metric("Pagamentos Totais", f"{total_payments: .2f} AED")
                st.write(credits_df)


main()