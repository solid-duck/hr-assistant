import os
import shutil
import chainlit as cl
from config import Config
from database import Database
from document_processor import DocumentProcessor
from utils import LLMHelper

AVATAR_PATH = "/public/avatars/hr_assistant.png"

db = Database()

dp = DocumentProcessor()
added, updated, removed = dp.process_documents(db)
print(f"Document sync complete: {added} added, {updated} updated, {removed} removed")


@cl.set_starters
async def set_starters():
    return [
        cl.Starter(
            label="Ricerca candidato",
            message="Cercami un candidato che abbia le competenze di un saldatore",
            icon="/public/idea.svg",
        ),
    ]


@cl.action_callback("db_stats")
async def on_action_stats(action: cl.Action):
    pippo = [
        cl.Action(
            name="db_stats",
            icon="mouse-pointer-click",
            payload={"value": "db_stats"},
            label="Ricalcola Statistiche Database",
        ),
    ]

    db_info = db.get_stats()
    response = await LLMHelper.get_db_stats(db_info)

    msg = cl.Message(
        content=response,
        actions=pippo,
        author="HR Assistant"
    )
    msg.avatar = AVATAR_PATH

    await msg.send()


@cl.action_callback("db_reindex")
async def on_action_reindex(action: cl.Action):
    added, updated, removed = dp.process_documents(db)

    message = (
        f"DB reindicizzato con successo. "
        f"Document sync complete: {added} added, "
        f"{updated} updated, {removed} removed"
    )

    msg = cl.Message(
        content=message,
        author="HR Assistant"
    )
    msg.avatar = AVATAR_PATH

    await msg.send()


@cl.action_callback("db_remove")
async def on_action_remove(action: cl.Action):
    db.delete_collection()

    message = (
        "Il database e' stato completamente rimosso. "
        "E' necessario lanciare il reindex."
    )

    msg = cl.Message(
        content=message,
        author="HR Assistant"
    )
    msg.avatar = AVATAR_PATH

    await msg.send()


@cl.on_chat_start
async def start():
    actions = [
        cl.Action(
            name="db_stats",
            icon="mouse-pointer-click",
            payload={"value": "db_stats"},
            label="Statistiche Database",
        ),
        cl.Action(
            name="db_reindex",
            icon="mouse-pointer-click",
            payload={"value": "db_reindex"},
            label="Reindex Database",
        ),
        cl.Action(
            name="db_remove",
            icon="mouse-pointer-click",
            payload={"value": "db_remove"},
            label="Svuota completamente il Database",
        ),
    ]

    msg = cl.Message(
        content="Informazioni del sistema:",
        actions=actions,
        author="HR Assistant"
    )
    msg.avatar = AVATAR_PATH

    await msg.send()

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


async def _process_and_index_file(file_path: str, file_name: str) -> str:
    documents, metadatas, ids = dp.process_single_document(file_path)

    if documents:
        db.add_documents(documents, metadatas, ids)
        return f"File '{file_name}' caricato e indicizzato con successo."

    return f"Errore nel processare il file '{file_name}'."


async def _file_upload(file) -> str:
    file_name = file.name
    src_file_path = file.path
    dst_file_path = os.path.join(Config.DOCUMENTS_DIR, file_name)

    os.makedirs(Config.DOCUMENTS_DIR, exist_ok=True)

    shutil.move(src_file_path, dst_file_path)

    return await _process_and_index_file(
        dst_file_path,
        file_name
    )


@cl.on_message
async def handle_message(message: cl.Message):
    if message.elements:
        loading_msg = cl.Message(
            content="Caricamento e indicizzazione documenti...",
            author="HR Assistant"
        )
        loading_msg.avatar = AVATAR_PATH

        await loading_msg.send()

        files = [
            file
            for file in message.elements
            if file.name.lower().endswith(
                tuple(DocumentProcessor.SUPPORTED_EXTENSIONS)
            )
        ]

        if files:
            results = [
                await _file_upload(file)
                for file in files
            ]
        else:
            results = ["Nessun file caricato"]

        result_message = "\n".join(results)

        res_msg1 = cl.Message(
            content=result_message,
            author="HR Assistant"
        )
        res_msg1.avatar = AVATAR_PATH

        await res_msg1.send()

        res_msg2 = cl.Message(
            content=f"Caricati {len(files)} file",
            author="HR Assistant"
        )
        res_msg2.avatar = AVATAR_PATH

        await res_msg2.send()

    user_question = message.content

    results = db.query(user_question)

    try:
        filename = results["metadatas"][0][0]["source"]
    except Exception as e:
        error_message = f"An error occurred: {str(e)}"

        err_msg = cl.Message(
            content=error_message,
            author="HR Assistant"
        )
        err_msg.avatar = AVATAR_PATH

        await err_msg.send()

        print(error_message)
        return

    context_lines = DocumentProcessor.read_first_lines(
        os.path.join(
            Config.DOCUMENTS_DIR,
            filename
        ),
        200
    )

    context = (
        f"CONTESTO: nome file "
        f"{results['metadatas'][0][0]['source']} "
        f"ecco il paragrafo piu' significativo: "
        f"{results['documents'][0][0]}"
    )

    candidate_name = await LLMHelper.get_candidate_name(
        context_lines
    )

    prompt = LLMHelper.create_prompt(
        context,
        user_question,
        candidate_name
    )

    messages = cl.user_session.get(
        "messages",
        []
    )

    messages.append(
        {
            "role": "user",
            "content": prompt
        }
    )

    response_message = cl.Message(
        content="",
        author="HR Assistant"
    )
    response_message.avatar = AVATAR_PATH

    await response_message.send()

    try:
        stream = LLMHelper.chat(messages)

        for chunk in stream:
            await response_message.stream_token(
                str(
                    chunk.choices[0].delta.content or ""
                )
            )

        messages.append(
            {
                "role": "assistant",
                "content": response_message.content
            }
        )

        await response_message.update()

    except Exception as e:
        error_message = f"An error occurred: {str(e)}"

        err_msg = cl.Message(
            content=error_message,
            author="HR Assistant"
        )
        err_msg.avatar = AVATAR_PATH

        await err_msg.send()

        print(error_message)

    cl.user_session.set(
        "messages",
        messages
    )