"""
app.py — Interface Chainlit
Point d'entrée de l'application. Lance l'interface de chat pour Madeleine.
"""

import chainlit as cl
from agent.agent import run_agent

# Historique de conversation par session
conversation_history: list = []


WELCOME = (
    "Bonjour Madeleine ! 🥐 C'est Miette, votre assistante boulangerie. "
    "Je suis là pour vous aider à suivre vos stocks, vos ventes et vos commandes fournisseurs. "
    "Qu'est-ce que je peux faire pour vous aujourd'hui ?"
)


@cl.on_chat_start
async def on_chat_start():
    """Initialise la session et envoie le message de bienvenue."""
    cl.user_session.set("history", [])
    await cl.Message(content=WELCOME, author="Miette 🥐").send()


@cl.on_message
async def on_message(message: cl.Message):
    """Traite chaque message de Madeleine."""
    history: list = cl.user_session.get("history", [])

    # Ajoute le message utilisateur à l'historique
    history.append({"role": "user", "content": message.content})
    
    async with cl.Step(name="Miette réfléchit…", show_input=False):
        response = run_agent(history)

    # Ajoute la réponse à l'historique
    history.append({"role": "assistant", "content": response})
    cl.user_session.set("history", history)

    await cl.Message(content=response, author="Miette 🥐").send()