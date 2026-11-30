# Rapport de TP – CI/CD M1

Nom(s) :
Dépôt :

## Jour 1 – Contrôle des changements et premier pipeline

### Règles de protection choisies et justification

Un ruleset nommé `protection-main` est actif sur le dépôt. Il cible la branche par défaut
(`~DEFAULT_BRANCH`, donc `main`) et ne comporte aucun acteur autorisé à le contourner :
le propriétaire du dépôt y est soumis comme n'importe quel contributeur.

| Règle | Risque couvert |
| --- | --- |
| `deletion` | Empêche la suppression de `main`, pour qu'une fausse manipulation ne fasse pas disparaître la branche de référence et tout l'historique qu'elle porte. |
| `non_fast_forward` | Interdit la réécriture d'historique par `git push --force`, pour qu'un commit déjà publié ne puisse pas être effacé ou remplacé dans le dos des autres contributeurs. |
| `pull_request` | Impose que tout changement passe par une pull request, pour qu'aucun code n'arrive sur `main` sans être passé par une étape de relecture visible et tracée. |
| `dismiss_stale_reviews_on_push` = `true` | Annule les approbations existantes dès qu'un nouveau commit est poussé, pour qu'une PR ne soit pas fusionnée sur la foi d'une relecture qui portait sur une version antérieure du code. |
| `required_review_thread_resolution` = `true` | Exige que toutes les conversations soient résolues avant la fusion, pour qu'une remarque de relecture ne soit pas enterrée en restant simplement sans réponse. |

Deux paramètres ont été volontairement assouplis, et c'est le seul point faible assumé de
cette configuration :

- **`required_approving_review_count` = `0`.** Je travaille seul sur ce dépôt et GitHub
  interdit d'approuver sa propre pull request : exiger une approbation bloquerait
  définitivement toute fusion. La relecture a donc bien eu lieu, mais sous forme d'un
  commentaire laissé par un voisin sur la PR de l'étape 5, et la règle
  `required_review_thread_resolution` garantit que ce commentaire devait être traité et
  résolu avant que la fusion devienne possible. Dans une équipe réelle, ce compteur
  passerait à 1 au minimum.
- **`require_code_owner_review` = `false`.** Le fichier `.github/CODEOWNERS` désigne
  `@hm-950` comme propriétaire de l'ensemble du dépôt, c'est-à-dire moi-même. Exiger la
  revue du code owner reviendrait à exiger ma propre approbation, ce qui retombe sur le
  blocage décrit ci-dessus. Le fichier CODEOWNERS garde malgré tout son intérêt : il
  documente qui est responsable de quoi et désigne automatiquement le relecteur dès que le
  dépôt comptera plus d'une personne.

### Preuve du refus de push direct

Un commit `test: push direct interdit` a été créé directement sur `main` puis poussé. Le
serveur a rejeté l'opération avec l'erreur `GH013` :

![Push direct refusé](docs/captures/etape4-push-refuse.png)

Le refus vient de GitHub et non du poste de travail : le commit existait bien en local, il
n'a simplement jamais pu atteindre le dépôt distant. Le dépôt local a ensuite été remis en
état avec `git reset --hard origin/main`.

### Changement passé par le circuit complet

Le champ `priority` des tâches a été ajouté en suivant le circuit imposé par le ruleset :
branche dédiée `feat/priorite-taches`, deux commits séparés (code puis tests), pull request
remplissant le modèle du dépôt, relecture par un voisin en commentaire, résolution de la
conversation, puis fusion.

- Pull request : https://github.com/hm-950/vincitasks/pull/2
- Règles de contribution (CODEOWNERS et modèle de PR) : https://github.com/hm-950/vincitasks/pull/1

### Durée du pipeline avant / après cache

À compléter lors de la mise en place du pipeline d'intégration continue.

### Difficultés rencontrées

- La première tentative de capture d'écran était vide : la commande PowerShell utilisée
  lisait le presse-papier alors que celui-ci ne contenait aucune image. Le terminal est en
  outre resté bloqué sur une invite de continuation `>>`, l'apostrophe de `d'écran` ayant
  ouvert une chaîne de caractères jamais refermée, si bien que les commandes tapées ensuite
  n'étaient pas exécutées. Il a fallu interrompre la saisie avant de pouvoir relancer le
  `git push` et capturer la véritable erreur `GH013`.
- L'appel `gh api /repos/...` échoue sous Git Bash sur Windows : le shell réécrit le chemin
  commençant par `/` en chemin de système de fichiers. Il faut écrire l'endpoint sans la
  barre oblique initiale (`gh api repos/...`).

## Jour 2 – Build, versionnement et déploiement continu

## Jour 3 – Sécurité dans le pipeline (secrets, SAST, SCA)

## Jour 4 – DAST, non-régression, performance du pipeline
