import yaml 
import torch
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.output_parsers import StrOutputParser
from langchain_ollama import ChatOllama
from sentence_transformers import CrossEncoder

from core.vector_store import build_or_load_vectorstore
from core.session import load_chat_history_from_file, append_turn_to_session, session_file
from core.utils import serialize_history, build_context, extract_sources, render_sources_pretty
from core.rerank import rerank_docs

with open("configs/config.yaml", encoding='utf-8') as f:
    config = yaml.safe_load(f)
    
REWRITE_TEMPLATE = config['rewrite_template']
ANSWER_TEMPLATE = config['answer_template']
DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")
# DEVICE = torch.device("cpu")
DEFAULT_SESSION_ID = "default"


vector_store = build_or_load_vectorstore()
retriever = vector_store.as_retriever(
    search_type="similarity_score_threshold",
    search_kwargs={"k": 8,
                   "score_threshold": 0.2}
)

reranker = CrossEncoder(
    "BAAI/bge-reranker-v2-m3",
    device=DEVICE
)

llm = ChatOllama(
    model="qwen2.5:3b",
    temperature=0,
)


rewrite_prompt = ChatPromptTemplate.from_messages([
    REWRITE_TEMPLATE,
    (
        "human",
        "Conversation history:\n{history}\n\n"
        "Latest user question:\n{question}\n\n"
        "Standalone query:"
    ),
])

rewrite_chain = rewrite_prompt | llm | StrOutputParser()


answer_prompt = ChatPromptTemplate.from_messages([
    ANSWER_TEMPLATE,
    MessagesPlaceholder(variable_name="chat_history"),
    (
        "human",
        "Context:\n{context}\n\n"
        "Question:\n{question}\n\n"
        "Answer:"
    ),
])

answer_chain = answer_prompt | llm | StrOutputParser()


class PersistentChatbot:
    def __init__(self, session_id=DEFAULT_SESSION_ID):
        self.session_id = session_id
        self.chat_history = load_chat_history_from_file(session_id)

    def rewrite_question_with_history(self, question: str):
        history_text = serialize_history(self.chat_history)
        if not history_text.strip():
            return question.strip()

        rewritten = rewrite_chain.invoke({
            "history": history_text,
            "question": question
        }).strip()

        return rewritten if rewritten else question.strip()

    def retrieve(self, standalone_query: str):
        docs = retriever.invoke(standalone_query)
        docs = rerank_docs(standalone_query, docs, reranker,top_k=3)
        return docs

    def ask(self, question: str):
        standalone_query = self.rewrite_question_with_history(question)
        docs = self.retrieve(standalone_query)

        if not docs:
            answer = "I don't know based on the provided documents."
            sources = []
        else:
            context = build_context(docs)
            sources = extract_sources(docs)

            answer = answer_chain.invoke({
                "context": context,
                "question": question,
                "chat_history": self.chat_history.messages,
            }).strip()

        self.chat_history.add_user_message(question)
        self.chat_history.add_ai_message(answer)

        append_turn_to_session(
            session_id=self.session_id,
            question=question,
            rewritten_query=standalone_query,
            answer=answer,
            sources=sources
        )

        return {
            "question": question,
            "rewritten_query": standalone_query,
            "answer": answer,
            "sources": sources
        }


def chat():
    session_id = input("Session ID (enter để dùng 'default'): ").strip() or DEFAULT_SESSION_ID
    bot = PersistentChatbot(session_id=session_id)

    print(f"\nConversational RAG chatbot started. Session = {session_id}")
    print("Gõ 'exit' để thoát.")
    print("Gõ 'history' để xem file memory.\n")

    while True:
        question = input("You: ").strip()

        if question.lower() in {"exit", "quit"}:
            print("Bye")
            break

        if question.lower() == "history":
            print(session_file(session_id))
            continue

        result = bot.ask(question)

        # print(f"\n[Standalone query] {result['rewritten_query']}")
        print(f"\nBot: {result['answer']}\n")
        print(render_sources_pretty(result["sources"]))
        print("-" * 80)


if __name__ == "__main__":
    chat()