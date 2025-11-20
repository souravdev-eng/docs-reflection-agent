from dotenv import load_dotenv
load_dotenv()
from langchain_community.document_loaders import WebBaseLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai.embeddings import OpenAIEmbeddings
from langchain_chroma import Chroma

urls = [
    "https://lilianweng.github.io/posts/2023-06-23-agent/",
    "https://lilianweng.github.io/posts/2023-03-15-prompt-engineering/",
    "https://lilianweng.github.io/posts/2023-10-25-adv-attack-llm/",
]

embedding = OpenAIEmbeddings(model="text-embedding-3-small")

docs = [WebBaseLoader(url).load() for url in urls]
docs_list = [item for sublist in docs for item in sublist]

text_splitter = RecursiveCharacterTextSplitter.from_tiktoken_encoder(
    chunk_size=250, chunk_overlap=0
)

doc_splits = text_splitter.split_documents(docs_list)


# vector_store = Chroma.from_documents(
#     documents=doc_splits,
#     collection_name="rag-chroma",
#     embedding=embedding,
#     persist_directory="./.chromadb"
# )

retriever = Chroma(
    collection_name="rag-chroma",
    embedding_function=embedding,
    persist_directory="./.chromadb"
).as_retriever()

# if __name__ == "__main__":
#     print("====== INGESTION ======")
#     res = retriever.invoke("What is Agent?")
#     print(f"Response \n\n{res[0].page_content}")