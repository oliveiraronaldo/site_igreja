# Testes num navegador de verdade (Chromium, via Playwright).
# Recursos externos (fontes, mapa, Instagram...) são respondidos vazios,
# para os testes não dependerem da internet.

import datetime
import json
import re

import pytest

from conftest import ENDERECO, PAGINAS

TELAS = {
    "celular": {"width": 375, "height": 812},
    "tablet": {"width": 768, "height": 1024},
    "computador": {"width": 1280, "height": 800},
}
# Android comum e estreito; usado só em testes de layout específicos
TELAS_EXTRAS = {"celular-pequeno": {"width": 360, "height": 740}}
FUSO = datetime.timezone(datetime.timedelta(hours=-3))  # horário de Brasília


@pytest.fixture
def abrir(browser, site_url):
    """abrir(pagina, tela="computador", agora=None) -> (page, problemas)"""
    contextos = []

    def _abrir(pagina, tela="computador", agora=None, eventos=None):
        ctx = browser.new_context(viewport=dict(TELAS, **TELAS_EXTRAS)[tela], timezone_id="America/Sao_Paulo", locale="pt-BR")
        contextos.append(ctx)
        problemas = []

        def rota(route):
            if eventos is not None and route.request.url.endswith("/script.js"):
                # troca a lista EVENTOS do script.js por eventos de exemplo, só neste teste
                original = route.fetch().text()
                novo = re.sub(r"var EVENTOS = \[.*?\n\];", lambda m: "var EVENTOS = " + json.dumps(eventos, ensure_ascii=False) + ";", original, count=1, flags=re.S)
                route.fulfill(status=200, content_type="application/javascript; charset=utf-8", body=novo)
            elif route.request.url.startswith(site_url):
                route.continue_()
            else:
                route.fulfill(status=200, body="")

        ctx.route("**/*", rota)
        page = ctx.new_page()
        page.on("pageerror", lambda e: problemas.append("Erro de JavaScript: %s" % e))
        page.on("console", lambda m: m.type == "error" and problemas.append("Console: %s" % m.text))
        page.on(
            "response",
            lambda r: r.status >= 400
            and r.url.startswith(site_url)
            and not r.url.endswith("/favicon.ico")
            and problemas.append("HTTP %d: %s" % (r.status, r.url)),
        )
        if agora:
            page.clock.install(time=agora)
        # abre pelo endereço público, sem .html (ex.: /congregacoes#natal)
        arquivo, _, ancora = pagina.partition("#")
        page.goto("%s/%s%s" % (site_url, ENDERECO.get(arquivo, arquivo), "#" + ancora if ancora else ""))
        page.wait_for_load_state("load")
        return page, problemas

    yield _abrir
    for ctx in contextos:
        ctx.close()


# ---------- Todas as páginas, em todos os tamanhos de tela ----------

@pytest.mark.parametrize("tela", TELAS)
@pytest.mark.parametrize("pagina", PAGINAS)
def test_pagina_sem_erros_e_imagens_carregam(abrir, pagina, tela):
    page, problemas = abrir(pagina, tela)
    page.evaluate("document.querySelectorAll('img').forEach(function (i) { i.loading = 'eager'; })")
    page.wait_for_function("[...document.images].every(function (i) { return i.complete; })")
    quebradas = page.evaluate(
        "[...document.images].filter(function (i) { return !i.naturalWidth; }).map(function (i) { return i.getAttribute('src'); })"
    )
    assert not quebradas, "Imagens que não carregaram: %s" % quebradas
    assert not problemas, "\n".join(problemas)


@pytest.mark.parametrize("tela", TELAS)
@pytest.mark.parametrize("pagina", PAGINAS)
def test_sem_rolagem_horizontal(abrir, pagina, tela):
    page, _ = abrir(pagina, tela)
    largura = page.evaluate("document.documentElement.scrollWidth")
    assert largura <= TELAS[tela]["width"], "A página está %dpx mais larga que a tela" % (largura - TELAS[tela]["width"])


# ---------- Menu ----------

@pytest.mark.parametrize("pagina", PAGINAS)
def test_menu_celular_abre_e_fecha(abrir, pagina):
    page, problemas = abrir(pagina, "celular")
    # No celular o menu fechado fica transparente e não recebe cliques (opacity 0 / pointer-events none).
    aberto = "getComputedStyle(document.getElementById('menu')).opacity === '1' && getComputedStyle(document.getElementById('menu')).pointerEvents !== 'none'"
    fechado = "getComputedStyle(document.getElementById('menu')).opacity === '0' && getComputedStyle(document.getElementById('menu')).pointerEvents === 'none'"
    botao = page.locator("#menuBtn")
    assert botao.is_visible()
    assert page.evaluate(fechado), "Menu deveria começar fechado"

    botao.click()
    page.wait_for_function(aberto)
    assert botao.get_attribute("aria-expanded") == "true"

    page.keyboard.press("Escape")
    page.wait_for_function(fechado)
    assert botao.get_attribute("aria-expanded") == "false"

    botao.click()
    page.wait_for_function(aberto)
    page.mouse.click(187, 600)  # clique fora do cabeçalho fecha
    page.wait_for_function(fechado)
    assert not problemas, "\n".join(problemas)


@pytest.mark.parametrize("pagina", PAGINAS)
def test_menu_celular_fechado_fora_do_teclado(abrir, pagina):
    """Fechado, o menu não pode receber o foco nem ser lido pelo leitor de tela."""
    page, problemas = abrir(pagina, "celular")
    foco_no_menu = "document.getElementById('menu').contains(document.activeElement)"
    visibilidade = "getComputedStyle(document.getElementById('menu')).visibility"
    assert page.evaluate(visibilidade) == "hidden", "Menu fechado deve ficar escondido (visibility: hidden)"
    # Pular para o conteúdo, logo, Assistir e botão do menu: o Tab não pode entrar nos links escondidos
    for _ in range(4):
        page.keyboard.press("Tab")
        assert not page.evaluate(foco_no_menu), "Com o menu fechado, o Tab entrou nos links escondidos"

    page.locator("#menuBtn").click()
    page.wait_for_function(visibilidade + " === 'visible'")
    page.locator("#menu a").first.focus()
    assert page.evaluate(foco_no_menu), "Com o menu aberto, os links devem receber o foco"

    page.keyboard.press("Escape")
    page.wait_for_function(visibilidade + " === 'hidden'")
    assert page.evaluate("document.activeElement.id") == "menuBtn", "Esc deve devolver o foco ao botão do menu"
    assert not problemas, "\n".join(problemas)


@pytest.mark.parametrize("pagina", PAGINAS)
def test_menu_computador_visivel_sem_hamburguer(abrir, pagina):
    page, _ = abrir(pagina, "computador")
    assert not page.locator("#menuBtn").is_visible()
    for texto in ["Cultos", "Visite", "Mídia", "Ofertas", "Quem somos", "Ministérios", "Congregações"]:
        assert page.locator("#menu a", has_text=texto).is_visible(), texto


@pytest.mark.parametrize(
    "origem, texto, destino",
    [
        ("ministerios.html", "Cultos", "/#cultos"),
        ("congregacoes.html", "Ofertas", "/#ofertas"),
        ("index.html", "Ministérios", "/ministerios"),
        ("index.html", "Congregações", "/congregacoes"),
        ("ministerios.html", "Congregações", "/congregacoes"),
    ],
)
def test_links_entre_paginas(abrir, site_url, origem, texto, destino):
    page, problemas = abrir(origem, "celular")
    page.locator("#menuBtn").click()
    page.locator("#menu a", has_text=texto).click()
    page.wait_for_url(site_url + destino)
    assert page.locator("#menu").count() == 1  # a página de destino carregou de verdade
    assert not problemas, "\n".join(problemas)


@pytest.mark.parametrize(
    "antigo, novo",
    [
        ("/congregacoes.html", "/congregacoes"),
        ("/ministerios.html", "/ministerios"),
        ("/index.html", "/"),
        ("/congregacoes.html#natal", "/congregacoes#natal"),
    ],
)
def test_links_antigos_com_html_continuam_funcionando(abrir, site_url, antigo, novo):
    """Links já compartilhados com .html redirecionam para o endereço limpo (como na Vercel)."""
    page, _ = abrir("index.html")
    page.goto(site_url + antigo)
    assert page.url == site_url + novo


# ---------- Home: semana e "Próximo culto" ----------

def test_quadro_da_semana(abrir):
    terca = datetime.datetime(2026, 11, 17, 18, 0, tzinfo=FUSO)
    page, _ = abrir("index.html", agora=terca)
    colunas = page.locator("#board .wd")
    assert colunas.count() == 7
    assert page.locator("#board .wd.today").count() == 1
    assert colunas.nth(2).get_attribute("class").split().count("today") == 1
    assert page.locator("#board li").count() == 6  # total de cultos na lista CULTOS


@pytest.mark.parametrize(
    "agora, rotulo, nome, quando, falta",
    [
        # terça 18:00 -> culto de hoje à noite
        (datetime.datetime(2026, 11, 17, 18, 0, tzinfo=FUSO), "Hoje", "Culto da Palavra", "Hoje · 19:30", "em 1h 30min"),
        # sábado 20:00 -> EBD de domingo
        (datetime.datetime(2026, 11, 21, 20, 0, tzinfo=FUSO), "Próximo culto", "EBD – Escola Bíblica Dominical", "Amanhã · 09:00", "em 13h 0min"),
        # quarta 10:00 -> quinta é amanhã, mas faltam mais de 24h (sem contagem)
        (datetime.datetime(2026, 11, 18, 10, 0, tzinfo=FUSO), "Próximo culto", "Culto Fé", "Amanhã · 19:30", ""),
        # terça 21:00 -> quinta, dois dias depois (mostra o nome do dia)
        (datetime.datetime(2026, 11, 17, 21, 0, tzinfo=FUSO), "Próximo culto", "Culto Fé", "Quinta-feira · 19:30", ""),
        # domingo 19:30 em ponto
        (datetime.datetime(2026, 11, 22, 19, 30, tzinfo=FUSO), "Hoje", "Culto de Celebração", "Hoje · 19:30", "começando agora"),
    ],
)
def test_proximo_culto(abrir, agora, rotulo, nome, quando, falta):
    page, problemas = abrir("index.html", agora=agora)
    # text_content: o texto como está no HTML (o CSS pode exibir em maiúsculas)
    assert page.locator("#nextLabel").text_content().strip() == rotulo
    assert page.locator("#nextName").text_content().strip() == nome
    assert page.locator("#nextWhen").text_content().strip() == quando
    assert page.locator("#nextIn").text_content().strip() == falta
    assert not problemas, "\n".join(problemas)



ARTE_VIRADA = "./assets/eventos/2026-12-31-culto-da-virada.webp"
EVENTOS_NO_LUGAR_DO_CULTO = [
    {"titulo": "Culto da Virada", "data": "2026-12-31", "hora": "21:30", "local": "Templo sede", "arte": ARTE_VIRADA,
     "alt": "Arte de exemplo do Culto da Virada"},
    {"titulo": "Congresso de Jovens", "data": "2027-01-08", "ate": "2027-01-10", "hora": "19:00", "local": "Templo sede",
     "arte": ARTE_VIRADA, "alt": "Arte de exemplo do congresso"},
]


@pytest.mark.parametrize(
    "agora, rotulo, nome, quando, falta",
    [
        # quarta 30/12 de madrugada: quinta seria Culto Fé, mas o dia 31 é do Culto da Virada
        (datetime.datetime(2026, 12, 30, 0, 21, tzinfo=FUSO), "Próximo culto", "Culto da Virada", "Amanhã · 21:30", ""),
        # quinta 31/12 às 18:00: o Culto Fé das 19:30 não acontece, o próximo é a Virada
        (datetime.datetime(2026, 12, 31, 18, 0, tzinfo=FUSO), "Hoje", "Culto da Virada", "Hoje · 21:30", "em 3h 30min"),
        # depois da Virada: volta a programação da semana (EBD de domingo)
        (datetime.datetime(2026, 12, 31, 22, 0, tzinfo=FUSO), "Próximo culto", "EBD – Escola Bíblica Dominical", "Domingo · 09:00", ""),
        # evento de vários dias: o domingo 10/01 é do congresso, no lugar da EBD e dos cultos de celebração
        (datetime.datetime(2027, 1, 9, 20, 0, tzinfo=FUSO), "Próximo culto", "Congresso de Jovens", "Amanhã · 19:00", "em 23h 0min"),
    ],
)
def test_proximo_culto_quando_tem_evento(abrir, agora, rotulo, nome, quando, falta):
    page, problemas = abrir("index.html", agora=agora, eventos=EVENTOS_NO_LUGAR_DO_CULTO)
    assert page.locator("#nextLabel").text_content().strip() == rotulo
    assert page.locator("#nextName").text_content().strip() == nome
    assert page.locator("#nextWhen").text_content().strip() == quando
    assert page.locator("#nextIn").text_content().strip() == falta
    assert not problemas, "\n".join(problemas)


@pytest.mark.parametrize("tela, dias", [
    ("celular", ["Domingo", "Segunda", "Terça", "Quinta"]),
    ("celular-pequeno", ["Domingo", "Segunda", "Terça", "Quinta"]),
    ("computador", ["Domingo", "Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado"]),
])
def test_semana_no_celular_so_dias_com_culto(abrir, tela, dias):
    """No celular, os dias sem culto ficam escondidos; no computador a semana aparece inteira."""
    page, _ = abrir("index.html", tela)
    visiveis = page.locator("#board .wd").evaluate_all(
        "cols => cols.filter(c => c.getClientRects().length).map(c => c.querySelector('.wd-name').firstChild.textContent.trim())")
    assert visiveis == dias


def test_semana_em_barras_pela_quantidade_de_cultos(abrir):
    """No computador cada dia é uma barra: o domingo (3 cultos) é mais alto que a segunda (1) e que a quarta (sem culto)."""
    page, _ = abrir("index.html", "computador")
    alturas = page.locator("#board .wd").evaluate_all("cols => cols.map(c => c.getBoundingClientRect().height)")
    assert alturas[0] > alturas[1] > alturas[3], alturas


def test_ano_no_rodape(abrir):
    page, _ = abrir("index.html", agora=datetime.datetime(2027, 3, 1, 12, 0, tzinfo=FUSO))
    assert page.locator("#year").text_content().strip() == "2027"


# ---------- Ministérios ----------

def test_ministerios_e_musica(abrir):
    page, _ = abrir("ministerios.html")
    assert page.locator("#ministerios .a-card").count() == 6
    assert page.locator("#musica .record").count() == 2
    # cada grupo de música tem a capa e o disco saindo dela, com o logo no centro do disco
    assert page.locator("#musica .record .sleeve").count() == 2
    assert page.locator("#musica .record .vinyl .label img").count() == 2


@pytest.mark.parametrize("tela", ["celular", "computador"])
def test_ministerios_com_logo_redondo_e_nome_ao_lado(abrir, tela):
    page, problemas = abrir("ministerios.html", tela)
    for cartao in page.locator("#ministerios .a-card").all():
        logo, nome = cartao.locator(".pic").bounding_box(), cartao.locator("h3").bounding_box()
        assert abs(logo["width"] - logo["height"]) <= 1          # redondo, não esticado
        assert nome["x"] >= logo["x"] + logo["width"]             # o nome fica ao lado do logo
    assert not problemas, "\n".join(problemas)


# ---------- Congregações ----------

CONGREGACOES = [
    # (id, nome, instagram, link do mapa)
    ("bairro-brasil", "Bairro Brasil", "ad_congregacao_bairrobrasil", "https://maps.app.goo.gl/HGppquKA7rgeLJ2SA"),
    ("natal", "Natal", "congregacao.natal", "https://maps.app.goo.gl/eu6DktSDnmKZe6UA7"),
    ("junqueira", "Junqueira", "ad_congregacao_junqueira_", "https://maps.app.goo.gl/dNiByoSzQAm9JAXaA"),
    ("alvorada", "Alvorada", "congregacaoalvoradaituiutaba", "https://maps.app.goo.gl/amw8D5Mt69cWVESS8"),
    ("pirapitinga", "Pirapitinga", "congregacao.pirapitinga", "https://maps.app.goo.gl/QjM6Fx8ffwnCw78C9"),
]


def _painel_mostra(page, nome, instagram, mapa):
    painel = page.locator("#cgPanel")
    assert painel.locator("h3").text_content().strip() == nome
    insta = painel.locator("a.cg-insta")
    assert insta.get_attribute("href") == "https://www.instagram.com/%s/" % instagram
    assert "@" + instagram in insta.text_content()
    assert painel.locator("a", has_text="Como chegar").get_attribute("href") == mapa
    assert painel.locator(".cg-map iframe").count() == 1
    selecionada = page.locator('.cg-tab[aria-selected="true"]')
    assert selecionada.count() == 1
    assert nome in selecionada.text_content()


@pytest.mark.parametrize("tela", ["celular", "computador"])
def test_congregacoes_menu_troca_instagram_e_mapa(abrir, tela):
    page, problemas = abrir("congregacoes.html", tela)
    assert page.locator(".cg-tab").count() == len(CONGREGACOES)
    assert page.locator("#congs .congs-empty").count() == 0
    _painel_mostra(page, *CONGREGACOES[0][1:])  # abre na primeira

    for cid, nome, insta, mapa in reversed(CONGREGACOES):
        page.locator(".cg-tab", has_text=nome).click()
        _painel_mostra(page, nome, insta, mapa)
        assert page.evaluate("location.hash") == "#" + cid
    assert not problemas, "\n".join(problemas)


@pytest.mark.parametrize("cid, nome, insta, mapa", CONGREGACOES)
def test_congregacoes_link_direto(abrir, cid, nome, insta, mapa):
    page, _ = abrir("congregacoes.html#" + cid, "celular")
    _painel_mostra(page, nome, insta, mapa)



@pytest.mark.parametrize("tela", ["celular-pequeno"] + list(TELAS))
def test_congregacoes_todas_as_opcoes_a_vista(abrir, tela):
    """Nenhuma congregação pode ficar escondida (ex.: precisando rolar para o lado) nem com o nome cortado."""
    page, _ = abrir("congregacoes.html", tela)
    lista = page.locator(".cg-list")
    assert page.evaluate("document.querySelector('.cg-list').scrollWidth <= document.querySelector('.cg-list').clientWidth")
    largura = dict(TELAS, **TELAS_EXTRAS)[tela]["width"]
    for i in range(page.locator(".cg-tab").count()):
        aba = lista.locator(".cg-tab").nth(i)
        caixa = aba.bounding_box()
        assert caixa["x"] >= 0 and caixa["x"] + caixa["width"] <= largura, aba.text_content()
        # o nome aparece inteiro, sem ser cortado com "…"
        assert page.evaluate("(el) => el.scrollWidth <= el.clientWidth", aba.locator(".cg-name").element_handle()), aba.text_content()


def test_congregacoes_teclado(abrir):
    page, _ = abrir("congregacoes.html")
    page.locator(".cg-tab").first.focus()
    page.keyboard.press("ArrowDown")
    _painel_mostra(page, *CONGREGACOES[1][1:])
    page.keyboard.press("End")
    _painel_mostra(page, *CONGREGACOES[-1][1:])
    page.keyboard.press("ArrowDown")  # volta para a primeira
    _painel_mostra(page, *CONGREGACOES[0][1:])
    assert page.evaluate("document.activeElement.getAttribute('aria-selected')") == "true"


# ---------- Botão de transmissão ----------

@pytest.mark.parametrize(
    "agora, ao_vivo",
    [
        (datetime.datetime(2026, 11, 22, 19, 25, tzinfo=FUSO), True),   # domingo, 5 min antes do culto das 19:30
        (datetime.datetime(2026, 11, 22, 20, 45, tzinfo=FUSO), True),   # domingo, culto em andamento
        (datetime.datetime(2026, 11, 22, 21, 31, tzinfo=FUSO), False),  # domingo, depois do culto
        (datetime.datetime(2026, 11, 18, 10, 0, tzinfo=FUSO), False),   # quarta de manhã, sem culto
        # só os cultos de domingo e terça às 19:30 têm transmissão
        (datetime.datetime(2026, 11, 17, 19, 25, tzinfo=FUSO), True),   # terça, 5 min antes do Culto da Palavra
        (datetime.datetime(2026, 11, 17, 21, 0, tzinfo=FUSO), True),    # terça, culto em andamento
        (datetime.datetime(2026, 11, 22, 17, 45, tzinfo=FUSO), False),  # domingo 17:30, culto sem live
        (datetime.datetime(2026, 11, 22, 9, 30, tzinfo=FUSO), False),   # domingo, EBD sem live
        (datetime.datetime(2026, 11, 16, 19, 45, tzinfo=FUSO), False),  # segunda, Círculo de Oração sem live
        (datetime.datetime(2026, 11, 19, 19, 45, tzinfo=FUSO), False),  # quinta, Culto Fé sem live
    ],
)
@pytest.mark.parametrize("pagina", ["index.html", "congregacoes.html"])
def test_botao_ao_vivo_so_no_horario_do_culto(abrir, pagina, agora, ao_vivo):
    page, problemas = abrir(pagina, "celular", agora=agora)
    botao = page.locator("#liveBtn")
    assert ("is-live" in botao.get_attribute("class")) == ao_vivo
    assert botao.locator(".live-label").text_content() == ("Ao vivo agora" if ao_vivo else "Assistir")
    assert botao.get_attribute("href").endswith("/live" if ao_vivo else "/streams")
    assert not problemas, "\n".join(problemas)


def test_link_pular_aparece_ao_usar_teclado(abrir):
    page, _ = abrir("index.html", "computador")
    page.keyboard.press("Tab")
    assert page.evaluate("document.activeElement.className") == "skip"
    page.wait_for_function("document.querySelector('.skip').getBoundingClientRect().top >= 0")



# ---------- PIX ----------

def test_botao_copiar_chave_pix(abrir):
    page, problemas = abrir("index.html", "celular")
    page.context.grant_permissions(["clipboard-read", "clipboard-write"])
    botao = page.locator("#copyPix")
    botao.scroll_into_view_if_needed()
    botao.click()
    page.wait_for_function("document.getElementById('copyPix').classList.contains('copied')")
    assert botao.locator(".copy-label").text_content() == "✓ Copiada!"
    assert page.evaluate("navigator.clipboard.readText()") == "pix.ituiutaba@adsjcampos.com.br"
    assert not problemas, "\n".join(problemas)


# ---------- Agenda de eventos (home) ----------

from test_estatico import eventos_do_script


@pytest.mark.parametrize("tela", ["celular", "computador"])
@pytest.mark.parametrize("evento", eventos_do_script(), ids=lambda e: e["titulo"])
def test_agenda_mostra_evento_e_esconde_depois(abrir, evento, tela):
    inicio = datetime.date.fromisoformat(evento["data"])
    fim = datetime.date.fromisoformat(evento.get("ate") or evento["data"])
    vespera = datetime.datetime.combine(inicio - datetime.timedelta(days=1), datetime.time(12, 0), tzinfo=FUSO)
    page, problemas = abrir("index.html", tela, agora=vespera)
    agenda = page.locator("#agenda")
    assert agenda.is_visible()
    cartao = page.locator("#evCartoes .ev-card", has_text=evento["titulo"])
    assert cartao.count() == 1
    assert cartao.locator(".ev-falta").text_content() == "Amanhã"
    assert cartao.locator("img").get_attribute("alt") == evento["alt"]
    cartao.scroll_into_view_if_needed()
    assert cartao.locator("img").evaluate("i => i.complete && i.naturalWidth > 0")
    assert not problemas, "\n".join(problemas)

    depois = datetime.datetime.combine(fim + datetime.timedelta(days=1), datetime.time(0, 1), tzinfo=FUSO)
    page, _ = abrir("index.html", tela, agora=depois)
    assert page.locator("#evCartoes .ev-card", has_text=evento["titulo"]).count() == 0


def test_agenda_some_sem_eventos(abrir):
    ultimo = max(datetime.date.fromisoformat(e.get("ate") or e["data"]) for e in eventos_do_script())
    depois = datetime.datetime.combine(ultimo + datetime.timedelta(days=1), datetime.time(9, 0), tzinfo=FUSO)
    page, problemas = abrir("index.html", agora=depois)
    assert page.locator("#agenda").is_hidden()
    assert not problemas, "\n".join(problemas)


ARTE = "./assets/eventos/2026-12-31-culto-da-virada.webp"
EVENTOS_DE_EXEMPLO = [
    {"titulo": "Evento %d" % n, "data": "2099-0%d-10" % n, "hora": "19:30", "local": "Templo sede", "arte": ARTE,
     "alt": "Arte de exemplo do evento %d, só para o teste do carrossel" % n}
    for n in range(1, 5)
]


def test_agenda_vira_carrossel_no_celular(abrir):
    page, problemas = abrir("index.html", "celular", eventos=EVENTOS_DE_EXEMPLO)
    lista = page.locator("#evCartoes")
    lista.scroll_into_view_if_needed()
    assert page.locator("#evCartoes .ev-card").count() == 4
    # todos os cartões na mesma linha, e a lista rola para o lado
    topos = lista.evaluate("l => [...l.children].map(c => c.offsetTop)")
    assert len(set(topos)) == 1, "Os cartões deveriam ficar lado a lado: %s" % topos
    assert lista.evaluate("l => l.scrollWidth > l.clientWidth + 100")
    # um pedaço do segundo cartão aparece, para mostrar que dá para arrastar
    assert lista.evaluate("l => l.children[1].getBoundingClientRect().left < innerWidth")
    # a página em si não fica mais larga que a tela
    assert page.evaluate("document.documentElement.scrollWidth") <= TELAS["celular"]["width"]
    # pontinhos: um por evento; tocar no terceiro leva ao terceiro evento
    pontos = page.locator("#evPontos button")
    assert page.locator("#evPontos").is_visible() and pontos.count() == 4
    assert pontos.nth(0).get_attribute("aria-current") == "true"
    pontos.nth(2).click()
    page.wait_for_function("document.querySelectorAll('#evPontos button')[2].getAttribute('aria-current') === 'true'")
    assert lista.evaluate("l => l.scrollLeft > 0")
    assert not problemas, "\n".join(problemas)


def test_agenda_carrossel_no_computador(abrir):
    """No computador aparecem dois cartões por vez, com setas para passar."""
    page, problemas = abrir("index.html", "computador", eventos=EVENTOS_DE_EXEMPLO)
    lista = page.locator("#evCartoes")
    lista.scroll_into_view_if_needed()
    topos = lista.evaluate("l => [...l.children].map(c => c.offsetTop)")
    assert len(set(topos)) == 1, "Os cartões deveriam ficar lado a lado: %s" % topos
    visiveis = lista.evaluate("l => [...l.children].filter(c => { const r = c.getBoundingClientRect(), b = l.getBoundingClientRect(); return r.left >= b.left - 1 && r.right <= b.right + 1; }).length")
    assert visiveis == 2, "Deveriam aparecer 2 cartões inteiros, apareceram %d" % visiveis
    anterior, proximo = page.locator("#evAnterior"), page.locator("#evProximo")
    assert proximo.is_visible() and anterior.is_disabled()
    assert page.locator("#evConta").text_content() == "1 de 4"
    proximo.click()
    page.wait_for_function("document.getElementById('evCartoes').scrollLeft > 0")
    page.wait_for_function("!document.getElementById('evAnterior').disabled")
    assert not problemas, "\n".join(problemas)


def test_agenda_um_evento_sem_pontinhos_no_celular(abrir):
    page, _ = abrir("index.html", "celular", eventos=EVENTOS_DE_EXEMPLO[:1])
    assert page.locator("#evCartoes .ev-card").count() == 1
    assert page.locator("#evPontos").is_hidden()
    assert page.evaluate("document.documentElement.scrollWidth") <= TELAS["celular"]["width"]


@pytest.mark.parametrize(
    "data, ate, texto, datas_agenda",
    [
        # evento de um dia: 2 horas na agenda
        ("2099-03-10", None, "10 de março · 19:30", "20990310T193000/20990310T213000"),
        # vários dias no mesmo mês
        ("2099-02-13", "2099-02-14", "13–14 de fevereiro · 19:30", "20990213T193000/20990214T213000"),
        # vira o mês (e o ano): mostra os dois meses e a agenda vai até o último dia
        ("2099-12-30", "2100-01-02", "30 de dezembro a 2 de janeiro · 19:30", "20991230T193000/21000102T213000"),
    ],
)
def test_agenda_datas_de_eventos_de_varios_dias(abrir, data, ate, texto, datas_agenda):
    evento = {"titulo": "Evento de teste", "data": data, "hora": "19:30", "local": "Templo sede", "arte": ARTE,
              "alt": "Arte de exemplo de um evento, só para o teste das datas"}
    if ate:
        evento["ate"] = ate
    page, problemas = abrir("index.html", "computador", eventos=[evento])
    cartao = page.locator("#evCartoes .ev-card")
    assert texto in cartao.text_content()
    assert "dates=" + datas_agenda in cartao.locator("a", has_text="Salvar na agenda").get_attribute("href")
    assert not problemas, "\n".join(problemas)


# ---------- Leitura no celular (fundo escuro) ----------

CONTRASTE_JS = """
(seletores) => {
  function rgb(c) { const m = c.match(/[\\d.]+/g); return m ? m.map(Number) : null; }
  function lum(c) {
    const v = c.slice(0, 3).map(x => { x /= 255; return x <= 0.03928 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4); });
    return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2];
  }
  function fundo(el) {
    for (let e = el; e; e = e.parentElement) {
      const c = rgb(getComputedStyle(e).backgroundColor);
      if (c && (c.length < 4 || c[3] > 0.5)) return c;
    }
    return rgb(getComputedStyle(document.body).backgroundColor);
  }
  const res = [];
  for (const sel of seletores) {
    for (const el of document.querySelectorAll(sel)) {
      if (!el.getClientRects().length || !el.textContent.trim()) continue;
      const a = lum(rgb(getComputedStyle(el).color)), b = lum(fundo(el));
      res.push([sel, el.textContent.trim().slice(0, 30), (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05)]);
    }
  }
  return res;
}
"""


@pytest.mark.parametrize(
    "pagina, seletores",
    [
        ("index.html", [".head p", ".sub", ".ev-when > span:first-child", ".wd:not(.today) li span", ".wd-none", ".media small", ".teaser p", ".tips li", ".f-row"]),
        ("congregacoes.html", [".head p", '.cg-tab[aria-selected="false"]', ".cg-note", ".cg-info small"]),
        ("ministerios.html", [".head p", ".a-card p", ".record small"]),
        ("quem-somos.html", [".head p", ".story", ".pillars li span"]),
    ],
)
def test_textos_secundarios_legiveis_no_celular(abrir, pagina, seletores):
    """Contraste mínimo de 4,5:1 (nível AA) para textos secundários e abas não escolhidas."""
    page, _ = abrir(pagina, "celular", agora=datetime.datetime(2026, 12, 29, 12, 0, tzinfo=FUSO))
    medidas = page.evaluate(CONTRASTE_JS, seletores)
    assert medidas, "Nenhum texto encontrado para medir"
    fracos = [m for m in medidas if m[2] < 4.5]
    assert not fracos, "Contraste abaixo de 4,5:1: %s" % fracos


@pytest.mark.parametrize("pagina, faixas", [
    ("index.html", ["#cultos", "#midia"]),
    ("quem-somos.html", ["#missao"]),
    ("ministerios.html", ["#musica"]),
])
def test_secoes_separadas_por_faixas(abrir, pagina, faixas):
    """No fundo escuro, algumas seções têm fundo e bordas próprios para não se misturarem."""
    page, _ = abrir(pagina, "celular")
    corpo = page.evaluate("getComputedStyle(document.body).backgroundColor")
    for faixa in faixas:
        estilo = page.locator(faixa).evaluate("s => [getComputedStyle(s).backgroundColor, getComputedStyle(s).borderTopWidth]")
        assert estilo[0] != corpo, "%s tem o mesmo fundo da página" % faixa
        assert estilo[1] != "0px", "%s sem borda separando" % faixa


def test_cartoes_se_destacam_do_fundo(abrir):
    page, _ = abrir("index.html", "celular", eventos=EVENTOS_DE_EXEMPLO[:2])
    cartao, fundo = page.evaluate(
        "[getComputedStyle(document.querySelector('.ev-card')).backgroundColor, getComputedStyle(document.body).backgroundColor]")
    assert cartao != fundo


@pytest.mark.parametrize("tela", ["celular", "celular-pequeno"])
def test_um_evento_centralizado_no_celular(abrir, tela):
    page, problemas = abrir("index.html", tela, eventos=EVENTOS_DE_EXEMPLO[:1])
    cartao = page.locator("#evCartoes .ev-card")
    cartao.scroll_into_view_if_needed()
    caixa = cartao.bounding_box()
    largura = dict(TELAS, **TELAS_EXTRAS)[tela]["width"]
    esquerda, direita = caixa["x"], largura - (caixa["x"] + caixa["width"])
    assert abs(esquerda - direita) <= 2, "Cartão fora do centro: %.0fpx à esquerda e %.0fpx à direita" % (esquerda, direita)
    assert caixa["width"] >= largura * 0.85, "Com um evento só, o cartão ocupa a largura da tela"
    assert not problemas, "\n".join(problemas)


ICONE_JS = """img => {
  const c = document.createElement('canvas'), n = 192;
  c.width = c.height = n;
  const g = c.getContext('2d');
  g.drawImage(img, 0, 0, n, n);
  const d = g.getImageData(0, 0, n, n).data;
  let x0 = n, y0 = n, x1 = 0, y1 = 0, longe = 0;
  for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
    const i = (y * n + x) * 4;
    if (d[i + 3] > 128 && d[i] > 150 && d[i + 1] > 150 && d[i + 2] > 150) {
      x0 = Math.min(x0, x); y0 = Math.min(y0, y); x1 = Math.max(x1, x); y1 = Math.max(y1, y);
      longe = Math.max(longe, Math.hypot(x + .5 - n / 2, y + .5 - n / 2));
    }
  }
  return {dx: (x0 + x1 + 1) / 2 - n / 2, dy: (y0 + y1 + 1) / 2 - n / 2, raio: longe / (n / 2),
          redondo: getComputedStyle(img).borderRadius};
}"""


@pytest.mark.parametrize("pagina", ["index.html", "quem-somos.html"])
@pytest.mark.parametrize("tela", ["celular", "computador"])
def test_icone_do_topo_centralizado_e_inteiro(abrir, pagina, tela):
    page, _ = abrir(pagina, tela)
    img = page.locator("header .mark img")
    img.evaluate("i => i.complete || new Promise(r => i.onload = r)")
    m = img.evaluate(ICONE_JS)
    assert m["redondo"] == "50%"
    # a folha fica no meio do círculo (até 4% do lado de diferença)
    assert abs(m["dx"]) <= 8 and abs(m["dy"]) <= 8, m
    # e nenhuma parte branca encosta na borda redonda, que corta o que passa dela
    assert m["raio"] <= 0.9, m


@pytest.mark.parametrize("tela", ["celular", "celular-pequeno", "computador"])
def test_legenda_do_salmo_inteira_na_tela(abrir, tela):
    # o versículo completo pode ocupar duas linhas no celular: não pode ser cortado pelo fim da área do início
    page, problemas = abrir("index.html", tela)
    legenda = page.locator(".facade figcaption").bounding_box()
    inicio = page.locator(".hero").bounding_box()
    assert legenda["y"] + legenda["height"] <= inicio["y"] + inicio["height"], (legenda, inicio)
    assert legenda["x"] >= 0 and legenda["x"] + legenda["width"] <= page.viewport_size["width"]
    assert not problemas, "\n".join(problemas)


def test_salmo_da_fachada_e_lido_pelo_leitor_de_tela(abrir):
    # a foto é uma imagem com descrição, e a legenda com o versículo continua sendo texto
    page, _ = abrir("index.html", "celular")
    arvore = page.locator(".facade").aria_snapshot()
    assert 'img "Fachada do templo' in arvore
    assert "Alegrei-me quando me disseram: Vamos à casa do Senhor." in arvore


@pytest.mark.parametrize("tela", ["celular-pequeno", "celular", "computador"])
def test_icone_do_instagram_inteiro_em_todas_as_congregacoes(abrir, tela):
    # O @ comprido (ex.: Alvorada) apertava o ícone até sumir no celular.
    page, problemas = abrir("congregacoes.html", tela)
    for _, nome, _, _ in CONGREGACOES:
        page.locator(".cg-tab", has_text=nome).click()
        botao = page.locator("#cgPanel a.cg-insta")
        icone = botao.locator("img").bounding_box()
        assert icone["width"] >= 19 and abs(icone["width"] - icone["height"]) <= 1, "%s: ícone %sx%s" % (nome, icone["width"], icone["height"])
        caixa, painel = botao.bounding_box(), page.locator("#cgPanel .cg-info").bounding_box()
        assert caixa["x"] + caixa["width"] <= painel["x"] + painel["width"] + 1, "%s: botão sai do painel" % nome
        assert botao.evaluate("a => a.scrollWidth <= a.clientWidth + 1"), "%s: o @ vaza do botão" % nome
    assert not problemas, "\n".join(problemas)


@pytest.mark.parametrize("tela", ["celular-pequeno", "celular", "tablet", "computador"])
@pytest.mark.parametrize("pagina", PAGINAS)
def test_imagens_dos_links_sem_distorcer(abrir, pagina, tela):
    # Ícones e logos dentro de links e botões mantêm a proporção (não ficam esticados).
    page, problemas = abrir(pagina, tela)
    tortas = page.evaluate(
        """() => [...document.querySelectorAll('a img, button img')].filter(i => {
             const r = i.getBoundingClientRect(), w = +i.getAttribute('width'), h = +i.getAttribute('height');
             if (!r.height || !w || !h || i.closest('[hidden]')) return false;
             return Math.abs((r.width / r.height) / (w / h) - 1) > 0.05;
           }).map(i => i.getAttribute('src') + ' ' + Math.round(i.getBoundingClientRect().width) + 'x' + Math.round(i.getBoundingClientRect().height))"""
    )
    assert not tortas, "Imagens distorcidas: %s" % tortas
    assert not problemas, "\n".join(problemas)
