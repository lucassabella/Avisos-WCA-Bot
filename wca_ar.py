"""Avisa en Discord cuando aparece una competencia WCA nueva en Argentina."""
import json
import os
import pathlib
import urllib.request

# Las 25 competencias de Argentina anunciadas más recientemente (API oficial)
API = "https://www.worldcubeassociation.org/api/v0/competitions?country_iso2=AR&sort=-announced_at"
ESTADO = pathlib.Path(__file__).with_name("vistas.json")


def pedir(url, datos=None, token=None):
    # Discord pide que los bots se identifiquen con este formato de User-Agent
    headers = {"User-Agent": "DiscordBot (https://github.com, 1.0)", "Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bot {token}"
    req = urllib.request.Request(url, data=datos, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def avisar(c):
    rol = os.environ["DISCORD_ROLE_ID"]
    texto = (
        f"<@&{rol}> Nueva competencia WCA en Argentina: **{c['name']}**\n"
        f"{c['city']} · {c['start_date']}\n"
        f"https://www.worldcubeassociation.org/competitions/{c['id']}"
    )
    # allowed_mentions limita el ping a ese rol, diga lo que diga el texto
    cuerpo = {"content": texto, "allowed_mentions": {"roles": [rol]}}
    canal = os.environ["DISCORD_CHANNEL_ID"]
    pedir(
        f"https://discord.com/api/v10/channels/{canal}/messages",
        json.dumps(cuerpo).encode(),
        token=os.environ["DISCORD_BOT_TOKEN"],
    )


def main():
    # Solo las que ya tienen fecha de anuncio
    comps = [c for c in json.loads(pedir(API)) if c.get("announced_at")]
    primera_vez = not ESTADO.exists()
    vistas = set() if primera_vez else set(json.loads(ESTADO.read_text()))

    for c in sorted(comps, key=lambda c: c["announced_at"]):
        if c["id"] in vistas:
            continue
        # La primera corrida solo memoriza, para no mandar todo el historial
        if not primera_vez:
            avisar(c)
        vistas.add(c["id"])
        ESTADO.write_text(json.dumps(sorted(vistas)))

    ESTADO.write_text(json.dumps(sorted(vistas)))


if __name__ == "__main__":
    main()
