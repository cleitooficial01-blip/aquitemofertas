"""Testa o rodizio automatico de grupos com cenarios realistas.

Cenarios:
  1. grupo ativo esta lotado (og:title vazio) -> proximo saudavel e promovido
  2. grupo ativo esta saudavel -> nada muda
  3. todos os grupos com link estao com problema -> nao promove ninguem

Os dois links usados sao reais do projeto:
  - KseJur38... : og:title VAZIO (grupo lotado / invite resetado)
  - FaZ2hr4... : og:title PREENCHIDO (grupo ativo "Aqui Tem Ofertas")

Uso: python -I test_rotate.py
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

SITE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(SITE, ".github", "scripts", "check_groups.py")

GRUPO_LOTADO = "https://chat.whatsapp.com/KseJur38LKSEjuAUy3QyTr"
GRUPO_SAUDAVEL = "https://chat.whatsapp.com/FaZ2hr4vI5DFSXtM0b8CR1"

BASE = {
    "grupos": [
        {"id": "g1", "nome": "Grupo Velho (lotado)", "link": GRUPO_LOTADO, "status": "ativo", "prioridade": 1},
        {"id": "g2", "nome": "Grupo Novo (saudavel)", "link": GRUPO_SAUDAVEL, "status": "reserva", "prioridade": 2},
        {"id": "g3", "name": "", "nome": "Reserva", "link": "", "status": "vazio", "prioridade": 3},
    ],
    "pixel_id": "1806305290725453",
    "grupo_origem": "grupo_aqui_tem_ofertas",
}


def run_case(nome, data, expect_ativo, expect_ordem):
    print("=" * 68)
    print("CASO:", nome)
    print("=" * 68)

    tmp = tempfile.mkdtemp(prefix="jarvas_rot_")
    try:
        os.makedirs(os.path.join(tmp, ".github", "scripts"), exist_ok=True)
        shutil.copy(SCRIPT, os.path.join(tmp, ".github", "scripts", "check_groups.py"))
        links_path = os.path.join(tmp, "links.json")
        with open(links_path, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False, indent=2)

        r = subprocess.run(
            [sys.executable, "-I", os.path.join(tmp, ".github", "scripts", "check_groups.py"), "--apply"],
            capture_output=True, text=True, encoding="utf-8", errors="replace"
        )
        print(r.stdout)
        if r.stderr.strip():
            print("STDERR:", r.stderr.strip()[:400])

        with open(links_path, encoding="utf-8") as fh:
            result = json.load(fh)

        ativos = [g["id"] for g in result["grupos"] if g.get("status") == "ativo"]
        ordem = [g["id"] for g in result["grupos"]]

        print("--- VERIFICACAO ---")
        print("ativo esperado: %s | obtido: %s" % (expect_ativo, ativos))
        print("ordem esperada: %s | obtida:   %s" % (expect_ordem, ordem))
        ok = (ativos == [expect_ativo]) and (ordem == expect_ordem)
        print("RESULTADO:", "OK" if ok else "FALHOU")
        return ok
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    resultados = []

    resultados.append(run_case(
        "grupo ativo lotado -> promove proximo",
        json.loads(json.dumps(BASE)),
        "g2",
        ["g2", "g1", "g3"],
    ))

    caso2 = json.loads(json.dumps(BASE))
    caso2["grupos"][0]["link"] = GRUPO_SAUDAVEL
    caso2["grupos"][1]["link"] = GRUPO_LOTADO
    resultados.append(run_case(
        "grupo ativo saudavel -> mantem",
        caso2,
        "g1",
        ["g1", "g2", "g3"],
    ))

    caso3 = json.loads(json.dumps(BASE))
    caso3["grupos"][1]["link"] = GRUPO_LOTADO
    resultados.append(run_case(
        "todos os grupos com problema -> nao promove",
        caso3,
        "g1",
        ["g1", "g2", "g3"],
    ))

    print("\n" + "=" * 68)
    todos_ok = all(resultados)
    print("RESUMO DOS CASOS:", "TODOS OK" if todos_ok else "HOUVE FALHA")
    return 0 if todos_ok else 1


if __name__ == "__main__":
    sys.exit(main())
