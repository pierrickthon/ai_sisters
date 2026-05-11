"""
Tool 2 — Envoi d'email fournisseur + enregistrement dans Notion
Génère et envoie un email de commande à un fournisseur,
puis enregistre la commande dans la table "Commandes Fournisseurs" de Notion.
"""

import os
import smtplib
from datetime import date
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from notion_client import Client
from langchain_core.tools import tool

notion = Client(auth=os.getenv("NOTION_TOKEN"))
DB_COMMANDES = os.getenv("NOTION_DB_COMMANDES")

_DS_CACHE: dict[str, str] = {}


def _data_source_id(database_id: str) -> str:
    if database_id not in _DS_CACHE:
        db = notion.databases.retrieve(database_id=database_id)
        _DS_CACHE[database_id] = db["data_sources"][0]["id"]
    return _DS_CACHE[database_id]


def _envoyer_smtp(to_email: str, subject: str, body: str) -> bool:
    """Envoie l'email via Mailtrap SMTP."""
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = os.getenv("MAILTRAP_FROM", "madeleine@boulangerie-crouton.fr")
    msg["To"] = to_email
    msg.attach(MIMEText(body, "plain", "utf-8"))

    with smtplib.SMTP(
        os.getenv("MAILTRAP_HOST", "sandbox.smtp.mailtrap.io"),
        int(os.getenv("MAILTRAP_PORT", "2525")),
    ) as server:
        server.login(
            os.getenv("MAILTRAP_USER", ""),
            os.getenv("MAILTRAP_PASS", ""),
        )
        server.sendmail(msg["From"], to_email, msg.as_string())
    return True


def _enregistrer_notion(
    ingredient: str,
    quantite: str,
    fournisseur: str,
    email_four: str,
    statut: str,
) -> None:
    """Écrit la commande dans la table Commandes Fournisseurs de Notion."""
    reference = f"CMD-{date.today().isoformat()}-{ingredient}"
    notion.pages.create(
        parent={"data_source_id": _data_source_id(DB_COMMANDES)},
        properties={
            "Référence commande": {"title": [{"text": {"content": reference}}]},
            "Produits commandés": {
                "rich_text": [{"text": {"content": f"{quantite} de {ingredient}"}}]
            },
            "Fournisseur": {"select": {"name": fournisseur}},
            "Email envoyé à": {"email": email_four},
            "Date commande": {"date": {"start": date.today().isoformat()}},
            "Statut": {"select": {"name": statut}},
        },
    )


@tool
def envoyer_commande_fournisseur(
    ingredient: str,
    quantite: str,
    fournisseur: str,
    email_fournisseur: str,
    message_complementaire: str = "",
) -> str:
    """
    Envoie un email de commande à un fournisseur et enregistre la commande dans Notion.

    Paramètres :
    - ingredient : nom de l'ingrédient à commander (ex: 'Farine T65')
    - quantite : quantité avec unité (ex: '50 kg')
    - fournisseur : nom du fournisseur (ex: 'Minoterie Dupont')
    - email_fournisseur : adresse email du fournisseur
    - message_complementaire : précisions supplémentaires optionnelles

    Utile pour : 'Prépare-moi un mail pour commander 50kg de farine T65 chez Minoterie Dupont'
    """
    subject = f"Commande — {ingredient} — Boulangerie Croûton"

    body = f"""Bonjour,

Je me permets de vous contacter pour passer une commande pour ma boulangerie.

Produit souhaité : {ingredient}
Quantité : {quantite}
{f"Précisions : {message_complementaire}" if message_complementaire else ""}

Merci de confirmer la réception de cette commande et de m'indiquer le délai de livraison.

Cordialement,
Madeleine Croûton
Boulangerie Croûton
madeleine@boulangerie-crouton.fr
"""

    email_erreur = ""
    notion_erreur = ""
    try:
        _envoyer_smtp(email_fournisseur, subject, body)
        email_ok = True
    except Exception as e:
        email_ok = False
        email_erreur = str(e)

    try:
        statut = "Envoyée" if email_ok else "Erreur envoi"
        _enregistrer_notion(ingredient, quantite, fournisseur, email_fournisseur, statut)
        notion_ok = True
    except Exception as e:
        notion_ok = False
        notion_erreur = str(e)

    lines = []
    if email_ok:
        lines.append(f"✅ Email envoyé à {fournisseur} ({email_fournisseur})")
    else:
        lines.append(f"❌ Échec envoi email : {email_erreur}")

    if notion_ok:
        lines.append("✅ Commande enregistrée dans Notion")
    else:
        lines.append(f"❌ Échec enregistrement Notion : {notion_erreur}")

    lines.append(f"\nRécapitulatif : {quantite} de {ingredient} commandés chez {fournisseur}.")
    return "\n".join(lines)
