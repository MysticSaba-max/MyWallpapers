"""Dit au fond d'écran ce que fait Claude Code sur ce PC.

    pythonw claude_direct.py        (sans fenêtre ; une seule copie tourne à la fois)

Claude Code tient une fiche par session dans ~/.claude/sessions (occupé ou au repos) et un journal dans
~/.claude/projects. Une fois par seconde, ce programme regarde les fiches, compte les jetons de la demande en cours et
écrit claude-direct.js à côté de index.html, que le fond relit. Rien ne part sur Internet, et ce fichier ne contient que
l'état, l'heure de début, les jetons, le nom de l'outil et celui du dossier : jamais le texte des conversations.

Il tient aussi le grand total depuis le premier journal. Le tout premier compte relit tout (environ 20 s pour 19 Go) ;
ensuite claude-direct.json retient où il en est.

Pour l'arrêter : Gestionnaire des tâches, pythonw.exe. Pour qu'il ne démarre plus avec Windows : supprimer
« Oeil ASCII - Claude en direct » du dossier shell:startup.
"""
import ctypes
import json
import os
import pathlib
import re
import sys
import threading
import time
import traceback
from bisect import bisect_left, bisect_right
from ctypes import wintypes
from datetime import datetime

ICI = pathlib.Path(__file__).resolve().parent
RELECTURE = 32 << 20        # au premier regard, on ne relit que la fin du journal (il peut dépasser 100 Mo)
QUESTIONS = {"AskUserQuestion", "ExitPlanMode"}
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
kernel32.OpenProcess.restype = wintypes.HANDLE
kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
kernel32.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
kernel32.CloseHandle.argtypes = [wintypes.HANDLE]


def vivant(pid):
    """Une session tuée laisse sa fiche sur « occupé » : on vérifie que son programme tourne encore."""
    h = kernel32.OpenProcess(0x1000, False, pid)
    if not h:
        return False
    code = wintypes.DWORD()
    kernel32.GetExitCodeProcess(h, ctypes.byref(code))
    kernel32.CloseHandle(h)
    return code.value == 259


class Session:
    """Une demande en cours : son début, ses jetons et l'outil qui tourne.

    Le début vient du journal, car Claude Code change l'heure de sa fiche au milieu d'une demande.
    """

    def __init__(self, journal):
        self.journal, self.reste = journal, b""
        self.lu = max(0, journal.stat().st_size - RELECTURE)
        self.repos = self.actif = False
        self.nouvelle(0)

    def nouvelle(self, debut):
        self.debut, self.fin, self.jetons, self.outils = debut, not debut, {}, {}

    def lire(self):
        with open(self.journal, "rb") as f:
            f.seek(self.lu)
            bloc = f.read()
        self.lu += len(bloc)
        *lignes, self.reste = (self.reste + bloc).split(b"\n")
        for ligne in lignes:
            if b'"type":"assistant"' not in ligne and b'"type":"user"' not in ligne:
                continue
            try:
                d = json.loads(ligne)
                quand = int(datetime.fromisoformat(d["timestamp"]).timestamp() * 1000)
            except (ValueError, KeyError, TypeError):
                continue        # première ligne coupée, ou ligne sans heure
            message = d.get("message")
            if d.get("isSidechain") or d.get("isMeta") or not isinstance(message, dict):
                continue
            contenu = message.get("content")
            blocs = [b for b in contenu if isinstance(b, dict)] if isinstance(contenu, list) else [{"type": "text", "text": contenu}]
            if d.get("type") == "user":
                rendus = [b.get("tool_use_id") for b in blocs if b.get("type") == "tool_result"]
                for outil in rendus:
                    self.outils.pop(outil, None)
                if any(str(b.get("text")).startswith("[Request interrupted") for b in blocs):
                    self.fin = True
                elif not rendus and (self.fin or self.repos):
                    self.nouvelle(quand)
                    self.repos = False
            elif d.get("type") == "assistant":
                suite = message.get("stop_reason") != "end_turn"
                if self.fin and suite:
                    self.nouvelle(quand)        # il a repris tout seul, par exemple à la fin d'une tâche de fond
                self.jetons[message.get("id")] = (message.get("usage") or {}).get("output_tokens") or 0
                self.outils.update((b["id"], b["name"].split("__")[-1]) for b in blocs if b.get("type") == "tool_use")
                self.fin = not suite


def minuit():
    return datetime.now().replace(hour=0, minute=0, second=0, microsecond=0).timestamp()


class Total:
    """Tous les jetons écrits par Claude sur ce PC, et le temps qu'il y a passé.

    Le temps est celui d'une montre qui tourne dès qu'au moins un Claude travaille, sous-agents compris : deux Claude en
    même temps pendant une heure font une heure. Il est gardé en tranches [début, fin] qui ne se touchent pas.
    """

    MESSAGE = re.compile(rb'"id":"(msg_\w+)"')
    JETONS = re.compile(rb'"output_tokens":(\d+)')
    HEURE = re.compile(rb'"timestamp":"([^"]+)"')
    OUTIL = re.compile(rb'"tool_use_id":"(\w+)"')
    QUESTION = re.compile(rb'"id":"(\w+)","name":"(?:%s)"' % "|".join(sorted(QUESTIONS)).encode())
    TROU = 3600.0       # plus long que ça entre deux lignes : le PC dormait

    def __init__(self, projets, memoire):
        self.projets, self.memoire, self.pret = projets, memoire, False
        self.lus, self.vus, self.questions = {}, {}, set()
        try:
            d = json.loads(memoire.read_text(encoding="utf-8"))
            self.jusqua, self.jetons, self.debuts, self.fins = d["jusqua"], d["jetons"], d["debuts"], d["fins"]
            self.minuit, self.jetons_jour = d["minuit"], d["jetons_jour"]
        except (OSError, ValueError, KeyError):
            self.jusqua, self.jetons, self.debuts, self.fins = 0.0, 0, [], []
            self.minuit, self.jetons_jour = minuit(), 0
        self.prochain, self.dernier = 0.0, self.jusqua

    def temps(self, depuis=0.0):
        i = bisect_right(self.fins, depuis)
        return sum(self.fins[i:]) - sum(max(a, depuis) for a in self.debuts[i:])

    def nouveau_jour(self):
        if minuit() != self.minuit:
            self.minuit, self.jetons_jour = minuit(), 0

    def travail(self, a, b):
        i, j = bisect_left(self.fins, a), bisect_right(self.debuts, b)
        if i < j:
            a, b = min(a, self.debuts[i]), max(b, self.fins[j - 1])
        self.debuts[i:j], self.fins[i:j] = [a], [b]

    def tout(self):
        """Lit ce qui a bougé depuis la dernière fois, sous-agents compris."""
        debut = time.time()
        for dossier, _, noms in os.walk(self.projets):
            for e in os.scandir(dossier) if any(n.endswith(".jsonl") for n in noms) else ():
                if e.name.endswith(".jsonl") and e.stat().st_mtime > self.jusqua and e.stat().st_size > self.lus.get(e.path, (0,))[0]:
                    self.suivre(e.path)
        if not self.pret:
            # Une session reprise recopie d'anciens messages : à partir d'ici, leur heure suffit à les écarter.
            self.jusqua, self.vus, self.pret = debut, {}, True
        self.memoire.write_text(json.dumps({"jusqua": self.dernier, "jetons": self.jetons, "debuts": self.debuts, "fins": self.fins,
                                            "minuit": self.minuit, "jetons_jour": self.jetons_jour}), encoding="utf-8")
        self.prochain = time.time() + 300

    def suivre(self, chemin):
        self.nouveau_jour()
        lu, avant, fini = self.lus.get(chemin, (0, 0.0, True))
        try:
            f = open(chemin, "rb")
        except FileNotFoundError:
            return              # session supprimée entre-temps : ce qui est déjà compté reste compté
        with f:
            f.seek(lu)
            for ligne in f:
                if not ligne.endswith(b"\n"):
                    break
                lu += len(ligne)
                reponse = b'"type":"assistant"' in ligne
                quand = self.HEURE.search(ligne)
                if not quand or not reponse and b'"type":"user"' not in ligne:
                    continue        # note interne, écrite à n'importe quel moment
                try:
                    quand = datetime.fromisoformat(quand[1].decode()).timestamp()
                except ValueError:
                    continue
                outil = None if reponse else b'"tool_result"' in ligne and self.OUTIL.search(ligne)
                if quand > self.jusqua:
                    self.dernier = max(self.dernier, quand)
                    if reponse and (m := self.MESSAGE.search(ligne)) and (n := self.JETONS.search(ligne)):
                        cle, n = m[1], int(n[1])
                        plus = max(0, n - self.vus.get(cle, 0))
                        self.jetons += plus
                        self.jetons_jour += plus if quand >= self.minuit else 0
                        self.vus[cle] = max(n, self.vus.get(cle, 0))
                # Chaque morceau de réponse et chaque outil rendu : Claude travaillait depuis la ligne d'avant.
                if reponse and not fini or outil and outil[1] not in self.questions:
                    if avant < quand <= avant + self.TROU:
                        self.travail(avant, quand)
                if reponse:
                    self.questions.update(self.QUESTION.findall(ligne))
                    fini = b'"stop_reason":"end_turn"' in ligne
                else:
                    fini = False
                avant = max(avant, quand)       # une ligne peut être écrite en retard, avec son ancienne heure
        self.lus[chemin] = (lu, avant, fini)


class Direct:
    def __init__(self, claude, memoire):
        self.claude, self.sessions, self.fini = claude, {}, None
        self.total = Total(claude / "projects", memoire)

    def complet(self):
        """L'état, plus le grand total quand il est compté."""
        etat, total = self.etat(), self.total
        if total.pret:
            for s in self.sessions.values():
                if s.actif:
                    total.suivre(str(s.journal))
            if time.time() > total.prochain:
                total.tout()
            total.nouveau_jour()
            temps, jour = total.temps(), total.temps(total.minuit)
            if etat["etat"] == "travaille" and total.fins:      # la réponse en cours n'est pas encore dans le journal
                fin = max(total.fins[-1], etat["debut"] / 1000)
                temps += min(total.TROU, max(0.0, time.time() - fin))
                jour += min(total.TROU, max(0.0, time.time() - max(fin, total.minuit)))
            etat["total"] = {"jetons": total.jetons, "temps": int(temps) // 60 * 60,
                             "depuis": int(total.debuts[0] * 1000) if total.debuts else None}
            etat["jour"] = {"minuit": int(total.minuit * 1000), "jetons": total.jetons_jour, "temps": int(jour) // 60 * 60}
        return etat

    def etat(self):
        actives = []
        for f in (self.claude / "sessions").glob("*.json"):
            try:
                fiche = json.loads(f.read_text(encoding="utf-8"))
                pid, sid, status, depuis = fiche["pid"], fiche["sessionId"], fiche["status"], fiche["statusUpdatedAt"]
            except (OSError, ValueError, KeyError):
                continue        # fiche en cours d'écriture, ou d'une vieille version
            s = self.sessions.get(sid)
            if status == "idle" or not vivant(pid):
                if s and s.actif and status == "idle":
                    self.fini = {"etat": "fini", "debut": s.vu, "duree": max(0, depuis - s.vu), "a": time.time()}
                if s:
                    s.actif, s.repos = False, True
                continue
            if not s:
                journaux = list((self.claude / "projects").glob(f"*/{sid}.jsonl"))
                if not journaux:
                    continue        # pas encore de journal : on le cherchera au prochain tour
                s = self.sessions[sid] = Session(max(journaux, key=lambda p: p.stat().st_mtime))
            try:
                s.lire()
            except FileNotFoundError:
                del self.sessions[sid]      # journal supprimé : on le cherchera au prochain tour
                continue
            s.actif, s.vu = True, depuis if s.fin or s.repos else s.debut
            actives.append((s, status, os.path.basename(fiche.get("cwd") or "")))
        if actives:
            s, status, projet = max(actives, key=lambda a: a[0].vu)
            neuve = s.vu != s.debut         # la demande n'est pas encore dans le journal
            outil = "" if neuve else next(reversed(s.outils.values()), "")
            attend = status == "waiting" or outil in QUESTIONS
            return {"etat": "attend" if attend else "travaille", "debut": s.vu, "jetons": 0 if neuve else sum(s.jetons.values()),
                    "outil": "" if attend else outil, "projet": "" if projet.startswith("scratch-") else projet,
                    "autres": len(actives) - 1}
        if self.fini and time.time() - self.fini["a"] < 20:
            return {k: v for k, v in self.fini.items() if k != "a"}
        return {"etat": "repos"}


def ecrire(sortie, etat):
    """Remplace le fichier d'un coup, pour que le fond n'en lise jamais la moitié."""
    neuf = sortie.with_suffix(".tmp")
    neuf.write_text(f"claudeDirect({json.dumps({**etat, 'vu': int(time.time() * 1000)})});\n", encoding="utf-8")
    os.replace(neuf, sortie)


def main():
    kernel32.CreateMutexW(None, False, "oeil_ascii_brise.claude_direct")
    if ctypes.get_last_error() == 183:
        return 0        # une copie tourne déjà
    direct, sortie = Direct(pathlib.Path.home() / ".claude", ICI / "claude-direct.json"), ICI / "claude-direct.js"
    threading.Thread(target=direct.total.tout, daemon=True).start()
    avant, ecrit = None, 0.0
    while True:
        try:
            etat = direct.complet()
            # Au repos on n'écrit qu'une fois ; sinon au moins toutes les 4 s, pour que le fond sache qu'on est là.
            if etat != avant or (etat["etat"] != "repos" and time.time() - ecrit > 4):
                ecrire(sortie, etat)
                avant, ecrit = etat, time.time()
        except Exception:
            (ICI / "claude-direct.log").write_text(traceback.format_exc(), encoding="utf-8")
            time.sleep(4)
        time.sleep(1)


if __name__ == "__main__":
    sys.exit(main())
