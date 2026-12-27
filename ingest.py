import shutil

from langchain_chroma import Chroma
from langchain_community.document_loaders import PyPDFDirectoryLoader
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

# 1. PDFs parhna
pages = PyPDFDirectoryLoader("data").load()
print(f"Pages loaded: {len(pages)}")

# 2. Chunks banana
splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=80)
chunks = splitter.split_documents(pages)
print(f"Chunks created: {len(chunks)}")

# 3. Purana index hata kar naya banana (duplicates se bachne ke liye)
shutil.rmtree("chroma_db", ignore_errors=True)
embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")
db = Chroma.from_documents(chunks, embeddings, persist_directory="chroma_db")

# 4. Test search
for doc in db.similarity_search("How many annual leave days do I get?", k=3):
    print("\n---", doc.metadata["source"], "---")
    print(doc.page_content)