import os
import asyncio
from dotenv import load_dotenv
from typing import List

# LlamaIndex components
from llama_index.core import SimpleDirectoryReader, Document
from llama_index.readers.file import UnstructuredReader
from llama_index.readers.web import UnstructuredURLLoader
from llama_index.core.node_parser import SentenceSplitter
from llama_index.core.ingestion import IngestionPipeline, IngestionCache
from llama_index.storage.kvstore.redis import RedisKVStore as RedisCache
from llama_index.embeddings.google_genai import GoogleGenAIEmbedding
from llama_index.vector_stores.azureaisearch import (
    AzureAISearchVectorStore,
    IndexManagement,
    MetadataIndexFieldType,
)

# Azure components
from azure.core.credentials import AzureKeyCredential
from azure.search.documents.indexes import SearchIndexClient

# Custom components
from .custom_components import CitationBuilder, PatchedYoutubeTranscriptReader

# Load environment variables from .env file
load_dotenv()

def run_ingestion_pipeline(file_paths: List[str], urls: List[str], yt_links: List[str]):
    """
    Runs the full ingestion pipeline based on the provided sources.
    """
    print("--- Starting Ingestion Pipeline ---")

    # --- 1. Load Credentials ---
    print("Loading credentials...")
    google_api_key = os.getenv("GOOGLE_API_KEY")
    azure_ai_search_endpoint = os.getenv("AZURE_AI_SEARCH_ENDPOINT")
    azure_ai_search_key = os.getenv("AZURE_AI_SEARCH_KEY")

    if not all([google_api_key, azure_ai_search_endpoint, azure_ai_search_key]):
        raise ValueError("Required environment variables are not set.")

    os.environ["GOOGLE_API_KEY"] = google_api_key
    print("Credentials loaded.")

    # --- 2. Multi-Source Loading ---
    print("Starting multi-source loading...")
    file_documents, web_documents, youtube_documents = [], [], []

    # File loader
    if file_paths:
        file_extractor_map = {
            ".pdf": UnstructuredReader(),
            ".docx": UnstructuredReader(),
            ".pptx": UnstructuredReader(),
            ".xlsx": UnstructuredReader(),
        }
        for file_path in file_paths:
            reader = SimpleDirectoryReader(input_files=[file_path], file_extractor=file_extractor_map)
            file_documents.extend(reader.load_data())

    # Web loader
    if urls:
        loader = UnstructuredURLLoader(urls=urls, continue_on_failure=True)
        web_documents = loader.load_data()

    # YouTube loader
    if yt_links:
        loader = PatchedYoutubeTranscriptReader()
        youtube_documents = loader.load_data(ytlinks=yt_links)

    print(f"Loaded {len(file_documents)} file(s), {len(web_documents)} web page(s), and {len(youtube_documents)} YouTube transcript(s).")

    # --- 3. Critical Step: Metadata Normalization ---
    print("Normalizing metadata...")
    all_documents = file_documents + web_documents + youtube_documents
    normalized_documents = []
    for doc in all_documents:
        new_metadata = {}
        if "file_name" in doc.metadata:
            new_metadata["source_link"] = doc.metadata["file_name"]
        elif "video_id" in doc.metadata:
            new_metadata["source_link"] = f"https://www.youtube.com/watch?v={doc.metadata['video_id']}"
        elif doc.id_ and doc.id_.startswith("http"):
            new_metadata["source_link"] = doc.id_
        else:
            new_metadata["source_link"] = "Unknown Source"

        if "page_label" in doc.metadata:
            new_metadata["source_page"] = doc.metadata["page_label"]
        else:
            new_metadata["source_page"] = None

        new_metadata.update(doc.metadata)
        doc.metadata = new_metadata
        normalized_documents.append(doc)
    print("Metadata normalization complete.")

    # --- 4. Transformation and Embedding Pipeline Setup ---
    print("Setting up transformation and embedding pipeline...")
    # Embedding Model
    embed_model = GoogleGenAIEmbedding(model_name="gemini-embedding-001")
    EMBEDDING_DIM = 3072

    # Azure AI Search Vector Store
    credential = AzureKeyCredential(azure_ai_search_key)
    index_name = "llamaindex-rag-index"
    index_client = SearchIndexClient(endpoint=azure_ai_search_endpoint, credential=credential)

    metadata_fields = {
        "source_link": ("link", MetadataIndexFieldType.STRING),
        "source_page": ("page_number", MetadataIndexFieldType.STRING),
        "citation_info": ("citation", MetadataIndexFieldType.STRING),
        "file_name": "file_name",
    }

    vector_store = AzureAISearchVectorStore(
        search_or_index_client=index_client,
        index_name=index_name,
        index_management=IndexManagement.CREATE_IF_NOT_EXISTS,
        embedding_dimensionality=EMBEDDING_DIM,
        id_field_key="id",
        embedding_field_key="embedding",
        chunk_field_key="chunk",
        doc_id_field_key="doc_id",
        metadata_string_field_key="metadata",
        filterable_metadata_field_keys=metadata_fields,
    )

    # Transformations
    text_splitter = SentenceSplitter(chunk_size=1024, chunk_overlap=100)
    citation_builder = CitationBuilder()

    # Caching
    ingest_cache = IngestionCache(
        cache=RedisCache.from_host_and_port(host="127.0.0.1", port=6379),
        collection="rag_pipeline_cache"
    )

    # --- 5. Assemble and Run the Pipeline ---
    pipeline = IngestionPipeline(
        transformations=[text_splitter, citation_builder, embed_model],
        vector_store=vector_store,
        cache=ingest_cache,
    )

    print("Pipeline setup complete.")

    print("Running ingestion pipeline...")
    pipeline.run(documents=normalized_documents, show_progress=True, num_workers=4)
    print("--- Ingestion Pipeline Finished ---")
