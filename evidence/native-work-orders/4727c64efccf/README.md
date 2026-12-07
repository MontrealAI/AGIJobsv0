# SOVEREIGN TEST Work Orders 1.2.0

[Download the authenticated application](AGIJobs-SOVEREIGN-Work-Orders-1.2.0.zip) · [Download the Sigstore bundle](main-provenance.sigstore.jsonl) · [View the official build and native histories](official-build)

The 119,074-byte installable distribution was built from Jobs main at `4727c64efccf0461cbc04c6f28e501f80de69566`. The GitHub-hosted main workflow rebuilt the historical 1.0.0 and 1.1.0 distributions, reproduced 1.2.0 twice, installed all three on Node 22.23.3 and 24.22.3, exercised the installed compiler with four companion applications on frozen RC.12 TEST, and signed the 1.2.0 package digest. The workflow completed on 7 December 2026. [Official workflow](https://github.com/MontrealAI/AGIJobsv0/actions/runs/47764116775)

| Item | SHA-256 |
| --- | --- |
| Work Orders 1.2.0 | `010e984cd292827f85137204aefa3d20b7b78b988a34302edbc9531d4aecc3fd` |
| Sigstore provenance bundle | `e55fb9561ade7b920218591a28809bf0d6eca86770b637e179387ddea5624a95` |
| Official three-edition build artifact | `488820b7f4fed60ddc2b551e8cb35040c202a5b78ba894a62c9f1857b1159f13` |
| Official native TEST receipt archive | `46d1db4bd3a73c577b434b79567a5b26e2bf0962be8639405e1832ee87a20dba` |

With the ZIP and bundle in the same directory, verify the GitHub-hosted identity, immutable source and exact workflow using GitHub CLI.

```sh
gh attestation verify AGIJobs-SOVEREIGN-Work-Orders-1.2.0.zip \
  --bundle main-provenance.sigstore.jsonl \
  --repo MontrealAI/AGIJobsv0 \
  --signer-workflow MontrealAI/AGIJobsv0/.github/workflows/sovereign-integration-source.yml \
  --source-digest 4727c64efccf0461cbc04c6f28e501f80de69566 \
  --source-ref refs/heads/main --deny-self-hosted-runners
```

The resulting receipt includes the GitHub Actions OIDC issuer, the source and workflow digests, the `refs/heads/main` source ref, the GitHub-hosted runner, the package SHA-256 and the SLSA provenance statement. The independent readback also required refusal of an earlier source digest and of changed package bytes. [Verified GitHub CLI output](github-cli-verification.json)

The TEST work-order compiler prepares unsigned catalog orders. The upstream fixture recorded two 11-unit settlements and one 11-unit refund across three Manager histories. The Flywheel history recorded two 12,000-unit license purchases and two 3,200-unit successor settlements. An independent replay reconstructed all 22 public blocks and the expected final state with 260,544 TEST units conserved and zero job escrow. The instrument matched direct normalization on the fixture inputs. The original 1.0.0 and 1.1.0 packages, the reviewed PR source, each companion release profile and the associated signed histories retain their individual source identities. [Independent checkpoint replay](official-build/independent-native-history.json)

## Français

[Télécharger la distribution authentifiée](AGIJobs-SOVEREIGN-Work-Orders-1.2.0.zip) · [Télécharger l’attestation Sigstore](main-provenance.sigstore.jsonl) · [Historique certifié et résultats officiels](official-build)

La distribution de 119 074 octets provient de la révision Jobs `4727c64efccf0461cbc04c6f28e501f80de69566` sur `main`. Le processus officiel hébergé par GitHub a reconstruit les trois éditions, installé chacune sous Node 22.23.3 et 24.22.3, exécuté les parcours natifs avec les quatre applications partenaires sur RC.12 TEST, puis signé l’empreinte de la version 1.2.0. La commande ci-dessus vérifie le fichier local, l’identité du processus, la provenance de la révision et l’hébergement GitHub. Les essais de contrôle ont refusé les octets modifiés et la révision antérieure.

Le compilateur prépare des commandes de catalogue non signées. Sur le réseau TEST sans valeur, Manager a réglé deux tâches de 11 unités et effectué un remboursement de 11 unités. Deux acquisitions de licences de 12 000 unités ont financé deux règlements de 3 200 unités. La relecture indépendante des 22 blocs a conservé 260 544 unités TEST avec un séquestre final nul. L’instrument a donné les mêmes résultats que la normalisation directe dans ce scénario.
