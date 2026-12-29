"""Word lists. Improving these is the easiest way to improve the tool."""

# English words that must keep their exact spelling.
ENGLISH = frozenset("""
a about academy account ad admission after age agency air all an and android app apple
are area at auto baby back bag bakery bank bar battery beauty bed bedroom before best
big bike bill birthday black blood blouse blue board boat body book box boy boys brand
bride bridal budget building bus business buy by cafe cake cakes camera car card cards
care case catering center centre certificate change charge charger cheap check chicken
child children city class classes classic cleaner cleaning clinic cloth clothes clothing
coaching coat coffee college color colour combo company computer cook cooker cooking
cooler cost cotton course courses cream credit cup custom cut cycle dance date day deal
decoration delivery dental dentist design designer designs diet digital dinner discount
doctor door dress driver driving dry earphone easy education egg electric electrician
engagement english exam exercise eye face fan fashion fast fee fees fish fitness flat
floor flower flowers food foot for form frame free fresh fridge from full furniture game
garden gas gift gifts girl girls glass gold good green groom grocery gym hair haircut
half hall hand head health heater hill home hospital hostel hot hotel house how ice idea
ideas in india indian insurance interior internet is iron jacket jeans jewellery jewelry
job jobs kids kit kitchen lab lace ladies lamp laptop leather led lens less light
lights list loan local logo long low lunch machine maid makeup making man manufacturer
marble market marriage mattress medical medicine meeting men menu mess metal mini mobile
model modern money monthly motor movie music nail name near new night number nurse of
offer office oil old on online open opening order organic packing paint painter paper
parlor parlour parts party pass pen perfume pet phone photo photographer photography pizza
places plan plant plastic play plot plumber pool power price prices print printing
product products property quality rate rates recipe recipes red rent rental repair report
restaurant review reviews rice ring road room salary sale salon scheme school seat second
sell seller service services set shirt shoe shoes shop shopping shops short silk silver
simple size skin skirt small sofa software solar song sport sports start station status
steel stitching stock store study style suit suits sweet sweets table tailor tank tea
teacher tempo test tiffin tile tiles time to today tool tools top tour toy toys training
transport travel tree trip truck tuition tv two tyre uniform used van vehicle video view
wall wallpaper wash washing watch water wedding weight white wholesale wife window winter
with woman women wood wooden work world year yoga young

better biscuit bitter bottle bowl bread broker bucket butter button cabinet carpet carton cheese
chocolate copper counter curtain cutter dealer desk dresses filter finance frames furnace garage
glasses glove gloves grinder guitar helmet jeep juice juicer kettle ladder letter litter locker
mask meter mirror mixer necklace needle normal oven packet painting pasta pencil petal petrol
pillow pipe plate plumbing pocket poster powder printer pump rack robber roller rubber
sandal sandals sheep sheet ship slipper slippers sleeper sleepers socks spare speaker spray
stand sticker stickers stove strap sugar supplier syrup tablet tablets ticket tickets towel tray
trouser trousers umbrella vine wallet welding wheel wine wire zip spelling boxes stats
""".split())

# Irregular spellings that sound rules cannot join. Value is the shared key.
_ALIAS_GROUPS = {
    "me": "me mein main mai mei men",
    "hai": "hai he hain h",
    "nahi": "nahi nahin nhi nahee nahii nehi",
    "yaha": "yaha yahan yahaan yahaa",
    "kaha": "kaha kahan kahaan kahaa",
    "kya": "kya kyaa",
    "khansi": "khansi khasi khaansi khaasi khaansee",
    "son": "son soan",  # soan papdi
    "gaon": "gaon gaanv gaav ganv gaanw gaaon",
    "aur": "aur or",
    "ke": "ke k",
    "ki": "ki kee",
    "bahut": "bahut bohot bahot bohut",
    "saree": "saree sari sadee saadee saaree sarees",
    "color": "color colour",
    "center": "center centre",
    "parlor": "parlor parlour",
    "jewelry": "jewelry jewellery jewelery jewellry",
}
ALIASES = {
    word: key for key, words in _ALIAS_GROUPS.items() for word in words.split()
}
# "men" is a real search word ("men shoes"); do not read it as "mein".
del ALIASES["men"]

# Common misspellings that the one-letter rule in typos.py cannot fix safely.
_KNOWN_TYPOS = {
    "restaurant": "resturant resturent restorent restaurent",
    "wedding": "weding", "plumber": "plumer plumbar", "mobile": "mobail moblie mobil",
    "laptop": "leptop labtop", "beauty": "beuty buety",
    "jewelry": "jwellery jwelry jewellary jewelary jwellary",
    "photographer": "photografer fotographer", "business": "bussiness buisness busines",
    "tuition": "tution", "catering": "katering", "coaching": "coching",
    "furniture": "furnitur farniture", "electrician": "electrition", "medicine": "medicin medicen",
}
ALIASES |= {typo: word for word, typos in _KNOWN_TYPOS.items() for typo in typos.split()}

# Pairs that the vowel rules would wrongly join.
DISTINCT = {
    "kam": "kam", "kaam": "kaam",        # less / work
    "sat": "sat", "saat": "saat",        # essence / seven
    "din": "din", "deen": "deen",        # day / faith
    "pata": "pata", "patta": "patta",    # address / leaf
    "mel": "mel", "mail": "mail",
    "gana": "gana", "ganna": "ganna", "ganne": "ganne",  # song / sugarcane
    "kia": "kia", "kiya": "kiya",        # car brand / did
    "logon": "logon",                    # people, not an English "logo"
}

# "main" is usually Hindi (in, I). Before these words it is English: "main door".
AFTER_ENGLISH_MAIN = frozenset("door doors gate gates road switch line course".split())

# Words whose Devanagari form the sound rules get wrong, mostly English ones.
# Written without the nukta dot.
LOANWORDS = {
    "मोबाइल": "mobile", "मोबाईल": "mobile", "फोन": "phone", "प्राइस": "price",
    "रेट": "rate", "ऑनलाइन": "online", "केक": "cake", "होटल": "hotel",
    "शॉप": "shop", "डिजाइन": "design", "डिजाईन": "design", "फोटो": "photo",
    "कोचिंग": "coaching", "सेंटर": "center", "टिफिन": "tiffin",
    "सर्विस": "service", "रेसिपी": "recipe", "डॉक्टर": "doctor",
    "क्लिनिक": "clinic", "पार्लर": "parlor", "ब्यूटी": "beauty",
    "होम": "home", "डिलीवरी": "delivery", "फर्नीचर": "furniture",
    "साइकिल": "cycle", "बाइक": "bike", "कार": "car", "लैपटॉप": "laptop",
    "स्कूल": "school", "बेस्ट": "best", "कार्ड": "card", "बिजनेस": "business",
    "मशीन": "machine", "सूट": "suit", "कोर्स": "course", "लोन": "loan",
    "फ्रिज": "fridge", "मेकअप": "makeup", "ड्रेस": "dress", "ऑर्डर": "order", "आर्डर": "order",
    "ब्लाउज": "blouse", "रिपेयर": "repair", "रिपेयरिंग": "repairing", "हॉस्पिटल": "hospital",
    "टैबलेट": "tablet", "टेबलेट": "tablet", "सिरप": "syrup", "क्रीम": "cream", "शैंपू": "shampoo",
    "शैम्पू": "shampoo", "ऑयल": "oil", "हेयर": "hair", "स्टाइल": "style", "फैशन": "fashion",
    "जिम": "gym", "योगा": "yoga", "ऐप": "app", "एप": "app", "क्लास": "class", "ट्यूशन": "tuition",
    "टीचर": "teacher", "एग्जाम": "exam", "कॉलेज": "college", "हॉस्टल": "hostel", "रूम": "room",
    "किचन": "kitchen", "बेड": "bed", "सोफा": "sofa", "टेबल": "table", "अलमीरा": "almirah",
    "पेंट": "paint", "प्लंबर": "plumber", "इलेक्ट्रिशियन": "electrician", "वाशिंग": "washing",
    "कूलर": "cooler", "गैस": "gas", "टीवी": "tv", "कैमरा": "camera", "चार्जर": "charger",
    "बैटरी": "battery", "टायर": "tyre", "ट्रक": "truck", "स्कूटी": "scooty", "टैक्सी": "taxi",
    "ट्रेन": "train", "टिकट": "ticket", "पिज्जा": "pizza", "रेस्टोरेंट": "restaurant",
    "बेकरी": "bakery", "जूस": "juice", "चॉकलेट": "chocolate", "बर्थडे": "birthday",
    "पार्टी": "party", "गिफ्ट": "gift", "वेडिंग": "wedding", "ज्वेलरी": "jewelry",
    "जींस": "jeans", "शर्ट": "shirt", "जैकेट": "jacket", "बैग": "bag", "इंश्योरेंस": "insurance",
    "बैंक": "bank", "ऑफिस": "office", "कंपनी": "company", "ट्रेनिंग": "training",
    "इंटरनेट": "internet", "कंप्यूटर": "computer", "प्रिंटर": "printer", "वीडियो": "video",
    "बॉक्स": "box", "शुगर": "sugar", "फ्री": "free", "मिल्क": "milk", "मिलक": "milk", "मूवी": "movie", "स्पेलिंग": "spelling",
    "नंबर": "number", "नम्बर": "number", "लोगो": "logo", "लोगों": "logon",
    "नियर": "near", "मी": "me", "बिल": "bill", "मोटर": "motor",
}

# Words that carry no topic on their own.
STOPWORDS = frozenset(
    "ka ke ki ko se me hai aur lie par of for in the a an and to is with on at "
    "best top good".split()
)

# Search intent, looked up by spelling key. First match wins.
INTENTS = {
    "price": "price prices rate rates cost bhav kimat kitne kitna sasta saste sasti cheap budget fees fee".split(),
    "how-to": "kese tarika recipe recipes vidhi banane how upai".split(),
    "local": "near pas najdik dukan shop shops center store".split(),
    "buy": "buy order online delivery kharidna service services".split(),
}

# These mean "I want to order", even next to a word such as "near".
ORDERING = frozenset("order buy delivery kharidna".split())

# Words that usually mean the searcher is not a customer.
BLOCKED = frozenset(
    "job jobs vacancy salary song songs gana movie wallpaper lyrics meaning "
    "matlab shayari status game drawing pdf nokri spelling bahuvachan बहुवचन तुकांत".split()
)

# Words that add a detail to a search but do not need a page of their own.
DETAILS = frozenset(
    "per piece pieces pcs packet kg kgs kilo gm gms gram grams g ml litre half adha pav km m meter "
    "metre within open now today timing nearby by list tag menu many much app fresh small big "
    "famous india hota hoti aata wala wali wale".split()
)

# Festivals and events. People plan and buy for these separately, so they come first as a theme.
OCCASIONS = frozenset(
    "diwali deepavali rakhi rakshabandhan holi eid navratri karwachauth christmas wedding shadi "
    "birthday anniversary".split()
)
