# Development notes

The client is plain Python 3.12 (standard library only, Windows only). Comments are in Turkish; all user texts are in Turkish and English in `metinler.py`.

- `ardy_istemci.py`: local server for N8RO, connection to the shared computer, window. `cizim.py`: rounded buttons, cards and fields. `tepsi.py`: icon near the clock and notifications.
- `guncelleme.py`: signed updates. `metinler.py`: texts. `kilavuz.py`: the instructions for Claude; `CLAUDE-GUIDE.md` is generated from it.
- `paketle_zip.py`: builds `dagitim/BetterTogether.zip` from the locally installed, signed Python 3.12 and these files.
- `yayinla.py`: builds the zip and the signed update package. It also refreshes the FAQ in `README.md` from `metinler.py`. It uploads nothing.
- `paketle_exe.py`, `kurulum.cs`: build the installer from that zip with the C# compiler included in Windows.
- `logo_ciz.py`: draws the logo.
- `python -m unittest test_guncelleme`: update tests (needs `openssl`).

## Releasing

1. Raise `SURUM` in `ardy_istemci.py`.
2. Run `python yayinla.py paket KEY_FILE "Türkçe not" "English note"`.
3. Create a GitHub release and attach `BetterTogether-Setup.exe`, `BetterTogether.zip`, `guncelleme.imzali` and `SHA256.txt` from `dagitim`.

The signing key is encrypted for the owner's Windows account and must never be committed. If you fork this project, create your own key with `python yayinla.py anahtar KEY_FILE` and change `DEPO` in `guncelleme.py`.
