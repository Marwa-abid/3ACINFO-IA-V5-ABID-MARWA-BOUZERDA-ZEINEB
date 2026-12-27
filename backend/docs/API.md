# Contrat d'API pour le frontend (Zeineb)

Base : `http://127.0.0.1:8000` · Documentation interactive : `/docs` · Schéma complet : `docs/openapi.json`

## Connexion
`POST /auth/login` en **formulaire** (`application/x-www-form-urlencoded`) : `username` (e-mail), `password`.
Réponse : `{access_token, token_type, user}`. Ensuite : en-tête `Authorization: Bearer <token>`.

## Écrans et routes
| Écran | Routes |
|---|---|
| Inscription, profil | `POST /auth/register`, `GET /me`, `GET/PUT /me/preferences` |
| Tableau de bord | `GET /itineraries`, `GET /reservations`, `GET /notifications`, `GET /notifications/unread-count`, `POST /notifications/{id}/read`, `POST /notifications/read-all` |
| Destinations et offres | `GET /destinations`, `GET /destinations/{destination}/images?limit=6`, `POST /destinations/images/{photo_id}/use`, `GET /offers?destination=&type=&start_date=&travelers=&max_price=` |
| Itinéraire | `GET/POST /itineraries`, `PUT /itineraries/{id}?confirm=true`, `POST /budget` |
| Réservations | `POST /reservations`, `PATCH /reservations/{ref}`, `GET /reservations/{ref}/cancellation-fees`, `POST /reservations/{ref}/cancel` |
| Espace conseiller | `POST /offers`, `PUT /offers/{id}`, `PUT /offers/{id}/availability` |
| Assistant | `POST /assistant/chat`, `/assistant/plan`, `/assistant/suggest-destinations`, `/assistant/explain-conditions`, `GET /conversations`, `GET /conversations/{id}` |
| Documents (admin) | `GET/POST /documents`, `POST /documents/reindex` |
| Administration | `GET /admin/users`, `PATCH /admin/users/{id}`, `GET /admin/agent-logs` |

## Confirmations (obligatoires)
Toute écriture sensible demande `"confirm": true` (afficher d'abord une boîte de dialogue).
Sans cela : `409 confirmation_requise`.

## Chat
```json
POST /assistant/chat
{"message": "Annule ma réservation RSV-3017", "conversation_id": null}
```
Réponse :
```json
{"conversation_id": 1, "answer": "...", "sources": [{"source": "...", "document": "...", "page": 1, "extrait": "..."}],
 "tool_calls": [{"outil": "gerer_reservation", "arguments": {}, "succes": true, "resultat": "..."}],
 "pending_action": {"id": 1, "summary": "...", "status": "en_attente"}}
```
Si `pending_action` n'est pas nul, afficher deux boutons :
`POST /assistant/actions/{id}/confirm` ou `/reject`.
`resultat` est un texte tronqué à 1500 caractères : l'afficher tel quel.
La réponse inclut également `images` (liste vide hors demande d'images). Le endpoint de galerie renvoie
`{destination, images: [{url, description, source, source_url, photographer, photo_id, photographer_url, unsplash_url, download_location}]}` et nécessite un jeton utilisateur.
Les propriétés existantes restent inchangées. Les URL `url` sont celles retournées par `photo.urls.raw` et doivent
être hotlinkées sans retirer leurs paramètres. `source_url`, `photographer_url` et `unsplash_url` portent
`utm_source=marzeitrip&utm_medium=referral` pour respecter l'attribution Unsplash.
Quand l'utilisateur choisit ou applique réellement une photo, le frontend appelle
`POST /destinations/images/{photo_id}/use` avec `{"download_location":"<valeur renvoyée>"}` et son jeton.
Ne pas appeler cet endpoint lors de la seule recherche ou affichage. Le backend valide l'hôte et l'identifiant avant
d'envoyer la requête de suivi à Unsplash.

## Notifications
Toutes les routes de notification nécessitent l'authentification et sont limitées au compte du jeton courant.
`GET /notifications?unread_only=true` renvoie les notifications récentes avec leur `type` et leur état `read`.
`GET /notifications/unread-count` renvoie `{count}` ; `POST /notifications/read-all` marque uniquement les
notifications de l'utilisateur courant comme lues. Les types incluent `reservation_confirmed`,
`reservation_modified`, `reservation_cancelled`, `reservation_option`, `itinerary_saved` et `offer`.
L'e-mail est envoyé à l'adresse de compte lorsque SMTP est configuré ; une panne d'e-mail n'annule pas l'opération.

## Erreurs
Toujours `{"error": "code", "message": "texte à afficher"}` (401, 403, 404, 409, 422, 503).
