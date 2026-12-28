"""İstemcinin bütün metinleri, Türkçe ve İngilizce. / All client texts, Turkish and English."""
import ctypes

DILLER = ("tr", "en")
_secili = "en"


def windows_dili():
    return "tr" if ctypes.WinDLL("kernel32").GetUserDefaultUILanguage() & 0x3FF == 0x1F else "en"


def dil():
    return _secili


def dil_sec(yeni):
    global _secili
    _secili = yeni if yeni in DILLER else "en"


def t(ad, **alan):
    return METINLER[ad][DILLER.index(_secili)].format(**alan)


def bolumler():
    """[(bölüm başlığı, ilk sorunun numarası)]"""
    n, sonuc = 0, []
    for baslik, liste in BOLUMLER:
        sonuc.append((baslik[DILLER.index(_secili)], n))
        n += len(liste)
    return sonuc


def sorular():
    return [(s[_secili], c[_secili]) for s, c in SORULAR]


# Geçidin ve istemcinin hata kodları; N8RO'ya giden cevapta da bunlar görünür.
HATALAR = {
    "anahtar_gecersiz": ("Anahtar geçersiz veya süresi dolmuş.", "The key is invalid or has expired."),
    "paylasim_kapali": ("Paylaşım şu an kapalı.", "Sharing is turned off right now."),
    "koltuk_yok": ("Yerin yok. BetterTogether'da sıraya gir.", "You have no seat. Join the queue in BetterTogether."),
    "kart_dolu": ("Ekran kartı şu an dolu, biraz sonra dene.", "The graphics card is full right now. Try again soon."),
    "engellendi": ("Erişimin durduruldu. Paylaşım sahibine yaz.", "Your access was stopped. Contact the owner."),
    "kesildi": ("Bağlantın bir süreliğine kesildi. Paylaşım sahibine yaz.",
                "You were disconnected for a while. Contact the owner."),
    "durduruldu": ("Anahtarın iki yerde birden kullanıldığı için durduruldu. Paylaşım sahibine yaz.",
                   "Your key was used in two places at once, so it was stopped. Contact the owner."),
    "saat_disi": ("Şu an sana ayrılan saatlerin dışındasın.", "You are outside the hours set for you."),
    "gunluk_sinir": ("Bugünkü kullanım süren doldu. Gece yarısı yenilenir.", "You have used up your time for today. It renews at midnight."),
    "istemci_eski": ("Bu sürüm eski. Güncelle'ye bas veya paylaşım sahibinden yenisini iste.",
                     "This version is out of date. Press Update or ask the owner for the new one."),
    "baska_cihaz": ("Bu anahtar başka bir bilgisayara bağlı. Bu bilgisayarı kullanacaksan paylaşım sahibi onaylamalı.",
                    "This key belongs to another computer. The owner must approve this one before you can use it."),
    "cok_deneme": ("Çok fazla başarısız deneme oldu. 15 dakika sonra yeniden dene.",
                   "Too many failed attempts. Try again in 15 minutes."),
    "cok_hizli": ("Çok fazla istek gönderildi. Birkaç saniye bekle.", "Too many requests. Wait a few seconds."),
    "istek_suruyor": ("Önceki istek henüz bitmedi.", "The previous request has not finished yet."),
    "motor_hazir_degil": ("ARDY hazırlanıyor, birkaç saniye bekle.", "ARDY is starting. Wait a few seconds."),
    "oturum_yok": ("Bu hareket kapanmış; yeniden başlat.", "This motion has ended. Start it again."),
    "gecersiz_istek": ("ARDY bu isteği kabul etmedi.", "ARDY did not accept this request."),
    "ardy_reddetti": ("ARDY bu isteği kabul etmedi.", "ARDY did not accept this request."),
    "ic_hata": ("Paylaşılan bilgisayarda bir hata oldu. Yeniden dene.", "Something failed on the shared computer. Try again."),
    "baglanti_yok": ("Paylaşılan bilgisayara ulaşılamıyor. İnternetini ve paylaşımın açık olduğunu kontrol et.",
                     "Cannot reach the shared computer. Check your internet and that sharing is on."),
    "adres_yok": ("Bu adres bulunamadı. Paylaşım kapalı olabilir. Adresi ve internetini de kontrol et.",
                  "This address was not found. Sharing may be off. Also check the address and your internet."),
    "sertifika": ("Güvenli bağlantı doğrulanamadı. Bilgisayarının tarihini ve saatini kontrol et.",
                  "The secure connection could not be verified. Check your computer's date and time."),
    "ayar_yok": ("Önce adresi ve anahtarı gir.", "Enter the address and key first."),
    "adres_bozuk": ("Adres geçersiz. Örnek: https://ornek.adres", "The address is not valid. Example: https://example.address"),
    "adres_sifresiz": ("Adres https:// ile başlamalı; yoksa anahtarın yolda görülebilir.",
                       "The address must start with https://, or others could see your key on the way."),
    "adres_kendisi": ("Bu adres istemcinin kendisi.", "This address is the client itself."),
    "anahtar_bozuk": ("Anahtar 'ardy_' ile başlamalı. Eksiksiz yapıştırdığından emin ol.",
                      "The key must start with 'ardy_'. Make sure you pasted all of it."),
    "kaydedilemedi": ("Adres ve anahtar kaydedilemedi. Diskte yer olduğundan emin ol.", "The address and key could not be saved. Check your disk space."),
}

METINLER = {
    **HATALAR,
    "pencere": ("BetterTogether", "BetterTogether"),
    "beklenmeyen": ("Beklenmeyen hata: {kod}", "Unexpected error: {kod}"),
    "d_baslangic": ("Bağlanıyor…", "Connecting…"), "a_baslangic": ("Birkaç saniye sürebilir.", "This can take a few seconds."),
    "d_ayarsiz": ("Hoş geldin", "Welcome"),
    "a_ayarsiz": ("Kartını paylaşan kişiden aldığın adresi ve anahtarı yapıştır.",
                  "Paste the address and key from the person sharing their card."),
    "d_disarida": ("Bağlı değilsin", "Not connected"),
    "a_disarida_bos": ("Sırada bekleyen yok.", "Nobody is waiting."),
    "a_disarida": ("Sırada bekleyen: {n}", "People waiting: {n}"), "b_disarida": ("Sıraya gir", "Join the queue"),
    "d_bekliyor": ("Sıradasın: {n}.", "In the queue: number {n}"),
    "a_bekliyor": ("Sıra gelince pencere öne çıkar. Açık bırak.", "This window comes to the front when it is your turn. Keep it open."),
    "b_bekliyor": ("Sıradan çık", "Leave the queue"),
    "d_sira_sende": ("Sıra sende!", "It is your turn!"),
    "a_sira_sende": ("Girmek için {sure} süren var.", "You have {sure} to join."), "b_sira_sende": ("Şimdi gir", "Join now"),
    "d_koltukta": ("Hazır", "Ready"),
    "a_koltukta": ("N8RO'da ARDY'yi kullanabilirsin. Sırada bekleyen yok.",
                   "You can use ARDY in N8RO. Nobody is waiting."),
    "a_koltukta_sure": ("N8RO'da ARDY'yi kullanabilirsin. Bekleyen var, {sure} sonra yerin ona geçer.",
                        "You can use ARDY in N8RO. Someone is waiting and gets your seat in {sure}."),
    "b_koltukta": ("Ayrıl", "Leave"),
    "d_hata": ("Bağlanamadı", "Could not connect"), "b_hata": ("Yeniden dene", "Try again"),
    "d_yeni": ("Beklenmeyen cevap", "Unexpected answer"),
    "a_yeni": ("İstemciyi güncellemen gerekebilir.", "You may need to update the client."),
    "kart": ("Ekran kartı", "Graphics card"), "kart_yok": ("Bağlanınca görünür", "Shown after connecting"),
    "n8ro": ("N8RO", "N8RO"), "n8ro_yok": ("Henüz bağlanmadı", "Not connected yet"),
    "n8ro_var": ("Bağlı", "Connected"), "n8ro_sustu": ("{n} dakikadır istek göndermiyor", "No requests for {n} min"),
    "gecikme": ("Hareket gecikmesi", "Motion delay"), "gecikme_yok": ("Henüz hareket yok", "No motion yet"),
    "n8ro_ipucu": ("Sırada N8RO var: N8RO'yu aç, 3D Viewer'da ARDY panelini kullan. N8RO zaten açıksa kapatıp yeniden aç.",
                   "Next is N8RO: open it and use the ARDY panel in 3D Viewer. If N8RO is already open, close and reopen it."),
    "tp_ac": ("Aç", "Open"), "tp_cik": ("Çık", "Exit"),
    "tp_acik": ("Program açık", "Still running"),
    "tp_acik_a": ("Yerin duruyor. Açmak için saatin yanındaki simgeye tıkla, çıkmak için sağ tıklayıp Çık'ı seç.",
                  "You keep your seat. Click the icon near the clock to open it, or right-click it and choose Exit."),
    "tp_sira": ("Sıra sende", "Your turn"), "tp_az": ("Süren azaldı", "Time is running out"),
    "tp_az_gunluk": ("Bugün için yaklaşık {n} dakikan kaldı.", "You have about {n} min left today."),
    "tp_az_kalan": ("Bekleyen var. Yaklaşık {n} dakika sonra yerin ona geçer.", "Someone is waiting and gets your seat in about {n} min."),
    "tp_bitti": ("Bağlantın bitti", "Session ended"),
    "tp_bitti_a": ("Yerin boşaldı. Devam etmek için yeniden sıraya gir.", "Your seat was freed. Join the queue again to continue."),
    "bugun": ("Bugünkü süre", "Time today"), "bugun_yok": ("Bağlanınca görünür", "Shown after connecting"),
    "bugun_kalan": ("{n} dakika kaldı", "{n} min left"), "bugun_sinirsiz": ("Sınırsız", "Unlimited"),
    "adres": ("Adres", "Address"), "anahtar": ("Anahtar", "Key"),
    "baglanti": ("Bağlantı adresi", "Connection address"), "degistir": ("Değiştir", "Change"),
    "baglan": ("Bağlan", "Connect"), "vazgec": ("Vazgeç", "Cancel"),
    "anahtar_kayitli": ("Anahtar kayıtlı. Yalnızca değiştireceksen yenisini yapıştır.",
                        "Your key is saved. Paste a new one only to replace it."),
    "adres_degisti": ("Adres değişti. Güvenlik için anahtarı yeniden yapıştır.", "The address changed. For safety, paste the key again."),
    "goster": ("Göster", "Show"), "gizle": ("Gizle", "Hide"),
    "gizlilik": ("IP adresin, kullandığın zaman ve istek sayısı kaydedilir, 30 gün sonra silinir. Hareketlerinin içeriği "
                 "kaydedilmez. Anahtarın yalnızca bu bilgisayarda çalışır ve burada şifreli saklanır.",
                 "Your IP address, usage times and number of requests are recorded and deleted after 30 days. The content of "
                 "your motions is not recorded. Your key works only on this computer and is stored encrypted."),
    "surum": ("Sürüm {surum}", "Version {surum}"), "g_ara": ("Güncelleme ara", "Check for updates"),
    "g_var": ("Yeni sürüm var: {surum}", "New version available: {surum}"), "g_kur": ("Güncelle", "Update"),
    "g_yok": ("En güncel sürümü kullanıyorsun.", "You have the latest version."),
    "g_kuruluyor": ("Güncelleniyor… Program birkaç saniye içinde yeniden açılacak.",
                    "Updating… The program will reopen in a few seconds."),
    "g_ulasilamadi": ("Güncelleme aranamadı. İnternetini kontrol et.", "Could not check for updates. Check your internet."),
    "g_guvensiz": ("Güncelleme doğrulanamadı, kurulmadı. Paylaşım sahibine haber ver.",
                   "The update could not be verified and was not installed. Tell the owner."),
    "g_yazilamadi": ("Güncelleme yazılamadı. Programı Belgeler gibi yazılabilir bir klasöre taşı.",
                     "The update could not be written. Move the program to a folder you can write to, such as Documents."),
    "g_acilmadi": ("Yeni sürüm açılamadı, eski sürüme dönüldü. Paylaşım sahibine haber ver.",
                   "The new version did not start, so the old one was restored. Tell the owner."),
    "dene": ("Bağlantıyı dene", "Test connection"), "deneniyor": ("Deneniyor…", "Testing…"),
    "kopyala": ("Sonucu kopyala", "Copy result"), "kopyalandi": ("Kopyalandı", "Copied"),
    "deneme_not": ("Sorun sürerse sonucu kopyalayıp paylaşım sahibine gönder. Anahtarın sonuçta yer almaz.",
                   "If the problem continues, copy the result and send it to the owner. It does not contain your key."),
    "s_ulasma": ("Paylaşılan bilgisayar", "Shared computer"), "s_ulasti": ("ulaşıldı, {ms} ms", "reached, {ms} ms"),
    "s_anahtar": ("Anahtar", "Key"), "s_gecerli": ("geçerli", "valid"), "s_ardy": ("ARDY", "ARDY"),
    "s_hazir": ("hazır, {kart}", "ready, {kart}"),
    "sorular": ("Sıkça sorulan sorular", "Frequently asked questions"),
    "sorular_kisa": ("Sorular", "Questions"), "tum_sorular": ("Tümü ({n})", "All ({n})"),
    "claude": ("Claude ile kullan", "Use with Claude"),
    "c_ne": ("Claude'un ARDY'yi doğru kullanması için hazır bir talimat: istekler, sınırlar, örnek kod ve hatalar.",
             "Ready-made instructions that teach Claude to use ARDY: requests, limits, example code and errors."),
    "c_adimlar": ("Talimatı kopyala.\nBu bilgisayarda çalışan Claude Code'a yapıştır.\nAltına ne istediğini yaz.",
                  "Copy the instructions.\nPaste them into Claude Code running on this computer.\nAdd what you want below them."),
    "c_kopyala": ("Talimatı kopyala", "Copy instructions"),
    "c_not": ("Anahtarın talimatta yer almaz, Claude'a da verme. Claude'un istekleri de senin günlük sürenden düşer. Tarayıcıdaki "
              "Claude sohbeti bu bilgisayardaki ARDY'ye ulaşamaz, ama kod yazmana yardım edebilir.",
              "The instructions do not contain your key; do not give it to Claude either. Claude's requests also use your daily time. "
              "The Claude chat in a browser cannot reach ARDY on this computer, but it can help you write code."),
    "port_dolu": ("9560 numaralı port dolu.\n\nBu program zaten açık olabilir ya da N8RO kendi ARDY'sini başlatmış olabilir. "
                  "N8RO'yu kapat, önce bu programı, sonra N8RO'yu aç.",
                  "Port 9560 is in use.\n\nThis program may already be open, or N8RO may have started its own ARDY. "
                  "Close N8RO, open this program first, then open N8RO."),
}


def _s(tr, tr_cevap, en, en_cevap):
    return {"tr": tr, "en": en}, {"tr": tr_cevap, "en": en_cevap}


BOLUMLER = [
    (('Başlarken', 'Getting started'), [
        _s("Bu program ne yapar?",
           "N8RO'daki ARDY güçlü bir NVIDIA kartı ister. Bu program, ARDY'nin hesaplarını sana izin veren kişinin ekran kartında "
           "yaptırır. N8RO ve projen senin bilgisayarında kalır.",
           "What does this program do?",
           "ARDY in N8RO needs a strong NVIDIA card. This program runs ARDY's calculations on the card of the person who gave "
           "you access. N8RO and your project stay on your own computer."),
        _s('Adresi ve anahtarı nereden alırım?',
           "Kartını paylaşan kişiden. Bu herkese açık bir hizmet değildir: programı GitHub'dan indirmek tek başına yetmez, o kişinin seni eklemesi gerekir. Program bir hesap, kart bilgisi veya ödeme istemez. Adresi ve anahtarı tanımadığın birinden alma.",
           'Where do I get the address and key?',
           'From the person who shares their card. This is not a public service: downloading the program from GitHub is not enough, that person must add you. The program never asks for an account, card details or payment. Do not use an address or key from someone you do not know.'),
        _s("Nasıl kullanırım?",
           "1. N8RO açıksa kapat.\n2. Bu programda Sıraya gir'e bas.\n3. Hazır yazınca N8RO'yu aç.\n"
           "4. 3D Viewer'daki ARDY panelini kullan. Bu program açık kalsın; pencereyi kapatırsan saatin yanında çalışır.\n5. İşin bitince Ayrıl'a bas, yerin boşalır.",
           "How do I use it?",
           "1. Close N8RO if it is open.\n2. Press Join the queue in this program.\n3. When it says Ready, open N8RO.\n"
           "4. Use the ARDY panel in 3D Viewer. Keep this program open; if you close the window, it keeps running near the clock.\n5. Press Leave when you are done to free your seat."),
        _s("NVIDIA kartının kullanıldığını nasıl anlarım?",
           "Ana sayfadaki Ekran kartı satırında kartın adı yazar. N8RO'nun ARDY panelinde de Online ve aynı kart adı görünür.",
           "How do I know the NVIDIA card is being used?",
           "The Graphics card line on the main page shows its name. The ARDY panel in N8RO also shows Online and the same card name."),
        _s("Mac'te kullanabilir miyim?",
           "N8RO yalnızca Windows 10 ve 11'de çalışır, bu yüzden ayrı bir Mac sürümü yok. Mac'inde Parallels gibi bir programla Windows çalıştırıyorsan hem N8RO'yu hem BetterTogether'ı o Windows'un içine kur.",
           'Can I use it on a Mac?',
           'N8RO runs only on Windows 10 and 11, so there is no separate Mac version. If you run Windows on your Mac with a program such as Parallels, install both N8RO and BetterTogether inside that Windows.'),
        _s('Benim NVIDIA kartım varsa gerekir mi?',
           "Kartın ARDY'yi kaldırıyorsa gerekmez, N8RO kendi ARDY'sini kullanır. İkisi aynı anda çalışamaz; kendi kartınla kullanacaksan BetterTogether'ı kapat ve N8RO'yu yeniden aç.",
           'Do I need it if I have an NVIDIA card?',
           'Not if your card can run ARDY; N8RO then uses its own. The two cannot run together. To use your own card, close BetterTogether and reopen N8RO.'),
    ]),
    (('Kurulum ve güncelleme', 'Installing and updating'), [
        _s('Hangi dosyayı indirmeliyim?',
           "Çoğu kişi için BetterTogether-Setup.exe: kurar, Başlat menüsüne ve masaüstüne kısayol koyar, yönetici izni istemez. Kurmak istemiyorsan veya .exe engelleniyorsa BetterTogether.zip dosyasını ayıkla ve içindeki BetterTogether.cmd'yi aç. İkisi aynı programdır.",
           'Which file should I download?',
           'For most people, BetterTogether-Setup.exe: it installs the program, adds Start menu and desktop shortcuts and needs no administrator rights. If you do not want to install, or the .exe is blocked, extract BetterTogether.zip and open BetterTogether.cmd. Both are the same program.'),
        _s('Windows "bilgisayarınızı korudu" diyor',
           "Program ücretli bir yayıncı sertifikasıyla imzalı olmadığı için Windows onu tanımıyor. Önce dosyayı doğru yerden, github.com/semre57/bettertogether adresinden indirdiğinden emin ol. İstersen PowerShell'de Get-FileHash ile kodunu sürüm sayfasındaki SHA256.txt ile karşılaştır. Eminsen Ek bilgi > Yine de çalıştır'ı seç; değilsen açma.",
           'Windows says it "protected your PC"',
           'Windows does not recognise the program because it is not signed with a paid publisher certificate. First make sure you downloaded it from the right place, github.com/semre57/bettertogether. You can also compare its Get-FileHash code in PowerShell with SHA256.txt on the release page. If you are sure, choose More info > Run anyway; if not, do not open it.'),
        _s('Virüs programı engelledi veya sildi',
           "Virüs programını kapatma. .exe yerine .zip'i dene; onun içindeki programlar Python'ın kendi imzalı dosyalarıdır. Yine engellenirse uyarının adını paylaşım sahibine gönder. Gmail ve bazı siteler .exe dosyalarını her zaman reddeder, bu virüs olduğu anlamına gelmez.",
           'My antivirus blocked or deleted it',
           "Do not turn your antivirus off. Try the .zip instead of the .exe; the programs inside are Python's own signed files. If that is blocked too, send the name of the warning to the owner. Gmail and some sites always reject .exe files; that does not mean it is a virus."),
        _s('"9560 numaralı port dolu" diyor',
           "BetterTogether zaten açık olabilir; görev çubuğuna ve saatin yanına bak. Değilse N8RO kendi ARDY'sini başlatmıştır: N8RO'yu tamamen kapat, önce BetterTogether'ı, sonra N8RO'yu aç. Düzelmezse bilgisayarı yeniden başlat.",
           'It says "Port 9560 is in use"',
           'BetterTogether may already be open; check the taskbar and the icons near the clock. Otherwise N8RO has started its own ARDY: close N8RO completely, open BetterTogether first, then N8RO. If that does not help, restart the computer.'),
        _s("Program nasıl güncellenir?",
           "Yeni sürüm çıkınca ana sayfada haber verir. Güncelle'ye basarsın, program birkaç saniye içinde yeniden açılır. "
           "Yerin, adresin ve anahtarın korunur. Yalnızca paylaşım sahibinin imzaladığı sürümler kurulur. "
           "Program yeni sürüm için GitHub'a bakar; GitHub, açtığın her site gibi IP adresini görür.",
           "How is the program updated?",
           "When there is a new version, the main page tells you. Press Update and the program reopens in a few seconds. "
           "Your seat, address and key are kept. Only versions signed by the owner are installed. "
           "The program checks GitHub for new versions; like any website, GitHub sees your IP address."),
        _s('Nasıl kaldırırım?',
           '.exe ile kurduysan: Windows Ayarları > Uygulamalar > BetterTogether > Kaldır. Kayıtlı anahtarın da silinsin mi diye sorar. .zip kullandıysan pencereyi kapatıp klasörü silmen yeter.',
           'How do I remove it?',
           'If you used the .exe: Windows Settings > Apps > BetterTogether > Uninstall. It asks whether to delete your saved key too. If you used the .zip, close the window and delete the folder.'),
        _s('Claude ile kullanabilir miyim?',
           "Evet. Ana sayfadaki Claude ile kullan düğmesi hazır bir talimat kopyalar; bunu bu bilgisayarda çalışan Claude Code'a yapıştır. "
           "Anahtarını Claude'a verme, gerekmez. Claude'un istediği hareketler de günlük sürenden düşer ve veri olarak gelir, N8RO'daki "
           "karakteri oynatmaz. İkisini birlikte kullanabilirsin: Claude'un hareketi N8RO'dakini durdurmaz.",
           'Can I use it with Claude?',
           "Yes. The Use with Claude button on the main page copies ready-made instructions; paste them into Claude Code running on this "
           "computer. Do not give Claude your key, it is not needed. Motion that Claude requests also uses your daily time and comes back "
           "as data; it does not move the character in N8RO. You can use both at the same time: Claude's motion does not stop "
           "the one in N8RO."),
    ]),
    (('Bağlantı sorunları', 'Connection problems'), [
        _s('Bağlanamıyorum, nereden başlamalıyım?',
           "Ana sayfada Bağlantıyı dene'ye bas; hangi adımda takıldığını söyler. En sık nedenler: paylaşım kapalıdır, paylaşan bilgisayar uykudadır veya internetin kesiktir. Paylaşım sahibine açık olup olmadığını sor. Sorun sürerse Sonucu kopyala ile ona gönder, anahtarın sonuçta yer almaz.",
           'I cannot connect. Where do I start?',
           'Press Test connection on the main page; it shows which step fails. The usual reasons: sharing is off, the sharing computer is asleep, or your internet is down. Ask the owner whether sharing is on. If the problem continues, use Copy result and send it to them; it does not contain your key.'),
        _s('Evde çalışıyor, okulda veya işte çalışmıyor',
           "Bazı okul, yurt ve iş ağları ya da VPN'ler bu tür adresleri engeller. Telefonunun internetini paylaşarak dene. Onunla çalışıyorsa engel o ağdadır.",
           'It works at home but not at school or work',
           "Some school, dormitory and work networks or VPNs block this kind of address. Try your phone's hotspot. If that works, the network is blocking it."),
        _s('"Güvenli bağlantı doğrulanamadı" diyor',
           'Bilgisayarının tarihini ve saatini düzelt. Doğruysa araya giren bir okul ağı veya şifreli siteleri tarayan bir virüs programı olabilir; başka bir ağdan dene. Program bu durumda anahtarını hiç göndermez.',
           'It says "The secure connection could not be verified"',
           "Correct your computer's date and time. If they are right, a school network or an antivirus that scans secure sites may be in the way; try another network. In this case the program never sends your key."),
        _s("Anahtarımı kaybettim veya süresi doldu",
           "Paylaşım sahibinden yeni anahtar iste ve ana sayfada Bağlantı adresi'nin yanındaki Değiştir'e basıp yapıştır. Anahtarını başkasına verme.",
           "I lost my key or it expired",
           "Ask the owner for a new key then press Change next to Connection address on the main page and paste it. Do not give your key to anyone else."),
        _s('"Anahtar iki yerde kullanıldı" diyor',
           'Bir anahtar aynı anda tek bilgisayar içindir. Başka bilgisayarda açık kaldıysa orayı kapat ve paylaşım sahibine yaz. Sen değilsen anahtarın başkasının eline geçmiş olabilir: hemen yeni anahtar iste.',
           'It says the key was used in two places',
           'A key is for one computer at a time. If it is still open on another computer, close it there and contact the owner. If that was not you, someone else may have your key: ask for a new one right away.'),
        _s("Bilgisayar değiştirdim",
           "Anahtar ilk kullanıldığı bilgisayara bağlanır. Yeni bilgisayarda aynı anahtarla bir kez dene, sonra paylaşım sahibine "
           "haber ver. O onaylayınca yenisi çalışır, eskisi çalışmaz.",
           "I changed computers",
           "A key is tied to the first computer it is used on. Try the same key once on the new computer, then tell the owner. "
           "Once they approve it, the new one works and the old one stops."),
    ]),
    (('N8RO ve ARDY', 'N8RO and ARDY'), [
        _s("N8RO \"Henüz bağlanmadı\" yazıyor",
           "N8RO'yu tamamen kapat, bu program açıkken yeniden aç, sonra ARDY panelini aç. Sıra önemli: önce bu program, sonra N8RO.",
           "N8RO shows \"Not connected yet\"",
           "Close N8RO completely, reopen it while this program is open, then open the ARDY panel. The order matters: this program first, then N8RO."),
        _s("ARDY ekranda görünmüyor",
           "3D Viewer'da:\n1. Haritada bir kara parçasına yaklaş.\n2. Soldaki ilk düğme > Terrain: Offline Globe\n"
           "3. Aynı panelde Camera > Walk on surface kutusunu işaretle.\n4. Soldaki üçüncü düğme (ARDY) > Spawn ARDY. "
           "Karakter ekranın ortasında çıkar.\n5. Start Live Stream ile yürür, Click-to-Walk ile tıkladığın yere gider.",
           "I cannot see ARDY on the screen",
           "In 3D Viewer:\n1. Move close to land on the map.\n2. First button on the left > Terrain: Offline Globe\n"
           "3. In the same panel, tick Camera > Walk on surface.\n4. Third button on the left (ARDY) > Spawn ARDY. "
           "The character appears in the middle of the screen.\n5. Start Live Stream makes it walk. Click-to-Walk sends it where you click."),
        _s('ARDY tıkladığım yere gitmiyor',
           "Çok uzak (1 km'den fazla) veya engelle çevrili bir yere yürüyemez. Daha yakına tıkla, gerekirse yolu parçalara böl.",
           'ARDY does not go where I click',
           'It cannot walk to a place that is too far (more than 1 km) or closed off by obstacles. Click closer, and split long walks into parts.'),
        _s('ARDY birden durdu',
           'Ana sayfaya bak. Günlük süren dolmuş, yerin sıradakine geçmiş veya bağlantın kopmuş olabilir; orada nedeni yazar. Nedeni yazmıyorsa N8RO\'da hareketi yeniden başlat.',
           'ARDY suddenly stopped',
           'Look at the main page. Your time for today may be over, your seat may have passed to the next person, or the connection may have dropped; the reason is shown there. If no reason is shown, start the motion again in N8RO.'),
        _s("Hareket geç geliyor veya takılıyor",
           "Ana sayfadaki Hareket gecikmesi satırına bak. Yarım saniye civarı normaldir. Hep 1 saniyenin üstündeyse kablolu "
           "internet dene, indirmeleri durdur. Yine düzelmezse Bağlantıyı dene sonucunu paylaşım sahibine gönder.",
           "Motion is slow or stutters",
           "Look at Motion delay on the main page. Around half a second is normal. If it stays above 1 second, try a wired "
           "connection and pause downloads. If that does not help, send the Test connection result to the owner."),
    ]),
    (('Süre ve sıra', 'Time and queue'), [
        _s("Süre ve sıra nasıl işliyor?",
           "Aynı anda en çok 4 kişi kullanabilir. Günlük süren ana sayfada yazar ve gece yarısı yenilenir. ARDY ekranda dururken "
           "de süre işler, kullanmıyorsan N8RO'yu kapat. Bekleyen varsa bir oturum en çok 30 dakikadır ve en az 2 dakika önceden görürsün. 3 dakika hareket istemezsen yerin boşalır; bekleyen yoksa ilk harekette kendiliğinden geri alınır.",
           "How do time and the queue work?",
           "Up to 4 people can use it at once. Your time for today is on the main page and renews at midnight (the owner's time). "
           "It also runs while ARDY stands still, so close N8RO when you are not using it. If someone is waiting, a session lasts at "
           "most 30 minutes and you see it at least 2 minutes ahead. After 3 minutes without motion your seat is freed; if nobody is waiting, you get it "
           "back automatically with your next motion."),
        _s('Günlük sürem yetmiyor',
           "Paylaşım sahibi senin için süre ekleyebilir; ona yaz. Süren ARDY ekranda dururken de işler, bu yüzden ara verirken N8RO'yu kapat.",
           'My daily time is not enough',
           'The owner can add time for you; contact them. Your time also runs while ARDY stands still, so close N8RO when you take a break.'),
    ]),
    (('Gizlilik ve güvenlik', 'Privacy and security'), [
        _s("Paylaşım sahibi neyi görebilir?",
           "IP adresini, ne zaman kullandığını ve kaç istek gönderdiğini görür. Ekranını, dosyalarını veya projeni göremez. "
           "ARDY'ye yalnızca hareketin türü, yürüyeceği yol, zeminin yüksekliği ve engellerin yeri gider; bunlar kaydedilmez.",
           "What can the owner see?",
           "They see your IP address, when you used it and how many requests you sent. They cannot see your screen, files or "
           "project. Only the type of motion, the path, ground heights and obstacle positions go to ARDY, and these are not recorded."),
        _s('Bu program bilgisayarıma zarar verebilir mi?',
           "Yönetici izni istemez, dosyalarına bakmaz ve dışarıdan komut kabul etmez; yalnızca bu bilgisayardaki N8RO'dan gelen hareket isteklerini iletir. Kodu açıktır, GitHub'da okuyabilirsin. Yine de hiçbir program için yüzde yüz güvence verilemez; yalnızca resmi sayfadan indir.",
           'Can this program harm my computer?',
           'It needs no administrator rights, does not look at your files and takes no commands from outside; it only passes on motion requests from N8RO on this computer. Its code is open and you can read it on GitHub. Still, no program can be guaranteed one hundred percent; download it only from the official page.'),
        _s('Anahtarım çalınırsa ne olur?',
           'Anahtar ilk kullanıldığı bilgisayara bağlıdır, başka bilgisayarda onay olmadan çalışmaz ve paylaşım sahibine uyarı gider. Yine de hemen haber ver; eskisini geçersiz kılıp yenisini verir.',
           'What happens if my key is stolen?',
           'A key is tied to the first computer it is used on. It does not work on another one without approval, and the owner gets a warning. Still, tell them right away; they can cancel it and give you a new one.'),
        _s('Kartını paylaşan kişi için risk var mı?',
           'Gelen istekler dosya veya komut değil, yalnızca denetlenmiş hareket bilgisidir. İstekler ayrı ve kısıtlı bir Windows hesabında çalışır; uzak masaüstü veya dosya erişimi yoktur. Paylaşan kişi istediği an kapatabilir.',
           'Is it risky for the person sharing their card?',
           'Requests are not files or commands, only checked motion data. They run under a separate, restricted Windows account; there is no remote desktop or file access. The owner can turn sharing off at any time.'),
        _s('Bir güvenlik açığı buldum',
           'Herkese açık yazma. GitHub sayfasındaki Security > Report a vulnerability ile gizli olarak bildir.',
           'I found a security problem',
           'Please do not post it publicly. Report it privately on the GitHub page under Security > Report a vulnerability.'),
    ]),
]
SORULAR = [s for _, liste in BOLUMLER for s in liste]
