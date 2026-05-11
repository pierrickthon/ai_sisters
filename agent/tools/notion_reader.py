"""
Tool 1 — Lecture de la base de données Notion
Permet à l'agent de consulter les stocks, le catalogue produits et l'historique des ventes.
"""

import os
from typing import Optional
from notion_client import Client
from langchain_core.tools import tool

notion = Client(auth=os.getenv("NOTION_TOKEN"))

DB_STOCKS = os.getenv("NOTION_DB_STOCKS")
DB_CATALOGUE = os.getenv("NOTION_DB_CATALOGUE")
DB_VENTES = os.getenv("NOTION_DB_VENTES")

# notion-client 3.0 : il faut passer par data_sources.query, pas databases.query.
# On résout database_id -> data_source_id une fois et on garde en cache.
_DS_CACHE: dict[str, str] = {}


def _data_source_id(database_id: str) -> str:
    if database_id not in _DS_CACHE:
        db = notion.databases.retrieve(database_id=database_id)
        _DS_CACHE[database_id] = db["data_sources"][0]["id"]
    return _DS_CACHE[database_id]


def _get_text(prop) -> str:
    """Extrait le texte d'une propriété Notion (title ou rich_text)."""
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


def _get_formula_number(prop) -> Optional[float]:
    if not prop:
        return None
    f = prop.get("formula") or {}
    if f.get("type") == "number":
        return f.get("number")
    return None


def _get_select(prop) -> str:
    if not prop:
        return ""
    sel = prop.get("select")
    return sel.get("name", "") if sel else ""


def _get_email(prop) -> str:
    if not prop:
        return ""
    return prop.get("email", "") or ""


def _periode_to_filter(periode: str) -> Optional[dict]:
    """Traduit un mot-clé français en filtre Notion sur la propriété Date."""
    p = (periode or "").lower()
    if not p:
        return None
    if "semaine" in p or "7 jour" in p:
        return {"property": "Date", "date": {"past_week": {}}}
    if "mois" in p or "30 jour" in p:
        return {"property": "Date", "date": {"past_month": {}}}
    if "année" in p or "an " in p or " ans" in p or "12 mois" in p:
        return {"property": "Date", "date": {"past_year": {}}}
    return None


@tool
def consulter_stocks(ingredient: str = "") -> str:
    """
    Consulte les stocks d'ingrédients de la boulangerie depuis Notion.
    Si 'ingredient' est fourni, filtre sur cet ingrédient précis.
    Sinon, retourne tous les stocks.
    Utile pour répondre à : 'Il me reste combien de beurre ?', 'Quels ingrédients sont en rupture ?'
    """
    try:
        results = notion.data_sources.query(data_source_id=_data_source_id(DB_STOCKS))
        pages = results.get("results", [])

        lignes = []
        for page in pages:
            props = page["properties"]
            nom = _get_text(props.get("Ingrédient"))
            if ingredient and ingredient.lower() not in nom.lower():
                continue
            quantite = _get_number(props.get("Quantité en stock"))
            unite = _get_select(props.get("Unité"))
            seuil = _get_number(props.get("Seuil alerte"))
            fournisseur = _get_select(props.get("Fournisseur"))
            email_four = _get_email(props.get("Email fournisseur"))
            prix = _get_number(props.get("Prix unitaire (€)"))

            alerte = ""
            if quantite is not None and seuil is not None and quantite <= seuil:
                alerte = " ⚠️ STOCK BAS"

            ligne = (
                f"• {nom} : {quantite} {unite}{alerte}\n"
                f"  Seuil alerte : {seuil} {unite} | Prix : {prix}€/{unite}\n"
                f"  Fournisseur : {fournisseur} ({email_four})"
            )
            lignes.append(ligne)

        if not lignes:
            return f"Aucun ingrédient trouvé{' pour : ' + ingredient if ingredient else ''}."
        return "📦 Stocks ingrédients :\n\n" + "\n\n".join(lignes)

    except Exception as e:
        return f"Erreur lors de la consultation des stocks : {str(e)}"


@tool
def consulter_catalogue(produit: str = "") -> str:
    """
    Consulte le catalogue des produits de la boulangerie (prix de vente, coût de revient, marge).
    Si 'produit' est fourni, filtre sur ce produit.
    Utile pour : 'C'est quoi ma marge sur les éclairs ?', 'Quel est le prix du pain de campagne ?'
    """
    try:
        results = notion.data_sources.query(data_source_id=_data_source_id(DB_CATALOGUE))
        pages = results.get("results", [])

        lignes = []
        for page in pages:
            props = page["properties"]
            nom = _get_text(props.get("Produit"))
            if produit and produit.lower() not in nom.lower():
                continue
            prix_vente = _get_number(props.get("Prix de vente TTC (€)"))
            cout_revient = _get_number(props.get("Coût de revient (€)"))
            marge = _get_formula_number(props.get("Marge (%)"))
            categorie = _get_select(props.get("Catégorie"))

            ligne = (
                f"• {nom} [{categorie}]\n"
                f"  Prix vente : {prix_vente}€ | Coût revient : {cout_revient}€ | Marge : {marge}%"
            )
            lignes.append(ligne)

        if not lignes:
            return f"Aucun produit trouvé{' pour : ' + produit if produit else ''}."
        return "🥖 Catalogue produits :\n\n" + "\n\n".join(lignes)

    except Exception as e:
        return f"Erreur lors de la consultation du catalogue : {str(e)}"


@tool
def consulter_ventes(
    produit: str = "",
    periode: str = "",
    date_debut: str = "",
    date_fin: str = "",
) -> str:
    """
    Consulte l'historique des ventes de la boulangerie.

    Paramètres (tous optionnels) :
    - produit : filtre sur un produit (ex: 'croissant', 'pain au chocolat').
    - periode : période relative — 'semaine' (7 derniers jours), 'mois' (30 derniers jours),
      'année' (12 derniers mois). Ignoré si date_debut est fourni.
    - date_debut : date exacte ou début d'intervalle, format ISO 'YYYY-MM-DD'
      (ex: '2026-02-15' pour le 15 février 2026).
    - date_fin : fin d'intervalle, format ISO 'YYYY-MM-DD'.
      Si vide et date_debut est fourni, on filtre uniquement sur date_debut.

    Exemples d'usage :
    - 'Combien de croissants la semaine dernière ?' → periode='semaine', produit='croissant'
    - 'Ventes du 15 février 2026 ?' → date_debut='2026-02-15'
    - 'Ventes entre le 1er et le 15 février ?' → date_debut='2026-02-01', date_fin='2026-02-15'
    """
    try:
        query_args: dict = {
            "data_source_id": _data_source_id(DB_VENTES),
            "sorts": [{"property": "Date", "direction": "descending"}],
        }

        if date_debut and date_fin:
            query_args["filter"] = {
                "and": [
                    {"property": "Date", "date": {"on_or_after": date_debut}},
                    {"property": "Date", "date": {"on_or_before": date_fin}},
                ]
            }
        elif date_debut:
            query_args["filter"] = {"property": "Date", "date": {"equals": date_debut}}
        else:
            date_filter = _periode_to_filter(periode)
            if date_filter:
                query_args["filter"] = date_filter

        results = notion.data_sources.query(**query_args)
        pages = results.get("results", [])

        ventes_par_produit: dict[str, float] = {}

        for page in pages:
            props = page["properties"]
            nom = _get_select(props.get("Produit"))
            if produit and produit.lower() not in nom.lower():
                continue
            quantite = _get_number(props.get("Quantité vendue")) or 0
            ventes_par_produit[nom] = ventes_par_produit.get(nom, 0) + quantite

        if not ventes_par_produit:
            return "Aucune vente trouvée pour les critères demandés."

        lignes = [
            f"• {nom} : {int(qte)} unités vendues"
            for nom, qte in sorted(ventes_par_produit.items(), key=lambda x: -x[1])
        ]
        suffixe = []
        if produit:
            suffixe.append(produit)
        if date_debut and date_fin:
            suffixe.append(f"{date_debut} → {date_fin}")
        elif date_debut:
            suffixe.append(date_debut)
        elif periode:
            suffixe.append(periode)
        header = f"📊 Ventes{' — ' + ' / '.join(suffixe) if suffixe else ''} :\n\n"
        return header + "\n".join(lignes)

    except Exception as e:
        return f"Erreur lors de la consultation des ventes : {str(e)}"
