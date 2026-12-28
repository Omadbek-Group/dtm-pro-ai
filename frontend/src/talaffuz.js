/* Talaffuz mashqi: o‘zbek tilida so‘zlashuvchilarga qiyin tovushlar. Har gap: [matn, o‘zbekchasi, o‘qilishi].
   Son, ism va bir xil eshitiladigan yakka so‘z qo‘yilmaydi: tanish xizmati ularni boshqacha yozadi (three → 3). */
export const TALAFFUZ = {
  en: { name: 'Ingliz tili', sounds: [
    { name: 'th', tip: 'Til uchini tishlar orasiga olib, havo chiqaring. S ham, z ham, t ham emas.', items: [
      ['Think about it.', 'Shu haqda o‘ylab ko‘ring.'], ['Thank you very much.', 'Katta rahmat.'], ['This is my brother.', 'Bu mening akam.'],
      ['Both of them are here.', 'Ikkalasi ham shu yerda.'], ['The weather is nice.', 'Ob-havo yaxshi.'], ['My mother thinks about everything.', 'Onam hamma narsa haqida o‘ylaydi.']] },
    { name: 'w va v', tip: 'W da lablar «u» deganday dumaloqlanadi. V da yuqori tishlar pastki labga tegadi.', items: [
      ['Very well.', 'Juda yaxshi.'], ['We want some water.', 'Biz suv istaymiz.'], ['It was a warm winter.', 'Iliq qish bo‘ldi.'],
      ['I love this village.', 'Men bu qishloqni yaxshi ko‘raman.'], ['We never work on weekends.', 'Biz dam olish kunlari hech qachon ishlamaymiz.'], ['We have a very wide window.', 'Bizning derazamiz juda keng.']] },
    { name: 'i va ee', tip: 'Sit dagi i qisqa va bo‘sh. Seat dagi ee cho‘ziq, lablar jilmaygandek yoyiladi.', items: [
      ['Sit in this seat.', 'Shu o‘rindiqqa o‘tiring.'], ['It is a big ship.', 'Bu katta kema.'], ['I drink cheap green tea.', 'Men arzon ko‘k choy ichaman.'],
      ['Please leave it here.', 'Iltimos, buni shu yerda qoldiring.'], ['He lives near the sea.', 'U dengiz yaqinida yashaydi.'], ['These shoes fit my feet.', 'Bu poyabzal oyog‘imga loyiq.']] },
    { name: 'a: cat', tip: 'Og‘izni keng oching: a bilan e o‘rtasidagi tovush. Man va men boshqa-boshqa so‘zlar.', items: [
      ['I have a black cat.', 'Mening qora mushugim bor.'], ['That man is happy.', 'Anavi odam baxtli.'], ['I had a bad day.', 'Kunim yomon o‘tdi.'],
      ['Bread and jam.', 'Non va murabbo.'], ['The bag is on the table.', 'Sumka stol ustida.'], ['The man in the black hat is my dad.', 'Qora shlyapali kishi mening dadam.']] },
    { name: '-ed', tip: 'Worked oxirida t, played oxirida d, wanted oxirida id eshitiladi. Har so‘zga id qo‘shmang.', items: [
      ['I worked all day.', 'Men kun bo‘yi ishladim.'], ['She played the piano.', 'U pianino chaldi.'], ['He wanted to help.', 'U yordam bermoqchi edi.'],
      ['We stopped and looked around.', 'Biz to‘xtab, atrofga qaradik.'], ['They visited my parents.', 'Ular ota-onamnikiga kelishdi.'], ['I cleaned my room and watched a film.', 'Xonamni tozalab, film ko‘rdim.']] },
    { name: 'Urg‘u', tip: 'Urg‘uli bo‘g‘in balandroq va cho‘ziqroq, qolganlari tez va bo‘sh aytiladi: COMfortable, phoTOgraphy.', items: [
      ['Photography is interesting.', 'Suratkashlik qiziqarli.'], ['It is a comfortable hotel.', 'Bu qulay mehmonxona.'], ['I like different vegetables.', 'Men turli sabzavotlarni yaxshi ko‘raman.'],
      ['See you on Wednesday afternoon.', 'Chorshanba tushdan keyin ko‘rishamiz.'], ['She was born in January.', 'U yanvarda tug‘ilgan.'], ['Education is very important.', 'Ta’lim juda muhim.']] },
  ] },
  de: { name: 'Nemis tili', sounds: [
    { name: 'ü, ö', tip: 'Ü uchun «i» deb turib, lablarni «u» dagidek dumaloqlang. Ö uchun «e» deb turib, lablarni «o» dagidek qiling.', items: [
      ['Schöne Blumen.', 'Chiroyli gullar.'], ['Viele grüne Bücher.', 'Ko‘p yashil kitoblar.'], ['Ich möchte ein Brötchen.', 'Men bitta bulochka istayman.'],
      ['Wir gehen über die Brücke.', 'Biz ko‘prikdan o‘tyapmiz.'], ['Die Tür ist geöffnet.', 'Eshik ochiq.'], ['Das Mädchen hört schöne Musik.', 'Qiz chiroyli musiqa tinglayapti.']] },
    { name: 'ch', tip: 'Ich da yumshoq, pichirlagandek x. Buch va auch da tomoqdan chiqadigan qattiq x.', items: [
      ['Gute Nacht.', 'Xayrli tun.'], ['Ich möchte nicht.', 'Men xohlamayman.'], ['Ich lerne Deutsch.', 'Men nemis tilini o‘rganyapman.'],
      ['Mach das Buch auf.', 'Kitobni och.'], ['Das ist auch wichtig.', 'Bu ham muhim.'], ['Ich spreche noch nicht so gut.', 'Men hali uncha yaxshi gapirmayman.']] },
    { name: 'ei va ie', tip: 'Ei doim «ay» deb o‘qiladi, ie esa cho‘ziq «i». Wein va Wien ni adashtirmang.', items: [
      ['Wie viel kostet das?', 'Bu qancha turadi?'], ['Mein kleiner Bruder.', 'Mening ukam.'], ['Ich liebe meine Familie.', 'Men oilamni yaxshi ko‘raman.'],
      ['Wir schreiben einen Brief.', 'Biz xat yozyapmiz.'], ['Die Arbeit ist nicht leicht.', 'Ish oson emas.'], ['Er bleibt heute hier und spielt.', 'U bugun shu yerda qolib o‘ynaydi.']] },
    { name: 'z, st, sp', tip: 'Z har doim «ts». So‘z boshida st — «sht», sp — «shp».', items: [
      ['Ich bin zu Hause.', 'Men uydaman.'], ['Wir machen eine kurze Pause.', 'Biz qisqa tanaffus qilamiz.'], ['Sprechen Sie Spanisch?', 'Ispancha gapirasizmi?'],
      ['Die Straße ist sauber.', 'Ko‘cha toza.'], ['Die Stadt ist sehr alt.', 'Shahar juda qadimiy.'], ['Die Zeitung steht auf dem Tisch.', 'Gazeta stol ustida turibdi.']] },
    { name: 'w va v', tip: 'W o‘zbekcha «v» dek, v esa ko‘pincha «f» dek o‘qiladi: Vater — fater.', items: [
      ['Was wollen wir machen?', 'Nima qilamiz?'], ['Wo wohnen Sie?', 'Qayerda yashaysiz?'], ['Mein Vater fährt nach Hause.', 'Otam uyga ketyapti.'],
      ['Ich trinke viel Wasser.', 'Men ko‘p suv ichaman.'], ['Vielen Dank für alles.', 'Hammasi uchun katta rahmat.'], ['Wir warten vor dem Fenster.', 'Biz deraza oldida kutyapmiz.']] },
  ] },
  zh: { name: 'Xitoy tili', sounds: [
    { name: 'Tonlar', tip: '1-ton baland va tekis, 2-ton pastdan tepaga, 3-ton pastga tushib ko‘tariladi, 4-ton keskin pastga. Ton o‘zgarsa, ma’no ham o‘zgaradi.', items: [
      ['你好吗？', 'Yaxshimisiz?', 'nǐ hǎo ma'], ['我很好。', 'Yaxshiman.', 'wǒ hěn hǎo'], ['妈妈很忙。', 'Onam juda band.', 'māma hěn máng'],
      ['明天见。', 'Ertaga ko‘rishguncha.', 'míngtiān jiàn'], ['谢谢你。', 'Rahmat senga.', 'xièxie nǐ'], ['今天天气很好。', 'Bugun ob-havo juda yaxshi.', 'jīntiān tiānqì hěn hǎo']] },
    { name: 'zh, ch, sh, r', tip: 'Til uchini orqaga qayirib, tanglayga yaqinlashtiring.', items: [
      ['这是什么？', 'Bu nima?', 'zhè shì shénme'], ['我是老师。', 'Men o‘qituvchiman.', 'wǒ shì lǎoshī'], ['今天很热。', 'Bugun juda issiq.', 'jīntiān hěn rè'],
      ['我是中国人。', 'Men xitoylikman.', 'wǒ shì Zhōngguó rén'], ['我喜欢吃水果。', 'Men meva yeyishni yaxshi ko‘raman.', 'wǒ xǐhuan chī shuǐguǒ'], ['我们说中文。', 'Biz xitoycha gapiramiz.', 'wǒmen shuō Zhōngwén']] },
    { name: 'j, q, x', tip: 'Til uchi pastki tishlarga tegib turadi, lablar jilmaygandek yoyiladi. Q kuchli havo bilan aytiladi.', items: [
      ['请坐。', 'O‘tiring.', 'qǐng zuò'], ['再见！', 'Xayr!', 'zàijiàn'], ['请喝茶。', 'Choy iching.', 'qǐng hē chá'],
      ['我姓王。', 'Familiyam Van.', 'wǒ xìng Wáng'], ['现在几点？', 'Hozir soat necha?', 'xiànzài jǐ diǎn'], ['我想学习汉语。', 'Men xitoy tilini o‘rganmoqchiman.', 'wǒ xiǎng xuéxí Hànyǔ']] },
    { name: 'b/p, d/t, g/k', tip: 'P, t, k kuchli havo bilan chiqadi: labingiz oldidagi qog‘oz qimirlashi kerak. B, d, g havosiz.', items: [
      ['大家好！', 'Hammaga salom!', 'dàjiā hǎo'], ['太贵了！', 'Juda qimmat!', 'tài guì le'], ['我怕狗。', 'Men itdan qo‘rqaman.', 'wǒ pà gǒu'],
      ['爸爸看电视。', 'Dadam televizor ko‘ryapti.', 'bàba kàn diànshì'], ['我的朋友很高。', 'Do‘stim juda baland bo‘yli.', 'wǒ de péngyou hěn gāo'], ['我的朋友喝咖啡。', 'Do‘stim kofe ichyapti.', 'wǒ de péngyou hē kāfēi']] },
    { name: 'ü', tip: '«I» deb turib, lablarni «u» dagidek dumaloqlang. J, q, x va y dan keyin u ham shunday o‘qiladi.', items: [
      ['下雨了。', 'Yomg‘ir yog‘yapti.', 'xià yǔ le'], ['我去学校。', 'Men maktabga ketyapman.', 'wǒ qù xuéxiào'], ['我喜欢绿色。', 'Men yashil rangni yaxshi ko‘raman.', 'wǒ xǐhuan lǜsè'],
      ['我去旅行。', 'Men sayohatga ketyapman.', 'wǒ qù lǚxíng'], ['我女儿很高。', 'Qizim baland bo‘yli.', 'wǒ nǚ’ér hěn gāo'], ['我学习汉语。', 'Men xitoy tilini o‘rganaman.', 'wǒ xuéxí Hànyǔ']] },
  ] },
  ru: { name: 'Rus tili', sounds: [
    { name: 'ы va и', tip: 'Ы uchun tilni orqaga torting, lablar yoyiq. И esa oldinda va ingichka aytiladi.', items: [
      ['Мы были дома.', 'Biz uyda edik.'], ['Это вкусный сыр.', 'Bu mazali pishloq.'], ['Новые книги.', 'Yangi kitoblar.'],
      ['Ты любишь рыбу?', 'Baliqni yaxshi ko‘rasanmi?'], ['Мы купили билеты.', 'Biz chiptalar sotib oldik.'], ['Мы купили сыр и рыбу.', 'Biz pishloq va baliq sotib oldik.']] },
    { name: 'ш, щ, ж, ч', tip: 'Ш va ж qattiq aytiladi. Щ yumshoq va cho‘ziq «shsh», ч esa doim yumshoq.', items: [
      ['Подождите ещё немного.', 'Yana ozroq kuting.'], ['Что ты ищешь?', 'Nima qidiryapsan?'], ['Он хороший врач.', 'U yaxshi shifokor.'],
      ['Вкусный борщ.', 'Mazali borsh.'], ['Я живу в большом доме.', 'Men katta uyda yashayman.'], ['Женщина ищет свою чашку.', 'Ayol piyolasini qidiryapti.']] },
    { name: 'ь yumshatish', tip: 'Yumshoqlik belgisidan oldingi undoshni «y» ga yaqinlashtirib ayting. Мел va мель boshqa-boshqa so‘zlar.', items: [
      ['Добрый день!', 'Xayrli kun!'], ['Это очень большой город.', 'Bu juda katta shahar.'], ['Передайте соль, пожалуйста.', 'Tuzni uzatib yuboring, iltimos.'],
      ['Мой учитель здесь.', 'O‘qituvchim shu yerda.'], ['Я хочу учиться.', 'Men o‘qishni xohlayman.'], ['Сегодня очень сильный дождь.', 'Bugun yomg‘ir juda kuchli.']] },
    { name: 'Urg‘usiz о', tip: 'Urg‘u tushmagan о «a» ga o‘xshab aytiladi: хорошо — xarasho.', items: [
      ['Спасибо большое!', 'Katta rahmat!'], ['Доброе утро!', 'Xayrli tong!'], ['Сегодня хорошая погода.', 'Bugun ob-havo yaxshi.'],
      ['Она говорит по-русски.', 'U ruscha gapiradi.'], ['Моя мама дома.', 'Onam uyda.'], ['Моя подруга хорошо говорит.', 'Dugonam yaxshi gapiradi.']] },
    { name: 'So‘z oxiri', tip: 'So‘z oxiridagi jarangli undosh jarangsiz aytiladi: друг — druk, город — gorat.', items: [
      ['Это мой друг.', 'Bu mening do‘stim.'], ['С Новым годом!', 'Yangi yil bilan!'], ['На улице холодный снег.', 'Ko‘chada sovuq qor.'],
      ['Где вход в метро?', 'Metroga kirish qayerda?'], ['Какой красивый сад!', 'Qanday chiroyli bog‘!'], ['Мой друг любит этот город.', 'Do‘stim bu shaharni yaxshi ko‘radi.']] },
  ] },
  ko: { name: 'Koreys tili', sounds: [
    { name: 'ㅓ va ㅗ', tip: 'ㅗ da lablar dumaloq, xuddi o‘zbekcha «o‘» dek. ㅓ da og‘iz kengroq ochiladi, lablar bo‘sh turadi.', items: [
      ['어디예요?', 'Qayerda?'], ['오늘 뭐 해요?', 'Bugun nima qilasiz?'], ['저는 학생이에요.', 'Men o‘quvchiman.'],
      ['어머니는 집에 있어요.', 'Onam uyda.'], ['서울에서 왔어요.', 'Seuldan keldim.'], ['오늘 어디 가요?', 'Bugun qayerga borasiz?']] },
    { name: 'ㄱ, ㅋ, ㄲ', tip: 'ㅋ kuchli havo bilan, ㄲ havosiz va siqilgan holda, ㄱ esa yumshoq aytiladi.', items: [
      ['커피 주세요.', 'Kofe bering.'], ['키가 커요.', 'Bo‘yi baland.'], ['꽃이 예뻐요.', 'Gul chiroyli.'],
      ['한국 친구가 있어요.', 'Koreys do‘stim bor.'], ['코끼리가 커요.', 'Fil katta.'], ['친구하고 커피를 마셔요.', 'Do‘stim bilan kofe ichaman.']] },
    { name: 'ㅂ/ㅍ/ㅃ, ㄷ/ㅌ/ㄸ', tip: 'ㅍ va ㅌ havo bilan, ㅃ va ㄸ siqilgan, ㅂ va ㄷ yumshoq aytiladi.', items: [
      ['비가 와요.', 'Yomg‘ir yog‘yapti.'], ['빵을 먹어요.', 'Non yeyapman.'], ['배가 아파요.', 'Qornim og‘riyapti.'],
      ['버스를 타요.', 'Avtobusga chiqaman.'], ['딸기를 좋아해요.', 'Qulupnayni yaxshi ko‘raman.'], ['아빠가 빵을 사요.', 'Dadam non olyapti.']] },
    { name: 'Ulanish', tip: 'Bo‘g‘in oxiridagi undosh keyingi unliga ko‘chadi: 책을 — chegul, 이름이 — irimi.', items: [
      ['이름이 뭐예요?', 'Ismingiz nima?'], ['책을 읽어요.', 'Kitob o‘qiyapman.'], ['옷을 입어요.', 'Kiyim kiyyapman.'],
      ['밥을 먹었어요.', 'Ovqat yedim.'], ['한국어를 배워요.', 'Koreys tilini o‘rganyapman.'], ['집에서 음악을 들어요.', 'Uyda musiqa tinglayman.']] },
    { name: 'ㅂ → m', tip: 'ㄴ yoki ㅁ dan oldin turgan ㅂ «m» ga aylanadi: 합니다 — hamnida.', items: [
      ['감사합니다.', 'Rahmat.'], ['반갑습니다.', 'Tanishganimdan xursandman.'], ['저는 학생입니다.', 'Men o‘quvchiman.'],
      ['고맙습니다.', 'Tashakkur.'], ['만나서 반갑습니다.', 'Uchrashganimizdan xursandman.'], ['한국어를 공부합니다.', 'Koreys tilini o‘qiyapman.']] },
  ] },
  ar: { name: 'Arab tili', sounds: [
    { name: 'ع', tip: 'Bo‘g‘izning o‘rtasini sal siqib, ovoz chiqaring. Oddiy a emas.', items: [
      ['السلام عليكم', 'Assalomu alaykum.'], ['عندي سؤال', 'Savolim bor.'], ['أنا أتعلم العربية', 'Men arab tilini o‘rganyapman.'],
      ['هذا عمي', 'Bu amakim.'], ['نعم، أعرف', 'Ha, bilaman.'], ['أعمل في المدرسة', 'Men maktabda ishlayman.']] },
    { name: 'ح va ه', tip: 'ح da oynaga hovur puflagandek bo‘g‘izdan havo chiqadi. ه esa o‘zbekcha yengil h.', items: [
      ['صباح الخير', 'Xayrli tong.'], ['كيف حالك؟', 'Qalaysiz?'], ['الحمد لله', 'Allohga shukr.'],
      ['هو يحب الحليب', 'U sutni yaxshi ko‘radi.'], ['الجو حار اليوم', 'Bugun havo issiq.'], ['هذه حديقة جميلة', 'Bu chiroyli bog‘.']] },
    { name: 'ص, ض, ط, ظ', tip: 'Til orqasini yuqoriga ko‘taring: tovush yo‘g‘onlashadi, yonidagi a «o» ga yaqin eshitiladi.', items: [
      ['أخي الصغير طالب', 'Ukam talaba.'], ['الطعام لذيذ', 'Ovqat mazali.'], ['هذا صديقي', 'Bu do‘stim.'],
      ['الصيف طويل', 'Yoz uzun.'], ['القميص أبيض', 'Ko‘ylak oq.'], ['أنتظر الطبيب', 'Shifokorni kutyapman.']] },
    { name: 'ث va ذ', tip: 'Til uchi tishlar orasida. ث jarangsiz (think), ذ jarangli (this). S va z emas.', items: [
      ['هذا كتاب', 'Bu kitob.'], ['شكراً يا أستاذ', 'Rahmat, ustoz.'], ['الثلج أبيض', 'Qor oq.'],
      ['ماذا تأكل؟', 'Nima yeyapsan?'], ['أذهب إلى البيت', 'Uyga ketyapman.'], ['هذا الثوب جميل', 'Bu kiyim chiroyli.']] },
    { name: 'ال: quyosh harflari', tip: 'ت ث د ذ ر ز س ش ص ض ط ظ ل ن oldida l aytilmaydi, keyingi harf ikkilanadi: الشمس — ash-shams.', items: [
      ['الشمس جميلة', 'Quyosh chiroyli.'], ['أشرب الشاي', 'Choy ichaman.'], ['السيارة جديدة', 'Mashina yangi.'],
      ['مع السلامة', 'Xayr.'], ['النافذة مفتوحة', 'Deraza ochiq.'], ['الدرس سهل', 'Dars oson.']] },
  ] },
  tr: { name: 'Turk tili', sounds: [
    { name: 'ı va i', tip: 'Nuqtasiz ı qiz so‘zidagi qattiq tovush, til orqada. Nuqtali i esa aniq, ingichka i.', items: [
      ['Kapı açık.', 'Eshik ochiq.'], ['Kız kitap okuyor.', 'Qiz kitob o‘qiyapti.'], ['Işık çok güzel.', 'Yorug‘lik juda chiroyli.'],
      ['Balık yiyoruz.', 'Baliq yeyapmiz.'], ['Kışın kar yağıyor.', 'Qishda qor yog‘adi.'], ['Bugün hava ılık.', 'Bugun havo iliq.']] },
    { name: 'ö va ü', tip: 'Ü uchun i deb turib, lablarni u dagidek dumaloqlang. Ö uchun e deb turib, lablarni o‘ dagidek qiling.', items: [
      ['Güle güle!', 'Xayr!'], ['Gözlüğüm nerede?', 'Ko‘zoynagim qayerda?'], ['Bugün günlerden ne?', 'Bugun haftaning qaysi kuni?'],
      ['Süt içiyorum.', 'Sut ichyapman.'], ['Köyde yaşıyorlar.', 'Ular qishloqda yashaydi.'], ['Öğretmenim çok güler yüzlü.', 'O‘qituvchim juda xushchaqchaq.']] },
    { name: 'ğ', tip: 'Bu g‘ emas: o‘zi deyarli o‘qilmaydi, oldingi unlini cho‘zadi. Dağ — daa.', items: [
      ['Yağmur yağıyor.', 'Yomg‘ir yog‘yapti.'], ['Dağ çok yüksek.', 'Tog‘ juda baland.'], ['Ağaç yeşil.', 'Daraxt yashil.'],
      ['Doğru söylüyorsun.', 'To‘g‘ri aytyapsan.'], ['Oğlum okula gidiyor.', 'O‘g‘lim maktabga ketyapti.'], ['Başım ağrıyor.', 'Boshim og‘riyapti.']] },
    { name: 'c, ç, ş', tip: 'C o‘zbekcha j, ç — ch, ş — sh.', items: [
      ['Çay içer misin?', 'Choy ichasanmi?'], ['Çocuklar bahçede.', 'Bolalar hovlida.'], ['Teşekkür ederim.', 'Rahmat.'],
      ['Gece çok soğuk.', 'Tun juda sovuq.'], ['Hoş geldiniz!', 'Xush kelibsiz!'], ['Cuma akşamı çalışıyorum.', 'Juma oqshomi ishlayman.']] },
    { name: 'v va h', tip: 'V juda yumshoq, tishlar labga yengil tegadi. H har doim aytiladi, lekin o‘zbekcha x ga aylanmasin.', items: [
      ['Merhaba, nasılsın?', 'Salom, qalaysan?'], ['Evet, var.', 'Ha, bor.'], ['Hava çok sıcak.', 'Havo juda issiq.'],
      ['Tavuk çorbası var mı?', 'Tovuq sho‘rva bormi?'], ['Hayır, hasta değilim.', 'Yo‘q, kasal emasman.'], ['Kahve mi, çay mı?', 'Qahvami, choymi?']] },
  ] },
};
