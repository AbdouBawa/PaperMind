"""Verbreitete Vornamen. Sie trennen „Erika und Max Mustermann“ von „Meier und Schulze Bau“.

Beides ist gleich gebaut, nur der Vorname verrät den Menschen. Fehlt hier einer, wird gefragt statt geraten. Die Liste
braucht darum nicht vollständig zu sein.
"""

from app.features.persons.names import fold

_NAMES = """
achim adam adelheid adrian agnes ahmed ahmet albert albrecht alexander alexandra alexandros alfons alfred ali alice
alicja alina alwin amalia amelie amina amir amira ana anastasia andre andrea andreas andrej angela angelika angelina
anita anja anke anna annalena anne annegret annelie annelies anneliese annemarie annett annette annika antje anton
antonia antonio arda ariane arne arno arnold artur arthur astrid axel ayse aysel aylin barbara bastian beate beatrice
beatrix ben benedikt benjamin bernd bernhard bert berta bertha bettina bianca birgit birgitta birte bjarne björn boris
brigitta brigitte britta bruno burak burkhard can carina carl carla carlo carlos carmen carola carolin caroline carsten
caspar catharina cem charlotte christa christel christian christiane christina christine christoph christopher clara
claudia claus clemens conny cordula corinna cornelia cornelius dagmar damian daniel daniela dario david denis deniz
dennis derya detlef dieter dietmar dietrich dirk dmitri dominik doris dorothea dorothee dragan eberhard eckhard edda
edeltraud edgar edith eduard egon ekaterina elena eleni elfriede elias elif elisa elisabeth elise elke ella ellen elli
elsa else elvira emil emilia emilie emine emir emma emre enes erich erik erika erna ernst erwin esra esther eugen eva
evelyn fabian fabio falk fatih fatima fatma felix ferdinand finja finn finnja florian francesco franz franziska frank
frauke frederik frida frieda friederike friedhelm friedrich fritz gabi gabriel gabriela gabriele georg gerald gerd
gerda gerhard gerlinde gernot gertraud gertrud gesa gisela giulia giuseppe greta grete gudrun guido gunda gunnar gunter
günter günther gustav hakan hanna hannah hannelore hannes hans harald hartmut hasan hassan hatice hedwig heidemarie
heidi heidrun heike heiko heiner heinrich heinz helena helene helga helge hella helmut helmuth hendrik henning henri
henriette henrik henry herbert heribert hermann herta hertha hilda hilde hildegard holger horst hubert hubertus hülya
hugo hussein hüseyin ibrahim ida igor ilona ilse ina ines inga inge ingeborg ingo ingrid inka ioannis irena irene irina
iris irma irmgard isa isabel isabell isabella isabelle ismail ivan ivana ivo jaroslaw jacqueline jakob jan jana janina
janine jannik jannis jasmin jean jeanette jelena jennifer jenny jens jessica jette joachim joanna jochen johann johanna
johannes john jolanta jona jonas jonathan jörg jörn josef josefine joseph josephine jost judith julia julian juliane
julius jürgen justin justus jutta kai karen karin karina karl karla karlheinz karolin karoline karsten kasimir kaspar
katarina katarzyna katharina käthe kathrin katja katrin kemal kenan kerstin kevin khaled kilian kirsten klara klaus
konrad konstantin konstantinos krystyna krzysztof kurt lara lars laura laurin lea leila lena leni lennard lennart lenny
leo leon leonard leonhard leoni leonie leonora leopold levin lia liam lieselotte lilli lilly lina linda linus lisa
liselotte lorenz lotta lotte louis louisa louise luca lucas lucia lucy ludger ludmila ludwig luis luisa luise luka
lukas lutz lydia magda magdalena maik maike maja malgorzata malte mandy manfred manja manuel manuela mara marc marcel
marco marcus marek maren margarete margarethe margit margitta margot margret margrit maria marian marianna marianne
marie mariella marija marika marina mario marion marisa marius mark marko markus marlen marlene marlies marta martha
martin martina marvin mary mathias mathilda mathilde matteo matthias matthis max maxim maximilian maya mechthild mehmet
melanie melina melissa meral mercedes merle meryem metin mia micha michael michaela michail michal michel mila milan
milena mina minna mira miriam mirjam mirko mohamed mohammad mohammed monika monique moritz murat mustafa nadine nadja
natalia natalie natascha nele neslihan niclas nico nicola nicolas nicole niels nikita niklas niko nikolai nikolaos
nikolaus nils nina noah noel nora norbert norma nour nurcan olaf ole oleg olena olga oliver olivia omar ömer oskar osman
ottilie otto pascal patricia patrick patrizia paul paula pauline pavel peer peggy peter petra philip philipp philippe
pia pierre piotr rahel raik rainer raissa ralf ralph ramona raphael rebecca rebekka regina regine reiner reinhard
reinhold renate rene ricarda riccardo richard rita robert roberto robin roland rolf roman ronald ronja ronny rosa
rosemarie rosi rosina roswitha roxana rudi rudolf ruth sabina sabine sabrina salim salma samira samuel sandra sandro
sara sarah sascha saskia sebastian selina selma serena sergei sergej serkan sibylle siegfried sieglinde siegmar siegrid
sigrid silke silvana silvia simon simone sina sinan slavica sofia sofie sonja sophia sophie stefan stefanie steffen
steffi stella stephan stephanie susann susanna susanne suse svea sven svenja svetlana sybille sylvia tamara tanja tarek
tatjana teresa thea theo theodor theresa therese theresia thilo thomas thorben thorsten till tilman tim timm timo tina
tobias tom tomas tomasz toni torben torsten traudel traute tristan udo ulf uli ulla ulrich ulrike ursula urte uschi ute
uwe valentin valentina valeria vanessa vasile vera verena veronika victor victoria viktor viktoria vincent viola
violetta vitali viviane vladimir volker volkmar waldemar waldtraud walter waltraud wanda wencke wendelin wera werner
wiebke wieland wilfried wilhelm wilhelmine willi willy winfried wladimir wolfgang wolfram xaver yannick yasemin yasin
yasmin yusuf yvonne zeynep
"""
FIRST_NAMES = frozenset(fold(name) for name in _NAMES.split())
# Auch verbreitete Nachnamen: „Herr Martin und Frau Erika Beispiel“ meint vielleicht Herrn Martin
ALSO_SURNAMES = frozenset(
    """adam albert albrecht arnold bernhard bruno burkhard carl conrad dietrich ernst frank franz friedrich fritz georg
    gerhard günther heinrich hermann horst hubert jakob jan johannes josef karl kaspar konrad kurt lang lorenz ludwig
    lukas martin matthias michel nikolaus otto paul peter philipp reinhard richard roman rudolf simon stephan theodor
    thomas ulrich valentin vincent walter werner wilhelm winfried""".replace("ü", "ue").split()
)


def is_first_name(word: str) -> bool:
    """„Hans-Peter“ zählt, wenn beide Teile Vornamen sind."""
    return all(part in FIRST_NAMES for part in fold(word).split("-"))
