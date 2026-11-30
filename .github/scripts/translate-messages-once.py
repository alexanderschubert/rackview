from pathlib import Path
import hashlib, json, re
p = Path('frontend/src/App.vue')
raw = p.read_bytes()
digest = hashlib.sha1(('blob %d' % len(raw)).encode() + bytes(1) + raw).hexdigest()
assert digest == '889aa887bafabf09a9f90773aca4e331369cf236', 'App.vue changed; refusing to overwrite it'
s = raw.decode()
Q = chr(34)
NL = chr(10)
BS = chr(92)
i = s.index('</script>')
sc, rest = s[:i], s[i:]
de = {}
en = {}
keys = {}

def key_for(g, t):
    if g in keys:
        assert en[keys[g]] == t, g
        return keys[g]
    w = re.findall('[A-Za-z0-9]+', t)[:4]
    k = w[0].lower() + ''.join(x.capitalize() for x in w[1:])
    base = k
    n = 2
    while k in de:
        k = base + str(n)
        n += 1
    keys[g] = k
    de[k] = g
    en[k] = t
    return k

def call(g, t, args=None):
    return "mld('" + key_for(g, t) + "'" + (', { ' + args + ' }' if args else '') + ')'

def ql(text):
    return chr(39) + text + chr(39)

def bq(text):
    return chr(96) + text + chr(96)

def R(old, g, t, args=None, count=1, suffix=''):
    global sc
    assert sc.count(old) == count, '%d of %d: %s' % (sc.count(old), count, old[:70])
    sc = sc.replace(old, call(g, t, args) + suffix)

def RX(pattern, g, t, args=None):
    global sc
    sc, n = re.subn(pattern, lambda m: call(g, t, args), sc, flags=re.S)
    assert n == 1, '%d of 1: %s' % (n, pattern[:70])

for fn, a1, a2, g1, g2, t1, t2 in [('racks', 'Rack', 'Racks', 'Rack', 'Racks', 'rack', 'racks'), ('standorte', 'Standort', 'Standorte', 'Standort', 'Standorte', 'location', 'locations'),
        ('geraete', 'Gerät', 'Geräte', 'Gerät', 'Geräte', 'device', 'devices'), ('ports', 'Port', 'Ports', 'Port', 'Ports', 'port', 'ports'),
        ('verbindungen', 'Verbindung', 'Verbindungen', 'Verbindung', 'Verbindungen', 'connection', 'connections')]:
    head = 'wort(ergebnis.' + fn + ', '
    old = head + ql(a1) + ', ' + ql(a2) + ')'
    assert sc.count(old) == 1, old
    sc = sc.replace(old, head + call(g1, t1) + ', ' + call(g2, t2) + ')')

for g, t, args, count in [
  ('Rack erfolgreich aktualisiert.', 'Rack updated successfully.', None, 1), ('Rack erfolgreich angelegt.', 'Rack created successfully.', None, 1),
  ('Rack erfolgreich gelöscht.', 'Rack deleted successfully.', None, 1), ('Standort erfolgreich aktualisiert.', 'Location updated successfully.', None, 1),
  ('Standort erfolgreich angelegt.', 'Location created successfully.', None, 1), ('Standort erfolgreich gelöscht.', 'Location deleted successfully.', None, 1),
  ('Gerät erfolgreich aktualisiert.', 'Device updated successfully.', None, 1), ('Gerät erfolgreich angelegt.', 'Device created successfully.', None, 1),
  ('Gerät erfolgreich gelöscht.', 'Device deleted successfully.', None, 1), ('Verbindung gespeichert.', 'Connection saved.', None, 1),
  ('Verbindung gelöscht.', 'Connection deleted.', None, 1), ('Port gespeichert.', 'Port saved.', None, 1), ('Port gelöscht.', 'Port deleted.', None, 1),
  ('Foto gespeichert.', 'Photo saved.', None, 2), ('Foto entfernt.', 'Photo removed.', None, 1),
  ('Verbindung wirklich löschen?', 'Really delete this connection?', None, 1), ('Hinterlegtes Foto entfernen?', 'Remove the stored photo?', None, 1),
  ('Dieses Gerät gibt es nicht (mehr) in deinem Bereich.', 'This device does not exist (or no longer exists) in your workspace.', None, 1),
  ('Lege zuerst ein Rack oder einen Standort an – ein Gerät braucht beides nicht, aber eines davon.', 'Create a rack or a location first – a device does not need both, but it needs one of them.', None, 1),
  ('Trage zuerst die Anzahl der Netzwerkports ein – die PoE-Ports sind ein Teil davon.', 'Enter the number of network ports first – the PoE ports are a subset of them.', None, 1),
  ('Die Start-Unit muss mindestens 1 sein.', 'The start unit must be at least 1.', None, 1),
  ('Die Gerätehöhe muss mindestens 1 HE sein.', 'The device height must be at least 1 U.', None, 1),
  ('volle Tiefe', 'full depth', None, 1), ('nur vorne', 'front only', None, 1), ('nur hinten', 'rear only', None, 1),
  ('Quellport und Zielport dürfen nicht identisch sein.', 'Source port and target port must not be identical.', None, 1),
  ('Mindestens einer der ausgewählten Ports ist bereits belegt.', 'At least one of the selected ports is already in use.', None, 1)]:
    R(ql(g), g, t, args, count)

R(bq('Für ein Gerät mit ${height} HE ist keine passende freie Position verfügbar.'), 'Für ein Gerät mit {height} HE ist keine passende freie Position verfügbar.', 'No suitable free position is available for a device of {height} U.', 'height')
R(bq('Für ein Gerät mit ${height} HE ist keine zusammenhängende freie Position verfügbar.'), 'Für ein Gerät mit {height} HE ist keine zusammenhängende freie Position verfügbar.', 'No contiguous free position is available for a device of {height} U.', 'height')
R(bq('Nächste freie Position: U${nextUnit} für ${height} HE.'), 'Nächste freie Position: U{unit} für {height} HE.', 'Next free position: U{unit} for {height} U.', 'unit: nextUnit, height')
R(bq('Es kann nicht mehr PoE-Ports (${poe}) als Netzwerkports (${netz}) geben.'), 'Es kann nicht mehr PoE-Ports ({poe}) als Netzwerkports ({netz}) geben.', 'There cannot be more PoE ports ({poe}) than network ports ({netz}).', 'poe, netz')
R(bq('Das Gerät passt nicht ins Rack. Maximal ${rackHeight} HE verfügbar.'), 'Das Gerät passt nicht ins Rack. Maximal {rackHeight} HE verfügbar.', 'The device does not fit in the rack. A maximum of {rackHeight} U is available.', 'rackHeight')
R(bq('Belegt durch „${konflikt.name}' + Q + ' (${wo}).'), 'Belegt durch „{name}' + Q + ' ({wo}).', 'Occupied by “{name}” ({wo}).', 'name: konflikt.name, wo')
R(bq('HTTP-Fehler ${antwort.status}'), 'HTTP-Fehler {status}', 'HTTP error {status}', 'status: antwort.status')
R(bq('Gerät nach „${ziel ? ziel.name : ' + ql('anderswohin') + '}' + Q + ' verschoben.'), 'Gerät nach „{ziel}' + Q + ' verschoben.', 'Device moved to “{ziel}”.', 'ziel: ziel ? ziel.name : ' + call('anderswohin', 'elsewhere'))
R(bq('Gerät angelegt, aber das Foto wurde nicht gespeichert: ${bildFehler}'), 'Gerät angelegt, aber das Foto wurde nicht gespeichert: {fehler}', 'Device created, but the photo was not saved: {fehler}', 'fehler: bildFehler')
R(bq('Import abgeschlossen: ${teile.join(' + ql(', ') + ')}.'), 'Import abgeschlossen: {liste}.', 'Import complete: {liste}.', 'liste: teile.join(' + ql(', ') + ')')
R(bq('Rack ' + Q + '${rack.name}' + Q + ' wirklich löschen? Alle Geräte darin werden ebenfalls entfernt.'), 'Rack ' + Q + '{name}' + Q + ' wirklich löschen? Alle Geräte darin werden ebenfalls entfernt.', 'Really delete rack “{name}”? All devices in it will be removed as well.', 'name: rack.name')
R(bq('Gerät ' + Q + '${device.name}' + Q + ' wirklich löschen? Seine Ports und Verbindungen werden ebenfalls entfernt.'), 'Gerät ' + Q + '{name}' + Q + ' wirklich löschen? Seine Ports und Verbindungen werden ebenfalls entfernt.', 'Really delete device “{name}”? Its ports and connections will be removed as well.', 'name: device.name')
R(bq('Port ' + Q + '${port.name}' + Q + ' wirklich löschen?'), 'Port ' + Q + '{name}' + Q + ' wirklich löschen?', 'Really delete port “{name}”?', 'name: port.name')
R(bq('Standort ' + Q + '${ort.name}' + Q + ' wirklich löschen?${warnung}'), 'Standort ' + Q + '{name}' + Q + ' wirklich löschen?', 'Really delete location “{name}”?', 'name: ort.name', 1, ' + warnung')
RX(chr(96) + re.escape(BS + 'n' + BS + 'n') + 'Die .*?samt Ports und Verbindungen[.]' + chr(96), NL + NL + 'Die {anzahl} {geraete} dort werden mitgelöscht – samt Ports und Verbindungen.', NL + NL + 'The {anzahl} {geraete} there will be deleted as well – along with their ports and connections.', 'anzahl, geraete: anzahl === 1 ? ' + call('Gerät', 'device') + ' : ' + call('Geräte', 'devices'))
RX(chr(96) + '[$][{]error[.]message[}]' + re.escape(BS + 'n' + BS + 'n') + 'Dort ausstecken und hier anschließen[?]' + chr(96), '{meldung}' + NL + NL + 'Dort ausstecken und hier anschließen?', '{meldung}' + NL + NL + 'Unplug it there and connect it here?', 'meldung: error.message')

anchor = "const dlg = (schluessel, werte) => uebersetzen('dialoge.' + schluessel, werte)" + NL
assert sc.count(anchor) == 1, 'dlg helper missing'
sc = sc.replace(anchor, anchor + "const mld = (schluessel, werte) => uebersetzen('meldungen.' + schluessel, werte)" + NL)

new = sc + rest
assert new.endswith(rest) and s.endswith(rest), 'Template changed'
used = set(re.findall("mld[(]'([A-Za-z0-9]+)'", new))
assert used == set(de), 'Key mismatch: %s' % sorted(used ^ set(de))
assert set(de) == set(en)
for k2 in de:
    assert set(re.findall('[{](\\w+)[}]', de[k2])) == set(re.findall('[{](\\w+)[}]', en[k2])), k2
for lang, data in (('en', en), ('de', de)):
    target = Path('frontend/src/i18n/locales/%s/meldungen.json' % lang)
    assert not target.exists(), '%s already exists; refusing to overwrite' % target
    target.write_text(json.dumps(data, ensure_ascii=False, indent=2) + NL)
p.write_text(new)
