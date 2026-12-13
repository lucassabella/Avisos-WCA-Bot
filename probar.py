"""Diagnóstico y mensajes de prueba. No modifica vistas.json ni records.json.

python3 probar.py diagnostico   revisa todo sin publicar nada
python3 probar.py prueba        además publica un mensaje de prueba en cada canal
"""
import json
import os
import sys
import traceback
import urllib.error

import wca_ar
import wca_records

pedir = wca_ar.pedir
VARIABLES = [
    "DISCORD_BOT_TOKEN",
    "DISCORD_CHANNEL_ID",
    "DISCORD_ROLE_ID",
    "DISCORD_RECORDS_CHANNEL_ID",
    "DISCORD_RECORDS_ROLE_ID",
]


def marcar_prueba(url, datos=None, token=None):
    """Antepone PRUEBA a todo lo que se publica en Discord."""
    if datos and "discord.com" in url:
        cuerpo = json.loads(datos)
        cuerpo["content"] = "🧪 PRUEBA (no es un aviso real)\n" + cuerpo["content"]
        datos = json.dumps(cuerpo).encode()
    return pedir(url, datos, token)


def secretos():
    faltan = [v for v in VARIABLES if not os.environ.get(v, "").strip()]
    assert not faltan, f"Faltan secretos: {', '.join(faltan)}"


def canal(variable):
    def revisar():
        url = f"https://discord.com/api/v10/channels/{os.environ[variable]}"
        print("  canal:", json.loads(pedir(url, token=os.environ["DISCORD_BOT_TOKEN"]))["name"])
    return revisar


def competencias(publicar):
    def revisar():
        todas = json.loads(pedir(wca_ar.API))
        comps = [c for c in todas if c.get("announced_at")]
        print(f"  recibidas: {len(todas)}, con fecha de anuncio: {len(comps)}")
        assert comps, "La API no devolvió competencias con fecha de anuncio"
        c = comps[0]
        print(f"  última anunciada: {c['name']} | {c['city']} | {c['start_date']}")
        if publicar:
            wca_ar.pedir = marcar_prueba
            wca_ar.avisar(c)
            print("  mensaje de prueba enviado")
    return revisar


def records(publicar):
    def revisar():
        cuerpo = json.dumps({"query": wca_records.CONSULTA}).encode()
        respuesta = json.loads(pedir(wca_records.API, cuerpo))
        assert not respuesta.get("errors"), respuesta.get("errors")
        todos = respuesta["data"]["recentRecords"]
        interesan = [r for r in todos if wca_records.etiqueta(r)]
        print(f"  récords recientes: {len(todos)}, que se avisarían: {len(interesan)}")
        if not todos:
            print("  no hay récords recientes para probar el mensaje")
            return
        r = (interesan or todos)[0]
        ce = r["result"]["round"]["competitionEvent"]
        marca = wca_records.formatear(r["attemptResult"], ce["event"]["id"], r["type"])
        print(f"  ejemplo: {r['tag']} {ce['event']['name']} {marca}")
        if publicar:
            wca_records.pedir = marcar_prueba
            wca_records.avisar(r, wca_records.etiqueta(r) or r["tag"])
            print("  mensaje de prueba enviado")
    return revisar


def main():
    publicar = sys.argv[1:] == ["prueba"]
    pasos = [
        ("Secretos cargados", secretos),
        ("Bot ve el canal de competencias", canal("DISCORD_CHANNEL_ID")),
        ("Bot ve el canal de récords", canal("DISCORD_RECORDS_CHANNEL_ID")),
        ("Competencias (API de la WCA)", competencias(publicar)),
        ("Récords (WCA Live)", records(publicar)),
    ]
    fallas = 0
    for nombre, paso in pasos:
        print(f"\n> {nombre}")
        try:
            paso()
            print("  OK")
        except urllib.error.HTTPError as e:
            fallas += 1
            print(f"  FALLÓ: HTTP {e.code} {e.read().decode(errors='replace')[:300]}")
        except Exception:
            fallas += 1
            print("  FALLÓ:")
            traceback.print_exc(file=sys.stdout)
    sys.exit(1 if fallas else 0)


if __name__ == "__main__":
    main()
