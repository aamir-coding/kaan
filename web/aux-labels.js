aux.add([
  ["motor labels","मोटर लेबल","மோட்டார் அடையாளங்கள்"],
  ["Red band: critical motor with a health node. QR codes open","लाल पट्टी स्वास्थ्य नोड वाली महत्वपूर्ण मोटर दिखाती है। QR से खोलें","சிவப்புப் பட்டை கண்காணிப்பு முனையம் உள்ள முக்கிய மோட்டார். QR மூலம் திறக்கவும்"],
  ["Join, then open","जुड़ें और खोलें","இணைத்துத் திறக்கவும்"],
  ["1. Scan to join Wi-Fi","1. Wi-Fi के लिए स्कैन करें","1. Wi-Fi இணைப்பு"],
  ["2. Scan to open","2. खोलने के लिए स्कैन करें","2. திறக்க ஸ்கேன் செய்க"],
  ["No internet needed. Works only inside the factory.","इंटरनेट नहीं चाहिए। सिर्फ़ फ़ैक्टरी में।","இணையம் தேவையில்லை. ஆலைக்குள் மட்டும்."],
  ["Scan: what it draws now, its health, and how to fix any alert.","खपत, स्थिति और समाधान के लिए स्कैन करें।","நுகர்வு, நிலை, தீர்வு பார்க்க ஸ்கேன் செய்க."]
]);

addEventListener("DOMContentLoaded",()=>{
  for(const field of document.querySelectorAll(".lab .meta"))
    field.textContent=field.textContent.replace(" input ",aux.t(" input "," इनपुट "," உள்ளீடு ")).replace("health node",aux.t("health node","नोड","முனையம்"));
});
