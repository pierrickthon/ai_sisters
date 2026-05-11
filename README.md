# 🥖 Miette — Assistante boulangerie de Madeleine Croûton

**Miette** est un agent IA conversationnel conçu pour aider Madeleine Croûton à gérer sa boulangerie artisanale. Madeleine peut poser ses questions en langage naturel : Miette consulte les stocks, analyse les ventes, passe des commandes fournisseurs, et lui signale ce qu'il faut surveiller.

---

## Architecture

```
boulangerie-agent/
├── app.py                          # Interface Chainlit (point d'entrée)
├── agent/
│   ├── agent.py                    # Orchestration LangGraph + system prompt
│   └── tools/
│       ├── notion_reader.py        # Tool 1 : Lecture BDD Notion
│       ├── email_sender.py         # Tool 2 : Email fournisseur + écriture Notion
│       └── stock_alerts.py         # Tool 3 : Alertes de stock
├── .env.example                    # Template des variables d'environnement
├── requirements.txt
└── README.md
```

---

## Choix techniques

### Framework d'orchestration : LangGraph
LangGraph (par LangChain) permet de créer un agent **ReAct** (Reasoning + Acting) : l'agent raisonne à chaque étape, choisit quel outil appeler, observe le résultat, puis continue. C'est le pattern standard pour les agents avec tools en 2024-2025. `create_react_agent` offre un point d'entrée simple sans sacrifier la flexibilité.

### LLM : Claude 3.5 Sonnet (Anthropic)
Excellent rapport qualité/coût pour du tool calling. Très fiable pour respecter des consignes de personnalité et de ton.

### Interface : Chainlit
UI chat légère, open source, pensée pour les agents LLM. Gestion native des sessions utilisateur, indicateurs de chargement, et déploiement en une commande.

### Base de données : Notion via API officielle
Le SDK `notion-client` permet des requêtes structurées (`databases.query`) et des écritures (`pages.create`). Les données sont lues en temps réel à chaque question.

### Email : SMTP Mailtrap
Mailtrap sandbox intercepte les emails en environnement de développement sans spammer de vraies boîtes mail. En production, on substituerait par un vrai SMTP (Gmail, SendGrid…).

---

## Les 3 tools

| Tool | Fonction | Déclencheur exemple |
|------|----------|---------------------|
| `consulter_stocks` | Lit les stocks et infos fournisseurs depuis Notion | "Il me reste combien de beurre ?" |
| `consulter_catalogue` | Prix, coûts, marges des produits | "Quelle est ma marge sur les éclairs ?" |
| `consulter_ventes` | Historique des ventes par produit | "Combien de croissants vendus cette semaine ?" |
| `verifier_alertes_stock` | Identifie les ingrédients sous seuil d'alerte | "Qu'est-ce que je dois commander ?" |
| `envoyer_commande_fournisseur` | Email SMTP + enregistrement Notion | "Commande 50kg de farine chez Minoterie Dupont" |

*Note : les tools 1 à 4 couvrent la lecture Notion sous différents angles, le tool 5 est le tool d'action (écriture + email).*

---

## Installation

### Prérequis
- Python 3.11+
- Un compte [Mailtrap](https://mailtrap.io) (gratuit)
- Un token d'intégration Notion avec accès aux 4 bases
- Une clé API Anthropic

### Étapes

```bash
# 1. Cloner le repo
git clone https://github.com/votre-username/boulangerie-agent.git
cd boulangerie-agent

# 2. Créer un environnement virtuel
python -m venv venv
source venv/bin/activate  # Windows : venv\Scripts\activate

# 3. Installer les dépendances
pip install -r requirements.txt

# 4. Configurer les variables d'environnement
cp .env.example .env
# Puis éditer .env avec vos clés (voir section Configuration)

# 5. Lancer l'application
chainlit run app.py
```

L'interface s'ouvre automatiquement sur `http://localhost:8000`.

---

## Configuration (.env)

```env
# Notion
NOTION_TOKEN=ntn_...
NOTION_DB_STOCKS=35db6542db3a810cbae0d8246e26c434
NOTION_DB_CATALOGUE=35db6542db3a81468d5beaea1b198787
NOTION_DB_VENTES=35db6542db3a81fd81d6d2461ec2ef8c
NOTION_DB_COMMANDES=35db6542db3a81bcb7f7e82803824597

# Anthropic
ANTHROPIC_API_KEY=sk-ant-...

# Mailtrap SMTP (récupérer dans Settings > Inboxes > SMTP)
MAILTRAP_HOST=sandbox.smtp.mailtrap.io
MAILTRAP_PORT=2525
MAILTRAP_USER=votre_user_mailtrap
MAILTRAP_PASS=votre_pass_mailtrap
MAILTRAP_FROM=madeleine@boulangerie-crouton.fr
```

---

## Exemples de questions à poser à Miette

```
"Il me reste combien de beurre ?"
"Combien de croissants j'ai vendus la semaine dernière ?"
"C'est quoi ma marge sur les éclairs au chocolat ?"
"Fais le point sur mes stocks, qu'est-ce que je dois commander ?"
"Prépare-moi un mail pour commander 50kg de farine T65 chez Minoterie Dupont"
```

---

## Pistes d'amélioration

- **Mémoire persistante** : actuellement l'historique est en mémoire session. On pourrait le persister en base (Redis, SQLite) pour que Miette se souvienne des conversations précédentes.
- **Prévisions de production** : croiser météo + historique des ventes pour estimer les quantités à préparer le lendemain.
- **Interface vocale** : Chainlit supporte les inputs audio — idéal pour Madeleine qui est derrière son pétrin.
- **Alertes proactives** : envoyer un SMS ou email à Madeleine chaque matin si des stocks sont sous seuil (via cron + Twilio).
- **Multi-utilisateur** : gérer plusieurs rôles (Madeleine, ses employés) avec des permissions différentes sur les actions.

---

*Fait avec ❤️ et beaucoup de farine. Miette n'aime pas les croissants industriels.*
