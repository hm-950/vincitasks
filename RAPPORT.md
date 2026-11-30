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

### Premier pipeline CI (TP 1B)

Le workflow `.github/workflows/ci.yml` a d'abord pris la forme d'un job unique `test` sur
`ubuntu-latest`, déclenché sur `push` et `pull_request` vers `main`, avec des permissions
réduites à `contents: read`. Il enchaîne checkout, installation de Python 3.12, installation
des dépendances, `ruff check .` puis `pytest --junitxml=rapport-tests.xml`.

| Mesure | Valeur |
| --- | --- |
| Durée totale du job `test` | 9 s |
| Durée de l'étape `pip install -r requirements-dev.txt` (sans cache) | 4 s |
| Délai entre le `git push` et la notification d'échec | 22 s |

Pour vérifier que le pipeline détecte réellement une régression, `test_health` a été modifié
pour attendre `ko` au lieu de `ok`, puis poussé. Le job a échoué sur la ligne suivante :

```
E       AssertionError: assert 'ok' == 'ko'
tests/test_tasks.py:4: AssertionError
FAILED tests/test_tasks.py::test_health - AssertionError: assert 'ok' == 'ko'
```

Le changement a ensuite été annulé avec `git revert`, et le pipeline est repassé au vert sur
la même branche avant la fusion.

**Pourquoi ce délai de 22 secondes compte pour l'équipe.** Un défaut coûte d'autant moins
cher qu'il est trouvé près du moment où il a été introduit : à 22 secondes, le développeur a
encore en tête le code qu'il vient d'écrire et corrige sans avoir à reconstruire le contexte.
Si ce retour prenait vingt minutes, il serait déjà passé à autre chose et chaque correction
imposerait un changement de contexte coûteux. Un retour rapide change aussi le comportement
de l'équipe : on pousse volontiers de petits changements fréquents quand la vérification est
immédiate, alors qu'un pipeline lent pousse à accumuler les modifications dans de gros lots
plus difficiles à relire et à diagnostiquer. Enfin, tant que l'échec n'est pas signalé, la
branche cassée reste un candidat à la fusion et un collègue peut construire son travail
par-dessus. Le délai de retour n'est donc pas une mesure de confort, c'est ce qui détermine
la taille du périmètre à inspecter le jour où quelque chose casse.

### Durée du pipeline avant / après cache

Les trois mesures portent sur l'étape `pip install -r requirements-dev.txt`, relevée sur le
job qui installe les dépendances avec Python 3.12.

| Passage | Configuration | Durée du `pip install` |
| --- | --- | --- |
| Avant cache (TP 1B) | job unique, aucun cache configuré | 4 s |
| 1er passage (TP 1C) | cache pip activé mais encore vide, il est alimenté à la fin du job | 4 s |
| 2e passage (TP 1C) | cache pip présent et restauré au début du job | 2 s |

Le premier passage ne gagne rien, et c'est attendu : le cache doit d'abord être constitué
avant de pouvoir servir. Le gain apparaît au passage suivant, où la durée d'installation est
divisée par deux parce que les paquets sont restaurés depuis le cache au lieu d'être
retéléchargés depuis PyPI. Le gain absolu reste modeste ici, deux secondes, parce que le
projet ne dépend que de Flask, pytest et ruff ; sur un projet réel comptant plusieurs dizaines
de dépendances, le même mécanisme fait tomber des installations de plusieurs minutes à
quelques secondes. La clé du cache étant `requirements-dev.txt`, il est automatiquement
invalidé dès qu'une dépendance change, ce qui évite de travailler sur un environnement
périmé.

### Pipeline industrialisé (TP 1C)

Le workflow a ensuite été réécrit pour passer d'un script de vérification à un pipeline
exploitable au quotidien.

- **Deux jobs enchaînés par `needs`.** Le job `Lint (ruff)` s'exécute en premier et le job
  `Tests (Python ...)` ne démarre que s'il réussit. Un code qui ne passe pas le lint ne
  mobilise donc pas inutilement les exécuteurs de la matrice, et le rapport d'échec distingue
  clairement un problème de forme d'un problème de comportement.
- **Matrice `3.11` et `3.12` avec `fail-fast: false`.** L'application est validée sur les deux
  versions de Python visées, ce qui révèle les incompatibilités avant la mise en production
  plutôt qu'après. `fail-fast: false` empêche l'annulation des autres versions dès la première
  en échec : on voit d'un coup si le problème touche une seule version ou toutes.
- **Permissions minimales.** Le workflow déclare `permissions: contents: read`. Le jeton
  fourni aux jobs est donc en lecture seule et ne peut ni pousser de commit, ni modifier une
  release, ni ouvrir une issue. Si une dépendance ou une action tierce se révélait
  malveillante, son pouvoir de nuisance resterait limité à la lecture d'un dépôt déjà public.
- **Artefact JUnit publié avec `if: always()`.** Chaque version de la matrice produit
  `rapport-tests-<version>.xml`, téléversé sous le nom `rapport-junit-py<version>`. La
  condition `always()` est le point important : l'artefact est publié même quand les tests
  échouent, c'est-à-dire précisément dans le cas où l'on a besoin de l'examiner.
- **`concurrency` avec `cancel-in-progress: true`.** Le groupe `ci-${{ github.ref }}` fait
  qu'un nouveau push sur une branche annule l'exécution encore en cours sur cette même
  branche. On cesse de payer des minutes d'exécution pour valider un commit déjà remplacé, et
  le résultat affiché correspond toujours au dernier état de la branche.
- **Badge CI dans le README.** L'état de la branche `main` est visible dès la page d'accueil
  du dépôt, sans avoir à ouvrir l'onglet Actions.
- **Déclenchement manuel.** `workflow_dispatch` permet de relancer le pipeline sans produire
  un commit vide.

**Checks obligatoires et branches à jour.** Le ruleset `protection-main` a été complété par
une règle `required_status_checks` portant sur les trois contextes `Lint (ruff)`,
`Tests (Python 3.11)` et `Tests (Python 3.12)`, avec
`strict_required_status_checks_policy: true`. Les deux moitiés comptent : la première exige
que le pipeline soit vert, la seconde exige que la branche soit à jour avec `main` au moment
de la fusion. Sans cette seconde condition, une PR validée sur un état ancien de `main`
pourrait être fusionnée alors que `main` a changé entre-temps, et produire une branche
principale cassée alors que chaque PR prise isolément était verte.

La règle a été vérifiée en conditions réelles : la pull request
[#6](https://github.com/hm-950/vincitasks/pull/6) casse volontairement `test_health`. Les
deux jobs de tests échouent, ils sont marqués `Required`, et le bouton de fusion est
indisponible.

![Merge bloqué](docs/captures/etape12-merge-bloque.png)

Cette pull request a été fermée sans fusion et sa branche supprimée, conformément à son
objectif de démonstration.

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
