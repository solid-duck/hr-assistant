import os
import chainlit as cl
from hr_assistant.config import DOCUMENTS_DIR
from hr_assistant.database import Database
from hr_assistant.document_processor import DocumentProcessor
from hr_assistant.utils import chat, create_prompt, get_db_stats

db = Database()


@cl.action_callback("db_stats")
async def on_db_stats(action: cl.Action):
    await action.remove()

    db_info = db.get_stats()

    msg = cl.Message(content="Calcolo delle statistiche in corso...")
    await msg.send()

    try:
        response = get_db_stats(db_info)
        msg.content = response
        await msg.update()
    except Exception as e:
        msg.content = f"Errore durante il recupero delle statistiche: {str(e)}"
        await msg.update()


@cl.action_callback("db_reindex")
async def on_db_reindex(action: cl.Action):
    await action.remove()
    added, updated, removed = DocumentProcessor.process_documents(db)
    message = f"DB reindicizzato con successo. Sincronizzazione: {added} aggiunti, {updated} aggiornati, {removed} rimossi."
    await cl.Message(content=message).send()


@cl.on_chat_start
async def start():
    added, updated, removed = DocumentProcessor.process_documents(db)
    print(
        f"Document sync complete: {added} added, {updated} updated, {removed} removed"
    )

    actions = [
        cl.Action(
            name="db_stats",
            value="db_stats",
            payload={"action": "db_stats"},
            icon="mouse-pointer-click",
            label="Statistiche Database",
        ),
        cl.Action(
            name="db_reindex",
            value="db_reindex",
            payload={"action": "db_reindex"},
            icon="mouse-pointer-click",
            label="Reindex Database",
        ),
    ]

    await cl.Message(content="Informazioni del sistema:", actions=actions).send()

    cl.user_session.set(
        "messages",
        [
            {
                "role": "system",
                "content": """
                    Sei un assistente specializzato nel mondo HR, rispondi in modo professionale, sintetico e pragmatico.
                    Il tuo ruolo è individuare il candidato ideale rispetto alle richieste dell'utente.
                """,
            }
        ],
    )


@cl.on_message
async def handle_message(message: cl.Message):
    user_question = message.content
    results = db.query(user_question, 3)

    if not results or not results.get("metadatas") or not results["metadatas"][0]:
        await cl.Message(content="Nessun documento trovato nel database.").send()
        return

    filename = results["metadatas"][0][0]["source"]
    candidate_info = DocumentProcessor.read_first_lines(
        os.path.join(DOCUMENTS_DIR, filename), 10
    )

    context = f"CONTESTO: nome file {results['metadatas'][0][0]['source']} ecco il paragrafo piu' significativo: {results['documents'][0][0]}, qui trovi le informazioni del candidato: {candidate_info}"

    prompt = create_prompt(context, user_question)

    messages = cl.user_session.get("messages", [])
    messages.append({"role": "user", "content": prompt})

    response_message = cl.Message(content="")
    await response_message.send()

    try:
        stream = chat(messages)

        for chunk in stream:
            await response_message.stream_token(
                str(chunk.choices[0].delta.content or "")
            )

        messages.append({"role": "assistant", "content": response_message.content})
        await response_message.update()

    except Exception as e:
        error_message = f"An error occurred: {str(e)}"
        await cl.Message(content=error_message).send()

    cl.user_session.set("messages", messages)