"""Verifica a saude dos invites de grupo do WhatsApp e reordena o rodizio.

Como o WhatsApp reseta o invite link quando o grupo bate 1024 membros,
a pagina de convite passa a responder sem o nome do grupo. Isso e usado
aqui como sinal de "grupo lotado ou link morto".

Sinal de vida:
  - HTTP 200
  - <meta property="og:title" content="NOME DO GRUPO"> com conteudo nao vazio

Sinal de problema:
  - HTTP != 200 (link revogado)
  - og:title vazio (grupo lotado, encerrado ou invite resetado)

Uso:
    python -I check_groups.py            # so diagnostico, nao escreve
    python -I check_groups.py --apply    # reordena links.json se precisar
"""

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
LINKS = os.path.join(ROOT, "links.json")

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
TIMEOUT = 20

OG_TITLE = re.compile(r'<meta\s+property="og:title"\s+content="([^"]*)"', re.I)


def check(link):
    """Retorna (saudavel, motivo, nome_grupo)."""
    if not link:
        return False, "sem link definido", ""

    req = urllib.request.Request(link, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            code = resp.getcode()
            body = resp.read(400000).decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        return False, "HTTP %d" % exc.code, ""
    except Exception as exc:  # timeout, dns, tls
        return False, "erro de rede (%s)" % type(exc).__name__, ""

    if code != 200:
        return False, "HTTP %d" % code, ""

    m = OG_TITLE.search(body)
    title = (m.group(1).strip() if m else "")

    if not title:
        return False, "og:title vazio (grupo lotado ou invite resetado)", ""

    return True, "ok", title


def load():
    with open(LINKS, encoding="utf-8") as fh:
        return json.load(fh)


def save(data):
    with open(LINKS, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
        fh.write("\n")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Saude dos grupos do WhatsApp.")
    parser.add_argument("--apply", action="store_true",
                        help="Reordena links.json moveendo grupos mortos para o fim.")
    args = parser.parse_args(argv)

    data = load()
    grupos = data.get("grupos", [])

    print("=== SAUDE DOS GRUPOS ===\n")
    results = []
    for g in grupos:
        link = g.get("link", "")
        if not link:
            print("[vazio ] %-32s %s" % (g.get("nome", g.get("id")), "sem link (slot de reserva)"))
            results.append((g, False, "vazio", ""))
            continue

        ok, reason, title = check(link)
        marca = "[ok   ]" if ok else "[FALHA]"
        print("%s %-32s %s" % (marca, g.get("nome", g.get("id")), reason))
        if title:
            print("         nome no WhatsApp: %s" % title)
        results.append((g, ok, reason, title))

    mortos = [r for r in results if r[3] == "" and r[2] != "vazio"]
    slots_vazios = [r for r in results if r[2] == "vazio"]
    ordenados = [r for r in results if r[3] != ""]

    print("\n=== RESUMO ===")
    print("grupos com link e funcionais: %d" % len(ordenados))
    print("grupos com link e com problema: %d" % len(mortos))
    print("slots de reserva vazios: %d" % len(slots_vazios))

    if not mortos:
        print("\nNenhuma troca necessaria. O primeiro grupo funcional esta em uso.")
        return 0

    print("\n=== TROCA NECESSARIA ===")
    print("grupo com problema: %s (%s)" % (mortos[0][0].get("nome"), mortos[0][2]))

    novo_ativo = None
    for g, ok, reason, title in ordenados:
        if g.get("status") == "ativo" and ok:
            novo_ativo = g
            break
    if novo_ativo is None and ordenados:
        novo_ativo = ordenados[0][0]

    if novo_ativo is None:
        print("Nenhum grupo funcional disponivel. Adicione um link em links.json.")
        return 1

    print("novo grupo em uso: %s (%s)" % (novo_ativo.get("nome"), novo_ativo.get("link")))

    if not args.apply:
        print("\n(reapenas diagnostico; rode com --apply para gravar)")
        return 0

    restantes = [g for g in grupos if g.get("link") and g is not novo_ativo]
    vazios = [g for g in grupos if not g.get("link")]

    for g in grupos:
        if g is novo_ativo:
            g["status"] = "ativo"
    for g in restantes:
        g["status"] = "reserva"
    for g in vazios:
        g["status"] = "vazio"

    nova_ordem = [novo_ativo] + restantes + vazios
    for i, g in enumerate(nova_ordem, 1):
        g["prioridade"] = i

    data["grupos"] = nova_ordem
    save(data)
    print("\nlinks.json atualizado. Novo grupo ativo: %s" % novo_ativo.get("id"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
