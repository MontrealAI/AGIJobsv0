# Mandats SOVEREIGN TEST 1.1.0

Ce logiciel transforme un mandat de preuve scellé provenant d’AGI Alpha en mandat non signé de rapprochement du catalogue pour SOVEREIGN TEST. Le commanditaire fixe séparément le montant en unités TEST, les rôles autorisés et l’échéance certifiée dans AGIJobManager.

Comparez l’empreinte SHA-256 de l’archive téléchargée à celle du reçu de production. Extrayez l’archive dans un nouveau répertoire, puis exécutez les commandes suivantes dans ce répertoire avec Node 22.23.3 ou 24.22.3. Le compilateur distribué utilise les modules intégrés de Node.

```sh
node --test packages/successor-core/test/sovereign-work-order.test.mjs
node integrations/alpha-agent/sovereign-work-order.mjs alpha-order.json EVIDENCE-JOB-ID > work-order.json
```

Fournissez l’export Alpha vérifié dans `alpha-order.json` et l’identifiant exact du mandat de preuve. En cas de réussite, la commande écrit l’empreinte du mandat parent ainsi que les empreintes de son transfert et de sa source. Vérifiez le code de sortie avant d’utiliser le résultat. Le budget initial conserve sa devise.

Le fichier `SOURCE.json` indique la source combinée, les deux révisions intégrées et l’empreinte du logiciel antérieur. Le fichier `SOURCE.v1.json` décrit la construction de la version 1.0.0. Ce logiciel ne signe aucune transaction et ne détient aucune autorité financière.
