// =========================================================
// Assembleia de Deus Missão – Ituiutaba
// Um único script para todas as páginas. Cada parte só roda
// se a página tiver o elemento correspondente.
// =========================================================

// ---------- Programação semanal (0 = domingo) ----------
// Para alterar horários, edite apenas a lista CULTOS abaixo.
// live: true marca os cultos transmitidos no YouTube (o botão do topo vira "Ao vivo agora").
var DIAS = ["Domingo", "Segunda-feira", "Terça-feira", "Quarta-feira", "Quinta-feira", "Sexta-feira", "Sábado"];
var MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"];
var CURTO = ["Dom", "Seg", "Ter", "Qua", "Qui", "Sex", "Sáb"];
var CULTOS = [
  { d: 0, h: "09:00", n: "EBD – Escola Bíblica Dominical" },
  { d: 0, h: "17:30", n: "Culto de Celebração" },
  { d: 0, h: "19:30", n: "Culto de Celebração", live: true },
  { d: 1, h: "19:30", n: "Círculo de Oração" },
  { d: 2, h: "19:30", n: "Culto da Palavra", live: true },
  { d: 4, h: "19:30", n: "Culto Fé" },
];

// ---------- Congregações (página congregacoes) ----------
// A ordem da lista é a ordem do menu. Campos:
//   id:        usado no link direto (congregacoes#id), sem espaços nem acentos
//   nome:      nome da congregação
//   endereco:  rua, número e bairro (opcional)
//   instagram: usuário do Instagram, sem o @
//   mapa:      link do Google Maps ("Compartilhar" no app do Maps)
//   lat, lng:  coordenadas, para o mapa da página (no Maps: clique com o botão direito no local)
//   cultos:    opcional. d = dia (0 = domingo … 6 = sábado), h = horário, n = nome
//              ex.: cultos: [{ d: 0, h: "19:00", n: "Culto de Celebração" }],
var CONGREGACOES = [
  {
    id: "bairro-brasil",
    nome: "Bairro Brasil",
    instagram: "ad_congregacao_bairrobrasil",
    mapa: "https://maps.app.goo.gl/HGppquKA7rgeLJ2SA",
    lat: -18.9923452, lng: -49.4474326,
  },
  {
    id: "natal",
    nome: "Natal",
    instagram: "congregacao.natal",
    mapa: "https://maps.app.goo.gl/eu6DktSDnmKZe6UA7",
    lat: -18.995488, lng: -49.470633,
  },
  {
    id: "junqueira",
    nome: "Junqueira",
    endereco: "Rua José Silva Ramos, 1045 – Alcides Junqueira",
    instagram: "ad_congregacao_junqueira_",
    mapa: "https://maps.app.goo.gl/dNiByoSzQAm9JAXaA",
    lat: -18.9888505, lng: -49.4514508,
  },
  {
    id: "alvorada",
    nome: "Alvorada",
    instagram: "congregacaoalvoradaituiutaba",
    mapa: "https://maps.app.goo.gl/amw8D5Mt69cWVESS8",
    lat: -18.9677441, lng: -49.4773517,
  },
  {
    id: "pirapitinga",
    nome: "Pirapitinga",
    endereco: "Rua Campina Verde, 513 – Pirapitinga",
    instagram: "congregacao.pirapitinga",
    mapa: "https://maps.app.goo.gl/QjM6Fx8ffwnCw78C9",
    lat: -18.987611, lng: -49.4792332,
  },
];

// ---------- Agenda: próximos eventos (home) ----------
// Para anunciar um evento: coloque a arte em assets/eventos/ e acrescente um item.
// O evento some sozinho depois do último dia (pelo horário de Brasília).
//   titulo: nome do evento
//   data:   dia, no formato AAAA-MM-DD
//   ate:    último dia, se durar mais de um dia (opcional)
//   hora:   horário de início, HH:MM
//   local:  onde será
//   arte:   arquivo da arte (post do Instagram, de preferência 1080 x 1350)
//   alt:    o que a arte diz, para quem usa leitor de tela
var EVENTOS = [
  {
    titulo: "Culto da Virada",
    data: "2026-12-31",
    hora: "21:30",
    local: "Templo sede · Rua Dez, 925 – Setor Sul",
    arte: "./assets/eventos/2026-12-31-culto-da-virada.webp",
    alt: "Arte do Culto da Virada 2026–2027: 31 de dezembro, às 21h30, na Rua Dez, 925, Setor Sul.",
  },
];

var hoje = new Date();
function $(id) { return document.getElementById(id); }

// ---------- Semana completa (home) ----------
(function () {
  var board = $("board");
  if (!board) return;
  for (var d = 0; d < 7; d++) {
    var itens = CULTOS.filter(function (c) { return c.d === d; });
    var col = document.createElement("article");
    col.className = "wd" + (itens.length ? "" : " empty") + (d === hoje.getDay() ? " today" : "");
    // cada dia é uma barra: quanto mais cultos, mais alta (--q); --i escalona a animação
    col.style.setProperty("--q", itens.length);
    col.style.setProperty("--i", d);
    col.setAttribute("aria-label", DIAS[d] + (itens.length ? "" : ": sem culto"));
    col.innerHTML =
      '<span class="wd-name">' + DIAS[d].replace("-feira", "") + '<span class="today-tag">Hoje</span></span>' +
      (itens.length
        ? "<ul>" + itens.map(function (c) {
            return '<li><time datetime="' + c.h + '">' + c.h + "</time><span>" + c.n + "</span></li>";
          }).join("") + "</ul>"
        : '<span class="wd-none" aria-hidden="true">Sem culto</span>');
    board.appendChild(col);
  }
})();

// ---------- Próximo culto (home) ----------
// Num dia com evento da agenda (EVENTOS), o evento toma o lugar dos cultos da
// semana daquele dia: o cartão mostra o evento, e não o culto de costume.
function diaIso(d) {
  return d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0");
}
function eventoDoDia(iso) {
  for (var i = 0; i < EVENTOS.length; i++) {
    var e = EVENTOS[i];
    if (e.data <= iso && iso <= (e.ate || e.data)) return e;
  }
  return null;
}
function atualizarProximo() {
  if (!$("nextName")) return;
  var agora = new Date();
  var minAgora = agora.getHours() * 60 + agora.getMinutes();
  var melhor = null, menor = Infinity, k = 0;
  // olha dia a dia, de hoje em diante, até achar o primeiro culto ou evento que ainda não começou
  for (; k < 400 && !melhor; k++) {
    var dia = new Date(agora.getFullYear(), agora.getMonth(), agora.getDate() + k);
    var ev = eventoDoDia(diaIso(dia));
    var doDia = ev ? [{ n: ev.titulo, h: ev.hora }] : CULTOS.filter(function (c) { return c.d === dia.getDay(); });
    doDia.forEach(function (c) {
      var p = c.h.split(":"), dif = k * 1440 + +p[0] * 60 + +p[1] - minAgora;
      if (dif >= 0 && dif < menor) { menor = dif; melhor = { n: c.n, h: c.h, dia: dia }; }
    });
  }
  if (!melhor) return;
  var dias = k - 1;  // quantos dias à frente
  var quando = dias === 0 ? "Hoje" : dias === 1 ? "Amanhã" : dias < 7 ? DIAS[melhor.dia.getDay()]
    : melhor.dia.getDate() + " de " + MESES[melhor.dia.getMonth()];

  $("nextLabel").textContent = dias === 0 ? "Hoje" : "Próximo culto";
  $("nextName").textContent = melhor.n;
  $("nextWhen").textContent = quando + " · " + melhor.h;

  var falta = "";
  if (menor === 0) falta = "começando agora";
  else if (menor < 1440) {
    var h = Math.floor(menor / 60), m = menor % 60;
    falta = "em " + (h ? h + "h " : "") + m + "min";
  }
  $("nextIn").textContent = falta;
}
if ($("nextName")) {
  atualizarProximo();
  setInterval(atualizarProximo, 30000);
}

// ---------- Agenda (home) ----------
// Dia de hoje em Brasília (AAAA-MM-DD), qualquer que seja o fuso do aparelho de quem abre
function hojeEmBrasilia() {
  var p = {};
  new Intl.DateTimeFormat("en-CA", { timeZone: "America/Sao_Paulo", year: "numeric", month: "2-digit", day: "2-digit" })
    .formatToParts(new Date()).forEach(function (x) { p[x.type] = x.value; });
  return p.year + "-" + p.month + "-" + p.day;
}
function textoSeguro(s) {
  return String(s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; });
}
function desenharAgenda() {
  var lista = $("evCartoes");
  if (!lista) return;
  var dia = hojeEmBrasilia();
  var eventos = EVENTOS.filter(function (e) { return (e.ate || e.data) >= dia; })
    .sort(function (a, b) { return a.data < b.data ? -1 : 1; });
  $("agenda").hidden = !eventos.length;
  lista.classList.toggle("um", eventos.length === 1);
  lista.innerHTML = eventos.map(function (e) {
    var d = e.data.split("-"), f = (e.ate || e.data).split("-");
    var semana = DIAS[new Date(e.data + "T12:00:00Z").getUTCDay()].replace("-feira", "");
    var faltam = Math.round((Date.parse(e.data + "T12:00:00Z") - Date.parse(dia + "T12:00:00Z")) / 864e5);
    var quando = faltam <= 0 ? (faltam < 0 ? "Acontecendo" : "É hoje") : faltam === 1 ? "Amanhã" : "Faltam " + faltam + " dias";
    // Data por extenso: "31 de dezembro", "13–14 de fevereiro" ou, se vira o mês, "30 de dezembro a 2 de janeiro"
    var diaTxt = d[1] !== f[1] || d[0] !== f[0]
      ? +d[2] + " de " + MESES[+d[1] - 1] + " a " + +f[2] + " de " + MESES[+f[1] - 1]
      : +d[2] + (e.ate ? "–" + +f[2] : "") + " de " + MESES[+f[1] - 1];
    var inicio = e.data.replace(/-/g, "") + "T" + e.hora.replace(":", "") + "00";
    var h2 = Math.min(+e.hora.slice(0, 2) + 2, 23), fim = (e.ate || e.data).replace(/-/g, "") + "T" + ("0" + h2).slice(-2) + (h2 === 23 && +e.hora.slice(0, 2) > 21 ? "59" : e.hora.slice(3)) + "00";
    var agenda = "https://calendar.google.com/calendar/render?action=TEMPLATE&ctz=America/Sao_Paulo&text=" + encodeURIComponent(e.titulo) +
      "&dates=" + inicio + "/" + fim + "&location=" + encodeURIComponent(e.local + ", Ituiutaba - MG");
    return '<li class="ev-card">' +
      '<div class="ev-art"><img src="' + textoSeguro(e.arte) + '" alt="' + textoSeguro(e.alt) + '" width="1080" height="1350" loading="lazy" decoding="async" /></div>' +
      '<div class="ev-body">' +
        '<div class="ev-when"><span>' + semana + ", " + diaTxt + " · " + e.hora + '</span><span class="ev-falta">' + quando + "</span></div>" +
        "<h3>" + textoSeguro(e.titulo) + "</h3>" +
        '<p class="ev-local">' + textoSeguro(e.local) + "</p>" +
        (e.texto ? '<p class="ev-txt">' + textoSeguro(e.texto) + "</p>" : "") +
        '<div class="ev-acts"><a class="btn main" href="' + agenda + '" target="_blank" rel="noopener">Salvar na agenda</a></div>' +
      "</div></li>";
  }).join("");
  carrossel(lista, eventos);
}

// Carrossel dos eventos: arrasta para o lado; bolinhas, contador e setas (no computador)
function carrossel(lista, eventos) {
  var nav = $("evNav"), pontos = $("evPontos"), cartoes = lista.children, atual = 0;
  pontos.innerHTML = eventos.map(function (e, i) {
    return '<button type="button" aria-label="Ver ' + textoSeguro(e.titulo) + '" data-i="' + i + '"></button>';
  }).join("");
  function inicioDe(i) { return cartoes[i].offsetLeft - cartoes[0].offsetLeft; }
  function ir(i) {
    i = Math.max(0, Math.min(cartoes.length - 1, i));
    var suave = !window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    lista.scrollTo({ left: inicioDe(i), behavior: suave ? "smooth" : "auto" });
  }
  function marcar() {
    var menor = Infinity;
    for (var i = 0; i < cartoes.length; i++) {
      var dist = Math.abs(inicioDe(i) - lista.scrollLeft);
      if (dist < menor) { menor = dist; atual = i; }
    }
    // no fim da fila, o último cartão visível conta como o atual
    if (lista.scrollLeft + lista.clientWidth >= lista.scrollWidth - 4) atual = Math.max(atual, cartoes.length - 1);
    Array.prototype.forEach.call(pontos.children, function (b, i) { b.setAttribute("aria-current", i === atual ? "true" : "false"); });
    $("evConta").textContent = (atual + 1) + " de " + cartoes.length;
    $("evAnterior").disabled = lista.scrollLeft < 4;
    $("evProximo").disabled = lista.scrollLeft + lista.clientWidth >= lista.scrollWidth - 4;
  }
  // os controles só aparecem quando há cartões fora da tela
  function conferir() { nav.hidden = lista.scrollWidth <= lista.clientWidth + 4; marcar(); }
  pontos.onclick = function (ev) { var b = ev.target.closest("button"); if (b) ir(+b.dataset.i); };
  $("evAnterior").onclick = function () { ir(atual - 1); };
  $("evProximo").onclick = function () { ir(atual + 1); };
  lista.onkeydown = function (e) {
    if (e.key === "ArrowRight") { e.preventDefault(); ir(atual + 1); }
    if (e.key === "ArrowLeft") { e.preventDefault(); ir(atual - 1); }
  };
  var espera;
  lista.onscroll = function () { clearTimeout(espera); espera = setTimeout(marcar, 50); };
  if ("ResizeObserver" in window) new ResizeObserver(conferir).observe(lista);
  conferir();
}
if ($("evCartoes")) desenharAgenda();

// ---------- Fachada vista através das barras em degraus (home) ----------
(function () {
  var caixa = document.querySelector(".facade .steps");
  if (!caixa) return;
  var L = 1031, A = 577, barras = caixa.querySelectorAll("i");  // tamanho de assets/fachada.webp
  function fatiar() {
    var cw = caixa.clientWidth, ch = caixa.clientHeight, k = Math.max(cw / L, ch / A), bw = L * k, bh = A * k;
    barras.forEach(function (b) {
      var topo = (ch - b.offsetHeight) / 2;
      b.style.backgroundImage = "url(./assets/fachada.webp)";
      b.style.backgroundSize = bw + "px " + bh + "px";
      b.style.backgroundPosition = ((cw - bw) / 2 - b.offsetLeft) + "px " + ((ch - bh) / 2 - topo) + "px";
    });
  }
  fatiar();
  if ("ResizeObserver" in window) new ResizeObserver(fatiar).observe(caixa);
})();

// ---------- Botão de transmissão (todas as páginas) ----------
// Fora do horário: "Assistir" (vídeos do canal). Dos 10 min antes do início
// até 2 h depois de um culto da lista CULTOS: "Ao vivo agora" (página /live).
var CANAL = "https://www.youtube.com/@assembleiadedeus.ituiutaba";
// Só os cultos com live (domingo e terça, 19:30): de 10 min antes até 2 h depois do início
function cultoAgora() {
  var agora = new Date(), minAgora = agora.getHours() * 60 + agora.getMinutes();
  return CULTOS.some(function (c) {
    if (!c.live) return false;
    var p = c.h.split(":"), inicio = +p[0] * 60 + +p[1];
    return c.d === agora.getDay() && minAgora >= inicio - 10 && minAgora < inicio + 120;
  });
}
function atualizarAoVivo() {
  var b = $("liveBtn");
  if (!b) return;
  var aoVivo = cultoAgora();
  b.classList.toggle("is-live", aoVivo);
  b.href = CANAL + (aoVivo ? "/live" : "/streams");
  b.querySelector(".live-label").textContent = aoVivo ? "Ao vivo agora" : "Assistir";
}
if ($("liveBtn")) {
  atualizarAoVivo();
  setInterval(atualizarAoVivo, 60000);
}

// ---------- Congregações ----------
(function () {
  var box = $("congs");
  if (!box) return;
  if (!CONGREGACOES.length) {
    box.innerHTML =
      '<div class="congs-empty rv"><b>Em breve</b>' +
      "<p>Estamos preparando os endereços e horários das nossas congregações. Enquanto isso, fale com a gente pelo " +
      '<a href="https://www.instagram.com/assembleiadedeus.ituiutaba" target="_blank" rel="noopener">Instagram</a>.</p></div>';
    return;
  }
  // Menu (lista de abas) + painel da congregação escolhida
  box.className = "cg rv";
  box.innerHTML =
    '<div class="cg-list" role="tablist" aria-label="Congregações" aria-orientation="vertical"></div>' +
    '<div class="cg-panel" role="tabpanel" id="cgPanel" tabindex="0"></div>';
  var lista = box.querySelector(".cg-list"),
    painel = $("cgPanel"),
    abas = [];

  CONGREGACOES.forEach(function (c, i) {
    var aba = document.createElement("button");
    aba.type = "button";
    aba.className = "cg-tab";
    aba.id = "cg-" + c.id;
    aba.setAttribute("role", "tab");
    aba.setAttribute("aria-controls", "cgPanel");
    aba.innerHTML = '<span class="cg-dot" aria-hidden="true"></span><span class="cg-name">' + c.nome + "</span>";
    aba.addEventListener("click", function () { mostrar(i, true); });
    lista.appendChild(aba);
    abas.push(aba);
  });

  // Setas, Home e End trocam de congregação (padrão de abas acessíveis)
  lista.addEventListener("keydown", function (e) {
    var atual = abas.indexOf(document.activeElement), novo = -1, n = abas.length;
    if (atual < 0) return;
    if (e.key === "ArrowDown" || e.key === "ArrowRight") novo = (atual + 1) % n;
    else if (e.key === "ArrowUp" || e.key === "ArrowLeft") novo = (atual - 1 + n) % n;
    else if (e.key === "Home") novo = 0;
    else if (e.key === "End") novo = n - 1;
    if (novo < 0) return;
    e.preventDefault();
    mostrar(novo, true);
    abas[novo].focus();
  });

  function mostrar(i, mudarLink) {
    var c = CONGREGACOES[i];
    abas.forEach(function (a, j) {
      a.setAttribute("aria-selected", j === i ? "true" : "false");
      a.tabIndex = j === i ? 0 : -1;
    });
    painel.setAttribute("aria-labelledby", abas[i].id);

    // No celular o menu rola para o lado: deixa a congregação escolhida à vista
    if (lista.scrollWidth > lista.clientWidth) {
      var folga = parseFloat(getComputedStyle(lista).paddingLeft) || 0;
      lista.scrollLeft += abas[i].getBoundingClientRect().left - lista.getBoundingClientRect().left - folga;
    }

    var cultos = (c.cultos || []).slice().sort(function (a, b) { return a.d - b.d || (a.h > b.h ? 1 : -1); });
    var mapa = c.mapa ||
      "https://www.google.com/maps/search/?api=1&query=" + encodeURIComponent((c.endereco || c.nome) + ", Ituiutaba - MG");
    var embed = c.lat != null
      ? "https://maps.google.com/maps?q=" + c.lat + "," + c.lng + "&z=17&hl=pt-BR&output=embed"
      : "https://maps.google.com/maps?q=" + encodeURIComponent((c.endereco || c.nome) + ", Ituiutaba - MG") + "&z=16&hl=pt-BR&output=embed";

    painel.innerHTML =
      '<div class="cg-info">' +
        "<small>Congregação</small>" +
        "<h3>" + c.nome + "</h3>" +
        (c.endereco ? '<p class="cg-addr">' + c.endereco + "<br />Ituiutaba – MG</p>" : "") +
        (cultos.length
          ? '<ul class="cg-times">' + cultos.map(function (x) {
              return "<li><span>" + CURTO[x.d] + "</span><time>" + x.h + "</time>" + (x.n ? "<em>" + x.n + "</em>" : "") + "</li>";
            }).join("") + "</ul>"
          : '<p class="cg-note">Horários e novidades no Instagram da congregação.</p>') +
        '<div class="cg-actions">' +
          (c.instagram
            ? '<a class="btn main cg-insta" href="https://www.instagram.com/' + c.instagram + '/" target="_blank" rel="noopener">' +
              '<img src="./assets/instagram.webp" alt="" width="96" height="96" loading="lazy" decoding="async" /> <span>@' + c.instagram + "</span></a>"
            : "") +
          '<a class="btn line" href="' + mapa + '" target="_blank" rel="noopener">Como chegar <span class="go out" aria-hidden="true">↗</span></a>' +
        "</div>" +
      "</div>" +
      '<div class="map cg-map"><iframe src="' + embed + '" title="Mapa da congregação ' + c.nome +
        '" loading="lazy" referrerpolicy="no-referrer-when-downgrade" allowfullscreen></iframe></div>';

    painel.classList.remove("swap"); void painel.offsetWidth; painel.classList.add("swap");
    if (mudarLink && window.history && history.replaceState) history.replaceState(null, "", "#" + c.id);
  }

  // Abre a congregação do link (congregacoes#natal) ou a primeira
  var inicial = 0;
  CONGREGACOES.forEach(function (c, i) { if (location.hash === "#" + c.id) inicial = i; });
  mostrar(inicial, false);
})();

// ---------- Menu ----------
var header = $("topo"),
  btn = $("menuBtn"),
  menu = $("menu");
function fecharMenu() {
  menu.classList.remove("open");
  btn.setAttribute("aria-expanded", "false");
  btn.setAttribute("aria-label", "Abrir menu");
}
btn.addEventListener("click", function () {
  var aberto = menu.classList.toggle("open");
  btn.setAttribute("aria-expanded", aberto);
  btn.setAttribute("aria-label", aberto ? "Fechar menu" : "Abrir menu");
});
menu.addEventListener("click", function (e) { if (e.target.closest("a")) fecharMenu(); });
// Esc fecha o menu; se o foco estava num link do menu, ele volta para o botão
document.addEventListener("keydown", function (e) {
  if (e.key !== "Escape" || !menu.classList.contains("open")) return;
  var focoNoMenu = menu.contains(document.activeElement);
  fecharMenu();
  if (focoNoMenu) btn.focus();
});
document.addEventListener("click", function (e) { if (!header.contains(e.target)) fecharMenu(); });

window.addEventListener("scroll", function () {
  header.classList.toggle("scrolled", window.scrollY > 30);
}, { passive: true });

window.addEventListener("load", function () { document.body.classList.add("loaded"); });

// ---------- Animação de entrada + link ativo ----------
document.querySelectorAll(".head, .a-card, .record, .media a, .pixcard, .visit-card, .map:not(.cg-map), .teaser, .band, .story, .quote, .pillars li, .week, .f-steps").forEach(function (el) {
  el.classList.add("rv");
});
document.querySelectorAll(".mins .a-card, .music .record, .media a, .pillars li").forEach(function (el) {
  var grupo = el.parentElement.children;
  el.style.setProperty("--d", Array.prototype.indexOf.call(grupo, el) * 0.08 + "s");
});

if ("IntersectionObserver" in window) {
  var obs = new IntersectionObserver(function (entries) {
    entries.forEach(function (en) {
      if (en.isIntersecting) { en.target.classList.add("in"); obs.unobserve(en.target); }
    });
  }, { threshold: 0.12, rootMargin: "0px 0px -40px 0px" });
  document.querySelectorAll(".rv").forEach(function (el) { obs.observe(el); });

  // Só na home: destaca no menu a seção visível (links "#secao")
  var links = {};
  menu.querySelectorAll('a[href^="#"]').forEach(function (a) { links[a.getAttribute("href").slice(1)] = a; });
  if (Object.keys(links).length) {
    var secObs = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (en.isIntersecting && links[en.target.id]) {
          Object.keys(links).forEach(function (k) { links[k].classList.remove("active"); });
          links[en.target.id].classList.add("active");
        }
      });
    }, { rootMargin: "-45% 0px -50% 0px" });
    document.querySelectorAll("main section[id]").forEach(function (s) { secObs.observe(s); });
  }
} else {
  document.querySelectorAll(".rv").forEach(function (el) { el.classList.add("in"); });
}

// ---------- Copiar PIX (home) ----------
(function () {
  var copyBtn = $("copyPix");
  if (!copyBtn) return;
  var copyLabel = copyBtn.querySelector(".copy-label"),
    copyOk = $("copyOk");
  copyBtn.addEventListener("click", function () {
    var chave = $("pixKey").textContent.trim();
    function feito() {
      copyBtn.classList.add("copied");
      copyLabel.textContent = "✓ Copiada!";
      copyOk.textContent = "";
      setTimeout(function () { copyBtn.classList.remove("copied"); copyLabel.textContent = "Copiar chave"; }, 2500);
    }
    function falhou() { copyOk.textContent = "Selecione e copie a chave acima."; }
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(chave).then(feito, falhou);
    } else {
      var r = document.createRange();
      r.selectNodeContents($("pixKey"));
      var sel = window.getSelection(); sel.removeAllRanges(); sel.addRange(r);
      try { document.execCommand("copy") ? feito() : falhou(); } catch (e) { falhou(); }
    }
  });
})();

var ano = $("year");
if (ano) ano.textContent = hoje.getFullYear();
