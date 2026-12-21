"""Régénère la documentation tirée du code : openapi.json, API.md et contrats_json.json.

Usage (depuis la racine) : python scripts/generer_docs.py
Ainsi la documentation de l'API et des contrats ne peut pas diverger du code livré.
"""
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "documentation"
os.environ.setdefault("JWT_SECRET", "documentation-" + "x" * 32)
os.environ.setdefault("EMAIL_HASH_KEY", "documentation")
sys.path.insert(0, str(ROOT / "backend"))

from app.main import app  # noqa: E402
from app.schemas import agents as A  # noqa: E402
from app.schemas import api as API  # noqa: E402

spec = app.openapi()
(DOC / "openapi.json").write_text(json.dumps(spec, ensure_ascii=False, indent=2), encoding="utf-8")

GROUPS = ["Authentification", "Système", "Commerces", "Instagram", "Analyses", "Plannings", "Résultats", "Administration"]
rows = []
for path, ops in spec["paths"].items():
    for method, op in ops.items():
        tag = (op.get("tags") or ["Autre"])[0]
        desc = (op.get("description") or op.get("summary") or "").split("\n")[0]
        rows.append((GROUPS.index(tag) if tag in GROUPS else 99, method.upper(), path, tag, desc))
rows.sort(key=lambda r: r[0])
md = ["# Documentation de l'API LocalBoost AI", "",
      "Fichier généré depuis le code par `scripts/generer_docs.py`. Documentation interactive : http://localhost:8000/docs "
      "(Swagger servi en local). Spécification complète : `openapi.json`.", "",
      "Authentification : `Authorization: Bearer <jeton d'accès>` (15 min) ; renouvellement par `POST /api/auth/refresh` "
      "avec le cookie HttpOnly `lb_refresh` (7 jours, rotation à chaque usage, détection de réutilisation).", "",
      "Toute ressource appartenant à un autre utilisateur répond **404** (son existence n'est pas révélée). "
      "Les routes `/api/admin/*` exigent le rôle administrateur (403 sinon) et ne renvoient aucune donnée personnelle.", "",
      f"Nombre de routes : {len(rows)}.", "", "| Méthode | Chemin | Groupe | Description |", "| --- | --- | --- | --- |"]
md += [f"| {m} | `{p}` | {t} | {d} |" for _, m, p, t, d in rows]
md += ["", "## Codes d'erreur", "",
       "| Code | Signification |", "| --- | --- |",
       "| 400 | Paramètre invalide (ex. état OAuth Instagram expiré) |", "| 401 | Non authentifié ou session expirée |",
       "| 403 | E-mail non confirmé, compte suspendu ou route réservée à l'administrateur |",
       "| 404 | Ressource inexistante ou appartenant à un autre utilisateur |",
       "| 409 | Conflit métier (limite de 3 analyses par jour, bilan sans résultats, compte déjà suspendu…) |",
       "| 413 | Requête de plus de 1 Mo |", "| 422 | Données invalides (validation Pydantic) |",
       "| 423 | Compte verrouillé 15 min après 5 échecs |", "| 429 | Trop de requêtes (limitation de débit) |",
       "| 502 | Service externe ou LLM indisponible, message explicite |"]
(DOC / "API.md").write_text("\n".join(md) + "\n", encoding="utf-8")

contracts = {name: getattr(A, name).model_json_schema() for name in
             ["BusinessIn", "ZoneOut", "CompetitorsOut", "ReputationOut", "CalendarOut", "TrendsOut", "PerformanceOut",
              "NicheOut", "PlanOut", "ReviewOut"]}
contracts["_api"] = {name: getattr(API, name).model_json_schema() for name in dir(API)
                     if isinstance(getattr(API, name), type) and hasattr(getattr(API, name), "model_json_schema")
                     and getattr(API, name).__module__ == API.__name__}
(DOC / "contrats_json.json").write_text(json.dumps(contracts, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"openapi.json, API.md ({len(rows)} routes) et contrats_json.json régénérés.")

# ---------------------------------------------------------------- Base de données (depuis les modèles SQLAlchemy)
from app.database import Base  # noqa: E402
from app import models  # noqa: E402,F401

ROLE = {"user": "Comptes (e-mail chiffré AES-256-GCM + index HMAC, mot de passe Argon2id, rôle, statut)",
        "email_token": "Jetons de confirmation et de réinitialisation (hash SHA-256 seulement, usage unique, expiration)",
        "refresh_session": "Sessions (jetons de rafraîchissement hachés, famille pour la rotation, révocation)",
        "business": "Fiches commerce (3 champs obligatoires + facultatifs, coordonnées)",
        "social_account": "Connexions Instagram (identifiant et jeton chiffrés, permissions, révocation, compte démo)",
        "analysis": "Analyses (sorties JSON des 6 collecteurs, erreurs, horaires et méthode par agent, mode)",
        "niche": "Les 2 niches d'une analyse (score, justification, preuves, modification par l'utilisateur)",
        "content_plan": "Plannings hebdomadaires (langue, bilan, collecte, décision de niche, planning parent)",
        "planned_post": "Les 7 publications d'un planning (code promo UNIQUE)",
        "post_result": "Résultats saisis ou collectés pour une publication",
        "cache_entry": "Cache des services externes (zone 30 jours, web 7 jours)",
        "audit_log": "Journal d'audit chaîné par SHA-256 (aucune donnée personnelle en clair)"}
SENSITIVE = {"email_enc": "chiffré AES-256-GCM", "email_hash": "HMAC-SHA256", "password_hash": "Argon2id",
             "token_hash": "SHA-256", "access_token_enc": "chiffré AES-256-GCM", "account_ref_enc": "chiffré AES-256-GCM"}
md = ["# Base de données LocalBoost AI", "",
      "Fichier généré depuis les modèles SQLAlchemy (`backend/app/models/__init__.py`) par `scripts/generer_docs.py`. "
      "Schéma relationnel : `conception/06_base_de_donnees.png`.", "",
      "SQLite avec `PRAGMA foreign_keys=ON` (clés étrangères appliquées) et journal WAL. Les tables sont créées au démarrage.", "",
      f"## Vue d'ensemble ({len(Base.metadata.tables)} tables)", "", "| Table | Rôle |", "| --- | --- |"]
md += [f"| `{t}` | {ROLE.get(t, '')} |" for t in Base.metadata.tables]
md += ["", "## Règles d'intégrité", "",
       "- **Unicité des codes promo** : `planned_post.promo_code` UNIQUE ; en cas de collision, de nouveaux codes sont tirés.",
       "- **Clés étrangères et suppression en cascade** : supprimer un compte supprime ses commerces, connexions, analyses, "
       "niches, plannings, publications et résultats (`ON DELETE CASCADE`), vérifié par les tests.",
       "- **Chiffrement** : e-mail, identifiant et jeton Instagram chiffrés (AES-256-GCM, nonce aléatoire de 12 octets).",
       "- **Isolation** : chaque requête vérifie que la ressource appartient à l'utilisateur ; sinon 404.",
       "- **Historique** : les analyses et plannings ne sont jamais écrasés ; un planning suivant pointe vers son parent.",
       "- **Contraintes CHECK** : rôle, statut, type de jeton, prix ≥ 0, score de niche 0–100, plateforme, codes utilisés ≥ 0 "
       "(le rang de niche 1 ou 2 et les 7 publications sont contrôlés par Pydantic).", ""]
for name, table in Base.metadata.tables.items():
    md += [f"## `{name}`", "", ROLE.get(name, ""), "", "| Colonne | Type | Contraintes |", "| --- | --- | --- |"]
    for c in table.columns:
        cons = []
        if c.primary_key:
            cons.append("clé primaire")
        for fk in c.foreign_keys:
            cons.append(f"→ `{fk.target_fullname}`" + (f" ON DELETE {fk.ondelete}" if fk.ondelete else ""))
        if c.unique:
            cons.append("UNIQUE")
        if not c.nullable and not c.primary_key:
            cons.append("NOT NULL")
        if c.index:
            cons.append("index")
        if c.name in SENSITIVE:
            cons.append(f"**{SENSITIVE[c.name]}**")
        md.append(f"| `{c.name}` | {c.type} | {', '.join(cons)} |")
    checks = [str(getattr(k, "sqltext", "")) for k in table.constraints if k.__class__.__name__ == "CheckConstraint"]
    if checks:
        md += ["", "Contraintes CHECK : " + " ; ".join(f"`{c}`" for c in checks)]
    md.append("")
(DOC / "BASE_DE_DONNEES.md").write_text("\n".join(md), encoding="utf-8")
print("BASE_DE_DONNEES.md régénéré.")
