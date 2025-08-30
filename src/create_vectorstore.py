import os
from dotenv import load_dotenv
from langchain_community.document_loaders import DirectoryLoader, PyPDFLoader, TextLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import Chroma
import logging
from typing import List, Optional
from langchain.schema import Document

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

load_dotenv()

def normalize_metadata(docs: List[Document]) -> List[Document]:
    """Normalize document metadata for consistency"""
    for doc in docs:
        if 'source' in doc.metadata:
            doc.metadata['source'] = os.path.basename(doc.metadata['source'])
        if 'page' in doc.metadata:
            try:
                doc.metadata['page'] = int(doc.metadata['page']) + 1
            except (ValueError, TypeError):
                doc.metadata['page'] = 1
        # Add document type based on source
        if doc.metadata.get('source', '').endswith('.pdf'):
            doc.metadata['type'] = 'pdf'
        else:
            doc.metadata['type'] = 'text'
    return docs

def load_documents(directory: str = "../my_documents") -> Optional[List[Document]]:
    """Load documents from directory with multiple file type support"""
    try:
        print("Loading documents...")
        
        # Load PDF documents
        pdf_loader = DirectoryLoader(
            path=directory,
            glob="**/*.pdf",
            loader_cls=PyPDFLoader,
            silent_errors=True
        )
        pdf_docs = pdf_loader.load()
        
        # Load text documents
        text_loader = DirectoryLoader(
            path=directory,
            glob="**/*.txt",
            loader_cls=TextLoader,
            silent_errors=True
        )
        text_docs = text_loader.load()
        
        all_docs = pdf_docs + text_docs
        
        if not all_docs:
            logger.warning("No documents found in %s folder!", directory)
            return None
            
        print(f"Loaded {len(all_docs)} documents ({len(pdf_docs)} PDFs, {len(text_docs)} text files)")
        return normalize_metadata(all_docs)
        
    except Exception as e:
        logger.error("Error loading documents: %s", str(e))
        return None

def create_vector_store(docs: List[Document], persist_dir: str = '../chroma_dv') -> Optional[Chroma]:
    """Create and persist vector store from documents"""
    try:
        # Split documents
        print("Splitting documents...")
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=2000, 
            chunk_overlap=400,
            separators=["\n\n", "\n", " ", ""]
        )
        splitted_docs = splitter.split_documents(docs)
        print(f"Created {len(splitted_docs)} chunks")

        # Create embeddings
        print("Creating embeddings...")
        embedding_model = HuggingFaceEmbeddings(
            model_name="sentence-transformers/all-mpnet-base-v2",
            model_kwargs={'device': 'cpu'},  # Use 'cuda' if GPU available
            encode_kwargs={'normalize_embeddings': True}
        )

        # Create vector store
        vector_store = Chroma(
            embedding_function=embedding_model,
            persist_directory=persist_dir,
            collection_name='upsc_documents'
        )

        # Add documents in batches
        batch_size = 500
        for i in range(0, len(splitted_docs), batch_size):
            batch_docs = splitted_docs[i:i + batch_size]
            doc_ids = [f"doc_{i+j}" for j in range(len(batch_docs))]
            vector_store.add_documents(batch_docs, ids=doc_ids)
            print(f"Inserted batch {i//batch_size + 1} with {len(batch_docs)} documents")

        vector_store.persist()
        print(f"Vector store created successfully in '{persist_dir}' folder!")
        return vector_store
        
    except Exception as e:
        logger.error("Error creating vector store: %s", str(e))
        return None

def check_vector_store_exists(persist_dir: str = '../chroma_dv') -> bool:
    """Check if vector store already exists"""
    return os.path.exists(persist_dir) and os.path.isdir(persist_dir)

def main():
    """Main function to create vector store"""
    # Check if vector store already exists
    if check_vector_store_exists():
        response = input("Vector store already exists. Do you want to recreate it? (y/n): ")
        if response.lower() != 'y':
            print("Operation cancelled.")
            return
    
    # Load documents
    docs = load_documents()
    if not docs:
        return
    
    # Create vector store
    vector_store = create_vector_store(docs)
    if vector_store:
        print("Vector store creation completed successfully!")
    else:
        print("Failed to create vector store.")

if __name__ == "__main__":
    main()