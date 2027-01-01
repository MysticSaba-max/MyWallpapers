"""Essaie claude_direct.py sur un faux dossier .claude : la vraie session n'est ni lue ni touchée."""
import json
import os
import pathlib
import sys
import tempfile
import time
from datetime import datetime, timezone

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import claude_direct  # noqa: E402


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    bons = []

    def verifie(nom, vu, voulu):
        bons.append(vu == voulu)
        print(f"  {'OK   ' if vu == voulu else 'ECHEC'} {nom}  {vu}" + ("" if vu == voulu else f" (attendu {voulu})"))

    with tempfile.TemporaryDirectory(prefix="oeil_direct_") as tmp:
        tmp, debut = pathlib.Path(tmp), int(time.time() * 1000) - 60000
        (tmp / "sessions").mkdir()
        (tmp / "projects" / "p").mkdir(parents=True)
        journal = tmp / "projects" / "p" / "s1.jsonl"

        def fiche(nom, status, depuis, pid=os.getpid()):
            (tmp / "sessions" / f"{nom}.json").write_text(json.dumps(
                {"pid": pid, "sessionId": nom, "status": status, "statusUpdatedAt": depuis, "cwd": "C:\\x\\movix"}), encoding="utf-8")

        def note(genre, ms, contenu, **message):
            heure = datetime.fromtimestamp(ms / 1000, timezone.utc).isoformat().replace("+00:00", "Z")
            with open(journal, "a", encoding="utf-8") as f:
                f.write(json.dumps({"type": genre, "timestamp": heure, "message": {"content": contenu, **message}},
                                   separators=(",", ":")) + "\n")

        claude_direct.minuit = lambda: debut / 1000 - 3600      # l'essai marche aussi juste après minuit
        direct = claude_direct.Direct(tmp, tmp / "total.json")
        verifie("aucune session : repos", direct.etat()["etat"], "repos")
        note("user", debut - 200000000, "un autre jour")
        note("assistant", debut - 199995000, [], id="msg_hier", stop_reason="end_turn", usage={"output_tokens": 1000})
        note("user", debut - 95000, "avant")
        note("assistant", debut - 90000, [], id="msg_vieux", stop_reason="end_turn", usage={"output_tokens": 5000})
        note("user", debut, "la demande")
        note("assistant", debut + 1000, [{"type": "text", "text": "secret"}], id="msg_a", usage={"output_tokens": 300})
        note("assistant", debut + 2000, [{"type": "tool_use", "id": "t1", "name": "mcp__x__Bash"}], id="msg_a", usage={"output_tokens": 300})
        fiche("s1", "busy", debut + 30000)
        etat = direct.etat()
        verifie("début : l'heure du message, pas celle de la fiche", etat["debut"], debut)
        verifie("jetons de cette demande, comptés une fois", etat["jetons"], 300)
        verifie("outil en cours", etat["outil"], "Bash")
        verifie("rien du texte ne sort", "secret" in json.dumps(etat), False)
        note("user", debut + 3000, [{"type": "tool_result", "tool_use_id": "t1"}])
        note("assistant", debut + 4000, [{"type": "tool_use", "id": "t2", "name": "AskUserQuestion"}], id="msg_b", usage={"output_tokens": 50})
        etat = direct.etat()
        verifie("question posée : il attend", (etat["etat"], etat["jetons"]), ("attend", 350))
        note("user", debut + 24000, [{"type": "tool_result", "tool_use_id": "t2"}])
        journal = tmp / "projects" / "p" / "s1" / "subagents" / "agent-1.jsonl"
        journal.parent.mkdir(parents=True)
        for ms in (debut - 80000, debut + 2500):        # une fois seul, une fois en même temps que l'autre
            note("user", ms, "aide-moi")
            note("assistant", ms + 1000, [], id=f"msg_{ms}", stop_reason="end_turn", usage={"output_tokens": 0})
        journal = tmp / "projects" / "p" / "s1.jsonl"
        direct.total.tout()
        verifie("grand total : chaque message compté une fois", direct.total.jetons, 6350)
        verifie("grand total : temps à la montre, sans l'attente de ta réponse", round(direct.total.temps(), 3), 15)
        verifie("aujourd'hui : sans les autres jours", (direct.total.jetons_jour, round(direct.total.temps(direct.total.minuit), 3)), (5350, 10))
        relance = claude_direct.Total(tmp / "projects", tmp / "total.json")
        relance.tout()
        verifie("relancé : mêmes totaux", (relance.jetons, round(relance.temps(), 3), relance.jetons_jour), (6350, 15, 5350))
        note("assistant", int(time.time() * 1000) + 1000, [], id="msg_c", usage={"output_tokens": 7})
        verifie("grand total : suit en direct", direct.complet()["total"]["jetons"], 6357)
        claude_direct.minuit = lambda: debut / 1000 + 86400
        etat = direct.complet()
        verifie("minuit passé : le jour repart de zéro", (etat["jour"]["jetons"], etat["jour"]["temps"], etat["total"]["jetons"]), (0, 0, 6357))
        fiche("s2", "busy", debut + 5000, pid=4)
        fiche("s1", "idle", debut + 66000)
        etat = direct.etat()
        verifie("fini, et une session morte ne compte pas", (etat["etat"], etat.get("duree")), ("fini", 66000))
        journal = tmp / "projects" / "p" / "s3.jsonl"
        for nom, reste in (("session supprimée en plein travail", False), ("journal seul supprimé", True)):
            note("user", debut + 50000, "autre demande")
            fiche("s3", "busy", debut + 50000)
            avant = direct.complet()["etat"]
            journal.unlink()
            if not reste:
                (tmp / "sessions" / "s3.json").unlink()
            verifie(f"{nom} : il continue", (avant, direct.complet()["etat"]), ("travaille", "fini"))
    return 0 if all(bons) else 1


if __name__ == "__main__":
    sys.exit(main())
