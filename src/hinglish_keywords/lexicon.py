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
job jobs kids kit kitchen lab lace ladies lamp laptop leather led lehenga lens less light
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
""".split())

# Irregular spellings that sound rules cannot join. Value is the shared key.
_ALIAS_GROUPS = {
    "me": "me mein main mai mei men",
    "hai": "hai he hain h",
    "nahi": "nahi nahin nhi nahee nahii nehi",
    "yaha": "yaha yahan yahaan yahaa",
    "kaha": "kaha kahan kahaan kahaa",
    "kya": "kya kia kyaa",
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

# Pairs that the vowel rules would wrongly join.
DISTINCT = {
    "kam": "kam", "kaam": "kaam",        # less / work
    "sat": "sat", "saat": "saat",        # essence / seven
    "din": "din", "deen": "deen",        # day / faith
    "pata": "pata", "patta": "patta",    # address / leaf
    "mel": "mel", "mail": "mail",
}

# English words commonly written in Devanagari (written without the nukta dot).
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

# Words that usually mean the searcher is not a customer.
BLOCKED = frozenset(
    "job jobs vacancy salary song songs gana movie wallpaper lyrics meaning "
    "matlab shayari status game drawing pdf nokri".split()
)
