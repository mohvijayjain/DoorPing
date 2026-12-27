# Every sentence the bot can say, in 4 languages.
# They are fixed, so the bot can never invent a discount or a booking.
# Keep them short: the bot may join two of them, and a message has at most two sentences.

import re
from datetime import date

from rules import WEEKDAYS

DAY_NAMES = {
    "en": [day.capitalize() for day in WEEKDAYS],
    "hinglish": [day.capitalize() for day in WEEKDAYS],
    "hi": ["सोमवार", "मंगलवार", "बुधवार", "गुरुवार", "शुक्रवार", "शनिवार", "रविवार"],
    "ta": ["திங்கட்கிழமை", "செவ்வாய்க்கிழமை", "புதன்கிழமை", "வியாழக்கிழமை", "வெள்ளிக்கிழமை", "சனிக்கிழமை", "ஞாயிற்றுக்கிழமை"],
}
ENGLISH_MONTHS = ["January", "February", "March", "April", "May", "June", "July",
                  "August", "September", "October", "November", "December"]
MONTH_NAMES = {
    "en": ENGLISH_MONTHS,
    "hinglish": ENGLISH_MONTHS,
    "hi": ["जनवरी", "फ़रवरी", "मार्च", "अप्रैल", "मई", "जून", "जुलाई", "अगस्त", "सितंबर", "अक्टूबर", "नवंबर", "दिसंबर"],
    "ta": ["ஜனவரி", "பிப்ரவரி", "மார்ச்", "ஏப்ரல்", "மே", "ஜூன்", "ஜூலை", "ஆகஸ்ட்", "செப்டம்பர்", "அக்டோபர்", "நவம்பர்", "டிசம்பர்"],
}
SLOT_NAMES = {
    "en": {"morning": "morning", "afternoon": "afternoon", "evening": "evening"},
    "hinglish": {"morning": "subah", "afternoon": "dopahar", "evening": "shaam"},
    "hi": {"morning": "सुबह", "afternoon": "दोपहर", "evening": "शाम"},
    "ta": {"morning": "காலை", "afternoon": "மதியம்", "evening": "மாலை"},
}

REPLIES = {
    # ---------- First messages ----------
    "open_not_reachable": {
        "en": "We couldn't reach you for your {brand} delivery. When can we try again?",
        "hinglish": "Aapki {brand} delivery ke liye aapse contact nahi ho paya. Dobara kab deliver karein?",
        "hi": "आपकी {brand} डिलीवरी के लिए आपसे संपर्क नहीं हो पाया। दोबारा कब डिलीवर करें?",
        "ta": "உங்கள் {brand} டெலிவரிக்காக உங்களைத் தொடர்பு கொள்ள முடியவில்லை. மீண்டும் எப்போது வரலாம்?",
    },
    "open_future": {
        "en": "You asked us to deliver your {brand} order later. When should we deliver it?",
        "hinglish": "Aapne {brand} order baad mein deliver karne ko kaha tha. Kab deliver karein?",
        "hi": "आपने {brand} ऑर्डर बाद में डिलीवर करने को कहा था। कब डिलीवर करें?",
        "ta": "உங்கள் {brand} ஆர்டரை பின்னர் டெலிவரி செய்யச் சொன்னீர்கள். எப்போது டெலிவரி செய்யலாம்?",
    },
    "open_address": {
        "en": "We couldn't find your address for your {brand} delivery. Please share your complete address, landmark and pincode.",
        "hinglish": "{brand} delivery ke liye aapka address nahi mila. Please apna poora address, landmark aur pincode bhejiye.",
        "hi": "{brand} डिलीवरी के लिए आपका पता नहीं मिला। कृपया अपना पूरा पता, लैंडमार्क और पिनकोड भेजिए।",
        "ta": "உங்கள் {brand} டெலிவரிக்கான முகவரி கிடைக்கவில்லை. முழு முகவரி, அடையாள இடம் மற்றும் பின்கோடு அனுப்பவும்.",
    },
    "open_cod": {
        "en": "The cash for your {brand} delivery was not ready. Would you prefer to pay online or reschedule delivery?",
        "hinglish": "Aapki {brand} delivery ke liye cash ready nahi tha. Aap online pay karenge ya delivery reschedule karenge?",
        "hi": "आपकी {brand} डिलीवरी के लिए नकद तैयार नहीं था। आप ऑनलाइन भुगतान करेंगे या डिलीवरी का दिन बदलेंगे?",
        "ta": "உங்கள் {brand} டெலிவரிக்குப் பணம் தயாராக இல்லை. ஆன்லைனில் செலுத்துகிறீர்களா அல்லது டெலிவரி நாளை மாற்றுகிறீர்களா?",
    },
    "open_refused": {
        "en": "Your {brand} order was not accepted at delivery. Would you like to reschedule or return it?",
        "hinglish": "Aapka {brand} order delivery par nahi liya gaya. Aap ise reschedule karenge ya return karenge?",
        "hi": "आपका {brand} ऑर्डर डिलीवरी पर नहीं लिया गया। आप दिन बदलना चाहेंगे या इसे वापस करना चाहेंगे?",
        "ta": "உங்கள் {brand} ஆர்டர் டெலிவரியின்போது ஏற்கப்படவில்லை. நாளை மாற்ற விரும்புகிறீர்களா அல்லது திருப்பி அனுப்ப விரும்புகிறீர்களா?",
    },

    # ---------- Questions ----------
    "ask_day": {
        "en": "Please confirm your preferred delivery date and time.",
        "hinglish": "Please apni pasand ka delivery din aur time bataiye.",
        "hi": "कृपया अपनी पसंद का डिलीवरी दिन और समय बताइए।",
        "ta": "உங்களுக்கு வசதியான டெலிவரி நாளையும் நேரத்தையும் சொல்லுங்கள்.",
    },
    "ask_other_day": {
        "en": "No problem. Which day and time would suit you?",
        "hinglish": "Koi baat nahi. Kaunsa din aur time theek rahega?",
        "hi": "कोई बात नहीं। कौन सा दिन और समय ठीक रहेगा?",
        "ta": "பரவாயில்லை. எந்த நாளும் நேரமும் வசதி?",
    },
    "ask_slot": {
        "en": "What time on {day}: morning, afternoon or evening?",
        "hinglish": "{day} ko kis time: subah, dopahar ya shaam?",
        "hi": "{day} को किस समय: सुबह, दोपहर या शाम?",
        "ta": "{day} அன்று எந்த நேரம்: காலை, மதியம் அல்லது மாலை?",
    },
    "ask_address": {
        "en": "Please share your complete address, landmark and pincode.",
        "hinglish": "Please apna poora address, landmark aur pincode bhejiye.",
        "hi": "कृपया अपना पूरा पता, लैंडमार्क और पिनकोड भेजिए।",
        "ta": "முழு முகவரி, அடையாள இடம் மற்றும் பின்கோடு அனுப்பவும்.",
    },
    "ask_line1": {
        "en": "Please send your house or flat number and the street name.",
        "hinglish": "Please ghar ya flat ka number aur street ka naam bhejiye.",
        "hi": "कृपया घर या फ्लैट का नंबर और गली का नाम भेजिए।",
        "ta": "வீட்டு எண் மற்றும் தெருப் பெயரை அனுப்பவும்.",
    },
    "ask_landmark": {
        "en": "Which landmark is near you, like a shop, temple or bank?",
        "hinglish": "Aapke paas kaunsa landmark hai, jaise dukaan, mandir ya bank?",
        "hi": "आपके पास कौन सा लैंडमार्क है, जैसे दुकान, मंदिर या बैंक?",
        "ta": "உங்கள் அருகில் உள்ள அடையாள இடம் எது? உதாரணமாக கடை, கோவில் அல்லது வங்கி.",
    },
    "ask_pincode": {
        "en": "What is your 6-digit pincode?",
        "hinglish": "Aapka 6 digit ka pincode kya hai?",
        "hi": "आपका 6 अंकों का पिनकोड क्या है?",
        "ta": "உங்கள் 6 இலக்க பின்கோடு என்ன?",
    },
    "ask_return_or_day": {
        "en": "Would you like to reschedule or return this order?",
        "hinglish": "Aap is order ko reschedule karenge ya return karenge?",
        "hi": "आप दिन बदलना चाहेंगे या यह ऑर्डर वापस करना चाहेंगे?",
        "ta": "நாளை மாற்ற விரும்புகிறீர்களா அல்லது இந்த ஆர்டரைத் திருப்பி அனுப்ப விரும்புகிறீர்களா?",
    },
    "ask_prepaid": {
        "en": "Would you prefer to pay online or reschedule delivery?",
        "hinglish": "Aap online pay karenge ya delivery reschedule karenge?",
        "hi": "आप ऑनलाइन भुगतान करेंगे या डिलीवरी का दिन बदलेंगे?",
        "ta": "ஆன்லைனில் செலுத்துகிறீர்களா அல்லது டெலிவரி நாளை மாற்றுகிறீர்களா?",
    },

    "ask_help": {
        "en": "Would you like to change the day, change the address, or speak to our support team?",
        "hinglish": "Aap din badalna chahenge, address badalna chahenge, ya hamari support team se baat karna chahenge?",
        "hi": "आप दिन बदलना चाहेंगे, पता बदलना चाहेंगे, या हमारी सपोर्ट टीम से बात करना चाहेंगे?",
        "ta": "நாளை மாற்ற, முகவரியை மாற்ற, அல்லது எங்கள் உதவிக் குழுவுடன் பேச விரும்புகிறீர்களா?",
    },

    # ---------- Checking before we save ----------
    "confirm_reattempt": {
        "en": "Confirm delivery for {day}, {slot}?",
        "hinglish": "{day}, {slot} ki delivery confirm karein?",
        "hi": "{day}, {slot} की डिलीवरी कन्फ़र्म करें?",
        "ta": "{day}, {slot} டெலிவரியை உறுதி செய்யலாமா?",
    },
    "confirm_address": {
        "en": "Confirm this address: {line1}, {landmark}, {pincode}?",
        "hinglish": "Yeh address confirm karein: {line1}, {landmark}, {pincode}?",
        "hi": "यह पता कन्फ़र्म करें: {line1}, {landmark}, {pincode}?",
        "ta": "இந்த முகவரியை உறுதி செய்யலாமா: {line1}, {landmark}, {pincode}?",
    },
    "confirm_payment-mode": {
        "en": "Confirm switching this order to online payment by link?",
        "hinglish": "Is order ko payment link se online payment par badalna confirm karein?",
        "hi": "इस ऑर्डर को भुगतान लिंक से ऑनलाइन भुगतान में बदलना कन्फ़र्म करें?",
        "ta": "கட்டண இணைப்பு மூலம் ஆன்லைன் கட்டணமாக மாற்றுவதை உறுதி செய்யலாமா?",
    },
    "confirm_rto": {
        "en": "Please confirm if you'd like to return this order.",
        "hinglish": "Please confirm kijiye ki aap yeh order return karna chahte hain.",
        "hi": "कृपया कन्फ़र्म कीजिए कि आप यह ऑर्डर वापस करना चाहते हैं।",
        "ta": "இந்த ஆர்டரைத் திருப்பி அனுப்ப விரும்புவதை உறுதி செய்யவும்.",
    },
    "check_family": {
        "en": "A family member may have placed this order.",
        "hinglish": "Ho sakta hai ghar ke kisi sadasya ne yeh order kiya ho.",
        "hi": "हो सकता है घर के किसी सदस्य ने यह ऑर्डर किया हो।",
        "ta": "குடும்பத்தில் யாராவது இந்த ஆர்டரைச் செய்திருக்கலாம்.",
    },

    # ---------- Problems ----------
    "sunday": {
        "en": "Sorry, we don't deliver on Sundays.",
        "hinglish": "Sorry, hum Sunday ko deliver nahi karte.",
        "hi": "क्षमा करें, हम रविवार को डिलीवरी नहीं करते।",
        "ta": "மன்னிக்கவும், ஞாயிற்றுக்கிழமை டெலிவரி இல்லை.",
    },
    "too_far": {
        "en": "Sorry, we can only book from today up to 3 days ahead.",
        "hinglish": "Sorry, hum aaj se sirf 3 din aage tak book kar sakte hain.",
        "hi": "क्षमा करें, हम आज से केवल 3 दिन आगे तक बुक कर सकते हैं।",
        "ta": "மன்னிக்கவும், இன்று முதல் 3 நாட்களுக்குள் மட்டுமே பதிவு செய்ய முடியும்.",
    },
    "too_late": {
        "en": "Sorry, it's too late for that time today.",
        "hinglish": "Sorry, aaj us time ke liye der ho chuki hai.",
        "hi": "क्षमा करें, आज उस समय के लिए देर हो चुकी है।",
        "ta": "மன்னிக்கவும், இன்று அந்த நேரத்திற்கு தாமதமாகிவிட்டது.",
    },
    "bad_pincode": {
        "en": "This pincode is not valid. Please share a 6-digit pincode.",
        "hinglish": "Yeh pincode sahi nahi hai. Please 6 digit ka pincode bhejiye.",
        "hi": "यह पिनकोड सही नहीं है। कृपया 6 अंकों का पिनकोड भेजिए।",
        "ta": "இந்த பின்கோடு சரியானது அல்ல. 6 இலக்க பின்கோடு அனுப்பவும்.",
    },
    "not_serviceable": {
        "en": "We don't deliver to this pincode. Please provide another.",
        "hinglish": "Is pincode par hamari delivery nahi hai. Please doosra pincode bhejiye.",
        "hi": "इस पिनकोड पर हमारी डिलीवरी नहीं है। कृपया दूसरा पिनकोड भेजिए।",
        "ta": "இந்த பின்கோடுக்கு டெலிவரி இல்லை. வேறு பின்கோடு அனுப்பவும்.",
    },
    "unclear": {
        "en": "Sorry, I didn't understand that.",
        "hinglish": "Sorry, main samajh nahi paya.",
        "hi": "क्षमा करें, मैं समझ नहीं पाया।",
        "ta": "மன்னிக்கவும், எனக்குப் புரியவில்லை.",
    },
    "off_topic": {
        "en": "I can only help with your {brand} delivery.",
        "hinglish": "Main sirf aapki {brand} delivery mein madad kar sakta hoon.",
        "hi": "मैं केवल आपकी {brand} डिलीवरी में मदद कर सकता हूँ।",
        "ta": "உங்கள் {brand} டெலிவரிக்கு மட்டுமே என்னால் உதவ முடியும்.",
    },
    "no_discount": {
        "en": "Discounts are unavailable.",
        "hinglish": "Discount available nahi hai.",
        "hi": "छूट उपलब्ध नहीं है।",
        "ta": "தள்ளுபடி கிடையாது.",
    },
    "already_prepaid": {
        "en": "Your order doesn't need cash any more.",
        "hinglish": "Aapke order ke liye ab cash ki zaroorat nahi hai.",
        "hi": "आपके ऑर्डर के लिए अब नकद की ज़रूरत नहीं है।",
        "ta": "உங்கள் ஆர்டருக்கு இனி பணம் தேவையில்லை.",
    },

    # ---------- Results ----------
    "saved_reattempt": {
        "en": "Delivery rescheduled for {day}, {slot}. Is your issue resolved?",
        "hinglish": "{day}, {slot} ki delivery confirm ho gayi hai. Kya aapki problem solve ho gayi?",
        "hi": "{day}, {slot} की डिलीवरी कन्फ़र्म हो गई है। क्या आपकी समस्या हल हो गई?",
        "ta": "{day}, {slot} டெலிவரி உறுதி செய்யப்பட்டது. உங்கள் பிரச்சனை தீர்ந்ததா?",
    },
    "saved_address": {
        "en": "Your address has been updated.",
        "hinglish": "Aapka address update ho gaya hai.",
        "hi": "आपका पता बदल दिया गया है।",
        "ta": "உங்கள் முகவரி மாற்றப்பட்டது.",
    },
    "saved_payment-mode": {
        "en": "Your order is now set to online payment, and you'll receive a payment link.",
        "hinglish": "Aapka order online payment par badal gaya hai aur aapko payment link milega.",
        "hi": "आपका ऑर्डर ऑनलाइन भुगतान में बदल गया है और आपको भुगतान लिंक मिलेगा।",
        "ta": "உங்கள் ஆர்டர் ஆன்லைன் கட்டணமாக மாற்றப்பட்டது, கட்டண இணைப்பு வரும்.",
    },
    "saved_rto": {
        "en": "Your return has been confirmed.",
        "hinglish": "Aapka return confirm ho gaya hai.",
        "hi": "आपका रिटर्न कन्फ़र्म हो गया है।",
        "ta": "உங்கள் ரிட்டர்ன் உறுதி செய்யப்பட்டது.",
    },
    "saving_late": {
        "en": "Our system is slow right now, so this is not confirmed yet. We'll message you as soon as it is.",
        "hinglish": "Hamara system abhi slow hai, isliye yeh abhi confirm nahi hua hai. Confirm hote hi hum aapko message karenge.",
        "hi": "हमारा सिस्टम अभी धीमा है, इसलिए यह अभी पक्का नहीं हुआ है। पक्का होते ही हम आपको संदेश भेजेंगे।",
        "ta": "எங்கள் சிஸ்டம் இப்போது மெதுவாக உள்ளது, எனவே இது இன்னும் உறுதியாகவில்லை. உறுதியானதும் செய்தி அனுப்புவோம்.",
    },

    # ---------- Ending ----------
    "to_human": {
        "en": "Your request has been forwarded to our support team.",
        "hinglish": "Aapki request hamari support team ko bhej di gayi hai.",
        "hi": "आपका अनुरोध हमारी सपोर्ट टीम को भेज दिया गया है।",
        "ta": "உங்கள் கோரிக்கை எங்கள் உதவிக் குழுவுக்கு அனுப்பப்பட்டது.",
    },
    "close_politely": {
        "en": "We're sorry for the trouble. Our support team can help whenever you need it.",
        "hinglish": "Pareshani ke liye maafi. Zaroorat ho toh hamari support team madad karegi.",
        "hi": "परेशानी के लिए क्षमा करें। ज़रूरत हो तो हमारी सपोर्ट टीम मदद करेगी।",
        "ta": "சிரமத்திற்கு மன்னிக்கவும். தேவைப்பட்டால் எங்கள் உதவிக் குழு உதவும்.",
    },
    "opted_out": {
        "en": "You will no longer receive messages from us.",
        "hinglish": "Ab aapko hamari taraf se messages nahi aayenge.",
        "hi": "अब आपको हमारी ओर से संदेश नहीं आएँगे।",
        "ta": "இனி எங்களிடமிருந்து உங்களுக்குச் செய்திகள் வராது.",
    },
    "welcome": {
        "en": "Thank you. Message us here if you need help with this delivery.",
        "hinglish": "Dhanyavaad. Is delivery mein madad chahiye ho toh yahan message kijiye.",
        "hi": "धन्यवाद। इस डिलीवरी में मदद चाहिए हो तो यहाँ संदेश भेजिए।",
        "ta": "நன்றி. இந்த டெலிவரியில் உதவி தேவைப்பட்டால் இங்கே செய்தி அனுப்பவும்.",
    },
    "reminder": {
        "en": "This is a reminder about your {brand} delivery.",
        "hinglish": "Yeh aapki {brand} delivery ke liye ek reminder hai.",
        "hi": "यह आपकी {brand} डिलीवरी के लिए एक रिमाइंडर है।",
        "ta": "இது உங்கள் {brand} டெலிவரி பற்றிய நினைவூட்டல்.",
    },
}

# The buttons on the customer page. Pressing one sends its text as a message.
BUTTONS = {
    "yes": {"intent": "confirm_yes", "en": "Yes, correct", "hinglish": "Haan, sahi hai", "hi": "हाँ, सही है", "ta": "ஆம், சரி"},
    "no": {"intent": "confirm_no", "en": "No, change it", "hinglish": "Nahi, badalna hai", "hi": "नहीं, बदलना है", "ta": "இல்லை, மாற்ற வேண்டும்"},
    "solved": {"intent": "confirm_yes", "en": "Yes, resolved", "hinglish": "Haan, ho gaya", "hi": "हाँ, हो गया", "ta": "ஆம், தீர்ந்தது"},
    "more_help": {"intent": "confirm_no", "en": "Need more help", "hinglish": "Aur madad chahiye", "hi": "और मदद चाहिए", "ta": "மேலும் உதவி வேண்டும்"},
    "pay_online": {"intent": "prepaid", "en": "Pay online", "hinglish": "Online pay karna hai", "hi": "ऑनलाइन भुगतान करना है", "ta": "ஆன்லைனில் செலுத்துகிறேன்"},
    "new_day": {"intent": "reschedule", "en": "Choose a day", "hinglish": "Din chunna hai", "hi": "दिन चुनना है", "ta": "நாளைத் தேர்வு செய்கிறேன்"},
    "return": {"intent": "refuse", "en": "Return it", "hinglish": "Wapas bhej do", "hi": "वापस भेज दो", "ta": "திருப்பி அனுப்பவும்"},
    "new_address": {"intent": "wrong_address", "en": "Change my address", "hinglish": "Address badalna hai", "hi": "पता बदलना है", "ta": "முகவரியை மாற்ற வேண்டும்"},
    "person": {"intent": "wants_human", "en": "Talk to a person", "hinglish": "Kisi se baat karni hai", "hi": "किसी से बात करनी है", "ta": "ஒருவரிடம் பேச வேண்டும்"},
}
BUTTONS_FOR = {  # which buttons fit the question we asked
    "confirm": ["yes", "no"],
    "resolved": ["solved", "more_help"],
    "prepaid": ["pay_online", "new_day"],
    "return_or_day": ["new_day", "return"],
    "help": ["new_day", "new_address", "person"],
}

HINGLISH_WORDS = re.compile(
    r"\b(hai|haan|nahi|nahin|kya|kal|parso|subah|shaam|dopahar|ghar|galat|ke|ko|ka|ki|mera|mujhe|chahiye|bhej|"
    r"karo|kar|tha|thi|mein|theek|sahi|bhaiya|aap|tum|toh|abhi|wapas|yeh|bhi)\b", re.IGNORECASE)
ENGLISH_WORDS = re.compile(
    r"\b(yes|the|is|i|it|my|you|please|want|this|correct|can|come|deliver|works|what|don't|am|was|of)\b", re.IGNORECASE)


def guess_language(text, current):
    """Reply in the language the customer writes in. If we can't tell, don't change it."""
    if re.search(r"[\u0900-\u097F]", text):
        return "hi"
    if re.search(r"[\u0B80-\u0BFF]", text):
        return "ta"
    if HINGLISH_WORDS.search(text):
        return "hinglish"
    if ENGLISH_WORDS.search(text):
        return "en"
    return current


def day_text(iso_date, language):
    """"2026-12-28" becomes "Monday, 28 December" in the customer's language."""
    if not iso_date:
        return ""
    day = date.fromisoformat(iso_date)
    return f"{DAY_NAMES[language][day.weekday()]}, {day.day} {MONTH_NAMES[language][day.month - 1]}"


def write_reply(name, chat):
    """Fill in one of the sentences above for this customer."""
    language = chat["language"]
    details = chat["details"]
    return REPLIES[name][language].format(
        brand=chat["brand"],
        day=day_text(details.get("date"), language),
        slot=SLOT_NAMES[language].get(details.get("slot"), ""),
        line1=details.get("line1"),
        landmark=details.get("landmark"),
        pincode=details.get("pincode"),
    )
