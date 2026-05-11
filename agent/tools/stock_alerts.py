"""
Tool 3 — Alertes de stock
Vérifie automatiquement quels ingrédients sont sous leur seuil d'alerte
et génère une liste de commandes à passer.
"""

import os
from typing import Optional
from notion_client import Client
from langchain_core.tools import tool

notion = Client(auth=os.getenv("NOTION_TOKEN"))
DB_STOCKS = os.getenv("NOTION_DB_STOCKS")

_DS_CACHE: dict[str, str] = {}


def _data_source_id(database_id: str) -> str:
    if database_id not in _DS_CACHE:
        db = notion.databases.retrieve(database_id=database_id)
        _DS_CACHE[database_id] = db["data_sources"][0]["id"]
    return _DS_CACHE[database_id]


def _get_text(prop) -> str:
    if not prop:
        return ""
    t = prop.get("type")
    if t == "title":
        parts = prop.get("title", [])
    elif t == "rich_text":
        parts = prop.get("rich_text", [])
    else:
        return ""
    return "".join(p.get("plain_text", "") for p in parts)


def _get_number(prop) -> Optional[float]:
    if not prop:
        return None
    return prop.get("number")


def _get_select(prop) -> str:
    if not prop:
        return ""
    sel = prop.get("select")
    return sel.get("name", "") if sel else ""


def _get_email(prop) -> str:
    if not prop:
        return ""
    return prop.get("email", "") or ""


@tool
def verifier_alertes_stock() -> str:
    """
    Vérifie tous les stocks et identifie les ingrédients sous leur seuil d'alerte.
    Retourne une liste claire des produits à commander en urgence, avec le fournisseur associé.
    Utile pour : 'Qu'est-ce que j'ai besoin de commander ?', 'Fais le point sur mes stocks.'
    """
    try:
        results = notion.data_sources.query(data_source_id=_data_source_id(DB_STOCKS))
        pages = results.get("results", [])

        alertes = []
        ok = []

        for page in pages:
            props = page["properties"]
            nom = _get_text(props.get("Ingrédient"))
            quantite = _get_number(props.get("Quantité en stock"))
            unite = _get_select(props.get("Unité"))
            seuil = _get_number(props.get("Seuil alerte"))
            fournisseur = _get_select(props.get("Fournisseur"))
            email_four = _get_email(props.get("Email fournisseur"))
            prix = _get_number(props.get("Prix unitaire (€)"))

            if quantite is None or seuil is None:
                continue

            if quantite <= seuil:
                manque = seuil - quantite
                alertes.append(
                    f"⚠️  {nom}\n"
                    f"   Stock actuel : {quantite} {unite} (seuil : {seuil} {unite})\n"
                    f"   Manque estimé : {manque:.1f} {unite}\n"
                    f"   Fournisseur : {fournisseur} — {email_four}\n"
                    f"   Prix unitaire : {prix}€/{unite}"
                )
            else:
                ok.append(f"✅ {nom} : {quantite} {unite}")

        if not alertes:
            ok_str = "\n".join(ok)
            return f"🎉 Tous les stocks sont au-dessus des seuils d'alerte !\n\n{ok_str}"

        alertes_str = "\n\n".join(alertes)
        ok_str = "\n".join(ok) if ok else "—"

        return (
            f"🚨 {len(alertes)} ingrédient(s) à commander en priorité :\n\n"
            f"{alertes_str}\n\n"
            f"─────────────────────\n"
            f"Stocks OK ({len(ok)}) :\n{ok_str}"
        )

    except Exception as e:
        return f"Erreur lors de la vérification des alertes : {str(e)}"
