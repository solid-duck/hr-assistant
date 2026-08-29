from hr_assistant.config import Config
from openai import OpenAI

client = OpenAI(base_url=Config.AI_API_URL, api_key=Config.AI_API_KEY)


class LLMHelper:

    @staticmethod
    def chat(messages):
        return client.chat.completions.create(
            model=Config.LLM_MODEL, messages=messages, stream=True
        )

    @staticmethod
    async def get_candidate_name(context):
        response = client.chat.completions.create(
            model=Config.LLM_MODEL_LOW,
            messages=[
                {
                    "role": "user",
                    "content": f"""
                      Dato il seguente contesto individua il nome e cognome del candidato e ritorna solo il nome e cognome del candidato. Quello che sto per fornirti e' il curriculum vitae del candidato: {context}
                      """,
                }
            ],
        )
        return response.choices[0].message.content

    @staticmethod
    async def get_db_stats(context):
        response = client.chat.completions.create(
            model=Config.LLM_MODEL_LOW,
            messages=[
                {
                    "role": "user",
                    "content": f"""
                      Il tuo compito è quello di descrivere in modo testuale, ma sintetico, le statistiche legate al database dei frammenti indicizzati da questo sistema. Ecco le informazioni necessarie per le statistiche da fornire: {context}
                      """,
                }
            ],
        )
        return response.choices[0].message.content

    @staticmethod
    def create_prompt(context, question, candidate_name):
        return f"""
            Analizza il seguente contesto estratto dal CV e la richiesta dell'utente per presentare la candidatura in modo chiaro e strutturato.

            CONTESTO COMPLETO:
            [[[
            {context}
            ]]]

            DOMANDA UTENTE:
            [[[ {question} ]]]

            Struttura la tua risposta usando esattamente questo formato organizzato in punti salienti:

            ### Profilo Selezionato

            * **Nome e Cognome**: **{candidate_name}**
            * **Email**: [indirizzo email se presente nel testo, altrimenti "Non specificata"](mailto:indirizzo_email)
            * **Telefono**: Numero di cellulare se presente, altrimenti "Non specificato"
            * **Skill Chiave**: Lista puntata delle competenze principali estratte dal contesto rilevanti per la richiesta.
            * **File Sorgente**: Nome del file origine.

            ---

            ### Perché questo candidato è idoneo
            Spiega brevemente e in modo naturale perché il profilo risponde alla richiesta dell'utente basandoti sui dati estratti.
        """