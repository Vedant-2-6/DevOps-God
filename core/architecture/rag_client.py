import os
from pathlib import Path
from google import genai
from core.config import settings

def load_knowledge_base():
    data_dir = Path(r"D:\RAG-Assistant Project\data\raw")
    context = ""
    if data_dir.exists():
        for file in data_dir.glob("*"):
            if file.suffix in [".md", ".txt"]:
                context += f"\n\n--- Document: {file.name} ---\n"
                try:
                    context += file.read_text(encoding="utf-8")
                except Exception:
                    pass
    return context

def ask_rag_assistant(question: str) -> str:
    api_key = settings.llm_api_key or os.environ.get("GEMINI_API_KEY")
    if not api_key:
        return "Error: No LLM API key configured. Set GEMINI_API_KEY in your environment."
    
    try:
        client = genai.Client(api_key=api_key)
        kb_content = load_knowledge_base()
        
        prompt = f'''You are DevOps-God, an expert Cloud Architect, Terraform expert, and Kubernetes Master.
A user has asked a question during the infrastructure planning phase.

Use the following reference knowledge base to help formulate your answer. If the answer is not in the knowledge base, use your general expertise but prioritize the best practices mentioned in the documents.

<KnowledgeBase>
{kb_content}
</KnowledgeBase>

User Question: {question}

Provide a concise, expert answer:'''
        response = client.models.generate_content(
            model=settings.llm_model,
            contents=prompt,
        )
        return response.text
    except Exception as e:
        return f"Error querying RAG assistant: {e}"
