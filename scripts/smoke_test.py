"""Test de fumée : un appel à gpt-6-luna via LangChain, tracé dans MLflow."""
import os
import sys

import mlflow
from dotenv import load_dotenv
from langchain.chat_models import init_chat_model

load_dotenv()  # lit .env : clé, nom du modèle, adresse de MLflow

if not os.getenv("OPENAI_API_KEY"):
    sys.exit("Erreur : OPENAI_API_KEY manque dans .env (voir .env.example).")

model_name = os.getenv("OPENAI_MODEL", "gpt-6-luna")

mlflow.set_tracking_uri(os.getenv("MLFLOW_TRACKING_URI", "http://localhost:5000"))
mlflow.set_experiment("poc-text-to-sql")
mlflow.langchain.autolog()  # chaque appel LangChain devient une trace

llm = init_chat_model(f"openai:{model_name}", reasoning_effort="low")
reponse = llm.invoke("Écris une requête SQL qui compte les lignes de la table orders.")

print("Modèle :", model_name)
print("Réponse :", reponse.content)
print("Jetons :", reponse.usage_metadata)