"""Avisa en Discord los WR, SAR y NR de Argentina cargados en WCA Live."""
import json
import os
import pathlib

from wca_ar import pedir

API = "https://live.worldcubeassociation.org/api"
ESTADO = pathlib.Path(__file__).with_name("records.json")
CONSULTA = """{
  recentRecords {
    id type tag attemptResult
    result {
      person { name country { iso2 continentName } }
      round { competitionEvent { event { id name } competition { id name } } }
    }
  }
}"""


def reloj(centesimas):
    minutos, resto = divmod(centesimas, 6000)
    if minutos:
        return f"{minutos}:{resto / 100:05.2f}"
    return f"{resto / 100:.2f}"


def formatear(valor, evento, tipo):
    if evento == "333fm":  # FMC se mide en movimientos; la media viene x100
        return f"{valor} movimientos" if tipo == "single" else f"{valor / 100:.2f} movimientos"
    if evento == "333mbf":  # MultiBLD: el número codifica puntos, tiempo y fallados
        dif = 99 - valor // 10_000_000
        segundos = valor // 100 % 100_000
        fallados = valor % 100
        resueltos = dif + fallados
        return f"{resueltos}/{resueltos + fallados} en {segundos // 60}:{segundos % 60:02d}"
    return reloj(valor)


def etiqueta(r):
    """Devuelve WR, SAR o NR si el récord interesa; si no, None."""
    pais = r["result"]["person"]["country"]
    if r["tag"] == "WR":
        return "WR"
    if r["tag"] == "CR" and pais["continentName"] == "South America":
        return "SAR"
    if r["tag"] == "NR" and pais["iso2"] == "AR":
        return "NR de Argentina"
    return None


def avisar(r, tag):
    rol = os.environ["DISCORD_RECORDS_ROLE_ID"]
    canal = os.environ["DISCORD_RECORDS_CHANNEL_ID"]
    persona = r["result"]["person"]
    ce = r["result"]["round"]["competitionEvent"]
    tipo = "single" if r["type"] == "single" else "media"
    texto = (
        f"<@&{rol}> Nuevo **{tag}** en **{ce['event']['name']}** ({tipo})\n"
        f"{persona['name']} ({persona['country']['iso2']}): "
        f"**{formatear(r['attemptResult'], ce['event']['id'], r['type'])}**\n"
        f"{ce['competition']['name']}\n"
        "-# Provisional: dato de WCA Live, falta la confirmación de la WCA"
    )
    cuerpo = {"content": texto, "allowed_mentions": {"roles": [rol]}}
    pedir(
        f"https://discord.com/api/v10/channels/{canal}/messages",
        json.dumps(cuerpo).encode(),
        token=os.environ["DISCORD_BOT_TOKEN"],
    )


def main():
    respuesta = json.loads(pedir(API, json.dumps({"query": CONSULTA}).encode()))
    if respuesta.get("errors"):
        raise RuntimeError(respuesta["errors"])

    primera_vez = not ESTADO.exists()
    vistos = set() if primera_vez else set(json.loads(ESTADO.read_text()))

    for r in respuesta["data"]["recentRecords"]:
        tag = etiqueta(r)
        clave = f"{r['id']}:{r['attemptResult']}"
        if not tag or clave in vistos:
            continue
        if not primera_vez:
            avisar(r, tag)
        vistos.add(clave)
        ESTADO.write_text(json.dumps(sorted(vistos)))

    ESTADO.write_text(json.dumps(sorted(vistos)))


if __name__ == "__main__":
    main()
