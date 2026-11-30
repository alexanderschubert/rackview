from pathlib import Path
import hashlib, json, re
p = Path('frontend/src/App.vue')
raw = p.read_bytes()
digest = hashlib.sha1(('blob %d' % len(raw)).encode() + bytes(1) + raw).hexdigest()
assert digest == '65c5d8a033536d6e0f9e477d58924caab6eab4c5', 'App.vue changed; refusing to overwrite it'
s = raw.decode()
Q = chr(34)
NL = chr(10)
WS = '[' + ' ' + chr(9) + chr(10) + chr(13) + ']'
a = s.index('<div v-if=' + Q + 'showRackForm' + Q)
e = s.index(NL + '</template>' + NL, a)
head, reg, tail = s[:a], s[a:e], s[e:]
old_reg = reg
de = {}
en = {}
keys = {}

def key_for(g, t, k=None):
    if g in keys:
        assert en[keys[g]] == t, g
        return keys[g]
    if k is None:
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

def ws(words):
    return (WS + '+').join(re.escape(x) for x in words.split())

def tr(g, t):
    global reg
    g = g.replace('S_', Q)
    call = "dlg('" + key_for(g, t) + "')"
    words = g.split()
    core = ws(' '.join(words[:3])) + '.*?' + re.escape(words[-1]) if len(words) > 8 else ws(g)
    total = 0
    reg, n = re.subn('(?<=>)(' + WS + '*)' + core + '(' + WS + '*)(?=<)', lambda m: m.group(1) + '{{ ' + call + ' }}' + m.group(2), reg, flags=re.S)
    total += n
    for name in ('aria-label', 'placeholder', 'title', 'label'):
        reg, n = re.subn('(?<![A-Za-z0-9_:-])' + name + '=' + Q + re.escape(g) + Q, lambda m: ':' + m.group(0).split('=')[0] + '=' + Q + call + Q, reg)
        total += n
    lit = chr(39) + g + chr(39)
    total += reg.count(lit)
    reg = reg.replace(lit, call)
    assert total >= 1, 'no match: ' + g[:60]

def custom(old, k, g, t, args, wrap=False):
    global reg
    assert reg.count(old) == 1, '%d of 1: %s' % (reg.count(old), old[:60])
    call = "dlg('" + key_for(g, t, k) + "', { " + args + ' })'
    reg = reg.replace(old, '{{ ' + call + ' }}' if wrap else call)


for g, t in [
  ('INFRASTRUKTUR', 'INFRASTRUCTURE'), ('NETZWERK', 'NETWORK'),
  ('Standort', 'Location'), ('Standorte', 'Locations'), ('Höhe in HE', 'Height in U'), ('Beschreibung', 'Description'),
  ('Rack löschen …', 'Delete rack …'), ('Standort löschen …', 'Delete location …'), ('Gerät löschen …', 'Delete device …'),
  ('Abbrechen', 'Cancel'), ('Speichern', 'Save'), ('Schließen', 'Close'), ('Bearbeiten', 'Edit'), ('Löschen', 'Delete'),
  ('Rack bearbeiten', 'Edit rack'), ('Neues Rack', 'New rack'), ('Standort bearbeiten', 'Edit location'), ('Neuer Standort', 'New location'),
  ('Verbindung bearbeiten', 'Edit connection'), ('Neue Verbindung', 'New connection'), ('Port bearbeiten', 'Edit port'), ('Port hinzufügen', 'Add port'),
  ('Gerät bearbeiten', 'Edit device'), ('Neues Gerät', 'New device'), ('Gerät', 'Device'), ('Rack-Position', 'Rack position'),
  ('Verbinde zwei Geräte über ihre Ports.', 'Connect two devices through their ports.'),
  ('Quellgerät', 'Source device'), ('Zielgerät', 'Target device'), ('Quellport', 'Source port'), ('Zielport', 'Target port'),
  ('Bitte wählen', 'Please select'), ('Port wählen', 'Select port'), ('Notizen', 'Notes'),
  ('Aktiv', 'Active'), ('Geplant', 'Planned'), ('Defekt', 'Faulty'), ('Getrennt', 'Disconnected'), ('Wartung', 'Maintenance'), ('Außer Betrieb', 'Retired'),
  ('Allgemeine Informationen', 'General information'), ('Gerätename', 'Device name'), ('Gerätetyp', 'Device type'), ('Hersteller', 'Manufacturer'),
  ('Modell', 'Model'), ('Seriennummer', 'Serial number'), ('Gekauft am', 'Purchased on'), ('Garantie', 'Warranty'),
  ('Netzwerkverbindungen', 'Network connections'), ('+ Verbindung', '+ Connection'),
  ('Noch keine Verbindungen hinterlegt.', 'No connections recorded yet.'), ('Noch keine Ports hinterlegt.', 'No ports recorded yet.'),
  ('Portinformationen', 'Port information'), ('Technische Angaben zum Anschluss', 'Technical details of the connection'),
  ('Portname', 'Port name'), ('Porttyp', 'Port type'), ('Geschwindigkeit', 'Speed'), ('Kein PoE', 'No PoE'), ('VLAN / Netzwerk', 'VLAN / network'),
  ('Port speichern', 'Save port'), ('Start-Unit', 'Start unit'), ('Höhe', 'Height'), ('Steht an', 'Located at'), ('Netzwerk', 'Network'),
  ('IP-Adresse', 'IP address'), ('MAC-Adresse', 'MAC address'), ('Switch-Port', 'Switch port'), ('Uplink-Port', 'Uplink port'),
  ('Netzwerkports', 'Network ports'), ('Netzwerknotizen', 'Network notes'), ('Wo steht das Gerät?', 'Where is the device located?'),
  ('Außerhalb des Racks gibt es keine Höheneinheiten – Position und Einbauseite entfallen.', 'Outside a rack there are no rack units – position and mounting side do not apply.'),
  ('Das Gerät wird beim Speichern dorthin verschoben – mit seinen Ports und Verbindungen.', 'The device is moved there when you save – along with its ports and connections.'),
  ('Freie Position und Belegung richten sich nach diesem Rack.', 'Free positions and occupancy depend on this rack.'),
  ('Netzwerkdokumentation', 'Network documentation'), ('Anzahl Netzwerkports', 'Number of network ports'),
  ('Fehlende Ports werden beim Speichern als „Port 1S_, „Port 2S_ … angelegt. Vorhandene bleiben unverändert.', 'Missing ports are created as “Port 1”, “Port 2” … when you save. Existing ones stay unchanged.'),
  ('davon PoE-Ports', 'of which PoE ports'),
  ('Höchstens so viele, wie es Netzwerkports gibt. Gilt für die ersten Ports; einzelne Ports lassen sich danach im Port selbst abweichend einstellen.', 'At most as many as there are network ports. Applies to the first ports; individual ports can then be set differently in the port itself.'),
  ('PoE-Standard', 'PoE standard'),
  ('Gilt für die PoE-Ports. Ohne PoE-Ports wird kein Standard gespeichert.', 'Applies to the PoE ports. Without PoE ports, no standard is saved.'),
  ('Steckplätze', 'Outlets'),
  ('Wie viele Geräte angeschlossen werden können. Wer wo steckt, wird danach in den Gerätedetails eingetragen.', 'How many devices can be plugged in. Who is plugged in where is recorded afterwards in the device details.'),
  ('↻ Nächste freie Position', '↻ Next free position'), ('Sucht einen freien Bereich passend zur Gerätehöhe.', 'Finds a free range that fits the device height.'),
  ('Einbauseite', 'Mounting side'), ('Halbtiefe Geräte teilen sich eine HE: eines vorne, eines hinten.', 'Half-depth devices share one rack unit: one at the front, one at the rear.'),
  ('Kaufdatum', 'Purchase date'), ('Garantie bis', 'Warranty until'), ('leeren', 'clear'),
  ('Die Knöpfe rechnen ab dem Kaufdatum. Ein abweichendes Ende – etwa bei verlängerter Garantie – kannst du direkt eintragen.', 'The buttons count from the purchase date. You can enter a different end date directly – for example for an extended warranty.'),
  ('Position verfügbar', 'Position available'), ('Gerätefoto', 'Device photo'),
  ('Ein Foto des echten Geräts für die Gerätedetails. Im Rack erscheint weiterhin die gezeichnete Blende.', 'A photo of the real device for the device details. The rack view still shows the drawn faceplate.'),
  ('Kein Foto', 'No photo'), ('Auswahl entfernen', 'Remove selection'), ('Foto entfernen', 'Remove photo'), ('Foto auswählen', 'Choose photo'),
  ('Anderes Foto wählen', 'Choose a different photo'), ('Foto ersetzen', 'Replace photo'), ('Wird übertragen …', 'Uploading …'),
  ('Wird beim Speichern mit hochgeladen. JPEG, PNG, WebP oder AVIF, höchstens 4 MB.', 'Uploaded when you save. JPEG, PNG, WebP or AVIF, up to 4 MB.'),
  ('JPEG, PNG, WebP oder AVIF, höchstens 4 MB.', 'JPEG, PNG, WebP or AVIF, up to 4 MB.'),
  ('Trage zuerst das Kaufdatum ein', 'Enter the purchase date first'), ('Garantieangabe entfernen', 'Remove warranty date'),
  ('Fenster schließen', 'Close window'), ('z. B. Dachboden', 'e.g. attic'),
  ('z. B. rechts neben dem Kaminzug, PoE vom Switch im Keller', 'e.g. to the right of the chimney flue, PoE from the switch in the basement'),
  ('z. B. LAN 1', 'e.g. LAN 1'), ('z. B. 1G, 2.5G, 10G', 'e.g. 1G, 2.5G, 10G'), ('z. B. 4', 'e.g. 4'), ('z. B. 16', 'e.g. 16'), ('z. B. 8', 'e.g. 8'), ('z. B. VLAN 40 oder Management', 'e.g. VLAN 40 or Management'),
  ('Weitere Informationen zum Port', 'More information about the port'), ('z. B. 40 oder Management', 'e.g. 40 or Management'),
  ('z. B. USW-Aggregation Port 3', 'e.g. USW-Aggregation port 3'), ('z. B. UDM Pro SFP+ 1', 'e.g. UDM Pro SFP+ 1'),
  ('z. B. Port 1-2 LACP, Port 3 Management, Port 4 PoE', 'e.g. port 1-2 LACP, port 3 management, port 4 PoE')]:
    tr(g, t)

reg, n = re.subn('[{][{] ([^{}]+?) [}][}] HE(?![A-Za-z])', lambda m: '{{ dlg(' + chr(39) + key_for('{anzahl} HE', '{anzahl} U', 'einheiten') + chr(39) + ', { anzahl: ' + m.group(1) + ' }) }}', reg)
assert n == 2, 'HE count %d' % n
custom('+{{ jahre }} J', 'jahreKurz', '+{anzahl} J', '+{anzahl} y', 'anzahl: jahre', True)
custom('`${jahre} Jahre ab Kaufdatum`', 'jahreAbKaufdatum', '{anzahl} Jahre ab Kaufdatum', '{anzahl} years from purchase date', 'anzahl: jahre')
pos = 'U[{][{] deviceForm[.]start_unit [}][}]–U[{][{].*?[}][}]' + WS + '+von U[{][{] formRack[?][.]height_units [}][}]'
reg, n = re.subn(pos, lambda m: '{{ dlg(' + chr(39) + key_for('U{start}–U{ende} von U{gesamt}', 'U{start}–U{ende} of U{gesamt}', 'positionBereich') + chr(39) + ', { start: deviceForm.start_unit, ende: Number(deviceForm.start_unit) + Number(deviceForm.height_units) - 1, gesamt: formRack?.height_units }) }}', reg, flags=re.S)
assert n == 1, 'position preview %d' % n

if "from './i18n/index.js'" not in head:
    i = head.index("from 'vue'" + NL) + len("from 'vue'" + NL)
    head = head[:i] + "import { uebersetzen } from './i18n/index.js'" + NL + head[i:]
k = re.search('^const API_BASE', head, re.M).start()
head = head[:k] + "const dlg = (schluessel, werte) => uebersetzen('dialoge.' + schluessel, werte)" + NL + NL + head[k:]

new = head + reg + tail
assert new.endswith(tail) and s.endswith(tail), 'Tail changed'
handler = '(?:@[A-Za-z0-9_.:-]+|v-model[A-Za-z0-9_.]*)=' + Q + '[^' + Q + ']*' + Q
assert re.findall(handler, old_reg) == re.findall(handler, reg), 'Handlers or models changed'
used = set(re.findall("dlg[(]'([A-Za-z0-9]+)'", new))
assert used == set(de), 'Key mismatch: %s' % sorted(used ^ set(de))
assert set(de) == set(en)
for k2 in de:
    assert set(re.findall('[{](\\w+)[}]', de[k2])) == set(re.findall('[{](\\w+)[}]', en[k2])), k2
for lang, data in (('en', en), ('de', de)):
    target = Path('frontend/src/i18n/locales/%s/dialoge.json' % lang)
    assert not target.exists(), '%s already exists; refusing to overwrite' % target
    target.write_text(json.dumps(data, ensure_ascii=False, indent=2) + NL)
p.write_text(new)
