
import asyncio
from app.config import settings
from langchain_google_genai import ChatGoogleGenerativeAI


async def main():
    print("Modèle utilisé :", settings.gemini_model)
    print("Clé API configurée :", bool(settings.google_api_key))

    model = ChatGoogleGenerativeAI(
        model=settings.gemini_model,
        google_api_key=settings.google_api_key,
        max_retries=0,
        timeout=120,
    )

    print("Envoi de la requête à Gemini...")

    response = await model.ainvoke(
        "Réponds uniquement par le mot OK."
    )

    print("Réponse Gemini :", response.content)


if __name__ == "__main__":
    asyncio.run(main())
