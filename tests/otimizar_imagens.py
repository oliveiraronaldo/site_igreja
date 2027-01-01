# Gera versões leves (WebP) das imagens do site, no tamanho em que aparecem
# (com folga para telas de alta resolução). Os PNG originais continuam em assets/
# como fonte. Rode de novo sempre que trocar uma imagem:
#   python tests/otimizar_imagens.py
# Precisa do Pillow (instalado pelo tests/rodar.ps1 via tests/requirements.txt).

import pathlib

from PIL import Image

ASSETS = pathlib.Path(__file__).resolve().parent.parent / "assets"

# arquivo de origem -> (lado maior em px, recorte quadrado?)
# O QR Code do PIX é convertido sem perdas (mesmos pixels), para continuar legível.
SEM_PERDAS = {"qrcode.png"}
ALVOS = {
    "qrcode.png": (10000, False),
    "logo.png": (192, True),
    "fachada.PNG": (1031, False),
    "missaokids.png": (320, False),
    "missaoteens.png": (320, False),
    "missaojovem.png": (320, False),
    "missaomulheres.png": (320, False),
    "missaohomens.png": (320, False),
    "melhoridade.png": (320, False),
    "orquestra.png": (560, False),
    "louvor.png": (560, False),
    "youtube.png": (96, False),
    "instagram.png": (96, False),
    "whatsapp.png": (96, False),
}


def recorte_quadrado(img):
    lado = min(img.size)
    esq = (img.width - lado) // 2
    topo = (img.height - lado) // 2
    return img.crop((esq, topo, esq + lado, topo + lado))


def logo_topo():
    """Ícone do topo (folha no círculo preto): a folha branca no centro exato,
    com folga para a borda redonda não cortar a ponta."""
    import math
    img = Image.open(ASSETS / "logo.png").convert("RGBA")
    px = img.load()
    pts = [(x, y) for y in range(0, img.height, 2) for x in range(0, img.width, 2)
           if px[x, y][3] > 128 and min(px[x, y][:3]) > 150]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    cx, cy = (min(xs) + max(xs) + 2) / 2, (min(ys) + max(ys) + 2) / 2
    raio = max(math.hypot(x - cx, y - cy) for x, y in pts)
    lado = 192
    escala = 0.40 * lado / raio  # a folha ocupa 80% do diâmetro do círculo
    meio = raio * 1.15
    folha = img.crop((round(cx - meio), round(cy - meio), round(cx + meio), round(cy + meio)))
    novo = round(2 * meio * escala)
    folha = folha.resize((novo, novo), Image.LANCZOS)
    saida = Image.new("RGBA", (lado, lado), (0, 0, 0, 0))
    saida.alpha_composite(folha, ((lado - novo) // 2, (lado - novo) // 2))
    saida.save(ASSETS / "logo-topo.webp", "WEBP", quality=90, method=6)
    print("logo-topo.webp       centralizado %dx%d" % (lado, lado))


def main():
    total_antes = total_depois = 0
    for nome, (lado, quadrado) in ALVOS.items():
        origem = ASSETS / nome
        destino = ASSETS / (origem.stem + ".webp")
        img = Image.open(origem)
        img = img.convert("RGBA" if img.mode in ("RGBA", "LA", "P") else "RGB")
        if quadrado:
            img = recorte_quadrado(img)
        img.thumbnail((lado, lado), Image.LANCZOS)
        if nome in SEM_PERDAS:
            img.save(destino, "WEBP", lossless=True, method=6)
        else:
            img.save(destino, "WEBP", quality=82, method=6)
        antes, depois = origem.stat().st_size, destino.stat().st_size
        total_antes += antes
        total_depois += depois
        print("%-20s %5d KB -> %4d KB  %dx%d" % (nome, antes // 1024, depois // 1024, img.width, img.height))
    print("TOTAL %d KB -> %d KB" % (total_antes // 1024, total_depois // 1024))
    logo_topo()


if __name__ == "__main__":
    main()
