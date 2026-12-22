# Réinstallation à blanc — 21/12/2026, 22:47–22:54

Source : `LocalBoost_AI_PFA.zip` décompressé dans un dossier vierge (`Bureau\LocalBoost_AI_verif`), machine virtuelle
Linux du PC du groupe (Python 3.10.12, Node 22).

| Étape | Résultat |
| --- | --- |
| Recherche des valeurs secrètes du `.env` du PC dans le contenu décompressé | 3 valeurs vérifiées, 0 occurrence |
| Recherche de motifs de clés (gsk_, tvly-, AIza, sk-) | aucune |
| Fichiers exclus (`.env`, bases SQLite, `node_modules`, environnements Python, `logs/`, caches) | absents |
| Dépendances Python (`backend/requirements-dev.txt`) | installées sans erreur |
| `scripts/generate_secrets.py` | secrets locaux générés |
| `pytest` | **94 réussis** en 74,4 s |
| `npm install` puis `npm run build` (frontend) | réussis (build en 3,7 s) |

Écart : l'environnement Python a été créé hors du dossier partagé Windows, car `venv` y échoue (`ensurepip` refusé sur le
montage). Sous Windows, `installer.bat` a été exécuté avec succès le 21/12 sur le dossier de travail.
