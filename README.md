<img src="logo-256.png" width="96" alt="">

# BetterTogether

Shared graphics card client for ARDY · ARDY için ekran kartı paylaşım istemcisi

[English](#english) · [Türkçe](#türkçe)

## English

Use ARDY in N8RO on a computer without an NVIDIA card. The client listens where N8RO looks for ARDY (`127.0.0.1:9560`) and passes motion requests to a graphics card that someone shares with you. You need an address and a key from that person; without them the program does nothing.

**Install**

1. Close N8RO and download one of these from [Releases](../../releases/latest):
   - `BetterTogether-Setup.exe`: installs for your Windows account, no administrator rights needed.
   - `BetterTogether.zip`: no installation; extract it and open `BetterTogether.cmd`.
2. Open BetterTogether and paste your address and key.
3. Press **Join the queue**. When it says **Ready**, open N8RO.

Windows 10 or 11 is required, as for N8RO. The files are not signed with a paid certificate, so Windows may warn you; see the questions below. The codes in `SHA256.txt` let you check your download.

**Use with Claude:** the button on the main page copies ready-made instructions for Claude Code. You can also read them in [CLAUDE-GUIDE.md](CLAUDE-GUIDE.md).

**Frequently asked questions**

<!-- sss-en -->

**Getting started**

<details><summary>What does this program do?</summary>

ARDY in N8RO needs a strong NVIDIA card. This program runs ARDY's calculations on the card of the person who gave you access. N8RO and your project stay on your own computer.

</details>

<details><summary>Where do I get the address and key?</summary>

From the person who shares their card. This is not a public service: downloading the program from GitHub is not enough, that person must add you. The program never asks for an account, card details or payment. Do not use an address or key from someone you do not know.

</details>

<details><summary>How do I use it?</summary>

1. Close N8RO if it is open.<br>
2. Press Join the queue in this program.<br>
3. When it says Ready, open N8RO.<br>
4. Use the ARDY panel in 3D Viewer. Keep this program open; if you close the window, it keeps running near the clock.<br>
5. Press Leave when you are done to free your seat.

</details>

<details><summary>How do I know the NVIDIA card is being used?</summary>

The Graphics card line on the main page shows its name. The ARDY panel in N8RO also shows Online and the same card name.

</details>

<details><summary>Can I use it on a Mac?</summary>

N8RO runs only on Windows 10 and 11, so there is no separate Mac version. If you run Windows on your Mac with a program such as Parallels, install both N8RO and BetterTogether inside that Windows.

</details>

<details><summary>Do I need it if I have an NVIDIA card?</summary>

Not if your card can run ARDY; N8RO then uses its own. The two cannot run together. To use your own card, close BetterTogether and reopen N8RO.

</details>

**Installing and updating**

<details><summary>Which file should I download?</summary>

For most people, BetterTogether-Setup.exe: it installs the program, adds Start menu and desktop shortcuts and needs no administrator rights. If you do not want to install, or the .exe is blocked, extract BetterTogether.zip and open BetterTogether.cmd. Both are the same program.

</details>

<details><summary>Windows says it "protected your PC"</summary>

Windows does not recognise the program because it is not signed with a paid publisher certificate. First make sure you downloaded it from the right place, github.com/semre57/bettertogether. You can also compare its Get-FileHash code in PowerShell with SHA256.txt on the release page. If you are sure, choose More info &gt; Run anyway; if not, do not open it.

</details>

<details><summary>My antivirus blocked or deleted it</summary>

Do not turn your antivirus off. Try the .zip instead of the .exe; the programs inside are Python's own signed files. If that is blocked too, send the name of the warning to the owner. Gmail and some sites always reject .exe files; that does not mean it is a virus.

</details>

<details><summary>It says "Port 9560 is in use"</summary>

BetterTogether may already be open; check the taskbar and the icons near the clock. Otherwise N8RO has started its own ARDY: close N8RO completely, open BetterTogether first, then N8RO. If that does not help, restart the computer.

</details>

<details><summary>How is the program updated?</summary>

When there is a new version, the main page tells you. Press Update and the program reopens in a few seconds. Your seat, address and key are kept. Only versions signed by the owner are installed. The program checks GitHub for new versions; like any website, GitHub sees your IP address.

</details>

<details><summary>How do I remove it?</summary>

If you used the .exe: Windows Settings &gt; Apps &gt; BetterTogether &gt; Uninstall. It asks whether to delete your saved key too. If you used the .zip, close the window and delete the folder.

</details>

<details><summary>Can I use it with Claude?</summary>

Yes. The Use with Claude button on the main page copies ready-made instructions; paste them into Claude Code running on this computer. Do not give Claude your key, it is not needed. Motion that Claude requests also uses your daily time and comes back as data; it does not move the character in N8RO. You can use both at the same time: Claude's motion does not stop the one in N8RO.

</details>

**Connection problems**

<details><summary>I cannot connect. Where do I start?</summary>

Press Test connection on the main page; it shows which step fails. The usual reasons: sharing is off, the sharing computer is asleep, or your internet is down. Ask the owner whether sharing is on. If the problem continues, use Copy result and send it to them; it does not contain your key.

</details>

<details><summary>It works at home but not at school or work</summary>

Some school, dormitory and work networks or VPNs block this kind of address. Try your phone's hotspot. If that works, the network is blocking it.

</details>

<details><summary>It says "The secure connection could not be verified"</summary>

Correct your computer's date and time. If they are right, a school network or an antivirus that scans secure sites may be in the way; try another network. In this case the program never sends your key.

</details>

<details><summary>I lost my key or it expired</summary>

Ask the owner for a new key then press Change next to Connection address on the main page and paste it. Do not give your key to anyone else.

</details>

<details><summary>It says the key was used in two places</summary>

A key is for one computer at a time. If it is still open on another computer, close it there and contact the owner. If that was not you, someone else may have your key: ask for a new one right away.

</details>

<details><summary>I changed computers</summary>

A key is tied to the first computer it is used on. Try the same key once on the new computer, then tell the owner. Once they approve it, the new one works and the old one stops.

</details>

**N8RO and ARDY**

<details><summary>N8RO shows "Not connected yet"</summary>

Close N8RO completely, reopen it while this program is open, then open the ARDY panel. The order matters: this program first, then N8RO.

</details>

<details><summary>I cannot see ARDY on the screen</summary>

In 3D Viewer:<br>
1. Move close to land on the map.<br>
2. First button on the left &gt; Terrain: Offline Globe<br>
3. In the same panel, tick Camera &gt; Walk on surface.<br>
4. Third button on the left (ARDY) &gt; Spawn ARDY. The character appears in the middle of the screen.<br>
5. Start Live Stream makes it walk. Click-to-Walk sends it where you click.

</details>

<details><summary>ARDY does not go where I click</summary>

It cannot walk to a place that is too far (more than 1 km) or closed off by obstacles. Click closer, and split long walks into parts.

</details>

<details><summary>ARDY suddenly stopped</summary>

Look at the main page. Your time for today may be over, your seat may have passed to the next person, or the connection may have dropped; the reason is shown there. If no reason is shown, start the motion again in N8RO.

</details>

<details><summary>Motion is slow or stutters</summary>

Look at Motion delay on the main page. Around half a second is normal. If it stays above 1 second, try a wired connection and pause downloads. If that does not help, send the Test connection result to the owner.

</details>

**Time and queue**

<details><summary>How do time and the queue work?</summary>

Up to 4 people can use it at once. Your time for today is on the main page and renews at midnight (the owner's time). It also runs while ARDY stands still, so close N8RO when you are not using it. If someone is waiting, a session lasts at most 30 minutes and you see it at least 2 minutes ahead. After 3 minutes without motion your seat is freed; if nobody is waiting, you get it back automatically with your next motion.

</details>

<details><summary>My daily time is not enough</summary>

The owner can add time for you; contact them. Your time also runs while ARDY stands still, so close N8RO when you take a break.

</details>

**Privacy and security**

<details><summary>What can the owner see?</summary>

They see your IP address, when you used it and how many requests you sent. They cannot see your screen, files or project. Only the type of motion, the path, ground heights and obstacle positions go to ARDY, and these are not recorded.

</details>

<details><summary>Can this program harm my computer?</summary>

It needs no administrator rights, does not look at your files and takes no commands from outside; it only passes on motion requests from N8RO on this computer. Its code is open and you can read it on GitHub. Still, no program can be guaranteed one hundred percent; download it only from the official page.

</details>

<details><summary>What happens if my key is stolen?</summary>

A key is tied to the first computer it is used on. It does not work on another one without approval, and the owner gets a warning. Still, tell them right away; they can cancel it and give you a new one.

</details>

<details><summary>Is it risky for the person sharing their card?</summary>

Requests are not files or commands, only checked motion data. They run under a separate, restricted Windows account; there is no remote desktop or file access. The owner can turn sharing off at any time.

</details>

<details><summary>I found a security problem</summary>

Please do not post it publicly. Report it privately on the GitHub page under Security &gt; Report a vulnerability.

</details>

<!-- /sss-en -->

**Security**

- The key is encrypted with your Windows account and works on one computer.
- Remote connections must use HTTPS, and the certificate is checked.
- Only pages on your own computer (N8RO) can use the client.
- Updates are installed only when you press **Update**, and only if the owner's signature is valid. If a new version does not start, the old one is restored.
- The person who shares the card sees your IP address, usage times and number of requests. Records are deleted after 30 days. Motion content is not recorded.

This is an independent student project, not made or endorsed by NVIDIA or N8RO. It contains no files from them.

## Türkçe

NVIDIA kartı olmayan bilgisayarda N8RO'daki ARDY'yi kullanmanı sağlar. İstemci, N8RO'nun ARDY'yi aradığı adresi (`127.0.0.1:9560`) dinler ve hareket isteklerini seninle paylaşılan ekran kartına iletir. Adresi ve anahtarı kartını paylaşan kişiden alırsın; onlar olmadan program bir işe yaramaz.

**Kurulum**

1. N8RO'yu kapat ve [Releases](../../releases/latest) sayfasından birini indir:
   - `BetterTogether-Setup.exe`: Windows hesabına kurar, yönetici izni istemez.
   - `BetterTogether.zip`: kurulum yok; ayıkla ve `BetterTogether.cmd`'yi aç.
2. BetterTogether'ı aç, adresini ve anahtarını yapıştır.
3. **Sıraya gir**'e bas. **Hazır** yazınca N8RO'yu aç.

N8RO gibi Windows 10 veya 11 gerekir. Dosyalar ücretli bir sertifikayla imzalı olmadığı için Windows uyarabilir; aşağıdaki sorulara bak. İndirdiğin dosyayı `SHA256.txt` içindeki kodlarla karşılaştırabilirsin.

**Claude ile kullan:** ana sayfadaki düğme, Claude Code için hazır talimatı kopyalar. Metni [CLAUDE-GUIDE.md](CLAUDE-GUIDE.md) dosyasında da okuyabilirsin.

**Sıkça sorulan sorular**

<!-- sss-tr -->

**Başlarken**

<details><summary>Bu program ne yapar?</summary>

N8RO'daki ARDY güçlü bir NVIDIA kartı ister. Bu program, ARDY'nin hesaplarını sana izin veren kişinin ekran kartında yaptırır. N8RO ve projen senin bilgisayarında kalır.

</details>

<details><summary>Adresi ve anahtarı nereden alırım?</summary>

Kartını paylaşan kişiden. Bu herkese açık bir hizmet değildir: programı GitHub'dan indirmek tek başına yetmez, o kişinin seni eklemesi gerekir. Program bir hesap, kart bilgisi veya ödeme istemez. Adresi ve anahtarı tanımadığın birinden alma.

</details>

<details><summary>Nasıl kullanırım?</summary>

1. N8RO açıksa kapat.<br>
2. Bu programda Sıraya gir'e bas.<br>
3. Hazır yazınca N8RO'yu aç.<br>
4. 3D Viewer'daki ARDY panelini kullan. Bu program açık kalsın; pencereyi kapatırsan saatin yanında çalışır.<br>
5. İşin bitince Ayrıl'a bas, yerin boşalır.

</details>

<details><summary>NVIDIA kartının kullanıldığını nasıl anlarım?</summary>

Ana sayfadaki Ekran kartı satırında kartın adı yazar. N8RO'nun ARDY panelinde de Online ve aynı kart adı görünür.

</details>

<details><summary>Mac'te kullanabilir miyim?</summary>

N8RO yalnızca Windows 10 ve 11'de çalışır, bu yüzden ayrı bir Mac sürümü yok. Mac'inde Parallels gibi bir programla Windows çalıştırıyorsan hem N8RO'yu hem BetterTogether'ı o Windows'un içine kur.

</details>

<details><summary>Benim NVIDIA kartım varsa gerekir mi?</summary>

Kartın ARDY'yi kaldırıyorsa gerekmez, N8RO kendi ARDY'sini kullanır. İkisi aynı anda çalışamaz; kendi kartınla kullanacaksan BetterTogether'ı kapat ve N8RO'yu yeniden aç.

</details>

**Kurulum ve güncelleme**

<details><summary>Hangi dosyayı indirmeliyim?</summary>

Çoğu kişi için BetterTogether-Setup.exe: kurar, Başlat menüsüne ve masaüstüne kısayol koyar, yönetici izni istemez. Kurmak istemiyorsan veya .exe engelleniyorsa BetterTogether.zip dosyasını ayıkla ve içindeki BetterTogether.cmd'yi aç. İkisi aynı programdır.

</details>

<details><summary>Windows "bilgisayarınızı korudu" diyor</summary>

Program ücretli bir yayıncı sertifikasıyla imzalı olmadığı için Windows onu tanımıyor. Önce dosyayı doğru yerden, github.com/semre57/bettertogether adresinden indirdiğinden emin ol. İstersen PowerShell'de Get-FileHash ile kodunu sürüm sayfasındaki SHA256.txt ile karşılaştır. Eminsen Ek bilgi &gt; Yine de çalıştır'ı seç; değilsen açma.

</details>

<details><summary>Virüs programı engelledi veya sildi</summary>

Virüs programını kapatma. .exe yerine .zip'i dene; onun içindeki programlar Python'ın kendi imzalı dosyalarıdır. Yine engellenirse uyarının adını paylaşım sahibine gönder. Gmail ve bazı siteler .exe dosyalarını her zaman reddeder, bu virüs olduğu anlamına gelmez.

</details>

<details><summary>"9560 numaralı port dolu" diyor</summary>

BetterTogether zaten açık olabilir; görev çubuğuna ve saatin yanına bak. Değilse N8RO kendi ARDY'sini başlatmıştır: N8RO'yu tamamen kapat, önce BetterTogether'ı, sonra N8RO'yu aç. Düzelmezse bilgisayarı yeniden başlat.

</details>

<details><summary>Program nasıl güncellenir?</summary>

Yeni sürüm çıkınca ana sayfada haber verir. Güncelle'ye basarsın, program birkaç saniye içinde yeniden açılır. Yerin, adresin ve anahtarın korunur. Yalnızca paylaşım sahibinin imzaladığı sürümler kurulur. Program yeni sürüm için GitHub'a bakar; GitHub, açtığın her site gibi IP adresini görür.

</details>

<details><summary>Nasıl kaldırırım?</summary>

.exe ile kurduysan: Windows Ayarları &gt; Uygulamalar &gt; BetterTogether &gt; Kaldır. Kayıtlı anahtarın da silinsin mi diye sorar. .zip kullandıysan pencereyi kapatıp klasörü silmen yeter.

</details>

<details><summary>Claude ile kullanabilir miyim?</summary>

Evet. Ana sayfadaki Claude ile kullan düğmesi hazır bir talimat kopyalar; bunu bu bilgisayarda çalışan Claude Code'a yapıştır. Anahtarını Claude'a verme, gerekmez. Claude'un istediği hareketler de günlük sürenden düşer ve veri olarak gelir, N8RO'daki karakteri oynatmaz. İkisini birlikte kullanabilirsin: Claude'un hareketi N8RO'dakini durdurmaz.

</details>

**Bağlantı sorunları**

<details><summary>Bağlanamıyorum, nereden başlamalıyım?</summary>

Ana sayfada Bağlantıyı dene'ye bas; hangi adımda takıldığını söyler. En sık nedenler: paylaşım kapalıdır, paylaşan bilgisayar uykudadır veya internetin kesiktir. Paylaşım sahibine açık olup olmadığını sor. Sorun sürerse Sonucu kopyala ile ona gönder, anahtarın sonuçta yer almaz.

</details>

<details><summary>Evde çalışıyor, okulda veya işte çalışmıyor</summary>

Bazı okul, yurt ve iş ağları ya da VPN'ler bu tür adresleri engeller. Telefonunun internetini paylaşarak dene. Onunla çalışıyorsa engel o ağdadır.

</details>

<details><summary>"Güvenli bağlantı doğrulanamadı" diyor</summary>

Bilgisayarının tarihini ve saatini düzelt. Doğruysa araya giren bir okul ağı veya şifreli siteleri tarayan bir virüs programı olabilir; başka bir ağdan dene. Program bu durumda anahtarını hiç göndermez.

</details>

<details><summary>Anahtarımı kaybettim veya süresi doldu</summary>

Paylaşım sahibinden yeni anahtar iste ve ana sayfada Bağlantı adresi'nin yanındaki Değiştir'e basıp yapıştır. Anahtarını başkasına verme.

</details>

<details><summary>"Anahtar iki yerde kullanıldı" diyor</summary>

Bir anahtar aynı anda tek bilgisayar içindir. Başka bilgisayarda açık kaldıysa orayı kapat ve paylaşım sahibine yaz. Sen değilsen anahtarın başkasının eline geçmiş olabilir: hemen yeni anahtar iste.

</details>

<details><summary>Bilgisayar değiştirdim</summary>

Anahtar ilk kullanıldığı bilgisayara bağlanır. Yeni bilgisayarda aynı anahtarla bir kez dene, sonra paylaşım sahibine haber ver. O onaylayınca yenisi çalışır, eskisi çalışmaz.

</details>

**N8RO ve ARDY**

<details><summary>N8RO "Henüz bağlanmadı" yazıyor</summary>

N8RO'yu tamamen kapat, bu program açıkken yeniden aç, sonra ARDY panelini aç. Sıra önemli: önce bu program, sonra N8RO.

</details>

<details><summary>ARDY ekranda görünmüyor</summary>

3D Viewer'da:<br>
1. Haritada bir kara parçasına yaklaş.<br>
2. Soldaki ilk düğme &gt; Terrain: Offline Globe<br>
3. Aynı panelde Camera &gt; Walk on surface kutusunu işaretle.<br>
4. Soldaki üçüncü düğme (ARDY) &gt; Spawn ARDY. Karakter ekranın ortasında çıkar.<br>
5. Start Live Stream ile yürür, Click-to-Walk ile tıkladığın yere gider.

</details>

<details><summary>ARDY tıkladığım yere gitmiyor</summary>

Çok uzak (1 km'den fazla) veya engelle çevrili bir yere yürüyemez. Daha yakına tıkla, gerekirse yolu parçalara böl.

</details>

<details><summary>ARDY birden durdu</summary>

Ana sayfaya bak. Günlük süren dolmuş, yerin sıradakine geçmiş veya bağlantın kopmuş olabilir; orada nedeni yazar. Nedeni yazmıyorsa N8RO'da hareketi yeniden başlat.

</details>

<details><summary>Hareket geç geliyor veya takılıyor</summary>

Ana sayfadaki Hareket gecikmesi satırına bak. Yarım saniye civarı normaldir. Hep 1 saniyenin üstündeyse kablolu internet dene, indirmeleri durdur. Yine düzelmezse Bağlantıyı dene sonucunu paylaşım sahibine gönder.

</details>

**Süre ve sıra**

<details><summary>Süre ve sıra nasıl işliyor?</summary>

Aynı anda en çok 4 kişi kullanabilir. Günlük süren ana sayfada yazar ve gece yarısı yenilenir. ARDY ekranda dururken de süre işler, kullanmıyorsan N8RO'yu kapat. Bekleyen varsa bir oturum en çok 30 dakikadır ve en az 2 dakika önceden görürsün. 3 dakika hareket istemezsen yerin boşalır; bekleyen yoksa ilk harekette kendiliğinden geri alınır.

</details>

<details><summary>Günlük sürem yetmiyor</summary>

Paylaşım sahibi senin için süre ekleyebilir; ona yaz. Süren ARDY ekranda dururken de işler, bu yüzden ara verirken N8RO'yu kapat.

</details>

**Gizlilik ve güvenlik**

<details><summary>Paylaşım sahibi neyi görebilir?</summary>

IP adresini, ne zaman kullandığını ve kaç istek gönderdiğini görür. Ekranını, dosyalarını veya projeni göremez. ARDY'ye yalnızca hareketin türü, yürüyeceği yol, zeminin yüksekliği ve engellerin yeri gider; bunlar kaydedilmez.

</details>

<details><summary>Bu program bilgisayarıma zarar verebilir mi?</summary>

Yönetici izni istemez, dosyalarına bakmaz ve dışarıdan komut kabul etmez; yalnızca bu bilgisayardaki N8RO'dan gelen hareket isteklerini iletir. Kodu açıktır, GitHub'da okuyabilirsin. Yine de hiçbir program için yüzde yüz güvence verilemez; yalnızca resmi sayfadan indir.

</details>

<details><summary>Anahtarım çalınırsa ne olur?</summary>

Anahtar ilk kullanıldığı bilgisayara bağlıdır, başka bilgisayarda onay olmadan çalışmaz ve paylaşım sahibine uyarı gider. Yine de hemen haber ver; eskisini geçersiz kılıp yenisini verir.

</details>

<details><summary>Kartını paylaşan kişi için risk var mı?</summary>

Gelen istekler dosya veya komut değil, yalnızca denetlenmiş hareket bilgisidir. İstekler ayrı ve kısıtlı bir Windows hesabında çalışır; uzak masaüstü veya dosya erişimi yoktur. Paylaşan kişi istediği an kapatabilir.

</details>

<details><summary>Bir güvenlik açığı buldum</summary>

Herkese açık yazma. GitHub sayfasındaki Security &gt; Report a vulnerability ile gizli olarak bildir.

</details>

<!-- /sss-tr -->

**Güvenlik**

- Anahtar Windows hesabına özel şifrelenir ve tek bilgisayarda çalışır.
- Uzak bağlantı HTTPS olmak zorundadır, sertifikası doğrulanır.
- İstemciyi yalnızca kendi bilgisayarındaki sayfalar (N8RO) kullanabilir.
- Güncelleme yalnızca sen **Güncelle**'ye basınca ve sahibinin imzası tutarsa kurulur. Yeni sürüm açılmazsa eskisine dönülür.
- Kartını paylaşan kişi IP adresini, kullandığın zamanı ve istek sayısını görür. Kayıtlar 30 gün sonra silinir. Hareketlerin içeriği kaydedilmez.

Bu bağımsız bir öğrenci projesidir; NVIDIA veya N8RO tarafından yapılmamış ya da onaylanmamıştır. Onlara ait dosya içermez.
