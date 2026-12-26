# Nous-Backup

Olymp und Talos schicken jede Nacht eine verschlüsselte Sicherung an Thoth.

- Verschlüsselt wird mit einem öffentlichen `age`-Schlüssel. Der private liegt auf keinem Server.
- Die Schlüssel von Olymp und Talos dürfen auf Thoth nur abliefern, nicht lesen oder löschen.
- Datenbanken werden WAL-sicher kopiert und geprüft.
- Thoth behält 7 Tages-, 4 Wochen- und 6 Monatsstände.
- Fehler und fehlende Sicherungen meldet Panoptes aufs Handy.

## Einrichten

1. Mac: `bash mac_setup.sh verteilen`
2. Olymp und Talos: `sudo bash install_sender.sh <node> <thoth-adresse> <ssh-port>`
3. Mac: `bash mac_setup.sh schluessel`
4. Thoth: `sudo bash install_receiver.sh <olymp-adresse> <talos-adresse>`
5. Olymp und Talos: `sudo systemctl start nous-backup`, Ausgabe mit `journalctl -u nous-backup` prüfen
6. Restore-Test, siehe unten
7. Zeitpläne einschalten: `nous-backup.timer`, auf Thoth `nous-backup-check.timer`

## Restore-Test (Mac, monatlich)

`python3 restore_test.py <datei.tar.gz.age> ~/nous-backup/key.txt`

## Was gesichert wird

`config.olymp.json` und `config.talos.json`. Neue Dienste hier eintragen.
