from FlagEmbedding import BGEM3FlagModel
from langchain_core.embeddings import Embeddings

class BGE_M3_Embeddings(Embeddings):
    def __init__(self, model_name="BAAI/bge-m3", use_fp16=True):
        self.model = BGEM3FlagModel(model_name, use_fp16=use_fp16)

    def embed_documents(self, texts: list):
        return self.model.encode(
            texts,
            batch_size=12,
            max_length=8192
        )["dense_vecs"].tolist()

    def embed_query(self, text: str):
        return self.model.encode(
            [text],
            batch_size=4,
            max_length=8192
        )["dense_vecs"][0].tolist()