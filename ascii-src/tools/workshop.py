# Steam Workshop: descriptions in English and French, and the sheet the user follows to publish.
import json, os, sys
FR = {
 'aurora': "Des aurores boréales au-dessus d'un lac gelé.", 'betrayal': 'Un ange tombe sous la lune.', 'betta-fish': 'Un poisson combattant déploie ses nageoires.',
 'christmas-eve': 'Un salon bien chaud, le soir de Noël.', 'christmas-tree': 'Un sapin de Noël sous la neige.', 'field': 'Un champ de marguerites au clair de lune.',
 'jellyfish': 'Une méduse dans le noir.', 'lakeside': 'Une balançoire au bord du lac, au fil des saisons.', 'malenia': 'Malenia et sa cape rouge dans le vent.',
 'samurai': 'Un samouraï sous un érable rouge.', 'seaside': 'Une chambre ouverte sur la mer, du jour à la nuit.', 'solitude': 'Un chat sous un lampadaire, dans la neige.',
 'sunset': 'Un pont et une ville au coucher du soleil.', 'waterfall': 'Une cascade au fil des saisons, de jour comme de nuit.',
 'banner-tall-near': 'La grande méduse, en format haut.', 'banner-tall-far': 'De petites méduses et des étoiles, en format haut.', 'banner-wide-near': 'La grande méduse, en format large.', 'banner-wide-far': 'De petites méduses et des étoiles, en format large.' }
VIS = {'public': 'Public', 'private': 'Privé', 'friends': 'Amis', 'unlisted': 'Non répertorié'}
def text(name, scene):
    return (f"{scene['desc']}\n\nEvery character is drawn live: no video inside, sharp at any resolution up to 4K and more.\nAbout 100 settings: letters, size, colours, glow, speed, music, weather, clock, mouse. In English and French.\n\n"
            f"FR : {FR[name]} Tout est tapé en direct, en ASCII.\nChaque lettre est dessinée en direct : aucune vidéo, net jusqu'en 4K et plus.\nEnviron 100 réglages : lettres, taille, couleurs, lueur, vitesse, musique, météo, horloge, souris. En français et en anglais.")
if __name__ == '__main__':
    from scenes import SCENES
    root, out = sys.argv[1:3]; L = []
    for n in SCENES:
        j = json.load(open(f'{root}/{n}/project.json', encoding='utf-8')); mb = sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(f'{root}/{n}') for f in fs) / 1e6; pv = os.path.getsize(f'{root}/{n}/preview.gif') / 1e3
        L.append(f"| {j['title']} | {', '.join(j['tags'])} | {mb:.0f} Mo | {pv:.0f} Ko | {VIS.get(j.get('visibility'), '?') if j.get('workshopid') else 'non envoyé'} | {'[page](https://steamcommunity.com/sharedfiles/filedetails/?id=' + j['workshopid'] + ')' if j.get('workshopid') else ''} |")
    s = open(out, encoding='utf-8').read(); a, b = '<!-- table -->', '<!-- fin -->'; i, k = s.index(a) + len(a), s.index(b); s = s[:i] + '\n| Titre | Genre | Taille | Aperçu | Visible | Steam |\n|---|---|---|---|---|---|\n' + '\n'.join(L) + '\n' + s[k:]; open(out, 'w', encoding='utf-8', newline='\n').write(s); print(len(L), 'fonds')
