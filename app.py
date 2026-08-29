import os
import chainlit as cl

os.environ["ANONYMIZED_TELEMETRY"] = "False"

from hr_assistant.config import Config
from hr_assistant.database import Database
from hr_assistant.document_processor import DocumentProcessor
from hr_assistant.utils import LLMHelper

db = Database()

added, updated, removed = DocumentProcessor.process_documents(db)
print(f"Document sync complete: {added} added, {updated} updated, {removed} removed")


@cl.action_callback("db_stats")
async def on_action_stats(action: cl.Action):
    await action.remove()
    db_info = db.get_stats()
    response = await LLMHelper.get_db_stats(db_info)
    await cl.Message(content=response).send()


@cl.action_callback("db_reindex")
async def on_action_reindex(action: cl.Action):
    await action.remove()
    added, updated, removed = DocumentProcessor.process_documents(db)
    message = f"DB reindicizzato con successo. Document sync complete: {added} added, {updated} updated, {removed} removed"
    await cl.Message(content=message).send()


@cl.on_chat_start
async def start():
    actions = [
        cl.Action(
            name="db_stats",
            value="db_stats",
            payload={"value": "db_stats"},
            icon="mouse-pointer-click",
            label="Statistiche Database",
        ),
        cl.Action(
            name="db_reindex",
            value="db_reindex",
            payload={"value": "db_reindex"},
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
                    Sei un assistente specializzato nel mondo HR, rispondi in modo professionale, sintetico e organizzato.
                    Il tuo ruolo è presentare i candidati estrapolando i dati in punti salienti ben leggibili.
                """,
            }
        ],
    )


@cl.on_message
async def handle_message(message: cl.Message):
    user_question = message.content
    results = db.query(user_question, n_results=1)

    if not results or not results.get("metadatas") or not results["metadatas"][0]:
        await cl.Message(content="Nessun documento trovato nel database.").send()
        return

    filename = results["metadatas"][0][0]["source"]
    context_lines = DocumentProcessor.read_first_lines(
        os.path.join(Config.DOCUMENTS_DIR, filename), 200
    )
    full_file_content = "\n".join(context_lines)

    context = f"NOME FILE: {filename}\nFRAMMENTO RILEVANTE: {results['documents'][0][0]}\nTESTO COMPLETO DOCUMENTO:\n{full_file_content}"

    candidate_name = await LLMHelper.get_candidate_name(context_lines)
    prompt = LLMHelper.create_prompt(context, user_question, candidate_name)

    messages = cl.user_session.get("messages", [])
    messages.append({"role": "user", "content": prompt})

    response_message = cl.Message(content="")
    await response_message.send()

    try:
        stream = LLMHelper.chat(messages)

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