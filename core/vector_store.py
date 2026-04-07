import os
import yaml
import torch
import glob
import shutil
from core.embedding import BGE_M3_Embeddings
from langchain_community.vectorstores import FAISS
from langchain_community.document_loaders import DirectoryLoader, PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores.utils import DistanceStrategy


with open("configs/config.yaml", encoding='utf-8') as f:
    config = yaml.safe_load(f)
    
FAISS_INDEX = config['path']['faiss_index']
DOCS_PATH = config['path']['docs']
MARKDOWN_SEPARATORS = config['MARKDOWN_SEPARATORS']
FILE_LIST = os.path.join(DOCS_PATH, "file_list.txt")

USE_FP16 = torch.cuda.is_available()

text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=700,
    chunk_overlap=150,
    add_start_index=True,
    strip_whitespace=True,
    separators=MARKDOWN_SEPARATORS
)

def load_documents():
    loader = DirectoryLoader(
        path=DOCS_PATH,
        glob="**/*.pdf",
        loader_cls=PyPDFLoader,
        show_progress=True,
        use_multithreading=True,
    )
    return loader.load()


def build_or_load_vectorstore():
    embeddings = BGE_M3_Embeddings("BAAI/bge-m3", use_fp16=USE_FP16)

    if os.path.exists(FAISS_INDEX) and os.listdir(FAISS_INDEX):
        with open(FILE_LIST, "r", encoding="utf-8") as f:
            last_files = [line.strip() for line in f.readlines()]
            
        files = glob.glob(os.path.join(DOCS_PATH, "*.pdf"))
        current_files = [os.path.basename(f) for f in files]
        
        if set(last_files) == set(current_files):
            print("Loading existing FAISS index...")
            vector_store = FAISS.load_local(
                FAISS_INDEX,
                embeddings,
                allow_dangerous_deserialization=True
            )
        elif set(last_files) < set(current_files):
            vector_store = FAISS.load_local(
                FAISS_INDEX,
                embeddings,
                allow_dangerous_deserialization=True
            )
            
            added_docs = []
            for file_name in list(set(current_files) - set(last_files)):
                file_path = os.path.join(DOCS_PATH, file_name)
                
                loader = PyPDFLoader(file_path)
                added_docs.extend(loader.load())
            
            splits = text_splitter.split_documents(added_docs)
            splits = [doc for doc in splits if len(doc.page_content.strip()) > 100]
            
            vector_store.add_documents(splits)
            vector_store.save_local(FAISS_INDEX)

            with open(FILE_LIST, "w", encoding="utf-8") as f:
                for filename in sorted(current_files):
                    f.write(f"{filename}\n")
            
            print("FAISS index updated.")
        else:
            shutil.rmtree(FAISS_INDEX)
            return build_or_load_vectorstore()
    else:
        if os.path.exists(FAISS_INDEX):
            shutil.rmtree(FAISS_INDEX)
        print("Building FAISS index for the first time...")
        docs = load_documents()

        files = glob.glob(os.path.join(DOCS_PATH, "*.pdf"))
        current_files = [os.path.basename(f) for f in files]
        with open(FILE_LIST, "w", encoding="utf-8") as f:
            for filename in sorted(current_files):
                f.write(f"{filename}\n")
        
        splits = text_splitter.split_documents(docs)
        splits = [doc for doc in splits if len(doc.page_content.strip()) > 100]

        vector_store = FAISS.from_documents(
            documents=splits,
            embedding=embeddings,
            distance_strategy=DistanceStrategy.COSINE
        )
        vector_store.save_local(FAISS_INDEX)
        print("FAISS index saved.")

    return vector_store
