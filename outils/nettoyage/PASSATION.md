# Passation CM-003 — à lire après RUNBOOK.md

Note écrite le 02/12/2026, après l'exécution du 01/12 (lots 26 à 30, PR #19, fusionnée par le PO le 01/12).
Le RUNBOOK fait foi ; cette note ajoute ce que les exécutions ont appris en pratique.

## Où on en est

- 30 lots traités (voir `journal.json`). Les PR de nettoyage sont fusionnées par le PO : chaque exécution
  part de `main` à jour et crée une nouvelle PR pour `cm003/nettoyage` s'il n'y en a pas d'ouverte.
- Thèmes déjà parcourus : Littérature, Télévision, Art, Histoire (en cours), Sport (commencé au lot 30).
- Les tickets `signalement` de culture-max n'ont jamais été traités par la tâche de nuit : la tâche n'avait pas
  accès au dépôt `ManuLaCastagne/culture-max`. Une exécution qui y a accès les traite en premier (RUNBOOK, CM-020).

## Outils ajoutés

- `wp_extrait.py` : lecture de Wikipédia FR par l'API, avec cache et reprise sur 429. Seul fr.wikipedia.org est
  joignable (en.wikipedia est refusé par le proxy). Compter 2 s entre requêtes ; les 429 sont fréquents.
  WebSearch ne renvoie que des titres et des URL, sans texte : utile pour confirmer qu'une œuvre existe, pas un détail.
- `renommer.py` : renommage d'une fiche selon la méthode du PO (git mv, alias, liens, archives intactes).

## Pièges rencontrés

- **Agents QA et fichiers** : un agent QA a écrasé un script de la session principale qui avait le même nom.
  Toujours lui imposer : « lecture seule ; crée tes scripts dans un nouveau dossier qa<N>_agent/ ».
- **Réponse ≠ nom de la fiche** : c'est le défaut le plus fréquent (environ la moitié des questions d'Art et d'Histoire).
  La question attend une année, une ville, le titre d'une œuvre ou un « rôle » : verdict `corriger`.
- **Contrôles de `preparer_lot`** :
  - « fuite indice » : tout mot de 6 lettres ou plus du titre est interdit (ex. « Bretagne » pour Anne de Bretagne,
    « enfants » pour Madame Charpentier et ses enfants, « Correia », « prince » pour Prince William).
    Un lien vers une page qui contient le nom (ex. [[Mur d'Hadrien]]) est aussi une fuite.
  - « doublon 1.00 » : deux questions d'une même fiche qui lient les deux mêmes entités.
  - « tournure IA » : « célèbre pour », « connu pour », « réputé pour », « notamment », « a marqué ».
- **Après un renommage**, `preparer_lot.controler` ne retrouve plus l'ancien chemin : faire les contrôles avant de renommer,
  et toute retouche ultérieure d'une question à la main (puis la vérifier avec `proximite`, `detecter_fuite`, `marqueurs_ia`).
- **Audit** : le compteur « fiches » ne compte que les fiches qui ont encore une question jouable ;
  il baisse quand toutes les questions d'une fiche sont archivées. Ce n'est pas une anomalie.
- **Message de commit** : calculer les verdicts avec `Counter` sur `lot_final.json` AVANT d'écrire le message
  (au lot 27, les chiffres du commit étaient faux et ont dû être corrigés dans le commentaire).
- **Recentrer sur le concept de la fiche** : une question juste mais sur un autre concept homonyme est à éviter
  (lot 30 : une question rugby dans la fiche football « Équipe de France » a dû être remplacée).
- **Faits souvent faux à vérifier systématiquement** : dates d'expositions, prix, « premier à », records,
  fiches de téléréalité (beaucoup de faits inventés, sources rares : écarter si rien de sourcé).

## Questions ouvertes pour le PO (non tranchées au 02/12/2026)

- Doublon de fiche : `Histoire/Philippe Egalité.md` et `Culture générale/Philippe Égalité.md`.
- Fiches qui mélangent deux concepts : Charles III, La Balançoire (Renoir/Fragonard), Camille LV, Duc de Broglie
  (Albert/Louis), Pierre Boulanger, Baby-Doll, Ambassadeurs, Di Rosa (Hervé/Richard), Mae West, Palice, Roudy, Orange.
- Fiches sans question jouable : Camille LV, T'as pas pris de photo ?, Greg Yega.
- Thèmes douteux : Auguste Comte, Michel Boujenah, Mime Marceau (dans Art) ; Hannibal Lecter, Ménage, Roses (dans Histoire).
- Faut-il renommer « Di Rosa » en « Hervé Di Rosa » et « Ambassadeurs » en « Les Ambassadeurs » ?
