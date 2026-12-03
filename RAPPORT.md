# Rapport de TP – CI/CD M1

Nom : Hameem Mohammed Dépôt : https://github.com/hm-950/vincitasks

## Jour 1 – Contrôle des changements et premier pipeline

### TP 1A · Protéger main

J'ai créé un ruleset `protection-main` sur la branche par défaut, sans aucun acteur autorisé à le contourner. Je
suis propriétaire du dépôt mais j'y suis soumis comme tout le monde.

| Règle | Ce qu'elle évite |
| --- | --- |
| `deletion` | qu'une fausse manipulation supprime `main` et son historique |
| `non_fast_forward` | un `git push --force` qui réécrit des commits déjà publiés |
| `pull_request` | du code qui arrive sur `main` sans passer par une PR visible |
| `dismiss_stale_reviews_on_push` | une fusion basée sur une relecture d'une ancienne version |
| `required_review_thread_resolution` | une remarque de relecture en ligne laissée sans réponse |

J'ai dû assouplir deux réglages. Je travaille seul et GitHub interdit d'approuver sa propre PR, donc
`required_approving_review_count` est à 0 : sinon plus rien ne pourrait être fusionné. Pour la même raison,
`require_code_owner_review` est désactivé, puisque `CODEOWNERS` me désigne comme propriétaire de tout le dépôt. Le
fichier reste utile : il dit qui est responsable de quoi et désignera le relecteur automatiquement dès qu'on sera
deux. En équipe, je passerais le compteur d'approbations à 1 minimum.

Test du push direct sur `main` : GitHub le refuse côté serveur avec l'erreur `GH013`. Le commit existait en local,
il n'a jamais atteint le dépôt distant (remis en état avec `git reset --hard origin/main`).

![Push direct refusé](docs/captures/etape4-push-refuse.png)

Le champ `priority` a ensuite suivi le circuit complet : branche `feat/priorite-taches`, un commit pour le code et
un pour les tests, PR avec le modèle rempli ([#2](https://github.com/hm-950/vincitasks/pull/2)), relecture de
sofyane927 sous forme de commentaire général, ma réponse, puis fusion. Un commentaire général n'ouvre pas de fil de
discussion, donc la règle de résolution des conversations n'a rien bloqué ici. La relecture a reposé sur ma
discipline, pas sur une contrainte technique, et je préfère le dire clairement. CODEOWNERS et le modèle de PR sont
arrivés par la PR [#1](https://github.com/hm-950/vincitasks/pull/1).

### TP 1B · Premier pipeline CI

Premier `ci.yml` : un job `test` sur `ubuntu-latest`, déclenché sur `push` et `pull_request` vers `main`, avec
`contents: read`. Il fait checkout, Python 3.12, installation des dépendances, `ruff check .` puis `pytest
--junitxml=rapport-tests.xml`.

| Mesure | Valeur |
| --- | --- |
| Durée du job `test` | 9 s |
| `pip install` sans cache | 4 s |
| Délai entre le `git push` et la notification d'échec | 22 s |

Pour vérifier que le pipeline attrape une vraie régression, j'ai fait attendre `ko` au lieu de `ok` à
`test_health`. Le job a échoué :

```
FAILED tests/test_tasks.py::test_health - AssertionError: assert 'ok' == 'ko'
```

J'ai annulé avec `git revert` et le pipeline est repassé au vert avant la fusion.

Les 22 secondes comptent vraiment. À ce délai, j'ai encore le code en tête et je corrige tout de suite. Avec un
retour en vingt minutes, je serais passé à autre chose et chaque correction coûterait un changement de contexte. Un
pipeline rapide pousse aussi à faire de petits commits fréquents plutôt que de gros lots difficiles à relire, et il
réduit le temps pendant lequel un collègue peut construire par-dessus une branche cassée.

### TP 1C · Pipeline industrialisé

Ce que j'ai ajouté au workflow, et pourquoi :

- **Deux jobs liés par `needs`** : `Lint (ruff)` d'abord, puis les tests seulement s'il passe. Un problème de forme
  n'occupe pas inutilement la matrice.
- **Matrice 3.11 et 3.12 avec `fail-fast: false`** : on voit d'un coup si un échec touche une version ou les deux,
  au lieu d'annuler les autres au premier échec.
- **`permissions: contents: read`** : le jeton ne peut rien écrire, donc une action tierce compromise ne pourrait
  que lire un dépôt déjà public.
- **Rapport JUnit publié avec `if: always()`** : l'artefact existe surtout quand les tests échouent, c'est-à-dire
  quand on en a besoin.
- **`concurrency` avec `cancel-in-progress: true`** : un nouveau push annule le run en cours sur la même branche,
  on ne paie plus pour valider un commit déjà remplacé.
- **Badge CI dans le README** et **`workflow_dispatch`** pour relancer sans commit vide.

Mesures de l'étape `pip install` sur le job Python 3.12 :

| Passage | Cache | Durée |
| --- | --- | --- |
| TP 1B | aucun | 4 s |
| TP 1C, 1er run | activé mais vide | 4 s |
| TP 1C, 2e run | restauré | 2 s |

Le premier run ne gagne rien, c'est normal : il remplit le cache. Le gain de 2 s paraît faible parce que le projet
n'a que Flask, pytest et ruff ; sur un vrai projet, le même mécanisme fait gagner des minutes. La clé est
`requirements-dev.txt`, donc le cache se renouvelle dès qu'une dépendance change.

J'ai ensuite rendu `Lint (ruff)`, `Tests (Python 3.11)` et `Tests (Python 3.12)` obligatoires, avec l'option «
branche à jour ». Cette deuxième partie est importante : sans elle, deux PR vertes chacune de leur côté peuvent
casser `main` une fois fusionnées. La PR [#6](https://github.com/hm-950/vincitasks/pull/6), qui casse
volontairement `test_health`, montre le blocage. Je l'ai fermée sans la fusionner.

![Merge bloqué](docs/captures/etape12-merge-bloque.png)

### Bonus

**a. Hook pre-commit.** `.pre-commit-config.yaml` déclare le hook `ruff` (dépôt `astral-sh/ruff-pre-commit`,
révision `v0.7.4` épinglée). Après `pre-commit install`, un commit qui ne passe pas le lint est refusé avant même
d'exister. Le hook ne remplace pas la CI : il se désactive avec `--no-verify` et un nouveau contributeur peut ne
jamais l'installer. Le hook fait gagner du temps au développeur, la CI reste la vraie garantie. `pre-commit==4.0.1`
est dans `requirements-dev.txt` et pas dans `requirements.txt` : il n'arrive jamais dans l'image de production.

**b. Commits signés.** Clé SSH dédiée (`~/.ssh/id_ed25519_signing`) configurée au niveau du dépôt (`gpg.format
ssh`, `user.signingkey`, `commit.gpgsign true`), et règle `required_signatures` dans le ruleset. Les premiers commits
de la [PR #8](https://github.com/hm-950/vincitasks/pull/8) sont apparus `Unverified` (`unknown_key`) : la clé était
déclarée comme clé d'authentification et pas comme `Signing Key`. Une fois corrigé, GitHub les a revérifiés sans
réécrire l'historique. Sans signature, `user.name` et `user.email` sont du texte libre : n'importe qui peut écrire
un commit au nom d'un collègue. La signature prouve que l'auteur avait la clé, ce qui compte lors d'un audit.

**c. Équivalent GitLab CI.** J'ai écrit `.gitlab-ci.yml` pour comparer. Sa syntaxe est validée mais il n'a pas été
exécuté, faute de projet GitLab miroir.

| Besoin | GitHub Actions | GitLab CI |
| --- | --- | --- |
| Déclencheurs | `on: push`, `pull_request`, `workflow_dispatch` | `workflow: rules` sur `$CI_PIPELINE_SOURCE` et la branche par défaut |
| Matrice | `strategy.matrix` + `fail-fast: false` | `parallel.matrix` |
| Environnement | `runs-on` + `setup-python` | `image: python:$PYTHON_VERSION-slim` |
| Cache | `cache: pip` | bloc `cache` avec `key.files` et `PIP_CACHE_DIR` |
| Rapports | `upload-artifact` + `if: always()` | `artifacts.when: always` + `reports.junit` |
| Permissions du jeton | `permissions:` dans le fichier | réglage du projet, hors du fichier |

La traduction est presque mécanique, ce qui limite la dépendance à un fournisseur. Le point qui passe mal, ce sont
les permissions : côté GitLab, le périmètre du jeton se règle hors du fichier et échappe donc à la revue de code.

### Difficultés rencontrées

- Les commits signés restaient `Unverified` alors que `git log --show-signature` les validait en local : il
  manquait la clé en type `Signing Key` sur GitHub (voir bonus b).
- Sous Git Bash, `gh api /repos/...` échoue parce que le shell transforme le chemin. Il faut écrire `gh api
  repos/...`.

## Jour 2 – Build, versionnement et déploiement continu

### TP 2A · Construire et publier l'image

| Exigence | Ce que j'ai fait |
| --- | --- |
| Multi-stage | une étape `build` installe les dépendances dans `/install`, l'image finale ne récupère que ce dossier |
| Base légère | `python:3.12-slim` dans les deux étapes |
| Sans root | utilisateur `vincitasks` (uid 10001), sans shell ni répertoire personnel, `USER 10001` |
| Serveur | `gunicorn -b 0.0.0.0:8000 wsgi:app`, pas le serveur de développement Flask |
| Version | `ARG APP_VERSION` puis `ENV APP_VERSION`, renvoyée par `/health` |
| Base de données | `ENV VINCITASKS_DB=/tmp/vincitasks.db`, modifiable sans reconstruire |
| Healthcheck | `HEALTHCHECK` sur `/health` via `urllib.request`, car l'image slim n'a pas `curl` |
| Cache des couches | `requirements.txt` copié et installé avant le code ; `ARG APP_VERSION` déclaré après les couches lourdes |

Le `.dockerignore` exclut entre autres `.git`, `.github`, `.venv`, les caches, `tests`, `*.db`, `docs`,
`RAPPORT.md` et `.env`. Ça allège le contexte de build, ça évite d'embarquer l'historique ou un secret dans
l'image, et un simple commit n'invalide plus le cache.

Tests en local avec `docker build --build-arg APP_VERSION=0.0.1-local -t vincitasks:local .` :

| Vérification | Résultat |
| --- | --- |
| `curl.exe http://localhost:8000/health` | `{"status":"ok","version":"0.0.1-local"}` |
| `docker exec vt id` | `uid=10001(vincitasks) gid=10001(vincitasks)` |
| `docker inspect --format "{{.State.Health.Status}}" vt` | `healthy` |

Comparaison de taille (Dockerfile temporaire hors du dépôt, supprimé ensuite) :

| Base | Taille |
| --- | --- |
| `python:3.12-slim` | 196 MB |
| `python:3.12` | 1.62 GB, environ 8 fois plus |

L'application est identique dans les deux cas, toute la différence vient de la base (compilateurs, bibliothèques de
développement, outils système). On paie deux fois : en temps de téléchargement à chaque déploiement, et en
vulnérabilités, puisque chaque paquet inutile est un paquet qu'il faudra corriger un jour.

`cd.yml` est séparé de la CI : la CI dit si le code est bon, le CD produit l'artefact. Il se déclenche sur `push`
vers `main` et sur les tags `v*.*.*`, donc une branche de travail ne publie jamais rien. Il part de `permissions:
{}` et le job n'ajoute que `contents: read` et `packages: write`. L'authentification à GHCR utilise le
`GITHUB_TOKEN` du run, sans jeton personnel. `docker/metadata-action` produit `sha-<commit>` sur `main` et le
numéro de version sur un tag. Le cache `type=gha` en mode `max` garde aussi les couches de l'étape de build.

Le tag `v1.0.0` a publié `ghcr.io/hm-950/vincitasks` sous les tags `1.0.0`, `sha-e4f2dd1` et `latest`, tous avec le
digest `sha256:d97680c6f25c593497c59b114899058257be697b32eb084bd9b5c282d997945a`. Un tag peut être déplacé vers une
autre image, un digest non : c'est l'empreinte du contenu. Un déploiement reproductible référence le digest.

### TP 2B · Déploiement continu en recette et en production

| Environnement | Reviewer | Prevent self-review | Contournement admin | Branches et tags |
| --- | --- | --- | --- | --- |
| `recette` | aucun | sans objet | sans objet | `main`, `v*` |
| `production` | `hm-950` | désactivé | désactivé | `main`, `v*` |

La recette suit `main` sans attendre personne. La production attend une approbation humaine. J'ai désactivé «
prevent self-review » parce que je suis le seul reviewer possible ; en binôme il faudrait l'activer pour avoir un
vrai second regard. J'ai aussi décoché le contournement par les administrateurs, coché par défaut : sans ça,
j'aurais pu déployer en production sans approbation.

Côté fichiers, `.gitattributes` force les `*.sh` en LF : un script en CRLF casse sur le runner Linux à cause du
`\r`. Les scripts sont lancés avec `bash scripts/...` parce que Git sous Windows ne garde pas le droit d'exécution.

- `scripts/deploy.sh <env> <image>` remplace le conteneur `vincitasks-<env>` et lance la nouvelle image (port 8000).
- `scripts/smoke-test.sh <version>` interroge `/health` jusqu'à 20 fois toutes les 2 s et ne réussit que si la
  **bonne version** répond : une ancienne version restée en place passerait un simple test de disponibilité.

Je les ai testés en local avant de les brancher sur le pipeline :

| Commande | Résultat |
| --- | --- |
| `bash scripts/deploy.sh local-test vincitasks:local` | conteneur démarré |
| `bash scripts/smoke-test.sh 0.0.1-local` | succès après un premier essai à vide (gunicorn démarrait) |
| `bash scripts/smoke-test.sh 9.9.9` | échec, `Version inattendue : {"status":"ok","version":"0.0.1-local"}` |

Le dernier cas est le plus important : un test qui ne sait pas échouer ne prouve rien.

Le job `image` expose deux sorties : `version` (`sha-c71eeb2` au run #4) et `image`, une référence par digest
(`ghcr.io/hm-950/vincitasks@sha256:ab1420df…`). Les deux environnements déploient cette même référence, donc ce qui
a été validé en recette est exactement ce qui part en production. Le digest passe par une variable d'environnement
et pas par `${{ }}` dans le script : il reste une donnée et ne peut pas être exécuté comme du shell.

| Job | Permissions |
| --- | --- |
| `image` | `contents: read`, `packages: write` |
| `deploy-recette`, `deploy-production` | `contents: read` (récupérer `scripts/`), `packages: read` |

L'énoncé ne donnait que `packages: read` pour les déploiements ; j'ai ajouté `contents: read` parce que les jobs
ont besoin des scripts du dépôt. Aucun job de déploiement ne peut publier d'image.

Déroulé réel du [run CD #4](https://github.com/hm-950/vincitasks/actions/runs/46657756606), après la fusion de la
PR #12 (heure de Paris) :

| Heure | Événement |
| --- | --- |
| 14:34:26 | push sur `main`, démarrage |
| 14:34:28 à 14:34:51 | `image` : build et publication (23 s, cache réutilisé à 44 %) |
| 14:34:57 à 14:35:08 | `deploy-recette` : déploiement et test de fumée (11 s) |
| 14:35:08 | production en attente de revue |
| 14:38:23 | approbation par `hm-950` |
| 14:38:24 à 14:38:37 | `deploy-production` : déploiement, test de fumée, résumé (13 s) |

La partie automatique prend environ 40 s ; le reste des 4 min 12 s, c'est l'attente de la décision. C'est voulu.

![Production en attente d'approbation](docs/captures/etape7-attente-approbation.png)
![Résumé du déploiement en production](docs/captures/etape7-resume-deploiement.png)

Le run affichait un avertissement : `actions/checkout@v4` et les actions `docker/*` ciblent Node.js 20, déprécié,
et sont forcées en Node.js 24. Ça fonctionne, mais il faudra monter de version.

### TP 2C · Release versionnée et retour arrière

J'ai ajouté un job `release` à `cd.yml`, limité aux tags, lancé après `deploy-production`, avec seulement
`contents: write`. Il fait `gh release create "$GITHUB_REF_NAME" --generate-notes --verify-tag`. La release
n'existe donc que pour du code réellement déployé. Le checkout a besoin de `fetch-depth: 0`, sinon
`--generate-notes` ne peut pas comparer avec le tag précédent. La release
[v1.1.0](https://github.com/hm-950/vincitasks/releases/tag/v1.1.0) a été publiée automatiquement le 1er décembre
2026 ; sur un push simple sur `main`, le job est bien `skipped`.

**Pourquoi 1.1.0.** Entre `v1.0.0` et `v1.1.0` il y a le déploiement continu (`c71eeb2`), la release automatique et
le rollback (`87043d0`), et de la documentation. Le contrat de l'API ne change pas : un client de la 1.0.0 marche
sans modification, donc pas de majeure. Ce ne sont pas non plus des correctifs mais de nouvelles capacités, donc
une mineure. L'énoncé associe `priority` à la 1.1.0, mais ce champ était déjà dans ma 1.0.0 (`git show
v1.0.0:app/routes.py`) ; ce serait de toute façon une mineure (champ optionnel, défaut `normale`).

**Rollback.** `rollback.yml` se lance à la main avec une entrée `version`, tourne dans l'environnement `production`
(donc avec approbation) et n'a que `contents: read` et `packages: read`. Il vérifie que l'image existe (`docker
manifest inspect`), la déploie, lance le test de fumée avec la version demandée et publie un résumé.

| Version demandée | Résultat |
| --- | --- |
| `1.0.0` | image trouvée, le retour arrière continue |
| `9.9.9` | `L'image ghcr.io/hm-950/vincitasks:9.9.9 est introuvable sur le registre. Retour arrière interrompu.` |

J'ai gardé l'approbation sur le rollback exprès : il modifie la production, souvent dans l'urgence, donc exactement
au moment où on fait des erreurs.

**Exercice d'incident** (1.1.0 déclarée défectueuse, retour en 1.0.0, heures UTC) :

| Heure | Événement |
| --- | --- |
| 14:16:31 | déclenchement avec `version = 1.0.0` |
| 14:16:31 à 14:17:52 | attente de l'approbation |
| 14:17:54 à 14:17:58 | image trouvée |
| 14:17:58 à 14:18:02 | déploiement de la 1.0.0 |
| 14:18:02 à 14:18:04 | test de fumée réussi |

Temps de restauration : **93 secondes**. Le technique n'en prend que 12 ; les 81 autres (87 %) sont de l'attente
humaine. Pour réduire ce temps, je verrais deux pistes : notifier l'astreinte avec un lien direct vers
l'approbation et avoir plusieurs approbateurs, puis réduire le temps de décision avec une supervision qui détecte
la panne et une valeur par défaut qui pointe la dernière version saine.

Deux limites que j'ai notées : le résumé affiche le digest du manifeste `linux/amd64` et pas celui de l'index, et
le rollback déploie par tag (comme demandé) alors qu'un déploiement par digest serait plus strict.

## Jour 3 – Sécurité dans le pipeline (secrets, SAST, SCA)

### TP 3A · Chasse aux secrets et durcissement

Outils : gitleaks 8.30.1 et bandit 1.9.4 en local ; en CI, `gitleaks-action` v2.3.9 embarque gitleaks 8.24.3.

**Étape 1 · Inventaire.**

| Fichier et ligne | Règle gitleaks | Vrai secret ? | Justification |
| --- | --- | --- | --- |
| `app/config.py:10` (commit `7f448d3`) | `generic-api-key` | oui | clé secrète de stockage, 40 caractères aléatoires (entropie 5,13), vue par les deux versions |
| `app/config.py:9` (commit `7f448d3`) | `aws-access-token` | oui | identifiant au format AWS (`AKIA` + 16 caractères) ; seule la 8.24.3 le voit, la 8.30.1 n'accepte plus que l'alphabet base32 réel et la valeur contient `0` et `1` |
| `app/config.py:8` | aucune | oui, non détecté | `SECRET_KEY` signe les sessions Flask, mais c'est une phrase lisible sans format connu |

`bandit -r app wsgi.py` lève deux B105 : `config.py:8` (`SECRET_KEY`) et `config.py:10`. Les deux outils ne voient
pas la même chose parce qu'ils ne cherchent pas pareil. Bandit lit le code Python actuel et se fie au **nom** de la
variable : il voit `SECRET_KEY` mais pas `STORAGE_ACCESS_KEY_ID`. Gitleaks lit le **contenu** (formats connus,
entropie) dans tout l'historique : il voit la clé AWS, pas une phrase lisible. Il faut les deux, et seul gitleaks
trouve un secret déjà retiré du code mais resté dans un vieux commit.

**Étape 2 · Procédure si les secrets étaient réels.**

1. Révoquer tout de suite chez le fournisseur (clé de stockage) et générer une nouvelle `SECRET_KEY`. Le dépôt est
   public : il faut considérer le secret comme déjà copié. La PSSI (R1) donne 24 h.
2. Remettre le service en route avec les nouveaux secrets stockés dans le gestionnaire de secrets, puis redéployer.
   Les sessions en cours sont invalidées, c'est voulu.
3. Prévenir le RSSI, le responsable du compte de stockage, l'équipe, et le DPO si des données personnelles ont pu
   être lues (notification CNIL sous 72 h).
4. Vérifier les journaux du fournisseur depuis la date du commit : adresses IP, lectures massives, ressources
   créées, facture anormale. Pour `SECRET_KEY`, chercher des sessions forgées.
5. Corriger la cause : secrets externalisés, contrôle en CI et en pre-commit, empreintes documentées dans
   `.gitleaksignore`.

Je ne réécrirais pas l'historique. Ça retirerait le secret du dépôt, mais ça impose un push forcé sur `main`
(interdit par notre ruleset), ça casse les clones, les signatures, les tags et la traçabilité. Surtout, ça ne règle
rien : le secret est peut-être déjà dans un fork, un cache ou un clone. Seule la révocation le neutralise.

**Étape 3 · Externalisation.** Dans `app/config.py`, les trois valeurs sont lues avec `os.environ.get("NOM", "")`.
J'ai créé le secret d'environnement `SECRET_KEY` dans `production` (valeur aléatoire de 64 caractères, jamais
affichée). `deploy.sh` lance le conteneur avec `-e SECRET_KEY` sans valeur : Docker reprend la variable du job,
fournie par `env: SECRET_KEY: ${{ secrets.SECRET_KEY }}` dans `cd.yml` et `rollback.yml`. Les 9 tests passent, et
le log de production affiche `SECRET_KEY: ***`.

**Étape 4 · gitleaks en CI et en pre-commit.** Le job `Secrets (gitleaks)` de `security.yml` fait un checkout
complet (`fetch-depth: 0`). Sur la PR #17 il est passé, parce que sur une PR l'action ne scanne que les commits de
la PR, qui ne font que supprimer les secrets. Sur un scan complet de `main` ([run
46868967469](https://github.com/hm-950/vincitasks/actions/runs/46868967469)) il échoue avec 2 fuites : le commit
`7f448d3` contient toujours les valeurs. Retirer un secret du code ne le retire pas de Git.

![Scan complet de l'historique en échec](docs/captures/tp3a-gitleaks-ci-echec.png)
![Les deux secrets trouvés dans le commit 7f448d3](docs/captures/tp3a-gitleaks-ci-fuites.png)

`.gitleaksignore` liste les deux empreintes avec la mention « révoquée le 2026-12-02 ». Pour moi ce fichier ne doit
servir qu'une fois la révocation faite, pas à faire taire l'outil. Après sa fusion, le même scan est vert ([run
46871415475](https://github.com/hm-950/vincitasks/actions/runs/46871415475)), et j'ai ajouté `Secrets (gitleaks)`
aux checks obligatoires.

![Scan complet vert après .gitleaksignore](docs/captures/tp3a-gitleaks-ci-vert.png)

Le hook `gitleaks` (v8.30.1) s'ajoute à ruff dans `.pre-commit-config.yaml`. Un commit contenant `ghp_` suivi de 36
caractères est refusé (règle `github-pat`, code de sortie 1) :

![Commit refusé par le hook gitleaks](docs/captures/tp3a-precommit-refus.png)

Enfin, j'ai activé Secret Protection et Push protection : GitHub bloque un push contenant un jeton connu, même si
le poste n'a pas le hook.

![Secret Protection et Push protection activés](docs/captures/tp3a-secret-scanning.png)

**Étape 5 · Durcissement des workflows.**

| Mesure | `ci.yml` | `cd.yml` | `rollback.yml` | `security.yml` |
| --- | --- | --- | --- | --- |
| `permissions: {}` global | ajouté | déjà là | déjà là | oui |
| Droits par job | `contents: read` | `packages: write` (image), `packages: read` (déploiements), `contents: write` (release) | `contents: read`, `packages: read` | `contents: read` (+ `pull-requests: read` ou `security-events: write` selon le job) |
| `persist-credentials: false` | 2 checkouts | 4 | 1 | tous |

Aucun job ne pousse dans le dépôt (même `release` passe par l'API), donc `persist-credentials: false` partout. J'ai
épinglé toutes les actions par SHA complet, pas seulement `checkout` et `setup-python`, par exemple
`actions/checkout@11d5960a326750d5838078e36cf38b85af677262 # v4.4.0`. Un tag `@v4` peut être déplacé si le compte
de l'éditeur est piraté ; un SHA non. Aucun `run:` n'utilise `${{ github.event... }}`, et j'ai aussi sorti `${{
matrix.python-version }}` dans une variable d'environnement.

**Étape 6 · Dependabot.** `.github/dependabot.yml` couvre `pip`, `github-actions` et `docker`, chaque semaine.
Dependabot a ouvert 11 PR, que je n'ai pas fusionnées :

| PR | Écosystème | Mise à jour |
| --- | --- | --- |
| #18 à #22 | pip | werkzeug 3.1.9, pre-commit 4.7.0, pytest 9.2.0, jinja2 3.1.6, flask 3.1.3 |
| #23 à #27 | github-actions | checkout 7.0.1, metadata-action 6.2.0, upload-artifact 7.0.2, setup-buildx-action 4.4.1, gitleaks-action 3.0.0 |
| #28 | docker | python 3.12-slim vers 3.15-slim |

![PR ouvertes par Dependabot](docs/captures/tp3a-dependabot-pr.png)

Ce que j'en retiens : Dependabot s'arrête à 5 PR par écosystème. La PR #22 (Flask 3.1.3) est rouge parce que Flask
3.1 exige Werkzeug 3.1 alors que Werkzeug est encore en 3.0.3 ; elle doit passer avec la #18. La CI a donc arrêté
une mise à jour incohérente avant `main`. Les montées majeures (pytest 9, checkout 7…) demandent de lire les notes
de version, et la #28 change la version de Python alors que la matrice ne teste que 3.11 et 3.12.

### TP 3B · Pipeline de sécurité

**Étape 7 · security.yml complété.** Déclencheurs : `push` sur `main`, `pull_request`, un `schedule` le lundi à 6 h
(`cron: "0 6 * * 1"`) et `workflow_dispatch`. Le scan hebdomadaire sert à attraper une CVE publiée alors que le
code n'a pas bougé. Les jobs n'ont pas de `needs`, ils tournent en parallèle.

| Check | Outil et configuration | Bloquant | PSSI |
| --- | --- | --- | --- |
| Secrets (gitleaks) | historique complet | oui | R1 |
| SAST (semgrep) | conteneur `semgrep/semgrep` épinglé par digest, `p/python` + `p/owasp-top-ten`, SARIF envoyé par `upload-sarif` v3 (`security-events: write`) | non | R4 |
| SAST (bandit) | `bandit -r app wsgi.py --severity-level medium` | oui | R4 |
| SCA (pip-audit, trivy) | `pip-audit -r requirements.txt` puis `trivy fs`, `HIGH,CRITICAL`, `ignore-unfixed`, `exit-code: "1"` | oui | R3 |
| Image (trivy, SBOM) | `docker build`, scan de l'image (mêmes seuils), SBOM CycloneDX archivé 90 jours | oui | R5, R6, R10 |

Quelques choix : bandit et pip-audit sont figés en version (`1.9.4`, `2.10.1`), sinon le résultat change d'un run à
l'autre. Trivy tourne même si pip-audit a échoué, pour avoir les deux rapports. Le SBOM est produit même quand le
scan d'image échoue, puisque c'est justement lui qui sert à suivre les composants vulnérables. L'artefact
`sbom-cyclonedx` expire le 2 mars 2027.

![SBOM CycloneDX archivé par le run](docs/captures/tp3b-sbom-artefact.png)

À l'exécution, `upload-sarif` signale que CodeQL Action v3 est dépréciée à partir de décembre 2026 : l'énoncé
impose v3, mais il faudra passer en v4.

**Étape 8 · Résultat sur le code actuel.** Lancé sur `main` ([run
46909172726](https://github.com/hm-950/vincitasks/actions/runs/46909172726)), le workflow échoue comme prévu :
bandit, sca et image sont rouges.

![Workflow de sécurité en échec sur main](docs/captures/tp3b-securite-echec.png)

| Outil | Règle | Fichier | Sévérité |
| --- | --- | --- | --- |
| Bandit | B104 `hardcoded_bind_all_interfaces` | `wsgi.py:6` | Medium |
| Bandit | B608 `hardcoded_sql_expressions` | `app/routes.py:74` | Medium (confiance Low) |
| Bandit | B506 `yaml_load` | `app/routes.py:82` | Medium (confiance High) |
| Semgrep | `avoid-pyyaml-load` | `app/routes.py:82` | Error |
| Semgrep | `tainted-sql-string` | `app/routes.py:74` | Error |
| Semgrep | `avoid_app_run_with_bad_host` | `wsgi.py:6` | Warning |
| Semgrep | `dependabot-missing-cooldown` (3 alertes) | `.github/dependabot.yml:4, 12, 20` | Warning |

![Les trois alertes bandit](docs/captures/tp3b-bandit.png)
![Onglet Security › Code scanning](docs/captures/tp3b-code-scanning.png)

pip-audit annonce « 25 known vulnerabilities in 4 packages », mais ce sont des doublons : il y a **13 CVE
distinctes**. Sévérités prises dans la base Trivy :

| Composant | CVE | Sévérité | Corrigé en |
| --- | --- | --- | --- |
| Flask 3.0.3 | CVE-2026-27205 | Low | 3.1.3 |
| Jinja2 3.1.4 | CVE-2024-56201, CVE-2024-56326 | Medium | 3.1.5 |
| Jinja2 3.1.4 | CVE-2025-27516 | Medium | 3.1.6 |
| Werkzeug 3.0.3 | CVE-2024-49766, CVE-2024-49767 | Medium | 3.0.6 |
| Werkzeug 3.0.3 | CVE-2025-66221 | Medium | 3.1.4 |
| Werkzeug 3.0.3 | CVE-2026-21860 | Medium | 3.1.5 |
| Werkzeug 3.0.3 | CVE-2026-27199 | Medium | 3.1.6 |
| Werkzeug 3.0.3 | CVE-2026-102598 | Medium | 3.1.9 |
| requests 2.31.0 | CVE-2024-35195 | Medium | 2.32.0 |
| requests 2.31.0 | CVE-2024-47081 | Medium | 2.32.4 |
| requests 2.31.0 | CVE-2026-25645 | Medium | 2.33.0 |
| `libzstd1` (image Debian 13.8) | CVE-2026-124851 | **High** | 1.5.7+dfsg-1+deb13u1 |

![Sortie de pip-audit](docs/captures/tp3b-pip-audit.png)
![Vulnérabilité HIGH dans l'image](docs/captures/tp3b-trivy-image.png)

- Le job `sca` est bloqué par **pip-audit et pas par Trivy** : les 13 CVE sont Medium ou Low, sous le seuil de
  Trivy, alors que pip-audit n'a pas de seuil. Il est donc plus strict que R3, ce que je trouve défendable.
- La seule High de l'image vient de la **base Debian**, pas de notre code : d'où l'intérêt de scanner l'image.
- Semgrep est plus sûr de lui que bandit sur le SQL, car il suit `request.args.get("q")` jusqu'à `execute()` :
  c'est une vraie injection. `yaml.Loader` sur le corps de la requête permet d'instancier des objets arbitraires.

J'ai rendu `SAST (bandit)`, `SCA (pip-audit, trivy)` et `Image (trivy, SBOM)` obligatoires, en plus de `Secrets
(gitleaks)`, du lint et des tests (Semgrep reste non bloquant). Résultat : plus aucune PR ne passait, même de la
documentation, car les jobs analysent tout le dépôt. J'ai fusionné le rapport 3B juste avant d'activer ces checks.
Je n'ai pas voulu lever ce verrou par une dérogation : c'est la correction qui l'a levé (TP 3C).

### TP 3C · Remédiation, non-régression et conformité

`main` étant bloqué, j'ai corrigé le code et les dépendances en avance (PR [#34](https://github.com/hm-950/vincitasks/pull/34)).
Pour le TP 3C (PR [#35](https://github.com/hm-950/vincitasks/pull/35)), j'ai regroupé les tests dans
`tests/test_security.py` et je les ai rejoués sur l'ancien code (`eded05a`) puis sur le code corrigé.

**Étape 9 · Corriger le code.**

| Faille | Correction | Test de non-régression | Ancien code | Corrigé |
| --- | --- | --- | --- | --- |
| Injection SQL (`routes.py:74`) | requête paramétrée `LIKE ?` | `?q=' OR '1'='1` ne renvoie aucune tâche | échec : toutes les tâches | succès |
| `yaml.load` (`routes.py:82`) | `yaml.safe_load`, 400 si YAML invalide | `!!python/object/apply:os.system` refusé (400) | échec : 201 | succès |
| Mode debug (`wsgi.py:6`) | `debug=True` retiré | lecture de `wsgi.py` (AST) : pas de `debug=True` | échec | succès |
| Écoute `0.0.0.0` (`wsgi.py:6`) | `127.0.0.1`, la prod reste sur gunicorn | pas de `host="0.0.0.0"` | échec | succès |

J'ai ajouté deux tests témoins (recherche normale et import YAML valide) qui passent sur les deux versions. Ils
vérifient que la correction ne casse pas la fonctionnalité. Au total : 4 échecs et 2 succès sur l'ancien code,
6 succès sur le nouveau, et 15 tests dans la suite complète.

![Tests de sécurité : ancien code puis code corrigé](docs/captures/tp3c-tests-avant-apres.png)

Pour les deux tests sur `wsgi.py`, je lis le fichier avec le module `ast` au lieu de le lancer. Démarrer le serveur
de développement dans un test serait lent, et ça ouvrirait justement le port qu'on veut protéger.

**Étape 10 · Dépendances.** Je me suis servi de pip-audit et des PR Dependabot pour choisir les versions :

| Paquet | Avant | Après | CVE corrigées |
| --- | --- | --- | --- |
| Flask | 3.0.3 | 3.1.3 | 1 |
| Werkzeug | 3.0.3 | 3.1.9 | 6 |
| Jinja2 | 3.1.4 | 3.1.6 | 3 |
| requests | 2.31.0 | 2.34.2 | 3 |

Flask 3.1 exige Werkzeug 3.1 : les deux montent ensemble, ce qui règle le conflit vu sur la PR #22. Les tests
passent et `pip-audit -r requirements.txt` répond « No known vulnerabilities found ». Dependabot a ensuite fermé de
lui-même ses PR devenues inutiles (#18, #21, #22, #28). Pour l'image, `python:3.12-slim` n'avait pas encore été
reconstruite avec le correctif de `libzstd1`. J'ai donc ajouté `apt-get upgrade` dans l'étape finale du Dockerfile :
Trivy ne trouve plus de High ou Critical, l'image fait 201 MB (+5 MB) et tourne toujours en uid 10001. J'ai aussi
ajouté un `cooldown` de 7 jours à Dependabot, ce qui a fermé les 3 alertes Semgrep restantes. Code scanning est
passé à 0 alerte ouverte.

**Étape 11 · Exception documentée.** Après correction, aucune vulnérabilité High ou Critical ne reste sans
correctif. `.trivyignore` contient donc une exception **fictive**, sur un identifiant qui ne correspond à rien
(`CVE-0000-00000`), pour montrer le format : identifiant, composant, justification, mesure de suivi, validé par,
demandeur, date d'effet et expiration. La ligne active est `CVE-0000-00000 exp:2027-01-01`. Le suffixe `exp:` est
compris par Trivy : passé le 1er janvier 2027 (30 jours, règle R8), l'exception tombe toute seule et le job
redevient rouge. Je préfère ça à un simple commentaire : la date limite est appliquée par l'outil, pas par la
mémoire de quelqu'un.

**Étape 12 · Matrice de conformité PSSI.**

| Règle | Contrôle automatisé | Où dans le pipeline | Preuve produite | Limite ou risque résiduel |
| --- | --- | --- | --- | --- |
| R1 Secrets | gitleaks sur tout l'historique, hook pre-commit gitleaks, Secret scanning + Push protection | job `Secrets (gitleaks)` (obligatoire), poste du développeur, GitHub | runs gitleaks, `.gitleaksignore` daté | une phrase lisible comme l'ancienne `SECRET_KEY` passe ; le hook peut être absent ; la révocation sous 24 h reste manuelle |
| R2 Revue et approbation | PR obligatoire, conversations résolues, approbation de l'environnement `production` | ruleset `protection-main`, job `deploy-production` | historique des PR, approbations tracées dans Actions | **partiellement couverte** : je suis seul, donc 0 approbation de PR et « prevent self-review » désactivé. Proposition : 1 approbation minimum et self-review interdit dès qu'on est deux |
| R3 Vulnérabilités High/Critical | pip-audit, Trivy fs et Trivy image, scan quotidien | jobs `SCA` et `Image` (obligatoires), cron de 2 h | logs des jobs, Code scanning | un scan nocturne qui échoue ne retire pas la version déjà en production ; `ignore-unfixed` masque les failles sans correctif |
| R4 Analyse du code | bandit (bloquant dès Medium), Semgrep et CodeQL (rapport), règle maison `debug=True` | jobs `SAST (bandit)` obligatoire, `SAST (semgrep)`, `SAST (codeql)` (main et nuit, depuis le jour 4) | SARIF dans Code scanning | Semgrep et CodeQL ne bloquent pas : une alerte Medium vue seulement par eux passe. Proposition : rendre Semgrep bloquant sur ERROR |
| R5 Images | base `python:3.12-slim`, uid 10001, scan Trivy, signature cosign | Dockerfile, job `Image`, `cd.yml` | scan de l'image, signature vérifiée avant déploiement | le scan porte sur l'image construite en PR ; `cd.yml` reconstruit l'image à la fusion sans la rescanner. Proposition : scanner dans `cd.yml` avant le push |
| R6 SBOM | SBOM CycloneDX généré par Trivy | job `Image (trivy, SBOM)` | artefact `sbom-cyclonedx` | gardé 90 jours seulement et pas rattaché à la release. Proposition : joindre le SBOM à la release (`gh release upload`) ou en attestation cosign |
| R7 Moindre privilège, coffre | `permissions: {}` puis droits par job, `persist-credentials: false`, actions épinglées par SHA, secret d'environnement | tous les workflows, environnement `production` | fichiers de workflow relus en PR, `SECRET_KEY: ***` dans les logs | les secrets GitHub ne sont pas un vrai coffre (pas de rotation automatique ni d'audit fin). Proposition : Vault ou un gestionnaire cloud via OIDC |
| R8 Dérogations | `.trivyignore` avec `exp:` | job `Image` et `SCA` | fichier versionné, relu en PR | la validation du RSSI n'est qu'un commentaire ; `.gitleaksignore` et `# nosec` n'expirent pas. Proposition : faire approuver ces fichiers via CODEOWNERS par le RSSI |
| R9 Tests dynamiques | ZAP baseline avec `zap-rules.tsv` (jour 4), test des en-têtes, test IAST | `dast.yml` sur les PR applicatives et après chaque CD | artefact `rapport-zap`, runs DAST | **partielle** : scan passif sans authentification ; après le CD il ne bloque plus la production et le check n'est pas obligatoire. Proposition : job ZAP dans `cd.yml` entre recette et production, scan actif la nuit |
| R10 Conservation 90 jours | rétention par défaut des logs Actions, `retention-days: 90` sur le SBOM | paramètres du dépôt, `upload-artifact` | expiration affichée sur l'artefact (2 mars 2027) | un administrateur peut réduire la rétention ; rien n'est exporté hors de GitHub. Proposition : archiver logs et preuves dans un stockage externe |

Ce tableau m'a surtout montré que « contrôlé » ne veut pas dire « conforme ». R2 et R9 étaient les deux vrais trous :
le premier vient de mon travail en solo, le second est en partie comblé au jour 4.

**Bonus.**

- *Règle Semgrep maison.* `.semgrep/flask-debug.yml` interdit `debug=True` sous quatre formes (`app.run(debug=True)`,
  `app.debug = True`, `app.config["DEBUG"] = True`, `config.update(DEBUG=True)`). Ses cas de test sont dans
  `.semgrep/flask-debug.py` (`semgrep --test` : « All tests passed »). Sur l'ancien `wsgi.py` elle trouve 1 alerte,
  sur le dépôt corrigé 0. Le dossier `.semgrep/` est exclu des cibles du scan, sinon le fichier de test déclencherait
  sa propre règle.
- *CodeQL.* Le job `SAST (codeql)` (`init` et `analyze` v3, `queries: security-extended`) tourne en parallèle des
  autres, sans bloquer. Sur la PR #35, CodeQL a passé 50 règles en 2 min 09 s, Semgrep 565 règles en 1 min 43 s.
  Semgrep : 0 résultat. CodeQL : 1 résultat, `py/flask-debug` (High) sur `.semgrep/flask-debug.py:9`, c'est-à-dire
  le fichier de test de ma règle maison, que Semgrep exclut. Ça montre que CodeQL couvre `debug=True` sans règle
  supplémentaire, là où il m'a fallu en écrire une pour Semgrep. J'ai ensuite exclu `.semgrep/` de CodeQL
  (`paths-ignore`). Ma lecture : CodeQL compile une base de données du code et suit les flux de données entre
  fonctions, il est plus précis mais plus lent et limité aux langages supportés. Semgrep est plus rapide et
  beaucoup plus facile à étendre. La comparaison porte sur le code corrigé.
- *Signature cosign sans clé.* Le job `image` reçoit `id-token: write`. cosign échange le jeton OIDC du run contre un
  certificat éphémère et signe l'image **par digest**, sans aucune clé à stocker. Avant chaque déploiement,
  `cosign verify` vérifie que la signature vient bien de `cd.yml` de ce dépôt (identité du certificat et émetteur
  `token.actions.githubusercontent.com`). Une image poussée à la main sur GHCR serait refusée. Premier run après la
  fusion de la PR #35 ([CD 47066787281](https://github.com/hm-950/vincitasks/actions/runs/47066787281)) : image
  signée, signature vérifiée en recette puis en production. En local, `cosign verify` répond « no signatures
  found » (code 10) sur l'ancienne image `1.0.0`, jamais signée, et valide la nouvelle. Limite : le workflow de
  rollback ne vérifie pas la signature, puisque les anciennes versions ne sont pas signées.

![Signature vérifiée avant la mise en production](docs/captures/tp3c-cosign-verify.png)

## Jour 4 – DAST, non-régression, performance du pipeline

### TP 4 · DAST, IAST et performance du pipeline

**Étape 1 · DAST avec OWASP ZAP.** `dast.yml` (PR [#37](https://github.com/hm-950/vincitasks/pull/37)) se lance à
la fin d'un CD réussi déclenché par un push sur `main` (`workflow_run`) ou à la main. Il construit l'image, la démarre
sur le runner avec `scripts/deploy.sh`, crée une tâche, lance `zap-baseline.py -c zap-rules.tsv` et archive les
rapports HTML et JSON même en cas d'échec. Semgrep a bloqué ma première version : un checkout du `head_sha` du run
déclencheur, schéma classique des « pwn requests ». Le job prend `main`, déjà relu. Premier scan : 1 FAIL, 3 WARN.

![Premier scan ZAP : la règle 10021 bloque](docs/captures/tp4-dast-echec.png)
![Alertes du rapport HTML](docs/captures/tp4-zap-rapport.png)

| Règle ZAP | Décision | Justification |
| --- | --- | --- |
| 10021 `X-Content-Type-Options` absent | FAIL | sans `nosniff`, un navigateur peut lire une réponse JSON comme du script (R9) |
| 10038 CSP absente | FAIL (WARN au départ) | corrigée en une ligne ; en FAIL, toute régression bloque |
| 10055 directive CSP sans repli | FAIL | apparue au 2e scan (voir étape 6) |
| 90004 `Cross-Origin-Resource-Policy` | WARN | corrigée (`same-origin`), un futur front sur un autre domaine pourrait l'assouplir |
| 10063 `Permissions-Policy` | WARN | l'API ne sert que du JSON, sans fonction du navigateur : risque faible, gardé visible |
| 10049 contenu stockable en cache | IGNORE | informatif ; `Cache-Control: no-store` traite le vrai risque |

**Étape 2 · Corriger et protéger.** `@app.after_request` (`app/__init__.py`) pose `nosniff`, la CSP `default-src
'none'; frame-ancestors 'none'; form-action 'none'; base-uri 'none'`, `Cache-Control: no-store` et
`Cross-Origin-Resource-Policy: same-origin` sur toutes les réponses, 404 comprises (l'araignée de ZAP visite `/` et
`/robots.txt`). `tests/test_en_tetes.py` les vérifie sur six routes, dont une 400 et une 404 (PR
[#38](https://github.com/hm-950/vincitasks/pull/38)). Scan final : `FAIL-NEW: 0` et un WARN assumé (10063).

![Scan ZAP final, rapport archivé](docs/captures/tp4-dast-succes.png)

**Étape 3 · IAST pédagogique.** `test_iast.py` remplace `get_db` par une sonde qui intercepte chaque `execute()`,
le **puits** SQL, puis envoie un **marqueur** (`ZZTAINTZZ`) dans le titre, la recherche et l'import YAML. Si le
marqueur se retrouve dans le **texte** SQL et pas dans les paramètres liés, la donnée a suivi le **flux** jusqu'à la
requête sans paramétrage : le test échoue et cite la requête. Sur le premier commit (`7f448d3`), la recherche échoue
avec `LIKE '%ZZTAINTZZ%'` dans le SQL ; sur le code corrigé au jour 3, les trois cas passent. Il ne voit pas ce qui
ne passe pas par `execute()` : `yaml.load`, `debug=True`, l'écoute sur `0.0.0.0`, les en-têtes, les dépendances et
les secrets. Ni une route que les tests n'appellent pas, ni un marqueur encodé en chemin : il ne voit que le code joué.

![Test IAST : code de départ puis code corrigé](docs/captures/tp4-iast-avant-apres.png)

**Étape 4 · Performance du pipeline.** Médianes des jobs du 2 et du 3 décembre, relevées avec `gh api .../jobs` :

| Workflow | Durée avant | Optimisation | Durée après |
| --- | --- | --- | --- |
| CI | 34 s | `concurrency` (déjà là depuis le jour 1), `timeout-minutes` | 34 s |
| Sécurité (PR) | 61 s, dont CodeQL 52 s | CodeQL seulement sur `main`, la nuit (cron 2 h) et à la demande | 41 s |
| CD (hors approbation) | 60 s | cache `type=gha` déjà en place, `timeout-minutes` | 60 s |
| DAST | 74 s | cache buildx essayé (91 s), puis retiré (PR [#41](https://github.com/hm-950/vincitasks/pull/41)) | 75 s |

Le vrai gain vient de CodeQL : 20 s de moins par PR, le scan complet restant sur `main` et chaque nuit. Le cache
Docker a été une fausse bonne idée : 3 s gagnées sur le build, 20 s perdues avec `setup-buildx`, l'export du cache et
le chargement de l'image, donc retiré. Les `timeout-minutes` coupent un job bloqué après 5 à 15 min au lieu de 6 h.
J'ai écarté `paths-ignore` : une PR de doc attendrait des checks obligatoires jamais lancés.

**Étape 5 · Indicateurs DORA et SLO.** Sortie de `python scripts/dora.py --jours 7` :

```text
Fréquence de déploiement : 23, soit 3.29 par jour
Délai de mise en production : médiane 1.6 min
Taux d'échec des changements : 4 % (1 rollback(s))
Temps de restauration (rollback) : médiane 1.6 min
=== Performance de la CI (99 exécutions) ===
Durée médiane : 0.6 min, p95 : 0.9 min
Taux de succès : 97 %
SLO 95 % des CI < 10 min : respecté
```

![Sortie de dora.py](docs/captures/tp4-dora.png)

Ces chiffres sont flatteurs à cause des hypothèses. Un *déploiement* est un run CD réussi : une PR qui ne touche que
`RAPPORT.md` redéploie la même image et compte. Le *délai* part de la date du commit, l'heure de fusion avec un
squash : le temps passé en PR disparaît. Un *échec* est un CD rouge ou un rollback : mon seul rollback était
l'exercice du TP 2C, et l'échec DAST de l'étape 6 n'est pas compté. La *restauration* ignore le temps de détection.
Pour une vraie équipe : compter les digests différents mis en production, partir du premier commit de la PR, relier
les échecs aux incidents (alertes, DAST rouge, hotfix), regarder 30 à 90 jours, ajouter un SLO sur le CD.

**Étape 6 · Analyse de cause d'un échec.**

1. *Symptôme* : workflow DAST ([run 47093411724](https://github.com/hm-950/vincitasks/actions/runs/47093411724)),
   job `DAST (ZAP baseline)`, étape `Scan ZAP baseline`, après la PR #39 : `FAIL-NEW: CSP: Failure to Define
   Directive with No Fallback [10055] x 3`, code de sortie 1.
2. *Composant défaillant* : le code (valeur de la CSP dans `app/__init__.py`), révélé par la configuration du scan.
3. *Cinq pourquoi* : le scan échoue car la CSP n'a pas `base-uri` et la règle 10055 est en FAIL. `base-uri` manque
   car, en traitant le WARN du scan précédent, j'ai ajouté `form-action` sans lire la fin du message, qui citait
   « form-action, base-uri ». Les tests ne l'ont pas vu car `test_en_tetes.py` compare la CSP à la valeur que j'avais
   écrite : un test miroir valide la même erreur. Le DAST ne tournait qu'après le CD. **Cause principale** : j'avais
   pensé le DAST comme une vérification après coup, pas comme une porte avant la fusion.
4. *Correction et contrôles* (PR [#40](https://github.com/hm-950/vincitasks/pull/40)) : `base-uri 'none'`, un test
   par directive sans repli, indépendant de la valeur exacte, et le DAST aussi lancé sur les PR qui touchent `app/`,
   le `Dockerfile`, `requirements.txt`, les règles ou le workflow (vert sur les PR #40 et #41).

![Symptôme : la règle 10055 bloque le DAST](docs/captures/tp4-cause-symptome.png)
