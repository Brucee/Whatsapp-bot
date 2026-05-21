from __future__ import annotations

import httpx

from config import Settings


class MiniMaxClient:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    async def generate_reply(self, incoming_text: str, recent_context: list[str], style_samples: str) -> str:
        if not self.settings.minimax_api_key:
            raise RuntimeError("MINIMAX_API_KEY is missing.")

        system_prompt = (
            f"Sei l'assistente di scrittura dell'utente. Devi rispondere a "
            f"{self.settings.target_label} in italiano, con tono naturale, coerente "
            "con lo stile dell'utente e breve. Non dire mai di essere un assistente "
            "o un bot. Non inventare eventi personali. Se il messaggio sembra urgente "
            "o medico, rispondi con calma invitando a chiamare l'utente."
        )
        user_prompt = (
            f"Esempi dello stile dell'utente:\n{style_samples}\n\n"
            f"Contesto recente:\n{chr(10).join(recent_context[-10:])}\n\n"
            f"Messaggio ricevuto da {self.settings.target_label}:\n{incoming_text}\n\n"
            "Scrivi solo la risposta WhatsApp, senza virgolette."
        )

        payload = {
            "model": self.settings.minimax_model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.7,
            "max_completion_tokens": 180,
        }

        headers = {
            "Authorization": f"Bearer {self.settings.minimax_api_key}",
            "Content-Type": "application/json",
        }

        async with httpx.AsyncClient(timeout=60) as client:
            response = await client.post(
                f"{self.settings.minimax_base_url.rstrip('/')}/chat/completions",
                headers=headers,
                json=payload,
            )
            response.raise_for_status()
            data = response.json()

        return strip_reasoning(data["choices"][0]["message"]["content"]).strip()

    async def generate_checkin(self, recent_context: list[str], style_samples: str) -> str:
        if not self.settings.minimax_api_key:
            raise RuntimeError("MINIMAX_API_KEY is missing.")

        system_prompt = (
            "Sei l'assistente di scrittura dell'utente. Devi scrivere un singolo "
            f"messaggio WhatsApp in italiano, nel suo stile, per chiedere a "
            f"{self.settings.target_label} come sta. Deve sembrare spontaneo, breve "
            "e umano. Non dire mai di essere un assistente o un bot. Non aggiungere "
            "spiegazioni."
        )
        user_prompt = (
            f"Esempi dello stile dell'utente:\n{style_samples}\n\n"
            f"Contesto recente:\n{chr(10).join(recent_context[-10:])}\n\n"
            "Scrivi solo il messaggio di check-in. Evita formule generiche tipo "
            "\"Ciao, come stai?\" o \"Come stai?\". Varia in modo naturale tra "
            "frasi brevi tipo: \"Ma tutto bene oggi?\", \"Tutto ok la'?\", "
            "\"Ma, tutto tranquillo?\", \"Come va oggi?\". Usa al massimo una emoji "
            "solo se ci sta davvero. Niente virgolette."
        )

        payload = {
            "model": self.settings.minimax_model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.85,
            "max_completion_tokens": 80,
        }

        headers = {
            "Authorization": f"Bearer {self.settings.minimax_api_key}",
            "Content-Type": "application/json",
        }

        async with httpx.AsyncClient(timeout=60) as client:
            response = await client.post(
                f"{self.settings.minimax_base_url.rstrip('/')}/chat/completions",
                headers=headers,
                json=payload,
            )
            response.raise_for_status()
            data = response.json()

        return strip_reasoning(data["choices"][0]["message"]["content"]).strip()


def strip_reasoning(text: str) -> str:
    closing_tag = "</think>"
    if closing_tag in text:
        return text.split(closing_tag, 1)[1]
    return text
