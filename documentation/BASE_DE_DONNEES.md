# Base de données LocalBoost AI

Fichier généré depuis les modèles SQLAlchemy (`backend/app/models/__init__.py`) par `scripts/generer_docs.py`. Schéma relationnel : `conception/06_base_de_donnees.png`.

SQLite avec `PRAGMA foreign_keys=ON` (clés étrangères appliquées) et journal WAL. Les tables sont créées au démarrage.

## Vue d'ensemble (12 tables)

| Table | Rôle |
| --- | --- |
| `user` | Comptes (e-mail chiffré AES-256-GCM + index HMAC, mot de passe Argon2id, rôle, statut) |
| `email_token` | Jetons de confirmation et de réinitialisation (hash SHA-256 seulement, usage unique, expiration) |
| `refresh_session` | Sessions (jetons de rafraîchissement hachés, famille pour la rotation, révocation) |
| `business` | Fiches commerce (3 champs obligatoires + facultatifs, coordonnées) |
| `social_account` | Connexions Instagram (identifiant et jeton chiffrés, permissions, révocation, compte démo) |
| `analysis` | Analyses (sorties JSON des 6 collecteurs, erreurs, horaires et méthode par agent, mode) |
| `niche` | Les 2 niches d'une analyse (score, justification, preuves, modification par l'utilisateur) |
| `content_plan` | Plannings hebdomadaires (langue, bilan, collecte, décision de niche, planning parent) |
| `planned_post` | Les 7 publications d'un planning (code promo UNIQUE) |
| `post_result` | Résultats saisis ou collectés pour une publication |
| `cache_entry` | Cache des services externes (zone 30 jours, web 7 jours) |
| `audit_log` | Journal d'audit chaîné par SHA-256 (aucune donnée personnelle en clair) |

## Règles d'intégrité

- **Unicité des codes promo** : `planned_post.promo_code` UNIQUE ; en cas de collision, de nouveaux codes sont tirés.
- **Clés étrangères et suppression en cascade** : supprimer un compte supprime ses commerces, connexions, analyses, niches, plannings, publications et résultats (`ON DELETE CASCADE`), vérifié par les tests.
- **Chiffrement** : e-mail, identifiant et jeton Instagram chiffrés (AES-256-GCM, nonce aléatoire de 12 octets).
- **Isolation** : chaque requête vérifie que la ressource appartient à l'utilisateur ; sinon 404.
- **Historique** : les analyses et plannings ne sont jamais écrasés ; un planning suivant pointe vers son parent.
- **Contraintes CHECK** : rôle, statut, type de jeton, prix ≥ 0, score de niche 0–100, plateforme, codes utilisés ≥ 0 (le rang de niche 1 ou 2 et les 7 publications sont contrôlés par Pydantic).

## `user`

Comptes (e-mail chiffré AES-256-GCM + index HMAC, mot de passe Argon2id, rôle, statut)

| Colonne | Type | Contraintes |
| --- | --- | --- |
| `id` | VARCHAR(36) | clé primaire |
| `email_enc` | TEXT | NOT NULL, **chiffré AES-256-GCM** |
| `email_hash` | VARCHAR(64) | UNIQUE, NOT NULL, index, **HMAC-SHA256** |
| `password_hash` | VARCHAR(255) | NOT NULL, **Argon2id** |
| `role` | VARCHAR(16) | NOT NULL |
| `status` | VARCHAR(24) | NOT NULL |
| `created_at` | DATETIME | NOT NULL |
| `email_verified_at` | DATETIME |  |
| `failed_login_count` | INTEGER | NOT NULL |
| `locked_until` | DATETIME |  |
| `last_login_at` | DATETIME |  |

Contraintes CHECK : `status IN ('PENDING_EMAIL','ACTIVE','SUSPENDED')` ; `role IN ('creator','admin')`

## `email_token`

Jetons de confirmation et de réinitialisation (hash SHA-256 seulement, usage unique, expiration)

| Colonne | Type | Contraintes |
| --- | --- | --- |
| `id` | VARCHAR(36) | clé primaire |
| `user_id` | VARCHAR(36) | → `user.id` ON DELETE CASCADE, NOT NULL, index |
| `kind` | VARCHAR(16) | NOT NULL |
| `token_hash` | VARCHAR(64) | UNIQUE, NOT NULL, **SHA-256** |
| `expires_at` | DATETIME | NOT NULL |
| `used_at` | DATETIME |  |
| `created_at` | DATETIME | NOT NULL |

Contraintes CHECK : `kind IN ('confirm','reset')`

## `refresh_session`

Sessions (jetons de rafraîchissement hachés, famille pour la rotation, révocation)

| Colonne | Type | Contraintes |
| --- | --- | --- |
| `id` | VARCHAR(36) | clé primaire |
| `user_id` | VARCHAR(36) | → `user.id` ON DELETE CASCADE, NOT NULL, index |
| `family_id` | VARCHAR(36) | NOT NULL, index |
| `token_hash` | VARCHAR(64) | UNIQUE, NOT NULL, **SHA-256** |
| `created_at` | DATETIME | NOT NULL |
| `expires_at` | DATETIME | NOT NULL |
| `revoked_at` | DATETIME |  |
| `replaced_by` | VARCHAR(36) |  |
| `user_agent` | VARCHAR(255) | NOT NULL |

## `business`

Fiches commerce (3 champs obligatoires + facultatifs, coordonnées)

| Colonne | Type | Contraintes |
| --- | --- | --- |
| `id` | VARCHAR(36) | clé primaire |
| `user_id` | VARCHAR(36) | → `user.id` ON DELETE CASCADE, NOT NULL, index |
| `name` | VARCHAR(120) | NOT NULL |
| `address` | VARCHAR(255) | NOT NULL |
| `city` | VARCHAR(120) | NOT NULL |
| `lat` | FLOAT |  |
| `lon` | FLOAT |  |
| `geocode_source` | VARCHAR(32) |  |
| `service_type` | VARCHAR(120) | NOT NULL |
| `avg_price` | FLOAT |  |
| `highlights` | TEXT | NOT NULL |
| `created_at` | DATETIME | NOT NULL |
| `updated_at` | DATETIME | NOT NULL |

Contraintes CHECK : `avg_price IS NULL OR avg_price >= 0`

## `social_account`

Connexions Instagram (identifiant et jeton chiffrés, permissions, révocation, compte démo)

| Colonne | Type | Contraintes |
| --- | --- | --- |
| `id` | VARCHAR(36) | clé primaire |
| `business_id` | VARCHAR(36) | → `business.id` ON DELETE CASCADE, NOT NULL, index |
| `platform` | VARCHAR(16) | NOT NULL |
| `account_ref_enc` | TEXT | NOT NULL, **chiffré AES-256-GCM** |
| `access_token_enc` | TEXT | **chiffré AES-256-GCM** |
| `refresh_token_enc` | TEXT |  |
| `scopes` | VARCHAR(255) | NOT NULL |
| `expires_at` | DATETIME |  |
| `connected_at` | DATETIME | NOT NULL |
| `revoked_at` | DATETIME |  |
| `is_demo` | BOOLEAN | NOT NULL |

## `analysis`

Analyses (sorties JSON des 6 collecteurs, erreurs, horaires et méthode par agent, mode)

| Colonne | Type | Contraintes |
| --- | --- | --- |
| `id` | VARCHAR(36) | clé primaire |
| `business_id` | VARCHAR(36) | → `business.id` ON DELETE CASCADE, NOT NULL, index |
| `status` | VARCHAR(16) | NOT NULL |
| `mode` | VARCHAR(8) | NOT NULL |
| `started_at` | DATETIME | NOT NULL |
| `finished_at` | DATETIME |  |
| `duration_s` | FLOAT |  |
| `progress_json` | JSON | NOT NULL |
| `zone_json` | JSON |  |
| `competitors_json` | JSON |  |
| `reputation_json` | JSON |  |
| `calendar_json` | JSON |  |
| `trends_json` | JSON |  |
| `performance_json` | JSON |  |
| `errors_json` | JSON | NOT NULL |
| `timings_json` | JSON | NOT NULL |

## `niche`

Les 2 niches d'une analyse (score, justification, preuves, modification par l'utilisateur)

| Colonne | Type | Contraintes |
| --- | --- | --- |
| `id` | VARCHAR(36) | clé primaire |
| `analysis_id` | VARCHAR(36) | → `analysis.id` ON DELETE CASCADE, NOT NULL, index |
| `rank` | INTEGER | NOT NULL |
| `label` | VARCHAR(255) | NOT NULL |
| `score` | INTEGER | NOT NULL |
| `justification` | TEXT | NOT NULL |
| `evidence_json` | JSON | NOT NULL |
| `edited_by_user` | BOOLEAN | NOT NULL |

Contraintes CHECK : `score BETWEEN 0 AND 100`

## `content_plan`

Plannings hebdomadaires (langue, bilan, collecte, décision de niche, planning parent)

| Colonne | Type | Contraintes |
| --- | --- | --- |
| `id` | VARCHAR(36) | clé primaire |
| `analysis_id` | VARCHAR(36) | → `analysis.id` ON DELETE CASCADE, NOT NULL, index |
| `week_start` | VARCHAR(10) | NOT NULL |
| `niche_id` | VARCHAR(36) | → `niche.id` ON DELETE SET NULL |
| `parent_plan_id` | VARCHAR(36) | → `content_plan.id` ON DELETE SET NULL |
| `language` | VARCHAR(2) | NOT NULL |
| `review_json` | JSON |  |
| `is_demo` | BOOLEAN | NOT NULL |
| `created_at` | DATETIME | NOT NULL |

## `planned_post`

Les 7 publications d'un planning (code promo UNIQUE)

| Colonne | Type | Contraintes |
| --- | --- | --- |
| `id` | VARCHAR(36) | clé primaire |
| `plan_id` | VARCHAR(36) | → `content_plan.id` ON DELETE CASCADE, NOT NULL, index |
| `position` | INTEGER | NOT NULL |
| `day` | VARCHAR(16) | NOT NULL |
| `time` | VARCHAR(5) | NOT NULL |
| `platform` | VARCHAR(16) | NOT NULL |
| `format` | VARCHAR(32) | NOT NULL |
| `idea` | TEXT | NOT NULL |
| `hook` | TEXT | NOT NULL |
| `script` | TEXT | NOT NULL |
| `caption` | TEXT | NOT NULL |
| `hashtags_json` | JSON | NOT NULL |
| `location_tag` | VARCHAR(255) | NOT NULL |
| `cta` | TEXT | NOT NULL |
| `promo_code` | VARCHAR(32) | UNIQUE, NOT NULL, index |
| `justification` | TEXT | NOT NULL |

Contraintes CHECK : `platform IN ('instagram','tiktok')`

## `post_result`

Résultats saisis ou collectés pour une publication

| Colonne | Type | Contraintes |
| --- | --- | --- |
| `id` | VARCHAR(36) | clé primaire |
| `planned_post_id` | VARCHAR(36) | → `planned_post.id` ON DELETE CASCADE, UNIQUE, NOT NULL |
| `promo_uses` | INTEGER | NOT NULL |
| `views` | INTEGER |  |
| `likes` | INTEGER |  |
| `comments` | INTEGER |  |
| `shares` | INTEGER |  |
| `collected_at` | DATETIME | NOT NULL |
| `source` | VARCHAR(16) | NOT NULL |

Contraintes CHECK : `promo_uses >= 0`

## `cache_entry`

Cache des services externes (zone 30 jours, web 7 jours)

| Colonne | Type | Contraintes |
| --- | --- | --- |
| `key` | VARCHAR(128) | clé primaire |
| `source` | VARCHAR(32) | NOT NULL |
| `payload_json` | JSON | NOT NULL |
| `fetched_at` | DATETIME | NOT NULL |
| `expires_at` | DATETIME | NOT NULL, index |

## `audit_log`

Journal d'audit chaîné par SHA-256 (aucune donnée personnelle en clair)

| Colonne | Type | Contraintes |
| --- | --- | --- |
| `id` | INTEGER | clé primaire |
| `actor` | VARCHAR(64) | NOT NULL |
| `action` | VARCHAR(64) | NOT NULL |
| `target` | VARCHAR(64) | NOT NULL |
| `details` | JSON | NOT NULL |
| `created_at` | DATETIME | NOT NULL |
| `prev_hash` | VARCHAR(64) | NOT NULL |
| `entry_hash` | VARCHAR(64) | NOT NULL |
