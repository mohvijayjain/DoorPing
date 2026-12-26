# Every sentence the bot can say, in 4 languages.
# They are fixed, so the bot can never invent a discount or a booking.

import re
from datetime import date

from rules import WEEKDAYS

DAY_NAMES = {
    "en": [day.capitalize() for day in WEEKDAYS],
    "hinglish": [day.capitalize() for day in WEEKDAYS],
    "hi": ["सोमवार", "मंगलवार", "बुधवार", "गुरुवार", "शुक्रवार", "शनिवार", "रविवार"],
    "ta": ["திங்கட்கிழமை", "செவ்வாய்க்கிழமை", "புதன்கிழமை", "வியாழக்கிழமை", "வெள்ளிக்கிழமை", "சனிக்கிழமை", "ஞாயிற்றுக்கிழமை"],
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
        "en": "Hi! We tried to deliver your {brand} order but couldn't reach you. Can we come on {offered_day}? If yes, morning, afternoon or evening?",
        "hinglish": "Namaste! Humne aapka {brand} order deliver karne ki koshish ki, par aapse baat nahi ho payi. Kya hum {offered_day} ko aa sakte hain? Subah, dopahar ya shaam?",
        "hi": "नमस्ते! हमने आपका {brand} ऑर्डर पहुँचाने की कोशिश की, पर आपसे संपर्क नहीं हो पाया। क्या हम {offered_day} को आ सकते हैं? सुबह, दोपहर या शाम?",
        "ta": "வணக்கம்! உங்கள் {brand} ஆர்டரை டெலிவரி செய்ய முயன்றோம், ஆனால் உங்களைத் தொடர்பு கொள்ள முடியவில்லை. {offered_day} அன்று வரலாமா? காலை, மதியம் அல்லது மாலை?",
    },
    "open_future": {
        "en": "Hi! You asked us to deliver your {brand} order later. Which day suits you, and morning, afternoon or evening?",
        "hinglish": "Namaste! Aapne {brand} order baad mein deliver karne ko kaha tha. Kaunsa din theek rahega, aur subah, dopahar ya shaam?",
        "hi": "नमस्ते! आपने अपना {brand} ऑर्डर बाद में पहुँचाने को कहा था। कौन सा दिन ठीक रहेगा, और सुबह, दोपहर या शाम?",
        "ta": "வணக்கம்! உங்கள் {brand} ஆர்டரை பின்னர் டெலிவரி செய்யச் சொன்னீர்கள். எந்த நாள் வசதி? காலை, மதியம் அல்லது மாலை?",
    },
    "open_address": {
        "en": "Hi! We couldn't find your address for your {brand} order. Please send your house number and street, a landmark, and the 6-digit pincode.",
        "hinglish": "Namaste! {brand} order ke liye humein aapka address nahi mila. Please ghar ka number aur street, landmark, aur 6 digit ka pincode bhejiye.",
        "hi": "नमस्ते! आपके {brand} ऑर्डर के लिए हमें आपका पता नहीं मिला। कृपया घर का नंबर और गली, लैंडमार्क, और 6 अंकों का पिनकोड भेजिए।",
        "ta": "வணக்கம்! உங்கள் {brand} ஆர்டருக்கான முகவரியைக் கண்டுபிடிக்க முடியவில்லை. வீட்டு எண் மற்றும் தெரு, அடையாள இடம், 6 இலக்க பின்கோடு ஆகியவற்றை அனுப்பவும்.",
    },
    "open_cod": {
        "en": "Hi! We couldn't deliver your {brand} order because the cash was not ready. Would you like to pay online instead? Or tell us a new day.",
        "hinglish": "Namaste! Cash ready nahi tha, isliye aapka {brand} order deliver nahi ho paya. Kya aap online pay karna chahenge? Ya naya din bataiye.",
        "hi": "नमस्ते! नकद तैयार न होने से आपका {brand} ऑर्डर नहीं पहुँच पाया। क्या आप ऑनलाइन भुगतान करना चाहेंगे? या नया दिन बताइए।",
        "ta": "வணக்கம்! பணம் தயாராக இல்லாததால் உங்கள் {brand} ஆர்டரை டெலிவரி செய்ய முடியவில்லை. ஆன்லைனில் செலுத்த விரும்புகிறீர்களா? அல்லது புதிய நாளைச் சொல்லுங்கள்.",
    },
    "open_refused": {
        "en": "Hi! Your {brand} order was not accepted at the door. Was there a problem? We can deliver it on another day, or return it.",
        "hinglish": "Namaste! Aapka {brand} order darwaze par nahi liya gaya. Kya koi problem thi? Hum kisi aur din deliver kar sakte hain, ya wapas bhej sakte hain.",
        "hi": "नमस्ते! आपका {brand} ऑर्डर नहीं लिया गया था। क्या कोई समस्या थी? हम किसी और दिन पहुँचा सकते हैं, या वापस भेज सकते हैं।",
        "ta": "வணக்கம்! உங்கள் {brand} ஆர்டர் ஏற்கப்படவில்லை. ஏதேனும் பிரச்சனையா? வேறு நாளில் டெலிவரி செய்யலாம், அல்லது திருப்பி அனுப்பலாம்.",
    },

    # ---------- Questions ----------
    "ask_day": {
        "en": "Can we deliver on {offered_day}? You can also tell me another day. Morning, afternoon or evening?",
        "hinglish": "Kya hum {offered_day} ko deliver kar dein? Aap koi aur din bhi bata sakte hain. Subah, dopahar ya shaam?",
        "hi": "क्या हम {offered_day} को पहुँचा दें? आप कोई और दिन भी बता सकते हैं। सुबह, दोपहर या शाम?",
        "ta": "{offered_day} அன்று டெலிவரி செய்யலாமா? வேறு நாளையும் சொல்லலாம். காலை, மதியம் அல்லது மாலை?",
    },
    "ask_other_day": {
        "en": "No problem. Which day suits you, and morning, afternoon or evening?",
        "hinglish": "Koi baat nahi. Kaunsa din theek rahega, aur subah, dopahar ya shaam?",
        "hi": "कोई बात नहीं। कौन सा दिन ठीक रहेगा, और सुबह, दोपहर या शाम?",
        "ta": "பரவாயில்லை. எந்த நாள் வசதி? காலை, மதியம் அல்லது மாலை?",
    },
    "ask_slot": {
        "en": "What time on {day}: morning, afternoon or evening?",
        "hinglish": "{day} ko kis time: subah, dopahar ya shaam?",
        "hi": "{day} को किस समय: सुबह, दोपहर या शाम?",
        "ta": "{day} அன்று எந்த நேரம்: காலை, மதியம் அல்லது மாலை?",
    },
    "ask_address": {
        "en": "Please send your full address: house number and street, a landmark, and the 6-digit pincode.",
        "hinglish": "Please apna poora address bhejiye: ghar ka number aur street, landmark, aur 6 digit ka pincode.",
        "hi": "कृपया अपना पूरा पता भेजिए: घर का नंबर और गली, लैंडमार्क, और 6 अंकों का पिनकोड।",
        "ta": "உங்கள் முழு முகவரியை அனுப்பவும்: வீட்டு எண் மற்றும் தெரு, அடையாள இடம், 6 இலக்க பின்கோடு.",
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
        "en": "Shall we deliver it on another day, or return it?",
        "hinglish": "Kya hum kisi aur din deliver karein, ya wapas bhej dein?",
        "hi": "क्या हम इसे किसी और दिन पहुँचाएँ, या वापस भेज दें?",
        "ta": "வேறு நாளில் டெலிவரி செய்யட்டுமா, அல்லது திருப்பி அனுப்பட்டுமா?",
    },
    "ask_prepaid": {
        "en": "Would you like to pay online, or choose a new day and pay cash?",
        "hinglish": "Aap online pay karenge, ya naya din chunkar cash denge?",
        "hi": "आप ऑनलाइन भुगतान करेंगे, या नया दिन चुनकर नकद देंगे?",
        "ta": "ஆன்லைனில் செலுத்துகிறீர்களா, அல்லது புதிய நாளில் பணமாகத் தருகிறீர்களா?",
    },

    "ask_help": {
        "en": "Sorry about that. What do you need? I can change the day or the address, or pass you to our team.",
        "hinglish": "Iske liye maafi. Aapko kya chahiye? Main din ya address badal sakta hoon, ya aapko hamari team se jod sakta hoon.",
        "hi": "इसके लिए क्षमा करें। आपको क्या चाहिए? मैं दिन या पता बदल सकता हूँ, या आपको हमारी टीम से जोड़ सकता हूँ।",
        "ta": "மன்னிக்கவும். உங்களுக்கு என்ன வேண்டும்? நாள் அல்லது முகவரியை மாற்றலாம், அல்லது எங்கள் குழுவுடன் இணைக்கலாம்.",
    },

    # ---------- Checking before we save ----------
    "confirm_reattempt": {
        "en": "So we'll deliver on {day} in the {slot}. Is that correct?",
        "hinglish": "Toh hum {day} ko {slot} mein deliver karenge. Sahi hai?",
        "hi": "तो हम {day} को {slot} में पहुँचाएँगे। क्या यह सही है?",
        "ta": "{day} அன்று {slot} டெலிவரி செய்கிறோம். சரியா?",
    },
    "confirm_address": {
        "en": "Your new address: {line1}. Landmark: {landmark}. Pincode: {pincode}. Is that correct?",
        "hinglish": "Aapka naya address: {line1}. Landmark: {landmark}. Pincode: {pincode}. Sahi hai?",
        "hi": "आपका नया पता: {line1}। लैंडमार्क: {landmark}। पिनकोड: {pincode}। क्या यह सही है?",
        "ta": "உங்கள் புதிய முகவரி: {line1}. அடையாள இடம்: {landmark}. பின்கோடு: {pincode}. சரியா?",
    },
    "confirm_payment-mode": {
        "en": "We'll change your order to online payment and send you a payment link. Shall I do that?",
        "hinglish": "Hum aapka order online payment par badal denge aur payment link bhejenge. Kar dein?",
        "hi": "हम आपका ऑर्डर ऑनलाइन भुगतान में बदल देंगे और भुगतान लिंक भेजेंगे। कर दें?",
        "ta": "உங்கள் ஆர்டரை ஆன்லைன் கட்டணமாக மாற்றி, கட்டண இணைப்பை அனுப்புவோம். செய்யட்டுமா?",
    },
    "confirm_rto": {
        "en": "We'll cancel the delivery and return your order to the seller. Are you sure?",
        "hinglish": "Hum delivery cancel karke order seller ko wapas bhej denge. Pakka?",
        "hi": "हम डिलीवरी रद्द करके ऑर्डर विक्रेता को वापस भेज देंगे। क्या आप पक्के हैं?",
        "ta": "டெலிவரியை ரத்து செய்து, ஆர்டரை விற்பனையாளருக்குத் திருப்பி அனுப்புவோம். உறுதியா?",
    },
    "check_family": {
        "en": "Sorry about that. Sometimes a family member places the order.",
        "hinglish": "Iske liye maafi. Kabhi kabhi ghar ka koi aur order kar deta hai.",
        "hi": "इसके लिए क्षमा करें। कभी-कभी घर का कोई और सदस्य ऑर्डर कर देता है।",
        "ta": "மன்னிக்கவும். சில நேரங்களில் குடும்பத்தில் வேறு யாராவது ஆர்டர் செய்திருக்கலாம்.",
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
        "en": "That pincode doesn't look right. It should have 6 digits. Please send it again.",
        "hinglish": "Yeh pincode sahi nahi lag raha. Isme 6 digit hone chahiye. Please dobara bhejiye.",
        "hi": "यह पिनकोड सही नहीं लग रहा। इसमें 6 अंक होने चाहिए। कृपया दोबारा भेजिए।",
        "ta": "இந்த பின்கோடு சரியாகத் தெரியவில்லை. அதில் 6 இலக்கங்கள் இருக்க வேண்டும். மீண்டும் அனுப்பவும்.",
    },
    "not_serviceable": {
        "en": "Sorry, we can't deliver to that pincode. Please check it, or send another address.",
        "hinglish": "Sorry, hum us pincode par deliver nahi kar sakte. Please check kijiye, ya doosra address bhejiye.",
        "hi": "क्षमा करें, हम उस पिनकोड पर डिलीवरी नहीं कर सकते। कृपया जाँचिए, या दूसरा पता भेजिए।",
        "ta": "மன்னிக்கவும், அந்த பின்கோடுக்கு டெலிவரி செய்ய முடியாது. சரிபார்க்கவும், அல்லது வேறு முகவரி அனுப்பவும்.",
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
        "en": "Sorry, I can't offer that. I can book a new delivery day or return the order.",
        "hinglish": "Sorry, main yeh nahi de sakta. Main naya delivery din book kar sakta hoon ya order wapas bhej sakta hoon.",
        "hi": "क्षमा करें, मैं यह नहीं दे सकता। मैं नया डिलीवरी दिन बुक कर सकता हूँ या ऑर्डर वापस भेज सकता हूँ।",
        "ta": "மன்னிக்கவும், அதை என்னால் வழங்க முடியாது. புதிய டெலிவரி நாளைப் பதிவு செய்யலாம் அல்லது ஆர்டரைத் திருப்பி அனுப்பலாம்.",
    },
    "already_prepaid": {
        "en": "Your order doesn't need cash any more.",
        "hinglish": "Aapke order ke liye ab cash ki zaroorat nahi hai.",
        "hi": "आपके ऑर्डर के लिए अब नकद की ज़रूरत नहीं है।",
        "ta": "உங்கள் ஆர்டருக்கு இனி பணம் தேவையில்லை.",
    },

    # ---------- Results ----------
    "saved_reattempt": {
        "en": "Done! Your delivery is booked for {day} in the {slot}. Is your issue resolved?",
        "hinglish": "Ho gaya! Aapki delivery {day} ko {slot} mein book ho gayi hai. Kya aapki problem solve ho gayi?",
        "hi": "हो गया! आपकी डिलीवरी {day} को {slot} में बुक हो गई है। क्या आपकी समस्या हल हो गई?",
        "ta": "முடிந்தது! உங்கள் டெலிவரி {day} அன்று {slot} பதிவு செய்யப்பட்டது. உங்கள் பிரச்சனை தீர்ந்ததா?",
    },
    "saved_address": {
        "en": "Done! Your address is updated.",
        "hinglish": "Ho gaya! Aapka address update ho gaya hai.",
        "hi": "हो गया! आपका पता बदल दिया गया है।",
        "ta": "முடிந்தது! உங்கள் முகவரி மாற்றப்பட்டது.",
    },
    "saved_payment-mode": {
        "en": "Done! Your order is changed to online payment. You'll get a payment link.",
        "hinglish": "Ho gaya! Aapka order online payment par badal gaya hai. Aapko payment link milega.",
        "hi": "हो गया! आपका ऑर्डर ऑनलाइन भुगतान में बदल गया है। आपको भुगतान लिंक मिलेगा।",
        "ta": "முடிந்தது! உங்கள் ஆர்டர் ஆன்லைன் கட்டணமாக மாற்றப்பட்டது. கட்டண இணைப்பு வரும்.",
    },
    "saved_rto": {
        "en": "Done. Your order will go back to the seller. You don't need to do anything.",
        "hinglish": "Ho gaya. Aapka order seller ko wapas jayega. Aapko kuch karne ki zaroorat nahi hai.",
        "hi": "हो गया। आपका ऑर्डर विक्रेता को वापस जाएगा। आपको कुछ करने की ज़रूरत नहीं है।",
        "ta": "முடிந்தது. உங்கள் ஆர்டர் விற்பனையாளருக்குத் திரும்பிச் செல்லும். நீங்கள் எதுவும் செய்ய வேண்டாம்.",
    },
    "saving_late": {
        "en": "Our system is slow right now, so this is not confirmed yet. We'll message you as soon as it is.",
        "hinglish": "Hamara system abhi slow hai, isliye yeh abhi confirm nahi hua hai. Confirm hote hi hum aapko message karenge.",
        "hi": "हमारा सिस्टम अभी धीमा है, इसलिए यह अभी पक्का नहीं हुआ है। पक्का होते ही हम आपको संदेश भेजेंगे।",
        "ta": "எங்கள் சிஸ்டம் இப்போது மெதுவாக உள்ளது, எனவே இது இன்னும் உறுதியாகவில்லை. உறுதியானதும் செய்தி அனுப்புவோம்.",
    },

    # ---------- Ending ----------
    "to_human": {
        "en": "I'm passing this to our team. A person will help you soon.",
        "hinglish": "Main yeh hamari team ko bhej raha hoon. Koi jaldi hi aapki madad karega.",
        "hi": "मैं इसे हमारी टीम को भेज रहा हूँ। कोई जल्द ही आपकी मदद करेगा।",
        "ta": "இதை எங்கள் குழுவுக்கு அனுப்புகிறேன். ஒருவர் விரைவில் உங்களுக்கு உதவுவார்.",
    },
    "close_politely": {
        "en": "I'm sorry for the trouble. I'll close this chat now. Our support team can help whenever you need it.",
        "hinglish": "Pareshani ke liye maafi. Main yeh chat ab band kar raha hoon. Zaroorat ho toh hamari support team madad karegi.",
        "hi": "परेशानी के लिए क्षमा करें। मैं यह चैट अब बंद कर रहा हूँ। ज़रूरत हो तो हमारी सपोर्ट टीम मदद करेगी।",
        "ta": "சிரமத்திற்கு மன்னிக்கவும். இந்த உரையாடலை முடிக்கிறேன். தேவைப்பட்டால் எங்கள் உதவிக் குழு உதவும்.",
    },
    "opted_out": {
        "en": "Okay, we won't message you again.",
        "hinglish": "Theek hai, hum aapko dobara message nahi karenge.",
        "hi": "ठीक है, हम आपको दोबारा संदेश नहीं भेजेंगे।",
        "ta": "சரி, இனி உங்களுக்குச் செய்தி அனுப்ப மாட்டோம்.",
    },
    "welcome": {
        "en": "Okay! Message here any time if you need help with this delivery.",
        "hinglish": "Theek hai! Is delivery mein madad chahiye ho toh kabhi bhi yahan message karein.",
        "hi": "ठीक है! इस डिलीवरी में मदद चाहिए हो तो कभी भी यहाँ संदेश भेजें।",
        "ta": "சரி! இந்த டெலிவரியில் உதவி தேவைப்பட்டால் எப்போது வேண்டுமானாலும் இங்கே செய்தி அனுப்பவும்.",
    },
    "reminder": {
        "en": "Just a reminder about your {brand} order. We need your reply to deliver it.",
        "hinglish": "Aapke {brand} order ke baare mein ek reminder. Deliver karne ke liye humein aapka jawab chahiye.",
        "hi": "आपके {brand} ऑर्डर के बारे में एक रिमाइंडर। डिलीवरी के लिए हमें आपका जवाब चाहिए।",
        "ta": "உங்கள் {brand} ஆர்டர் பற்றிய நினைவூட்டல். டெலிவரி செய்ய உங்கள் பதில் தேவை.",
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
    """"2026-12-28" becomes "Monday (28/12)" in the customer's language."""
    if not iso_date:
        return ""
    day = date.fromisoformat(iso_date)
    return f"{DAY_NAMES[language][day.weekday()]} ({day.day}/{day.month})"


def write_reply(name, chat):
    """Fill in one of the sentences above for this customer."""
    language = chat["language"]
    details = chat["details"]
    return REPLIES[name][language].format(
        brand=chat["brand"],
        day=day_text(details.get("date"), language),
        offered_day=day_text(details.get("offered_date"), language),
        slot=SLOT_NAMES[language].get(details.get("slot"), ""),
        line1=details.get("line1"),
        landmark=details.get("landmark"),
        pincode=details.get("pincode"),
    )
