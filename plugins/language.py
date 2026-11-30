# FilmsChor per-user language preferences and interface translations.
import logging
import random
from datetime import datetime
import pytz
from pyrogram import Client, filters, enums
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup, InputMediaPhoto
from database.users_chats_db import db
from info import ADMINS, PICS
from Script import script
from utils import temp

logger = logging.getLogger(__name__)
TIMEZONE = "Asia/Kolkata"

LANGUAGES = {
    "en": ("🇬🇧 English", "🌐 CHOOSE YOUR LANGUAGE", "Select the language you want the bot to use.", "Aᴅᴅ Mᴇ Tᴏ Yᴏᴜʀ Gʀᴏᴜᴘ", "Cʜᴀɴɴᴇʟ", "Gʀᴏᴜᴘ", "Hᴇʟᴘ", "Aʙᴏᴜᴛ Mᴇ", "Tʀᴇɴᴅɪɴɢ", "Pʀᴇᴍɪᴜᴍ", "Lᴀɴɢᴜᴀɢᴇ", "ᴀᴅᴍɪɴ ᴘᴀɴᴇʟ", "ɢᴏᴏᴅ ᴍᴏʀɴɪɴɢ 🌞", "ɢᴏᴏᴅ ᴀғᴛᴇʀɴᴏᴏɴ 🌓", "ɢᴏᴏᴅ ᴇᴠᴇɴɪɴɢ 🌘", "ɢᴏᴏᴅ ɴɪɢʜᴛ 🌑"),
    "hi": ("🇮🇳 Hindi", "🌐 अपनी भाषा चुनें", "बॉट की भाषा चुनें। आप इसे कभी भी बदल सकते हैं।", "ग्रुप में जोड़ें", "चैनल", "ग्रुप", "मदद", "मेरे बारे में", "ट्रेंडिंग", "प्रीमियम", "भाषा", "एडमिन पैनल", "सुप्रभात 🌞", "शुभ दोपहर 🌓", "शुभ संध्या 🌘", "शुभ रात्रि 🌑"),
    "ta": ("🇮🇳 Tamil", "🌐 மொழியைத் தேர்ந்தெடுக்கவும்", "பாட்டின் மொழியைத் தேர்ந்தெடுக்கவும். எப்போது வேண்டுமானாலும் மாற்றலாம்.", "குழுவில் சேர்க்கவும்", "சேனல்", "குழு", "உதவி", "என்னைப் பற்றி", "டிரெண்டிங்", "பிரீமியம்", "மொழி", "நிர்வாகம்", "காலை வணக்கம் 🌞", "மதிய வணக்கம் 🌓", "மாலை வணக்கம் 🌘", "இரவு வணக்கம் 🌑"),
    "te": ("🇮🇳 Telugu", "🌐 మీ భాషను ఎంచుకోండి", "బాట్ ఉపయోగించే భాషను ఎంచుకోండి. ఎప్పుడైనా మార్చవచ్చు.", "గ్రూప్‌లో చేర్చండి", "ఛానల్", "గ్రూప్", "సహాయం", "నా గురించి", "ట్రెండింగ్", "ప్రీమియం", "భాష", "అడ్మిన్ ప్యానెల్", "శుభోదయం 🌞", "శుభ మధ్యాహ్నం 🌓", "శుభ సాయంత్రం 🌘", "శుభ రాత్రి 🌑"),
    "kn": ("🇮🇳 Kannada", "🌐 ನಿಮ್ಮ ಭಾಷೆಯನ್ನು ಆಯ್ಕೆಮಾಡಿ", "ಬಾಟ್ ಭಾಷೆಯನ್ನು ಆಯ್ಕೆಮಾಡಿ. ಯಾವಾಗ ಬೇಕಾದರೂ ಬದಲಾಯಿಸಬಹುದು.", "ಗುಂಪಿಗೆ ಸೇರಿಸಿ", "ಚಾನೆಲ್", "ಗುಂಪು", "ಸಹಾಯ", "ನನ್ನ ಬಗ್ಗೆ", "ಟ್ರೆಂಡಿಂಗ್", "ಪ್ರೀಮಿಯಂ", "ಭಾಷೆ", "ನಿರ್ವಾಹಕ ಫಲಕ", "ಶುಭೋದಯ 🌞", "ಶುಭ ಮಧ್ಯಾಹ್ನ 🌓", "ಶುಭ ಸಂಜೆ 🌘", "ಶುಭ ರಾತ್ರಿ 🌑"),
    "ml": ("🇮🇳 Malayalam", "🌐 നിങ്ങളുടെ ഭാഷ തിരഞ്ഞെടുക്കുക", "ബോട്ട് ഉപയോഗിക്കേണ്ട ഭാഷ തിരഞ്ഞെടുക്കുക. എപ്പോൾ വേണമെങ്കിലും മാറ്റാം.", "ഗ്രൂപ്പിൽ ചേർക്കുക", "ചാനൽ", "ഗ്രൂപ്പ്", "സഹായം", "എന്നെക്കുറിച്ച്", "ട്രെൻഡിംഗ്", "പ്രീമിയം", "ഭാഷ", "അഡ്മിൻ പാനൽ", "സുപ്രഭാതം 🌞", "ശുഭ ഉച്ചയ്ക്ക് 🌓", "ശുഭ സായാഹ്നം 🌘", "ശുഭ രാത്രി 🌑"),
    "bn": ("🇮🇳 Bengali", "🌐 আপনার ভাষা নির্বাচন করুন", "বটের ভাষা নির্বাচন করুন। যেকোনো সময় পরিবর্তন করতে পারবেন।", "গ্রুপে যোগ করুন", "চ্যানেল", "গ্রুপ", "সাহায্য", "আমার সম্পর্কে", "ট্রেন্ডিং", "প্রিমিয়াম", "ভাষা", "অ্যাডমিন প্যানেল", "সুপ্রভাত 🌞", "শুভ দুপুর 🌓", "শুভ সন্ধ্যা 🌘", "শুভ রাত্রি 🌑"),
    "mr": ("🇮🇳 Marathi", "🌐 तुमची भाषा निवडा", "बॉटची भाषा निवडा. तुम्ही ती कधीही बदलू शकता.", "ग्रुपमध्ये जोडा", "चॅनेल", "ग्रुप", "मदत", "माझ्याबद्दल", "ट्रेंडिंग", "प्रीमियम", "भाषा", "ॲडमिन पॅनेल", "शुभ सकाळ 🌞", "शुभ दुपार 🌓", "शुभ संध्याकाळ 🌘", "शुभ रात्री 🌑"),
    "gu": ("🇮🇳 Gujarati", "🌐 તમારી ભાષા પસંદ કરો", "બોટની ભાષા પસંદ કરો. તમે તેને ક્યારે પણ બદલી શકો છો.", "ગ્રુપમાં ઉમેરો", "ચેનલ", "ગ્રુપ", "મદદ", "મારા વિશે", "ટ્રેન્ડિંગ", "પ્રીમિયમ", "ભાષા", "એડમિન પેનલ", "સુપ્રભાત 🌞", "શુભ બપોર 🌓", "શુભ સાંજ 🌘", "શુભ રાત્રિ 🌑"),
    "pa": ("🇮🇳 Punjabi", "🌐 ਆਪਣੀ ਭਾਸ਼ਾ ਚੁਣੋ", "ਬੋਟ ਦੀ ਭਾਸ਼ਾ ਚੁਣੋ। ਤੁਸੀਂ ਇਸਨੂੰ ਕਦੇ ਵੀ ਬਦਲ ਸਕਦੇ ਹੋ।", "ਗਰੁੱਪ ਵਿੱਚ ਸ਼ਾਮਲ ਕਰੋ", "ਚੈਨਲ", "ਗਰੁੱਪ", "ਮਦਦ", "ਮੇਰੇ ਬਾਰੇ", "ਟ੍ਰੈਂਡਿੰਗ", "ਪ੍ਰੀਮੀਅਮ", "ਭਾਸ਼ਾ", "ਐਡਮਿਨ ਪੈਨਲ", "ਸ਼ੁਭ ਸਵੇਰ 🌞", "ਸ਼ੁਭ ਦੁਪਹਿਰ 🌓", "ਸ਼ੁਭ ਸ਼ਾਮ 🌘", "ਸ਼ੁਭ ਰਾਤ 🌑"),
    "ur": ("🇮🇳 Urdu", "🌐 اپنی زبان منتخب کریں", "بوٹ کی زبان منتخب کریں۔ آپ اسے کبھی بھی تبدیل کر سکتے ہیں۔", "گروپ میں شامل کریں", "چینل", "گروپ", "مدد", "میرے بارے میں", "ٹرینڈنگ", "پریمیم", "زبان", "ایڈمن پینل", "صبح بخیر 🌞", "دوپہر بخیر 🌓", "شام بخیر 🌘", "شب بخیر 🌑"),
    "as": ("🇮🇳 Assamese", "🌐 আপোনাৰ ভাষা বাছনি কৰক", "বটৰ ভাষা বাছনি কৰক। যিকোনো সময়তে সলনি কৰিব পাৰিব।", "গ্ৰুপত যোগ কৰক", "চেনেল", "গ্ৰুপ", "সহায়", "মোৰ বিষয়ে", "ট্ৰেণ্ডিং", "প্ৰিমিয়াম", "ভাষা", "এডমিন পেনেল", "সুপ্ৰভাত 🌞", "শুভ দুপৰীয়া 🌓", "শুভ সন্ধিয়া 🌘", "শুভ ৰাতি 🌑"),
    "ne": ("🇳🇵 Nepali", "🌐 आफ्नो भाषा छान्नुहोस्", "बोटको भाषा छान्नुहोस्। जुनसुकै बेला परिवर्तन गर्न सक्नुहुन्छ।", "समूहमा थप्नुहोस्", "च्यानल", "समूह", "मद्दत", "मेरो बारेमा", "ट्रेन्डिङ", "प्रिमियम", "भाषा", "एडमिन प्यानल", "शुभ प्रभात 🌞", "शुभ दिउँसो 🌓", "शुभ साँझ 🌘", "शुभ रात्री 🌑"),
    "hl": ("🇮🇳 Hinglish", "🌐 APNI LANGUAGE CHOOSE KARO", "Bot ki language choose karo. Baad mein kabhi bhi change kar sakte ho.", "GROUP ME ADD KARO", "CHANNEL", "GROUP", "HELP", "ABOUT ME", "TRENDING", "PREMIUM", "LANGUAGE", "ADMIN PANEL", "GOOD MORNING 🌞", "GOOD AFTERNOON 🌓", "GOOD EVENING 🌘", "GOOD NIGHT 🌑"),
}

_UI_LABELS = {
 "en": {"add":"Aᴅᴅ Mᴇ Tᴏ Yᴏᴜʀ Gʀᴏᴜᴘ","channel":"Cʜᴀɴɴᴇʟ","group":"Gʀᴏᴜᴘ","help":"Hᴇʟᴘ","about":"Aʙᴏᴜᴛ Mᴇ","trending":"Tʀᴇɴᴅɪɴɢ","premium":"Pʀᴇᴍɪᴜᴍ","language":"Lᴀɴɢᴜᴀɢᴇ","admin":"ᴀᴅᴍɪɴ ᴘᴀɴᴇʟ","home":"ʙᴀᴄᴋ ᴛᴏ ʜᴏᴍᴇ","back":"ʙᴀᴄᴋ","chat":"ᴄʜᴀᴛ ᴡɪᴛʜ ᴀᴅᴍɪɴ","disclaimer":"ᴅɪꜱᴄʟᴀɪᴍᴇʀ","source":"sᴏᴜʀᴄᴇ","donation":"ᴅᴏɴᴀᴛɪᴏɴ","buy":"ʙᴜʏ ᴘʀᴇᴍɪᴜᴍ","refer":"ʀᴇꜰᴇʀ ғʀɪᴇɴᴅs","trial":"ꜰʀᴇᴇ ᴛʀɪᴀʟ","quality":"ǫᴜᴀʟɪᴛʏ","audio":"ʟᴀɴɢᴜᴀɢᴇ","season":"sᴇᴀsᴏɴ","files":"ʙᴀᴄᴋ ᴛᴏ ꜰɪʟᴇs","select_quality":"sᴇʟᴇᴄᴛ ǫᴜᴀʟɪᴛʏ","select_language":"sᴇʟᴇᴄᴛ ʟᴀɴɢᴜᴀɢᴇ","select_season":"sᴇʟᴇᴄᴛ sᴇᴀsᴏɴ","sendall":"sᴇɴᴅ ᴀʟʟ","remove_ads":"ʀᴇᴍᴏᴠᴇ ᴀᴅs","page":"ᴘᴀɢᴇ","next":"ɴᴇxᴛ", "star":"sᴛᴀʀ"},
 "hi": {"add":"ग्रुप में जोड़ें","channel":"चैनल","group":"ग्रुप","help":"मदद","about":"मेरे बारे में","trending":"ट्रेंडिंग","premium":"प्रीमियम","language":"भाषा","admin":"एडमिन पैनल","home":"होम पर वापस","back":"वापस","chat":"एडमिन से बात करें","disclaimer":"अस्वीकरण","source":"सोर्स","donation":"दान","buy":"प्रीमियम खरीदें","refer":"दोस्तों को बुलाएं","trial":"फ्री ट्रायल","quality":"क्वालिटी","audio":"भाषा","season":"सीज़न","files":"फाइलों पर वापस","select_quality":"क्वालिटी चुनें","select_language":"भाषा चुनें","select_season":"सीज़न चुनें","sendall":"सभी फाइलें","remove_ads":"विज्ञापन हटाएं","page":"पेज","next":"आगे", "star":"स्टार"},
 "hl": {"add":"GROUP ME ADD KARO","channel":"CHANNEL","group":"GROUP","help":"HELP","about":"ABOUT ME","trending":"TRENDING","premium":"PREMIUM","language":"LANGUAGE","admin":"ADMIN PANEL","home":"HOME PAR WAPAS","back":"BACK","chat":"ADMIN SE CHAT","disclaimer":"DISCLAIMER","source":"SOURCE","donation":"DONATION","buy":"BUY PREMIUM","refer":"FRIENDS KO REFER KARO","trial":"FREE TRIAL","quality":"QUALITY","audio":"LANGUAGE","season":"SEASON","files":"FILES PAR WAPAS","select_quality":"QUALITY CHOOSE KARO","select_language":"LANGUAGE CHOOSE KARO","select_season":"SEASON CHOOSE KARO","sendall":"SEND ALL","remove_ads":"REMOVE ADS","page":"PAGE","next":"NEXT", "star":"STAR"},
 "ta": {"add":"குழுவில் சேர்க்கவும்","channel":"சேனல்","group":"குழு","help":"உதவி","about":"என்னைப் பற்றி","trending":"டிரெண்டிங்","premium":"பிரீமியம்","language":"மொழி","admin":"நிர்வாகம்","home":"முகப்புக்குத் திரும்பு","back":"பின்","chat":"நிர்வாகியுடன் பேசு","disclaimer":"மறுப்பு","source":"மூலம்","donation":"நன்கொடை","buy":"பிரீமியம் வாங்கு","refer":"நண்பர்களை அழை","trial":"இலவச சோதனை","quality":"தரம்","audio":"மொழி","season":"சீசன்","files":"கோப்புகளுக்குத் திரும்பு","select_quality":"தரத்தைத் தேர்வு செய்","select_language":"மொழியைத் தேர்வு செய்","select_season":"சீசனைத் தேர்வு செய்","sendall":"அனைத்தையும் அனுப்பு","remove_ads":"விளம்பரங்களை நீக்கு","page":"பக்கம்","next":"அடுத்து", "star":"நட்சத்திரம்"},
 "te": {"add":"గ్రూప్‌లో చేర్చండి","channel":"ఛానల్","group":"గ్రూప్","help":"సహాయం","about":"నా గురించి","trending":"ట్రెండింగ్","premium":"ప్రీమియం","language":"భాష","admin":"అడ్మిన్ ప్యానెల్","home":"హోమ్‌కు తిరిగి","back":"వెనుకకు","chat":"అడ్మిన్‌తో చాట్","disclaimer":"నిరాకరణ","source":"మూలం","donation":"విరాళం","buy":"ప్రీమియం కొనండి","refer":"స్నేహితులను ఆహ్వానించండి","trial":"ఉచిత ట్రయల్","quality":"నాణ్యత","audio":"భాష","season":"సీజన్","files":"ఫైళ్లకు తిరిగి","select_quality":"నాణ్యత ఎంచుకోండి","select_language":"భాష ఎంచుకోండి","select_season":"సీజన్ ఎంచుకోండి","sendall":"అన్నీ పంపండి","remove_ads":"ప్రకటనలు తొలగించండి","page":"పేజీ","next":"తర్వాత", "star":"స్టార్"},
 "kn": {"add":"ಗುಂಪಿಗೆ ಸೇರಿಸಿ","channel":"ಚಾನೆಲ್","group":"ಗುಂಪು","help":"ಸಹಾಯ","about":"ನನ್ನ ಬಗ್ಗೆ","trending":"ಟ್ರೆಂಡಿಂಗ್","premium":"ಪ್ರೀಮಿಯಂ","language":"ಭಾಷೆ","admin":"ನಿರ್ವಾಹಕ ಫಲಕ","home":"ಮುಖಪುಟಕ್ಕೆ ಹಿಂತಿರುಗಿ","back":"ಹಿಂದೆ","chat":"ನಿರ್ವಾಹಕರೊಂದಿಗೆ ಚಾಟ್","disclaimer":"ಹಕ್ಕು ನಿರಾಕರಣೆ","source":"ಮೂಲ","donation":"ದೇಣಿಗೆ","buy":"ಪ್ರೀಮಿಯಂ ಖರೀದಿಸಿ","refer":"ಸ್ನೇಹಿತರನ್ನು ಆಹ್ವಾನಿಸಿ","trial":"ಉಚಿತ ಪ್ರಯೋಗ","quality":"ಗುಣಮಟ್ಟ","audio":"ಭಾಷೆ","season":"ಸೀಸನ್","files":"ಫೈಲ್‌ಗಳಿಗೆ ಹಿಂತಿರುಗಿ","select_quality":"ಗುಣಮಟ್ಟ ಆಯ್ಕೆಮಾಡಿ","select_language":"ಭಾಷೆ ಆಯ್ಕೆಮಾಡಿ","select_season":"ಸೀಸನ್ ಆಯ್ಕೆಮಾಡಿ","sendall":"ಎಲ್ಲವನ್ನೂ ಕಳುಹಿಸಿ","remove_ads":"ಜಾಹೀರಾತು ತೆಗೆದುಹಾಕಿ","page":"ಪುಟ","next":"ಮುಂದೆ", "star":"ಸ್ಟಾರ್"},
 "ml": {"add":"ഗ്രൂപ്പിൽ ചേർക്കുക","channel":"ചാനൽ","group":"ഗ്രൂപ്പ്","help":"സഹായം","about":"എന്നെക്കുറിച്ച്","trending":"ട്രെൻഡിംഗ്","premium":"പ്രീമിയം","language":"ഭാഷ","admin":"അഡ്മിൻ പാനൽ","home":"ഹോമിലേക്ക് മടങ്ങുക","back":"തിരികെ","chat":"അഡ്മിനുമായി സംസാരിക്കുക","disclaimer":"നിരാകരണം","source":"ഉറവിടം","donation":"സംഭാവന","buy":"പ്രീമിയം വാങ്ങുക","refer":"സുഹൃത്തുക്കളെ ക്ഷണിക്കുക","trial":"സൗജന്യ പരീക്ഷണം","quality":"ഗുണനിലവാരം","audio":"ഭാഷ","season":"സീസൺ","files":"ഫയലുകളിലേക്ക് മടങ്ങുക","select_quality":"ഗുണനിലവാരം തിരഞ്ഞെടുക്കുക","select_language":"ഭാഷ തിരഞ്ഞെടുക്കുക","select_season":"സീസൺ തിരഞ്ഞെടുക്കുക","sendall":"എല്ലാം അയയ്ക്കുക","remove_ads":"പരസ്യങ്ങൾ നീക്കുക","page":"പേജ്","next":"അടുത്തത്", "star":"സ്റ്റാർ"},
 "bn": {"add":"গ্রুপে যোগ করুন","channel":"চ্যানেল","group":"গ্রুপ","help":"সাহায্য","about":"আমার সম্পর্কে","trending":"ট্রেন্ডিং","premium":"প্রিমিয়াম","language":"ভাষা","admin":"অ্যাডমিন প্যানেল","home":"হোমে ফিরে যান","back":"ফিরে যান","chat":"অ্যাডমিনের সাথে কথা বলুন","disclaimer":"দাবিত্যাগ","source":"সোর্স","donation":"অনুদান","buy":"প্রিমিয়াম কিনুন","refer":"বন্ধুদের আমন্ত্রণ","trial":"ফ্রি ট্রায়াল","quality":"কোয়ালিটি","audio":"ভাষা","season":"সিজন","files":"ফাইলে ফিরে যান","select_quality":"কোয়ালিটি নির্বাচন করুন","select_language":"ভাষা নির্বাচন করুন","select_season":"সিজন নির্বাচন করুন","sendall":"সব পাঠান","remove_ads":"বিজ্ঞাপন সরান","page":"পৃষ্ঠা","next":"পরবর্তী", "star":"স্টার"},
 "mr": {"add":"ग्रुपमध्ये जोडा","channel":"चॅनेल","group":"ग्रुप","help":"मदत","about":"माझ्याबद्दल","trending":"ट्रेंडिंग","premium":"प्रीमियम","language":"भाषा","admin":"ॲडमिन पॅनेल","home":"होमवर परत","back":"मागे","chat":"ॲडमिनशी बोला","disclaimer":"अस्वीकरण","source":"सोर्स","donation":"देणगी","buy":"प्रीमियम खरेदी करा","refer":"मित्रांना आमंत्रित करा","trial":"मोफत ट्रायल","quality":"क्वालिटी","audio":"भाषा","season":"सीझन","files":"फाइल्सवर परत","select_quality":"क्वालिटी निवडा","select_language":"भाषा निवडा","select_season":"सीझन निवडा","sendall":"सर्व पाठवा","remove_ads":"जाहिराती काढा","page":"पान","next":"पुढे", "star":"स्टार"},
 "gu": {"add":"ગ્રુપમાં ઉમેરો","channel":"ચેનલ","group":"ગ્રુપ","help":"મદદ","about":"મારા વિશે","trending":"ટ્રેન્ડિંગ","premium":"પ્રીમિયમ","language":"ભાષા","admin":"એડમિન પેનલ","home":"હોમ પર પાછા","back":"પાછા","chat":"એડમિન સાથે વાત કરો","disclaimer":"અસ્વીકરણ","source":"સોર્સ","donation":"દાન","buy":"પ્રીમિયમ ખરીદો","refer":"મિત્રોને આમંત્રિત કરો","trial":"મફત ટ્રાયલ","quality":"ક્વોલિટી","audio":"ભાષા","season":"સીઝન","files":"ફાઇલો પર પાછા","select_quality":"ક્વોલિટી પસંદ કરો","select_language":"ભાષા પસંદ કરો","select_season":"સીઝન પસંદ કરો","sendall":"બધું મોકલો","remove_ads":"જાહેરાતો દૂર કરો","page":"પેજ","next":"આગળ", "star":"સ્ટાર"},
 "pa": {"add":"ਗਰੁੱਪ ਵਿੱਚ ਸ਼ਾਮਲ ਕਰੋ","channel":"ਚੈਨਲ","group":"ਗਰੁੱਪ","help":"ਮਦਦ","about":"ਮੇਰੇ ਬਾਰੇ","trending":"ਟ੍ਰੈਂਡਿੰਗ","premium":"ਪ੍ਰੀਮੀਅਮ","language":"ਭਾਸ਼ਾ","admin":"ਐਡਮਿਨ ਪੈਨਲ","home":"ਹੋਮ ਤੇ ਵਾਪਸ","back":"ਵਾਪਸ","chat":"ਐਡਮਿਨ ਨਾਲ ਗੱਲ ਕਰੋ","disclaimer":"ਬੇਦਾਅਵਾ","source":"ਸਰੋਤ","donation":"ਦਾਨ","buy":"ਪ੍ਰੀਮੀਅਮ ਖਰੀਦੋ","refer":"ਦੋਸਤਾਂ ਨੂੰ ਸੱਦਾ ਦਿਓ","trial":"ਮੁਫ਼ਤ ਟ੍ਰਾਇਲ","quality":"ਕੁਆਲਿਟੀ","audio":"ਭਾਸ਼ਾ","season":"ਸੀਜ਼ਨ","files":"ਫਾਈਲਾਂ ਤੇ ਵਾਪਸ","select_quality":"ਕੁਆਲਿਟੀ ਚੁਣੋ","select_language":"ਭਾਸ਼ਾ ਚੁਣੋ","select_season":"ਸੀਜ਼ਨ ਚੁਣੋ","sendall":"ਸਭ ਭੇਜੋ","remove_ads":"ਇਸ਼ਤਿਹਾਰ ਹਟਾਓ","page":"ਪੰਨਾ","next":"ਅੱਗੇ", "star":"ਸਟਾਰ"},
 "ur": {"add":"گروپ میں شامل کریں","channel":"چینل","group":"گروپ","help":"مدد","about":"میرے بارے میں","trending":"ٹرینڈنگ","premium":"پریمیم","language":"زبان","admin":"ایڈمن پینل","home":"ہوم پر واپس","back":"واپس","chat":"ایڈمن سے بات کریں","disclaimer":"دستبرداری","source":"ماخذ","donation":"عطیہ","buy":"پریمیم خریدیں","refer":"دوستوں کو مدعو کریں","trial":"مفت آزمائش","quality":"کوالٹی","audio":"زبان","season":"سیزن","files":"فائلوں پر واپس","select_quality":"کوالٹی منتخب کریں","select_language":"زبان منتخب کریں","select_season":"سیزن منتخب کریں","sendall":"سب بھیجیں","remove_ads":"اشتہارات ہٹائیں","page":"صفحہ","next":"اگلا", "star":"اسٹار"},
 "as": {"add":"গ্ৰুপত যোগ কৰক","channel":"চেনেল","group":"গ্ৰুপ","help":"সহায়","about":"মোৰ বিষয়ে","trending":"ট্ৰেণ্ডিং","premium":"প্ৰিমিয়াম","language":"ভাষা","admin":"এডমিন পেনেল","home":"হোমলৈ উভতি যাওক","back":"উভতি","chat":"এডমিনৰ সৈতে কথা পাতক","disclaimer":"অস্বীকাৰ","source":"উৎস","donation":"দান","buy":"প্ৰিমিয়াম কিনক","refer":"বন্ধুক আমন্ত্ৰণ","trial":"বিনামূলীয়া ট্ৰায়েল","quality":"গুণগত মান","audio":"ভাষা","season":"ছিজন","files":"ফাইললৈ উভতি","select_quality":"গুণগত মান বাছক","select_language":"ভাষা বাছক","select_season":"ছিজন বাছক","sendall":"সকলো পঠিয়াওক","remove_ads":"বিজ্ঞাপন আঁতৰাওক","page":"পৃষ্ঠা","next":"পৰৱৰ্তী", "star":"ষ্টাৰ"},
 "ne": {"add":"समूहमा थप्नुहोस्","channel":"च्यानल","group":"समूह","help":"मद्दत","about":"मेरो बारेमा","trending":"ट्रेन्डिङ","premium":"प्रिमियम","language":"भाषा","admin":"एडमिन प्यानल","home":"होममा फर्कनुहोस्","back":"पछाडि","chat":"एडमिनसँग कुरा गर्नुहोस्","disclaimer":"अस्वीकरण","source":"स्रोत","donation":"दान","buy":"प्रिमियम किन्नुहोस्","refer":"साथीहरूलाई बोलाउनुहोस्","trial":"निःशुल्क परीक्षण","quality":"गुणस्तर","audio":"भाषा","season":"सिजन","files":"फाइलमा फर्कनुहोस्","select_quality":"गुणस्तर छान्नुहोस्","select_language":"भाषा छान्नुहोस्","select_season":"सिजन छान्नुहोस्","sendall":"सबै पठाउनुहोस्","remove_ads":"विज्ञापन हटाउनुहोस्","page":"पृष्ठ","next":"अर्को", "star":"स्टार"}
}

_EXTRA_UI_LABELS = {
 "en":{"update_channel":"ᴜᴘᴅᴀᴛᴇ ᴄʜᴀɴɴᴇʟ","main_channel":"ᴍᴀɪɴ ᴄʜᴀɴɴᴇʟ","movie_group":"ᴍᴏᴠɪᴇ ɢʀᴏᴜᴘ","search_group":"sᴇᴀʀᴄʜ ɢʀᴏᴜᴘ","upi":"ᴜᴘɪ","send_payment":"sᴇɴᴅ ᴘᴀʏᴍᴇɴᴛ sᴄʀᴇᴇɴsʜᴏᴛ","admin":"ᴀᴅᴍɪɴ"},
 "hi":{"update_channel":"अपडेट चैनल","main_channel":"मुख्य चैनल","movie_group":"मूवी ग्रुप","search_group":"सर्च ग्रुप","upi":"यूपीआई","send_payment":"पेमेंट स्क्रीनशॉट भेजें","admin":"एडमिन"},
 "hl":{"update_channel":"UPDATE CHANNEL","main_channel":"MAIN CHANNEL","movie_group":"MOVIE GROUP","search_group":"SEARCH GROUP","upi":"UPI","send_payment":"PAYMENT SCREENSHOT BHEJO","admin":"ADMIN"},
 "ta":{"update_channel":"புதுப்பிப்பு சேனல்","main_channel":"முக்கிய சேனல்","movie_group":"திரைப்படக் குழு","search_group":"தேடல் குழு","upi":"யூபிஐ","send_payment":"பணம் செலுத்திய ஸ்கிரீன்ஷாட்டை அனுப்பவும்","admin":"நிர்வாகி"},
 "te":{"update_channel":"అప్‌డేట్ ఛానల్","main_channel":"ప్రధాన ఛానల్","movie_group":"సినిమా గ్రూప్","search_group":"సెర్చ్ గ్రూప్","upi":"యూపీఐ","send_payment":"చెల్లింపు స్క్రీన్‌షాట్ పంపండి","admin":"అడ్మిన్"},
 "kn":{"update_channel":"ಅಪ್‌ಡೇಟ್ ಚಾನೆಲ್","main_channel":"ಮುಖ್ಯ ಚಾನೆಲ್","movie_group":"ಚಲನಚಿತ್ರ ಗುಂಪು","search_group":"ಹುಡುಕಾಟ ಗುಂಪು","upi":"ಯುಪಿಐ","send_payment":"ಪಾವತಿ ಸ್ಕ್ರೀನ್‌ಶಾಟ್ ಕಳುಹಿಸಿ","admin":"ನಿರ್ವಾಹಕ"},
 "ml":{"update_channel":"അപ്‌ഡേറ്റ് ചാനൽ","main_channel":"പ്രധാന ചാനൽ","movie_group":"സിനിമാ ഗ്രൂപ്പ്","search_group":"തിരയൽ ഗ്രൂപ്പ്","upi":"യുപിഐ","send_payment":"പേയ്മെന്റ് സ്ക്രീൻഷോട്ട് അയയ്ക്കുക","admin":"അഡ്മിൻ"},
 "bn":{"update_channel":"আপডেট চ্যানেল","main_channel":"মূল চ্যানেল","movie_group":"মুভি গ্রুপ","search_group":"সার্চ গ্রুপ","upi":"ইউপিআই","send_payment":"পেমেন্ট স্ক্রিনশট পাঠান","admin":"অ্যাডমিন"},
 "mr":{"update_channel":"अपडेट चॅनेल","main_channel":"मुख्य चॅनेल","movie_group":"मूव्ही ग्रुप","search_group":"सर्च ग्रुप","upi":"यूपीआय","send_payment":"पेमेंट स्क्रीनशॉट पाठवा","admin":"ॲडमिन"},
 "gu":{"update_channel":"અપડેટ ચેનલ","main_channel":"મુખ્ય ચેનલ","movie_group":"મૂવી ગ્રુપ","search_group":"સર્ચ ગ્રુપ","upi":"યુપીઆઈ","send_payment":"પેમેન્ટ સ્ક્રીનશોટ મોકલો","admin":"એડમિન"},
 "pa":{"update_channel":"ਅੱਪਡੇਟ ਚੈਨਲ","main_channel":"ਮੁੱਖ ਚੈਨਲ","movie_group":"ਮੂਵੀ ਗਰੁੱਪ","search_group":"ਖੋਜ ਗਰੁੱਪ","upi":"ਯੂਪੀਆਈ","send_payment":"ਭੁਗਤਾਨ ਸਕ੍ਰੀਨਸ਼ਾਟ ਭੇਜੋ","admin":"ਐਡਮਿਨ"},
 "ur":{"update_channel":"اپ ڈیٹ چینل","main_channel":"مرکزی چینل","movie_group":"مووی گروپ","search_group":"سرچ گروپ","upi":"یو پی آئی","send_payment":"ادائیگی کا اسکرین شاٹ بھیجیں","admin":"ایڈمن"},
 "as":{"update_channel":"আপডেট চেনেল","main_channel":"মুখ্য চেনেল","movie_group":"চলচ্চিত্ৰ গ্ৰুপ","search_group":"সন্ধান গ্ৰুপ","upi":"ইউপিআই","send_payment":"পেমেণ্টৰ স্ক্ৰীণশ্বট পঠিয়াওক","admin":"এডমিন"},
 "ne":{"update_channel":"अपडेट च्यानल","main_channel":"मुख्य च्यानल","movie_group":"चलचित्र समूह","search_group":"खोज समूह","upi":"यूपीआई","send_payment":"भुक्तानी स्क्रिनसट पठाउनुहोस्","admin":"एडमिन"}
}

_EXTRA_UI_LABELS.setdefault("en", {})["content_admin"] = "ᴄᴏɴᴛᴇɴᴛ ᴀᴅᴍɪɴ"
_EXTRA_UI_LABELS.setdefault("hi", {})["content_admin"] = "कंटेंट एडमिन"
_EXTRA_UI_LABELS.setdefault("hl", {})["content_admin"] = "CONTENT ADMIN"
_EXTRA_UI_LABELS.setdefault("ta", {})["content_admin"] = "உள்ளடக்க நிர்வாகி"
_EXTRA_UI_LABELS.setdefault("te", {})["content_admin"] = "కంటెంట్ అడ్మిన్"
_EXTRA_UI_LABELS.setdefault("kn", {})["content_admin"] = "ವಿಷಯ ನಿರ್ವಾಹಕ"
_EXTRA_UI_LABELS.setdefault("ml", {})["content_admin"] = "കണ്ടന്റ് അഡ്മിൻ"
_EXTRA_UI_LABELS.setdefault("bn", {})["content_admin"] = "কনটেন্ট অ্যাডমিন"
_EXTRA_UI_LABELS.setdefault("mr", {})["content_admin"] = "कंटेंट ॲडमिन"
_EXTRA_UI_LABELS.setdefault("gu", {})["content_admin"] = "કન્ટેન્ટ એડમિન"
_EXTRA_UI_LABELS.setdefault("pa", {})["content_admin"] = "ਕੰਟੈਂਟ ਐਡਮਿਨ"
_EXTRA_UI_LABELS.setdefault("ur", {})["content_admin"] = "مواد ایڈمن"
_EXTRA_UI_LABELS.setdefault("as", {})["content_admin"] = "কণ্টেণ্ট এডমিন"
_EXTRA_UI_LABELS.setdefault("ne", {})["content_admin"] = "कन्टेन्ट एडमिन"

async def _ui_label(user_id, key):
    try:
        code = await db.get_language(user_id) or "en"
    except Exception:
        code = "en"
    return _EXTRA_UI_LABELS.get(code, _EXTRA_UI_LABELS["en"]).get(key, _UI_LABELS.get(code, _UI_LABELS["en"]).get(key, key.upper()))

async def _ui_label(user_id, key):
    try:
        code = await db.get_language(user_id) or "en"
    except Exception:
        code = "en"
    return _EXTRA_UI_LABELS.get(code, _EXTRA_UI_LABELS["en"]).get(
        key, _UI_LABELS.get(code, _UI_LABELS["en"]).get(key, key.upper())
    )

def _language_keyboard(user_id):
    order = ["en", "hi", "ta", "te", "kn", "ml", "bn", "mr", "gu", "pa", "ur", "as", "ne", "hl"]
    rows = []
    for i in range(0, len(order), 2):
        rows.append([
            InlineKeyboardButton(LANGUAGES[code][0], callback_data=f"lang:set:{code}:{user_id}")
            for code in order[i:i + 2]
        ])
    return InlineKeyboardMarkup(rows)

async def _show_language_picker(client, chat_id, user_id):
    code = await db.get_language(user_id) or "en"
    lang = LANGUAGES.get(code, LANGUAGES["en"])
    await client.send_message(
        chat_id=chat_id,
        text=f"<b>{lang[1]}</b>\n\n{lang[2]}",
        reply_markup=_language_keyboard(user_id),
        parse_mode=enums.ParseMode.HTML
    )

async def _send_language_home(client, message, user, language):
    lang = LANGUAGES.get(language, LANGUAGES["en"])
    current_time = datetime.now(pytz.timezone(TIMEZONE))
    hour = current_time.hour
    greeting = lang[12] if hour < 12 else lang[13] if hour < 17 else lang[14] if hour < 21 else lang[15]
    buttons = [
        [InlineKeyboardButton(f"✧ {lang[4]} ✧", callback_data="channel"),
         InlineKeyboardButton(f"✧ {lang[5]} ✧", callback_data="ɢʀᴏᴜᴘ")],
        [InlineKeyboardButton(f"✧ {lang[6]} ✧", callback_data="help"),
         InlineKeyboardButton(f"✧ {lang[7]} ✧", callback_data="about")],
        [InlineKeyboardButton(f"✧ {lang[8]} ✧", callback_data="topsearch"),
         InlineKeyboardButton(f"✧ {lang[9]} ✧", callback_data="premium_info")],
        [InlineKeyboardButton(f"✧ {await _ui_label(user.id, 'content_admin')} ✧", callback_data="ct:start")],
        [InlineKeyboardButton(f"🌐 {lang[10]}", callback_data="lang:change")]
    ]
    if user.id in ADMINS:
        buttons.append([InlineKeyboardButton(f"👑 {lang[11]} 👑", callback_data="ap:home")])
    caption = script.START_TXT.format(user.mention, greeting, temp.U_NAME, temp.B_NAME)
    await client.send_photo(
        chat_id=message.chat.id,
        photo=random.choice(PICS),
        caption=caption,
        reply_markup=InlineKeyboardMarkup(buttons),
        parse_mode=enums.ParseMode.HTML
    )

async def _edit_language_home(client, message, user, language):
    """Restore the home menu in-place when Back is pressed; keep the same chat message."""
    lang = LANGUAGES.get(language, LANGUAGES["en"])
    current_time = datetime.now(pytz.timezone(TIMEZONE))
    hour = current_time.hour
    greeting = lang[12] if hour < 12 else lang[13] if hour < 17 else lang[14] if hour < 21 else lang[15]
    buttons = [
        [InlineKeyboardButton(f"✧ {lang[4]} ✧", callback_data="channel"),
         InlineKeyboardButton(f"✧ {lang[5]} ✧", callback_data="ɢʀᴏᴜᴘ")],
        [InlineKeyboardButton(f"✧ {lang[6]} ✧", callback_data="help"),
         InlineKeyboardButton(f"✧ {lang[7]} ✧", callback_data="about")],
        [InlineKeyboardButton(f"✧ {lang[8]} ✧", callback_data="topsearch"),
         InlineKeyboardButton(f"✧ {lang[9]} ✧", callback_data="premium_info")],
        [InlineKeyboardButton(f"✧ {await _ui_label(user.id, 'content_admin')} ✧", callback_data="ct:start")],
        [InlineKeyboardButton(f"🌐 {lang[10]}", callback_data="lang:change")]
    ]
    if user.id in ADMINS:
        buttons.append([InlineKeyboardButton(f"👑 {lang[11]} 👑", callback_data="ap:home")])
    caption = script.START_TXT.format(user.mention, greeting, temp.U_NAME, temp.B_NAME)
    await client.edit_message_media(
        chat_id=message.chat.id,
        message_id=message.id,
        media=InputMediaPhoto(
            media=random.choice(PICS),
            caption=caption,
            parse_mode=enums.ParseMode.HTML
        ),
        reply_markup=InlineKeyboardMarkup(buttons)
    )

@Client.on_message(filters.command("language") & filters.private)
async def change_language_command(client, message):
    await _show_language_picker(client, message.chat.id, message.from_user.id)

@Client.on_callback_query(filters.regex(r"^lang:change$"))
async def change_language_callback(client, query):
    await query.answer()
    try:
        await query.message.delete()
    except Exception as e:
        logger.warning("Could not delete old language menu: %s", e)
    await _show_language_picker(client, query.message.chat.id, query.from_user.id)

@Client.on_callback_query(filters.regex(r"^lang:set:([a-z]{2}):(\d+)$"))
async def set_language_callback(client, query):
    match = query.matches[0]
    language, owner_id = match.group(1), int(match.group(2))
    if query.from_user.id != owner_id:
        return await query.answer("This language menu is not for you.", show_alert=True)
    if language not in LANGUAGES:
        return await query.answer("Invalid language.", show_alert=True)
    await db.set_language(owner_id, language)
    await query.answer("Language saved!")
    try:
        await query.message.delete()
    except Exception:
        pass
    await _send_language_home(client, query.message, query.from_user, language)
