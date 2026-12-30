# Mode opératoire — nettoyage autonome du coffre Culture Max (CM-003)

Ce document guide une session Claude **sans personne pour répondre**. Il fait foi pour chaque lot.
Le Product Owner (Emmanuel) a délégué le nettoyage le 23/11/2026 : agir seul ; les questions douteuses sont écartées, pas remontées au PO.

> **Décision du PO du 27/12/2026 : plus d'archives de questions.** Une question écartée ou remplacée n'est plus conservée dans
> la fiche (la section `###### Archives questions` encombrait le graphe Obsidian de liens sans intérêt). Les outils
> d'application l'écrivent encore : `purger_archives_questions.py` la retire **avant tout commit de fiches**, quelle que soit
> la procédure (nettoyage, étape 6 ; créations ; corrections de tickets ; fusions, en passant aussi la fiche absorbée
> déplacée dans `archives/fusions/`). L'historique
> reste dans Git. Partout où ce document dit qu'une question est « archivée », comprendre « retirée de la fiche ».
> Les autres archives (description, en-tête, clés `*_archive_*`, fiches fusionnées dans `archives/fusions/`) ne changent pas.
Lire aussi `PASSATION.md` (même dossier) : état d'avancement, pièges connus, outils `wp_extrait.py` et `renommer.py`, questions ouvertes pour le PO.

## Règles non négociables

1. Ne jamais pousser sur `main`, ne jamais fusionner, ne jamais supprimer de fichier. Une question n'est retirée que par
   les verdicts `ecarter` / `reecrire` / `corriger` des outils, puis la purge de l'étape 6 (décision du PO du 27/12/2026) ;
   jamais à la main.
2. Travailler uniquement sur la branche `cm003/nettoyage` du dépôt `ManuLaCastagne/mon-projet`.
   L'outillage et le journal vivent sur la branche `cm003/outillage`, dossier `outils/nettoyage/`.
3. Si quelque chose est inattendu (conflit, test qui échoue, branche absente, fiche modifiée par le PO,
   audit incohérent), **s'arrêter**, ne rien pousser, et laisser un commentaire sur la demande de fusion.
4. Ne jamais inventer un fait. En cas de doute non levé par une source web, la question est **écartée**
   (verdict `ecarter`, donc retirée de la fiche) et listée dans « Écartées pour doute » du commentaire
   de lot. Décision du PO du 23/11/2026 : être autonome, ne pas lui renvoyer les doutes.

## Règles de rédaction d'une question

- Le jeu affiche **le nom de la fiche** comme réponse : la question doit avoir exactement cette réponse.
- La question ne contient ni ce nom, ni un alias, ni un indice évident (mot distinctif du titre).
- Garder les liens Obsidian `[[...]]` sur les personnes, œuvres, lieux (ils nourrissent le graphe).
  Ne jamais lier la réponse. Pas de lien vers un début de question.
- Une question = un fait précis et vérifiable, formulé comme en jeu télévisé, en français correct.
  Pas de tournures creuses (« emblématique », « connu pour », « souvent cité »…).
- Les questions d'une même fiche portent sur **des faits différents**.
- Pertinence (définition du PO) : bien posée et apporte une connaissance utile, entre le grand public
  et l'anecdote obscure.
- Verdicts : `garder` (exacte, claire, utile) · `reecrire` (juste mais mal posée, vague, cite la réponse)
  · `corriger` (fausse : la remplacer par une question juste ayant la même réponse) · `ecarter` (incohérente
  ou doublon sans fait récupérable ; elle sera archivée).

## Fusion des PR de fiches (règle du PO du 24/11/2026)

Claude peut fusionner lui-même dans `main` une PR de fiches de `mon-projet` si : (1) tous les tests passent
(outillage, et construction de culture-max sur les données de la PR) ; (2) un agent QA séparé, qui n'a pas produit
le travail, a relu la PR en lecture seule et rendu le verdict APPROUVÉE. Fusion : `gh api -X PUT
repos/ManuLaCastagne/mon-projet/pulls/<n>/merge -f merge_method=merge`. Sinon, la PR attend le PO.
Les PR de l'application `culture-max` passent toujours par le PO.

## Priorité : les signalements du PO (CM-020)

Avant toute sélection automatique, traiter les tickets **ouverts** du dépôt `ManuLaCastagne/culture-max`
créés par l'application : étiquette `signalement` **ou** corps contenant le marqueur `<!-- culturemax-signalements v1 -->`
(l'étiquette se perd parfois quand le ticket est créé depuis l'iPhone). Lister tous les tickets ouverts
(`gh api "repos/ManuLaCastagne/culture-max/issues?state=open&per_page=100"`, en écartant les demandes de fusion) et garder
ceux qui portent l'un ou l'autre.
Chaque ligne du corps a la forme `- [type] Thème/Fiche · jeu TV? · « question ou précision »`, type ∈ fausse, mal posée,
pas pertinente, image, date, description, nom, création, enrichir (voir « Enrichissements demandés par le PO »), indice (voir « Indices de « Qui suis-je ? » »). Une précision du PO apparaît sous la forme `précision : …` :
c'est une piste, à vérifier comme tout fait. Ces questions comptent dans le lot de 100 et passent en premier.

- `fausse` / `mal posée` (question de la section `###### Questions`) : vérifier, puis `corriger` ou `reecrire`
  avec les règles ci-dessous (retrouver le rang dans la fiche par le texte de la question).
- `pas pertinente` : verdict `ecarter` (retirée de la fiche).
- Question marquée `jeu TV` (propriété `questions:` de l'en-tête) : voir « Questions d'origine des jeux TV » ci-dessous.
- `image` **avec un choix du PO** (`« choix : File:Nom.jpg »`, CM-037) : poser ce choix tel quel avec
  `images.poser_image_choisie(texte, nom_fiche, images.nom_choisi(q))` (ancienne image gardée en commentaire
  `<!-- image remplacée (cm037, choix du PO) : URL -->`, ou ajout juste après l'en-tête si la fiche n'en avait pas).
  Ne pas juger le contenu de l'image : c'est le choix du PO. Vérifier seulement que le fichier existe sur Commons
  (`curl -sI` sur `https://commons.wikimedia.org/wiki/File:Nom.jpg` → 200) ; sinon, question au PO dans le ticket.
- `image` **sans choix** :
  - fiche d'une **personne réelle** : ne jamais chercher ni choisir de photo. Retirer l'image fausse en la gardant en
    commentaire `<!-- image archivée (cm037), signalée par le PO : URL -->` et répondre dans le ticket que le PO peut
    choisir la photo depuis l'application (« Image incorrecte » puis lien Commons).
  - autre sujet (lieu, œuvre, objet, animal…) : chercher l'image correcte du sujet sur Wikimedia Commons ou Wikidata (propriété P18), vérifier
  qu'elle représente bien le sujet, et remplacer le lien de l'image en tête de fiche ; garder l'ancien lien
  dans un commentaire HTML `<!-- image remplacée (cm020) : URL -->` juste en dessous. Si rien de sûr : laisser tel quel.
- `date` (CM-030, jeu « Avant ou après ? ») : la ligne porte `« date affichée : … »`. Vérifier `debut` (naissance pour
  une personne, date d'apparition pour une œuvre ou un événement) et `fin` sur Wikidata ou Wikipédia, accessibles
  depuis le 25/11/2026. Si la date est fausse, la corriger dans le frontmatter et garder l'ancienne valeur dans une clé
  `debut_archive_cm030` / `fin_archive_cm030` (jamais de suppression). Si la fiche mélange deux concepts (ex. un film et
  une personne), ne rien corriger et lister le cas pour le PO. Si rien de sûr : laisser tel quel.
- `description` (CM-036) : vérifier chaque affirmation de la description de la fiche (sources comme pour CM-034) et
  corriger avec `corriger_faits.py` (ancienne version archivée dans `###### Archives description`). Si rien de faux
  n'est trouvé, le dire dans le ticket.
- `nom` (CM-036) : renommer selon la méthode de renommage (`git mv`, ancien nom dans `aliases`, liens `[[...]]`
  redirigés, aucun indice ni question qui contienne le nouveau nom). Si le bon nom n'est pas certain : question au PO.
- Une fois le lot publié : commenter chaque ticket traité (ce qui a été fait, lien vers la demande de fusion),
  puis le fermer (`gh api -X PATCH repos/ManuLaCastagne/culture-max/issues/<n> -f state=closed`).

## Enrichissements demandés par le PO (CM-043)

Le PO note une intention en quelques mots depuis une question de l'application (« Enrichir »). Elle arrive dans les
tickets de signalements : `- [enrichir] Thème/Fiche · jeu TV? · « question » · intention : « … »`
(`enrichir.lire(ligne)` en extrait les champs). Depuis CM-054, le PO peut aussi enrichir une **fiche entière** depuis la vue
fiche : la ligne n'a alors pas de « question » (`question` vaut None) et l'intention porte sur la fiche. **Au plus 20 enrichissements par nuit, traités EN PREMIER**, avant les créations et avant les lots de
nettoyage (décision du PO du 07/12/2026 : ils étaient reportés de nuit en nuit). Ils ne se reportent pas tant que le plafond
de 20 n'est pas atteint, en commençant par les plus anciens tickets ; ils ne comptent pas dans les 100 questions d'un lot et
passent dans la même PR que les créations du jour (`cm033/creations-AAAA-MM-JJ`, section « Enrichissements » du tableau).
Un enrichissement impossible (fait introuvable, intention obscure) n'est pas reporté : question au PO dans le ticket. Principe : le PO exprime une intention, la session
prend en charge son intégration. Un fait ajouté est toujours sourcé (Wikipédia FR brut ou Wikidata par curl) ; jamais
d'invention, jamais de suppression.

Interpréter l'intention, puis choisir **un seul geste** (ou deux si l'intention l'exige clairement) :
- **Lien entre concepts** (« faire le lien avec X ») : vérifier le lien réel entre la fiche et X, puis ajouter à la description
  une phrase sourcée qui le formule avec le wikilink `[[X]]` (`enrichir.ajouter_a_description`). Si X n'a pas de fiche, le
  wikilink la fera apparaître parmi les liens « sans fiche » de l'application ; ne pas créer la fiche sans demande `[création]`.
- **Compléter la fiche** (« compléter la fiche », « faire la fiche », sur une fiche entière ; décision du PO du 23/12/2026) :
  si la fiche est pauvre au sens de CM-075, faire sa revue complète selon la section « Fiches pauvres » (questions,
  description, indices, puis `fiches_pauvres.py completer`) : c'est un seul enrichissement, prioritaire sur la file des
  fiches pauvres. Les questions déjà présentes sont tapées par le PO ou tirées d'un jeu TV : les **garder telles quelles**
  (une faute manifeste se signale au PO dans le ticket, sans réécrire la question). Si la fiche n'est pas pauvre, ajouter
  ce que l'intention demande et le dire dans le ticket.
- **Nouvelle question** (« ajouter une question sur son frère ») : rédiger une question selon les règles de rédaction ci-dessus,
  réponse = le nom de la fiche, fait sourcé (`enrichir.ajouter_question`, qui refuse une question trop proche d'une existante).
- **Anecdote / moyen mnémotechnique** (« retenir grâce à cette anecdote ») : ajouter à la description un court paragraphe
  sourcé qui raconte l'anecdote (`enrichir.ajouter_a_description`). Si l'intention ne dit pas laquelle, chercher l'anecdote la
  plus connue liée à la question ; s'il n'y en a pas d'évidente, question au PO.
- **Reformulation** (« reformuler, trop ambigu ») : réécrire la question citée avec `corriger_faits.corriger_question`
  (l'ancienne est archivée), selon les règles de rédaction. Une question d'origine TV (`jeu TV`) suit la section suivante.
- **Correction** (l'intention signale une erreur) : traiter comme un signalement `fausse`.

**Ambiguïté** (intention incompréhensible, plusieurs concepts possibles pour X, fait non trouvé dans les sources, intention
qui contredirait une règle du coffre) : ne rien modifier et poser **une question courte** au PO dans le ticket, en citant la
ligne. Les fiches modifiées passent par les contrôles, la QA d'un agent séparé et une PR dédiée `cm043/enrichissements-AAAA-MM-JJ`
(fusion selon la règle des PR de fiches). Compte rendu dans le ticket, ligne par ligne : fait (geste, fiche), question au PO,
ou impossible (raison).

## Indices de « Qui suis-je ? » (CM-050)

**Règle révisée le 23/12/2026 (CM-079, revue d'usage du PO)** : un indice vague (« peintre de l'élégance mélancolique »)
n'élimine rien et rend le jeu frustrant. Chaque indice doit être **précis**, et ils vont **du plus difficile au plus
facile**, comme à la télévision : d'abord un fait rare mais décisif, à la fin le classique que tout le monde connaît
(œuvre la plus célèbre, nom d'un proche). Le jeu ouvre désormais la partie sur la fiche d'identité (CM-078 : nationalité,
métier, année et lieu de naissance) ; les indices ne la répètent pas. Le jeu révèle `indice_1` à `indice_6` dans l'ordre,
en remontant toutefois ceux que les questions de la fiche ne citent pas. Règle : on **permute**, on ne réécrit pas.
Aucun indice n'est modifié, ajouté ni supprimé ; le module `indices.py` le garantit (le reste de la fiche est conservé à l'octet près).

- Signalement `- [indice] Thème/Fiche · « indice N trop révélateur : … »` (`indices.lire(ligne)`) : appliquer
  `indices.mettre_en_dernier(texte, indice)`, sans recherche web. Ces lignes ne comptent pas dans les 100 questions
  d'un lot et passent dans la même PR que les fiches du lot. Si l'indice n'est plus dans la fiche, le dire dans le ticket.
- Lot ordinaire : pour chaque fiche traitée, relire ses indices et, s'ils ne vont pas du plus difficile au plus facile,
  appliquer `indices.reordonner(texte, ordre)`. En tête, les faits précis mais peu connus (une œuvre secondaire, un lieu,
  une date, un élève, un prix) ; à la fin, ceux qui désignent presque à coup sûr la réponse (nom d'un proche, œuvre la plus
  célèbre, mot du nom de la fiche). Un indice générique (domaine, époque, pays, métier) répète la fiche d'identité : il
  passe en dernier parmi les difficiles, et se signale au PO s'il n'apporte rien. Aucune recherche web pour cela : c'est un
  tri à la lecture. Dans le doute, laisser l'ordre tel quel.
- Compte rendu : nombre de fiches réordonnées dans le commentaire du lot.

## Listes = tiroirs du jeu (CM-055, décision du PO du 06/12/2026)

Chaque fichier du dossier `data/Listes` est un tiroir de l'application : chaque ligne qui commence par un lien `[[Membre]]`
(puce facultative) est un membre ; le texte après `:` est son annotation, qui sert d'indice dans le jeu ; un titre `##`
regroupe les membres qui suivent. Les listes appartiennent au PO : ne jamais réordonner, réécrire ni retirer un membre.

- Enrichissement qui demande une liste (« créer la liste des pierres précieuses », « tiroir des clupéidés ») : créer
  `data/Listes/<Nom au pluriel>.md` (titre `# <Nom>`), une ligne par membre `- [[Membre]] : <annotation courte et sourcée>`
  (date, auteur, caractéristique distinctive… jamais le nom du membre lui-même), groupes `##` si la liste est longue.
  Membres : d'abord les fiches existantes du coffre qui en relèvent (recherche par nom, alias, tags, description), puis les
  incontournables qui n'ont pas de fiche, à proposer en `[création]` dans le compte rendu du ticket (pas de création
  automatique au-delà du plafond de la nuit). Un fait non sourcé n'est jamais écrit. Passe dans la PR des créations.
- Liste existante vide (`Miss France.md`, etc.) : ne rien y écrire sans demande du PO ; la signaler une fois dans le
  résumé de nuit comme tiroir possible.

## Repère « revue par Claude » (CM-048, décision du PO du 05/12/2026)

Toute fiche que la nuit vérifie ou modifie (lot, signalement, enrichissement, indices, image, date, création) reçoit la
propriété `revue_claude: AAAA-MM-JJ` dans son en-tête : `python3 -I $O/revue.py marquer data <fiche.md> …` (chemins
relatifs à `data`). Le tag `Certifié` appartient au PO : ne jamais l'ajouter ni le retirer. L'application affiche
✋ (certifiée par le PO), ⭐ (au moins une question vérifiée par Claude) ou 🤝 (les deux).
Depuis CM-074/CM-075 (décision du PO du 22/12/2026), ⭐ ne vaut plus « fiche vérifiée » : seule la propriété
`fiche_complete` (🌟), posée par `fiches_pauvres.py completer` après une revue de la fiche entière, le signifie.

## Liens entre concepts (CM-060, décision du PO du 08/12/2026)

Principe : **un lien relie deux concepts ; une dimension (où, quand) se range dans une propriété.** Toute question créée
ou réécrite, toute phrase ajoutée à une description relie ses concepts clés par `[[…]]` : personnes, œuvres, lieux précis,
institutions, événements, et les concepts des listes du dossier `Listes` (« première femme », « Palme d'or ») même sans
fiche. Ne jamais lier une dimension : siècles, décennies, années, pays, continents, grandes périodes, ni une ville ou une
région citée par 50 fiches ou plus (Londres, Rome…), seuil relevé de 30 à 50 par le PO le 10/12/2026 (Côte d'Azur et
lieux cités par 25 à 49 fiches = concepts), sauf `dimension: non` dans la fiche du lieu, décidé par le
PO. Une ville moins citée (lieu de naissance « un peu exotique ») est liée même sans fiche : elle apparaît dans l'app
comme fiche à créer, et le PO décide. Jamais de lien vers la fiche elle-même, jamais dans une question un lien qui donne
la réponse. `liens.py appliquer` pose les cas sûrs ; la session ajoute à la main ceux qui demandent du jugement
(homonymes, mots seuls ambigus), sans retirer aucun lien existant.

## Actualité (CM-063, décisions du PO du 15/12/2026)

Le coffre manque de questions d'actualité : les questions citent environ 500 fois chaque année de 2010 à 2019, mais
seulement 152 fois 2022, puis 37 fois 2025. Les jeux TV interrogent pourtant sur les palmarès et l'actualité récents.

- **Propriété `actualite: AAAA`** dans le frontmatter = année de l'événement. L'application traite la fiche comme d'actualité
  **pendant 2 ans** (l'année de l'événement et la suivante) : bouton « Actualité », badge « Actu AAAA », mission du jour.
  Ensuite elle redevient une fiche ordinaire : **ne jamais retirer** la propriété, elle sert d'historique.
  On la pose sur la fiche dont le sujet est l'événement ou son lauréat (le prix Goncourt 2026 : la fiche du lauréat
  et celle du livre), et seulement si une question de la fiche porte sur cet événement.
- **Veille hebdomadaire : au plus 10 fiches par semaine**, la nuit du dimanche au lundi, hors plafond des créations.
  Créer la fiche ou compléter celle qui existe (questions ajoutées, jamais remplacées), poser `actualite`, sourcer chaque fait
  (Wikipédia FR d'abord : pages « 2026 en France », « Décès en 2026 », page du prix ou de la compétition). Les
  connaissances de Claude s'arrêtent mi-2026 : **tout événement postérieur doit être lu en ligne**, jamais supposé.
  Questions selon les « Règles de rédaction » ; **l'année figure dans la question d'actualité** (« Quel roman reçoit le prix
  Goncourt en 2026 ? ») : c'est à elle que l'application reconnaît la question d'actualité. Les autres questions de la fiche
  (carrière, faits anciens) n'écrivent pas cette année (CM-068, remarque du PO du 22/12/2026).
  Passe dans la PR des créations, avec un bloc « Actualité » dans le compte rendu.
  **Pas de conflit avec le nettoyage de la même nuit** (décision du PO du 21/12/2026, après les conflits de #69) : avant de
  toucher une fiche existante (balise, questions, rattrapage, contrôle des « actuels »), vérifier qu'elle n'est pas modifiée
  par la branche de nettoyage de la nuit (`git diff --name-only origin/main...origin/cm003/nettoyage`, et la PR de nettoyage
  encore ouverte s'il y en a une). Si c'est le cas, la laisser pour la veille suivante et la noter dans le compte rendu
  (« reportée : modifiée par le nettoyage »). Les fiches nouvelles ne sont pas concernées.
- **Domaines suivis** (sélection proposée au PO le 15/12/2026 ; la fusion de cette section vaut confirmation) :
  - prix littéraires et culturels : Goncourt, Renaudot, Femina, Médicis, Interallié, Grand prix du roman de l'Académie
    française, Fauve d'or et Grand prix d'Angoulême, Pritzker ;
  - cinéma et télévision : César, Oscars, Palme d'or et principaux prix de Cannes, Lion d'or, Ours d'or, Miss France ;
  - musique : Victoires de la musique, Grammy Awards, Eurovision (gagnant et représentant de la France) ;
  - les six prix Nobel ;
  - sport : Ballon d'or ; football (Coupe du monde, Euro, Ligue des champions, champion de France) ; les quatre tournois
    du Grand Chelem ; Tour de France ; Jeux olympiques et paralympiques (villes hôtes, médaillés français marquants) ;
    champion du monde de F1 ; Tournoi des Six Nations et Coupe du monde de rugby ; Super Bowl ; finale NBA ;
    Vendée Globe et Route du Rhum ; records du monde marquants ;
  - politique et institutions : gouvernement français (Premier ministre, ministères principaux) ; élections majeures en
    France et à l'étranger, nouveaux chefs d'État et de gouvernement ; pape, secrétaire général de l'ONU, présidences
    des institutions européennes ;
  - décès de personnalités connues en France ;
  - sciences et espace : missions spatiales, grandes découvertes ;
  - grands événements : catastrophes, inaugurations, expositions, anniversaires célèbres de l'année ;
  - économie et tech : dirigeants des grandes entreprises, lancements marquants ;
  - langue : nouveaux mots du Larousse et du Robert, mot de l'année.
  Priorité, à volume égal : les palmarès tombés dans la semaine, puis les décès, puis le reste.
- **Rattrapage, une seule fois (première veille)** : `python3 outils/nettoyage/actualite.py candidats data` liste les
  fiches dont une question cite l'année en cours ou la précédente, sans `actualite` (26 au 15/12/2026 : Milan-Cortina 2026,
  Travis Kelce, Sagrada Familia…). Poser `actualite` seulement si la question porte sur un événement de cette année
  (pas pour « achevée en 2026 » si la date n'est qu'une prévision ancienne) ; hors plafond des 10.
- **Les « actuels » qui périment** : à chaque veille, relire au plus 5 fiches dont une question ou la description affirme
  un état présent (« actuel », « actuellement », « en poste », « détient le record », « dernier en date ») ; corriger avec
  source, ou transformer en fait daté (« président de 2017 à 2027 »). Signaler au PO ce qui ne peut pas être tranché.

## Questions d'origine des jeux TV (CM-024, règles du PO du 24/11/2026)

Ces questions viennent de vraies émissions et de cinq ans de révisions : elles ne sont jamais effacées.
- La réponse est **toujours le concept**, c'est-à-dire le nom de la fiche (« Paul et Virginie », pas « Virginie »).
- Une question **coupée au buzz** (fin abrupte, « … ») **reste telle quelle** : trouver la réponse à partir des
  indices fait partie du jeu. On ne la retravaille que si elle est fausse ou si sa réponse n'est pas le concept.
- Erreur de transcription ou de fait (ex. « fils de Charles VIII » pour Louis XI), réponse qui n'est pas le
  concept, question illisible : rédiger une version juste et bien écrite (règles de rédaction ci-dessous), puis
  `certifier_tv.certifier(texte, question_tv_originale, nouvelle_question)` : la nouvelle question est inscrite
  dans `###### Questions` avec la marque `<!-- source: tv -->`, l'original passe dans
  `questions_tv_archivees:` (jamais effacé). L'application la montre en mode « Jeux TV » avec la mention « revue ».
- Lors d'un lot ordinaire, examiner aussi les questions TV des fiches traitées, avec les mêmes règles.
- Image signalée : `certifier_tv.remplacer_image(texte, url)` (l'ancien lien reste en commentaire).

## Déroulé d'un lot

1. Préparer l'espace :
   - `add_repo` ManuLaCastagne/mon-projet en accès `push`, puis cloner (profondeur 1) dans `/home/claude/mon-projet`.
   - `add_repo` ManuLaCastagne/culture-max en accès `push` (lecture et fermeture des tickets de signalement).
   - Récupérer les deux branches : `git fetch --depth=5 origin cm003/nettoyage cm003/outillage`.
   - `git worktree add /home/claude/outillage origin/cm003/outillage` ; se placer sur `cm003/nettoyage`.
   - Vérifier qu'aucune demande de fusion n'a été fusionnée entre-temps de façon à créer un conflit ;
     si `main` a avancé, `git merge origin/main` sur `cm003/nettoyage` (s'arrêter si conflit).
2. Auditer et sélectionner (O = /home/claude/outillage/outils/nettoyage) :
   - `python3 -I $O/audit_qualite.py data /tmp/audit`
   - `python3 -I $O/selectionner.py /tmp/audit/cm001_questions.csv $O/journal.json 100 /tmp/lot.json`
3. Pour chaque question de `/tmp/lot.json`, décider et rédiger dans `/tmp/propositions.json`
   (`{"1": [verdict, nouvelle_question, raison, source_url], ...}`, numéros = rang dans le lot à partir de 1).
   Faire une recherche web pour tout fait précis dont la certitude n'est pas totale (dates, récompenses,
   rôles, titres français). Lire les autres questions de la fiche avant de réécrire.
4. Contrôles automatiques : `python3 -I $O/preparer_lot.py /tmp/lot.json /tmp/propositions.json data /tmp/lot_final.json`
   → corriger jusqu'à « 0 problème ».
5. QA indépendante : lancer un agent séparé (outil Agent) sur au moins 15 questions dont toutes les
   `corriger` si ≤ 8, sinon 8 tirées au hasard + 7 réécritures. Consigne : vérifier par sources web,
   verdict OK / ERREUR / DOUTE par question. Corriger les ERREUR ; un DOUTE non levé par une recherche
   supplémentaire → verdict `ecarter` et ajout à la liste « Écartées pour doute ». Refaire l'étape 4.
6. Appliquer et vérifier :
   - `python3 -I $O/appliquer.py /tmp/lot_final.json data` (doit finir sans assertion)
   - `python3 -I $O/liens.py appliquer data <fiches du lot…>` (chemins relatifs à `data`) : pose les liens sûrs dans les
     questions et descriptions des fiches du lot (CM-060, sans jeton)
   - `python3 -I $O/revue.py marquer data /tmp/lot_final.json` : pose `revue_claude: <date du jour>` dans l'en-tête de
     chaque fiche du lot, **y compris celles dont toutes les questions sont gardées** (CM-048, repère ⭐ dans l'application)
   - `python3 -I $O/purger_archives_questions.py <fiches du lot…> --ecrire` : retire la section « Archives questions » écrite
     par les outils (décision du PO du 27/12/2026 ; chemins des fiches modifiées par le lot, ou `data` en entier)
   - `cd $O && python3 -m pytest -q -p no:cacheprovider` (tous les tests passent)
   - relancer l'audit et vérifier que le nombre de questions jouables a baissé exactement du nombre d'écartées.
   - vérifier qu'aucune fiche ne contient plus `###### Archives questions` : `grep -rl "^###### Archives questions" data | wc -l` → 0.
   - vérifier qu'aucune fiche touchée n'a un frontmatter invalide (le coffre en compte 0 depuis le 24/11/2026) :
     `python3 -I -c "import sys,glob;sys.path.insert(0,'$O');import audit_qualite as aq;b=[p for p in glob.glob('data/**/*.md',recursive=True) if aq.lire_fiche(p)[0].get('_yaml_invalide')];print(len(b),b[:5])"`
     Si une fiche invalide apparaît, la corriger sans perte (guillemets ; texte parasite déplacé dans une clé `*_archive_cm003`).
7. Publier :
   - commit sur `cm003/nettoyage` (message : `CM-003 lot N : …`, résumé des verdicts et de la QA, lignes
     d'attribution Co-Authored-By et Claude-Session), puis `git -c push.negotiate=true push origin cm003/nettoyage`.
   - `python3 -I $O/journaliser.py $O/journal.json /tmp/lot_final.json N "<résumé QA>"`, commit et push sur
     `cm003/outillage` depuis le worktree.
   - Demande de fusion : s'il n'en existe pas d'ouverte pour `cm003/nettoyage`, la créer via
     `gh api repos/ManuLaCastagne/mon-projet/pulls` (base `main`) ; sinon ajouter un commentaire
     (`gh api repos/ManuLaCastagne/mon-projet/issues/<n>/comments`) avec : lot, fiches traitées, verdicts,
     QA, 3 exemples de corrections notables, et la liste « Écartées pour doute » (vide si aucune).
8. Si le temps le permet, enchaîner un deuxième lot (étapes 2 à 7). Maximum 3 lots par exécution.


## Vérification factuelle des fiches (CM-034) — procédure, rythme à fixer par le PO

Pilote du 25/11/2026 : sur 40 fiches grand public tirées au hasard, 20,7 % des éléments sont faux ou imprécis
(questions 38 %, descriptions 32 %, indices 7 %, dates 3 %) ; 38 fiches sur 40 ont au moins une erreur. Les phrases
« Fait étonnant » sont souvent inventées. **Rythme fixé par le PO le 25/11/2026 : 50 fiches par nuit**, après les 5 lots
de questions, sur une branche `cm034/verification` et une demande de fusion dédiées (base main).

1. Sélection : `python3 -I verification/selectionner.py <mon-projet> 50 > liste.txt` — fiches grand public
   (`culture_g_score` ≥ 70) sans marqueur `verifie_cm034`, par score décroissant. Les fiches déjà dans une demande de fusion
   ouverte de `cm034/verification` non fusionnée doivent être retirées de la liste.
2. Sources : `python3 -I verification/sources.py <mon-projet> <liste.txt>` (Wikipédia FR brut + Wikidata ; l'API de recherche
   Wikidata est bridée, ne pas l'utiliser ; 1,2 s entre requêtes ; en-tête générique, jamais d'information personnelle).
3. Vérification par agents (4 agents de 12 à 13 fiches), en lecture seule. Consigne impérative aux agents : lire les sources
   avec `curl` (Wikipédia FR brut, Wikidata), PAS avec l'outil de lecture de pages web, dont la demande d'autorisation bloque
   un agent de nuit faute de réponse. Contenu de la vérification : chaque question, phrase de description, date et indice ;
   verdicts `juste` / `faux` / `imprécis` / `invérifiable` ; `faux` exige une source consultée, jamais la mémoire ; correction
   rédigée, sourcée, dont la réponse reste le nom de la fiche sans le citer. Signaler les fiches qui mélangent deux concepts
   et les noms mal orthographiés : **ne pas les corriger, les lister pour le PO.**
   Pour recommander le concept à garder, vérifier d'abord si une fiche du même nom existe dans un autre dossier
   (`find data -iname "<Nom>.md"`) : le concept qui a déjà sa fiche ailleurs n'est pas celui à garder (erreur du 25/11/2026 :
   Musique/Corneille proposée pour l'oiseau alors qu'Animaux/Corneille existait).
4. Application : `python3 -I verification/appliquer_verdicts.py <mon-projet> verdicts*.json` (simulation), puis `--ecrire`,
   qui ajoute aussi `verifie_cm034: <date>` à chaque fiche vérifiée (corrigée ou non).
   L'outil `corriger_faits.py` archive chaque original (`###### Archives questions` / `###### Archives description`,
   clés `*_archive_cm034`). Un fait invérifiable et visiblement inventé est archivé et remplacé par un fait sourcé.
5. Contrôles : YAML valide, nombre de questions jouables inchangé, pas de fuite du nom, pas de tournure d'IA, construction
   de culture-max OK ; relecture par un agent QA séparé qui contrôle au moins 25 corrections contre les sources ;
   la demande de fusion reste ouverte (la session de nuit ne fusionne jamais) ; Claude la fusionne en journée selon la règle
   des PR de fiches (tests verts et QA approuvée), ou le PO.
6. Compte rendu dans la demande de fusion : nombre de fiches, taux d'erreur de la nuit par type, fiches mélangées et noms
   fautifs listés pour le PO (non corrigés), corrections refusées.


## Demandes de création de fiche (CM-033) — à activer avec la mise à jour de la tâche planifiée

Le PO demande des fiches depuis l'application ; elles arrivent dans les tickets `signalement` sous la forme
`- [création] Thème/Nom · « précision »` (thème et précision facultatifs ; le thème est celui de la fiche d'où vient la
demande ou celui choisi par le PO). Décisions du PO du 25/11/2026 : **au plus 25 créations par nuit** (plafond relevé de 10 à 25 le 06/12/2026), traitées avant le
reste ; fusion selon la règle des PR de fiches (tests verts et QA approuvée). **Tant que la tâche planifiée n'a pas été mise à
jour avec l'accord explicite du PO, la session de nuit ne crée pas de fiche** : elle laisse les lignes [création] dans le
ticket et le signale dans son résumé.

Pour chaque demande, dans l'ordre du ticket :
1. **Anti-doublon** : `find data -iname "<Nom>.md"`, alias (`aliases:` des frontmatters), variantes évidentes (article, accents,
   singulier/pluriel, nom complet). Si la fiche existe et a des questions : ne rien créer. Si elle est pauvre au sens de CM-075
   (moins de 3 questions, description courte ou indices manquants, ex. `Art/Antoine Watteau.md` le 23/12/2026), la
   **compléter sur place** comme un enrichissement « compléter la fiche » (CM-043), en gardant ses questions telles
   quelles ; compte rendu « complétée ». Sinon, répondre « existe déjà sous Thème/Nom » dans le ticket. **Si elle existe sous un autre nom** (« Huit femmes » pour `8 femmes`, « Dien Bien Phu » pour
   `Bataille de Diên Biên Phu`) : ajouter le nom demandé, tel quel, dans les `aliases:` de la fiche, sauf s'il désigne aussi
   un autre concept (homonymie : question au PO). L'application reconnaît alors la demande comme satisfaite, et les liens
   écrits sous ce nom mènent à la fiche (décision du PO du 18/12/2026). Passe dans la PR des créations. **Si la fiche existe mais est vide** (en-tête seul, sans question ni description, ex.
   `Cinéma/Oliver Stone.md`, décision du PO du 08/12/2026) : la **compléter sur place** (étape 3, même chemin, même nom),
   sans la déplacer, sans en créer une seconde, en gardant tout ce que son en-tête contient déjà ; compte rendu « complétée ».
2. **Homonymie** : si le nom désigne plusieurs concepts et que la précision ou le thème ne tranchent pas, ne rien créer et
   poser la question au PO dans le ticket.
3. **Création** au format du coffre (comme le pilote CM-023) : frontmatter (tags, debut/fin si pertinent — fin vide pour une
   œuvre —, indice_1..6, culture_g_score, culture_g_justification, `creation: cm033`), image Commons vérifiée (jamais de
   photo de personne ajoutée par la session : fiche de personne sans image), `###### Questions` (3 questions dont la réponse
   est le nom de la fiche, sans le citer), `###### Description` avec wikilinks. Tout fait vient d'une source consultée
   (Wikipédia FR brut / Wikidata par curl) ; un fait non sourcé n'est pas écrit. Pas de source suffisante : pas de fiche,
   explication dans le ticket.
4. Contrôles (YAML, fuites, tournures d'IA, doublons, construction de culture-max), QA par un agent séparé, PR dédiée
   `cm033/creations-AAAA-MM-JJ`.
5. Compte rendu dans le ticket, ligne par ligne : créée (chemin), complétée (chemin), existe déjà (chemin), ou question au PO.

## Fusion des doublons et renommages (CM-071, décision du PO du 22/12/2026)

Outil : `fusionner.py` (documentation en tête du fichier). Règles :
- Nom gardé : le titre français, la VO en alias ; l'orthographe correcte. Pour une série de films sans titre exact, Claude
  choisit le nom (ex. « La 7e Compagnie »).
- Même concept rangé dans deux thèmes : on garde le thème qui porte le plus de questions, sauf que **Géographie et
  Architecture l'emportent toujours** (localisation à conserver). Les vrais homonymes ne sont pas fusionnés : ils sont
  renommés avec une précision entre parenthèses (« Garou (chanteur) ») avec `renommer.py`.
- La fiche absorbée est déplacée dans `archives/fusions/<Thème>/`, jamais supprimée. Chaque fusion et chaque renommage
  sont inscrits dans `outils/nettoyage/renommages.json` (sur `main`, avec les fiches) : culture-max y reporte l'historique
  de l'appareil (CM-070). Ne jamais modifier ce fichier à la main.
- Pas d'alias pour un nom qui n'est qu'une faute d'orthographe (« Georges Clooney », « William Dafoe ») ni pour une copie
  numérotée (« Invalides 1 ») : décision du PO du 22/12/2026. Gardés : titres en VO, graphies admises (Lafayette, Cafetan),
  variantes typographiques (Coeur), formes avec ou sans article.
- Les questions reprises gardent leur texte. Le script écarte les doublons évidents ; Claude relit chaque fiche fusionnée
  et écarte les doublons de sens avec `--ecarter` (rangs dans l'absorbée), puis un agent QA séparé relit le lot.
- Lots de fusion sur une branche `cm071/fusions-<date>`, base `main` ; fusion selon la règle des PR de fiches.

## Questions « Question : … » invisibles dans le jeu (CM-072, décision du PO du 22/12/2026)

**Terminé le 23/12/2026** (PR #92 et #93 de mon-projet) : les 934 lignes « Question : … » ont été déplacées ou réécrites ;
**plus d'étape de nuit** (décision du PO du 23/12/2026). Si une fiche en contient encore (ajout manuel), elle est traitée
dans sa revue de fiche pauvre (ci-dessous), avec `questions_libres.py appliquer` (verdicts `deplacer` / `corriger` /
`ecarter`, ligne d'origine archivée).

## Fiches pauvres et repère « fiche complète » 🌟 (CM-075, décision du PO du 22/12/2026)

Une fiche que le PO demande de compléter (« Enrichir » sur la fiche, ou `[création]` d'une fiche qui existe déjà et
est pauvre) passe avant cette file : voir CM-043 et CM-033.

**Définition (CM-085, décision du PO du 23/12/2026, remplace celles de CM-075 et CM-084)** : une fiche pauvre, ou
« fiche courte », est une fiche **sans description** (et, en pratique, sans attributs). Le nombre de questions ne compte
plus : une fiche peuplée autrefois par ChatGPT dont des questions ont été retirées existe bel et bien ; ses données sont
vérifiées la nuit (section « Vérification des données »), pas regarnies. Il y en a environ 4 150
(`fiches_pauvres.py lister` ; même règle que `pauvre()` dans construire.py de culture-max). Les critères de 🌟
`fiche_complete` (3 questions, 400 caractères, 6 indices) ne changent pas.

**Une fiche pauvre n'est garnie que si le PO le demande (CM-082, décision du PO du 23/12/2026).** Une fiche courte peut
l'être par choix (ex. « Manumission » : une question de vocabulaire, rien de plus) ; la nuit ne garnit plus d'office les
fiches pauvres et `fiches_pauvres.py lister` ne sert plus à choisir le travail de la nuit (seulement à mesurer). Dans
l'application, une fiche pauvre s'affiche en ambre ; un toucher la demande. Les demandes arrivent dans les tickets
`signalement` sous la forme `- [garnir] Thème/Fiche` (pas de question ni d'intention). Une demande `[enrichir]` sur une
fiche entière pauvre ou une demande `[création]` sur une fiche pauvre existante (règle du 23/12/2026) valent aussi demande
de garnissage, en gardant les questions du PO.

Chaque nuit, après les signalements, le nettoyage et la veille, sur `cm003/nettoyage`, pour chaque
ligne `[garnir]` des tickets, des plus anciens aux plus récents, **au plus 20 par nuit** (les suivantes attendent la nuit
d'après ; le ticket n'est fermé qu'une fois toutes ses lignes traitées) :
1. Retrouver la fiche (renommages CM-070 compris). Si elle n'est plus courte (elle a une description) ou porte déjà 🌟,
   répondre « déjà garnie » dans le ticket ; si elle a une description non vérifiée, la vérifier (section suivante).
2. Si la fiche est le doublon d'une autre (ex. « Château de Versailles » et « Palais de Versailles »), ne pas
   l'enrichir : la noter dans le compte rendu pour un lot de fusion (CM-071).
3. Sinon, revue de la fiche entière, chaque fait vérifié sur une source (Wikipédia FR, `wp_extrait.py`) :
   - questions : au moins 3, justes, sans le nom de la fiche, selon les règles de rédaction ; ajout avec
     `enrichir.py`, reformulation avec `corriger_faits.py` (l'ancienne version est archivée) ; les lignes
     « Question : … » passent par `questions_libres.py` ;
   - description : au moins 400 caractères, avec les personnes, dates et œuvres clés (pour un film : réalisateur,
     acteurs principaux, année, distinctions) ; liens conformes à CM-060 (pas de pays ni de grande ville-dimension,
     pas de lien vers une année ni vers la fiche elle-même) ;
   - indices : les 6, précis, du plus difficile au plus facile, sans le nom ni la fiche d'identité (`indices.py`, CM-079).
4. `python3 -I <outillage>/fiches_pauvres.py completer data/<fiche>.md …` : pose `fiche_complete` et `revue_claude`
   seulement si les critères sont remplis ; une fiche refusée reste à reprendre la nuit suivante.
5. Compte rendu dans la demande de fusion et dans le ticket : fiches garnies, refus et raisons, doublons repérés. Les
   questions déjà présentes (souvent tapées par le PO ou tirées d'un jeu télé) sont gardées telles quelles.

## Tiroirs à vérifier (CM-076, décisions du PO du 22/12/2026)

Un tiroir est une note de `data/Listes` dont l'en-tête porte `tiroir: oui` ; elle ne contient que des liens `[[fiche]]`.
Les tiroirs choisis par le PO sont créés par `outils/tiroirs/proposer.py ecrire` avec `statut: a_verifier` : leurs
membres viennent de Wikidata ou des tags, avec des erreurs connues (Frank Sinatra « musicien italien »).

Chaque nuit, après les autres tâches, sur `cm003/nettoyage` : jusqu'à 2 tiroirs `a_verifier`.
1. Pour chaque membre, vérifier sur une source (Wikipédia FR, `wp_extrait.py`) qu'il appartient vraiment au tiroir
   (nationalité et métier principal, nature et décennie de sortie, auteur…).
2. Un membre faux ou douteux n'est jamais supprimé : sa ligne passe dans une section `###### Écartés` en fin de note,
   avec un commentaire `<!-- cm076 <raison> <date> -->`.
3. Tous les membres vérifiés : passer `statut: a_verifier` à `statut: verifie` et ajouter `verifie: AAAA-MM-JJ`.
   L'application ne joue que les tiroirs `verifie`.
4. Compte rendu dans la demande de fusion : tiroirs vérifiés, membres écartés et raisons.


## Vérification des données (CM-085, décision du PO du 23/12/2026)

Beaucoup de fiches ont été peuplées autrefois par ChatGPT : leur description et leurs attributs peuvent contenir des
faits inventés (cas de Ganglion : un « record » à Vienne en 1963). **30 fiches par nuit**, après les demandes `[garnir]`
et avant la fiche d'identité, sur `cm003/nettoyage` :
1. `python3 -I <outillage>/fiches_pauvres.py a_verifier 30 --exclure <fiches déjà modifiées cette nuit>` : fiches avec
   description, sans 🌟 ni `donnees_verifiees` ; celles jamais relues (sans ⭐) d'abord, puis culture_g_score décroissant.
2. Pour chaque fiche, chaque fait contre une source (Wikipédia FR, `wp_extrait.py`, ou Wikidata) :
   - description : phrase par phrase ; une phrase fausse ou invérifiable est remplacée par une phrase sourcée avec
     `corriger_faits.corriger_phrase` (l'original part dans « ###### Archives description ») ; jamais de suppression ;
   - indices : exacts et sans le nom (`corriger_faits.corriger_indice`, l'ancien gardé en `_archive_cm034`) ;
   - `debut` / `fin` et fiche d'identité : si `identite: a_verifier`, appliquer l'étape 2 de CM-078 (la fiche compte
     alors aussi dans les 30 de CM-078) ;
   - les questions restent du ressort du nettoyage CM-003 ; une question manifestement fausse vue en passant est
     corrigée avec `corriger_faits.corriger_question` et signalée dans le compte rendu.
3. `python3 -I <outillage>/fiches_pauvres.py verifiee data/<fiche>.md …` : pose `donnees_verifiees: AAAA-MM-JJ`.
   Une fiche dont un fait n'a pu être ni confirmé ni remplacé ne reçoit pas ce repère : elle est listée pour le PO.
4. Compte rendu dans la demande de fusion : fiches vérifiées, corrections (avant → après, source), doutes pour le PO.
   La PR suit la règle des PR de fiches (tests verts et QA par un agent séparé sur au moins 10 des 30 fiches).

## Fiche d'identité (CM-078, décision du PO du 23/12/2026)

Les fiches portent dans leur en-tête des propriétés d'identité : `nationalite`, `metier`, `lieu_naissance` (personnes),
`auteur`, `realisateur`, `pays` (œuvres), `pays`, `region` (lieux). Elles viennent des facettes Wikidata (CM-044) par
`outils/facettes/identite.py`, avec `identite: a_verifier`. Les dates restent dans `debut` / `fin`.

Chaque nuit, après les fiches pauvres et la vérification des données, sur `cm003/nettoyage` :
1. Collecte (réseau) : `python3 -I outils/facettes/facettes.py --increment outils/facettes/resultats/facettes_coffre.json
   --lieux 300` (lieu de naissance des personnes, région des lieux ; 300 fiches au plus), puis
   `python3 -I outils/facettes/identite.py ecrire`. Le script n'écrase jamais une clé présente : une correction du PO ou
   de la nuit reste.
2. Vérification de 30 fiches `identite: a_verifier`, par culture_g_score décroissant, sur Wikipédia FR :
   - une valeur fausse est corrigée dans l'en-tête ; l'ancienne valeur va dans « ###### Archives en-tête » avec
     `<!-- cm078 corrigée AAAA-MM-JJ : motif -->` ;
   - métier : un ou deux, ceux qui font la notoriété de la personne, au masculin ou au féminin selon la personne ;
     nationalité : celle que retiendrait un quiz (pays moderne) ;
   - une fiche dont tout est juste passe à `identite: verifiee`.
3. Compte rendu dans la demande de fusion : fiches complétées, vérifiées, corrections et leurs motifs.

## Arbitrages du PO (décision du PO du 28/12/2026)

Le PO arbitre en cochant des cases, sans relire les PR. Tous les doutes passent par **un seul ticket** du dépôt culture-max,
ouvert, avec l'étiquette `arbitrage` (« Arbitrages du PO (à cocher) », #120 à sa création) :
`curl -s "https://api.github.com/repos/ManuLaCastagne/culture-max/issues?labels=arbitrage&state=open"`.
Chaque doute y est un bloc `### Annn · énoncé`, suivi de 2 à 4 cases `- [ ] option`, la recommandée en premier.

**Au début de chaque nuit, avant les créations :**
1. Lis le ticket. Pour chaque bloc qui a au moins une case cochée (`- [x]`), applique **la première option cochée**, comme une
   demande du PO, avec les règles habituelles : source pour tout fait, QA par un agent séparé, renommage par `git mv`
   (méthode CM-071), purge des archives de questions avant le commit.
2. « Supprimer la fiche » est la seule suppression de fichier permise, et seulement sur arbitrage coché : `git rm` de la
   fiche, et les liens `[[Nom]]` qui pointent vers elle sont remplacés par le texte simple `Nom`.
3. Regroupe les changements dans une PR dédiée `arbitrages/AAAA-MM-JJ` (base main), qui reste ouverte.
4. Mets le ticket à jour (corps du ticket, `PATCH /issues/<n>`) :
   - retire chaque bloc appliqué et ajoute une ligne au « Journal » : `Annn · option retenue · résultat (PR #n)` ;
   - un bloc coché mais impossible à appliquer (source introuvable, contradiction) reste en place, ses cases décochées, avec
     sous son titre une ligne `> ⚠ nuit du JJ/MM : raison`.
   Ne touche pas aux blocs sans case cochée.

**À la fin de chaque nuit :** chaque doute pour le PO (question au PO, fiche qui mélange deux sujets, création ambiguë,
renommage possible, donnée non sourcée à trancher…) devient un **nouveau bloc** du ticket, numéroté à la suite du plus grand
`Annn` existant (journal compris). Rédige 2 à 4 options concrètes : la recommandée en premier, suivie de « — recommandé »,
puis « Ne rien faire (déjà réglé, ou à laisser tel quel) » quand c'est pertinent. Les commentaires de lot et de ticket
renvoient au ticket d'arbitrage au lieu de laisser des questions en suspens : plus aucun doute ne reste seulement dans une
PR ou un ticket de signalements.

## Liens utiles seulement (décisions du PO du 30/12/2026)

Avant tout commit de fiches, juste après la purge des archives de questions, lance
`python3 -I outils/nettoyage/purger_liens.py data --ecrire`. Il ne touche jamais l'en-tête, les listes ni le texte : seuls des
crochets changent.
- **Corrigés :**
  - chemins « Thème/Nom » → [[Nom]] ;
  - article sorti du lien : [[la France]] → la [[France]] ;
  - date complète → seule l'année reste liée : [[18 juin 1940]] → 18 juin [[1940]].
- **Retirés :**
  - nombres avec unité ([[570 millions de dollars]]) ;
  - noms communs et adjectifs entièrement en minuscules sans fiche ni alias ([[pape]], [[cinéma]]).
- **Gardés :**
  - années, périodes, siècles et décennies (pour de futures fiches d'années) ;
  - titres commençant par un chiffre ;
  - personnages de fiction et intitulés de prix ;
  - tous les noms propres, même cités une seule fois ;
  - notes de liste (« première femme »).

En rédigeant une fiche (créations, corrections), n'écris pas de lien vers un nom commun, un nombre ou un chemin « Thème/Nom ».

