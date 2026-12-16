import time


def prepare_document(chunk):
    # Prepare the text for embedding
    return f"title: none | text: {chunk}"

def prepare_query(question):
    # Prepare the query for embedding
    return f"task: Search result | query: {question}"

def embeding_texts(client, model, chunks):

    vectors = []

    for i, chunk in enumerate(chunks):
        try:
            response = client.models.embed_content(model=model, contents=chunk)
            vector = response.embeddings[0].values
            time.sleep(0.75)
        except Exception as e:
            raise RuntimeError(f"Embeding failed for text {i}: {type(e).__name__} {e}")
        vectors.append(vector)
    return vectors