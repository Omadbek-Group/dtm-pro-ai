"""Milliy sertifikatning yozma qismi (Ona tili va Rus tili 45, Kimyo va Biologiya 41–43) va tillarning Writing topshiriqlari.

Masala: (shart, [(ball, band, javobda izlanadigan yozuvlar «|» bilan)], yechim). Yechim o‘quvchiga faqat ish topshirilgach ochiladi.
"""

ESSE = [
    "Ba’zilar yoshlar maktabni bitirishi bilan ishlashi kerak, deb hisoblaydi. Boshqalar esa avval oliy ma’lumot olish shart, deydi.",
    "Ayrim ota-onalar farzandining kasbini o‘zlari tanlaydi. Boshqalar tanlovni farzandiga qoldiradi.",
    "Kimdir qog‘oz kitob o‘rnini elektron kitob egallashini foydali deb biladi. Kimdir buni kitobxonlikka zarar deb hisoblaydi.",
    "Ba’zilar shaharda yashash qulay, deydi. Boshqalar qishloq hayotini afzal ko‘radi.",
    "Ayrimlar ijtimoiy tarmoqlar odamlarni yaqinlashtiradi, deb o‘ylaydi. Boshqalar ular odamlarni bir-biridan uzoqlashtirdi, deydi.",
    "Ba’zi o‘quvchilar guruh bo‘lib o‘rganishni yoqtiradi. Boshqalar yolg‘iz shug‘ullansa, yaxshiroq o‘rganadi.",
]
ESSE_SHART = ("Shu masala bo‘yicha esse yozing. Ikkala qarashni ham tahlil qiling, o‘z fikringizni bildiring, uni dalil va "
              "misollar bilan asoslang. Kirish, asosiy qism va xulosa bo‘lsin.")

ESSE_RUS = [
    "Одни считают, что после школы нужно сразу поступать в вуз. Другие уверены, что сначала стоит поработать и понять, чего хочешь.",
    "Одни полагают, что электронная книга заменит бумажную. Другие убеждены, что бумажная книга останется навсегда.",
    "Одни говорят, что социальные сети сближают людей. Другие считают, что они делают человека одиноким.",
    "Одни думают, что успех зависит прежде всего от таланта. Другие уверены, что главное — это труд.",
    "Одни считают, что профессию ребёнку помогают выбрать родители. Другие убеждены, что человек должен выбирать её сам.",
    "Одни полагают, что классическая литература устарела. Другие уверены, что она нужна и современному читателю.",
]
ESSE_SHART_RUS = ("Напишите эссе по этой проблеме (200–250 слов). Рассмотрите обе точки зрения, выскажите своё мнение и обоснуйте его доводами "
                  "и примерами из жизни или литературы. В эссе должны быть вступление, основная часть и заключение.")

MASALA = {
    "Kimyo": {
        41: (25, [
            ("250 g 8% li NaOH eritmasi 300 g 9,8% li H₂SO₄ eritmasi bilan aralashtirildi.\na) Reaksiya tenglamasini yozing.\n"
             "b) NaOH ning miqdorini (mol) toping.\nc) H₂SO₄ ning miqdorini (mol) toping.\nd) Hosil bo‘lgan Na₂SO₄ massasini toping.\n"
             "e) Oxirgi eritmadagi Na₂SO₄ ning massa ulushini toping.",
             [(5, "a) tenglama", "2naoh+h2so4"), (5, "b) 0,5 mol", "0.5mol|0.5"), (5, "c) 0,3 mol", "0.3mol|0.3"),
              (5, "d) 35,5 g", "35.5"), (5, "e) 6,45%", "6.45|6.5%|6.46")],
             "a) 2NaOH + H₂SO₄ → Na₂SO₄ + 2H₂O\nb) m = 250·0,08 = 20 g; n = 20/40 = 0,5 mol\nc) m = 300·0,098 = 29,4 g; n = 29,4/98 = 0,3 mol\n"
             "d) NaOH kam, n(Na₂SO₄) = 0,25 mol; m = 0,25·142 = 35,5 g\ne) ω = 35,5/550 = 6,45%"),
            ("Hajmi 2 l bo‘lgan idishga 4 mol N₂ va 8 mol H₂ solindi. N₂ + 3H₂ ⇌ 2NH₃ muvozanat qaror topganda 4 mol NH₃ hosil bo‘ldi.\n"
             "a) Sarflangan H₂ miqdorini toping.\nb) Muvozanatda qolgan N₂ miqdorini toping.\nc) NH₃ ning muvozanat konsentratsiyasini toping.\n"
             "d) Muvozanat konstantasi ifodasini yozing va qiymatini hisoblang.\ne) H₂ ning necha foizi reaksiyaga kirishganini toping.",
             [(5, "a) 6 mol", "6mol|=6"), (5, "b) 2 mol", "2mol"), (5, "c) 2 mol/l", "2mol/l|=2m"), (5, "d) K = 4", "k=4|=4"), (5, "e) 75%", "75%|75")],
             "a) n(H₂) = 4·3/2 = 6 mol\nb) n(N₂) = 4 − 2 = 2 mol, n(H₂) = 8 − 6 = 2 mol\nc) [NH₃] = 4/2 = 2 mol/l; [N₂] = [H₂] = 1 mol/l\n"
             "d) K = [NH₃]²/([N₂][H₂]³) = 4/1 = 4\ne) 6/8 = 75%"),
            ("160 ml 20% li NaOH eritmasiga (zichligi 1,25 g/ml) 4,48 l (n.sh.) CO₂ yuttirildi.\na) NaOH eritmasining massasini toping.\n"
             "b) NaOH miqdorini (mol) toping.\nc) CO₂ miqdorini (mol) toping.\nd) Reaksiya tenglamasini yozing.\ne) Hosil bo‘lgan tuz massasini toping.",
             [(5, "a) 200 g", "200g|=200"), (5, "b) 1 mol", "1mol"), (5, "c) 0,2 mol", "0.2mol|=0.2"), (5, "d) tenglama", "2naoh+co2|co2+2naoh"),
              (5, "e) 21,2 g", "21.2")],
             "a) m = 160·1,25 = 200 g\nb) m(NaOH) = 200·0,2 = 40 g; n = 40/40 = 1 mol\nc) n(CO₂) = 4,48/22,4 = 0,2 mol\n"
             "d) NaOH mo‘l, shuning uchun o‘rta tuz hosil bo‘ladi: 2NaOH + CO₂ → Na₂CO₃ + H₂O\ne) n(Na₂CO₃) = 0,2 mol; m = 0,2·106 = 21,2 g"),
            ("320 g 10% li CuSO₄ eritmasiga 80 g 20% li NaOH eritmasi qo‘shildi. Cho‘kma ajratib olinib, o‘zgarmas massagacha qizdirildi.\n"
             "a) CuSO₄ miqdorini (mol) toping.\nb) NaOH miqdorini (mol) toping.\nc) Eritmada boradigan reaksiya tenglamasini yozing.\n"
             "d) Cho‘kma massasini toping.\ne) Qizdirilgandan keyin qolgan qattiq modda massasini toping.",
             [(5, "a) 0,2 mol", "0.2mol|=0.2"), (5, "b) 0,4 mol", "0.4mol|=0.4"), (5, "c) tenglama", "cuso4+2naoh|2naoh+cuso4"), (5, "d) 19,6 g", "19.6"),
              (5, "e) 16 g", "16g|=16")],
             "a) m = 320·0,1 = 32 g; n = 32/160 = 0,2 mol\nb) m = 80·0,2 = 16 g; n = 16/40 = 0,4 mol\nc) CuSO₄ + 2NaOH → Cu(OH)₂ + Na₂SO₄\n"
             "d) n(Cu(OH)₂) = 0,2 mol; m = 0,2·98 = 19,6 g\ne) Cu(OH)₂ → CuO + H₂O; m(CuO) = 0,2·80 = 16 g"),
        ]),
        42: (25, [
            ("4,6 g organik modda yondirilganda 8,8 g CO₂ va 5,4 g H₂O hosil bo‘ldi. Modda bug‘ining vodorodga nisbatan zichligi 23.\n"
             "a) Uglerod miqdorini (mol) toping.\nb) Vodorod atomlari miqdorini (mol) toping.\nc) Molekulyar formulasini aniqlang.\n"
             "d) Modda natriy bilan reaksiyaga kirishadi. Tuzilish formulasini va nomini yozing.\ne) 4,6 g modda natriy bilan necha litr (n.sh.) H₂ ajratadi?",
             [(5, "a) 0,2 mol C", "0.2mol|0.2"), (5, "b) 0,6 mol H", "0.6mol|0.6"), (5, "c) C₂H₆O", "c2h6o|c2h5oh"),
              (5, "d) etanol", "etanol|etilspirt"), (5, "e) 1,12 l", "1.12")],
             "a) n(C) = 8,8/44 = 0,2 mol\nb) n(H) = 2·5,4/18 = 0,6 mol\nc) m(O) = 4,6 − 2,4 − 0,6 = 1,6 g, 0,1 mol; C:H:O = 2:6:1; M = 46 → C₂H₆O\n"
             "d) CH₃–CH₂–OH, etanol\ne) 2C₂H₅OH + 2Na → 2C₂H₅ONa + H₂; n(H₂) = 0,05 mol; V = 1,12 l"),
            ("Etilen va metanning 11,2 l (n.sh.) aralashmasi bromli suvdan o‘tkazilganda 32 g brom birikdi.\na) Reaksiya tenglamasini yozing.\n"
             "b) Etilen miqdorini (mol) toping.\nc) Etilenning hajmiy ulushini toping.\nd) Metan miqdorini (mol) toping.\n"
             "e) Shu aralashmani to‘liq yondirish uchun necha litr (n.sh.) O₂ kerak?",
             [(5, "a) tenglama", "c2h4+br2|ch2=ch2+br2"), (5, "b) 0,2 mol", "0.2mol|0.2"), (5, "c) 40%", "40%|0.4"),
              (5, "d) 0,3 mol", "0.3mol|0.3"), (5, "e) 26,88 l", "26.88")],
             "a) C₂H₄ + Br₂ → C₂H₄Br₂ (metan reaksiyaga kirishmaydi)\nb) n(Br₂) = 32/160 = 0,2 mol, n(C₂H₄) = 0,2 mol\n"
             "c) jami 0,5 mol; φ = 0,2/0,5 = 40%\nd) 0,5 − 0,2 = 0,3 mol\ne) C₂H₄ ga 0,6 mol, CH₄ ga 0,6 mol O₂; jami 1,2 mol; V = 26,88 l"),
            ("12 g to‘yingan bir atomli spirt (M = 60 g/mol) to‘liq yondirilganda 13,44 l (n.sh.) CO₂ hosil bo‘ldi.\na) CO₂ miqdorini (mol) toping.\n"
             "b) Spirt molekulasida nechta uglerod atomi bor?\nc) Spirtning molekulyar formulasini yozing.\nd) Shu tarkibli nechta izomer spirt bor?\n"
             "e) Yonishga necha litr (n.sh.) O₂ sarflangan?",
             [(5, "a) 0,6 mol", "0.6mol|=0.6"), (5, "b) 3 ta", "3ta|=3"), (5, "c) C₃H₈O", "c3h8o|c3h7oh"), (5, "d) 2 ta", "2ta"), (5, "e) 20,16 l", "20.16")],
             "a) n(CO₂) = 13,44/22,4 = 0,6 mol\nb) n(spirt) = 12/60 = 0,2 mol; 0,6/0,2 = 3\nc) C₃H₇OH (C₃H₈O)\n"
             "d) 2 ta: propanol-1 va propanol-2\ne) 2C₃H₈O + 9O₂ → 6CO₂ + 8H₂O; n(O₂) = 0,2·4,5 = 0,9 mol; V = 20,16 l"),
            ("90 g glyukoza spirtli bijg‘ishga uchradi. Reaksiya unumi 80%.\na) Glyukoza miqdorini (mol) toping.\nb) Bijg‘ish tenglamasini yozing.\n"
             "c) Hosil bo‘lgan etanol miqdorini (mol) toping.\nd) Etanol massasini toping.\ne) Ajralgan CO₂ hajmini (n.sh.) toping.",
             [(5, "a) 0,5 mol", "0.5mol|=0.5"), (5, "b) tenglama", "2c2h5oh+2co2|2c2h6o+2co2|2co2+2c2h5oh"), (5, "c) 0,8 mol", "0.8mol|=0.8"),
              (5, "d) 36,8 g", "36.8"), (5, "e) 17,92 l", "17.92")],
             "a) n = 90/180 = 0,5 mol\nb) C₆H₁₂O₆ → 2C₂H₅OH + 2CO₂\nc) nazariy 1 mol, amalda 1·80% = 0,8 mol\nd) m = 0,8·46 = 36,8 g\n"
             "e) n(CO₂) = 0,8 mol; V = 0,8·22,4 = 17,92 l"),
        ]),
        43: (25, [
            ("12 g mis va temir aralashmasiga mo‘l xlorid kislota ta’sir ettirilganda 2,24 l (n.sh.) gaz ajraldi.\na) Reaksiya tenglamasini yozing.\n"
             "b) Temir massasini toping.\nc) Mis massasini toping.\nd) Misning massa ulushini toping.\n"
             "e) Qolgan metall konsentrlangan H₂SO₄ da eritilsa, qanday gaz va necha mol ajraladi?",
             [(5, "a) tenglama", "fe+2hcl"), (5, "b) 5,6 g", "5.6"), (5, "c) 6,4 g", "6.4"), (5, "d) 53,3%", "53.3|53%"), (5, "e) 0,1 mol SO₂", "so2")],
             "a) Fe + 2HCl → FeCl₂ + H₂ (mis reaksiyaga kirishmaydi)\nb) n(H₂) = 0,1 mol; m(Fe) = 5,6 g\nc) 12 − 5,6 = 6,4 g\n"
             "d) 6,4/12 = 53,3%\ne) Cu + 2H₂SO₄ → CuSO₄ + SO₂ + 2H₂O; 0,1 mol SO₂"),
            ("27,4 g natriy karbonat va natriy gidrokarbonat aralashmasi o‘zgarmas massagacha qizdirilganda 2,24 l (n.sh.) CO₂ ajraldi.\n"
             "a) Reaksiya tenglamasini yozing.\nb) NaHCO₃ massasini toping.\nc) Boshlang‘ich Na₂CO₃ massasini toping.\n"
             "d) NaHCO₃ ning massa ulushini toping.\ne) Qizdirilgandan keyin qolgan qattiq qoldiq massasini toping.",
             [(5, "a) tenglama", "2nahco3"), (5, "b) 16,8 g", "16.8"), (5, "c) 10,6 g", "10.6"), (5, "d) 61,3%", "61.3|61%"), (5, "e) 21,2 g", "21.2")],
             "a) 2NaHCO₃ → Na₂CO₃ + CO₂ + H₂O\nb) n(CO₂) = 0,1 mol; n(NaHCO₃) = 0,2 mol; m = 16,8 g\nc) 27,4 − 16,8 = 10,6 g\n"
             "d) 16,8/27,4 = 61,3%\ne) 10,6 + 0,1·106 = 21,2 g"),
            ("7,8 g alyuminiy va magniy aralashmasi mo‘l xlorid kislotada eritilganda 8,96 l (n.sh.) H₂ ajraldi.\na) H₂ miqdorini (mol) toping.\n"
             "b) Alyuminiy massasini toping.\nc) Magniy massasini toping.\nd) Alyuminiyning massa ulushini toping.\n"
             "e) Shu aralashma mo‘l NaOH eritmasi bilan necha litr (n.sh.) H₂ ajratadi?",
             [(5, "a) 0,4 mol", "0.4mol|=0.4"), (5, "b) 5,4 g", "5.4"), (5, "c) 2,4 g", "2.4"), (5, "d) 69,2%", "69.2|69%"), (5, "e) 6,72 l", "6.72")],
             "a) n(H₂) = 8,96/22,4 = 0,4 mol\nb) 27x + 24y = 7,8 va 1,5x + y = 0,4; x = 0,2 mol, y = 0,1 mol; m(Al) = 0,2·27 = 5,4 g\n"
             "c) m(Mg) = 0,1·24 = 2,4 g\nd) 5,4/7,8 = 69,2%\ne) NaOH bilan faqat alyuminiy reaksiyaga kirishadi: n(H₂) = 0,3 mol; V = 6,72 l"),
            ("Massasi 100 g bo‘lgan temir plastinka CuSO₄ eritmasiga tushirildi. Bir ozdan keyin plastinka massasi 101,6 g bo‘ldi (ajralgan mis plastinkada qolgan).\n"
             "a) Reaksiya tenglamasini yozing.\nb) 1 mol temir reaksiyaga kirishsa, plastinka massasi necha grammga ortadi?\nc) Reaksiyaga kirishgan temir miqdorini (mol) toping.\n"
             "d) Plastinkada qancha mis ajralgan?\ne) Sarflangan CuSO₄ massasini toping.",
             [(5, "a) tenglama", "fe+cuso4|cuso4+fe"), (5, "b) 8 g", "8g|=8"), (5, "c) 0,2 mol", "0.2mol|=0.2"), (5, "d) 12,8 g", "12.8"), (5, "e) 32 g", "32g|=32")],
             "a) Fe + CuSO₄ → FeSO₄ + Cu\nb) 64 − 56 = 8 g\nc) 1,6/8 = 0,2 mol\nd) m(Cu) = 0,2·64 = 12,8 g\ne) m(CuSO₄) = 0,2·160 = 32 g"),
        ]),
    },
    "Biologiya": {
        41: (30, [
            ("Oqsil molekulasi 250 ta aminokislotadan iborat (stop-kodon va intronlar hisobga olinmasin).\na) i-RNKning kodlovchi qismida nechta nukleotid bor?\n"
             "b) Genning ikki zanjirida jami nechta nukleotid bor?\nc) Gen uzunligini toping (bitta juft 0,34 nm).\n"
             "d) Genda adenin 20% bo‘lsa, guanin nechta?\ne) Zanjirlar orasidagi vodorod bog‘lar sonini toping.",
             [(6, "a) 750", "750"), (6, "b) 1500", "1500"), (6, "c) 255 nm", "255"), (6, "d) 450", "450"), (6, "e) 1950", "1950")],
             "a) 250·3 = 750\nb) 750·2 = 1500\nc) 750·0,34 = 255 nm\nd) G = 30%: 1500·0,3 = 450\ne) A = T = 300, G = S = 450: 300·2 + 450·3 = 1950"),
            ("Mushak to‘qimasida 5 mol glyukoza parchalandi. Shundan 2 moli to‘liq (kislorodli), qolgani chala (kislorodsiz) parchalandi. "
             "Maktab darsligidagi hisobdan foydalaning (38 va 2 mol ATF).\na) Necha mol glyukoza chala parchalangan?\nb) To‘liq parchalanishdan necha mol ATF hosil bo‘lgan?\n"
             "c) Chala parchalanishdan necha mol ATF hosil bo‘lgan?\nd) Jami necha mol ATF hosil bo‘lgan?\ne) Necha mol CO₂ ajralgan?",
             [(6, "a) 3 mol", "3mol|=3"), (6, "b) 76 mol", "76"), (6, "c) 6 mol", "6mol|=6"), (6, "d) 82 mol", "82"), (6, "e) 12 mol", "12")],
             "a) 5 − 2 = 3 mol\nb) 2·38 = 76 mol\nc) 3·2 = 6 mol\nd) 76 + 6 = 82 mol\ne) 2·6 = 12 mol (mushakda chala parchalanishda CO₂ ajralmaydi)"),
            ("Ikki zanjirli gen bo‘lagi 1200 ta nukleotiddan iborat, ularning 30% i adenin.\na) Adenin nukleotidlari nechta?\nb) Guanin nukleotidlari nechta?\n"
             "c) Bo‘lakning uzunligini toping (bitta juft 0,34 nm).\nd) Zanjirlar orasidagi vodorod bog‘lar sonini toping.\n"
             "e) Shu bo‘lak nechta aminokislotani kodlaydi (stop-kodon va intronlar hisobga olinmasin)?",
             [(6, "a) 360", "360"), (6, "b) 240", "240"), (6, "c) 204 nm", "204"), (6, "d) 1440", "1440"), (6, "e) 200", "200")],
             "a) 1200·0,3 = 360\nb) G = 50% − 30% = 20%; 1200·0,2 = 240\nc) 600 juft; 600·0,34 = 204 nm\nd) 360·2 + 240·3 = 1440\ne) 600/3 = 200"),
            ("Mushakda 720 g glyukoza parchalandi, shundan 1 moli kislorodsiz (sut kislotagacha), qolgani to‘liq parchalandi. M(glyukoza) = 180 g/mol; "
             "maktab darsligidagi 2 va 38 mol ATF hisobidan foydalaning.\na) Jami necha mol glyukoza parchalangan?\nb) Necha mol glyukoza to‘liq parchalangan?\n"
             "c) Jami necha mol ATF hosil bo‘lgan?\nd) Necha mol CO₂ ajralgan?\ne) Necha litr (n.sh.) O₂ sarflangan?",
             [(6, "a) 4 mol", "4mol|=4"), (6, "b) 3 mol", "3mol|=3"), (6, "c) 116 mol", "116"), (6, "d) 18 mol", "18mol|=18"), (6, "e) 403,2 l", "403.2")],
             "a) 720/180 = 4 mol\nb) 4 − 1 = 3 mol\nc) 3·38 + 1·2 = 116 mol\nd) 3·6 = 18 mol\ne) n(O₂) = 3·6 = 18 mol; V = 18·22,4 = 403,2 l"),
        ]),
        42: (35, [
            ("Pomidorda qizil rang (A) sariq rangdan (a), baland poya (B) past poyadan (b) ustun. Genlar mustaqil taqsimlanadi. "
             "Ikkita digeterozigotali o‘simlik chatishtirilib, 320 ta avlod olindi.\na) Ota-onaning gametalarini yozing.\nb) Avloddagi fenotiplar nisbatini yozing.\n"
             "c) Nechta o‘simlik qizil va baland bo‘ladi?\nd) Nechta o‘simlik sariq va past bo‘ladi?\ne) Nechta o‘simlik digeterozigotali bo‘ladi?",
             [(7, "a) AB, Ab, aB, ab", "ab.ab.ab.ab|ab,ab,ab,ab|ab;ab;ab;ab|abababab"), (7, "b) 9:3:3:1", "9:3:3:1"), (7, "c) 180", "180"),
              (7, "d) 20", "20"), (7, "e) 80", "80")],
             "a) AB, Ab, aB, ab\nb) 9:3:3:1\nc) 320·9/16 = 180\nd) 320·1/16 = 20\ne) 320·4/16 = 80 (AaBb)"),
            ("Gemofiliya X xromosomadagi retsessiv gen (h) bilan irsiylanadi. Ota sog‘lom, ona sog‘lom, lekin kasallik genini tashuvchi.\n"
             "a) Onaning genotipini yozing.\nb) Otaning genotipini yozing.\nc) Oilada kasal farzand tug‘ilish ehtimolini toping.\n"
             "d) O‘g‘illar orasida kasallik ehtimolini toping.\ne) Qizlar orasida kasallik ehtimolini toping.",
             [(7, "a) XᴴXʰ", "xhxh"), (7, "b) XᴴY", "xhy"), (7, "c) 25%", "25%|1/4|0.25"), (7, "d) 50%", "50%|1/2|0.5"), (7, "e) 0%", "0%|=0|nol")],
             "a) XᴴXʰ\nb) XᴴY\nc) 25% (XʰY)\nd) 50%\ne) 0%, chunki har bir qiz otadan sog‘lom Xᴴ oladi"),
            ("Drozofilada A va B genlari bitta xromosomada joylashgan, ular orasidagi masofa 20 morganida. AB//ab genotipli urg‘ochi ab//ab genotipli erkak bilan chatishtirilib, "
             "1000 ta avlod olindi.\na) Urg‘ochida krossover gametalar jami necha foiz?\nb) AB gametalar necha foiz?\nc) Avlodda AaBb genotiplilar nechta?\n"
             "d) Avlodda krossover organizmlar jami nechta?\ne) Krossingover bo‘lmaganda AaBb genotiplilar nechta bo‘lardi?",
             [(7, "a) 20%", "20%"), (7, "b) 40%", "40%"), (7, "c) 400", "400"), (7, "d) 200", "200"), (7, "e) 500", "500")],
             "a) masofa 20 morganida, demak 20%\nb) nokrossover gametalar 80%: AB 40%, ab 40%\nc) 1000·0,4 = 400\nd) 1000·0,2 = 200 (Aabb va aaBb)\ne) 1000/2 = 500"),
            ("Albinizm autosomada joylashgan retsessiv gen (a) bilan irsiylanadi. Ota ham, ona ham sog‘lom, lekin ikkalasi kasallik genini tashiydi.\n"
             "a) Farzand albinos bo‘lish ehtimolini toping.\nb) Farzand Aa genotipli bo‘lish ehtimolini toping.\nc) Farzand sog‘lom tug‘ilish ehtimolini toping.\n"
             "d) Sog‘lom tug‘ilgan farzandning tashuvchi bo‘lish ehtimolini toping.\ne) Ikki farzandning ikkalasi ham albinos bo‘lish ehtimolini toping.",
             [(7, "a) 25%", "25%|1/4|0.25"), (7, "b) 50%", "50%|1/2|0.5"), (7, "c) 75%", "75%|3/4|0.75"), (7, "d) 2/3", "2/3|66.7|67%"), (7, "e) 1/16", "1/16|6.25")],
             "a) Aa × Aa → AA : 2Aa : aa; albinos 25%\nb) 50%\nc) 75%\nd) sog‘lomlar AA va 2Aa, tashuvchilar 2/3\ne) 1/4·1/4 = 1/16"),
        ]),
        43: (10, [
            ("Ko‘ldagi oziq zanjiri: fitoplankton → zooplankton → mayda baliq → yirtqich baliq. Fitoplankton biomassasi 20 000 kg. 10 foiz qoidasidan foydalaning.\n"
             "a) Zooplankton biomassasini toping.\nb) Yirtqich baliq biomassasini toping.",
             [(5, "a) 2000 kg", "2000"), (5, "b) 20 kg", "20kg|=20")],
             "a) 20 000·0,1 = 2000 kg\nb) 2000 → 200 → 20 kg"),
            ("Yil boshida populyatsiyada 400 ta quyon bor edi. Yil davomida 150 tasi tug‘ildi, 90 tasi nobud bo‘ldi, 10 tasi ko‘chib keldi, 20 tasi ko‘chib ketdi.\n"
             "a) Yil oxiridagi populyatsiya sonini toping.\nb) Yillik o‘sish necha foiz?",
             [(5, "a) 450", "450"), (5, "b) 12,5%", "12.5")],
             "a) 400 + 150 − 90 + 10 − 20 = 450\nb) 50/400 = 12,5%"),
            ("Oziq zanjiri: o‘t → chigirtka → qurbaqa → ilon. 10 foiz qoidasidan foydalaning.\na) Ilon massasi 5 kg ga ortishi uchun necha kilogramm o‘t kerak?\n"
             "b) Shunda necha kilogramm chigirtka yeyilgan bo‘ladi?",
             [(5, "a) 5000 kg", "5000"), (5, "b) 500 kg", "500")],
             "a) 5·10·10·10 = 5000 kg\nb) 5000·0,1 = 500 kg"),
            ("200 gektar dalada 600 ta dala sichqoni yashaydi. Qishda ularning 20% i nobud bo‘ldi.\na) Qishgacha populyatsiya zichligi (1 gektarga nechta) qancha edi?\n"
             "b) Qishdan keyin populyatsiya zichligi qancha bo‘ldi?",
             [(5, "a) 3 ta", "3ta|=3"), (5, "b) 2,4 ta", "2.4")],
             "a) 600/200 = 3 ta\nb) qolgani 600·0,8 = 480 ta; 480/200 = 2,4 ta"),
        ]),
    },
}

# Til: ([vaziyat, 1.1, 1.2], insho mavzulari, ko‘rsatmalar, sarlavhalar, eng kam hajm)
TILLAR = {
    "Nemis tili": {
        "titles": ("Aufgabe 1.1", "Aufgabe 1.2", "Aufgabe 2"), "min": (50, 120, 180),
        "ends": ("Schreiben Sie ca. 50 Wörter.", "Schreiben Sie 120–150 Wörter.", "Schreiben Sie einen Forumsbeitrag mit 180–200 Wörtern."),
        "situations": [
            ("Ihr Sportverein teilt mit, dass die Schwimmhalle wegen Reparaturen sechs Monate geschlossen bleibt.",
             "Schreiben Sie eine E-Mail an einen Freund / eine Freundin aus dem Verein. Was ist passiert, wie finden Sie das und was machen Sie stattdessen?",
             "Schreiben Sie eine E-Mail an die Leitung des Vereins. Erklären Sie, welche Folgen die Schließung für Sie hat, und machen Sie Vorschläge für die Mitglieder."),
            ("Ihre Universität organisiert im nächsten Monat ein internationales Kulturfest und sucht Helfer.",
             "Schreiben Sie eine E-Mail an einen Freund / eine Freundin. Erzählen Sie von dem Fest und laden Sie ihn / sie ein mitzumachen.",
             "Schreiben Sie eine E-Mail an die Organisatorin. Wobei möchten Sie helfen, welche Erfahrung haben Sie und welche Fragen haben Sie noch?"),
            ("Sie haben im Internet Kopfhörer gekauft. Nach einer Woche waren sie kaputt.",
             "Schreiben Sie eine E-Mail an den Freund, der Ihnen das Geschäft empfohlen hat. Was ist passiert und wie fühlen Sie sich?",
             "Schreiben Sie eine E-Mail an den Kundenservice. Beschreiben Sie das Problem und sagen Sie, welche Lösung Sie erwarten."),
            ("Die Stadtbibliothek schließt ab sofort schon um 17 Uhr.",
             "Schreiben Sie eine E-Mail an eine Freundin, die auch dort lernt. Informieren Sie sie und schlagen Sie einen anderen Lernort vor.",
             "Schreiben Sie eine E-Mail an die Leitung der Bibliothek. Erklären Sie das Problem für Studierende und schlagen Sie eine Lösung vor.")],
        "essays": [
            "In einem Online-Forum wird diskutiert: „Sollten junge Leute vor dem Studium ein Jahr arbeiten oder reisen?“ Nennen Sie Vor- und Nachteile und sagen Sie Ihre Meinung.",
            "In einem Online-Forum wird diskutiert: „Einkaufen im Internet oder im Geschäft?“ Vergleichen Sie beide Möglichkeiten und begründen Sie Ihre Meinung.",
            "In einem Online-Forum wird diskutiert: „Sollten Handys in der Schule verboten werden?“ Nennen Sie Argumente dafür und dagegen und Ihre eigene Meinung.",
            "In einem Online-Forum wird diskutiert: „Leben in der Stadt oder auf dem Land?“ Vergleichen Sie und begründen Sie, was Sie besser finden."],
    },
    "Xitoy tili": {
        "titles": ("写作 1.1", "写作 1.2", "写作 2"), "min": (80, 200, 300),
        "ends": ("请写80字左右。", "请写200字左右。", "请写300字左右。"),
        "situations": [
            ("你参加的运动俱乐部通知大家：游泳馆要修理，关门六个月。",
             "请给一起游泳的朋友写一封信，告诉他这个消息、你的感受和你打算怎么办。",
             "请给俱乐部经理写一封信，说明这件事对你的影响，并提出你的建议。"),
            ("你的大学下个月要举办国际文化节，正在找志愿者。",
             "请给朋友写一封信，介绍这个活动，并请他和你一起参加。",
             "请给活动的负责人写一封信，说明你想做什么工作、你有什么经验，并问清楚有关的情况。"),
            ("你在网上买了一副耳机，用了一个星期就坏了。",
             "请给推荐这家网店的朋友写一封信，告诉他发生了什么事、你的心情怎么样。",
             "请给客服写一封信，说明耳机的问题，并说明你希望他们怎么解决。"),
            ("市图书馆决定每天下午五点就关门。",
             "请给常常和你一起学习的朋友写一封信，告诉他这个变化，并建议一个新的学习地点。",
             "请给图书馆馆长写一封信，说明这个决定给学生带来的困难，并提出解决办法。")],
        "essays": [
            "网上论坛正在讨论：年轻人上大学以前，应不应该先工作或者旅行一年？请说明好处和坏处，并谈谈你的看法。",
            "网上论坛正在讨论：网上购物好，还是去商店买东西好？请进行比较，并说明你的看法。",
            "网上论坛正在讨论：学校应不应该禁止学生用手机？请说明两方面的理由，并谈谈你的看法。",
            "网上论坛正在讨论：住在城市好，还是住在农村好？请进行比较，并说明你的看法。"],
    },
    "Turk tili": {
        "titles": ("Görev 1.1", "Görev 1.2", "Görev 2"), "min": (50, 120, 180),
        "ends": ("Yaklaşık 50 kelime yazınız.", "120–150 kelime yazınız.", "180–200 kelimelik bir forum yazısı yazınız."),
        "situations": [
            ("Üyesi olduğunuz spor kulübü, yüzme havuzunun onarım nedeniyle altı ay kapalı kalacağını duyurdu.",
             "Kulüpten bir arkadaşınıza e-posta yazınız. Ne olduğunu, ne hissettiğinizi ve bu sürede ne yapacağınızı anlatınız.",
             "Kulüp müdürüne e-posta yazınız. Bu durumun sizi nasıl etkilediğini açıklayınız ve üyeler için öneriler sununuz."),
            ("Üniversiteniz gelecek ay uluslararası bir kültür şenliği düzenliyor ve gönüllüler arıyor.",
             "Bir arkadaşınıza e-posta yazınız. Şenliği anlatınız ve onu birlikte katılmaya davet ediniz.",
             "Şenliğin sorumlusuna e-posta yazınız. Hangi işte yardım etmek istediğinizi ve deneyiminizi yazınız, merak ettiklerinizi sorunuz."),
            ("İnternetten bir kulaklık aldınız. Bir hafta sonra bozuldu.",
             "Size bu mağazayı öneren arkadaşınıza e-posta yazınız. Ne olduğunu ve ne hissettiğinizi anlatınız.",
             "Müşteri hizmetlerine e-posta yazınız. Sorunu açıklayınız ve nasıl bir çözüm beklediğinizi yazınız."),
            ("Şehir kütüphanesi bundan sonra saat 17.00’de kapanacak.",
             "Orada birlikte ders çalıştığınız arkadaşınıza e-posta yazınız. Bu değişikliği haber veriniz ve başka bir yer öneriniz.",
             "Kütüphane müdürüne e-posta yazınız. Bu kararın öğrenciler için doğurduğu sorunu açıklayınız ve bir çözüm öneriniz.")],
        "essays": [
            "Bir internet forumunda şu konu tartışılıyor: “Gençler üniversiteden önce bir yıl çalışmalı ya da gezmeli mi?” Olumlu ve olumsuz yönlerini yazınız, kendi görüşünüzü belirtiniz.",
            "Bir internet forumunda şu konu tartışılıyor: “Alışverişi internetten mi, mağazadan mı yapmalı?” İki seçeneği karşılaştırınız ve görüşünüzü gerekçeleriyle açıklayınız.",
            "Bir internet forumunda şu konu tartışılıyor: “Okullarda telefon yasaklanmalı mı?” Lehte ve aleyhte görüşleri ve kendi düşüncenizi yazınız.",
            "Bir internet forumunda şu konu tartışılıyor: “Şehirde mi, köyde mi yaşamak daha iyi?” Karşılaştırınız ve hangisini neden tercih ettiğinizi açıklayınız."],
    },
    "Arab tili": {
        "titles": ("المهمة 1.1", "المهمة 1.2", "المهمة 2"), "min": (50, 120, 180),
        "ends": ("اكتب نحو 50 كلمة.", "اكتب من 120 إلى 150 كلمة.", "اكتب مشاركة في المنتدى من 180 إلى 200 كلمة."),
        "situations": [
            ("أعلن النادي الرياضي الذي تشترك فيه أن المسبح سيغلق ستة أشهر بسبب الصيانة.",
             "اكتب رسالة إلى صديق من النادي. ماذا حدث؟ وما شعورك؟ وماذا ستفعل في هذه المدة؟",
             "اكتب رسالة إلى مدير النادي. اشرح كيف يؤثر الإغلاق فيك، وقدم اقتراحات للأعضاء."),
            ("تنظم جامعتك في الشهر القادم مهرجانًا ثقافيًّا دوليًّا وتبحث عن متطوعين.",
             "اكتب رسالة إلى صديق. حدثه عن المهرجان وادعه إلى المشاركة معك.",
             "اكتب رسالة إلى مسؤولة المهرجان. في أي عمل تريد أن تساعد؟ وما خبرتك؟ واسأل عما تريد معرفته."),
            ("اشتريت سماعات عبر الإنترنت، وبعد أسبوع تعطلت.",
             "اكتب رسالة إلى الصديق الذي نصحك بهذا المتجر. ماذا حدث؟ وما شعورك؟",
             "اكتب رسالة إلى خدمة الزبائن. صف المشكلة واذكر الحل الذي تنتظره."),
            ("قررت مكتبة المدينة أن تغلق أبوابها في الساعة الخامسة مساءً.",
             "اكتب رسالة إلى صديق يدرس معك هناك. أخبره بالتغيير واقترح مكانًا آخر للدراسة.",
             "اكتب رسالة إلى مدير المكتبة. اشرح المشكلة التي يسببها القرار للطلاب واقترح حلًّا.")],
        "essays": [
            "يناقش أعضاء منتدى على الإنترنت هذا السؤال: «هل ينبغي للشباب أن يعملوا أو يسافروا سنة قبل الجامعة؟» اذكر المزايا والعيوب وبين رأيك.",
            "يناقش أعضاء منتدى على الإنترنت هذا السؤال: «أيهما أفضل: التسوق عبر الإنترنت أم في المتاجر؟» قارن بينهما وعلل رأيك.",
            "يناقش أعضاء منتدى على الإنترنت هذا السؤال: «هل يجب منع الهواتف في المدارس؟» اذكر الحجج المؤيدة والمعارضة وبين رأيك.",
            "يناقش أعضاء منتدى على الإنترنت هذا السؤال: «أيهما أفضل: الحياة في المدينة أم في القرية؟» قارن بينهما وعلل اختيارك."],
    },
}
