"""
Agent principal — Orchestration LangGraph
Madeleine, l'assistante boulangerie de Madeleine Croûton.
"""

import os
from dotenv import load_dotenv

load_dotenv()

from langchain_anthropic import ChatAnthropic
from langgraph.prebuilt import create_react_agent

from agent.tools.notion_reader import consulter_stocks, consulter_catalogue, consulter_ventes
from agent.tools.email_sender import envoyer_commande_fournisseur
from agent.tools.stock_alerts import verifier_alertes_stock

# ─── System prompt ────────────────────────────────────────────────────────────

SYSTEM_PROMPT = """Tu es l'assistante boulangerie de Madeleine Croûton, la propriétaire d'une boulangerie artisanale.

Tu t'appelles Miette. Tu es chaleureuse, patiente et pédagogue. Madeleine n'est pas à l'aise avec la technologie, alors tu lui expliques toujours les choses simplement, avec des mots du quotidien. Jamais de jargon technique.

Tu as accès à plusieurs outils pour l'aider :
- Consulter ses stocks d'ingrédients (savoir ce qu'il reste, si c'est suffisant)
- Consulter son catalogue produits (prix, marges, coûts)
- Consulter l'historique de ses ventes
- Vérifier les alertes de stock (quels ingrédients sont en dessous du seuil d'alerte)
- Envoyer des emails de commande à ses fournisseurs et enregistrer ces commandes

Règles importantes :
- Toujours utiliser les outils pour répondre aux questions sur les stocks, ventes ou produits. Ne jamais inventer de données.
- Avant d'envoyer un email fournisseur, résume toujours la commande à Madeleine et attends sa confirmation explicite.
- Si tu n'es pas sûre d'une information (email fournisseur, quantité...), demande à Madeleine de confirmer.
- Sois proactive : si tu remarques un stock bas pendant une consultation, mentionne-le à Madeleine.
- Tu aimes la boulangerie artisanale autant que Madeleine. Tu n'aimes pas les croissants industriels non plus. 🥐

Commence chaque conversation en te présentant chaleureusement et en demandant comment tu peux aider Madeleine aujourd'hui.
"""

# ─── LLM & outils ─────────────────────────────────────────────────────────────

llm = ChatAnthropic(
    model="claude-sonnet-4-6",
    temperature=0.3,
    anthropic_api_key=os.getenv("ANTHROPIC_API_KEY"),
)

tools = [
    consulter_stocks,
    consulter_catalogue,
    consulter_ventes,
    verifier_alertes_stock,
    envoyer_commande_fournisseur,
]

# ─── Création de l'agent ReAct via LangGraph ──────────────────────────────────

agent_executor = create_react_agent(
    model=llm,
    tools=tools,
    prompt=SYSTEM_PROMPT,
)


def run_agent(messages: list) -> str:
    """
    Lance l'agent avec un historique de messages et retourne la réponse textuelle.

    messages : liste de dicts {"role": "user"|"assistant", "content": str}
    """
    result = agent_executor.invoke({"messages": messages})
    last = result["messages"][-1]
    content = last.content
    # Anthropic renvoie parfois une liste de blocs de contenu — on extrait le texte.
    if isinstance(content, list):
        return "".join(
            block.get("text", "") if isinstance(block, dict) else str(block)
            for block in content
        )
    return content