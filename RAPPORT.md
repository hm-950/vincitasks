# Rapport de TP – CI/CD M1

Nom(s) : Hameem Mohammed
Dépôt : https://github.com/hm-950/vincitasks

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
| `required_review_thread_resolution` = `true` | Exige que tout fil de discussion ouvert sur une ligne de code soit résolu avant la fusion, pour qu'une remarque de relecture ne soit pas enterrée en restant simplement sans réponse. Elle ne s'applique pas aux commentaires généraux, qui n'ouvrent pas de fil. |

Deux paramètres ont été volontairement assouplis, et c'est le seul point faible assumé de
cette configuration :

- **`required_approving_review_count` = `0`.** Je travaille seul sur ce dépôt et GitHub
  interdit d'approuver sa propre pull request : exiger une approbation bloquerait
  définitivement toute fusion. La relecture a donc bien eu lieu, mais sous forme d'un
  commentaire général de relecture laissé par sofyane927 sur la PR de l'étape 5, auquel
  j'ai répondu avant de fusionner. Il faut être précis sur ce point : un commentaire général
  n'ouvre pas de fil de discussion, il n'y avait donc rien à marquer comme résolu et la règle
  `required_review_thread_resolution` n'a pas eu d'effet bloquant ici. Cette règle ne porte
  que sur les commentaires en ligne, attachés à une ligne de code précise : ce sont eux qui
  créent un fil que GitHub refuse de laisser ouvert au moment de la fusion. Elle reste donc
  utile pour toute remarque pointant une ligne de code, mais la relecture de cette PR a reposé
  sur ma seule discipline, pas sur une contrainte technique. Dans une équipe réelle, ce
  compteur passerait à 1 au minimum.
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
remplissant le modèle du dépôt, relecture par sofyane927 sous forme d'un commentaire général
sur la PR, réponse de ma part à ce commentaire, puis fusion. Aucun fil de discussion en ligne
n'a été ouvert, il n'y avait donc aucune conversation à résoudre avant la fusion.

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

### Bonus

#### a. Hook pre-commit

`.pre-commit-config.yaml` déclare un unique hook, `ruff`, fourni par le dépôt
`https://github.com/astral-sh/ruff-pre-commit` épinglé à la révision `v0.7.4`. Après
`pre-commit install`, un script est posé dans `.git/hooks/pre-commit` et s'exécute avant
chaque commit : si le lint échoue, le commit est refusé et le code fautif ne rentre jamais
dans l'historique.

Ce hook ne remplace pas la CI, il la complète, et les deux jouent à des moments différents.
Le hook donne un retour avant même que le commit existe, c'est-à-dire au plus près de la
frappe, et il évite la boucle lente consistant à commiter, pousser, attendre le pipeline,
découvrir une erreur de lint, corriger et recommencer. La CI, elle, reste indispensable parce
qu'elle est la seule barrière que l'on ne peut pas contourner : un hook local peut être
désinstallé, ignoré avec `git commit --no-verify`, ou tout simplement absent chez un nouveau
contributeur qui n'a pas lancé `pre-commit install`. Le hook est une commodité pour le
développeur, la CI est la garantie pour l'équipe. La révision du hook est épinglée pour que
tout le monde applique exactement la même version de ruff.

**Justification de la nouvelle dépendance.** `pre-commit==4.0.1` est ajouté à
`requirements-dev.txt` et non à `requirements.txt` : c'est un outil de développement, il
n'est jamais installé dans l'image qui fait tourner l'application en production et n'élargit
donc pas sa surface d'attaque. La version est épinglée comme les autres dépendances du
projet, pour que l'environnement soit reproductible. L'outil est largement utilisé, maintenu,
et se contente d'orchestrer des hooks déjà déclarés dans le dépôt.

#### b. Commits signés

La signature repose sur une clé SSH dédiée, `~/.ssh/id_ed25519_signing`, distincte de toute
clé d'authentification, et dont la partie publique est déclarée sur GitHub avec le type
`signing`. La configuration est volontairement posée au niveau du dépôt et non en global :

```
git config gpg.format ssh
git config user.signingkey <chemin de la clé publique>
git config commit.gpgsign true
```

Chaque commit porte désormais un champ `gpgsig`, vérifiable localement avec
`git log --show-signature`. La règle `required_signatures` a ensuite été ajoutée au ruleset
`protection-main` pour que la branche par défaut n'accepte plus que des commits signés.

**Signer un commit ne suffit pas à le faire afficher `Verified`.** Les trois premiers commits
signés, ceux de la [PR #8](https://github.com/hm-950/vincitasks/pull/8), sont d'abord apparus
`Unverified` sur GitHub, avec le motif `unknown_key` renvoyé par l'API :

```
dfcf059 verified=false reason=unknown_key
41b4edf verified=false reason=unknown_key
4e3ecfb verified=false reason=unknown_key
```

La cause est une étape manquante : la clé privée signait bien les commits en local, mais la
clé publique correspondante n'avait pas encore été déclarée sur le compte GitHub avec le type
`signing`. Il ne suffit donc pas de configurer git, il faut aussi que GitHub connaisse la clé
pour pouvoir confronter la signature à une identité. À noter qu'une clé enregistrée comme
`Authentication Key` ne joue aucun rôle ici : les deux types sont distincts et une même clé
doit être déclarée séparément en `Signing Key`.

Une fois la clé publique ajoutée au compte avec le bon type, GitHub a revérifié les
signatures existantes de lui-même. Les mêmes trois commits sont désormais valides, sans
qu'aucune réécriture d'historique n'ait été nécessaire :

```
dfcf059 verified=true reason=valid
41b4edf verified=true reason=valid
4e3ecfb verified=true reason=valid
```

La condition de rattachement est que l'adresse de l'auteur soit une adresse vérifiée du
compte. Ici il s'agit de `207473682+hm-950@users.noreply.github.com`, l'adresse `noreply`
fournie par GitHub, qui remplit ce rôle tout en évitant de publier une adresse personnelle
dans l'historique. Le commit de la présente pull request est signé avec la même clé et
affiché `Verified` dès sa publication, ce qui confirme que la chaîne complète fonctionne.

Ce que cela protège : l'identité de l'auteur. Par défaut, les champs `user.name` et
`user.email` d'un commit sont du texte libre que n'importe qui peut renseigner avec la valeur
de son choix. Rien n'empêche techniquement un tiers de produire un commit qui semble écrit par
un collègue, et donc de faire passer du code pour relu ou pour légitime en s'appuyant sur la
confiance accordée à ce nom. La signature attache au commit une preuve cryptographique que
son auteur détenait bien la clé privée associée, et `required_signatures` transforme cette
bonne pratique en condition d'entrée sur `main`. C'est une protection qui compte surtout le
jour où l'on doit répondre à la question « qui a introduit ce changement », par exemple lors
d'un audit ou après un incident.

#### c. Équivalent GitLab CI

Le fichier `.gitlab-ci.yml` reproduit le pipeline GitHub Actions avec les mécanismes propres à
GitLab. **Il est écrit à titre d'exercice de comparaison mais n'a pas été exécuté sur
GitLab.com, faute de projet GitLab miroir du dépôt.** Sa syntaxe a été validée localement.

| Besoin | GitHub Actions | GitLab CI |
| --- | --- | --- |
| Déclencheurs | `on: push` / `pull_request` sur `main`, plus `workflow_dispatch` | `workflow: rules` filtrant sur `$CI_PIPELINE_SOURCE == "merge_request_event"` et `$CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH`, le déclenchement manuel étant natif dans l'interface |
| Organisation du travail | des `jobs` nommés, exécutés en parallèle par défaut | des `stages` ordonnés, les `jobs` d'un même stage tournant en parallèle |
| Dépendance entre travaux | `needs: lint` | `needs: [lint]`, qui comme son homologue permet de démarrer sans attendre tout le stage précédent |
| Matrice de versions | `strategy.matrix.python-version` avec `fail-fast: false` | `parallel.matrix` avec une variable `PYTHON_VERSION`, sans annulation croisée par défaut |
| Environnement d'exécution | `runs-on: ubuntu-latest` plus `actions/setup-python` | `image: python:$PYTHON_VERSION-slim`, l'image Docker porte directement la version |
| Cache des dépendances | `cache: pip` et `cache-dependency-path` gérés par `actions/setup-python` | bloc `cache` explicite avec `key.files: [requirements-dev.txt]` et `PIP_CACHE_DIR` pointant dans le répertoire du projet |
| Artefacts et rapports de test | `actions/upload-artifact@v4` avec `if: always()` | `artifacts.when: always` et `artifacts.reports.junit`, qui en plus intègre les résultats dans l'interface de la merge request |
| Annulation des exécutions obsolètes | `concurrency` avec `cancel-in-progress: true` | `interruptible: true` sur les jobs, combiné au réglage d'auto-annulation du projet |
| Permissions du jeton | `permissions: contents: read`, déclaratif dans le workflow | pas d'équivalent déclaratif par job : le périmètre du `CI_JOB_TOKEN` se règle au niveau du projet |

Les deux outils résolvent les mêmes problèmes et la traduction d'un pipeline de l'un vers
l'autre est largement mécanique, ce qui limite le risque d'enfermement chez un fournisseur.
Les différences tiennent surtout à la philosophie : GitHub Actions s'appuie sur des actions
réutilisables publiées par des tiers, là où GitLab privilégie des mots-clés intégrés et une
image Docker explicite, ce qui rend le pipeline plus lisible et réduit la dépendance à du code
externe. Le point le moins bien traduit est celui des permissions, car la restriction du jeton
au niveau du workflow n'a pas d'équivalent direct côté GitLab, où ce réglage se fait en dehors
du fichier et échappe donc à la revue de code.

### Difficultés rencontrées

- Les premiers commits signés sont restés affichés `Unverified` avec le motif `unknown_key`
  alors que `git log --show-signature` les validait en local. La configuration de git ne
  suffisait pas : il manquait la déclaration de la clé publique sur le compte GitHub en type
  `Signing Key`. La clé avait d'abord été enregistrée par erreur en `Authentication Key`, ce
  qui ne change rien à la vérification des signatures, les deux types étant indépendants.
  L'ajout de la clé au bon type a suffi, GitHub revérifiant les commits déjà poussés sans
  réécriture d'historique.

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

### TP 2A · Construire et publier l'image

#### Le Dockerfile et ses exigences

| Exigence | Comment elle est remplie |
| --- | --- |
| Construction multi-stage | Une première étape `FROM python:3.12-slim AS build` installe les dépendances dans `/install` avec `pip install --prefix=/install`. L'image finale repart d'une base propre et ne récupère que ce répertoire, avec `COPY --from=build /install /usr/local`. Ni pip, ni les fichiers temporaires, ni rien de l'étape de construction ne subsiste dans l'image livrée. |
| Image de base légère | `python:3.12-slim` dans les deux étapes, au lieu de l'image `python:3.12` complète qui embarque une chaîne de compilation et de nombreux outils système inutiles à l'exécution. |
| Exécution sans privilèges | `RUN useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin vincitasks` puis `USER 10001`. L'utilisateur n'a ni répertoire personnel ni shell de connexion. |
| Serveur d'application | `CMD ["gunicorn", "-b", "0.0.0.0:8000", "wsgi:app"]`, et non le serveur de développement de Flask, qui n'est ni conçu ni supporté pour un usage en production. |
| Version injectée à la construction | `ARG APP_VERSION=0.0.0-dev` puis `ENV APP_VERSION=${APP_VERSION}`. La version n'est pas écrite en dur dans le code : elle est fournie par `--build-arg` en local et par le pipeline en CI, et l'application la renvoie sur `/health`. |
| Emplacement de la base hors du code | `ENV VINCITASKS_DB=/tmp/vincitasks.db`. Le chemin est une variable d'environnement, donc modifiable au déploiement sans reconstruire l'image, et la base n'est pas écrite dans l'arborescence applicative. |
| Sonde de santé | `HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3` appelant `/health`. L'image `slim` ne contient pas `curl` : la sonde passe donc par `urllib.request`, issu de la bibliothèque standard de Python déjà présente, plutôt que d'ajouter un paquet uniquement pour tester. |
| Ordre des couches pensé pour le cache | `requirements.txt` est copié seul et les dépendances installées avant que le code applicatif n'arrive dans l'image. Une modification de `app/` n'invalide donc pas la couche d'installation. Pour la même raison, `ARG APP_VERSION` est déclaré après les copies lourdes : changer de numéro de version ne force pas la reconstruction de tout ce qui précède. |

Le `.dockerignore` exclut `.git` et `.github`, `.venv`, `__pycache__/`, `*.pyc`,
`.pytest_cache` et `.ruff_cache`, ainsi que `tests`, `*.db`, `docs`, `RAPPORT.md`,
`rapport-tests*.xml`, `.gitlab-ci.yml`, `.pre-commit-config.yaml` et `.env`. Trois raisons à
cela. La taille d'abord : tout ce qui n'est pas exclu est envoyé au démon Docker comme
contexte de build, et l'historique git ou un environnement virtuel pèsent bien plus lourd que
le code lui-même. La sécurité ensuite : `.git` contient tout l'historique du dépôt, `*.db` une
base locale et `.env` d'éventuels secrets, autant de choses qui n'ont rien à faire dans une
image distribuable. La justesse du cache enfin : sans ces exclusions, un simple `git commit`
ou l'exécution des tests modifierait le contexte et invaliderait des couches sans aucune
raison fonctionnelle.

#### Résultats des tests en local

Image construite avec `docker build --build-arg APP_VERSION=0.0.1-local -t vincitasks:local .`
puis lancée avec `docker run -d --name vt -p 8000:8000 vincitasks:local`.

| Vérification | Résultat obtenu |
| --- | --- |
| `curl.exe http://localhost:8000/health` | `{"status":"ok","version":"0.0.1-local"}` |
| `docker exec vt id` | `uid=10001(vincitasks) gid=10001(vincitasks) groups=10001(vincitasks)` |
| `docker inspect --format "{{.State.Health.Status}}" vt` | `healthy` |

La valeur `0.0.1-local` renvoyée par `/health` confirme que `--build-arg` traverse bien toute
la chaîne jusqu'à la réponse de l'application, et la sortie de `id` confirme que le processus
ne tourne pas en root.

#### Comparaison des tailles d'image

La même image a été reconstruite à partir de `python:3.12` complète dans les deux étapes, au
moyen d'un Dockerfile temporaire placé hors du dépôt puis supprimé, afin de ne pas laisser un
fichier de comparaison dans l'historique.

| Image de base | Taille | Écart |
| --- | --- | --- |
| `python:3.12-slim` | 196 MB | référence |
| `python:3.12` | 1.62 GB | 1.43 GB de plus, soit environ 8 fois la taille |

L'écart ne vient pas de l'application, identique dans les deux cas, mais de la base : l'image
complète embarque une chaîne de compilation, des bibliothèques de développement et divers
outils système dont l'exécution de l'API n'a aucun besoin. Cela coûte deux fois. En temps
d'abord, à chaque téléchargement de l'image par un exécuteur de CI ou un nœud de production.
En risque ensuite, parce que chaque paquet présent dans l'image est un paquet susceptible de
se voir attribuer une vulnérabilité, qu'il faudra trier et corriger même si l'application ne
l'utilise jamais. Réduire la base est donc à la fois une optimisation et une mesure de
sécurité.

#### Le pipeline de publication

Le workflow `.github/workflows/cd.yml` est distinct de la CI, parce qu'il répond à une autre
question : la CI dit si le code est correct, le CD produit l'artefact livrable.

- **Déclencheurs.** `push` sur `main` et sur les tags `v*.*.*`. Les branches de travail ne
  publient donc rien : une image n'est produite que pour un état déjà relu et fusionné, ou
  pour une version explicitement étiquetée.
- **Permissions.** Le workflow déclare `permissions: {}` au niveau global, c'est-à-dire aucun
  droit par défaut, puis le seul job remonte strictement les deux dont il a besoin :
  `contents: read` pour récupérer le code et `packages: write` pour publier l'image. Cette
  façon de faire inverse la logique habituelle : plutôt que de retirer des droits accordés
  d'office, on part de zéro et on ajoute uniquement le nécessaire, ce qui rend toute dérive
  future visible en revue de code. L'authentification au registre utilise le `GITHUB_TOKEN`
  fourni automatiquement par GitHub Actions, dont la validité est limitée à la durée du run :
  aucun jeton personnel n'est créé, stocké ni exposé en clair.
- **Tags produits.** `docker/metadata-action` calcule `type=sha`, qui donne un tag
  `sha-<commit court>` pour tout push sur `main`, et `type=semver,pattern={{version}}`, qui
  donne le numéro de version nu lorsqu'un tag git `v1.0.0` est poussé. Le tag `latest` est
  ajouté automatiquement sur la version la plus récente. Chaque image publiée reste ainsi
  rattachable au commit exact qui l'a produite.
- **Cache.** `cache-from: type=gha` et `cache-to: type=gha,mode=max` stockent les couches
  intermédiaires dans le cache de GitHub Actions. Combiné à l'ordre des couches du
  Dockerfile, cela évite de réinstaller les dépendances à chaque construction tant que
  `requirements.txt` n'a pas changé. Le mode `max` conserve aussi les couches des étapes
  intermédiaires, ce qui est utile précisément parce que la construction est multi-stage.

#### Version 1.0.0 : tag et digest

Le tag git `v1.0.0` a déclenché une exécution du workflow CD, qui a publié l'image sur
`ghcr.io/hm-950/vincitasks`. Les trois tags `1.0.0`, `sha-e4f2dd1` et `latest` désignent la
même image, dont le digest est :

```
sha256:d97680c6f25c593497c59b114899058257be697b32eb084bd9b5c282d997945a
```

Un tag est une étiquette modifiable, un simple nom que l'on peut déplacer à tout moment vers
une autre image, si bien que `1.0.0` aujourd'hui et `1.0.0` dans six mois ne garantissent pas
le même contenu. Un digest est au contraire l'empreinte cryptographique du contenu lui-même :
il désigne des octets précis, ne peut pas être réattribué, et c'est donc lui qu'il faut
référencer quand on veut qu'un déploiement soit réellement reproductible.


### TP 2B · Déploiement continu en recette et en production

#### Les environnements et leurs règles

Deux environnements GitHub ont été créés : `recette` et `production`. Un job qui déclare
`environment:` hérite de leurs règles de protection avant même de démarrer.

| Environnement | Reviewers obligatoires | Prevent self-review | Contournement par les administrateurs | Branches et tags autorisés |
| --- | --- | --- | --- | --- |
| `recette` | aucun | sans objet | sans objet | `main` (branche), `v*` (tag) |
| `production` | `hm-950` | désactivé | désactivé | `main` (branche), `v*` (tag) |

- **Recette sans approbation.** La recette doit refléter `main` en continu : tout ce qui est
  fusionné y part automatiquement, ce qui permet de valider chaque changement dans un
  environnement réaliste sans attendre personne.
- **Production avec approbation.** Le job `deploy-production` reste bloqué tant qu'un
  reviewer désigné n'a pas validé. C'est la porte de décision humaine du processus : on ne
  met en production qu'après avoir constaté que la recette est saine.
- **Prevent self-review désactivé.** Je travaille seul et je suis donc à la fois celui qui
  déclenche le déploiement et le seul reviewer possible. Activer l'option bloquerait
  définitivement toute mise en production. En binôme, elle doit être activée : la personne
  qui a poussé le changement ne peut alors pas valider sa propre mise en production, ce qui
  impose réellement un second regard (principe des quatre yeux).
- **Contournement par les administrateurs désactivé.** GitHub coche par défaut l'option
  « Allow administrators to bypass configured protection rules ». En tant que propriétaire
  du dépôt, j'aurais donc pu déployer en production sans approbation. L'option a été
  décochée pour que l'approbation soit obligatoire pour tout le monde, administrateur compris.
- **Branches et tags restreints.** Seuls `main` et les tags `v*` peuvent viser ces
  environnements. Une branche de travail ne peut donc jamais déployer, même si quelqu'un
  modifie le workflow sur cette branche.

#### Fins de ligne : le fichier `.gitattributes`

Le fichier contient une seule règle : `*.sh text eol=lf`. Sous Windows, Git convertit
par défaut les fins de ligne en CRLF dans la copie de travail. Un script bash en CRLF échoue
sur le runner Linux, car le caractère `\r` est lu comme faisant partie des commandes. La
règle force les scripts en LF quel que soit le poste qui les modifie. Pour la même raison
de compatibilité Windows, les scripts sont appelés avec `bash scripts/deploy.sh ...` plutôt
qu'exécutés directement : Git sous Windows ne conserve pas le droit d'exécution.

#### Les scripts de déploiement

- **`scripts/deploy.sh <environnement> <image>`** supprime le conteneur précédent de
  l'environnement s'il existe, puis lance la nouvelle image sur le port 8000. Le conteneur
  porte le nom de l'environnement (`vincitasks-recette`, `vincitasks-production`), ce qui
  rend le redéploiement idempotent.
- **`scripts/smoke-test.sh <version attendue>`** interroge `/health` jusqu'à 20 fois, toutes
  les 2 secondes. Il réussit uniquement si l'application répond **et** renvoie exactement la
  version attendue. Il échoue avec « Version inattendue » si une autre version répond, et
  avec « L'application ne répond pas » au bout de 40 secondes sans réponse.

Vérifier la version, et pas seulement que l'application répond, est le point important : un
déploiement qui laisserait tourner l'ancienne version passerait un simple test de
disponibilité, alors qu'il échoue ici.

Les deux scripts ont été exercés en local contre l'image `vincitasks:local`, avant toute
publication, pour vérifier qu'ils réussissent et surtout qu'ils échouent quand il le faut.

| Commande | Attendu | Obtenu |
| --- | --- | --- |
| `bash scripts/deploy.sh local-test vincitasks:local` | conteneur lancé | `Déploiement de vincitasks:local sur local-test`, conteneur démarré |
| `bash scripts/smoke-test.sh 0.0.1-local` | succès | sortie `0`, après un premier essai infructueux (`curl: (52) Empty reply from server`) le temps que gunicorn démarre |
| `bash scripts/smoke-test.sh 9.9.9` | échec | sortie `1`, `Version inattendue : {"status":"ok","version":"0.0.1-local"}` |

Le deuxième cas valide la boucle de réessai : sans elle, le test aurait échoué sur le premier
appel alors que l'application était simplement en train de démarrer. Le troisième est le plus
utile des trois, parce qu'un test qui ne sait pas échouer ne prouve rien : il montre qu'un
déploiement servant la mauvaise version fait bien tomber le pipeline au lieu de passer
inaperçu.

#### Sorties du job `image` et déploiement par digest

Le job `image` expose deux sorties consommées par les jobs de déploiement via
`needs.image.outputs` :

| Sortie | Origine | Valeur lors du run #4 |
| --- | --- | --- |
| `version` | `steps.meta.outputs.version` | `sha-c71eeb2` |
| `image` | `ghcr.io/${GITHUB_REPOSITORY,,}@<digest>` construit à partir de `steps.build.outputs.digest` | `ghcr.io/hm-950/vincitasks@sha256:ab1420dfe8edbdf5aff5180969162319c2d3f8758958de20297bd8362f50ac4b` |

Lors d'un push sur `main`, la version calculée par `metadata-action` est le tag `sha-<commit>`,
qui est aussi la valeur injectée dans `APP_VERSION` au build. Le test de fumée vérifie donc
que le conteneur déployé répond bien `sha-c71eeb2`. Lors d'un push de tag `v1.1.0`, ce sera
`1.1.0`.

Le digest est transmis au script par une variable d'environnement (`env: DIGEST`) et non
par une interpolation `${{ }}` dans le corps de la commande : la valeur reste une donnée et
ne peut jamais être interprétée comme du code shell.

Les deux environnements déploient **la même référence par digest**. Un tag peut être déplacé
entre le passage en recette et le passage en production, un digest non : ce qui a été validé
en recette est donc, octet pour octet, ce qui part en production.

#### Permissions par job

Le workflow déclare `permissions: {}` par défaut, et chaque job ne remonte que ce dont il a
besoin.

| Job | Permissions | Justification |
| --- | --- | --- |
| `image` | `contents: read`, `packages: write` | lire le code, publier l'image sur GHCR |
| `deploy-recette` | `contents: read`, `packages: read` | `packages: read` pour tirer l'image ; `contents: read` pour qu'`actions/checkout` récupère `scripts/` |
| `deploy-production` | `contents: read`, `packages: read` | identique à la recette |

Le PDF ne mentionnait que `packages: read` pour les jobs de déploiement. `contents: read` a
été ajouté parce que ces jobs exécutent les scripts du dépôt et doivent donc le récupérer.
Aucun job de déploiement ne peut écrire dans le dépôt ni publier d'image : une étape
compromise pendant un déploiement ne pourrait pas modifier l'artefact qu'elle déploie.
Aucun secret n'est écrit en clair : l'authentification à GHCR utilise le `GITHUB_TOKEN`,
valable uniquement le temps du run.

#### Déroulé réel du processus complet (run CD #4)

La fusion de la PR #12 dans `main` a déclenché le run
[CD #4](https://github.com/hm-950/vincitasks/actions/runs/46657756606). Heures de Paris.

| Heure | Événement |
| --- | --- |
| 14:34:26 | Push sur `main` (fusion de la PR #12), démarrage du run |
| 14:34:28 à 14:34:51 | Job `image` : construction et publication (23 s, cache de build réutilisé à 44 %) |
| 14:34:57 à 14:35:08 | Job `deploy-recette` : déploiement par digest puis test de fumée réussi (11 s) |
| 14:35:08 | `deploy-production` en attente : « production waiting for review » |
| 14:38:23 | Approbation par `hm-950` : « Recette OK (test de fumée passé), mise en production validée. » |
| 14:38:24 à 14:38:37 | Job `deploy-production` : déploiement, test de fumée réussi, résumé publié (13 s) |

La partie automatique du pipeline, de la fusion à une recette validée, prend environ
40 secondes. L'essentiel de la durée totale (4 min 12 s) est le temps d'attente de la
décision humaine. C'est voulu : l'approbation est un point de contrôle, pas une étape
technique à optimiser.

Écran d'attente d'approbation :

![Production en attente d'approbation](docs/captures/etape7-attente-approbation.png)

Résumé publié par le job de production (image par digest, version, commit, auteur) :

![Résumé du déploiement en production](docs/captures/etape7-resume-deploiement.png)

#### Point d'attention relevé

Le run affiche un avertissement : les actions `actions/checkout@v4` et `docker/*` ciblent
Node.js 20, désormais déprécié sur les runners GitHub, et sont exécutées de force sous
Node.js 24. Le pipeline fonctionne, mais ces versions d'actions devront être mises à jour
vers des versions majeures compatibles avant le retrait définitif de Node.js 20.


### TP 2C · Release versionnée et retour arrière

#### Release automatique sur les tags

Un job `release` a été ajouté à `cd.yml`. Il ne s'exécute que sur les tags
(`if: startsWith(github.ref, 'refs/tags/v')`), après `deploy-production`, et ne dispose que de
`contents: write`. Il appelle `gh release create "$GITHUB_REF_NAME" --generate-notes
--verify-tag`, en s'authentifiant avec le `GITHUB_TOKEN` du run.

Deux détails comptent. L'ordre d'abord : la release est créée après la mise en production, pas
avant, donc une release publiée correspond toujours à du code réellement déployé et non à un
simple artefact de build. Le `checkout` ensuite, configuré avec `fetch-depth: 0` : sans
l'historique complet, `--generate-notes` ne peut pas comparer le tag au précédent et produire
la liste des changements.

Vérification : la release [v1.1.0](https://github.com/hm-950/vincitasks/releases/tag/v1.1.0) a
été publiée automatiquement le 1er décembre 2026 à 14:15:27 UTC, à l'issue du run CD déclenché
par le tag. Sur le run déclenché par un push sur `main`, le job `release` apparaît bien en
`skipped`.

#### Pourquoi 1.1.0 est un incrément mineur

Le versionnement sémantique répond à une seule question : qu'est-ce que ce changement impose à
celui qui consomme l'application. Un incrément majeur signale une rupture qui obligera
l'appelant à modifier son code, un incrément mineur un ajout rétrocompatible, un correctif une
correction sans changement de comportement attendu.

Entre `v1.0.0` et `v1.1.0`, le contenu réel est le suivant :

| Commit | Nature |
| --- | --- |
| `c71eeb2` | déploiement continu en recette et en production, scripts et jobs |
| `87043d0` | job de release automatique et workflow de retour arrière |
| `e966af8`, `1ffb784`, `d449220` | documentation et rapport |

Aucun de ces changements ne modifie le contrat de l'API : les mêmes requêtes produisent les
mêmes réponses, aucun champ n'a disparu, aucun format n'a changé. Un client écrit pour la
`1.0.0` fonctionne sans modification sur la `1.1.0`. L'incrément majeur est donc exclu.

Le choix entre mineur et correctif mérite d'être explicité, parce que ce qui est livré ici
n'est pas un correctif de bogue : ce sont de nouvelles capacités, livrées en plus de
l'existant. Le périmètre est celui de la chaîne de livraison plutôt que celui du code
applicatif, mais la règle reste la même, et `1.1.0` est le bon numéro.

Une précision honnête s'impose sur l'énoncé du TP, qui présente `1.1.0` comme la version
apportant le champ `priority`. Ce n'est pas le cas dans ce dépôt : ce champ a été ajouté au
jour 1 et était déjà présent dans la `1.0.0`, comme le montre `git show v1.0.0:app/routes.py`.
Le raisonnement sémantique reste identique, mais appliqué au contenu réel du tag plutôt qu'à
un contenu supposé. S'il avait fallu illustrer l'ajout du champ `priority`, c'est bien un
incrément mineur qu'il aurait appelé : un champ optionnel, doté d'une valeur par défaut
`normale`, qui n'oblige aucun client existant à changer quoi que ce soit.

#### Workflow de retour arrière

`.github/workflows/rollback.yml` déclare le workflow « Rollback production », déclenché
manuellement par `workflow_dispatch` avec une entrée obligatoire `version`. Il s'exécute dans
l'environnement `production`, donc soumis à la même approbation qu'un déploiement normal, et
ne dispose que de `contents: read` et `packages: read`.

Le job procède en quatre temps. Il vérifie d'abord que l'image existe réellement sur le
registre, avec `docker manifest inspect`, et s'arrête sur un message explicite sinon plutôt
que d'échouer plus loin sur une erreur obscure de `docker run`. Il déploie ensuite l'image
demandée avec le script de déploiement habituel. Il lance le test de fumée avec la version
demandée, ce qui vérifie que c'est bien l'ancienne version qui répond et non celle que l'on
cherchait à retirer. Il publie enfin un résumé contenant la version, l'image, le digest et
l'auteur du déclenchement.

Le garde-fou d'existence a été vérifié :

| Version demandée | Résultat |
| --- | --- |
| `1.0.0` | image trouvée, le retour arrière se poursuit |
| `9.9.9` | `L'image ghcr.io/hm-950/vincitasks:9.9.9 est introuvable sur le registre. Retour arrière interrompu.` puis sortie en échec |

Faire passer un retour arrière par l'environnement `production` est un choix délibéré. Il
serait tentant de dispenser d'approbation une procédure d'urgence, mais un retour arrière
reste une modification de ce qui tourne en production : il mérite la même trace et la même
validation humaine qu'une mise en production, d'autant qu'il est souvent déclenché dans
l'urgence, c'est-à-dire exactement quand les erreurs se produisent.

#### Exercice d'incident : retour de la 1.1.0 vers la 1.0.0

Scénario : le support déclare la `1.1.0` défectueuse, il faut restaurer la `1.0.0`.

| Heure (UTC) | Événement |
| --- | --- |
| 14:16:31 | Décision de revenir en arrière, déclenchement du workflow avec `version = 1.0.0` |
| 14:16:31 à 14:17:52 | Attente de l'approbation humaine de l'environnement `production` |
| 14:17:52 | Approbation accordée, démarrage du job |
| 14:17:54 à 14:17:58 | Vérification de l'image : `Image trouvée : ghcr.io/hm-950/vincitasks:1.0.0` |
| 14:17:58 à 14:18:02 | Déploiement de l'image `1.0.0` en production |
| 14:18:02 à 14:18:04 | Test de fumée réussi : l'application répond bien `1.0.0` |

**Temps de restauration mesuré : 93 secondes**, soit 1 minute et 33 secondes entre la décision
et la confirmation que l'ancienne version répond.

La décomposition est plus instructive que le total. L'exécution technique n'occupe que
12 secondes : 4 pour vérifier l'image, 4 pour la déployer, 2 pour le test de fumée. Les
81 secondes restantes, soit 87 % du délai, sont de l'attente humaine entre la demande
d'approbation et le clic. Autrement dit, le pipeline n'est pas le facteur limitant ; c'est la
disponibilité de la personne habilitée qui l'est.

**Deux pistes pour réduire ce temps.**

D'abord, agir sur les 87 % : la notification et l'astreinte. L'approbation n'est aujourd'hui
visible que par celui qui pense à ouvrir l'onglet Actions. Brancher une alerte vers le canal
d'astreinte, avec un lien direct vers l'écran d'approbation, et désigner plusieurs
approbateurs plutôt qu'un seul, supprimerait l'essentiel du délai sans rien retirer au
contrôle. La règle d'approbation est conservée, c'est le temps de la joindre qui disparaît.

Ensuite, agir sur la décision elle-même, qui n'est pas comptée ici mais qui domine le délai
réel en situation d'incident. Dans cet exercice, la version saine était connue d'avance. En
production, le temps perdu est celui qu'il faut pour savoir qu'il y a un problème et vers
quelle version revenir. Deux mesures le réduisent : une supervision qui détecte la dégradation
automatiquement au lieu d'attendre un signalement du support, et une valeur par défaut au
workflow pointant la dernière version connue saine, pour que l'opérateur n'ait pas à retrouver
un numéro sous pression.

#### Points d'attention relevés

- Le résumé du retour arrière affiche le digest du manifeste `linux/amd64` et non celui de
  l'index d'image multi-plateforme, parce que la commande de lecture retient la première
  empreinte rencontrée. Cela n'a aucun effet sur le déploiement, qui se fait par le tag
  demandé conformément à l'énoncé, mais le champ affiché mérite d'être lu comme tel.
- Contrairement aux déploiements du TP 2B, qui utilisent une référence par digest, le retour
  arrière déploie par tag, comme le demande l'énoncé. C'est acceptable parce que les tags de
  version sont figés par convention, mais déployer par digest serait plus strict : un tag
  `1.0.0` reste techniquement déplaçable.

## Jour 3 – Sécurité dans le pipeline (secrets, SAST, SCA)

### TP 3A · Chasse aux secrets et durcissement

Outils utilisés en local : gitleaks 8.30.1, bandit 1.9.4, pre-commit. En CI, l'action
`gitleaks/gitleaks-action` v2.3.9 embarque gitleaks 8.24.3.

#### Étape 1 · Inventaire des secrets

`gitleaks git -v` sur les 16 commits du dépôt, complété par le scan complet réalisé en CI :

| Fichier et ligne | Règle gitleaks | Vrai secret ou faux positif ? | Justification |
| --- | --- | --- | --- |
| `app/config.py:10` (commit `7f448d3`) | `generic-api-key` | Vrai secret | `STORAGE_SECRET_ACCESS_KEY` : chaîne aléatoire de 40 caractères (entropie 5,13), format d'une clé secrète de stockage objet. Détecté par les deux versions de gitleaks. |
| `app/config.py:9` (commit `7f448d3`) | `aws-access-token` | Vrai secret | `STORAGE_ACCESS_KEY_ID` au format d'un identifiant de clé AWS (`AKIA` + 16 caractères). Détecté uniquement par gitleaks 8.24.3 (CI) : la 8.30.1 n'accepte plus que l'alphabet base32 réel des clés AWS (`A-Z2-7`), or la valeur contient `0` et `1`. |
| `app/config.py:8` | aucune | Vrai secret non détecté (faux négatif) | `SECRET_KEY = "vinci-super-secret-key-2026"` signe les sessions Flask. Valeur lisible, d'entropie faible, sans format connu : aucune règle gitleaks ne la retient. |

`bandit -r app wsgi.py` lève deux alertes B105 (`hardcoded_password_string`, sévérité basse) :
`app/config.py:8` (`SECRET_KEY`) et `app/config.py:10` (`STORAGE_SECRET_ACCESS_KEY`). Il signale
aussi B104 (`wsgi.py:6`, écoute sur `0.0.0.0`), B608 (`app/routes.py:74`, requête SQL construite
par concaténation) et B506 (`app/routes.py:82`, `yaml.load` non sûr), qui relèvent de l'analyse
statique traitée dans la suite du jour 3.

**Les deux outils ne trouvent pas les mêmes choses**, parce qu'ils ne regardent ni la même
chose ni au même endroit :

- bandit analyse l'arbre syntaxique du code Python actuel et se fonde sur le **nom** de la
  variable (`secret`, `password`, `token`...). Il voit donc `SECRET_KEY`, mais pas
  `STORAGE_ACCESS_KEY_ID`, dont le nom ne contient aucun de ces mots.
- gitleaks analyse le **contenu** (expressions régulières de formats connus et entropie), sur
  tout type de fichier et sur **tout l'historique Git**. Il voit la clé au format AWS et la
  chaîne aléatoire, mais pas une phrase lisible comme `vinci-super-secret-key-2026`.

Les deux sont complémentaires : aucun ne couvre seul l'inventaire, et seul gitleaks voit un
secret déjà retiré du code mais resté dans un ancien commit.

#### Étape 2 · Procédure de remédiation (si les secrets étaient réels)

1. **Révoquer d'abord, nettoyer ensuite.** Dès la détection, révoquer ou faire tourner chaque
   secret chez son fournisseur : désactiver puis supprimer la clé d'accès au stockage, générer
   une nouvelle `SECRET_KEY`. Le dépôt étant public, il faut considérer le secret comme déjà
   copié : le retirer du code ne protège de rien tant qu'il reste valide. La PSSI (R1) impose
   la révocation sous 24 heures.
2. **Remettre le service en état** avec les nouveaux secrets, stockés dans le gestionnaire de
   secrets (secrets d'environnement GitHub ici), puis redéployer. Changer `SECRET_KEY`
   invalide les sessions en cours : c'est voulu.
3. **Prévenir** : le RSSI immédiatement (incident de sécurité), le responsable du compte de
   stockage, l'équipe (pour que personne ne réutilise l'ancienne valeur) et, si des données
   personnelles ont pu être lues, le DPO, qui juge de la notification à la CNIL sous 72 heures.
4. **Vérifier l'absence d'usage frauduleux** : journaux d'accès du fournisseur (CloudTrail ou
   équivalent) pour la clé révoquée depuis la date du commit `7f448d3`, adresses IP et
   opérations inhabituelles (lecture massive, création de ressources), facturation anormale.
   Pour `SECRET_KEY`, rechercher des sessions forgées dans les journaux applicatifs.
5. **Corriger la cause** : externaliser les secrets (étape 3), bloquer la récidive en CI et
   avant le commit (étape 4), consigner l'empreinte des secrets révoqués dans
   `.gitleaksignore`.

**Faut-il réécrire l'historique Git ?**

- Avantages : le secret disparaît du dépôt, les scanners ne le remontent plus, un futur clone
  ne le contient plus.
- Risques : réécriture de tous les SHA à partir du commit concerné, donc push forcé sur `main`
  (interdit par notre ruleset), clones et branches de tous les contributeurs à refaire,
  signatures de commits, tags et références de PR cassés, traçabilité d'audit dégradée.
- Ce que cela ne résout pas : le secret a déjà été exposé. Il peut exister dans des forks, des
  clones, des caches, des archives ou des logs. Seule la révocation neutralise le risque.

Décision : on ne réécrit pas l'historique. Le secret est révoqué, il n'a donc plus de valeur,
et son empreinte est documentée dans `.gitleaksignore` avec sa date de révocation. La
réécriture se justifierait seulement pour un secret impossible à révoquer (donnée personnelle,
clé privée sans rotation possible), en coordination avec le support GitHub pour purger les
caches.

#### Étape 3 · Externalisation des secrets

- `app/config.py` : `SECRET_KEY`, `STORAGE_ACCESS_KEY_ID` et `STORAGE_SECRET_ACCESS_KEY` sont
  lus par `os.environ.get("NOM", "")`. Plus aucune valeur sensible dans le code.
- Secret d'environnement `SECRET_KEY` créé dans **Settings › Environments › production**, avec
  une valeur aléatoire de 64 caractères générée localement et jamais affichée.
- `scripts/deploy.sh` lance le conteneur avec `-e SECRET_KEY` sans valeur : Docker reprend la
  variable de l'environnement du job, la valeur n'apparaît ni dans le script ni dans la ligne
  de commande. Les jobs `deploy-production` (`cd.yml`) et `rollback` (`rollback.yml`) la
  fournissent par `env: SECRET_KEY: ${{ secrets.SECRET_KEY }}`. En recette, le secret n'existe
  pas et la variable n'est simplement pas transmise.
- Tests : 9 tests verts, ruff vert. Déploiement en production réussi après la fusion de la
  PR #17, et le log du job affiche `SECRET_KEY: ***` : GitHub masque la valeur.

#### Étape 4 · gitleaks en CI et en pre-commit

`.github/workflows/security.yml` contient le job `Secrets (gitleaks)` (checkout avec
`fetch-depth: 0`, action épinglée par SHA, droits `contents: read` et `pull-requests: read`,
commentaires de PR désactivés pour ne pas avoir besoin d'écriture).

**Le job échoue-t-il alors que les secrets ont été retirés ?** Cela dépend de ce qu'il scanne.
Sur la PR #17, il est passé : sur un événement `pull_request`, l'action ne scanne que les
commits de la PR, et ceux-ci ne font que **supprimer** les secrets. Sur un scan complet
(`workflow_dispatch` sur `main`, run
[46868967469](https://github.com/hm-950/vincitasks/actions/runs/46868967469)), il échoue avec
2 fuites. La raison : gitleaks lit l'historique, pas seulement l'état actuel. Le commit
`7f448d3` contient toujours les valeurs, et n'importe qui peut les relire avec
`git show 7f448d3:app/config.py`. Retirer un secret du code ne le retire pas de Git.

![Scan complet de l'historique en échec](docs/captures/tp3a-gitleaks-ci-echec.png)

![Les deux secrets trouvés dans le commit 7f448d3](docs/captures/tp3a-gitleaks-ci-fuites.png)

`.gitleaksignore` liste les deux empreintes (`Fingerprint`) des secrets, avec la mention
« révoquée le 2026-12-02 ». Une empreinte ne doit y entrer qu'après révocation effective :
le fichier documente une dette soldée, il ne sert pas à faire taire l'outil.

Après fusion de `.gitleaksignore` (PR #29), le même scan complet sur `main` passe au vert (run
[46871415475](https://github.com/hm-950/vincitasks/actions/runs/46871415475)) : les deux
secrets révoqués sont reconnus, et tout nouveau secret ferait de nouveau échouer le job.

![Scan complet vert après .gitleaksignore](docs/captures/tp3a-gitleaks-ci-vert.png)

Le check `Secrets (gitleaks)` a ensuite été ajouté aux checks obligatoires du ruleset
`protection-main`, aux côtés de `Lint (ruff)` et des deux jobs de tests. Une PR qui introduit
un secret ne peut donc plus être fusionnée : la règle R1 de la PSSI n'est plus seulement
contrôlée, elle est imposée.

`.pre-commit-config.yaml` ajoute le hook `gitleaks` (v8.30.1) à ruff, installé par
`pre-commit install`. Tentative de commit d'un fichier contenant `ghp_` suivi de 36
caractères : hook `Detect hardcoded secrets` en échec, règle `github-pat`, commit refusé
(code de sortie 1).

![Commit refusé par le hook gitleaks](docs/captures/tp3a-precommit-refus.png)

Enfin, **Secret scanning** et **Push protection** sont activés sur le dépôt (Settings › Code
security). C'est une troisième barrière, côté GitHub : elle bloque un push contenant un jeton
reconnu même si le poste du développeur n'a pas le hook pre-commit.

![Secret Protection et Push protection activés](docs/captures/tp3a-secret-scanning.png)

#### Étape 5 · Durcissement des workflows

| Mesure | `ci.yml` | `cd.yml` | `rollback.yml` | `security.yml` |
| --- | --- | --- | --- | --- |
| `permissions: {}` au niveau du workflow | ajouté (était `contents: read`) | déjà en place | déjà en place | oui |
| Droits job par job | `contents: read` sur `lint` et `test` | `image` : `packages: write`, déploiements : `packages: read`, `release` : `contents: write` | `contents: read`, `packages: read` | `contents: read`, `pull-requests: read` |
| `persist-credentials: false` | 2 checkouts | 4 checkouts | 1 checkout | 1 checkout |
| Actions épinglées par SHA complet | checkout, setup-python, upload-artifact | checkout, setup-buildx, login, metadata, build-push | checkout, login | checkout, gitleaks-action |

Aucun job ne pousse sur le dépôt : même `release` crée la release par l'API avec `GH_TOKEN`,
sans passer par les identifiants Git du checkout, d'où `persist-credentials: false` partout.

Toutes les actions sont épinglées, pas seulement les deux demandées, sur le SHA du dernier tag
de la version majeure déjà utilisée (par exemple
`actions/checkout@11d5960a326750d5838078e36cf38b85af677262 # v4.4.0`). Un tag est déplaçable :
si le compte d'un éditeur d'action est compromis, `@v4` peut pointer demain sur du code
malveillant qui lirait nos secrets. Un SHA est immuable. Le commentaire garde la version
lisible et permet à Dependabot de proposer les mises à jour.

Aucune commande `run:` n'utilise `${{ github.event... }}`. Par cohérence, la seule
interpolation restante dans un `run:` (`${{ matrix.python-version }}` dans `ci.yml`) passe
désormais par une variable d'environnement, comme le digest et la version dans `cd.yml` et
`rollback.yml`.

#### Étape 6 · Dependabot

`.github/dependabot.yml` surveille `pip`, `github-actions` et `docker` à la racine, chaque
semaine, avec des préfixes Conventional Commits (`build(deps)`, `ci(deps)`). Dès la fusion,
Dependabot a ouvert les PR suivantes, laissées ouvertes à ce stade :

| PR | Écosystème | Mise à jour |
| --- | --- | --- |
| #18 | pip | werkzeug 3.0.3 → 3.1.9 |
| #19 | pip | pre-commit 4.0.1 → 4.7.0 |
| #20 | pip | pytest 8.3.3 → 9.2.0 (majeure) |
| #21 | pip | jinja2 3.1.4 → 3.1.6 |
| #22 | pip | flask 3.0.3 → 3.1.3 |
| #23 | github-actions | actions/checkout 4.4.0 → 7.0.1 (majeure) |
| #24 | github-actions | docker/metadata-action 5.10.0 → 6.2.0 (majeure) |
| #25 | github-actions | actions/upload-artifact 4.6.2 → 7.0.2 (majeure) |
| #26 | github-actions | docker/setup-buildx-action 3.12.0 → 4.4.1 (majeure) |
| #27 | github-actions | gitleaks/gitleaks-action 2.3.9 → 3.0.0 (majeure) |
| #28 | docker | image de base python 3.12-slim → 3.15-slim |

![PR ouvertes par Dependabot](docs/captures/tp3a-dependabot-pr.png)

Observations :

- Dependabot ouvre au plus 5 PR par écosystème par défaut : les autres mises à jour pip et
  actions (dont `setup-python`, `login-action`, `build-push-action`) attendront la fermeture
  des premières.
- Les PR d'actions mettent à jour le SHA épinglé **et** le commentaire de version :
  l'épinglage par SHA ne fige pas le dépôt, il rend chaque montée de version explicite et
  relue.
- Les montées majeures (pytest 9, checkout 7, gitleaks-action 3...) demandent une lecture des
  notes de version avant fusion. Elles régleraient aussi l'avertissement « Node.js 20 is
  deprecated » affiché par les actions v4.
- La PR #22 (Flask 3.1.3) est **rouge** : Flask 3.1 exige Werkzeug 3.1 ou plus, alors que
  `requirements.txt` épingle encore Werkzeug 3.0.3, et pip refuse de résoudre le conflit. Elle
  ne peut passer qu'avec la PR #18 (Werkzeug 3.1.9). C'est exactement le rôle de la CI sur les
  PR Dependabot : une mise à jour incohérente est arrêtée avant d'atteindre `main`.
- La PR #28 change la version mineure de Python de l'image (3.12 vers 3.15) : à valider avec
  la matrice de tests, qui couvre aujourd'hui 3.11 et 3.12 seulement.

Ces PR passent par le même circuit que les nôtres (CI, gitleaks, branche à jour), aucune n'est
fusionnée avant revue.

### TP 3B · Pipeline de sécurité

#### Étape 7 · security.yml complété

Déclencheurs : `push` sur `main`, `pull_request` vers `main`, `schedule` chaque lundi à 6 h UTC
(`cron: "0 6 * * 1"`) et `workflow_dispatch`. Le déclencheur hebdomadaire compte autant que les
autres : une CVE peut être publiée sur une dépendance alors que le code n'a pas bougé depuis des
semaines, et seul un scan planifié la fait remonter.

Les cinq jobs n'ont aucun `needs` : ils tournent en parallèle et un échec n'en masque aucun
autre.

| Job (nom du check) | Outil | Configuration | Bloquant ? | Règle PSSI |
| --- | --- | --- | --- | --- |
| `secrets` · Secrets (gitleaks) | gitleaks | historique complet (TP 3A) | Oui | R1 |
| `sast` · SAST (semgrep) | Semgrep, conteneur `semgrep/semgrep` épinglé par digest | `semgrep scan --config p/python --config p/owasp-top-ten --sarif --output semgrep.sarif`, puis `github/codeql-action/upload-sarif` v3 (`security-events: write`) | Non (rapport dans Code scanning) | R4 |
| `bandit` · SAST (bandit) | Bandit 1.9.4 | `bandit -r app wsgi.py --severity-level medium` | Oui | R4 |
| `sca` · SCA (pip-audit, trivy) | pip-audit 2.10.1 et Trivy | `pip-audit -r requirements.txt`, puis `trivy fs` avec `severity: HIGH,CRITICAL`, `ignore-unfixed: true`, `exit-code: "1"` | Oui | R3 |
| `image` · Image (trivy, SBOM) | Trivy | `docker build`, scan de l'image avec les mêmes seuils, SBOM `format: cyclonedx` archivé par `upload-artifact` 90 jours | Oui | R5, R6, R10 |

Choix de mise en œuvre :

- **Moindre privilège** : chaque job n'a que `contents: read`, sauf `sast` qui ajoute
  `security-events: write` pour publier le SARIF. Les outils sont figés en version (`pip install
  bandit==1.9.4`, `pip-audit==2.10.1`), les actions épinglées par SHA et l'image Semgrep par
  digest : un outil de sécurité qui change tout seul d'une exécution à l'autre ne produit pas de
  preuve reproductible.
- **Rapport complet malgré l'échec** : dans `sca`, Trivy s'exécute même si pip-audit a déjà
  échoué (`if: success() || failure()`), pour que les deux outils rendent leur rapport. Dans
  `image`, le SBOM est produit et archivé même quand le scan échoue : c'est précisément
  l'inventaire qui permet de suivre les composants vulnérables.
- **Conservation** : le SBOM `sbom-cyclonedx` est archivé avec `retention-days: 90` (expiration
  constatée au 2 mars 2027), ce qui répond à R6 et à la durée de R10.

![SBOM CycloneDX archivé par le run](docs/captures/tp3b-sbom-artefact.png)

Deux avertissements relevés à l'exécution : l'action `upload-sarif` signale que CodeQL Action v3
est dépréciée à partir de décembre 2026 (l'énoncé impose v3, la v4 sera à adopter rapidement, et
Dependabot la proposera) ; les actions en Node.js 20 sont forcées en Node.js 24 par les runners,
avertissement déjà connu.

#### Étape 8 · Contrôles obligatoires et résultat sur le code actuel

Le workflow a été lancé sur `main` (`workflow_dispatch`, run
[46909172726](https://github.com/hm-950/vincitasks/actions/runs/46909172726)). Comme attendu, il
**échoue** : `bandit`, `sca` et `image` sont rouges, `secrets` et `sast` sont verts (le second
parce qu'il n'est pas bloquant).

![Workflow de sécurité en échec sur main](docs/captures/tp3b-securite-echec.png)

**Problèmes détectés**

Bandit (bloquant à partir de Medium) :

| Outil | Règle | Fichier | Sévérité |
| --- | --- | --- | --- |
| Bandit | B104 `hardcoded_bind_all_interfaces` (CWE-605) | `wsgi.py:6` | Medium (confiance Medium) |
| Bandit | B608 `hardcoded_sql_expressions` (CWE-89) | `app/routes.py:74` | Medium (confiance Low) |
| Bandit | B506 `yaml_load` (CWE-20) | `app/routes.py:82` | Medium (confiance High) |

![Les trois alertes bandit](docs/captures/tp3b-bandit.png)

Semgrep (non bloquant, visible dans **Security › Code scanning**, 6 alertes ouvertes sur `main`) :

| Outil | Règle | Fichier | Sévérité |
| --- | --- | --- | --- |
| Semgrep | `python.lang.security.deserialization.avoid-pyyaml-load` | `app/routes.py:82` | Error |
| Semgrep | `python.flask.security.injection.tainted-sql-string` | `app/routes.py:74` | Error |
| Semgrep | `python.flask.security.audit.app-run-param-config.avoid_app_run_with_bad_host` | `wsgi.py:6` | Warning |
| Semgrep | `package_managers.dependabot.dependabot-missing-cooldown` (3 alertes) | `.github/dependabot.yml:4`, `:12`, `:20` | Warning |

![Onglet Security › Code scanning](docs/captures/tp3b-code-scanning.png)

pip-audit (bloquant sans seuil de sévérité) et Trivy, sur `requirements.txt`. pip-audit affiche
« 25 known vulnerabilities in 4 packages », mais ce sont 25 lignes pour **13 CVE distinctes** :
chaque avis apparaît deux fois, et `PYSEC-2026-3417` est un doublon de `PYSEC-2026-1860`
(même CVE). Les sévérités viennent de la base Trivy :

| Outil | CVE (identifiant pip-audit) | Composant | Sévérité | Corrigé en |
| --- | --- | --- | --- | --- |
| pip-audit | CVE-2026-27205 (PYSEC-2026-2151) | Flask 3.0.3 | Low | 3.1.3 |
| pip-audit | CVE-2024-56201 (PYSEC-2026-1472) | Jinja2 3.1.4 | Medium | 3.1.5 |
| pip-audit | CVE-2024-56326 (PYSEC-2026-1475) | Jinja2 3.1.4 | Medium | 3.1.5 |
| pip-audit | CVE-2025-27516 (PYSEC-2026-1471) | Jinja2 3.1.4 | Medium | 3.1.6 |
| pip-audit | CVE-2024-49766 (PYSEC-2026-2045) | Werkzeug 3.0.3 | Medium | 3.0.6 |
| pip-audit | CVE-2024-49767 (PYSEC-2026-1860, PYSEC-2026-3417) | Werkzeug 3.0.3 | Medium | 3.0.6 |
| pip-audit | CVE-2025-66221 (PYSEC-2026-2046) | Werkzeug 3.0.3 | Medium | 3.1.4 |
| pip-audit | CVE-2026-21860 (PYSEC-2026-2044) | Werkzeug 3.0.3 | Medium | 3.1.5 |
| pip-audit | CVE-2026-27199 (PYSEC-2026-2320) | Werkzeug 3.0.3 | Medium | 3.1.6 |
| pip-audit | CVE-2026-102598 (PYSEC-2026-4312) | Werkzeug 3.0.3 | Medium | 3.1.9 |
| pip-audit | CVE-2024-35195 (PYSEC-2026-1873) | requests 2.31.0 | Medium | 2.32.0 |
| pip-audit | CVE-2024-47081 (PYSEC-2026-1872) | requests 2.31.0 | Medium | 2.32.4 |
| pip-audit | CVE-2026-25645 (PYSEC-2026-2275) | requests 2.31.0 | Medium | 2.33.0 |

![Sortie de pip-audit dans le job sca](docs/captures/tp3b-pip-audit.png)

Trivy sur l'image construite :

| Outil | CVE | Composant | Sévérité | Corrigé en |
| --- | --- | --- | --- | --- |
| Trivy (image) | CVE-2026-124851 | `libzstd1` 1.5.7+dfsg-1 (Debian 13.8, image de base `python:3.12-slim`) | High | 1.5.7+dfsg-1+deb13u1 |

![Vulnérabilité HIGH dans l'image](docs/captures/tp3b-trivy-image.png)

**Lecture des résultats**

- **Le job `sca` est bloqué par pip-audit, pas par Trivy.** Trivy fs n'a rien retenu : les
  13 CVE sont Medium ou Low, sous son seuil `HIGH,CRITICAL`. pip-audit n'a pas de filtre de
  sévérité et échoue dès qu'une vulnérabilité corrigeable existe. Il est donc plus strict que R3,
  qui ne vise que High et Critical. C'est défendable (toutes ces failles ont un correctif), mais
  c'est un choix à assumer : si l'équipe veut appliquer R3 à la lettre, il faudra un filtre ou
  des exceptions documentées (R8).
- **L'image ne doit sa vulnérabilité High qu'à son image de base.** Ni le code ni les
  dépendances Python ne sont en cause : c'est `libzstd1`, paquet système de Debian. Une
  reconstruction sur une image de base à jour suffit, ce qui montre l'intérêt du scan d'image en
  plus du scan de dépendances (R5).
- **Semgrep et bandit trouvent les mêmes trois défauts de code**, mais Semgrep est plus
  affirmatif : bandit classe l'injection SQL en confiance basse, parce qu'il voit seulement une
  concaténation dans une requête ; Semgrep la classe en Error parce que son analyse de flux
  (taint) suit la donnée depuis `request.args.get("q")` jusqu'à `execute()`. C'est une vraie
  injection SQL. Le `yaml.load` avec `yaml.Loader` sur le corps de la requête permet
  d'instancier des objets Python arbitraires, donc potentiellement d'exécuter du code. Le
  B104 / `app.run(host="0.0.0.0", debug=True)` ne concerne que le lancement direct de `wsgi.py`
  en développement (la production passe par gunicorn), mais le mode debug exposé sur toutes les
  interfaces reste dangereux.
- Les trois alertes `dependabot-missing-cooldown` signalent qu'aucun délai n'est imposé avant de
  proposer une version tout juste publiée. Un délai de quelques jours protège d'une version
  piégée retirée rapidement par son éditeur.

Ces anomalies sont laissées en l'état à ce stade : le TP demande de constater que le pipeline
les détecte et les bloque, leur correction est l'objet de la suite.

**Checks rendus obligatoires.** Les checks `Secrets (gitleaks)`, `SAST (bandit)`,
`SCA (pip-audit, trivy)` et `Image (trivy, SBOM)` sont ajoutés aux status checks requis du
ruleset `protection-main`, aux côtés de `Lint (ruff)` et des deux jobs de tests. `SAST (semgrep)`
n'y figure pas, puisqu'il est non bloquant par conception.

Conséquence directe : tant que les anomalies ci-dessus ne sont pas corrigées, plus aucune PR ne
peut être fusionnée sur `main`, documentation comprise, puisque les jobs analysent l'état complet
du dépôt et non le seul diff. C'est pour cette raison que ce rapport a été fusionné juste avant
l'activation des nouveaux checks obligatoires, qui a été la dernière action de ce TP. Le verrou
sera levé par la correction des vulnérabilités, pas par une dérogation.

## Jour 4 – DAST, non-régression, performance du pipeline
