"""
juntar_pecas.py - junta varios arquivos OBJ (cabeca, corpo, roupa...) em um so.

Uso:
    python juntar_pecas.py cabeca.obj mao.obj pe.obj camisa.obj -o vicki_completa
    python juntar_pecas.py pasta_com_objs/ -o vicki_completa
    python juntar_pecas.py cabeca.obj camisa.obj@0,0.05,0 -o teste   (desloca a peca em x,y,z)

Saida: pasta "vicki_completa/" com vicki_completa.obj, vicki_completa.mtl e textures/.
Cada peca vira um objeto separado ("o nome_da_peca"), entao da para esconder/mover
cada uma no Blender depois.

So usa a biblioteca padrao do Python (3.8+).
"""

import argparse
import re
import shutil
import sys
from pathlib import Path

# Comandos do .mtl que apontam para um arquivo de imagem
MAPAS_MTL = {
    "map_kd", "map_ka", "map_ks", "map_ns", "map_d", "map_bump", "bump",
    "disp", "decal", "refl", "norm", "map_pr", "map_pm", "map_ke",
}


def nome_seguro(texto):
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", texto).strip("_") or "peca"


def ler_peca(arg):
    """Separa 'arquivo.obj@x,y,z' em (Path, (x, y, z))."""
    deslocamento = (0.0, 0.0, 0.0)
    if "@" in arg:
        caminho, desl = arg.rsplit("@", 1)
        try:
            valores = tuple(float(v) for v in desl.split(","))
            if len(valores) != 3:
                raise ValueError
            deslocamento = valores
        except ValueError:
            sys.exit(f"Deslocamento invalido em '{arg}'. Use arquivo.obj@x,y,z")
    else:
        caminho = arg
    return Path(caminho), deslocamento


def coletar_objs(args_pecas):
    pecas = []
    for arg in args_pecas:
        caminho, desl = ler_peca(arg)
        if caminho.is_dir():
            pecas += [(p, desl) for p in sorted(caminho.glob("*.obj"))]
        elif caminho.is_file():
            pecas.append((caminho, desl))
        else:
            sys.exit(f"Nao achei: {caminho}")
    if not pecas:
        sys.exit("Nenhum .obj encontrado.")
    return pecas


def copiar_mtl(mtl_path, prefixo, pasta_saida, linhas_mtl):
    """Le um .mtl, renomeia materiais com prefixo e copia as texturas."""
    if not mtl_path.is_file():
        print(f"  aviso: .mtl nao encontrado: {mtl_path}")
        return
    pasta_tex = pasta_saida / "textures" / prefixo
    for linha in mtl_path.read_text(encoding="utf-8", errors="replace").splitlines():
        partes = linha.strip().split()
        if not partes:
            linhas_mtl.append(linha)
            continue
        cmd = partes[0].lower()
        if cmd == "newmtl" and len(partes) > 1:
            linhas_mtl.append(f"newmtl {prefixo}__{' '.join(partes[1:])}")
        elif cmd in MAPAS_MTL and len(partes) > 1:
            # o arquivo e o ultimo token; opcoes (-bm 1, -s ...) vem antes
            arquivo = partes[-1]
            origem = (mtl_path.parent / arquivo).resolve()
            if origem.is_file():
                pasta_tex.mkdir(parents=True, exist_ok=True)
                destino = pasta_tex / origem.name
                if not destino.exists():
                    shutil.copy2(origem, destino)
                novo = destino.relative_to(pasta_saida).as_posix()
                linhas_mtl.append(" ".join(partes[:-1] + [novo]))
            else:
                print(f"  aviso: textura nao encontrada: {origem}")
                linhas_mtl.append(linha)
        else:
            linhas_mtl.append(linha)
    linhas_mtl.append("")


def juntar(pecas, nome_saida):
    pasta_saida = Path(nome_saida)
    pasta_saida.mkdir(parents=True, exist_ok=True)
    nome_base = pasta_saida.name

    saida_obj = [f"# gerado por juntar_pecas.py ({len(pecas)} pecas)",
                 f"mtllib {nome_base}.mtl"]
    linhas_mtl = []
    base_v = base_vt = base_vn = 0
    usados = set()

    for caminho, (dx, dy, dz) in pecas:
        prefixo = nome_seguro(caminho.stem)
        while prefixo in usados:
            prefixo += "_b"
        usados.add(prefixo)

        n_v = n_vt = n_vn = 0
        mins = [float("inf")] * 3
        maxs = [float("-inf")] * 3
        saida_obj.append(f"o {prefixo}")

        def resolver(idx_txt, contagem, base):
            if not idx_txt:
                return ""
            i = int(idx_txt)
            # indice negativo = relativo ao fim da lista atual deste arquivo
            absoluto = contagem + i + 1 if i < 0 else i
            return str(absoluto + base)

        for linha in caminho.read_text(encoding="utf-8", errors="replace").splitlines():
            partes = linha.split()
            if not partes:
                continue
            cmd = partes[0]
            if cmd == "v":
                x, y, z = (float(p) for p in partes[1:4])
                x, y, z = x + dx, y + dy, z + dz
                for k, val in enumerate((x, y, z)):
                    mins[k] = min(mins[k], val)
                    maxs[k] = max(maxs[k], val)
                extra = " ".join(partes[4:])  # cor de vertice, se houver
                saida_obj.append(f"v {x:.6f} {y:.6f} {z:.6f} {extra}".rstrip())
                n_v += 1
            elif cmd == "vt":
                saida_obj.append(linha.strip())
                n_vt += 1
            elif cmd == "vn":
                saida_obj.append(linha.strip())
                n_vn += 1
            elif cmd in ("f", "l", "p"):
                novos = []
                for tok in partes[1:]:
                    campos = tok.split("/")
                    campos += [""] * (3 - len(campos))
                    v = resolver(campos[0], n_v, base_v)
                    vt = resolver(campos[1], n_vt, base_vt)
                    vn = resolver(campos[2], n_vn, base_vn)
                    if vn:
                        novos.append(f"{v}/{vt}/{vn}")
                    elif vt:
                        novos.append(f"{v}/{vt}")
                    else:
                        novos.append(v)
                saida_obj.append(f"{cmd} " + " ".join(novos))
            elif cmd == "usemtl" and len(partes) > 1:
                saida_obj.append(f"usemtl {prefixo}__{' '.join(partes[1:])}")
            elif cmd == "mtllib" and len(partes) > 1:
                copiar_mtl(caminho.parent / " ".join(partes[1:]), prefixo,
                           pasta_saida, linhas_mtl)
            elif cmd in ("o", "g") and len(partes) > 1:
                saida_obj.append(f"g {prefixo}__{' '.join(partes[1:])}")
            elif cmd == "s":
                saida_obj.append(linha.strip())
            # comentarios e comandos desconhecidos sao ignorados

        base_v += n_v
        base_vt += n_vt
        base_vn += n_vn

        if n_v:
            caixa = "  ".join(f"{a}=[{mins[k]:.3f} .. {maxs[k]:.3f}]"
                              for k, a in enumerate("xyz"))
            print(f"+ {prefixo}: {n_v} vertices | {caixa}")
        else:
            print(f"+ {prefixo}: nenhum vertice (arquivo vazio?)")

    (pasta_saida / f"{nome_base}.obj").write_text("\n".join(saida_obj) + "\n", encoding="utf-8")
    (pasta_saida / f"{nome_base}.mtl").write_text("\n".join(linhas_mtl) + "\n", encoding="utf-8")
    print(f"\nPronto: {pasta_saida / (nome_base + '.obj')}  "
          f"({base_v} vertices no total)")
    print("Dica: compare as caixas (x/y/z) acima. Pecas do mesmo personagem "
          "devem ter alturas (y ou z) que se encaixam, ex.: pes perto de 0, "
          "cabeca perto de 1.6-1.8.")


def main():
    ap = argparse.ArgumentParser(description="Junta varios OBJ em um so.")
    ap.add_argument("pecas", nargs="+",
                    help="arquivos .obj ou pastas (opcional: arquivo.obj@x,y,z)")
    ap.add_argument("-o", "--saida", default="personagem_montado",
                    help="nome da pasta de saida")
    args = ap.parse_args()
    juntar(coletar_objs(args.pecas), args.saida)


if __name__ == "__main__":
    main()
