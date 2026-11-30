from pathlib import Path
import hashlib, json, re
p = Path('frontend/src/components/SettingsView.vue')
raw = p.read_bytes()
digest = hashlib.sha1(('blob %d' % len(raw)).encode() + bytes(1) + raw).hexdigest()
assert digest == '70c2ef403b0a7021b6f609466249a4715a512c1b', 'SettingsView.vue changed; refusing to overwrite it'
s = raw.decode()
i1 = s.index('<template>')
i2 = s.index('<style scoped>')
script, tpl, style = s[:i1], s[i1:i2], s[i2:]
old_tpl = tpl
Q = chr(34)
NL = chr(10)
de = {}
en = {}

def T(key, g, e, args=None):
    assert key not in de or (de[key] == g and en[key] == e), key
    de[key] = g
    en[key] = e
    if args is None:
        return "t('" + key + "')"
    return "t('" + key + "', { " + args + ' })'

def lit(text, old, new, count=1):
    assert text.count(old) == count, '%d of %d: %s' % (text.count(old), count, old[:70])
    return text.replace(old, new)

def sub(text, pattern, new, count=1):
    result, n = re.subn(pattern, lambda m: new, text, flags=re.S)
    assert n == count, '%d of %d: %s' % (n, count, pattern[:70])
    return result

def ws(words):
    return r'\s+'.join(re.escape(w) for w in words.split())

def static(key, g, e):
    global tpl
    words = g.split()
    core = ws(' '.join(words[:3])) + '.*?' + re.escape(words[-1]) if len(words) > 8 else ws(g)
    expr = T(key, g, e)
    tpl, n = re.subn(r'(?<=>)(\s*)' + core + r'(\s*)(?=<)', lambda m: m.group(1) + '{{ ' + expr + ' }}' + m.group(2), tpl, flags=re.S)
    assert n >= 1, 'no match: ' + g[:60]

def attr(name, g, key, e):
    global tpl
    tpl = lit(tpl, name + '=' + Q + g + Q, ':' + name + '=' + Q + T(key, g, e) + Q)

script = lit(script, "import { qrSvg } from '../lib/qr.js'" + NL, "import { qrSvg } from '../lib/qr.js'" + NL + "import { sprache, uebersetzen } from '../i18n/index.js'" + NL + NL + "const t = (schluessel, werte) => uebersetzen('einstellungen.' + schluessel, werte)" + NL)
ansichten = NL.join(['const ANSICHTEN = computed(() => [',
  "  { wert: 'auto', label: " + T('ansichtAuto', 'Automatisch', 'Automatic') + ', hinweis: ' + T('ansichtAutoHinweis', 'Folgt dem System', 'Follows the system') + ' },',
  "  { wert: 'light', label: " + T('ansichtHell', 'Hell', 'Light') + ", hinweis: '' },",
  "  { wert: 'dark', label: " + T('ansichtDunkel', 'Dunkel', 'Dark') + ", hinweis: '' },",
  '])']) + NL
script = sub(script, r'const ANSICHTEN = \[.*?\n\]\n', ansichten)
datum_neu = NL.join(['function datum(iso) {', "  if (!iso) return '–'", '',
  "  const format = new Intl.DateTimeFormat(sprache.value === 'de' ? 'de-DE' : 'en-US', { day: '2-digit', month: '2-digit', year: 'numeric' })", '',
  '  return format.format(new Date(iso))', '}']) + NL
script = sub(script, r'const datumFormat = .*?\nfunction datum\(iso\) \{.*?\n\}\n', datum_neu)
script = lit(script, "'gerade eben'", T('geradeEben', 'gerade eben', 'just now'))
script = lit(script, '`vor ${minuten} Min.`', T('vorMinuten', 'vor {anzahl} Min.', '{anzahl} min ago', 'anzahl: minuten'))
script = lit(script, '`vor ${stunden} Std.`', T('vorStunden', 'vor {anzahl} Std.', '{anzahl} h ago', 'anzahl: stunden'))
script = lit(script, '`am ${datum(iso)}`', T('amDatum', 'am {datum}', 'on {datum}', 'datum: datum(iso)'))
script = lit(script, "'Das Passwort muss mindestens 10 Zeichen lang sein.'", T('passwortZuKurz', 'Das Passwort muss mindestens 10 Zeichen lang sein.', 'The password must be at least 10 characters long.'))
script = lit(script, "'Die beiden Passwörter stimmen nicht überein.'", T('passwortUngleich', 'Die beiden Passwörter stimmen nicht überein.', 'The two passwords do not match.'))
script = lit(script, "'Profil gespeichert.'", T('profilGespeichert', 'Profil gespeichert.', 'Profile saved.'))
script = lit(script, "'Zu viele Versuche. Bitte warte eine Minute.'", T('zuVieleVersuche', 'Zu viele Versuche. Bitte warte eine Minute.', 'Too many attempts. Please wait a minute.'), 4)
script = lit(script, "'Neue Wiederherstellungscodes erzeugen? Die bisherigen werden damit ungültig.'", T('confirmNeueCodes', 'Neue Wiederherstellungscodes erzeugen? Die bisherigen werden damit ungültig.', 'Generate new recovery codes? The existing ones will stop working.'))
script = lit(script, "'Zwei-Faktor-Anmeldung abschalten? Danach genügt wieder das Passwort allein.'", T('confirmAbschalten', 'Zwei-Faktor-Anmeldung abschalten? Danach genügt wieder das Passwort allein.', 'Turn off two-factor authentication? Your password alone will be enough to sign in again.'))
script = lit(script, "'Zwei-Faktor-Anmeldung abgeschaltet.'", T('zfAbgeschaltet', 'Zwei-Faktor-Anmeldung abgeschaltet.', 'Two-factor authentication turned off.'))
script = lit(script, "'RackView – Wiederherstellungscodes'", T('codesDateiTitel', 'RackView – Wiederherstellungscodes', 'RackView – recovery codes'))
script = lit(script, '`Konto: ${props.user.email}`', T('codesDateiKonto', 'Konto: {email}', 'Account: {email}', 'email: props.user.email'))
script = lit(script, '`Erstellt: ${datum(new Date().toISOString())}`', T('codesDateiErstellt', 'Erstellt: {datum}', 'Created: {datum}', 'datum: datum(new Date().toISOString())'))
script = lit(script, "'Jeder Code gilt einmal. Sicher aufbewahren, z. B. im Passwortmanager.'", T('codesDateiHinweis', 'Jeder Code gilt einmal. Sicher aufbewahren, z. B. im Passwortmanager.', 'Each code works once. Keep them safe, e.g. in a password manager.'))
script = lit(script, "'Codes in die Zwischenablage kopiert.'", T('codesKopiert', 'Codes in die Zwischenablage kopiert.', 'Codes copied to the clipboard.'))
script = lit(script, "'Kopieren hat nicht geklappt – bitte als Datei speichern.'", T('kopierenFehlgeschlagen', 'Kopieren hat nicht geklappt – bitte als Datei speichern.', 'Copying did not work – please save as a file.'))
script = lit(script, "'Kopieren erlaubt der Browser nur über HTTPS – bitte als Datei speichern.'", T('kopierenHttps', 'Kopieren erlaubt der Browser nur über HTTPS – bitte als Datei speichern.', 'The browser only allows copying over HTTPS – please save as a file.'))
script = sub(script, r"confirm\('Dein Konto und alle.*?'\)", 'confirm(' + T('confirmEigenesKonto', 'Dein Konto und alle deine Racks, Geräte, Ports und Verbindungen endgültig löschen?' + NL + NL + 'Das lässt sich nicht rückgängig machen.', 'Permanently delete your account and all your racks, devices, ports and connections?' + NL + NL + 'This cannot be undone.') + ')')
script = sub(script, r'confirm\(`Konto „.*?`\)', 'confirm(' + T('confirmKontoLoeschen', 'Konto „{name}' + Q + ' ({email}) wirklich löschen?' + NL + NL + 'Alle Racks, Geräte und Verbindungen dieses Kontos werden mit gelöscht. Die Person wird sofort abgemeldet.', 'Really delete account “{name}” ({email})?' + NL + NL + 'All racks, devices and connections of this account will be deleted too. The person is signed out immediately.', 'name: konto.name, email: konto.email') + ')')
script = lit(script, '`Konto für ${daten.name} angelegt.`', T('kontoAngelegt', 'Konto für {name} angelegt.', 'Account created for {name}.', 'name: daten.name'))
script = lit(script, '`Konto gespeichert. ${daten.name} wurde auf allen Geräten abgemeldet.`', T('kontoGespeichertAbgemeldet', 'Konto gespeichert. {name} wurde auf allen Geräten abgemeldet.', 'Account saved. {name} was signed out on all devices.', 'name: daten.name'))
script = lit(script, '`Konto gespeichert. Die Zwei-Faktor-Anmeldung von ${daten.name} ist zurückgesetzt.`', T('kontoGespeichertZf', 'Konto gespeichert. Die Zwei-Faktor-Anmeldung von {name} ist zurückgesetzt.', 'Account saved. Two-factor authentication for {name} has been reset.', 'name: daten.name'))
script = lit(script, "'Konto gespeichert.'", T('kontoGespeichert', 'Konto gespeichert.', 'Account saved.'))
script = lit(script, '`Konto ${konto.name} gelöscht.`', T('kontoGeloescht', 'Konto {name} gelöscht.', 'Account {name} deleted.', 'name: konto.name'))

tpl = lit(tpl, '{{ konto.racks_count }} {{ konto.racks_count === 1 ? ' + "'Rack' : 'Racks' }}", "{{ t(konto.racks_count === 1 ? 'racksEins' : 'racksMehr', { anzahl: konto.racks_count }) }}")
T('racksEins', '{anzahl} Rack', '{anzahl} rack')
T('racksMehr', '{anzahl} Racks', '{anzahl} racks')
tpl = lit(tpl, '· angelegt am {{ datum(konto.created_at) }}', '· {{ ' + T('angelegtAm', 'angelegt am {datum}', 'created on {datum}', 'datum: datum(konto.created_at)') + ' }}')
tpl = lit(tpl, 'Zuletzt aktiv: {{ zuletztAktiv(konto.last_active_at) }}', '{{ ' + T('zuletztAktiv', 'Zuletzt aktiv: {wann}', 'Last active: {wann}', 'wann: zuletztAktiv(konto.last_active_at)') + ' }}')
tpl = lit(tpl, 'Aktiv seit {{ datum(zweiFaktor.seit) }} ·', '{{ ' + T('aktivSeit', 'Aktiv seit {datum}', 'Active since {datum}', 'datum: datum(zweiFaktor.seit)') + ' }} ·')
tpl = lit(tpl, '{{ zweiFaktor.uebrig }} von 8 Wiederherstellungscodes übrig', '{{ ' + T('codesUebrig', '{anzahl} von 8 Wiederherstellungscodes übrig', '{anzahl} of 8 recovery codes left', 'anzahl: zweiFaktor.uebrig') + ' }}')
tpl = lit(tpl, '`${editor.konto.name} bearbeiten`', T('kontoBearbeitenTitel', '{name} bearbeiten', 'Edit {name}', 'name: editor.konto.name'))
for g, key, e, count in [
  ('Passwort ändern', 'passwortAendern', 'Change password', 2),
  ('Passwort', 'passwort', 'Password', 2),
  ('Wird gespeichert …', 'wirdGespeichert', 'Saving …', 2),
  ('Speichern', 'speichern', 'Save', 2),
  ('Wird geändert …', 'wirdGeaendert', 'Changing …', 1),
  ('Wird geprüft …', 'wirdGeprueft', 'Checking …', 2),
  ('Aktivieren', 'aktivieren', 'Enable', 1),
  ('Neues Konto', 'neuesKonto', 'New account', 1),
  ('Neues Passwort', 'passwortNeu', 'New password', 1),
  ('Leer lassen = unverändert', 'leerLassen', 'Leave empty to keep unchanged', 1),
  ('Mindestens 10 Zeichen', 'mindestensZehn', 'At least 10 characters', 1),
  ('Konto anlegen', 'kontoAnlegen', 'Create account', 1),
  ('Wird gelöscht …', 'wirdGeloescht', 'Deleting …', 1),
  ('Konto endgültig löschen', 'kontoEndgueltig', 'Delete account permanently', 1),
  ('Bestätigen', 'bestaetigen', 'Confirm', 1)]:
    tpl = lit(tpl, "'" + g + "'", T(key, g, e), count)
attr('aria-label', 'Ansicht wählen', 'ansichtWaehlen', 'Choose view')
attr('aria-label', 'Code aus der App', 'codeAusApp', 'Code from the app')
attr('aria-label', 'Dein Passwort zur Bestätigung', 'passwortZurBestaetigung', 'Your password to confirm')
attr('placeholder', 'Dein Passwort zur Bestätigung', 'passwortZurBestaetigung', 'Your password to confirm')
attr('aria-label', 'Schließen', 'schliessen', 'Close')

for key, g, e in [
  ('kickerProfil', 'Profil', 'Profile'),
  ('meinProfil', 'Mein Profil', 'My profile'),
  ('profilHinweis', 'Dein Anzeigename und die E-Mail-Adresse, mit der du dich anmeldest.', 'Your display name and the email address you sign in with.'),
  ('name', 'Name', 'Name'),
  ('email', 'E-Mail-Adresse', 'Email address'),
  ('verwerfen', 'Verwerfen', 'Discard'),
  ('sicherheit', 'Sicherheit', 'Security'),
  ('passwortHinweis', 'Mindestens 10 Zeichen. Andere Geräte, auf denen du angemeldet bist, werden danach abgemeldet.', 'At least 10 characters. Other devices you are signed in on will be signed out afterwards.'),
  ('oidcHinweis', 'Dieses Konto meldet sich über den Anmeldedienst an und hat hier kein Passwort. Eines wird nur gebraucht, wenn der Dienst einmal nicht erreichbar ist – setzen lässt es sich dann auf der Konsole mit', 'This account signs in through the sign-in service and has no password here. One is only needed if the service is ever unreachable – it can then be set on the console with'),
  ('passwortAktuell', 'Aktuelles Passwort', 'Current password'),
  ('passwortNeuWiederholen', 'Neues Passwort wiederholen', 'Repeat new password'),
  ('passwortWiederholen', 'Passwort wiederholen', 'Repeat password'),
  ('darstellung', 'Darstellung', 'Appearance'),
  ('helleDunkle', 'Helle oder dunkle Ansicht', 'Light or dark view'),
  ('darstellungHinweis', 'Gilt für diesen Browser. „Automatisch“ folgt der Einstellung deines Geräts. Umschalten geht auch jederzeit über ☾ oben rechts.', 'Applies to this browser. “Automatic” follows your device setting. You can also switch at any time with ☾ at the top right.'),
  ('zweiFaktor', 'Zwei-Faktor-Anmeldung', 'Two-factor authentication'),
  ('aktiv', 'Aktiv', 'Active'),
  ('zweiFaktorHinweis', 'Zusätzlich zum Passwort fragt RackView bei der Anmeldung einen Code aus einer Authenticator-App ab – etwa Google Authenticator, Microsoft Authenticator, 1Password oder Aegis.', 'In addition to your password, RackView asks for a code from an authenticator app when you sign in – for example Google Authenticator, Microsoft Authenticator, 1Password or Aegis.'),
  ('wirdGeladen', 'Wird geladen …', 'Loading …'),
  ('deineCodes', 'Deine Wiederherstellungscodes', 'Your recovery codes'),
  ('codesHinweis', 'Mit einem dieser Codes kommst du in dein Konto, falls das Handy weg ist. Jeder gilt einmal. Sie werden nur jetzt angezeigt – speichere sie zum Beispiel in deinem Passwortmanager.', 'Use one of these codes to get into your account if your phone is lost. Each works once. They are only shown now – save them in your password manager, for example.'),
  ('kopieren', 'Kopieren', 'Copy'),
  ('alsDatei', 'Als Datei speichern', 'Save as file'),
  ('gesichert', 'Ich habe sie gesichert', 'I have saved them'),
  ('schritt1', 'In der Authenticator-App ein neues Konto hinzufügen.', 'Add a new account in the authenticator app.'),
  ('schritt2', 'Den QR-Code scannen – oder den Schlüssel von Hand eingeben:', 'Scan the QR code – or enter the key by hand:'),
  ('schritt3', 'Den 6-stelligen Code aus der App hier eintragen:', 'Enter the 6-digit code from the app here:'),
  ('abbrechen', 'Abbrechen', 'Cancel'),
  ('abschalten', 'Abschalten …', 'Turn off …'),
  ('neueCodes', 'Neue Wiederherstellungscodes', 'New recovery codes'),
  ('einrichten', 'Einrichten', 'Set up'),
  ('verwaltungAdmin', 'Verwaltung · Admin', 'Administration · Admin'),
  ('konten', 'Konten', 'Accounts'),
  ('kontenHinweis', 'Jedes Konto hat seinen eigenen, getrennten Bereich. Als Admin legst du Konten an, setzt Passwörter zurück und löschst Konten – deren Racks und Geräte siehst du nicht.', 'Each account has its own separate area. As an admin you create accounts, reset passwords and delete accounts – you do not see their racks and devices.'),
  ('kontoAnlegenPlus', '+ Konto anlegen', '+ Create account'),
  ('zfZuruecksetzen', 'Zwei-Faktor-Anmeldung zurücksetzen', 'Reset two-factor authentication'),
  ('zfZuruecksetzenHinweis', 'Falls das Handy weg ist: Anmeldung dann nur mit Passwort, 2FA lässt sich neu einrichten.', 'If the phone is lost: sign-in then needs only the password, and 2FA can be set up again.'),
  ('adminLabel', 'Admin', 'Admin'),
  ('adminHinweis', 'Darf Konten anlegen, zurücksetzen und löschen.', 'Can create, reset and delete accounts.'),
  ('neuesPasswortAbmelden', 'Ein neues Passwort meldet die Person auf allen Geräten ab.', 'A new password signs the person out on all devices.'),
  ('passwortWeitergeben', 'Gib das Passwort auf sicherem Weg weiter. Die Person kann es danach selbst unter „Passwort ändern' + Q + ' ersetzen.', 'Pass the password on securely. The person can then replace it themselves under “Change password”.'),
  ('kontoLoeschenEditor', 'Konto löschen …', 'Delete account …'),
  ('kontenLaden', 'Konten werden geladen …', 'Loading accounts …'),
  ('bearbeiten', 'Bearbeiten', 'Edit'),
  ('obenBearbeiten', 'Oben bearbeiten', 'Edit above'),
  ('gefahrenzone', 'Gefahrenzone', 'Danger zone'),
  ('kontoLoeschenTitel', 'Konto löschen', 'Delete account'),
  ('loeschenHinweis', 'Löscht dein Konto mit allen Racks, Geräten, Ports, Verbindungen und Fotos. Das lässt sich nicht rückgängig machen – sichere vorher bei Bedarf unter Export deine Daten.', 'Deletes your account along with all racks, devices, ports, connections and photos. This cannot be undone – back up your data under Export first if you need to.'),
  ('bestaetigenTitel', 'Passwort bestätigen', 'Confirm password'),
  ('bestaetigenHinweis', 'Für diese Änderung fragt RackView dein Passwort ab – danach drei Stunden lang nicht mehr.', 'RackView asks for your password for this change – then not again for three hours.'),
  ('deinPasswort', 'Dein Passwort', 'Your password'),
  ('du', 'Du', 'You')]:
    static(key, g, e)

new = script + tpl + style
assert new.endswith(s[i2:]), 'Styles changed'
handler = r'@[\w.-]+=' + Q + '[^' + Q + ']*' + Q
assert re.findall(handler, old_tpl) == re.findall(handler, tpl), 'Event handlers changed'
used = set(re.findall(r"(?<![\w.])t\('(\w+)'", new)) | {'racksEins', 'racksMehr'}
assert used <= set(de), 'Missing keys: %s' % sorted(used - set(de))
assert set(de) == set(en)
for key in de:
    assert set(re.findall(r'\{(\w+)\}', de[key])) == set(re.findall(r'\{(\w+)\}', en[key])), key
for lang, data in (('en', en), ('de', de)):
    target = Path('frontend/src/i18n/locales/%s/einstellungen.json' % lang)
    assert not target.exists(), '%s already exists; refusing to overwrite' % target
    target.write_text(json.dumps(data, ensure_ascii=False, indent=2) + NL)
p.write_text(new)
