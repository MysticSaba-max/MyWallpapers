const SCENES = {
  casse() {
    move(0.58, 0.45); run(2); shot('intact');
    clicks(3); run(0.15); shot('3 clics'); near('3 clics : première fissure', V.u_grow, 0.44, 0.01);
    clicks(1); run(0.1); shot('4 clics'); near('4 clics : fissures étendues', V.u_grow, 0.84, 0.01);
    click(); run(0.15); shot('5 clics'); run(0.15); shot('éclat');
    report(V.u_swap === 1 && V.u_flying === 1, '5 clics : le verre cède, les éclats volent', V.u_t.toFixed(2) + ' s');
    run(0.35); shot('+0.5 s'); run(0.8); shot('+1.3 s'); run(4); shot('monde ouvert');
    run(11.5); shot('refermé');
    near('refermé : plus de trou', V.u_swap, 0, 0); near('refermé : plus de fissure', V.u_grow, 0, 0);
    report(V.u_lid_open > 0.6, 'refermé : œil rouvert', V.u_lid_open.toFixed(2));
  },

  vie() {
    move(0.58, 0.45); run(2);
    for (let i = 0; i < 14; i++) { move(i % 2 ? 0.3 : 0.75, 0.5); run(0.09); }
    run(0.25); shot('secoué'); near('secoué : petite pupille', V.u_pupil_scale, 0.5, 0.05);
    run(6); report(V.u_pupil_scale > 0.8, 'calmé : pupille normale', V.u_pupil_scale.toFixed(2));

    run(3.2, (s, i) => { if (i % 4 === 0) bass(Math.floor(s * 2) % 2 ? 0.06 : 0.03); });
    shot('larmes'); report(V['u_tears[0]'][2] >= 0, 'grosses basses : larmes', V['u_tears[0]'][2].toFixed(2) + ' s');
    run(6); click(); run(0.10); for (let i = 0; i < 4; i++) bass(0.02); bass(0.06); run(0.02);
    const born = V['u_tears[0]'], at = [0, 4, 8, 12].find((i) => born[i + 2] >= 0);
    report(at >= 0 && born[at + 1] * 0.97 - born[at] * 0.20 > 0.35, 'larme pendant un clignement : part de la paupière', at >= 0 ? (born[at + 1] * 0.97 - born[at] * 0.20).toFixed(2) : 'aucune');
    for (let i = 0; i < 8; i++) bass(0);

    media.Thumbnail({ primaryColor: '#1c1410', secondaryColor: '#c8641e', tertiaryColor: '#80808a' });
    media.Properties({ title: 'Titre', artist: 'Artiste' });
    media.Playback({ state: 1 }); move(0.58, 0.45); run(4); shot('pochette orange');
    report(V.u_accent[0] > 0.9 && V.u_accent[2] < 0.1, 'musique : couleur de la pochette', V.u_accent.map((x) => x.toFixed(2)));
    media.Playback({ state: 0 }); run(4); near('pause : retour au bleu', V.u_accent[2], 1, 0.02);

    set({ sleepafter: 15 }); move(0.5, 0.5); run(19.4); shot('somnole');
    run(8); shot('dort'); near('endormi : paupières fermées', V.u_lid_open, 0, 0);
    move(0.55, 0.5); run(0.45); shot('réveil'); report(V.u_lid_open > 0.7, 'réveil : sursaut', V.u_lid_open.toFixed(2));
    set({ eyestyle: 'gothic_world' }); run(3, () => move(0.55, 0.5)); clicks(5); run(0.32); shot('monde cassé');
  },

  claude() {
    const orange = () => Math.hypot(V.u_accent[0] - 0.851, V.u_accent[1] - 0.467, V.u_accent[2] - 0.341);
    const line = document.getElementById('hudClaude'), label = () => line.textContent;
    set({ eyestyle: 'claude' }); move(0.55, 0.47); run(3); shot('étoile');
    near('style Claude choisi', V.u_style, 2, 0); report(/^[·✢✳✶✻✽].+….+jetons\)$/.test(label()), 'étiquette : il réfléchit', label());
    media.Thumbnail({ primaryColor: '#2060d0', secondaryColor: '#2060d0', tertiaryColor: '#2060d0' });
    media.Properties({ title: 'Titre', artist: 'Artiste' }); media.Playback({ state: 1 });
    const calm = V.u_think; run(4, (s, i) => { if (i % 4 === 0) bass(0.06); });
    shot('musique'); near('musique : reste orange', orange(), 0, 1e-3); report(V.u_think > calm + 0.3, "musique : l'étoile s'agite", `${calm.toFixed(2)} puis ${V.u_think.toFixed(2)}`);
    let tears = 0, nearest = 9;
    run(12, (s, i) => {
      if (i % 4 === 0) bass(s % 1.5 > 1.25 ? 0.06 : 0.02);
      const T = V['u_tears[0]'];
      for (let k = 0; k < 16; k += 4) if (T[k + 2] >= 0) { tears++; nearest = Math.min(nearest, Math.abs(T[k] * 0.97 + T[k + 1] * 0.20)); }
    });
    shot('larmes'); report(tears > 0 && nearest > 0.40, 'larmes : à côté du texte, jamais dessus', nearest.toFixed(2));
    media.Playback({ state: 0 }); clicks(4); run(0.15); shot('fissuré');
    report(label().includes('fissure 2 sur 3'), 'étiquette : verre fissuré', label());
    click(); run(0.6); shot('éclats'); run(4); shot('Clawd');
    report(V.u_swap === 1 && label().includes('Clawd'), 'verre cassé : Clawd est là', label());
    report([...line.parentElement.children].every((e) => (getComputedStyle(e).display !== 'none') === (e === line)), "une seule ligne de texte à l'écran", line.children.length + ' morceaux');
    set({ eyestyle: 'inconnu' }); run(0.2); near('style inconnu : œil classique', V.u_style, 0, 0);
  },

  mesures() {
    const film = (n) => Array.from({ length: n }, () => {
      move(0.6, 0.45); tick(1000 / 60);
      return [V.u_lid_open, V.u_glitch_pulse, V.u_grow, V.u_pupil_scale];
    });
    const blink = (a) => { const open = Math.max(...a.map((x) => x[0])); const i = a.findIndex((x) => x[0] < open - 0.01); return a.slice(i, i + 34); };
    set({ audioreactive: false }); film(300);
    const auto = blink(film(90)); film(120); click(); const one = blink(film(60));
    near('clic simple = clignement normal', Math.max(...auto.flatMap((x, i) => x.map((v, j) => Math.abs(v - one[i][j])))), 0, 1e-9);
    film(60); click(); film(9); click(); near('double-clic : aucune fissure', Math.max(...film(60).map((x) => x[2])), 0, 0);
    film(60); clicks(3); film(450); near('3 clics puis rien : guérit', V.u_grow, 0, 0);

    const rate = (hz, sec) => { draws = 0; for (let i = 0; i < hz * sec; i++) tick(1000 / hz); return draws / sec; };
    set({ maxfps: 120 }); near('écran 360 Hz, limite 120', rate(360, 4), 120, 1);
    appFps(60); near('écran 360 Hz, appli à 60', rate(360, 4), 60, 1); appFps(360);
    set({ sleepafter: 15 }); rate(60, 40); near('endormi : 30 images/s', rate(360, 4), 30, 1);
    set({ shatter: false }); move(0.5, 0.5); rate(60, 2); clicks(6); near('option coupée : rien ne casse', V.u_grow + V.u_swap, 0, 0);
  },
};
