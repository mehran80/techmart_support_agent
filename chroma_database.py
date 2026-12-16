import chromadb

from embedding import prepare_document, prepare_query, embeding_texts

def get_collection(client, model, chunks, ids, metas, collection_name="docs"):
    db = chromadb.PersistentClient(path="chroma_db")
    opts = {"hnsw:space": "cosine"}
    collection = db.get_or_create_collection(name=collection_name, metadata=opts)

    
    if collection.count() == len(chunks):
        
        return collection
        
    db.delete_collection(collection_name)
    collection = db.get_or_create_collection(name=collection_name, metadata=opts)

    vectors = embeding_texts(client, model, [prepare_document(chunk) for chunk in chunks])
    assert len(vectors) == len(chunks), "Mismatch between number of vectors and chunks"
    collection.add(
        ids=ids,
        documents=chunks,
        embeddings=vectors,
        metadatas=metas
    )

    return collection

def search_collection(client, model, collection, question, top_k=3):
    query_vector = embeding_texts(client, model, [prepare_query(question)])[0]
    results = collection.query(
        query_embeddings=[query_vector],
        n_results=top_k,
        include=["documents", "metadatas", "distances"],
    )

    hits = []

    for doc, meta, dis in zip(results["documents"][0], results["metadatas"][0], results["distances"][0]):
        hits.append({
            "document": doc,
            "metadata": meta,
            "distance": 1 - dis
        })
    return hits
