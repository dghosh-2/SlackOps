"""Build the FAISS index from the markdown knowledge base.

Run with: ``npm run ingest`` (or ``python -m app.rag.ingest`` from ``backend/``).
Reads every ``*.md`` file in ``app/knowledge/``, splits it into chunks, embeds
with OpenAI, and writes the index to ``backend/data/faiss/``.
"""

from __future__ import annotations

import sys

from app.config import load_settings_or_exit


def main() -> int:
    settings = load_settings_or_exit()
    settings.ensure_dirs()

    knowledge_dir = settings.knowledge_dir
    md_files = sorted(knowledge_dir.glob("*.md"))
    if not md_files:
        print(f"No markdown files found in {knowledge_dir}", file=sys.stderr)
        return 1

    # Imported here so the friendly config error fires before heavy imports.
    from langchain_community.vectorstores import FAISS
    from langchain_core.documents import Document
    from langchain_openai import OpenAIEmbeddings
    from langchain_text_splitters import RecursiveCharacterTextSplitter

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=800,
        chunk_overlap=120,
        separators=["\n## ", "\n### ", "\n\n", "\n", " ", ""],
    )

    documents: list[Document] = []
    for path in md_files:
        text = path.read_text(encoding="utf-8")
        for chunk in splitter.split_text(text):
            documents.append(
                Document(page_content=chunk, metadata={"source": path.name})
            )

    print(f"Embedding {len(documents)} chunks from {len(md_files)} documents...")

    embeddings = OpenAIEmbeddings(
        model=settings.embedding_model, api_key=settings.openai_api_key
    )
    vectorstore = FAISS.from_documents(documents, embeddings)
    vectorstore.save_local(str(settings.faiss_dir))

    print(f"FAISS index written to {settings.faiss_dir}")
    print("Done. The agent will now answer with grounded context.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
