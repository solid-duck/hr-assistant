import re
from openai import OpenAI
from hr_assistant.config import Config

client = OpenAI(base_url=Config.AI_API_URL, api_key=Config.AI_API_KEY)


class LLMHelper:

    @staticmethod
    def extract_contact_info(text):
        email_match = re.search(
            r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", text
        )
        phone_match = re.search(
            r"(\+?\d{1,3}[\s.-]?)?(\(?\d{2,4}\)?[\s.-]?)?\d{3,4}[\s.-]?\d{3,4}",
            text,
        )

        name = "Candidato non specificato"
        lines = [line.strip() for line in text.split("\n") if line.strip()]
        for line in lines:
            cleaned = re.sub(r"^[#\*\-:=]+", "", line).strip()
            if cleaned and not cleaned.lower().startswith(
                ("via", "corso", "piazza", "tel", "email", "cv", "curriculum")
            ):
                name = cleaned
                break

        return {
            "name": name,
            "email": email_match.group(0) if email_match else "Non presente",
            "phone": phone_match.group(0) if phone_match else "Non presente",
        }

    @staticmethod
    def create_prompt(context, question, contact_info):
        return f"""
            Dato il seguente contesto estratto dal CV:
            [[[
            {context}
            ]]].
            
            Informazioni estratte dal profilo:
            - Nome: {contact_info['name']}
            - Email: {contact_info['email']}
            - Telefono: {contact_info['phone']}

            Rispondi alla domanda dell'utente: [[[ {question} ]]].
            Spiega per quale motivo il profilo individuato nel file sia il più adatto.
            Menziona sempre il Nome del candidato, la sua Email e il Telefono se disponibili.
            Argomenta la scelta basandoti esclusivamente sul contenuto del testo.
            Se non trovi corrispondenza nel CV, non inventare dettagli.
        """

    @staticmethod
    def chat(messages):
        return client.chat.completions.create(
            model=Config.LLM_MODEL, messages=messages, stream=True
        )