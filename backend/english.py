"""
IELTS / CEFR uchun namunaviy Reading va Listening matnlari hamda Writing topshiriqlari.

Barcha matnlar shu loyiha uchun yozilgan namunalar. O‘qituvchi «Savollar bazasi → Matnlar» bo‘limida
o‘z matnlari, audio fayllari va savollarini qo‘shadi.

Savol turlari:
  ("mcq",  savol, [variantlar], "B")      — test
  ("tfng", savol, None, "TRUE")            — TRUE / FALSE / NOT GIVEN (testga aylantiriladi)
  ("ynng", savol, None, "YES")             — YES / NO / NOT GIVEN
  ("text", savol, None, "javob|variant")   — bo‘sh joyni to‘ldirish; | bilan bir nechta to‘g‘ri yozilish
"""

TFNG = ["TRUE", "FALSE", "NOT GIVEN"]
YNNG = ["YES", "NO", "NOT GIVEN"]

PASSAGES = [
    {
        "section": "reading", "level": "B2", "title": "The Shrinking of the Aral Sea",
        "body": """The Aral Sea, which lies between Uzbekistan and Kazakhstan, was once the fourth-largest lake in the world. For thousands of years it was fed by two great rivers, the Amu Darya from the south and the Syr Darya from the north-east. Fishing villages lined its shores, and the port town of Muynak was famous for its canned fish, which was sent to every corner of the Soviet Union.

In the 1960s, planners decided to turn the surrounding desert into a vast cotton-growing region. Thousands of kilometres of irrigation canals were dug, and water from both rivers was diverted to the fields. Many of the canals were poorly built and lost a large share of their water through leaks and evaporation before it ever reached the crops. With far less water flowing into it, the sea began to shrink. By the late 1980s it had split into two separate bodies of water: the small North Aral and the much larger South Aral.

The consequences were severe. As the water retreated, the remaining sea became increasingly salty, and most native fish species disappeared. The fishing industry collapsed, and ships were left stranded on dry sand, sometimes many kilometres from the new shoreline. The exposed seabed, now known as the Aralkum Desert, is covered with salt and agricultural chemicals. Strong winds lift this dust and carry it across the region, and doctors have linked it to breathing problems among local people. The climate has also changed: summers have become hotter and winters colder, because the sea no longer moderates the temperature.

There has been some good news. In 2005 Kazakhstan completed a dam that keeps the water of the Syr Darya in the North Aral. Its level rose faster than many experts had expected, salt levels fell, and fish returned, allowing some fishermen to go back to work. The South Aral has not been so fortunate, and its eastern part has dried up almost completely in recent years. Today, scientists and governments are planting salt-tolerant shrubs such as saxaul on the dry seabed to hold the soil in place and reduce dust storms.""",
        "questions": [
            ("tfng", "The Aral Sea used to be the largest lake in the world.", None, "FALSE"),
            ("tfng", "Water was taken from the rivers to grow cotton.", None, "TRUE"),
            ("tfng", "Most of the irrigation canals were built by foreign engineers.", None, "NOT GIVEN"),
            ("mcq", "According to the passage, why did many canals waste water?",
             ["They were too short", "They were badly constructed", "They were closed in winter", "They carried salt water"], "B"),
            ("text", "The dry former seabed is now called the ______ Desert. (ONE WORD)", None, "Aralkum"),
            ("mcq", "What happened after the dam was completed in 2005?",
             ["The South Aral dried up", "The North Aral's water level rose", "Fishing was banned", "The Syr Darya changed its course"], "B"),
            ("text", "Scientists are planting shrubs called ______ to reduce dust storms. (ONE WORD)", None, "saxaul"),
        ],
    },
    {
        "section": "reading", "level": "B2", "title": "Why We Need Sleep to Learn",
        "body": """For a long time, sleep was seen as a passive state in which the brain simply switched off. Research over the last few decades has shown that this view is wrong. While we sleep, the brain is busy processing the information it collected during the day, and this work appears to be essential for learning.

One of the key processes is called memory consolidation. During the day, new information is stored only temporarily, in a part of the brain called the hippocampus. During deep sleep, this information is replayed and gradually transferred to the cortex, where it can be kept for much longer. In experiments, people who learned a list of words and then slept usually remembered more of them the next day than people who stayed awake for the same number of hours.

Sleep also seems to help the brain make connections. In several studies, volunteers were given a problem with a hidden shortcut. Those who slept between attempts were more likely to discover the shortcut than those who did not. Researchers believe that during sleep the brain reorganises memories and links them in new ways, which may explain why people sometimes wake up with the solution to a problem.

Students often reduce their sleep before examinations in order to revise for longer. The evidence suggests this is a poor strategy. Lack of sleep makes it harder to concentrate and to store new facts, so the extra hours of study may achieve very little. Most experts recommend that teenagers sleep between eight and ten hours a night. Short naps of around twenty minutes can also improve alertness, although longer naps may leave a person feeling tired.""",
        "questions": [
            ("ynng", "The writer believes the old view of sleep was correct.", None, "NO"),
            ("text", "New information is first stored temporarily in the ______. (ONE WORD)", None, "hippocampus"),
            ("mcq", "In the word-list experiments, people who slept…",
             ["remembered fewer words", "remembered more words", "learned the words faster", "forgot the words completely"], "B"),
            ("ynng", "Sleep may help people find new solutions to problems.", None, "YES"),
            ("ynng", "Most students sleep more than ten hours before an exam.", None, "NOT GIVEN"),
            ("text", "Experts recommend that teenagers sleep between eight and ______ hours a night. (ONE WORD OR A NUMBER)", None, "ten|10"),
            ("mcq", "What does the writer say about naps?",
             ["All naps make people tired", "Naps should be avoided before exams",
              "Short naps can improve alertness", "Naps replace night-time sleep"], "C"),
        ],
    },
    {
        "section": "listening", "level": "B1", "title": "Part 1 · Joining a sports centre",
        "body": """Receptionist: Good morning, Riverside Sports Centre. How can I help you?
Student: Hi, I'd like to become a member, please.
Receptionist: Of course. Can I take your name first?
Student: Yes, it's Daniel Hartley. That's H-A-R-T-L-E-Y.
Receptionist: Thank you, Daniel. And what's your address?
Student: It's 42 Mill Road.
Receptionist: Lovely. Which type of membership would you like? We have a standard membership and a student membership.
Student: A student one, please. I'm at the college.
Receptionist: Great. The student membership costs eighteen pounds a month.
Student: That sounds fine. Is the swimming pool included?
Receptionist: Yes, the pool is included, but the tennis courts cost extra.
Student: OK. When is the centre open?
Receptionist: From six in the morning until ten at night, every day except Sunday, when we close at eight.
Student: Perfect. Do I need to bring anything for my first visit?
Receptionist: Just a photo for your membership card.
Student: No problem. Thanks very much.""",
        "questions": [
            ("text", "Surname: ______", None, "Hartley"),
            ("text", "Address: ______ Mill Road (NUMBER)", None, "42|forty-two|forty two"),
            ("mcq", "Which membership does Daniel choose?", ["Family", "Standard", "Student", "Weekend"], "C"),
            ("text", "Monthly price: £ ______ (NUMBER)", None, "18|eighteen"),
            ("mcq", "Which facility costs extra?", ["The swimming pool", "The gym", "The tennis courts", "The sauna"], "C"),
            ("text", "On Sunday the centre closes at ______ p.m. (NUMBER)", None, "8|eight"),
            ("text", "For the first visit, Daniel must bring a ______. (ONE WORD)", None, "photo|photograph"),
        ],
    },
    {
        "section": "listening", "level": "B2", "title": "Part 2 · A guided tour of the city museum",
        "body": """Guide: Welcome, everyone, to the City Museum. My name is Laura and I'll be your guide this morning. The tour takes about an hour and a half. Before we begin, please leave large bags in the lockers next to the main entrance; they are free to use.
Guide: We'll start on the ground floor with the history gallery, which shows how the city grew from a small market town. Then we'll go upstairs to the first floor, where you'll find our most popular exhibition: a collection of old clocks and scientific instruments. Please don't touch the clocks — some of them are more than three hundred years old.
Guide: Photography is allowed everywhere in the museum, but you must switch off the flash. The only exception is the textile room on the second floor, where no photographs at all are permitted, because light damages the fabrics.
Guide: At the end of the tour we'll visit the café on the top floor, which has wonderful views over the river. Visitors on today's tour get a ten per cent discount there. Finally, the gift shop closes at five o'clock today, which is an hour earlier than usual, so if you'd like to buy anything, please go there before then.""",
        "questions": [
            ("mcq", "How long does the tour last?", ["Half an hour", "One hour", "An hour and a half", "Two hours"], "C"),
            ("mcq", "What does the guide say about the lockers?", ["They are free", "They cost one pound", "They are on the first floor", "They are full today"], "A"),
            ("mcq", "Where is the most popular exhibition?", ["Ground floor", "First floor", "Second floor", "Top floor"], "B"),
            ("mcq", "In which room is photography completely forbidden?", ["The history gallery", "The clock room", "The textile room", "The café"], "C"),
            ("text", "Tour visitors get a ______ per cent discount in the café. (NUMBER)", None, "10|ten"),
            ("text", "Today the gift shop closes at ______ o'clock. (NUMBER)", None, "5|five"),
        ],
    },
]

IELTS_TASK1 = {
    "academic": [
        "The table below shows the number of international tourists (in millions) visiting three cities in 2010, 2015 and 2020.\n\n"
        "City · 2010 · 2015 · 2020\nSamarkand · 0.4 · 0.9 · 0.6\nBukhara · 0.3 · 0.6 · 0.5\nKhiva · 0.1 · 0.3 · 0.2\n\n"
        "Summarise the information by selecting and reporting the main features, and make comparisons where relevant. Write at least 150 words.",
        "The table below shows the percentage of households in a country that owned four types of devices in 2005 and 2020.\n\n"
        "Device · 2005 · 2020\nTelevision · 92% · 85%\nDesktop computer · 35% · 28%\nLaptop · 12% · 64%\nSmartphone · 3% · 91%\n\n"
        "Summarise the information by selecting and reporting the main features, and make comparisons where relevant. Write at least 150 words.",
    ],
    "general": [
        "You recently stayed at a hotel and left a personal item in your room. Write a letter to the hotel manager. In your letter:\n"
        "- give details of your stay\n- describe the item you left\n- explain how you would like the item returned to you.\nWrite at least 150 words.",
        "A friend from another country is planning to visit you next month. Write a letter to your friend. In your letter:\n"
        "- suggest the best time to visit\n- describe some places you will go together\n- tell your friend what clothes to bring.\nWrite at least 150 words.",
    ],
}

IELTS_TASK2 = [
    "Some people believe that university education should be free for everyone, while others think students should pay for it themselves. "
    "Discuss both views and give your own opinion. Write at least 250 words.",
    "In many cities, people spend a lot of time travelling to work every day. What problems does this cause, and what solutions can you suggest? "
    "Write at least 250 words.",
    "Some people think that children should start learning a foreign language at primary school rather than secondary school. "
    "Do the advantages of this outweigh the disadvantages? Write at least 250 words.",
]


# ───────────────────────── Multilevel (CEFR) Writing ─────────────────────────
# Task 1: bitta vaziyat — 1.1 do‘stga norasmiy xat (~50 so‘z), 1.2 rasmiy xat (120–150 so‘z).
# Task 2: insho (180–200 so‘z). Matnlar platforma uchun yozilgan namunalar.
MULTILEVEL_SITUATIONS = [
    {
        "situation": "You are a member of a sports centre in your town. The centre has announced that it will close its swimming pool for six months for repairs.",
        "t11": "Write a letter to your friend who also goes to this sports centre. Tell them about the news, how you feel about it and what you plan to do instead.",
        "t12": "Write a letter to the manager of the sports centre. Explain how the closure affects you and suggest what the centre could do for its members during the repairs.",
    },
    {
        "situation": "Your college is organising an international culture festival next month and is asking students to help.",
        "t11": "Write a letter to your friend. Tell them about the festival, which activity you would like to help with and invite them to join you.",
        "t12": "Write a letter to the festival organiser. Say which activity you would like to help with, describe your experience and ask about the details.",
    },
    {
        "situation": "You recently bought a pair of headphones from an online shop. They stopped working after one week.",
        "t11": "Write a letter to your friend who recommended this shop. Tell them what happened and how you feel about it.",
        "t12": "Write a letter to the customer service department. Describe the problem, explain what you have already tried and say what you would like them to do.",
    },
    {
        "situation": "The local library in your area has decided to reduce its opening hours and close at 5 p.m. every day.",
        "t11": "Write a letter to your friend who also studies at this library. Tell them about the change and suggest where you could study together.",
        "t12": "Write a letter to the head of the library. Explain why the new opening hours are a problem for students and suggest a solution.",
    },
    {
        "situation": "You took part in a two-week English language summer course in another city.",
        "t11": "Write a letter to your friend. Tell them about the course, what you enjoyed most and whether you would recommend it.",
        "t12": "Write a letter to the course director. Give your opinion of the teaching, the accommodation and the activities, and suggest one improvement.",
    },
]

MULTILEVEL_TASK2 = [
    "Some people believe that young people should spend a year working or travelling before starting university. Others think they should continue studying without a break. Discuss both views and give your own opinion.",
    "Nowadays many people prefer to shop online rather than in traditional shops. What are the advantages and disadvantages of this trend?",
    "Some people think that the government should spend more money on public transport, while others believe building new roads is more important. Discuss both views and give your opinion.",
    "Many students use their smartphones during lessons. Should mobile phones be banned in schools and colleges? Give reasons and examples.",
    "In many cities, people live in large apartment buildings rather than private houses. Is this a positive or a negative development?",
    "Some people say that learning history at school is a waste of time. To what extent do you agree or disagree?",
]


MULTILEVEL_WEIGHTS = (5, 5, 6)      # rasmiy xom ball (2025-yil oktabrdan): 1.1 — 5, 1.2 — 5, 2-topshiriq — 6


def multilevel_tasks(situation: dict | None = None, essay: str | None = None) -> list[dict]:
    """Multilevel Writing: 1.1 (norasmiy xat), 1.2 (rasmiy xat), 2 (insho). weight — Writing ichidagi ulushi."""
    import random
    s = situation or random.choice(MULTILEVEL_SITUATIONS)
    e = essay or random.choice(MULTILEVEL_TASK2)
    return [
        {"key": "t11", "title": "Task 1.1", "minutes": 15, "min_words": 50, "weight": MULTILEVEL_WEIGHTS[0],
         "prompt": f"{s['situation']}\n\n{s['t11']} Write about 50 words."},
        {"key": "t12", "title": "Task 1.2", "minutes": 20, "min_words": 120, "weight": MULTILEVEL_WEIGHTS[1],
         "prompt": f"{s['situation']}\n\n{s['t12']} Write 120–150 words."},
        {"key": "t2", "title": "Task 2", "minutes": 25, "min_words": 180, "weight": MULTILEVEL_WEIGHTS[2],
         "prompt": f"{e}\n\nWrite 180–200 words."},
    ]
