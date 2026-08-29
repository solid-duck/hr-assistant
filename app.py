import os
import chainlit as cl
from hr_assistant.config import Config
from hr_assistant.database import Database
from hr_assistant.document_processor import DocumentProcessor
from hr_assistant.utils import LLMHelper

db = Database()
added, updated, removed = DocumentProcessor.process_documents(db)


@cl.on_chat_start
def start():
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

    async with cl.Step(name="Ricerca e analisi CV in corso...") as step:
        step.input = user_question

        results = db.query(user_question)

        if not results or not results["documents"][0]:
            await cl.Message(
                content="Nessun profilo corrispondente trovato nei CV presenti."
            ).send()
            return

        filename = results["metadatas"][0][0]["source"]
        file_path = os.path.join(Config.DOCUMENTS_DIR, filename)

        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            full_file_content = f.read()

        contact_info = LLMHelper.extract_contact_info(full_file_content)

        context = f"File: {filename} | Contenuto rilevante: {results['documents'][0][0]}"
        prompt = LLMHelper.create_prompt(context, user_question, contact_info)

        messages = cl.user_session.get("messages", [])
        messages.append({"role": "user", "content": prompt})

        step.output = (
            f"Analisi completata. Candidato identificato: {contact_info['name']}"
        )

    response_message = cl.Message(content="")
    await response_message.send()

    try:
        stream = LLMHelper.chat(messages)

        for chunk in stream:
            content = chunk.choices[0].delta.content
            if content:
                await response_message.stream_token(str(content))

        messages.append(
            {"role": "assistant", "content": response_message.content}
        )
        await response_message.update()

    except Exception as e:
        error_message = f"Si è verificato un errore: {str(e)}"
        await cl.Message(content=error_message).send()

    cl.user_session.set("messages", messages)