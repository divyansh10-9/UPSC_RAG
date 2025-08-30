import os
import logging
import re
from typing import List, Optional, Any, Dict

from dotenv import load_dotenv

# LangChain core
from langchain.agents import initialize_agent, Tool, AgentType
from langchain_groq import ChatGroq
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import Chroma

# Your govt module - CORRECTED IMPORT for new structure
from .government_data import government_fetcher

load_dotenv()

logger = logging.getLogger(__name__)
if not logger.handlers:
    logging.basicConfig(level=logging.INFO)

# Globals
llm: Optional[ChatGroq] = None
embedding_model: Optional[HuggingFaceEmbeddings] = None
retriever = None
_vectorstore: Optional[Chroma] = None

# -----------------------------------------------------------------------------
# Prompt loader
# -----------------------------------------------------------------------------
def load_system_prompt(prompt_path: str = "../prompts/system_prompt.txt") -> str:
    default_prompt = """You are an expert UPSC mains assistant. Provide comprehensive, analytical, well-structured answers.

MANDATORY TOOL USAGE STRATEGY:
1. FIRST use UPSCRetriever for: constitutional articles, historical context, conceptual explanations, committee reports
2. THEN use GovernmentData for: current statistics, recent schemes, official data, economic indicators
3. Use BOTH tools when the query requires both conceptual understanding and current data
4. ALWAYS cite specific sources using (Source: DocumentName, Page X) format

GUIDELINES:
1. Structure with headings: Introduction, Main Analysis (with subsections), Conclusion/Way Forward
2. Formal academic tone; use numbering like 1., 1.1, 1.2
3. Include Constitutional Articles, FR/DPSPs, Acts, Committees, Reports when relevant
4. Balanced analysis (pros/cons); logical flow: causes → consequences → measures → challenges
5. Prefer official government data when available; cite properly
6. Use bullets/tables where helpful; use --- as section separators
7. Default word limit 250–300 words unless user asks otherwise

IMPORTANT: After completing your analysis, provide ONLY the final answer in proper UPSC format.
Do not include Thought:, Action:, or Observation: labels.
"""
    try:
        if os.path.exists(prompt_path):
            with open(prompt_path, "r", encoding="utf-8") as f:
                return f.read()
    except Exception as e:
        logger.warning("Could not load prompt file: %s", str(e))
    return default_prompt

SYSTEM_PROMPT = load_system_prompt()

# -----------------------------------------------------------------------------
# Initialization
# -----------------------------------------------------------------------------
def initialize_components():
    global llm, embedding_model, retriever, _vectorstore

    if llm is None:
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            raise ValueError("GROQ_API_KEY not set")
        llm = ChatGroq(
            model="llama-3.1-8b-instant",
            temperature=0,
            max_retries=2,
            timeout=30,
        )
        logger.info("LLM initialized.")

    if embedding_model is None:
        embedding_model = HuggingFaceEmbeddings(
            model_name="sentence-transformers/all-mpnet-base-v2",
            model_kwargs={"device": "cpu"},
        )
        logger.info("Embeddings initialized.")

    if _vectorstore is None or retriever is None:
        persist_dir = "../chroma_dv"
        if not os.path.isdir(persist_dir):
            raise FileNotFoundError("Vector store missing. Run create_vectorstore.py first.")
        _vectorstore = Chroma(
            embedding_function=embedding_model,
            persist_directory=persist_dir,
            collection_name="upsc_documents",
        )
        retriever = _vectorstore.as_retriever(
            search_type="mmr",
            search_kwargs={"k": 5, "fetch_k": 20, "lambda_mult": 0.7},
        )
        logger.info("Retriever ready.")

# -----------------------------------------------------------------------------
# Utils
# -----------------------------------------------------------------------------
def extract_citations_from_docs(docs: List) -> List[str]:
    cites: List[str] = []
    for d in docs or []:
        m = getattr(d, "metadata", {}) or {}
        src = m.get("source")
        pg = m.get("page")
        if src:
            label = f"{src}" + (f", Page {pg}" if pg is not None else "")
            if label not in cites:
                cites.append(label)
    return cites

def clean_agent_output(text: str) -> str:
    if not text:
        return ""

    if "Final Answer:" in text:
        text = text.split("Final Answer:")[-1].strip()

    cleaned = re.sub(r'^(Thought|Action|Observation|Action Input):.*$', '', text, flags=re.MULTILINE)
    cleaned = re.sub(r'\n{3,}', '\n\n', cleaned).strip()
    cleaned = re.sub(r'```json.*?```', '', cleaned, flags=re.DOTALL)
    cleaned = re.sub(r'\{.*?\}', '', cleaned, flags=re.DOTALL)

    if not re.search(r"(Introduction|Conclusion|Main Analysis)", cleaned, re.IGNORECASE):
        cleaned = ensure_upsc_formatting(cleaned)

    return cleaned.strip()

def ensure_upsc_formatting(text: str) -> str:
    if not text.strip():
        return "**Introduction**\nNo answer could be generated.\n\n---\n\n**Conclusion**\nPlease try again."

    if any(k in text for k in ["Introduction", "Conclusion", "Analysis"]):
        return text

    return f"""
**Introduction**
{text}

---

**Main Analysis**

**1. Key Aspects**
- Based on retrieved UPSC materials
- Synthesized from official sources

**2. Critical Evaluation**
- Positive aspects
- Challenges

---

**Conclusion**
A balanced overview based on UPSC notes and official data.
"""

# -----------------------------------------------------------------------------
# Tools
# -----------------------------------------------------------------------------
def tool_government_data(query: str) -> str:
    try:
        import json
        try:
            query_data = json.loads(query)
            actual_query = query_data.get("query", query)
        except Exception:
            actual_query = query

        out = government_fetcher.collect_for_query(actual_query)
        tool_government_data._last_context["gov_sources"] = out.get("sources", []) or []
        return out.get("text_block", "No government dataset found.")
    except Exception as e:
        logger.warning(f"GovernmentData tool error: {e}")
        tool_government_data._last_context["gov_sources"] = []
        return "No government dataset found."

def tool_vector_retrieve(query: str) -> str:
    try:
        import json
        try:
            query_data = json.loads(query)
            actual_query = query_data.get("query", query)
        except Exception:
            actual_query = query

        docs = retriever.get_relevant_documents(actual_query)
        tool_vector_retrieve._last_context["docs"] = docs or []

        if not docs:
            return "No relevant documents found."

        result = "Relevant UPSC documents:\n"
        for i, doc in enumerate(docs[:3]):
            source = doc.metadata.get("source", "Unknown")
            page = doc.metadata.get("page", "N/A")
            snippet = doc.page_content.strip().replace("\n", " ")[:500]
            result += f"\n[{i+1}] {source} (Page {page}): {snippet}...\n"
        return result
    except Exception as e:
        logger.warning(f"UPSCRetriever error: {e}")
        tool_vector_retrieve._last_context["docs"] = []
        return "No relevant documents found."

tool_government_data._last_context = {"gov_sources": []}
tool_vector_retrieve._last_context = {"docs": []}

# -----------------------------------------------------------------------------
# Agent
# -----------------------------------------------------------------------------
def build_agent() -> Any:
    initialize_components()

    tool_government_data._last_context = {"gov_sources": []}
    tool_vector_retrieve._last_context = {"docs": []}

    tools = [
        Tool(
            name="UPSCRetriever",
            func=tool_vector_retrieve,
            description="Retrieve UPSC notes from the vector store.",
        ),
        Tool(
            name="GovernmentData",
            func=tool_government_data,
            description="Fetch government statistics and official data.",
        ),
    ]

    agent = initialize_agent(
        tools=tools,
        llm=llm,
        agent=AgentType.ZERO_SHOT_REACT_DESCRIPTION,
        verbose=True,
        max_iterations=4,
        early_stopping_method="generate",
        handle_parsing_errors=True,
        max_execution_time=30,
    )
    return agent

# -----------------------------------------------------------------------------
# Public entrypoint
# -----------------------------------------------------------------------------
def get_answer(query: str, length_label: str = "standard") -> Dict[str, Any]:
    query = (query or "").strip()
    if not query:
        return {"final_answer": "Please provide a valid question.", "citations": [], "government_data": {"sources": []}}

    tool_government_data._last_context = {"gov_sources": []}
    tool_vector_retrieve._last_context = {"docs": []}

    length_map = {
        "concise": "120-160 words",
        "standard": "250-300 words",
        "detailed": "up to ~600 words"
    }
    length_hint = length_map.get(length_label, "250-300 words")

    try:
        agent = build_agent()
        agent_input = f"{query}\n\nAnswer length: {length_label} — {length_hint}. Provide a structured UPSC-style essay with Introduction, Main Analysis, and Conclusion. Ensure expansion to the required length."
        result = agent.invoke({"input": agent_input})

        raw_text = str(result.get("output", result))
        final_text = clean_agent_output(raw_text)

        citations = extract_citations_from_docs(tool_vector_retrieve._last_context.get("docs", []))
        gov_sources = tool_government_data._last_context.get("gov_sources", []) or []

        if final_text and "Sources:" not in final_text and (citations or gov_sources):
            sources_text = "\n\n**Sources:**\n"
            if citations:
                sources_text += "**UPSC Notes:**\n" + "\n".join([f"- {c}" for c in citations]) + "\n"
            if gov_sources:
                sources_text += "**Government Data:**\n" + "\n".join([f"- {s}" for s in gov_sources])
            final_text += sources_text

        if not final_text.strip():
            final_text = f"**Introduction**\nThis response examines '{query}'.\n\n---\n\n**Main Analysis**\n- Constitutional/legal context\n- Current data and challenges\n\n---\n\n**Conclusion**\nA balanced approach is essential."
            if citations or gov_sources:
                final_text += "\n\n**Sources:**\n" + "\n".join([f"- {c}" for c in citations] + [f"- {s}" for s in gov_sources])

        return {"final_answer": final_text, "citations": citations, "government_data": {"sources": gov_sources}}

    except Exception as e:
        logger.exception(f"Agent failure: {e}")
        return {"final_answer": "Sorry, I couldn't process that right now.", "citations": [], "government_data": {"sources": []}}