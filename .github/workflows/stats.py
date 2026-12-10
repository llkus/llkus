"""Gera assets/stats.svg e assets/linguagens.svg com os dados reais do GitHub.

Roda todo dia pelo GitHub Actions (veja stats.yml). Se qualquer consulta falhar,
o script para com erro e NÃO escreve número inventado.
"""
import os, json, collections, datetime as dt, urllib.request
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen

USER = os.environ.get("GH_USER", "llkus")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT = "assets"
# repositórios que não representam o que você escreve: templates prontos e o próprio perfil
IGNORAR = {"ProjetoAngula-Telas", "Jun-o", "project", "llkus"}
FONT = "node_modules/@fontsource/figtree/files/figtree-latin-{}-normal.woff"
CORES = {"Python": "#3572A5", "TypeScript": "#8957e5", "HTML": "#e34c26", "CSS": "#f778ba",
         "JavaScript": "#f1e05a", "Kotlin": "#d29922", "SCSS": "#c6538c", "Java": "#b07219",
         "Dart": "#00B4AB", "Shell": "#89e051", "PLpgSQL": "#336790", "Dockerfile": "#384d54"}
EXTRA = ["#58a6ff", "#3fb950", "#ff7b72", "#a371f7", "#ffa657"]


def api(url, dados=None):
    h = {"Accept": "application/vnd.github+json", "User-Agent": "stats-perfil"}
    if TOKEN:
        h["Authorization"] = f"Bearer {TOKEN}"
    if not url.startswith("http"):
        url = "https://api.github.com" + url
    req = urllib.request.Request(url, data=json.dumps(dados).encode() if dados else None, headers=h)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def coletar():
    if os.environ.get("MOCK"):  # só para testar o desenho, nunca roda no Actions
        return {"commits": 1234, "repos": 19, "contrib": 2345, "desde": 2022,
                "langs": collections.Counter({"Python": 394, "TypeScript": 260, "HTML": 248, "CSS": 77, "Kotlin": 13, "JavaScript": 7})}
    user = api(f"/users/{USER}")
    repos, pag = [], 1
    while True:
        lote = api(f"/users/{USER}/repos?per_page=100&type=owner&page={pag}")
        repos += lote
        if len(lote) < 100:
            break
        pag += 1
    utc = dt.timezone.utc
    criado = dt.datetime.fromisoformat(user["created_at"].replace("Z", "+00:00"))
    agora = dt.datetime.now(utc)
    commits = contrib = 0
    q = ("query($l:String!,$f:DateTime!,$t:DateTime!){user(login:$l){contributionsCollection(from:$f,to:$t)"
         "{totalCommitContributions contributionCalendar{totalContributions}}}}")
    for ano in range(criado.year, agora.year + 1):
        de = max(criado, dt.datetime(ano, 1, 1, tzinfo=utc))
        ate = min(agora, dt.datetime(ano, 12, 31, 23, 59, 59, tzinfo=utc))
        fmt = "%Y-%m-%dT%H:%M:%SZ"
        r = api("https://api.github.com/graphql",
                {"query": q, "variables": {"l": USER, "f": de.strftime(fmt), "t": ate.strftime(fmt)}})
        if r.get("errors"):
            raise SystemExit(f"GraphQL falhou: {r['errors']}")
        c = r["data"]["user"]["contributionsCollection"]
        commits += c["totalCommitContributions"]
        contrib += c["contributionCalendar"]["totalContributions"]
    langs = collections.Counter()
    for rp in repos:
        if rp["fork"] or rp["name"] in IGNORAR:
            continue
        langs.update(api(f"/repos/{USER}/{rp['name']}/languages"))
    return {"commits": commits, "repos": user["public_repos"], "contrib": contrib,
            "desde": criado.year, "langs": langs}


F500, F800 = TTFont(FONT.format(500)), TTFont(FONT.format(800))


def medir(s, f, tam):
    cmap, h = f.getBestCmap(), f["hmtx"]
    return sum(h[cmap[ord(c)]][0] for c in s if ord(c) in cmap) * tam / f["head"].unitsPerEm


def texto(s, f, tam, x, y, cor, ancora="start"):
    """Texto convertido em desenho: fica igual em qualquer computador."""
    cmap, gs, h = f.getBestCmap(), f.getGlyphSet(), f["hmtx"]
    k = tam / f["head"].unitsPerEm
    if ancora == "end":
        x -= medir(s, f, tam)
    out = []
    for c in s:
        if ord(c) not in cmap:
            continue
        g = cmap[ord(c)]
        pen = SVGPathPen(gs, lambda v: f"{v:.0f}")
        gs[g].draw(pen)
        d = pen.getCommands()
        if d:
            out.append(f'<path transform="translate({x:.1f} {y}) scale({k:.5f} {-k:.5f})" d="{d}"/>')
        x += h[g][0] * k
    return f'<g fill="{cor}" aria-hidden="true">{"".join(out)}</g>'


def svg(nome, rotulo, corpo):
    moldura = '<rect x="1.5" y="1.5" width="597" height="297" rx="12" fill="#0d1117" stroke="#3d444d" stroke-width="3"/>'
    s = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 300" width="600" height="300" role="img" '
         f'aria-label="{rotulo}"><title>{rotulo}</title>{moldura}{corpo}</svg>')
    os.makedirs(OUT, exist_ok=True)
    open(f"{OUT}/{nome}", "w", encoding="utf-8").write(s)


def milhar(n):
    return f"{n:,}".replace(",", ".")


def desenhar(d):
    hoje = dt.date.today().strftime("%d/%m/%Y")
    linhas = [("Commits", milhar(d["commits"])), ("Repositórios", milhar(d["repos"])),
              ("Contribuições", milhar(d["contrib"])), ("No GitHub desde", str(d["desde"]))]
    b = [texto("Meu GitHub", F800, 32, 30, 58, "#f0f6fc")]
    for i, (n, v) in enumerate(linhas):
        y = 112 + i * 48
        b.append(f'<circle cx="38" cy="{y-8}" r="6" fill="#3fb950"/>' + texto(n, F500, 25, 58, y, "#7ee787")
                 + texto(v, F800, 25, 360, y, "#f0f6fc", "end"))
    b.append('<circle cx="490" cy="150" r="64" fill="none" stroke="#58a6ff" stroke-width="12"/>'
             '<path d="M472 132l-20 18 20 18M508 132l20 18-20 18" fill="none" stroke="#f0f6fc" stroke-width="8" '
             'stroke-linecap="round" stroke-linejoin="round"/>')
    b.append(texto(f"Atualizado em {hoje}", F500, 15, 30, 286, "#7d8590"))
    svg("stats.svg", f"Meu GitHub: {d['commits']} commits, {d['repos']} repositórios, "
        f"{d['contrib']} contribuições, desde {d['desde']}", "".join(b))

    total = sum(d["langs"].values()) or 1
    top = d["langs"].most_common(6)
    b = [texto("Linguagens mais usadas", F800, 32, 30, 58, "#f0f6fc"),
         '<clipPath id="barra"><rect x="30" y="90" width="540" height="18" rx="9"/></clipPath><g clip-path="url(#barra)">']
    cores, x = [], 30
    for i, (n, v) in enumerate(top):
        cor = CORES.get(n, EXTRA[i % len(EXTRA)])
        cores.append(cor)
        larg = 540 * v / total
        b.append(f'<rect x="{x:.1f}" y="90" width="{larg+.5:.1f}" height="18" fill="{cor}"/>')
        x += larg
    b.append("</g>")
    for i, (n, v) in enumerate(top):
        cx, y = 30 + (i % 2) * 285, 160 + (i // 2) * 50
        pct = f"{100*v/total:.1f}".replace(".", ",")
        b.append(f'<circle cx="{cx+8}" cy="{y-7}" r="8" fill="{cores[i]}"/>' + texto(f"{n} {pct}%", F500, 24, cx + 28, y, "#c9d1d9"))
    svg("linguagens.svg", "Linguagens mais usadas: " + ", ".join(f"{n} {100*v/total:.1f}%" for n, v in top), "".join(b))


if __name__ == "__main__":
    desenhar(coletar())
    print("ok")
