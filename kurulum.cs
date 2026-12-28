// BetterTogether kurulumu. / BetterTogether installer.
// Yalnızca bu Windows hesabına kurar, yönetici izni istemez, internete bağlanmaz.
// paketle_exe.py derler: KURULUM tanımlıysa kurar (paket içindedir), değilse kaldırır.
using System;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Threading;
using System.Windows.Forms;
using Microsoft.Win32;

static class Program
{
    const string Ad = "BetterTogether";
    const string KayitYolu = @"Software\Microsoft\Windows\CurrentVersion\Uninstall\BetterTogether";
    static readonly string Yerel = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
    static readonly string Hedef = Path.Combine(Yerel, "Programs", Ad);
    static readonly string Ayarlar = Path.Combine(Yerel, "ArdyIstemci");
    static readonly string[] Kisayollar = {
        Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Programs), Ad + ".lnk"),
        Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory), Ad + ".lnk") };
    static bool sessiz;

    static string T(string tr, string en)
    {
        return CultureInfo.CurrentUICulture.TwoLetterISOLanguageName == "tr" ? tr : en;
    }

    static bool Sor(string metin, MessageBoxButtons dugmeler, MessageBoxIcon simge)
    {
        if (sessiz) return simge == MessageBoxIcon.Question;
        DialogResult d = MessageBox.Show(metin, Ad, dugmeler, simge);
        return d == DialogResult.OK || d == DialogResult.Yes || d == DialogResult.Retry;
    }

    [STAThread]
    static int Main(string[] arg)
    {
        Application.EnableVisualStyles();
        sessiz = Array.IndexOf(arg, "/sessiz") >= 0;
        try
        {
#if KURULUM
            return Kur() ? 0 : 1;
#else
            return Kaldir(Array.IndexOf(arg, "/gecici") >= 0) ? 0 : 1;
#endif
        }
        catch (Exception h)
        {
            Sor(T("İşlem tamamlanamadı: ", "Could not finish: ") + h.Message, MessageBoxButtons.OK, MessageBoxIcon.Error);
            return 2;
        }
    }

    static bool Acik()
    {
        foreach (Process p in Process.GetProcessesByName("pythonw"))
        {
            try
            {
                if (p.MainModule.FileName.StartsWith(Hedef, StringComparison.OrdinalIgnoreCase)) return true;
            }
            catch (System.ComponentModel.Win32Exception) { }   // başka hesabın programı
            catch (InvalidOperationException) { }              // o anda kapandı
        }
        return false;
    }

    // Program açıkken hiçbir dosyaya dokunulmaz; yoksa açık program yarım kalır.
    static bool Tasi(string kaynak, string hedef)
    {
        while (true)
        {
            for (int i = 0; i < 10; i++)
            {
                if (!Acik())
                {
                    try { Directory.Move(kaynak, hedef); return true; }
                    catch (IOException) { }
                    catch (UnauthorizedAccessException) { }
                }
                Thread.Sleep(200);
            }
            if (!Sor(T("BetterTogether açık. Önce kapat, sonra Yeniden Dene'ye bas. Penceresi yoksa saatin yanındaki simgeye sağ tıklayıp Çık'ı seç.",
                       "BetterTogether is open. Close it, then press Retry. If it has no window, right-click its icon near the clock and choose Exit."), MessageBoxButtons.RetryCancel, MessageBoxIcon.Warning))
                return false;
        }
    }

    static void Sil(string klasor)
    {
        if (Directory.Exists(klasor)) Directory.Delete(klasor, true);
    }

#if KURULUM
    static bool Kur()
    {
        if (!Sor(T("BetterTogether bu Windows hesabına kurulacak. Yönetici izni gerekmez.\n\nKurulsun mu?",
                   "BetterTogether will be installed for this Windows account. No administrator rights are needed.\n\nInstall it?"),
                 MessageBoxButtons.OKCancel, MessageBoxIcon.Question)) return false;
        string yeni = Hedef + ".yeni", eski = Hedef + ".eski";
        Sil(yeni);
        if (Directory.Exists(eski) && !Directory.Exists(Hedef)) Directory.Move(eski, Hedef);  // yarım kalmış kurulum
        Sil(eski);
        // Önce yanına açılır; disk dolarsa kurulu sürüme dokunulmamış olur.
        string gecici = Hedef + ".zip.yeni";
        Directory.CreateDirectory(Path.GetDirectoryName(Hedef));
        using (Stream s = Assembly.GetExecutingAssembly().GetManifestResourceStream("paket.zip"))
        using (ZipArchive z = new ZipArchive(s, ZipArchiveMode.Read))
            z.ExtractToDirectory(gecici);
        Directory.Move(Path.Combine(gecici, Ad), yeni);
        Sil(gecici);
        using (Stream s = Assembly.GetExecutingAssembly().GetManifestResourceStream("kaldir.exe"))
        using (FileStream f = File.Create(Path.Combine(yeni, "Kaldir.exe")))
            s.CopyTo(f);
        bool vardi = Directory.Exists(Hedef);
        if (vardi && !Tasi(Hedef, eski)) { Sil(yeni); return false; }
        try { Directory.Move(yeni, Hedef); }
        catch { if (vardi) Directory.Move(eski, Hedef); throw; }
        try { Sil(eski); } catch (IOException) { } catch (UnauthorizedAccessException) { }

        string python = Path.Combine(Hedef, "python", "pythonw.exe");
        string komut = "-I -B \"" + Path.Combine(Hedef, "ardy_istemci.py") + "\"";
        dynamic kabuk = Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell"));
        foreach (string yol in Kisayollar)
        {
            dynamic k = kabuk.CreateShortcut(yol);
            k.TargetPath = python;
            k.Arguments = komut;
            k.WorkingDirectory = Hedef;
            k.IconLocation = Path.Combine(Hedef, "Kaldir.exe") + ",0";
            k.Save();
        }
        using (RegistryKey r = Registry.CurrentUser.CreateSubKey(KayitYolu))
        {
            r.SetValue("DisplayName", Ad);
            r.SetValue("DisplayVersion", Assembly.GetExecutingAssembly().GetName().Version.ToString(3));
            r.SetValue("DisplayIcon", Path.Combine(Hedef, "Kaldir.exe"));
            r.SetValue("InstallLocation", Hedef);
            r.SetValue("UninstallString", "\"" + Path.Combine(Hedef, "Kaldir.exe") + "\"");
            r.SetValue("NoModify", 1);
            r.SetValue("NoRepair", 1);
        }
        if (sessiz) return true;
        if (Sor(T("Kuruldu. Başlat menüsüne ve masaüstüne kısayol eklendi.\n\nŞimdi açılsın mı?",
                  "Installed. Shortcuts were added to the Start menu and desktop.\n\nOpen it now?"),
                MessageBoxButtons.YesNo, MessageBoxIcon.Question))
        {
            ProcessStartInfo b = new ProcessStartInfo(python, komut);
            b.UseShellExecute = false;
            b.WorkingDirectory = Hedef;
            Process.Start(b);
        }
        return true;
    }
#else
    static bool Kaldir(bool gecici)
    {
        if (!gecici)
        {
            // Çalışan bir program kendi klasörünü silemez; işi geçici klasördeki kopyası bitirir.
            string klasor = Path.Combine(Path.GetTempPath(), "bettertogether-" + Guid.NewGuid().ToString("N"));
            Directory.CreateDirectory(klasor);
            string kopya = Path.Combine(klasor, "Kaldir.exe");
            File.Copy(Assembly.GetExecutingAssembly().Location, kopya);
            ProcessStartInfo b = new ProcessStartInfo(kopya, sessiz ? "/gecici /sessiz" : "/gecici");
            b.UseShellExecute = false;
            b.WorkingDirectory = klasor;
            Process.Start(b);
            return true;
        }
        if (!Sor(T("BetterTogether kaldırılsın mı?", "Remove BetterTogether?"), MessageBoxButtons.OKCancel, MessageBoxIcon.Question)) return false;
        string silinecek = Hedef + ".eski";
        Sil(silinecek);
        if (Directory.Exists(Hedef) && !Tasi(Hedef, silinecek)) return false;
        Sil(silinecek);
        foreach (string yol in Kisayollar) File.Delete(yol);
        Registry.CurrentUser.DeleteSubKeyTree(KayitYolu, false);
        if (!sessiz && Directory.Exists(Ayarlar) && Sor(T("Kayıtlı adresin ve anahtarın da silinsin mi?\n\nSilersen yeniden kurduğunda paylaşım sahibinin bu bilgisayarı onaylaması gerekir.",
                  "Also delete your saved address and key?\n\nIf you do, the owner must approve this computer again after you reinstall."),
                MessageBoxButtons.YesNo, MessageBoxIcon.Warning))
            Sil(Ayarlar);
        Sor(T("BetterTogether kaldırıldı.", "BetterTogether was removed."), MessageBoxButtons.OK, MessageBoxIcon.Information);
        return true;
    }
#endif
}
