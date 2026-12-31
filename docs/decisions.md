# Décisions du projet

Format : contexte → choix → alternatives écartées → conséquences.
Dernière mise à jour : 28/12/2026

## D1. Cas d'usage : agent text-to-SQL
- **Contexte** : les équipes métier doivent passer par l'équipe data pour
  obtenir un chiffre, faute de maîtriser le SQL. On veut qu'elles posent
  leur question en français et obtiennent une réponse fiable et expliquée.
- **Choix** : un agent qui inspecte le schéma, écrit une requête, l'exécute
  en lecture seule, observe le résultat ou l'erreur, se corrige si besoin,
  puis répond en langage naturel.
- **Alternatives écartées** :
  - Règles ou modèles de requêtes : impossible de couvrir la variété des
    questions et le sens des champs.
  - Un seul appel LLM (générer puis exécuter) : pas de correction en cas
    d'erreur, et tout le schéma doit tenir dans le prompt. Cette approche
    servira de **référence** pour mesurer ce que la boucle apporte.
- **Conséquences** :
  - (+) Vérité terrain calculable : on compare le résultat de la requête
    à une réponse attendue, donc l'évaluation est objective.
  - (−) Plusieurs appels par question : coût et latence plus élevés.
  - (−) Non déterministe : la même question peut donner des réponses
    différentes → chaque question est rejouée 3 fois (coût x3).
  - (−) L'agent exécute du SQL qu'il a écrit lui-même : risque de requête
    destructrice ou de fuite → base ouverte en lecture seule.

## D2. Données : Olist plutôt qu'un benchmark (Spider, BIRD)
- **Contexte** : il faut une base pour développer et évaluer l'agent dans
  des conditions proches de l'entreprise.
- **Choix** : le jeu public Olist (e-commerce, 9 tables, ~100 000
  commandes) avec mon propre jeu de 40 questions annotées.
- **Alternatives écartées** : benchmarks publics (Spider, BIRD).
  - Leurs questions et réponses sont en ligne depuis des années : le
    modèle les a peut-être vues à l'entraînement, ce qui gonfle les scores.
  - Le contexte métier y est fourni question par question. En entreprise,
    il est implicite : Olist permet de mesurer l'apport d'un glossaire
    partagé ("chiffre d'affaires", "client actif").
  - Ils répartissent les questions sur des dizaines de bases, alors
    qu'une seule base réaliste est plus simple à reproduire.
- **Conséquences** :
  - (+) Je choisis les catégories de questions, ce qui permet d'analyser
    les échecs par catégorie.
  - (−) Je dois écrire les questions et les requêtes de référence → risque
    de biais → séparation développement / test, relecture des références.
  - (−) 40 questions : intervalle de confiance large (±12 points à 80 %)
    → IC affiché avec chaque score, comparaisons question par question.
  - (−) Scores non comparables à la littérature → je cite Spider et BIRD
    comme référence. Un sous-ensemble de BIRD est une extension possible.
  - (−) Le schéma d'Olist est connu du modèle, mais pas mes questions.

## D3. Moteur SQL : DuckDB
- **Contexte** : il faut une base locale, reproductible en une commande,
  qui exécute du SQL analytique sur ~100 000 commandes.
- **Choix** : DuckDB, un fichier local `data/olist.duckdb`.
- **Alternatives écartées** :
  - SQLite : sans serveur aussi, mais orienté transactionnel (stockage en
    lignes), sans vrai type date. DuckDB est orienté analytique (colonnes),
    comme les entrepôts d'entreprise (BigQuery, Snowflake).
  - Postgres : un serveur ou Docker à gérer, une complexité inutile pour
    un POC local.
  - BigQuery : plus proche de la production et natif avec ADK, mais il
    faut un compte GCP et des identifiants → moins reproductible. Gardé
    comme extension (portabilité).
- **Conséquences** :
  - (+) Aucune installation : `uv sync` suffit, et les CSV se chargent
    avec `read_csv`.
  - (+) Lecture seule et `enable_external_access = false` : l'agent ne
    peut ni modifier la base ni lire d'autres fichiers.
  - (−) Dialecte propre à DuckDB : les requêtes de référence et le prompt
    seraient à adapter pour un autre moteur.
  - (−) Moins courant en entreprise que Postgres, Snowflake ou BigQuery.

## D4. Frameworks : LangGraph et ADK, comparés à conditions égales
- **Contexte** : deux approches pour construire un agent : contrôle
  explicite de la boucle (LangGraph) ou agent déclaratif (ADK).
- **Choix** : le même agent construit deux fois, v1 avec `create_agent`
  (LangChain, sur LangGraph) et v2 avec ADK. Seul le framework change :
  même modèle, mêmes outils (`agents/tools.py`), même instruction,
  même jeu d'évaluation, mêmes scorers.
- **Conséquences** :
  - (+) Comparaison chiffrée : qualité, coût, latence, nombre d'étapes.
  - (−) ADK passe par LiteLLM (voir D6).
  - (−) Résultat valable pour ce cas d'usage uniquement.

## D5. Modèle : gpt-6-luna, raisonnement à low
- **Choix** : `gpt-6-luna` (OpenAI), le même pour les deux agents,
  avec `reasoning_effort="low"` fixé explicitement (défaut : medium).
- **Raisons** :
  - Appels d'outils et sorties structurées pris en charge.
  - Coût faible : 0,10 $ / 0,50 $ par million de jetons (entrée / sortie),
    soit environ 0,3 à 0,5 centime par question (estimation, à mesurer
    dans les traces MLflow).
  - `low` : point de départ, compromis entre raisonnement (jointures,
    définitions métier) et coût / latence, puisque les jetons de
    raisonnement sont facturés en sortie et que l'agent fait 3 à 4 appels
    par question.
- **Alternatives** (gardées pour l'ablation) :
  - `gpt-6.1-terra` : 10 fois plus cher, si les scores SQL sont trop faibles.
  - `reasoning_effort` : none / low / medium.
- **Conséquences** :
  - (−) Pas de version datée au 23/12/2026 → nom du modèle et date
    enregistrés dans chaque run MLflow.
  - (−) Température non réglable : refusée (erreur 400) avec
    reasoning_effort low ET none (vérifié le 28/12/2026, via LangChain).
    → Réponses non déterministes : chaque question est rejouée 3 fois,
    et la stabilité est mesurée (3/3, 2/3…).
  - (−) Avec un raisonnement au-dessus de none, les appels d'outils passent
    par l'API Responses (pas par Chat Completions).

## D6. ADK passe par LiteLLM pour appeler gpt-6-luna
- **Contexte** : ADK appelle Gemini nativement et passe par LiteLLM pour
  les autres fournisseurs. LangChain appelle OpenAI directement.
- **Choix** : `LiteLlm(model="openai/gpt-6-luna")` côté ADK, avec le même
  modèle et le même niveau de raisonnement que côté LangChain.
- **Alternative écartée** : Gemini pour les deux agents (ADK en natif),
  écarté par le choix du modèle (D5).
- **Conséquences** :
  - (−) Biais de comparaison : un intermédiaire en plus côté ADK
    (latence, traduction des appels d'outils, comptage des jetons)
    → à signaler avec chaque résultat, et comptage des jetons vérifié
    des deux côtés.
  - (−) Une dépendance de plus, déjà compromise par le passé (versions
    1.82.7 et 1.82.8, mars 2026) → `litellm>=1.84`, version figée
    dans uv.lock (1.115.0), mises à jour volontaires uniquement.
  - (+) Vérifié dès l'étape 0 : `scripts/smoke_test_adk.py` répond avec
    le même modèle.

## D7. Suivi et évaluation : MLflow en local, stockage SQLite
- **Contexte** : il faut tracer les deux agents, enregistrer les runs
  (paramètres, scores) et les évaluer avec les mêmes scorers.
- **Choix** : MLflow 3.19, serveur local (`mlflow server --port 5000`),
  stockage par défaut `mlflow.db` (SQLite), expérience `poc-text-to-sql`.
- **Alternatives écartées** :
  - LangSmith : construit d'abord autour de l'écosystème LangChain,
    service hébergé.
  - Langfuse : défendable aussi (open source), mais MLflow apporte en plus
    le suivi des runs et `mlflow.genai.evaluate` pour noter les deux agents.
  - Stockage en fichiers (`./mlruns`) : l'ancien défaut, qui ne reçoit pas
    les traces OpenTelemetry.
- **Conséquences** :
  - (+) Indépendant du framework : LangChain se trace par
    `mlflow.langchain.autolog()`, ADK par OpenTelemetry (étape 8).
    Un seul outil, un seul juge pour les deux agents.
  - (+) Open source et local : aucun compte, aucune donnée envoyée à un
    service tiers.
  - (−) Pas d'autolog pour ADK : il faudra configurer un exportateur
    OpenTelemetry, qui exige un stockage SQL. C'est l'une des raisons
    de garder SQLite.
  - (−) Le serveur doit être lancé depuis la racine du dépôt, avec
    `MLFLOW_TRACKING_URI` dans `.env`, sinon les traces partent dans une
    autre base.
  - (−) `mlflow.db` n'est pas versionné : les résultats se reproduisent en
    relançant l'évaluation, pas en clonant le dépôt.
  - En production : PostgreSQL pour les métadonnées, un stockage objet pour
    les artefacts, et un serveur partagé avec contrôle d'accès.

## D8. Environnement : uv, Python 3.12, uv.lock versionné
- **Contexte** : n'importe qui doit pouvoir réinstaller exactement le même
  environnement, sinon un changement de score peut venir d'une mise à jour
  de bibliothèque et non de mes modifications.
- **Choix** : uv gère la version de Python (3.12, `.python-version`),
  l'environnement (`.venv/`) et le verrouillage (`uv.lock`, versionné).
  Installation : `uv sync`. Exécution : `uv run ...`.
- **Pourquoi Python 3.12** : langchain, langgraph, duckdb et google-adk
  exigent Python 3.11 ou plus (métadonnées PyPI). 3.12 respecte cette
  contrainte sans prendre la toute dernière version, que certaines
  bibliothèques peuvent ne pas encore prendre en charge.
- **Alternatives écartées** :
  - pip + requirements.txt : pas de verrouillage des dépendances
    indirectes (~120 paquets), pas de gestion de la version de Python.
  - conda : utile pour des dépendances système lourdes (CUDA), inutile ici.
- **Conséquences** :
  - (+) `uv sync` réinstalle exactement les mêmes versions, sous Windows
    comme sous Linux.
  - (+) Mises à jour volontaires uniquement : ADK publie presque chaque
    semaine, une mise à jour non voulue pourrait casser le code ou
    fausser une comparaison.
  - (−) Il faut penser à commiter `uv.lock` après chaque `uv add`.

## D9. Secrets et coûts : .env local, .env.example versionné, plafond
- **Contexte** : le dépôt est public et le code appelle une API payante.
  Une clé qui fuit peut être utilisée par n'importe qui, à mes frais.
- **Choix** :
  - La clé est dans `.env`, exclu par `.gitignore` dès le premier commit,
    et lue par variable d'environnement (`load_dotenv()`), jamais écrite
    dans le code.
  - `.env.example` est versionné : il liste les variables
    (`OPENAI_API_KEY`, `OPENAI_MODEL`, `MLFLOW_TRACKING_URI`) sans la clé.
  - Les scripts s'arrêtent avec un message clair si la clé manque.
  - Plafond de dépense de 10 € par mois dans la console OpenAI.
- **Conséquences** :
  - (+) Un clone du dépôt ne contient aucun secret. Pour l'installer :
    `cp .env.example .env`, puis ajouter sa propre clé.
  - (+) Une boucle d'agent qui s'emballe est coupée au plafond.
  - (−) Il faut vérifier `git status` avant chaque commit, et ne jamais
    afficher la clé dans un notebook ou une trace.
  - En production : un gestionnaire de secrets, une clé par environnement
    (dev, test, prod) et une rotation régulière.

## D10. Structure : dossiers par rôle, agents/ au lieu de src/
- **Contexte** : le code comporte deux implémentations du même agent, des
  outils partagés, une chaîne d'évaluation et des scripts de vérification.
- **Choix** : un dossier par rôle :
  - `agents/` : `langgraph_agent.py`, `adk_agents/`, et `tools.py`
    partagé par les deux ;
  - `eval/` : jeu d'évaluation, scorers, lancement et comparaison ;
  - `scripts/` : tests de fumée ; `tests/` : tests unitaires ;
  - `data/`, `docs/`, `notebooks/`, `results/`.
- **Alternative écartée** : un dossier `src/` unique, plus générique, mais
  qui mélangerait les agents et l'évaluation.
- **Conséquences** :
  - (+) La règle d'équité (D4) se voit dans l'arborescence : un seul
    `tools.py` pour les deux agents.
  - (+) On retrouve tout de suite où sont les agents et où est l'évaluation.
  - (−) Le projet n'est pas installé comme un paquet : pour importer
    `agents` depuis `eval/` ou `scripts/`, il faudra lancer les scripts
    en module depuis la racine (`uv run python -m eval.run_eval`) ou
    déclarer le paquet dans `pyproject.toml`.

## D11. Poste de développement : Windows natif plutôt que WSL 1
- **Contexte** : sous WSL 1, `uv add` échouait au renommage de fichiers
  dans son cache (`Permission denied`, os error 13), alors que les droits
  du dossier étaient corrects. C'est un problème connu de WSL 1, où les
  fichiers Linux sont stockés sur le disque Windows et analysés par
  l'antivirus.
- **Choix** : développement sous Windows natif, avec uv installé via son
  installeur officiel, hors conda, et commandes lancées depuis Git Bash.
- **Alternatives écartées** :
  - Passer en WSL 2 : la solution propre, mais une conversion de la
    machine pas indispensable pour le POC.
  - Conserver uv dans l'environnement conda `base` : deux Pythons sur le
    même poste, avec un risque de confusion.
- **Conséquences** :
  - (+) Pas de blocage, et `uv.lock` reste valable sous Linux (multiplateforme).
  - (−) `make` n'existe pas par défaut sous Windows : le `Makefile` ne sert
    pas tel quel.
  - (−) Fichiers créés avec PowerShell 5 en UTF-16 par défaut : `.env` et
    `.env.example` doivent être écrits en ASCII ou en UTF-8 sans BOM.

## D12. Chargement des données : types imposés, montants en DECIMAL
- **Contexte** : les 9 CSV Olist sont chargés dans DuckDB, qui devine les
  types à partir d'un échantillon. Les requêtes de référence et
  l'évaluation dépendent de ces types.
- **Choix** : `scripts/load_data.py` recrée les 9 tables et impose les
  types sensibles :
  - montants (`price`, `freight_value`, `payment_value`) en `DECIMAL(10,2)` ;
  - dates des commandes en `TIMESTAMP` ;
  - préfixes postaux en `VARCHAR` (identifiants : `09790` ne doit pas
    devenir `9790`).
- **Alternatives écartées** :
  - Laisser DuckDB deviner tous les types : correct aujourd'hui, mais un
    changement dans un CSV pourrait modifier un type sans erreur visible.
  - `DOUBLE` pour les montants : rapide, mais valeurs approchées
    (0.1 + 0.2 ≠ 0.3). Le gain de vitesse est négligeable sur ~100 000 lignes.
- **Conséquences** :
  - (+) Sommes de montants exactes, donc comparables à une réponse attendue.
  - (+) Une valeur incompatible avec un type imposé arrête le chargement.
  - (+) Nombre de lignes de chaque table contrôlé avec un second lecteur CSV.
  - (−) Les moyennes restent en `DOUBLE` : l'évaluation aura besoin d'une
    petite tolérance.
  - (−) Les autres colonnes gardent le type deviné par DuckDB.

## Versions figées (source : uv.lock)
| Paquet | Version |
|---|---|
| python | 3.12 |
| langchain | 1.7.1 |
| langgraph | 1.3.5 |
| google-adk | 2.17.1 |
| mlflow | 3.19.0 |
| duckdb | 2.0.1 |
| langchain-openai | 1.8.11 |
| litellm | 1.115.0 |