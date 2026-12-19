# LocalBoost AI

Agence marketing automatique multi-agents pour petits commerces et créateurs.
Le commerçant saisit trois informations (nom, localisation, type de service) ; neuf agents
coordonnés par LangGraph analysent le quartier, les concurrents, la réputation, le calendrier,
les tendances et (si connecté) le compte Instagram, puis proposent une niche cible et un planning
de sept publications optimisées, chacune avec un code promo pour mesurer les résultats.

> Projet en cours de réalisation — voir `PROGRESS.md`. Les instructions d'installation et de
> démarrage seront complétées à la fin du développement.

## Structure
```
frontend/   React (Leaflet, Recharts)
backend/    FastAPI, SQLAlchemy, LangGraph, agents, connecteurs
docs/       documents de référence, diagrammes, API, contrats JSON
captures/   captures d'écran réelles (Playwright)
resultats/  résultats des tests exécutés
rapport/    rapport Word et PDF
soutenance/ présentation, script oral, scénario de démonstration
scripts/    scripts d'installation et de démarrage
```

## Configuration
Copier `.env.example` en `.env` et renseigner les clés. Aucun secret ne doit être versionné.
