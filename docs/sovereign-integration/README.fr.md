# Ordres de travail SOVEREIGN TEST 1.2.0

Cette distribution compile des ordres de travail TEST non signés. Elle consigne la révision du dépôt Jobs utilisée pour la produire. La signature, la soumission et le règlement nécessitent des logiciels et des opérateurs autorisés séparément.

## Vérification et exécution

Obtenez l’empreinte SHA-256 du paquet auprès de la publication authentifiée ou de l’exécution de qualification correspondante. Dans un nouveau répertoire contenant le fichier ZIP, remplacez la valeur entre chevrons par cette empreinte indépendante.

```sh
printf '%s  %s\n' '<sha256-attendu>' AGIJobs-SOVEREIGN-Work-Orders-1.2.0.zip | sha256sum -c -
python3 -m zipfile -e AGIJobs-SOVEREIGN-Work-Orders-1.2.0.zip installed
cd installed
node --test packages/successor-core/test/sovereign-work-order.test.mjs
```

Utilisez Node 22.23.3 ou 24.22.3 pour ces tests du compilateur. Les guides des éditions antérieures figurent dans `docs/sovereign-work-orders/`. Le fichier `SOURCE.json` identifie la révision courante et l’empreinte SHA-256 du paquet 1.1.0. Les fichiers `SOURCE.v1.1.json` et `SOURCE.v1.json` conservent les attestations de provenance initiales. Le profil de source distingue les autorisations de publication et de règlement des résultats des tests du logiciel installé.

## Vérification du dépôt source

Utilisez un dépôt Git ordinaire à la révision publiée, avec l’historique de ses ancêtres. Obtenez l’empreinte SHA-256 du manifeste auprès de la même source authentifiée. Avant d’exécuter le vérificateur, vérifiez le manifeste ainsi que l’empreinte SHA-256 du vérificateur indiquée dans ce manifeste.

```sh
python3 -I scripts/release/sovereign-integration-source.py \
  --source '<révision-git-exacte>' --manifest-sha256 '<sha256-du-manifeste>' --mode installed
```

Le mode `installed` vérifie l’ensemble des fichiers, l’index Git et l’arbre du commit. Le mode `tracked` autorise les fichiers générés hors de l’arbre suivi et contrôle le contenu, le mode et l’index de tous les fichiers suivis. La qualification de Discovery consigne la source Alpha associée et conserve sa décision de publication indépendante.
