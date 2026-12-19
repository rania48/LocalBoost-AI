Consignes de l'agent Performance Analyst (agent déterministe, sans appel au LLM)

- Source : API Instagram officielle (Instagram API with Instagram Login), lecture seule, compte connecté par OAuth.
- Données : publications récentes, vues, likes, commentaires, partages, démographie agrégée des abonnés (âge, ville) si disponible.
- Taux d'engagement = (likes + commentaires + partages) / vues × 100, calculé avec pandas seulement si vues > 0.
- Agrégations par format (Reel, carrousel, photo, vidéo) et par heure de publication.
- Sans compte connecté : « connected = false », aucune statistique n'est inventée.
