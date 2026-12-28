"""
Nemis tili, 2-to‘plam (pool='dtm'), bank_tillar.py dagi savollarga qo‘shimcha. Savollar platforma uchun yozilgan, rasmiy variantlardan ko‘chirilmagan.
Har bir yozuv: (mavzu, savol, [TO‘G‘RI javob, xato, xato, xato], qiyinlik).
"""

_GRAMMATIKA = [
    ("Ot va artikl", "Welches Wort hat den Artikel „die“?", ["Zeitung", "Heft", "Stuhl", "Fenster"], -0.6),
    ("Ot va artikl", "Die Pluralform von „der Apfel“ lautet:", ["die Äpfel", "die Apfel", "die Äpfeln", "die Apfels"], -0.4),
    ("Ot va artikl", "Ich kaufe ___ Tasche. Sie ist sehr schön.", ["eine", "ein", "einen", "einer"], -0.7),
    ("Ot va artikl", "Das Buch gehört ___ Lehrerin.", ["der", "die", "den", "das"], 0.1),
    ("Ot va artikl", "Am Ende ___ Monats bekomme ich mein Geld.", ["des", "dem", "der", "den"], 0.3),
    ("Ot va artikl", "Wir helfen ___ Kindern bei den Hausaufgaben.", ["den", "die", "der", "das"], 0.3),
    ("Predloglar", "Ich komme ___ Usbekistan.", ["aus", "von", "nach", "zu"], -0.9),
    ("Predloglar", "Im Sommer fliegen wir ___ Deutschland.", ["nach", "zu", "in", "bei"], -0.6),
    ("Predloglar", "Der Unterricht beginnt ___ acht Uhr.", ["um", "am", "im", "an"], -0.7),
    ("Predloglar", "Mein Geburtstag ist ___ Mai.", ["im", "am", "um", "an"], -0.5),
    ("Predloglar", "Er wohnt noch ___ seinen Eltern.", ["bei", "für", "zu", "nach"], 0.0),
    ("Predloglar", "Ich denke oft ___ dich.", ["an", "auf", "über", "für"], 0.3),
    ("Predloglar", "Ich lerne ___ zwei Jahren Deutsch.", ["seit", "vor", "ab", "bis"], 0.1),
    ("Olmoshlar", "Das ist Frau Müller. ___ ist meine Lehrerin.", ["Sie", "Er", "Es", "Ihr"], -0.9),
    ("Olmoshlar", "Die Lampe ist kaputt. Kannst du ___ reparieren?", ["sie", "ihn", "es", "ihr"], 0.0),
    ("Olmoshlar", "Mein Vater ist krank. Ich gebe ___ die Medizin.", ["ihm", "ihn", "er", "ihr"], 0.2),
    ("Olmoshlar", "Das ist die Frau, ___ ich gestern geholfen habe.", ["der", "die", "den", "das"], 0.8),
    ("Olmoshlar", "Peter sucht ___ Schlüssel.", ["seinen", "sein", "seine", "seiner"], 0.1),
    ("Sifat va ravish", "Das Gegenteil von „am besten“ ist:", ["am schlechtesten", "am größten", "am liebsten", "am meisten"], -0.1),
    ("Sifat va ravish", "Ich trinke gern Tee, aber noch ___ Kaffee.", ["lieber", "gerner", "am liebsten", "mehr gern"], 0.2),
    ("Sifat va ravish", "Der Kaffee ist heiß. Es ist ein ___ Kaffee.", ["heißer", "heißes", "heiße", "heißen"], 0.3),
    ("Sifat va ravish", "Berlin ist die ___ Stadt Deutschlands.", ["größte", "größer", "großte", "am größten"], 0.2),
    ("Fe’l", "Wir ___ in Taschkent.", ["wohnen", "wohnt", "wohne", "wohnst"], -1.0),
    ("Fe’l", "___ du gern Bücher?", ["Liest", "Lest", "Lese", "Lesen"], -0.4),
    ("Fe’l", "Ihr ___ sehr gut Deutsch.", ["sprecht", "spricht", "sprechen", "sprichst"], -0.3),
    ("Fe’l", "Ich habe gestern einen Brief ___.", ["bekommen", "gebekommen", "bekommt", "bekam"], 0.2),
    ("Fe’l", "Er ist um sieben Uhr ___.", ["aufgestanden", "aufstanden", "geaufstanden", "aufgesteht"], 0.3),
    ("Fe’l", "___ Sie bitte das Fenster!", ["Öffnen", "Öffnet", "Öffne", "Öffnest"], -0.4),
    ("Fe’l", "Wenn ich viel Geld ___, würde ich reisen.", ["hätte", "habe", "hatte", "haben"], 0.6),
    ("Fe’l", "Hier ___ Deutsch gesprochen.", ["wird", "ist", "hat", "werden"], 0.4),
    ("Fe’l", "Das Präteritum von „kommen“ (er) lautet:", ["kam", "kommte", "kamt", "gekommen"], 0.0),
    ("Fe’l", "Als Kind ___ ich nicht schwimmen.", ["konnte", "kann", "könnte", "gekonnt"], 0.3),
    ("Gap qurilishi", "Ich weiß, dass er morgen ___.", ["nach Hause fährt", "fährt nach Hause", "nach Hause fahren", "fahren nach Hause"], 0.2),
    ("Gap qurilishi", "Ich lerne Deutsch, ___ ich in Deutschland studieren möchte.", ["weil", "denn", "deshalb", "trotzdem"], -0.1),
    ("Gap qurilishi", "Es regnet, ___ bleiben wir zu Hause.", ["deshalb", "weil", "obwohl", "dass"], 0.1),
    ("Gap qurilishi", "Er geht zur Arbeit, ___ er krank ist.", ["obwohl", "deshalb", "sondern", "denn"], 0.2),
    ("Gap qurilishi", "___ kostet das Brot?", ["Wie viel", "Wie alt", "Wie lange", "Wie oft"], -0.8),
    ("Gap qurilishi", "Hast du keinen Hunger? — ___, ich habe großen Hunger!", ["Doch", "Ja", "Nein", "Nicht"], 0.4),
    ("Infinitiv", "Es ist wichtig, jeden Tag ___.", ["zu üben", "üben", "geübt", "übt"], 0.0),
    ("Infinitiv", "Ich versuche, früher ___.", ["aufzustehen", "zu aufstehen", "aufstehen", "aufgestanden"], 0.4),
    ("So‘z yasalishi", "Eine Frau, die Schüler unterrichtet, ist eine ___.", ["Lehrerin", "Lehrer", "Schülerin", "Lehre"], -0.7),
    ("So‘z yasalishi", "Das Gegenteil von „möglich“ lautet:", ["unmöglich", "möglichlos", "mismöglich", "nichtmöglich"], -0.1),
]

_LEKSIKA = [("Leksika", *row) for row in [
    ("Das Gegenteil von „kalt“ ist:", ["heiß", "nass", "dunkel", "hart"], -0.9),
    ("Der Vater meines Vaters ist mein ___.", ["Großvater", "Onkel", "Bruder", "Neffe"], -0.8),
    ("Womit schneidet man Brot?", ["mit dem Messer", "mit dem Löffel", "mit der Gabel", "mit dem Glas"], -0.6),
    ("Welcher Tag kommt nach Mittwoch?", ["Donnerstag", "Dienstag", "Freitag", "Samstag"], -0.7),
    ("Wo kauft man Medikamente?", ["in der Apotheke", "in der Bäckerei", "in der Bibliothek", "in der Post"], -0.4),
    ("Welches Wort bedeutet dasselbe wie „das Auto“?", ["der Wagen", "der Zug", "das Flugzeug", "das Schiff"], -0.3),
    ("„Es ist halb neun“ bedeutet:", ["8.30 Uhr", "9.30 Uhr", "8.15 Uhr", "9.15 Uhr"], 0.2),
    ("Das Gegenteil von „fleißig“ ist:", ["faul", "klug", "jung", "schwach"], 0.0),
    ("Ich muss heute eine wichtige Entscheidung ___.", ["treffen", "nehmen", "geben", "stellen"], 0.6),
    ("Können Sie mir bitte ___? Ich finde den Weg nicht.", ["helfen", "fragen", "vergessen", "danken"], -0.5),
    ("Welches Wort gehört nicht zum Thema „Möbel“?", ["der Apfel", "der Schrank", "das Sofa", "der Tisch"], 0.0),
    ("„Ich drücke dir die Daumen“ bedeutet:", ["Ich wünsche dir Glück.", "Ich bin böse auf dich.", "Mir tut die Hand weh.", "Ich habe keine Zeit."], 0.7),
    ("Beim Abschied am Abend sagt man:", ["Gute Nacht!", "Guten Morgen!", "Guten Appetit!", "Herzlich willkommen!"], -0.8),
    ("Vor dem Essen wünscht man:", ["Guten Appetit!", "Gute Reise!", "Gute Besserung!", "Viel Erfolg!"], -0.7),
]]

# (matn, qiyinlik, [(savol, variantlar)])
_MATNLAR = [
    ("Tom ist 17 Jahre alt und wohnt in Köln. Er spielt gern Basketball. Sein Hund heißt Max.", -0.8, [
        ("Wie alt ist Tom?", ["17", "7", "70", "18"]),
        ("Was macht Tom gern?", ["Basketball spielen", "schwimmen", "kochen", "malen"]),
        ("Wer ist Max?", ["Toms Hund", "Toms Bruder", "Toms Lehrer", "Toms Freund"])]),
    ("Liebe Anna, ich bin seit Montag in München. Das Wetter ist leider schlecht, aber die Museen sind toll. Am Sonntag komme ich zurück. Deine Eva", -0.4, [
        ("Wer hat die Karte geschrieben?", ["Eva", "Anna", "beide", "der Museumsführer"]),
        ("Was gefällt Eva in München?", ["die Museen", "das Wetter", "das Essen", "das Hotel"]),
        ("Wann fährt Eva nach Hause?", ["am Sonntag", "am Montag", "am Samstag", "heute"])]),
    ("Zahnarztpraxis Dr. Klein: Montag bis Donnerstag 8 bis 17 Uhr, Freitag 8 bis 12 Uhr. Termine nur per Telefon.", 0.0, [
        ("Wann ist die Praxis am Freitag geschlossen?", ["am Nachmittag", "am Vormittag", "den ganzen Tag", "nie"]),
        ("Wie bekommt man einen Termin?", ["Man ruft an.", "Man schreibt eine E-Mail.", "Man kommt vorbei.", "Man braucht keinen Termin."]),
        ("Wer arbeitet in der Praxis?", ["ein Zahnarzt", "ein Friseur", "ein Anwalt", "ein Lehrer"])]),
    ("Früher ist Herr Braun mit dem Auto ins Büro gefahren. Jetzt nimmt er das Fahrrad, denn er will gesund bleiben und Geld sparen.", 0.1, [
        ("Womit fährt Herr Braun jetzt ins Büro?", ["mit dem Fahrrad", "mit dem Auto", "mit dem Bus", "mit dem Zug"]),
        ("Warum fährt er nicht mehr mit dem Auto?", ["Er will etwas für seine Gesundheit tun.", "Sein Auto ist kaputt.", "Er hat kein Büro mehr.", "Er darf nicht fahren."]),
        ("Was will Herr Braun sparen?", ["Geld", "Wasser", "Papier", "Zeit"])]),
    ("In Deutschland trennt man den Müll: Papier kommt in die blaue Tonne, Verpackungen in die gelbe. Glas bringt man zum Container.", 0.3, [
        ("In welche Tonne kommt eine alte Zeitung?", ["in die blaue", "in die gelbe", "in den Glascontainer", "in keine"]),
        ("Wohin bringt man leere Flaschen aus Glas?", ["zum Container", "in die blaue Tonne", "in die gelbe Tonne", "ins Büro"]),
        ("Worum geht es im Text?", ["um das Trennen von Müll", "um neue Farben", "um den Kauf von Papier", "um deutsche Zeitungen"])]),
    ("Der Film beginnt um 20 Uhr und dauert zwei Stunden. Karten kosten 9 Euro, für Schüler 6 Euro.", 0.2, [
        ("Wann endet der Film?", ["um 22 Uhr", "um 21 Uhr", "um 20 Uhr", "um 23 Uhr"]),
        ("Wie viel zahlen zwei Schüler zusammen?", ["12 Euro", "18 Euro", "15 Euro", "6 Euro"]),
        ("Wie viel kostet eine Karte für einen Erwachsenen?", ["9 Euro", "6 Euro", "12 Euro", "20 Euro"])]),
    ("Meine Oma hat kein Handy. Sie schreibt lieber Briefe. Jeden Monat bekomme ich einen, und ich bewahre alle in einer Schachtel auf.", 0.4, [
        ("Wie oft schreibt die Oma?", ["einmal im Monat", "jeden Tag", "jede Woche", "einmal im Jahr"]),
        ("Was macht der Erzähler mit den Briefen?", ["Er sammelt sie.", "Er wirft sie weg.", "Er verkauft sie.", "Er liest sie nicht."]),
        ("Was hat die Oma nicht?", ["ein Handy", "Papier", "Zeit", "eine Schachtel"])]),
    ("Obwohl Sofia Angst vor dem Fliegen hat, ist sie letzte Woche nach Spanien geflogen. Dort hat ihre beste Freundin geheiratet.", 0.6, [
        ("Warum ist Sofia nach Spanien geflogen?", ["wegen einer Hochzeit", "wegen der Arbeit", "um Spanisch zu lernen", "um dort zu wohnen"]),
        ("Wovor hat Sofia Angst?", ["vor dem Fliegen", "vor Hochzeiten", "vor dem Meer", "vor Spanien"]),
        ("Wann war Sofia in Spanien?", ["letzte Woche", "letztes Jahr", "letzten Monat", "gestern"])]),
]

NEMIS_TILI = _GRAMMATIKA + _LEKSIKA + [("O‘qib tushunish", f"{matn}\n\n{savol}", variantlar, d) for matn, d, ls in _MATNLAR for savol, variantlar in ls]
