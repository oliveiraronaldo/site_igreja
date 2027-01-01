# Verificações que não precisam de navegador: arquivos, links e dados.

import html.parser
import json
import os
import re
import urllib.parse

import pytest

from conftest import ENDERECO, PAGINAS, RAIZ


def _arquivo_da_pagina(caminho):
    """Endereço público -> arquivo: './' -> index.html, 'ministerios' -> ministerios.html."""
    if caminho.startswith("./"):
        caminho = caminho[2:]
    if caminho in ("", "/"):
        return "index.html"
    if not caminho.endswith(".html") and (RAIZ / (caminho + ".html")).is_file():
        return caminho + ".html"
    return caminho


class _Coletor(html.parser.HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags = []  # (tag, attrs dict, dentro_do_menu)
        self.ids = set()
        self._no_menu = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get("id"):
            self.ids.add(a["id"])
        if tag == "nav" and a.get("id") == "menu":
            self._no_menu = 1
        self.tags.append((tag, a, bool(self._no_menu)))

    def handle_endtag(self, tag):
        if tag == "nav":
            self._no_menu = 0


def _ler(pagina):
    p = _Coletor()
    p.feed((RAIZ / pagina).read_text(encoding="utf-8"))
    return p


def _existe_com_maiusculas_exatas(caminho_relativo):
    """O Windows ignora maiúsculas/minúsculas; o servidor de produção não."""
    atual = RAIZ
    for parte in caminho_relativo.split("/"):
        if parte in ("", "."):
            continue
        if not atual.is_dir() or parte not in os.listdir(atual):
            return False
        atual = atual / parte
    return True


def _locais(pagina):
    """Todos os src/href que apontam para arquivos do próprio site."""
    for tag, a, _ in _ler(pagina).tags:
        for attr in ("src", "href"):
            url = a.get(attr)
            if not url or re.match(r"^(https?:|mailto:|tel:|#|data:|//)", url):
                continue
            yield tag, attr, url


@pytest.mark.parametrize("pagina", PAGINAS)
def test_arquivos_referenciados_existem(pagina):
    faltando = []
    for tag, attr, url in _locais(pagina):
        caminho = urllib.parse.unquote(url.split("#")[0].split("?")[0])
        if caminho and not _existe_com_maiusculas_exatas(_arquivo_da_pagina(caminho)):
            faltando.append("<%s %s=%s>" % (tag, attr, url))
    assert not faltando, "Arquivos não encontrados (confira maiúsculas): %s" % faltando


@pytest.mark.parametrize("pagina", PAGINAS)
def test_imagens_usam_caminho_relativo_correto(pagina):
    texto = (RAIZ / pagina).read_text(encoding="utf-8")
    assert "../assets/" not in texto, "Use ./assets/ (../ quebra ao abrir o arquivo localmente)"


@pytest.mark.parametrize("pagina", PAGINAS)
def test_ancoras_apontam_para_secoes_que_existem(pagina):
    erros = []
    for tag, a, _ in _ler(pagina).tags:
        href = a.get("href", "")
        if tag != "a" or "#" not in href or re.match(r"^https?:", href):
            continue
        arquivo, ancora = href.split("#", 1)
        destino = _arquivo_da_pagina(arquivo) if arquivo else pagina
        if ancora and ancora not in _ler(destino).ids:
            erros.append(href)
    assert not erros, "Âncoras sem seção correspondente: %s" % erros


def _menu(pagina):
    return [
        (a.get("href", ""), a.get("aria-current"))
        for tag, a, no_menu in _ler(pagina).tags
        if tag == "a" and no_menu
    ]


def test_menu_igual_nas_tres_paginas():
    def normalizar(href):
        return href.replace("./#", "#")

    menus = {p: [normalizar(h) for h, _ in _menu(p)] for p in PAGINAS}
    referencia = menus["index.html"]
    for pagina, itens in menus.items():
        assert itens == referencia, "Menu de %s difere da home: %s" % (pagina, itens)


@pytest.mark.parametrize("pagina", ["quem-somos.html", "ministerios.html", "congregacoes.html"])
def test_pagina_atual_marcada_no_menu(pagina):
    atuais = [h for h, atual in _menu(pagina) if atual == "page"]
    assert atuais == [ENDERECO[pagina]]


@pytest.mark.parametrize("pagina", PAGINAS)
def test_links_internos_sem_html(pagina):
    """Endereços limpos (assembleiadedeusituiutaba.com/congregacoes), sem '.html' nos links."""
    com_html = [url for tag, attr, url in _locais(pagina) if tag == "a" and ".html" in url]
    assert not com_html, "Use o endereço sem .html (ex.: 'congregacoes', './#cultos'): %s" % com_html


def test_vercel_serve_enderecos_sem_html():
    config = json.loads((RAIZ / "vercel.json").read_text(encoding="utf-8"))
    assert config.get("cleanUrls") is True


@pytest.mark.parametrize("pagina", PAGINAS)
def test_links_externos_em_nova_aba_tem_noopener(pagina):
    erros = [
        a.get("href")
        for tag, a, _ in _ler(pagina).tags
        if tag == "a" and a.get("target") == "_blank" and "noopener" not in a.get("rel", "")
    ]
    assert not erros, "Faltando rel=\"noopener\": %s" % erros


@pytest.mark.parametrize("pagina", PAGINAS)
def test_imagens_tem_alt(pagina):
    sem_alt = [a.get("src") for tag, a, _ in _ler(pagina).tags if tag == "img" and "alt" not in a]
    assert not sem_alt, "Imagens sem atributo alt: %s" % sem_alt


@pytest.mark.parametrize("pagina", PAGINAS)
def test_pagina_carrega_css_e_script(pagina):
    tags = _ler(pagina).tags
    assert any(t == "link" and a.get("href") == "style.css" for t, a, _ in tags)
    assert any(t == "script" and a.get("src") == "script.js" for t, a, _ in tags)


def test_home_tem_chamadas_para_ministerios_e_congregacoes():
    destinos = [a.get("href") for tag, a, _ in _ler("index.html").tags if tag == "a" and "teaser" in a.get("class", "")]
    assert destinos == ["quem-somos", "ministerios", "congregacoes"]


def test_chamada_da_home_cita_todas_as_congregacoes():
    """Ao incluir uma congregação no script.js, lembre de citá-la na chamada da home."""
    js = (RAIZ / "script.js").read_text(encoding="utf-8")
    bloco = re.search(r"var CONGREGACOES = \[(.*?)\n\];", js, re.S).group(1)
    nomes = re.findall(r'^\s*nome:\s*"([^"]+)"', bloco, re.M)
    assert nomes, "Nenhuma congregação encontrada no script.js"
    home = (RAIZ / "index.html").read_text(encoding="utf-8")
    trecho = home.split('<a class="teaser" href="congregacoes">', 1)[1].split("</a>", 1)[0]
    faltando = [n for n in nomes if n not in trecho]
    assert not faltando, "Congregações não citadas na chamada da home: %s" % faltando


EMAIL_CONTATO = "admissao@assembleiadedeusituiutaba.com"


def _rodape(pagina):
    texto = (RAIZ / pagina).read_text(encoding="utf-8")
    return texto.split("<footer>", 1)[1].split("</footer>", 1)[0]


def test_rodape_igual_em_todas_as_paginas():
    referencia = _rodape("index.html")
    for pagina in PAGINAS:
        assert _rodape(pagina) == referencia, "Rodapé de %s difere da home" % pagina


@pytest.mark.parametrize("pagina", PAGINAS)
def test_rodape_tem_email_de_contato(pagina):
    rodape = _rodape(pagina)
    assert 'href="mailto:%s"' % EMAIL_CONTATO in rodape
    assert ">%s</a>" % EMAIL_CONTATO in rodape, "O e-mail deve aparecer escrito, não só no link"


CHAVE_PIX = "pix.ituiutaba@adsjcampos.com.br"


def test_chave_pix_na_home():
    rodape_e_pix = (RAIZ / "index.html").read_text(encoding="utf-8")
    assert '<code id="pixKey">%s</code>' % CHAVE_PIX in rodape_e_pix
    assert 'id="copyPix"' in rodape_e_pix


def test_lista_de_cultos_valida():
    js = (RAIZ / "script.js").read_text(encoding="utf-8")
    bloco = re.search(r"var CULTOS = \[(.*?)\];", js, re.S).group(1)
    cultos = re.findall(r'\{\s*d:\s*(\d+),\s*h:\s*"([^"]*)",\s*n:\s*"([^"]*)"\s*\}', bloco)
    assert cultos, "Lista CULTOS vazia ou em formato inesperado"
    for d, h, n in cultos:
        assert 0 <= int(d) <= 6, "Dia inválido em %s" % n
        assert re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", h), "Horário inválido: %s (%s)" % (h, n)
        assert n.strip(), "Culto sem nome"


# ---------- Transparência (exigência de programas para organizações sem fins lucrativos) ----------

CNPJ = "06.225.125/0001-04"
RAZAO_SOCIAL = "Igreja Evangélica Assembleia de Deus em Ituiutaba"


@pytest.mark.parametrize("pagina", PAGINAS)
def test_rodape_tem_cnpj_e_razao_social(pagina):
    rodape = _rodape(pagina)
    assert CNPJ in rodape and RAZAO_SOCIAL in rodape


def test_quem_somos_tem_historia_missao_e_atividades():
    coletor = _ler("quem-somos.html")
    for secao in ["historia", "missao"]:
        assert secao in coletor.ids, "Falta a seção #%s em quem-somos.html" % secao
    assert "dados" not in coletor.ids, "A seção Dados oficiais foi retirada (o CNPJ fica no rodapé)"


def test_nome_do_pastor_fundador():
    for arquivo in PAGINAS:
        assert "Heraldo" not in (RAIZ / arquivo).read_text(encoding="utf-8"), "O nome é Eraldo"


def test_cnpj_valido():
    """Confere os dígitos verificadores, para pegar erro de digitação."""
    n = [int(c) for c in CNPJ if c.isdigit()]
    def dv(base, pesos):
        r = sum(a * b for a, b in zip(base, pesos)) % 11
        return 0 if r < 2 else 11 - r
    p1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    assert dv(n[:12], p1) == n[12] and dv(n[:13], [6] + p1) == n[13]


def test_sem_email_generico_nem_mencao_a_outra_sede():
    """Programa exige e-mail com domínio próprio; o site fala só da igreja em Ituiutaba."""
    for arquivo in PAGINAS + ["script.js"]:
        # a chave PIX é a única exceção (o e-mail dela é do domínio adsjcampos)
        texto = (RAIZ / arquivo).read_text(encoding="utf-8").replace(CHAVE_PIX, "").lower()
        assert "@gmail." not in texto and "@hotmail." not in texto and "@outlook." not in texto, arquivo
        assert "são josé" not in texto and "sjcampos" not in texto, arquivo


def test_ferramentas_de_desenvolvimento_fora_do_site():
    """.vercelignore impede que testes e configurações do Claude Code sejam publicados."""
    ignorados = (RAIZ / ".vercelignore").read_text(encoding="utf-8").split()
    for pasta in [".claude", ".github", "tests"]:
        assert pasta in ignorados, "%s precisa estar no .vercelignore" % pasta



# ---------- Desempenho e acessibilidade (melhorias visuais) ----------

LIMITE_IMAGENS_KB = 600  # soma das imagens que cada página carrega


@pytest.mark.parametrize("pagina", PAGINAS)
def test_imagens_com_dimensoes_e_leves(pagina):
    sem_dimensao, total = [], 0
    for tag, a, _ in _ler(pagina).tags:
        if tag != "img" or not a.get("src", "").startswith("./assets/"):
            continue
        if not (a.get("width") and a.get("height")):
            sem_dimensao.append(a["src"])
        total += (RAIZ / a["src"][2:]).stat().st_size
    assert not sem_dimensao, "Imagens sem width/height (causam saltos no carregamento): %s" % sem_dimensao
    assert total <= LIMITE_IMAGENS_KB * 1024, "Imagens da página somam %d KB (limite %d KB): otimize com tests/otimizar_imagens.py" % (total // 1024, LIMITE_IMAGENS_KB)


@pytest.mark.parametrize("pagina", PAGINAS)
def test_link_para_pular_ao_conteudo(pagina):
    coletor = _ler(pagina)
    assert "conteudo" in coletor.ids
    primeiro_link = next(a for tag, a, _ in coletor.tags if tag == "a")
    assert primeiro_link.get("href") == "#conteudo", "O primeiro link da página deve ser o de pular para o conteúdo"


def test_vercel_envia_cabecalhos_de_seguranca():
    """Impede que outro site mostre o nosso (com a chave PIX) dentro dele e reforça o navegador."""
    config = json.loads((RAIZ / "vercel.json").read_text(encoding="utf-8"))
    regra = next((r for r in config.get("headers", []) if r.get("source") == "/(.*)"), None)
    assert regra, "Falta no vercel.json a regra de cabeçalhos para todas as páginas"
    cab = {h["key"].lower(): h["value"] for h in regra["headers"]}
    assert "frame-ancestors 'none'" in cab.get("content-security-policy", "")
    assert cab.get("x-frame-options") == "DENY"
    assert cab.get("x-content-type-options") == "nosniff"
    assert cab.get("referrer-policy") == "strict-origin-when-cross-origin"


# ---------- Prévia do link (WhatsApp, Facebook) e Google ----------
SITE = "https://www.assembleiadedeusituiutaba.com/"


def _previa(pagina):
    tags = _ler(pagina).tags
    metas = {a.get("property") or a.get("name"): a.get("content") for t, a, _ in tags if t == "meta"}
    canonical = next((a.get("href") for t, a, _ in tags if t == "link" and a.get("rel") == "canonical"), None)
    return metas, canonical


@pytest.mark.parametrize("pagina", PAGINAS)
def test_previa_de_compartilhamento(pagina):
    """WhatsApp, Facebook e Google montam a prévia do link com estas tags."""
    metas, canonical = _previa(pagina)
    esperado = SITE + ENDERECO[pagina]
    assert canonical == esperado, "Endereço principal errado em %s: %s" % (pagina, canonical)
    assert metas.get("og:url") == esperado
    for chave in ["og:title", "og:description", "og:image", "og:image:alt", "twitter:card"]:
        assert metas.get(chave), "Falta %s em %s" % (chave, pagina)
    imagem = metas["og:image"]
    assert imagem.startswith(SITE + "assets/"), "og:image precisa do endereço completo"
    assert (RAIZ / imagem[len(SITE):]).is_file(), "Imagem de compartilhamento não existe: %s" % imagem


def test_imagem_de_compartilhamento_leve():
    """O WhatsApp ignora imagens grandes demais na prévia."""
    assert (RAIZ / "assets" / "compartilhar.jpg").stat().st_size <= 300 * 1024


def test_sitemap_e_robots():
    sitemap = (RAIZ / "sitemap.xml").read_text(encoding="utf-8")
    assert sorted(re.findall(r"<loc>(.*?)</loc>", sitemap)) == sorted(SITE + ENDERECO[p] for p in PAGINAS)
    robots = (RAIZ / "robots.txt").read_text(encoding="utf-8")
    assert "Sitemap: %ssitemap.xml" % SITE in robots
    assert not re.search(r"^Disallow:\s*/\s*$", robots, re.M), "robots.txt bloqueia o site inteiro"


def test_dados_da_igreja_para_o_google():
    home = (RAIZ / "index.html").read_text(encoding="utf-8")
    bloco = re.search(r'<script type="application/ld\+json">(.*?)</script>', home, re.S)
    assert bloco, "Falta o bloco de dados da igreja na home"
    dados = json.loads(bloco.group(1))
    assert dados["@type"] == "Church"
    assert dados["address"]["addressLocality"] == "Ituiutaba"
    assert dados["address"]["streetAddress"].strip()
    assert dados["email"] == EMAIL_CONTATO


# ---------- Agenda de eventos (home) ----------

def eventos_do_script():
    js = (RAIZ / "script.js").read_text(encoding="utf-8")
    bloco = re.search(r"var EVENTOS = \[(.*?)\n\];", js, re.S).group(1)
    eventos = []
    for item in re.findall(r"\{(.*?)\}", bloco, re.S):
        eventos.append(dict(re.findall(r'(\w+):\s*"([^"]*)"', item)))
    return eventos


def test_lista_de_eventos_valida():
    import datetime
    for e in eventos_do_script():
        nome = e.get("titulo", "?")
        for campo in ("titulo", "data", "hora", "local", "arte", "alt"):
            assert e.get(campo, "").strip(), "Evento %s sem %s" % (nome, campo)
        inicio = datetime.date.fromisoformat(e["data"])
        if e.get("ate"):
            assert datetime.date.fromisoformat(e["ate"]) >= inicio, "Evento %s termina antes de começar" % nome
        assert re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", e["hora"]), "Horário inválido em %s" % nome
        assert e["arte"].startswith("./assets/eventos/"), "Arte de %s fora de assets/eventos" % nome
        arquivo = e["arte"][2:]
        assert _existe_com_maiusculas_exatas(arquivo), "Arte não encontrada: %s" % arquivo
        assert (RAIZ / arquivo).stat().st_size <= 250 * 1024, "Arte de %s pesada demais (limite 250 KB)" % nome
        assert len(e["alt"]) >= 30, "Descreva a arte de %s no alt (data, hora e local)" % nome


def test_agenda_se_chama_proximos_eventos():
    # "Próximos eventos" separa os eventos especiais da programação semanal dos cultos
    html = (RAIZ / "index.html").read_text(encoding="utf-8")
    secao = re.search(r'<section class="sec" id="agenda".*?</section>', html, re.S).group(0)
    assert "<h2>Próximos eventos</h2>" in secao


# ---------- Tema escuro ----------

@pytest.mark.parametrize("pagina", PAGINAS)
def test_pagina_avisa_que_e_escura(pagina):
    """Sem este aviso, navegadores de celular com modo escuro escurecem o site de novo:
    botões brancos ficam pretos e as fotos, apagadas. Usa só "dark" (sem "only"),
    o valor que todos os navegadores entendem."""
    texto = (RAIZ / pagina).read_text(encoding="utf-8")
    assert '<meta name="color-scheme" content="dark" />' in texto
    css = (RAIZ / "style.css").read_text(encoding="utf-8")
    raiz = css.split(":root{", 1)[1].split("}", 1)[0]
    assert "color-scheme:dark;" in raiz
    bloco = re.search(r"@media \(prefers-color-scheme:dark\)\{(.*?)\n\}", css, re.S)
    assert bloco and "color-scheme:dark" in bloco.group(1), "Falta o bloco de estilos para o modo escuro"


def test_salmo_122_completo_na_home():
    # o título "Vamos à casa do Senhor." vem do Salmo 122:1; a legenda da fachada cita o versículo inteiro
    with open(os.path.join(RAIZ, "index.html"), encoding="utf-8") as f:
        html = f.read()
    assert "“Alegrei-me quando me disseram: Vamos à casa do Senhor.” · Salmos 122:1" in html


@pytest.mark.parametrize("pagina", PAGINAS)
def test_nome_do_link_do_topo_inclui_o_texto_visivel(pagina):
    # o leitor de tela anuncia o aria-label; ele precisa conter o que a pessoa vê ("AD Missão Ituiutaba")
    with open(os.path.join(RAIZ, pagina), encoding="utf-8") as f:
        html = f.read()
    m = re.search(r'<a class="mark"[^>]*aria-label="([^"]*)"', html)
    assert m and m.group(1).startswith("AD Missão Ituiutaba"), m and m.group(1)


def _contraste_com_branco(hexa):
    def canal(x):
        x /= 255
        return x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4
    r, g, b = (int(hexa[i:i + 2], 16) for i in (1, 3, 5))
    lum = 0.2126 * canal(r) + 0.7152 * canal(g) + 0.0722 * canal(b)
    return 1.05 / (lum + 0.05)


def test_texto_branco_sobre_degrade_legivel():
    # a etiqueta "Amanhã"/"Faltam N dias" dos eventos e o botão "Ao vivo agora" têm texto branco sobre degradê:
    # usam o degradê escuro, e cada cor dele tem contraste de pelo menos 4,5:1 com o branco
    with open(os.path.join(RAIZ, "style.css"), encoding="utf-8") as f:
        css = f.read()
    for regra in (".ev-falta{", ".live.is-live{"):
        corpo = css.split(regra, 1)[1].split("}", 1)[0]
        assert "background:var(--grad-escuro)" in corpo, regra
    escuro = re.search(r"--grad-escuro:([^;]+);", css).group(1)
    cores = re.findall(r"#[0-9a-fA-F]{6}", escuro)
    assert cores, "--grad-escuro deve usar cores hexadecimais de 6 dígitos"
    for cor in cores:
        assert _contraste_com_branco(cor) >= 4.5, cor


def test_nomes_dos_ministerios():
    # descrições pedidas pelo Ronaldo em 30/12/2026
    with open(os.path.join(RAIZ, "ministerios.html"), encoding="utf-8") as f:
        html = f.read()
    pares = re.findall(r"<h3>([^<]+)</h3><p>([^<]+)</p>", html)
    assert pares == [
        ("Crianças", "Missão Kids"), ("Adolescentes", "Missão Teens"), ("Jovens", "Missão Jovem"),
        ("Mulheres", "Missão com Mulheres"), ("Homens", "Missão com Homens"), ("Melhor Idade", "Missão Melhor Idade 50+"),
    ]
