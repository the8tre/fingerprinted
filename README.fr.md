# <img src="assets/title.png" alt="Fingerprinted">

[![Validate](https://github.com/the8tre/fingerprinted/actions/workflows/validate.yml/badge.svg)](https://github.com/the8tre/fingerprinted/actions/workflows/validate.yml)
[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz/docs/faq/custom_repositories)
[![License](https://img.shields.io/github/license/the8tre/fingerprinted.svg)](LICENSE)
[![GitHub Release](https://img.shields.io/github/release/the8tre/fingerprinted.svg)](https://github.com/the8tre/fingerprinted/releases)

**Contrôle d'accès par empreinte digitale pour Home Assistant.** Connectez un lecteur ESPHome, enregistrez les membres de votre foyer et créez des automatisations qui savent *qui* a scanné — pas seulement *que quelqu'un* l'a fait.

---

## Ce que vous pouvez faire

- **Lier aux [personnes](https://www.home-assistant.io/integrations/person/) HA** — fini de se souvenir quel emplacement correspond à quel doigt pour quelle personne. Les utilisateurs sont nommés, liés à vos personnes existantes et suivent les renommages automatiquement dans toutes les automatisations, entités et notifications.
- **Savoir qui a ouvert le portail** — chaque scan porte le nom de l'utilisateur, vos journaux d'automatisation et notifications sont lisibles par un humain.
- **Scénarios par utilisateur** — déverrouillez la porte d'entrée pour Alice, activez sa scène d'accueil et enregistrez l'entrée, depuis un seul déclencheur.
- **Doigt panique** — assignez un doigt par utilisateur à une alerte silencieuse : déverrouillez normalement mais envoyez une notification en même temps.
- **Accès limité dans le temps** — donnez l'accès au nettoyeur uniquement le mardi matin ; le déclencheur se déclenche mais une condition de temps bloque le déverrouillage.
- **Accès locataire temporaire** — enregistrez un invité, créez une automatisation qui ne déverrouille qu'entre les dates d'arrivée et de départ, supprimez son empreinte au départ.

---

## Prérequis

- Home Assistant 2026.10 ou ultérieur
- Un lecteur d'empreintes ESPHome ajouté à l'**intégration ESPHome** (voir lecteurs compatibles ci-dessous)
- YAML ESP qui envoie des `homeassistant.event` et expose des actions API. Utilisez [`esphome/fingerprinted.yaml`](esphome/fingerprinted.yaml) comme package pour obtenir les noms par défaut, ou mappez vos propres noms lors de la configuration.

---

## Lecteurs compatibles

| Lecteur | Composant ESPHome | Capacité |
| --- | --- | --- |
| R503 / R503-RGB | [`fingerprint_grow`](https://esphome.io/components/fingerprint_grow/) | 200 |
| R503S | [`fingerprint_grow`](https://esphome.io/components/fingerprint_grow/) | 150 |
| R307 | [`fingerprint_grow`](https://esphome.io/components/fingerprint_grow/) | 1000 |
| ZFM-20 | [`fingerprint_grow`](https://esphome.io/components/fingerprint_grow/) | 162 |
| FPC2532 | [`fingerprint_FPC2532`](https://github.com/luigi-pi/fingerprint_fpc2532) | 30 |

Tout lecteur exposant les mêmes actions et événements ESPHome est également compatible — l'intégration permet de mapper des noms personnalisés lors de la configuration.

---

## Installation

### HACS (recommandé)

1. Ajoutez ce dépôt à HACS :

   [![Ouvrir dans HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=the8tre&repository=fingerprinted&category=integration)

   ou manuellement : **HACS → ⋮ → Dépôts personnalisés** → URL `https://github.com/the8tre/fingerprinted`, catégorie **Intégration**.

2. Installez **Fingerprinted** et redémarrez Home Assistant.

### Manuel

Copiez `custom_components/fingerprinted` dans votre répertoire `config/custom_components/` et redémarrez Home Assistant.

---

## Configuration

[![Ajouter l'intégration](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=fingerprinted)

ou **Paramètres → Appareils et services → Ajouter une intégration → Fingerprinted**.

| | |
|---|---|
| **1. Choisissez l'appareil ESPHome et nommez le lecteur.** Les appareils ESPHome sont listés, le meilleur match en premier. | <img src="assets/setup_1.png" width="800"> |
| **2. Mappez les actions.** Chaque action du lecteur (enregistrement, suppression, contrôle LED, …) est associée à l'une des actions API de l'appareil ESPHome. Les noms sont préremplis selon les conventions courantes. | <img src="assets/setup_2.png" width="800"> |
| **3. Mappez les événements.** Cochez **Capturer les événements** et touchez le capteur pour sélectionner les événements envoyés par l'appareil ESPHome. | <img src="assets/setup_3.png" width="800"> |
| **4. Nommez et assignez** l'appareil lecteur à une zone (optionnel). | <img src="assets/setup_4.png" width="800"> |

Pour modifier le mappage ultérieurement : ouvrez l'intégration et choisissez **Configurer**.

---

## Utilisateurs et empreintes

Sur la page de l'intégration, utilisez **Ajouter un utilisateur** pour ajouter une personne (`person.*`) ou un nom simple. Ouvrez ensuite l'utilisateur et choisissez **Gérer les empreintes** pour :

- **Enregistrer une empreinte** — la boîte de dialogue attend pendant que vous posez le doigt sur le lecteur.
- **Assigner un emplacement existant** — liez une empreinte enregistrée hors de HA.
- **Supprimer une empreinte** — la supprime également du lecteur.
- **Renommer** l'utilisateur (noms simples uniquement ; les utilisateurs liés à une personne suivent la personne).

La suppression d'un utilisateur supprime toutes ses empreintes du lecteur. Si un emplacement inconnu correspond, un problème de réparation vous invite à l'assigner.

![Page de l'intégration](assets/configuration.png)

---

## Carte Lovelace

Fingerprinted inclut une carte de tableau de bord intégrée pour gérer les utilisateurs et les empreintes directement depuis votre tableau de bord — sans avoir à ouvrir les paramètres de l'intégration.

![Carte Lovelace](assets/card.png)

Depuis la carte, vous pouvez ajouter des utilisateurs, enregistrer ou supprimer des empreintes, et voir en un coup d'œil les empreintes enregistrées de chaque utilisateur.

Ajoutez-la à votre tableau de bord en YAML :

```yaml
type: custom:fingerprinted-card
```

> La carte est enregistrée automatiquement au chargement de l'intégration — aucune configuration manuelle de ressource n'est nécessaire.

---

## Entités

### Appareil lecteur

| Entité | Description |
| --- | --- |
| `event.<lecteur>_scan` | `matched` / `unmatched`. Attributs : `user_name`, `person_entity_id`, `user_id`, `finger`, `finger_id`, `confidence` |
| `event.<lecteur>_enrollment` | `scan` / `done` / `failed`, mêmes attributs plus `scan_num` |
| `sensor.<lecteur>_last_user` | Dernier utilisateur reconnu |
| `sensor.<lecteur>_last_finger` | Dernier doigt reconnu |
| `sensor.<lecteur>_enrolled_fingerprints` | Nombre d'empreintes mappées |

### Appareils utilisateur

Chaque utilisateur est un appareil lié au lecteur. L'ajout, le renommage ou la suppression d'un utilisateur met à jour son appareil immédiatement.

| Entité | Description |
| --- | --- |
| `event.<utilisateur>_fingerprint` | Événements de cet utilisateur uniquement : `matched`, `enrolled`, `enrollment_failed`. Attributs : `finger`, `finger_id`, `confidence` |
| `sensor.<utilisateur>_enrolled_fingerprints` | Nombre d'empreintes enregistrées. Attributs : doigt → emplacement (ex. `right_index: 3`) |
| `sensor.<utilisateur>_fingerprints` | Liste lisible, ex. `Pouce gauche, Index droit` |
| `sensor.<utilisateur>_last_scan` | Dernière correspondance du doigt de l'utilisateur (conservé après redémarrage) |

Chaque empreinte enregistrée est un appareil enfant de son utilisateur (« Index droit », …), ajouté à l'enregistrement et supprimé avec l'empreinte :

| Entité | Description |
| --- | --- |
| Emplacement (diagnostic) | Numéro d'emplacement (`finger_id`) sur le lecteur |
| Dernière correspondance | Quand cette empreinte a correspondu pour la dernière fois, avec sa `confidence` |

---

## Actions

`reader` désigne l'appareil lecteur. Il peut être omis si un seul lecteur est configuré.

| Action | Champs |
| --- | --- |
| `fingerprinted.enroll` | `user` (nom, `person.*` ou id utilisateur), `finger`, `num_scans`, `timeout`, `replace`. Renvoie `{finger_id}`. Une empreinte déjà enregistrée est refusée sauf si `replace: true`. |
| `fingerprinted.cancel_enroll` | — |
| `fingerprinted.delete` | `user` + `finger`, ou `finger_id` |
| `fingerprinted.delete_all` | `confirm: true` |
| `fingerprinted.led_control` | `state`, `color`, `speed`, `count` — R503-RGB et similaires uniquement (voir ci-dessous) |

### Paramètres du contrôle LED

Seuls les lecteurs équipés d'une LED aura (R503-RGB et autres lecteurs `fingerprint_grow` avec support RGB) exposent l'action `led_control`. Associez-la au service `rgb` ou `aura_led_control` lors de la configuration ; laissez-la non mappée pour les lecteurs sans LED (R307, FPC2532, …).

| Paramètre | Valeurs | Défaut | Description |
| --- | --- | --- | --- |
| `state` | `breathing`, `flashing`, `always_on`, `always_off`, `gradual_on`, `gradual_off` | `flashing` | Effet LED |
| `color` | `red`, `blue`, `purple`, `green`, `yellow`, `cyan`, `white` | `blue` | Couleur |
| `speed` | 0–255 | 100 | Vitesse de l'effet |
| `count` | 0–255 | 0 | Répétitions ; `0` = infini |

---

## Déclencheurs d'automatisation

Utilisez les déclencheurs Fingerprinted (**éditeur d'automatisation → Ajouter un déclencheur → Fingerprinted**) plutôt que les événements ESPHome bruts — ils filtrent par utilisateur, doigt et lecteur, et transmettent des données enrichies directement sur `trigger.*`.

| Déclencheur | Se déclenche quand | Options (toutes optionnelles) |
| --- | --- | --- |
| `fingerprinted.matched` | L'empreinte d'un utilisateur enregistré est reconnue | `users`, `fingerprints`, `readers` |
| `fingerprinted.unknown_finger` | Une empreinte n'est pas reconnue, ou correspond à un emplacement non assigné | `readers` |
| `fingerprinted.enrolled` | Une empreinte a été enregistrée | `users`, `fingerprints`, `readers` |
| `fingerprinted.enrollment_failed` | L'enregistrement d'une empreinte échoue | `users`, `readers` |

`users` accepte des appareils utilisateur dans l'éditeur, ou `person.alice` / un nom d'utilisateur en YAML. Les données du déclencheur exposent `trigger.user_name`, `trigger.person_entity_id`, `trigger.user_id`, `trigger.finger`, `trigger.finger_id`, `trigger.confidence` et `trigger.reader_device_id`.

```yaml
# Déverrouiller quand l'empreinte d'Alice correspond, sur n'importe quel lecteur
triggers:
  - trigger: fingerprinted.matched
    options:
      users:
        - person.alice
actions:
  - action: lock.unlock
    target:
      entity_id: lock.front_door
mode: single
```

### Blueprint

Un blueprint prêt à l'emploi pour le cas le plus courant — **exécuter une action quand une empreinte est scannée** — est inclus dans le dépôt et peut être importé directement :

[![Importer le blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fthe8tre%2Ffingerprinted%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Ffingerprinted%2Ffingerprint_action.yaml)

## Condition d'automatisation

`fingerprinted.scanned_by` (**éditeur d'automatisation → Ajouter une condition → Fingerprinted**) vérifie le scan qui a déclenché l'automatisation par rapport à `users` et/ou `fingerprints`. Les deux sont optionnels ; quand les deux sont définis, le scan doit correspondre aux deux. Utilisez-le pour brancher par utilisateur dans une seule automatisation :

![Éditeur de condition](assets/automation.png)

```yaml
# Petit doigt gauche de Bob : panique silencieuse (déverrouiller + alerte)
# Bob normalement : déverrouiller
# Alice le mardi matin : déverrouiller
# Tout autre : LED rouge
triggers:
  - trigger: fingerprinted.matched
actions:
  - choose:
      - conditions:
          - condition: fingerprinted.scanned_by
            options:
              users: [person.bob]
              fingerprints: [left_little]
        sequence:
          - action: notify.notify
            data:
              message: "Bob a utilisé le doigt panique"
          - action: lock.unlock
            target:
              entity_id: lock.front_door
      - conditions:
          - condition: fingerprinted.scanned_by
            options:
              users: [person.bob]
        sequence:
          - action: lock.unlock
            target:
              entity_id: lock.front_door
      - conditions:
          - condition: fingerprinted.scanned_by
            options:
              users: [person.alice]
          - condition: time
            weekday: tue
            after: "06:00:00"
            before: "12:00:00"
        sequence:
          - action: lock.unlock
            target:
              entity_id: lock.front_door
    default:
      - action: fingerprinted.led_control
        data:
          state: flashing
          color: red
          count: 3
mode: queued
```

---

## Licence

[MIT](LICENSE)
