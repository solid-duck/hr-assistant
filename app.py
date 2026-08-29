import os
import chainlit as cl
from hr_assistant.config import Config
from hr_assistant.database import Database
from hr_assistant.document_processor import DocumentProcessor
from hr_assistant.utils import LLMHelper

documents, metadatas, ids = DocumentProcessor.process_documents()

db = Database()
if documents:
    db.add_documents_if_empty(documents, metadatas, ids)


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

        filename = results["metadatas"][0][0]["source"]
        context_lines = DocumentProcessor.read_first_lines(
            os.path.join(Config.DOCUMENTS_DIR, filename), 10
        )

        context = f"CONTESTO: nome file {results['metadatas'][0][0]['source']} ecco il paragrafo piu' significativo: {results['documents'][0][0]}"

        candidate_name = await LLMHelper.get_candidate_name(context_lines)
        prompt = LLMHelper.create_prompt(context, user_question, candidate_name)

        messages = cl.user_session.get("messages", [])
        messages.append({"role": "user", "content": prompt})

        step.output = "Analisi completata. Generazione risposta..."

    response_message = cl.Message(content="")
    await response_message.send()

    try:
        stream = LLMHelper.chat(messages)

        for chunk in stream:
            content = chunk.choices[0].delta.content
            if content:
                await response_message.stream_token(str(content))

        messages.append({"role": "assistant", "content": response_message.content})
        await response_message.update()

    except Exception as e:
        error_message = f"An error occurred: {str(e)}"
        await cl.Message(content=error_message).send()

    cl.user_session.set("messages", messages)