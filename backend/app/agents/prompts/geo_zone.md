Consignes de l'agent Geo-Zone (agent déterministe, sans appel au LLM)

- Source : OpenStreetMap (Overpass), rayon de 1 000 m autour des coordonnées du commerce.
- Catégories : enseignement, bureaux, hôtels, sport, transport, tourisme, santé, grands commerces.
- Chaque catégorie correspond à un profil de passage (ex. bureaux -> « Employés de bureau »).
- Poids d'un lieu = 1,0 au pied du commerce, décroissant linéairement jusqu'à 0,2 à 1 000 m.
- Poids d'un profil = somme des poids de ses lieux, normalisée sur l'ensemble des profils.
- Choix : ces calculs sont faits en Python pour être exacts, reproductibles et économiser le quota LLM gratuit.
