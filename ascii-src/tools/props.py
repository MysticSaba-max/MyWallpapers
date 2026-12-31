# Every setting shown in Wallpaper Engine, in English and French.
def C(*o): return [dict(v=a, en=b, fr=c) for a, b, c in o]
def build(s):
    """s: scene description. returns [(key, type, default, en, fr, extra)]"""
    P = []; tx, px = s.get('tx'), s.get('px'); black = not px
    def g(k, en, fr): P.append(('g_' + k, 'group', '', en, fr, {}))
    def b(k, d, en, fr, cond=None): P.append((k, 'bool', d, en, fr, {'cond': cond}))
    def n(k, d, lo, hi, en, fr, cond=None, step=1): P.append((k, 'slider', d, en, fr, {'min': lo, 'max': hi, 'step': step, 'cond': cond}))
    def c(k, d, en, fr, opts, cond=None): P.append((k, 'combo', d, en, fr, {'opts': opts, 'cond': cond}))
    def col(k, d, en, fr, cond=None): P.append((k, 'color', d, en, fr, {'cond': cond}))
    def t(k, d, en, fr, cond=None): P.append((k, 'textinput', d, en, fr, {'cond': cond}))
    # ------------------------------------------------ scene
    g('scene', 'Scene', 'Scène')
    if s.get('chapters'): c('moment', 'all', 'Moment', 'Moment', C(('all', 'Everything, like the original', 'Tout, comme l’original')) + [dict(v=x['id'], en=x['en'], fr=x['fr']) for x in s['chapters']])
    if s.get('caption'): t('caption', s['caption']['text'], 'Text under the tree', 'Texte sous le sapin')
    if s.get('vcr'): b('vcrclock', False, 'Video recorder shows the real time', 'Le magnétoscope donne la vraie heure')
    if s.get('far'): b('farlayer', False, 'Add the other banner layer behind (small jellyfish, stars)' if s['near'] else 'Add the big jellyfish', 'Ajouter l’autre couche de la bannière derrière (petites méduses, étoiles)' if s['near'] else 'Ajouter la grande méduse')
    if s.get('drift'): n('drift', 100, 0, 100, *s['drift'])
    if s.get('strokes'):
        b('wind', True, 'White wind lines', 'Traits de vent blancs'); n('windpower', 100, 10, 130, 'Wind line strength', 'Force des traits de vent', 'wind.value'); n('windwidth', 100, 30, 400, 'Wind line width', 'Épaisseur des traits de vent', 'wind.value'); n('windlength', 100, 30, 300, 'Wind line length', 'Longueur des traits de vent', 'wind.value'); col('windcolor', '1 1 1', 'Wind line colour', 'Couleur des traits de vent', 'wind.value')
    # ------------------------------------------------ letters
    g('letters', 'Letters', 'Lettres')
    if px: n('lettersize', s.get('size', 14), 8, 90, 'Letter size (4K pixels)', 'Taille des lettres (pixels en 4K)')
    if s.get('flowers'):
        n('flowersize', 100, 0, 220, 'Flower size (%) (0 = none)', 'Taille des fleurs (%) (0 = aucune)'); b('petalon', False, 'Change the colour of the flowers', 'Changer la couleur des fleurs'); col('petalcolor', '1 0.55 0.75', 'Petal colour', 'Couleur des pétales', 'petalon.value'); col('heartcolor', '1 0.85 0.3', 'Heart colour', 'Couleur du cœur', 'petalon.value')
    if px: n('contour', 50, 0, 100, 'Letters follow the shapes', 'Les lettres suivent les formes', "charpick.value == 'shape'"); n('cellfill', s.get('fill', 36), 0, 100, 'Colour behind the letters', 'Couleur derrière les lettres'); n('inkpower', 100, 0, 100, 'Letter contrast', 'Contraste des lettres')
    c('charset', 'ascii' if px else 'original', 'Characters', 'Caractères', ([] if px else C(('original', 'Original', 'Original'))) + C(('ascii', 'Full ASCII', 'ASCII complet'), ('binary', 'Binary 0 1', 'Binaire 0 1'), ('hex', 'Hexadecimal', 'Hexadécimal'), ('katakana', 'Katakana', 'Katakana'), ('matrix', 'Matrix', 'Matrix'), ('blocks', 'Shaded blocks', 'Blocs ombrés'), ('dots', 'Dots', 'Points'), ('braille', 'Braille', 'Braille'), ('math', 'Maths', 'Maths'), ('lines', 'Lines', 'Traits'), ('stars', 'Stars', 'Étoiles'), ('cards', 'Card suits', 'Cartes'), ('custom', 'My own characters', 'Mes caractères')))
    t('customchars', ' .:-=+*#%@', 'My characters, dark to bright', 'Mes caractères, du sombre au clair', "charset.value == 'custom'")
    if px: c('charpick', 'shape', 'How characters are chosen', 'Choix des caractères', C(('shape', 'By shape (sharpest)', 'Selon la forme (le plus net)'), ('light', 'By brightness', 'Selon la lumière'), ('random', 'At random', 'Au hasard')))
    else: c('charpick', 'light', 'How characters are chosen', 'Choix des caractères', C(('light', 'By brightness', 'Selon la lumière'), ('random', 'At random', 'Au hasard')), "charset.value != 'original'")
    c('font', 'consolas', 'Font', 'Police', C(('consolas', 'Consolas (original)', 'Consolas (original)'), ('cascadia', 'Cascadia Mono', 'Cascadia Mono'), ('courier', 'Courier New', 'Courier New'), ('lucida', 'Lucida Console', 'Lucida Console'), ('segoe', 'Segoe UI Mono', 'Segoe UI Mono'), ('comic', 'Comic Sans', 'Comic Sans'), ('impact', 'Impact', 'Impact'), ('custom', 'Another installed font', 'Une autre police installée')))
    t('fontname', 'JetBrains Mono', 'Font name', 'Nom de la police', "font.value == 'custom'")
    if not px: n('fontsize', s.get('scale', 100), 50, 200, 'Letter scale (%)', 'Échelle des lettres (%)')
    b('bold', False, 'Bold letters', 'Lettres grasses'); n('thickness', 0, 0, 100, 'Extra thickness', 'Épaisseur en plus'); n('lettergain', 100, 0, 250, 'Letter brightness (%)', 'Luminosité des lettres (%)')
    if px: n('cellgain', 100, 0, 200, 'Picture brightness (%)', 'Luminosité de l’image (%)')
    n('scramble', 0, 0, 100, 'Letters change at random', 'Lettres qui changent au hasard')
    # ------------------------------------------------ colours
    g('colours', 'Colours', 'Couleurs')
    c('palette', 'original', 'Palette', 'Palette', C(('original', 'Original', 'Original'), ('one', 'One colour', 'Une couleur'), ('two', 'Two colours', 'Deux couleurs'), ('matrix', 'Matrix green', 'Vert Matrix'), ('amber', 'Amber screen', 'Écran ambre'), ('mono', 'Black and white', 'Noir et blanc'), ('ice', 'Ice', 'Glace'), ('fire', 'Fire', 'Feu'), ('blood', 'Blood', 'Sang'), ('ocean', 'Ocean', 'Océan'), ('vapor', 'Vaporwave', 'Vaporwave'), ('gameboy', 'Game Boy', 'Game Boy'), ('sepia', 'Sepia', 'Sépia'), ('rainbow', 'Moving rainbow', 'Arc-en-ciel animé')))
    col('colora', '0.2 1 0.5', 'Colour 1', 'Couleur 1', "palette.value == 'one' || palette.value == 'two'"); col('colorb', '1 0.9 0.6', 'Colour 2', 'Couleur 2', "palette.value == 'two'")
    a = s['accent']; b('accenton', False, 'Change the ' + a[2], 'Changer ' + a[3]); col('accentcolor', a[4], 'New colour', 'Nouvelle couleur', 'accenton.value')
    b('neutralon', False, 'Tint the white and grey parts', 'Teinter le blanc et le gris'); col('neutralcolor', '1 0.8 0.5', 'Tint', 'Teinte', 'neutralon.value')
    n('hue', 0, -180, 180, 'Hue shift', 'Décalage de teinte'); n('saturation', 100, 0, 250, 'Saturation (%)', 'Saturation (%)'); n('brightness', 100, 10, 250, 'Brightness (%)', 'Luminosité (%)'); n('contrast', 100, 50, 200, 'Contrast (%)', 'Contraste (%)')
    b('bgon', False, 'Change the background', 'Changer le fond'); col('bgcolor', '0.02 0.02 0.05', 'Background colour', 'Couleur du fond', 'bgon.value')
    # ------------------------------------------------ glow
    g('glow', 'Glow and trails', 'Lueur et traînées')
    n('glow', s['glow_default'], 0, 400, 'Glow (%)', 'Lueur (%)'); n('glowsize', 100, 25, 400, 'Glow size (%)', 'Taille de la lueur (%)'); n('trail', s['trail'], 0, 97, 'Fading trail of the letters', 'Traînée des lettres')
    # ------------------------------------------------ motion
    g('motion', 'Motion', 'Mouvement')
    n('speed', 100, 5, 400, 'Speed (%)', 'Vitesse (%)'); c('loopmode', 'dissolve', 'Loop', 'Boucle', C(('dissolve', 'Letters dissolve into the start', 'Les lettres se fondent au début'), ('cut', 'Straight cut', 'Coupe nette'), ('pingpong', 'Forward then backward', 'Aller puis retour'), ('reverse', 'Backward', 'À l’envers')))
    n('loopfade', 0.6, 0.1, 3, 'Dissolve time (s)', 'Durée du fondu (s)', "loopmode.value == 'dissolve'", 0.1); b('smooth', False, 'Blend between steps (smoother colours)', 'Mélanger les étapes (couleurs plus douces)'); b('still', False, 'Freeze the scene', 'Figer la scène'); n('stillat', 25, 0, 100, 'Frozen moment (%)', 'Moment figé (%)', 'still.value')
    # ------------------------------------------------ mouse
    g('mouse', 'Mouse', 'Souris')
    c('mousefx', 'none', 'Effect around the mouse', 'Effet autour de la souris', C(('none', 'None', 'Aucun'), ('push', 'Pushes the letters', 'Pousse les lettres'), ('pull', 'Pulls the letters', 'Attire les lettres'), ('light', 'Lights the letters', 'Éclaire les lettres'), ('spot', 'Torch in the dark', 'Lampe dans le noir')))
    n('mousesize', 320, 60, 1500, 'Effect size', 'Taille de l’effet', "mousefx.value != 'none'"); n('mousepower', 60, 5, 100, 'Effect strength', 'Force de l’effet', "mousefx.value != 'none'"); b('ripple', False, 'Click makes a wave', 'Un clic fait une vague'); n('parallax', 0, 0, 100, 'The view follows the mouse', 'La vue suit la souris')
    # ------------------------------------------------ sound
    g('sound', 'Music', 'Musique')
    b('audio', False, 'React to the music', 'Réagir à la musique'); n('audiopower', 60, 5, 200, 'Strength', 'Force', 'audio.value'); b('audioglow', True, 'Glow follows the bass', 'La lueur suit les basses', 'audio.value'); b('audiobright', True, 'Light follows the bass', 'La lumière suit les basses', 'audio.value'); b('audiowave', False, 'Letters wave with the bass', 'Les lettres ondulent avec les basses', 'audio.value'); b('audioscramble', False, 'Letters change on the beat', 'Les lettres changent sur le rythme', 'audio.value')
    b('bars', False, 'ASCII sound bars', 'Barres de son en ASCII'); n('barcount', 48, 8, 120, 'Number of bars', 'Nombre de barres', 'bars.value'); n('barheight', 30, 5, 100, 'Bar height (%)', 'Hauteur des barres (%)', 'bars.value'); n('barwidth', 90, 10, 100, 'Width (%)', 'Largeur (%)', 'bars.value'); n('bary', 97, 5, 100, 'Vertical position (%)', 'Position verticale (%)', 'bars.value'); col('barcolor', '1 1 1', 'Bar colour', 'Couleur des barres', 'bars.value'); t('barchars', '|', 'Bar characters', 'Caractères des barres', 'bars.value')
    # ------------------------------------------------ weather
    g('weather', 'Weather made of letters', 'Météo en lettres')
    c('weather', 'none', 'Add', 'Ajouter', C(('none', 'Nothing', 'Rien'), ('snow', 'Snow', 'Neige'), ('rain', 'Rain', 'Pluie'), ('embers', 'Embers', 'Braises'), ('petals', 'Petals', 'Pétales'), ('leaves', 'Leaves', 'Feuilles'), ('fireflies', 'Fireflies', 'Lucioles'), ('stars', 'Twinkling stars', 'Étoiles qui brillent'), ('bubbles', 'Bubbles', 'Bulles'), ('matrix', 'Matrix rain', 'Pluie Matrix')))
    w = "weather.value != 'none'"; n('wamount', 25, 1, 100, 'Amount', 'Quantité', w); n('wspeed', 100, 5, 400, 'Speed (%)', 'Vitesse (%)', w); n('wwind', 0, -100, 100, 'Wind', 'Vent', w); b('wcoloron', False, 'Choose the colour', 'Choisir la couleur', w); col('wcolor', '1 1 1', 'Colour', 'Couleur', w + ' && wcoloron.value'); t('wchars', '', 'My characters (empty = automatic)', 'Mes caractères (vide = automatique)', w)
    # ------------------------------------------------ clock
    g('clock', 'Clock and text', 'Horloge et texte')
    b('clock', False, 'Clock made of letters', 'Horloge en lettres'); b('clock24', True, '24-hour clock', 'Format 24 heures', 'clock.value'); b('clocksec', False, 'Seconds', 'Secondes', 'clock.value'); b('clockdate', True, 'Date', 'Date', 'clock.value'); n('clocksize', 12, 5, 50, 'Clock size', 'Taille de l’horloge', 'clock.value'); n('clockx', 50, 0, 100, 'Horizontal position (%)', 'Position horizontale (%)', 'clock.value'); n('clocky', 18, 0, 100, 'Vertical position (%)', 'Position verticale (%)', 'clock.value'); col('clockcolor', '1 1 1', 'Clock colour', 'Couleur de l’horloge', 'clock.value'); t('clockchars', '#', 'Characters used to draw it (empty = blocks)', 'Caractères du dessin (vide = blocs)', 'clock.value')
    t('message', '', 'My text (empty = none)', 'Mon texte (vide = aucun)'); m = "message.value != ''"; n('messagesize', 1, 1, 50, 'Text size (1 = one letter per character)', 'Taille du texte (1 = une lettre par case)', m); n('messagex', 50, 0, 100, 'Horizontal position (%)', 'Position horizontale (%)', m); n('messagey', 88, 0, 100, 'Vertical position (%)', 'Position verticale (%)', m); col('messagecolor', '1 1 1', 'Text colour', 'Couleur du texte', m)
    # ------------------------------------------------ screen
    g('screen', 'Screen', 'Écran')
    c('fit', s.get('fit', 'cover'), 'Fit', 'Cadrage', C(('cover', 'Fill the screen', 'Remplir l’écran'), ('contain', 'Show everything', 'Tout montrer'), ('stretch', 'Stretch', 'Étirer')))
    c('edge', 'none', 'Around the scene', 'Autour de la scène', C(('none', 'Empty', 'Vide'), ('repeat', 'Repeat the scene', 'Répéter la scène')))
    n('zoom', 100, 30, 400, 'Zoom (%)', 'Zoom (%)'); n('panx', 0, -100, 100, 'Move left / right', 'Déplacer gauche / droite'); n('pany', 0, -100, 100, 'Move up / down', 'Déplacer haut / bas'); b('fliph', False, 'Mirror', 'Miroir'); b('flipv', False, 'Upside down', 'Tête en bas')
    n('vignette', 0, 0, 100, 'Dark corners', 'Coins sombres'); n('scanlines', 0, 0, 100, 'Old screen lines', 'Lignes de vieil écran'); n('scansize', 8, 3, 40, 'Line spacing', 'Espace entre les lignes', 'scanlines.value > 0'); n('curve', 0, 0, 100, 'Curved screen', 'Écran bombé'); n('split', 0, 0, 100, 'Colour split', 'Décalage des couleurs'); n('grain', 0, 0, 100, 'Grain', 'Grain')
    c('quality', 'native', 'Sharpness', 'Netteté', C(('native', 'Full (sharp up to 4K and more)', 'Maximale (nette en 4K et plus)'), ('high', '75% (lighter)', '75 % (plus léger)'), ('low', '50% (very light)', '50 % (très léger)')))
    return P
def defaults(P):
    d = {k: v for k, ty, v, *_ in P if ty != 'group'}
    for k, v in dict(moment='all', farlayer=False, vcrclock=False, drift=100, wind=False, windpower=100, windwidth=100, windlength=100, windcolor='1 1 1', fontsize=100, lettersize=14, cellfill=36, cellgain=100, contour=50, inkpower=100, flowersize=100, petalon=False, petalcolor='1 0.55 0.75', heartcolor='1 0.85 0.3').items(): d.setdefault(k, v)
    return d
def project(P, scene):
    pr, loc = {}, {'en-us': {}, 'fr-fr': {}}; order = 0
    pr['schemecolor'] = dict(order=0, text='ui_browse_properties_scheme_color', type='color', value=scene['scheme'])
    for k, ty, v, en, fr, x in P:
        order += 1; key = 'ui_a_' + k; loc['en-us'][key] = en; loc['fr-fr'][key] = fr; e = dict(index=order, order=100 + order, text=key, type=ty, value=v)
        if ty == 'slider': st = x['step']; e.update(min=x['min'], max=x['max'], step=st, fraction=st < 1); st < 1 and e.update(precision=2)
        if ty == 'combo':
            e['options'] = []
            for o in x['opts']: ok = f"{key}_{o['v']}"; loc['en-us'][ok] = o['en']; loc['fr-fr'][ok] = o['fr']; e['options'].append(dict(label=ok, value=o['v']))
        if x.get('cond'): e['condition'] = x['cond']
        pr[k] = e
    return dict(contentrating='Everyone', description=scene['desc'], file='index.html', general=dict(localization=loc, properties=pr, supportsaudioprocessing=True), preview='preview.gif', ratingsex='none', ratingviolence='none', tags=[scene['tag']], title=scene['title'], type='web', version=1)
