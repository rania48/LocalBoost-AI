# Documentation de l'API LocalBoost AI

Documentation interactive : http://localhost:8000/docs (Swagger, servi en local). Spécification complète : `openapi.json`.

Authentification : `Authorization: Bearer <jeton d'accès>` (15 min) ; renouvellement par `POST /api/auth/refresh` avec le cookie HttpOnly `lb_refresh` (7 jours, rotation à chaque usage).

Toute ressource appartenant à un autre utilisateur répond **404** (son existence n'est pas révélée).

| Méthode | Chemin | Groupe | Description |
| --- | --- | --- | --- |
| POST | `/api/auth/register` | Authentification | Register |
| POST | `/api/auth/confirm` | Authentification | Confirm Email |
| POST | `/api/auth/resend-confirmation` | Authentification | Resend Confirmation |
| POST | `/api/auth/login` | Authentification | Login |
| POST | `/api/auth/refresh` | Authentification | Refresh |
| POST | `/api/auth/logout` | Authentification | Logout |
| POST | `/api/auth/forgot-password` | Authentification | Forgot Password |
| POST | `/api/auth/reset-password` | Authentification | Reset Password |
| GET | `/api/auth/me` | Authentification | Me |
| POST | `/api/auth/change-password` | Authentification | Change Password |
| GET | `/api/auth/sessions` | Authentification | Sessions |
| DELETE | `/api/auth/sessions/{session_id}` | Authentification | Revoke Session |
| DELETE | `/api/auth/account` | Authentification | Delete Account |
| GET | `/api/config` | Système | Public Config |
| GET | `/api/dev/outbox` | Système | Boîte d'envoi de démonstration : disponible SEULEMENT en développement + mode démo + sans SMTP. |
| GET | `/api/businesses` | Commerces | List Businesses |
| POST | `/api/businesses` | Commerces | Create Business |
| GET | `/api/businesses/{business_id}` | Commerces | Get Business |
| PUT | `/api/businesses/{business_id}` | Commerces | Update Business |
| DELETE | `/api/businesses/{business_id}` | Commerces | Delete Business |
| POST | `/api/businesses/{business_id}/geocode` | Commerces | Geocode Business |
| GET | `/api/businesses/{business_id}/instagram/connect` | Instagram | Instagram Connect |
| POST | `/api/instagram/callback` | Instagram | Instagram Callback |
| POST | `/api/businesses/{business_id}/instagram/demo` | Instagram | Instagram Demo |
| DELETE | `/api/businesses/{business_id}/instagram` | Instagram | Instagram Revoke |
| POST | `/api/businesses/{business_id}/analyses` | Analyses | Start Analysis |
| GET | `/api/businesses/{business_id}/analyses` | Analyses | List Analyses |
| GET | `/api/analyses/{analysis_id}` | Analyses | Get Analysis |
| PUT | `/api/niches/{niche_id}` | Analyses | Update Niche |
| POST | `/api/analyses/{analysis_id}/plans` | Plannings | Nouveau planning après modification de la niche ou changement de langue. |
| GET | `/api/plans/{plan_id}` | Plannings | Get Plan |
| GET | `/api/plans/{plan_id}/pdf` | Plannings | Export Pdf |
| PUT | `/api/posts/{post_id}/result` | Résultats | Save Result |
| POST | `/api/plans/{plan_id}/review` | Résultats | Bilan hebdomadaire (Performance Checker) puis planning suivant ajusté (Content Creator), via le graphe hebdomadaire. |
| GET | `/api/businesses/{business_id}/results` | Résultats | Résultats de tous les plannings du commerce (graphiques). |
| GET | `/api/health` | Système | Health |
