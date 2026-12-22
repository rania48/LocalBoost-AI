# Guide d'installation — LocalBoost AI

Budget : 0 DH. Tous les services utilisés ont une offre gratuite ou sont locaux.

## 1. Prérequis

| Logiciel | Version | Vérification |
| --- | --- | --- |
| Python | 3.10 ou plus récent | `python --version` |
| Node.js | 18 ou plus récent (npm inclus) | `node --version` |
| Ollama (facultatif) | toute version récente | `ollama list` |
| Navigateur | Chrome, Edge ou Firefox récent | — |

## 2. Installation

### Windows

1. Décompresser `LocalBoost_AI_PFA.zip` dans un dossier sans caractères spéciaux (ex. `C:\Projets\LocalBoost_AI`).
2. Double-cliquer sur **`installer.bat`**. Le script :
   - crée l'environnement Python `backend\.venv` et installe les dépendances ;
   - crée le fichier `.env` à partir de `.env.example` et y génère les secrets locaux (JWT, clé AES-256, clé HMAC) ;
   - installe les dépendances du frontend (`npm install`) et, si possible, le navigateur de test Playwright.
3. Double-cliquer sur **`demarrer.bat`** : deux fenêtres s'ouvrent (backend sur le port 8000, frontend sur le port 5173) puis le navigateur affiche http://localhost:5173.

Ne pas ouvrir `frontend\index.html` directement : la page resterait blanche, l'application doit être servie par `demarrer.bat`.

### Linux, macOS ou WSL

```bash
./installer.sh
./demarrer.sh
```

## 3. Configuration (`.env`)

Le fichier `.env` reste sur la machine : il est exclu du livrable et du dépôt. Ne jamais coller une clé dans une conversation, un e-mail ou une capture.

| Variable | Rôle | Où l'obtenir | Obligatoire |
| --- | --- | --- | --- |
| `LOCALBOOST_MODE` | `demo` (données fictives signalées) ou `real` (services réels) | — | oui |
| `JWT_SECRET`, `ENCRYPTION_KEY`, `EMAIL_HASH_KEY` | secrets locaux | générés par `installer.bat` (`scripts/generate_secrets.py`) | oui |
| `LLM_PROVIDER_ORDER` | ordre de bascule, le premier configuré est le fournisseur principal | — | non (retenu par le groupe : `groq,gemini,ollama`) |
| `OLLAMA_MODEL` | modèle local ; `qwen2.5:3b` conseillé sur 8 Go de RAM | `ollama pull qwen2.5:3b` puis `ollama list` | non |
| `OLLAMA_URL`, `OLLAMA_TIMEOUT`, `OLLAMA_NUM_CTX`, `OLLAMA_NUM_PREDICT` | adresse, délai maximal (s), contexte, jetons générés au plus | `…`, `600`, `4096`, `2500` | non |
| `OLLAMA_ARABIC` | arabe quand Ollama est le seul LLM : `regles` (textes relus) ou `llm` | — | non (défaut `regles`) |
| `GEMINI_API_KEY`, `GEMINI_MODEL` | LLM Gemini (offre gratuite) | aistudio.google.com → « Get API key » | non |
| `GROQ_API_KEY`, `GROQ_MODEL` | LLM Groq (offre gratuite) | console.groq.com → « API Keys » | non |
| `TAVILY_API_KEY` | recherche web (agents Reputation et Trend) | app.tavily.com (1 000 recherches/mois gratuites) | non |
| `OSM_USER_AGENT` | identification exigée par la politique d'usage de Nominatim | mettre une adresse de contact du groupe | oui en mode réel |
| `INSTAGRAM_APP_ID`, `INSTAGRAM_APP_SECRET`, `INSTAGRAM_REDIRECT_URI` | API Instagram officielle (lecture seule) | developers.facebook.com, application en mode développement | non |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM` | envoi réel des e-mails de confirmation et de réinitialisation | voir « E-mails avec Gmail » | **oui en mode réel** (vide en démo = boîte d'envoi de démonstration, aucun e-mail réel) |

Sans aucun LLM joignable, les agents utilisent leurs règles ; la méthode réellement utilisée est affichée sur chaque agent, niche et planning.

Avertissement : sur l'offre gratuite de Gemini, Google peut utiliser les contenus envoyés pour améliorer ses produits. LocalBoost n'envoie que des données publiques sur le commerce et son quartier, jamais de données personnelles de clients. Ollama traite tout en local.

### Configuration retenue : Groq principal, Gemini alternative, Ollama secours

```
LLM_PROVIDER_ORDER=groq,gemini,ollama
GROQ_API_KEY=...            (console.groq.com, gratuit)
GEMINI_API_KEY=...          (facultatif)
OLLAMA_MODEL=qwen2.5:3b
OLLAMA_NUM_CTX=4096
OLLAMA_NUM_PREDICT=2500
OLLAMA_TIMEOUT=600
OLLAMA_ARABIC=regles
```

Les fournisseurs sans clé sont ignorés : sans clé Groq ni Gemini, Ollama devient le fournisseur principal. Mesures sur le PC
du groupe (Core i7, 8 Go, sans GPU) : `llama3` 0,23 jeton/s (inutilisable), `qwen2.5:3b` environ 12 jetons/s, soit
40 à 150 s par agent LLM. `installer_modele_ollama.bat` télécharge qwen2.5:3b ; `diagnostic_ollama.bat` mesure la vitesse.
Ollama doit être lancé (icône près de l'horloge sous Windows). Les clés du fichier `.env` sont prioritaires sur les
variables d'environnement Windows.

### E-mails avec Gmail (SMTP)

1. Activer la validation en deux étapes du compte Google : https://myaccount.google.com/security
2. Créer un mot de passe d'application : https://myaccount.google.com/apppasswords (nom : « LocalBoost AI »). Google
   affiche 16 lettres ; elles ne servent qu'à cette application et se révoquent depuis la même page.
3. Dans `.env` :
   ```
   SMTP_HOST=smtp.gmail.com
   SMTP_PORT=587
   SMTP_USER=adresse@gmail.com
   SMTP_PASSWORD=les16lettres
   SMTP_FROM=adresse@gmail.com
   ```
   (port 465 accepté aussi : SSL direct). Les espaces du mot de passe d'application sont retirés automatiquement.
4. Double-cliquer sur `test_email.bat` : un message de test part vers `SMTP_USER` ; le résultat (sans secret) est dans
   `logs\test_smtp.txt`.
5. Redémarrer le backend (`demarrer.bat`). L'écran Paramètres affiche « E-mails : Envoi réel par SMTP ».

Comportement : SMTP renseigné → envoi réel dans les deux modes. Mode réel sans SMTP → l'inscription répond
« L'envoi d'e-mails n'est pas configuré » (aucun faux succès). Mode démo sans SMTP → boîte d'envoi de démonstration
signalée à l'écran. Les journaux ne contiennent jamais le lien, le jeton, le mot de passe SMTP ni l'adresse complète.
Gmail limite l'envoi à environ 500 messages par jour, largement suffisant pour le PFA.

### Renouveler les secrets internes

Fermer la fenêtre du backend, puis double-cliquer sur `rotation_secrets.bat`. `JWT_SECRET`, `ENCRYPTION_KEY` et
`EMAIL_HASH_KEY` sont régénérés ; les e-mails et jetons chiffrés en base sont rechiffrés et les index d'e-mail recalculés
dans une seule transaction (aucune donnée perdue) ; toutes les sessions sont fermées. Les clés de services (Groq, Tavily,
Gmail) se renouvellent sur le site de chaque fournisseur.

### Compte Instagram de test

1. Sur developers.facebook.com, créer une application (type « Business »), ajouter le produit « Instagram » (connexion Instagram).
2. Laisser l'application en **mode développement** et ajouter le compte de test comme testeur (rôle « Instagram Tester ») ; le titulaire accepte l'invitation depuis son compte.
3. Déclarer l'adresse de redirection `http://localhost:5173/instagram/callback` et la reporter dans `INSTAGRAM_REDIRECT_URI`.
4. Copier l'identifiant et le secret de l'application dans `.env`.
5. Dans l'application, le **titulaire du compte** clique sur « Connecter Instagram » et se connecte lui-même chez Instagram : LocalBoost ne voit jamais son mot de passe.

## 4. Premier administrateur

Créer un compte dans l'application, confirmer l'e-mail, puis :

```
backend\.venv\Scripts\python scripts\creer_admin.py adresse@exemple.com
```

Se reconnecter : la section « Administration » apparaît dans Paramètres.

## 5. Tests

| Script | Contenu |
| --- | --- |
| `tests.bat` / `tests.sh` | tests backend (pytest) puis parcours de bout en bout Playwright si l'application est démarrée |
| `tests_reels.bat` / `tests_reels.sh` | services externes réels, Ollama avec les agents (FR et AR), analyse complète en mode réel sur trois commerces |

Les sorties brutes sont écrites dans `logs\` (exclu du livrable) et les synthèses dans `resultats\`.

## 6. Problèmes fréquents

| Symptôme | Cause | Solution |
| --- | --- | --- |
| Page blanche | `index.html` ouvert directement | lancer `demarrer.bat` puis http://localhost:5173 |
| « Python introuvable » | Python absent du PATH | réinstaller Python en cochant « Add python.exe to PATH » |
| Agents Reputation et Trend « non configurés » | `TAVILY_API_KEY` vide | créer la clé gratuite Tavily |
| Méthode « règles » partout | aucun LLM joignable | lancer Ollama et renseigner `OLLAMA_MODEL`, ou ajouter une clé Gemini/Groq |
| « Géolocalisation : erreur réseau » | pas d'accès Internet ou Nominatim indisponible | vérifier la connexion ; la panne est signalée sans données inventées |
