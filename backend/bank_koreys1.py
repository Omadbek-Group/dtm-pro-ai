"""
Koreys tili, grammatika (1-qism, faqat DTM): kelishik va o‘rin-vaqt qo‘shimchalari, 이다/아니다, inkor, zamonlar.
Mavzu nomlari Xitoy tilidagidek (spets.py). Savollar platforma uchun yozilgan, rasmiy variantlardan ko‘chirilmagan.
Har bir yozuv: (mavzu, savol, [TO‘G‘RI javob, xato, xato, xato], qiyinlik).
"""

ROWS = [
    # Yuklamalar: 은/는, 이/가, 을/를, 와/과, 도, 만
    ("Yuklamalar", "저는 매일 아침 우유___ 마셔요.", ["를", "을", "가", "에서"], -0.9),
    ("Yuklamalar", "제 동생___ 대학생이에요.", ["은", "는", "을", "를"], -0.8),
    ("Yuklamalar", "냉장고에 물___ 없어요.", ["이", "가", "을", "를"], -0.6),
    ("Yuklamalar", "시장에서 사과___ 바나나를 샀어요.", ["와", "과", "를", "부터"], -0.5),
    ("Yuklamalar", "저는 부모님___ 같이 살아요.", ["과", "와", "을", "에"], -0.3),
    ("Yuklamalar", "민수는 학생이에요. 지영이___ 학생이에요.", ["도", "만", "를", "에"], -0.5),
    ("Yuklamalar", "저는 고기도 생선도 안 먹고 채소___ 먹어요.", ["만", "에서", "가", "의"], 0.0),
    ("Yuklamalar", "A: 누가 창문을 열었어요?\nB: 제___ 열었어요.", ["가", "는", "를", "이"], 0.3),
    ("Yuklamalar", "Qaysi so‘zga qo‘shimcha noto‘g‘ri qo‘shilgan?", ["학생를", "선생님은", "친구가", "의자와"], -0.2),
    # Predloglar: 에, 에서, 부터, 까지
    ("Predloglar", "저는 아침 일곱 시___ 일어나요.", ["에", "에서", "을", "와"], -0.8),
    ("Predloglar", "언니는 도서관___ 책을 읽어요.", ["에서", "에", "을", "까지"], -0.4),
    ("Predloglar", "동생은 지금 집___ 있어요.", ["에", "에서", "을", "부터"], -0.3),
    ("Predloglar", "수업은 아홉 시___ 열두 시까지예요.", ["부터", "에", "만", "를"], -0.5),
    ("Predloglar", "우리 집___ 학교까지 걸어서 십 분 걸려요.", ["에서", "에", "를", "과"], 0.0),
    ("Predloglar", "월요일부터 금요일___ 학교에 가요.", ["까지", "에서", "에", "를"], -0.6),
    ("Predloglar", "이 의자___ 앉으세요.", ["에", "에서", "를", "와"], 0.1),
    ("Predloglar", "Qaysi so‘zga vaqt ma’nosidagi «에» qo‘shilmaydi?", ["어제", "월요일", "아침", "주말"], 0.4),
    # Fe’l: 이다/아니다, inkor, zamonlar
    ("Fe’l", "제 친구는 의사___.", ["예요", "이에요", "이예요", "에요"], 0.1),
    ("Fe’l", "저는 학생이 ___. 회사원이에요.", ["아니에요", "않아요", "못해요", "안이에요"], -0.3),
    ("Fe’l", "작년에 제 동생은 초등학생___.", ["이었어요", "였어요", "이에요", "일 거예요"], 0.4),
    ("Fe’l", "어제 학교 앞에서 친구를 ___.", ["만났어요", "만나요", "만날 거예요", "만나겠어요"], -0.7),
    ("Fe’l", "내일 친구하고 영화를 ___.", ["볼 거예요", "봤어요", "보았어요", "봤습니다"], -0.5),
    ("Fe’l", "저는 어제 할머니께 편지를 ___.", ["썼어요", "쓰었어요", "써요", "쓸 거예요"], 0.3),
    ("Fe’l", "«듣다» fe’lining o‘tgan zamon shaklini toping.", ["들었어요", "듣었어요", "들어요", "듣겠어요"], 0.5),
    ("Fe’l", "이 방은 별로 춥지 ___.", ["않아요", "못해요", "아니에요", "없어요"], 0.0),
    ("Fe’l", "«공부하다» fe’lining to‘g‘ri inkor shaklini toping.",
     ["공부 안 해요", "안 공부해요", "공부하지 안 해요", "공부 않아요"], 0.6),
    ("Fe’l", "«가다» fe’lining «-지 않다» bilan yasalgan o‘tgan zamon inkor shaklini toping.",
     ["가지 않았어요", "갔지 않았어요", "갔지 않아요", "가지 안았어요"], 0.6),
    # Gap qurilishi
    ("Gap qurilishi", "«Men kutubxonada kitob o‘qiyman» gapining to‘g‘ri tarjimasini toping.",
     ["저는 도서관에서 책을 읽어요.", "저는 도서관에 책을 읽어요.", "저는 도서관에서 책이 읽어요.", "저는 도서관을 책에서 읽어요."], -0.2),
    ("Gap qurilishi", "«Kecha do‘stim bilan kinoteatrga bordim» gapining to‘g‘ri tarjimasini toping.",
     ["어제 친구와 영화관에 갔어요.", "어제 친구와 영화관에 가요.", "어제 친구를 영화관에 갔어요.", "어제 친구과 영화관에 갔어요."], 0.1),
    ("Gap qurilishi", "«Bu mening sumkam emas» gapining to‘g‘ri tarjimasini toping.",
     ["이것은 제 가방이 아니에요.", "이것은 제 가방이 없어요.", "이것은 제 가방을 안 해요.", "이것은 제 가방이에요."], -0.1),
    ("Gap qurilishi", "«Men ham qahva ichmayman» gapining to‘g‘ri tarjimasini toping.",
     ["저도 커피를 안 마셔요.", "저는 커피도 안 마셔요.", "저만 커피를 안 마셔요.", "저도 커피를 안 마셨어요."], 0.4),
    ("Gap qurilishi", "«Men suza olmayman» gapining to‘g‘ri tarjimasini toping.",
     ["저는 수영을 못해요.", "저는 수영을 안 했어요.", "저는 수영이 아니에요.", "저는 수영을 좋아하지 않아요."], 0.2),
    ("Gap qurilishi", "Bo‘sh joylarga mos qo‘shimchalarni toping.\n저는 토요일___ 시장___ 과일을 샀어요.",
     ["에 / 에서", "에서 / 에", "을 / 에", "에 / 을"], 0.2),
    ("Gap qurilishi", "Bo‘sh joylarga mos qo‘shimchalarni toping.\n도서관은 아침 아홉 시___ 저녁 여섯 시___ 문을 열어요.",
     ["부터 / 까지", "까지 / 부터", "에 / 에서", "에서 / 를"], -0.1),
    ("Gap qurilishi", "Grammatik jihatdan to‘g‘ri gapni toping.",
     ["누나는 은행에서 일해요.", "누나는 은행에 일해요.", "누나은 은행에서 일해요.", "누나는 은행을 일해요."], 0.0),
    # Qiyoslash: 와/과 같다, 다르다
    ("Qiyoslash", "제 가방은 언니 가방___ 같아요.", ["과", "와", "을", "에서"], 0.2),
    ("Qiyoslash", "이 모자는 저 모자___ 색이 달라요.", ["와", "과", "를", "에"], 0.3),
]
