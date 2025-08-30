# 📘 UPSC AI Assistant

An intelligent AI-powered assistant designed specifically for UPSC exam preparation. This tool combines document retrieval with real-time government data to provide comprehensive, well-structured answers in UPSC examination format.

## ✨ Features

### 🎯 Core Capabilities
- **Document Intelligence**: Process and analyze PDF/TXT study materials
- **Government Data Integration**: Fetch real-time statistics from official sources
- **Smart Citation System**: Automatic source tracking with proper attribution
- **UPSC-Format Answers**: Structured responses with proper sections
- **Adjustable Answer Length**: Concise, Standard, or Detailed responses

### 🔧 Technical Features
- **Chroma Vector Database**: Efficient document storage and retrieval
- **Groq LLM Integration**: Fast and accurate language model responses
- **Multi-source Data**: Combines local documents with live government data
- **Beautiful UI**: Streamlit-based interactive chat interface

## 🚀 Quick Start


### Installation

1. **Clone and setup**
   ```bash
   git clone https://github.com/yourusername/upsc-ai-assistant.git
   cd upsc-ai-assistant
   pip install -r requirements.txt

2. **Configure environment**
    ```bash
    cp .env.example .env
    # Edit .env with your GROQ_API_KEY
3. **Add study materials**
   # Place PDF/TXT files in my_documents/ folder
4. **Create vector store**
    ```bash
    python src/create_vectorstore.py
5. **Run the app**
    ```bash
    python run.py


## Usage

1. **Start the application**
2.**Ask UPSC-related questions in the chat interface**
3. **Adjust answer length using sidebar options**
4. **View sources by expanding "sources used"**