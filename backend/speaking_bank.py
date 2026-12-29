"""Speaking imtihoni savollari (Multilevel, yangi format). Rasm o‘rnida — belgi va o‘zbekcha izoh."""


def _p(emoji: str, about: str) -> dict:
    return {"emoji": emoji, "about": about}


BANK = {
    "en": {
        "1.1": [
            "Please tell me about your best friend.", "What do you like to do in your free time?",
            "Tell me about the place where you live.", "What do you usually do on Sundays?",
            "Tell me about your family.", "What is your favourite food and why?",
            "What kind of music do you enjoy?", "Tell me about your school or your job.",
            "What is your favourite season and why?", "How do you usually get to school or work?",
            "Tell me about a film you liked.", "What do you do to stay healthy?"],
        "1.2": [
            {"pictures": [_p("🚗🛣️", "Erkak kishi mashina haydayapti"), _p("🚶‍♀️🚦🚶", "Odamlar piyoda ko‘chadan o‘tyapti")],
             "questions": ["What do you see in these pictures?", "What are some advantages of walking over driving?",
                           "Why do some people prefer having a car of their own?"]},
            {"pictures": [_p("👩‍🍳🍲", "Oila uyda ovqat pishiryapti"), _p("🍽️🧑‍🤝‍🧑", "Do‘stlar restoranda ovqatlanyapti")],
             "questions": ["What do you see in these pictures?", "What are the benefits of cooking at home?",
                           "Why do some people like eating out?"]},
            {"pictures": [_p("📚🏛️", "Talaba kutubxonada kitob o‘qiyapti"), _p("💻🏠", "Talaba uyda noutbukda o‘qiyapti")],
             "questions": ["What do you see in these pictures?", "What are the advantages of studying online?",
                           "Why do some students still prefer libraries?"]},
            {"pictures": [_p("🏙️🚇", "Katta shahar, odam ko‘p"), _p("🏡🐄", "Tinch qishloq, dala va hayvonlar")],
             "questions": ["What do you see in these pictures?", "What are some advantages of living in a village?",
                           "Why do many young people move to big cities?"]},
            {"pictures": [_p("🛍️🏬", "Odamlar do‘konda kiyim tanlayapti"), _p("📱📦", "Ayol telefonda onlayn xarid qilyapti")],
             "questions": ["What do you see in these pictures?", "What are the disadvantages of online shopping?",
                           "Why do some people enjoy going to shops?"]},
        ],
        "2": [
            {"picture": _p("🧭🤔", "Tanlov va qaror"), "questions": [
                "Tell me about an important decision you have made.", "How has this decision influenced your life?",
                "What factors affect the decisions people make?"]},
            {"picture": _p("🏆🙌", "Muvaffaqiyat"), "questions": [
                "Tell me about a success you are proud of.", "What helped you to achieve it?",
                "How can failure help people to become successful?"]},
            {"picture": _p("👩‍🏫✨", "Ustoz va namuna"), "questions": [
                "Tell me about a person who has influenced you.", "What did you learn from this person?",
                "Why do young people need role models?"]},
            {"picture": _p("⏰📋", "Vaqtni boshqarish"), "questions": [
                "Tell me about a time when you were very busy.", "How did you manage your time?",
                "Why do many people today feel that they do not have enough time?"]},
            {"picture": _p("🌍✈️", "Boshqa madaniyat"), "questions": [
                "Tell me about another culture you find interesting.", "How did you learn about it?",
                "How does learning about other cultures change people?"]},
        ],
        "3": [
            {"topic": "Students should be allowed to use mobile phones in class.",
             "for": ["Phones give quick access to information", "Students can use learning apps", "Parents can reach their children"],
             "against": ["Phones distract students", "Some students may cheat", "Students talk to each other less"]},
            {"topic": "People should work from home instead of going to an office.",
             "for": ["It saves travel time", "It gives more time with family", "Companies spend less on offices"],
             "against": ["People may feel lonely", "It is harder to work as a team", "Home is full of distractions"]},
            {"topic": "Cars should be banned from city centres.",
             "for": ["The air becomes cleaner", "Streets are safer for walkers", "There is less noise"],
             "against": ["Shops may lose customers", "It is hard for elderly people", "Public transport gets crowded"]},
            {"topic": "All young people should go to university.",
             "for": ["It gives better job opportunities", "Students learn to think critically", "They meet new people"],
             "against": ["It is expensive", "Many jobs need practical skills", "Not everyone enjoys academic study"]},
            {"topic": "Artificial intelligence will improve education.",
             "for": ["Every student gets personal help", "Teachers save time", "Learning is possible at any hour"],
             "against": ["Students may stop thinking for themselves", "It can make mistakes", "Human contact is reduced"]},
        ],
    },
    "de": {
        "1.1": [
            "Erzählen Sie bitte etwas über Ihre Familie.", "Was machen Sie gern in Ihrer Freizeit?",
            "Wo wohnen Sie und wie gefällt es Ihnen dort?", "Was essen Sie am liebsten?",
            "Erzählen Sie von Ihrem besten Freund oder Ihrer besten Freundin.", "Wie sieht ein normaler Tag bei Ihnen aus?",
            "Welche Musik hören Sie gern?", "Warum lernen Sie Deutsch?", "Was ist Ihre Lieblingsjahreszeit und warum?"],
        "1.2": [
            {"pictures": [_p("🚗🛣️", "Erkak kishi mashina haydayapti"), _p("🚲🌳", "Qiz velosipedda ketyapti")],
             "questions": ["Was sehen Sie auf diesen Bildern?", "Welche Vorteile hat das Fahrradfahren?",
                           "Warum möchten viele Menschen ein eigenes Auto haben?"]},
            {"pictures": [_p("👩‍🍳🍲", "Oila uyda ovqat pishiryapti"), _p("🍽️🧑‍🤝‍🧑", "Do‘stlar restoranda ovqatlanyapti")],
             "questions": ["Was sehen Sie auf diesen Bildern?", "Welche Vorteile hat es, zu Hause zu kochen?",
                           "Warum gehen manche Leute gern ins Restaurant?"]},
            {"pictures": [_p("🏙️🚇", "Katta shahar, odam ko‘p"), _p("🏡🐄", "Tinch qishloq, dala va hayvonlar")],
             "questions": ["Was sehen Sie auf diesen Bildern?", "Welche Vorteile hat das Leben auf dem Land?",
                           "Warum ziehen viele junge Leute in die Stadt?"]},
        ],
        "2": [
            {"picture": _p("🧭🤔", "Tanlov va qaror"), "questions": [
                "Erzählen Sie von einer wichtigen Entscheidung in Ihrem Leben.", "Wie hat diese Entscheidung Ihr Leben beeinflusst?",
                "Was beeinflusst die Entscheidungen der Menschen am meisten?"]},
            {"picture": _p("🏆🙌", "Muvaffaqiyat"), "questions": [
                "Erzählen Sie von einem Erfolg, auf den Sie stolz sind.", "Was hat Ihnen dabei geholfen?",
                "Warum sind auch Misserfolge wichtig?"]},
            {"picture": _p("👩‍🏫✨", "Ustoz va namuna"), "questions": [
                "Erzählen Sie von einer Person, die Sie beeinflusst hat.", "Was haben Sie von dieser Person gelernt?",
                "Warum brauchen junge Menschen Vorbilder?"]},
        ],
        "3": [
            {"topic": "Schüler sollten im Unterricht ihr Handy benutzen dürfen.",
             "for": ["Schneller Zugang zu Informationen", "Lern-Apps helfen beim Lernen", "Eltern können ihre Kinder erreichen"],
             "against": ["Handys lenken ab", "Manche Schüler schummeln", "Man spricht weniger miteinander"]},
            {"topic": "Man sollte von zu Hause aus arbeiten.",
             "for": ["Man spart Zeit für den Weg", "Mehr Zeit für die Familie", "Firmen sparen Geld"],
             "against": ["Man fühlt sich allein", "Teamarbeit ist schwieriger", "Zu Hause gibt es viele Ablenkungen"]},
            {"topic": "Autos sollten in der Innenstadt verboten werden.",
             "for": ["Die Luft wird sauberer", "Die Straßen sind sicherer", "Es gibt weniger Lärm"],
             "against": ["Geschäfte verlieren Kunden", "Es ist schwierig für ältere Menschen", "Busse und Bahnen werden zu voll"]},
        ],
    },
    "zh": {
        "1.1": [
            "请介绍一下你的家人。", "你有空的时候喜欢做什么？", "你住在哪里？你喜欢那里吗？", "你最喜欢吃什么？为什么？",
            "请介绍一下你最好的朋友。", "你周末一般做什么？", "你为什么学习中文？", "你最喜欢哪个季节？为什么？", "你喜欢听什么音乐？"],
        "1.2": [
            {"pictures": [_p("🚗🛣️", "Erkak kishi mashina haydayapti"), _p("🚲🌳", "Qiz velosipedda ketyapti")],
             "questions": ["你在这两张图片上看到了什么？", "骑自行车有什么好处？", "为什么很多人想有自己的汽车？"]},
            {"pictures": [_p("👩‍🍳🍲", "Oila uyda ovqat pishiryapti"), _p("🍽️🧑‍🤝‍🧑", "Do‘stlar restoranda ovqatlanyapti")],
             "questions": ["你在这两张图片上看到了什么？", "在家做饭有什么好处？", "为什么有些人喜欢去饭馆吃饭？"]},
            {"pictures": [_p("🛍️🏬", "Odamlar do‘konda kiyim tanlayapti"), _p("📱📦", "Ayol telefonda onlayn xarid qilyapti")],
             "questions": ["你在这两张图片上看到了什么？", "网上购物有什么缺点？", "为什么有些人喜欢去商店买东西？"]},
        ],
        "2": [
            {"picture": _p("🧭🤔", "Tanlov va qaror"), "questions": [
                "请说说你做过的一个重要决定。", "这个决定对你的生活有什么影响？", "什么因素最影响人们做决定？"]},
            {"picture": _p("🏆🙌", "Muvaffaqiyat"), "questions": [
                "请说说一件让你感到骄傲的事情。", "是什么帮助你成功的？", "失败对人有什么好处？"]},
            {"picture": _p("👩‍🏫✨", "Ustoz va namuna"), "questions": [
                "请介绍一个对你影响很大的人。", "你从这个人身上学到了什么？", "年轻人为什么需要榜样？"]},
        ],
        "3": [
            {"topic": "学生上课时应该可以使用手机。",
             "for": ["可以很快找到信息", "学习软件有帮助", "父母可以联系孩子"],
             "against": ["手机让学生分心", "有的学生会作弊", "同学之间交流变少"]},
            {"topic": "人们应该在家工作，不用去办公室。",
             "for": ["节省路上的时间", "有更多时间陪家人", "公司可以省钱"],
             "against": ["会觉得孤单", "团队合作更难", "家里容易分心"]},
            {"topic": "市中心应该禁止开车。",
             "for": ["空气更干净", "走路更安全", "噪音更少"],
             "against": ["商店会失去顾客", "对老人不方便", "公共交通太挤"]},
        ],
    },
    "tr": {
        "1.1": [
            "Bana ailenizden bahseder misiniz?", "Boş zamanlarınızda ne yapmayı seversiniz?", "Nerede yaşıyorsunuz? Orayı seviyor musunuz?",
            "En sevdiğiniz yemek nedir? Neden?", "En yakın arkadaşınızı anlatır mısınız?", "Sıradan bir gününüz nasıl geçer?",
            "Ne tür müzik dinlersiniz?", "Neden Türkçe öğreniyorsunuz?", "En sevdiğiniz mevsim hangisi? Neden?"],
        "1.2": [
            {"pictures": [_p("🚗🛣️", "Erkak kishi mashina haydayapti"), _p("🚲🌳", "Qiz velosipedda ketyapti")],
             "questions": ["Bu resimlerde ne görüyorsunuz?", "Bisiklete binmenin yararları nelerdir?", "Birçok insan neden kendi arabası olsun ister?"]},
            {"pictures": [_p("👩‍🍳🍲", "Oila uyda ovqat pishiryapti"), _p("🍽️🧑‍🤝‍🧑", "Do‘stlar restoranda ovqatlanyapti")],
             "questions": ["Bu resimlerde ne görüyorsunuz?", "Evde yemek yapmanın yararları nelerdir?", "Bazı insanlar neden lokantada yemeyi sever?"]},
            {"pictures": [_p("🏙️🚇", "Katta shahar, odam ko‘p"), _p("🏡🐄", "Tinch qishloq, dala va hayvonlar")],
             "questions": ["Bu resimlerde ne görüyorsunuz?", "Köyde yaşamanın iyi yanları nelerdir?", "Birçok genç neden şehre taşınıyor?"]},
        ],
        "2": [
            {"picture": _p("🧭🤔", "Tanlov va qaror"), "questions": [
                "Hayatınızda verdiğiniz önemli bir kararı anlatınız.", "Bu karar hayatınızı nasıl etkiledi?", "İnsanların kararlarını en çok ne etkiler?"]},
            {"picture": _p("🏆🙌", "Muvaffaqiyat"), "questions": [
                "Gurur duyduğunuz bir başarınızı anlatınız.", "Bunu başarmanıza ne yardım etti?", "Başarısızlık insana ne kazandırır?"]},
            {"picture": _p("👩‍🏫✨", "Ustoz va namuna"), "questions": [
                "Sizi etkileyen bir kişiyi anlatınız.", "Bu kişiden ne öğrendiniz?", "Gençlerin neden örnek alacak insanlara ihtiyacı var?"]},
        ],
        "3": [
            {"topic": "Öğrenciler derste telefon kullanabilmelidir.",
             "for": ["Bilgiye hızlı ulaşılır", "Eğitim uygulamaları yardımcı olur", "Aileler çocuklarına ulaşabilir"],
             "against": ["Telefon dikkati dağıtır", "Bazı öğrenciler kopya çeker", "Öğrenciler birbirleriyle daha az konuşur"]},
            {"topic": "İnsanlar evden çalışmalıdır.",
             "for": ["Yolda zaman kaybedilmez", "Aileye daha çok zaman kalır", "Şirketler tasarruf eder"],
             "against": ["İnsan kendini yalnız hisseder", "Ekip çalışması zorlaşır", "Evde dikkat çabuk dağılır"]},
            {"topic": "Şehir merkezine araba girmesi yasaklanmalıdır.",
             "for": ["Hava daha temiz olur", "Sokaklar daha güvenli olur", "Gürültü azalır"],
             "against": ["Mağazalar müşteri kaybeder", "Yaşlılar için zor olur", "Otobüsler çok kalabalık olur"]},
        ],
    },
    "ar": {
        "1.1": [
            "حدثني عن أسرتك من فضلك.", "ماذا تحب أن تفعل في وقت فراغك؟", "أين تسكن؟ وهل يعجبك المكان؟",
            "ما طعامك المفضل؟ ولماذا؟", "حدثني عن أفضل صديق لك.", "كيف تقضي يومك عادة؟",
            "ما الموسيقى التي تحب أن تسمعها؟", "لماذا تتعلم اللغة العربية؟", "ما فصل السنة المفضل عندك؟ ولماذا؟"],
        "1.2": [
            {"pictures": [_p("🚗🛣️", "Erkak kishi mashina haydayapti"), _p("🚲🌳", "Qiz velosipedda ketyapti")],
             "questions": ["ماذا ترى في هاتين الصورتين؟", "ما فوائد ركوب الدراجة؟", "لماذا يرغب كثير من الناس في امتلاك سيارة؟"]},
            {"pictures": [_p("👩‍🍳🍲", "Oila uyda ovqat pishiryapti"), _p("🍽️🧑‍🤝‍🧑", "Do‘stlar restoranda ovqatlanyapti")],
             "questions": ["ماذا ترى في هاتين الصورتين؟", "ما فوائد الطبخ في البيت؟", "لماذا يحب بعض الناس الأكل في المطاعم؟"]},
            {"pictures": [_p("🏙️🚇", "Katta shahar, odam ko‘p"), _p("🏡🐄", "Tinch qishloq, dala va hayvonlar")],
             "questions": ["ماذا ترى في هاتين الصورتين؟", "ما مزايا الحياة في القرية؟", "لماذا ينتقل كثير من الشباب إلى المدينة؟"]},
        ],
        "2": [
            {"picture": _p("🧭🤔", "Tanlov va qaror"), "questions": [
                "تحدث عن قرار مهم اتخذته في حياتك.", "كيف أثر هذا القرار في حياتك؟", "ما أكثر ما يؤثر في قرارات الناس؟"]},
            {"picture": _p("🏆🙌", "Muvaffaqiyat"), "questions": [
                "تحدث عن نجاح تفتخر به.", "ما الذي ساعدك على تحقيقه؟", "ماذا يتعلم الإنسان من الفشل؟"]},
            {"picture": _p("👩‍🏫✨", "Ustoz va namuna"), "questions": [
                "تحدث عن شخص أثر فيك.", "ماذا تعلمت من هذا الشخص؟", "لماذا يحتاج الشباب إلى قدوة؟"]},
        ],
        "3": [
            {"topic": "ينبغي السماح للطلاب باستعمال الهاتف في الدرس.",
             "for": ["الوصول السريع إلى المعلومات", "تطبيقات التعلم مفيدة", "يستطيع الآباء الاتصال بأولادهم"],
             "against": ["الهاتف يشتت الانتباه", "قد يغش بعض الطلاب", "يقل الحديث بين الطلاب"]},
            {"topic": "ينبغي أن يعمل الناس من البيت.",
             "for": ["توفير وقت الطريق", "وقت أطول مع الأسرة", "توفر الشركات المال"],
             "against": ["قد يشعر الإنسان بالوحدة", "يصعب العمل الجماعي", "في البيت أمور كثيرة تشتت الانتباه"]},
            {"topic": "ينبغي منع السيارات في وسط المدينة.",
             "for": ["يصبح الهواء أنظف", "تصبح الشوارع أكثر أمانًا", "تقل الضوضاء"],
             "against": ["تخسر المتاجر زبائنها", "يصعب الأمر على كبار السن", "تزدحم الحافلات"]},
        ],
    },
}
