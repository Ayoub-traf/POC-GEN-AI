# Agent text-to-SQL : LangGraph vs Google ADK, évalué avec MLflow

Un agent qui répond en français à des questions métier sur une base
e-commerce (Olist) en écrivant et en exécutant du SQL. Le même agent est
construit avec LangGraph et avec Google ADK, puis les deux sont comparés à
conditions égales (même modèle, mêmes outils, même jeu d'évaluation) avec
MLflow.

> État : étape 0 terminée (environnement, traçage). Agents et évaluation
> à venir.

## Prérequis

- [uv](https://docs.astral.sh/uv/) (il installe Python 3.12 automatiquement)
- Une clé API OpenAI
- Les données Olist : voir [data/README.md](data/README.md)

## Installation

```bash
git clone https://github.com/Ayoub-traf/POC-GEN-AI.git
cd POC-GEN-AI
uv sync
cp .env.example .env   # puis renseigner OPENAI_API_KEY dans .env
```

## Vérifier l'installation

Dans un premier terminal, lancer le serveur MLflow (depuis la racine du dépôt) :

```bash
uv run mlflow server --port 5000
```

Dans un second terminal :

```bash
uv run python scripts/smoke_test.py      # LangChain, tracé dans MLflow
uv run python scripts/smoke_test_adk.py  # ADK, même modèle via LiteLLM
```

Le premier script affiche la réponse du modèle, et une trace apparaît dans
l'expérience `poc-text-to-sql` sur http://localhost:5000.

## Structure

```
agents/     agents LangGraph et ADK, outils partagés (tools.py)
eval/       jeu d'évaluation, scorers, lancement et comparaison
scripts/    tests de fumée
data/       données Olist (non versionnées)
docs/       décisions, notes sur les données, glossaire
notebooks/  exploration et analyse des échecs
```

## Choix techniques

Modèle, frameworks, base de données, outils : voir
[docs/decisions.md](docs/decisions.md).

## Licence

Code sous licence MIT. Données Olist sous licence CC BY-NC-SA 4.0
(usage non commercial), non incluses dans ce dépôt.