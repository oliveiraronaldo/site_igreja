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


if __name__ == "__main__":
    main()
