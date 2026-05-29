# ============================================================
# FinVest — Gerador de Relatorio PDF
# ============================================================
# PASSO 1 — Instalar (rode uma vez):
#   pip install -r requirements.txt
#   (ou: pip install yfinance pandas matplotlib reportlab numpy)
#
# PASSO 2 — Rode o script
#   python finvest_report.py
# ============================================================

import datetime
import sys
import io

try:
    import yfinance as yf
    import pandas as pd
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.dates as mdates
    import matplotlib.gridspec as gridspec
    import numpy as np
    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    from reportlab.lib.units import mm
    from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer,
                                     Table, TableStyle, HRFlowable, PageBreak,
                                     Image)
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT, TA_RIGHT
    from reportlab.platypus import Flowable
except ImportError:
    print("Instale: pip install yfinance pandas matplotlib reportlab numpy")
    sys.exit(1)

# ── Cores ─────────────────────────────────────────────────────
GREEN       = colors.HexColor("#00C853")
GREEN_DARK  = colors.HexColor("#007A33")
GREEN_LIGHT = colors.HexColor("#E8FAF0")
BLACK       = colors.HexColor("#111111")
DARK_GRAY   = colors.HexColor("#222222")
MID_GRAY    = colors.HexColor("#666666")
LIGHT_GRAY  = colors.HexColor("#F5F5F5")
WHITE       = colors.white
RED         = colors.HexColor("#C62828")
RED_LIGHT   = colors.HexColor("#FFEBEE")
BLUE        = colors.HexColor("#1565C0")
YELLOW_BG   = colors.HexColor("#FFFDE7")
ORANGE      = colors.HexColor("#E65100")

W, H  = A4
MAR   = 18 * mm
UW    = W - 2 * MAR
TODAY = datetime.date.today()
NOW   = datetime.datetime.now()
DIAS  = {"Monday":"Segunda-feira","Tuesday":"Terca-feira","Wednesday":"Quarta-feira",
         "Thursday":"Quinta-feira","Friday":"Sexta-feira","Saturday":"Sabado","Sunday":"Domingo"}
DIA_SEMANA = DIAS.get(TODAY.strftime("%A"), "")
DATA_STR   = "{}, {}".format(DIA_SEMANA, TODAY.strftime("%d/%m/%Y"))

# ── Ativos ────────────────────────────────────────────────────
ATIVOS = {
    "^BVSP"   : "Ibovespa",
    "BRL=X"   : "Dolar (USD/BRL)",
    "PETR4.SA": "Petrobras (PETR4)",
    "VALE3.SA": "Vale (VALE3)",
    "ITUB4.SA": "Itau (ITUB4)",
    "BBDC4.SA": "Bradesco (BBDC4)",
    "ABEV3.SA": "Ambev (ABEV3)",
    "WEGE3.SA": "WEG (WEGE3)",
    "^GSPC"   : "S&P 500",
    "^DJI"    : "Dow Jones",
    "^IXIC"   : "Nasdaq",
    "CL=F"    : "Petroleo WTI",
    "BZ=F"    : "Petroleo Brent",
    "GC=F"    : "Ouro",
    "BTC-USD" : "Bitcoin",
}

EM_BRL = {"^BVSP","PETR4.SA","VALE3.SA","ITUB4.SA","BBDC4.SA","ABEV3.SA","WEGE3.SA"}

def fmt(sym, preco):
    if sym in EM_BRL:
        return "R$ {:,.2f}".format(preco).replace(",","X").replace(".",",").replace("X",".")
    elif sym == "BRL=X":
        return "R$ {:.4f}".format(preco)
    elif sym == "BTC-USD":
        return "US$ {:,.0f}".format(preco)
    elif sym in ("CL=F","BZ=F","GC=F"):
        return "US$ {:.2f}".format(preco)
    else:
        return "{:,.2f}".format(preco)

# ── Coleta de dados ───────────────────────────────────────────
def coletar_dados():
    print("  Coletando dados do Yahoo Finance...")
    dados = {}
    tickers = yf.Tickers(" ".join(ATIVOS.keys()))
    for sym in ATIVOS:
        try:
            fi    = tickers.tickers[sym].fast_info
            preco = fi.last_price
            prev  = fi.previous_close or preco
            var   = (preco / prev - 1) * 100 if prev else 0
            dados[sym] = {
                "nome" : ATIVOS[sym],
                "preco": preco,
                "var"  : var,
                "high" : fi.day_high,
                "low"  : fi.day_low,
                "prev" : prev,
            }
        except Exception:
            dados[sym] = {"nome": ATIVOS.get(sym, sym), "preco": None, "var": None,
                          "high": None, "low": None, "prev": None}
    print("  Dados coletados.")
    return dados

def coletar_historico(sym, periodo="1y"):
    try:
        df = yf.download(sym, period=periodo, interval="1d",
                         progress=False, auto_adjust=True)
        return df
    except Exception:
        return pd.DataFrame()

def coletar_noticias(sym, max_n=3):
    try:
        tk   = yf.Ticker(sym)
        news = tk.news or []
        result = []
        for n in news[:max_n]:
            titulo = n.get("title","")
            fonte  = n.get("publisher","")
            ts     = n.get("providerPublishTime", 0)
            dt     = datetime.datetime.fromtimestamp(ts).strftime("%d/%m %H:%M") if ts else "--"
            if titulo:
                result.append({"titulo": titulo, "fonte": fonte, "dt": dt})
        return result
    except Exception:
        return []

# ── Geracao de graficos ───────────────────────────────────────
def gerar_grafico_painel(dados) -> io.BytesIO:
    """4 graficos de linha historicos num painel 2x2."""
    print("  Gerando grafico painel...")
    configs = [
        ("^BVSP",   "Ibovespa",      "#00C853", "pts"),
        ("BRL=X",   "Dolar / Real",  "#1565C0", "R$"),
        ("BZ=F",    "Petroleo Brent","#E65100", "US$"),
        ("BTC-USD", "Bitcoin",       "#7B1FA2", "US$"),
    ]
    fig, axes = plt.subplots(2, 2, figsize=(13, 7))
    fig.patch.set_facecolor("#F7F6F0")
    fig.suptitle("FinVest — Painel de Mercado | " + DATA_STR,
                 fontsize=12, fontweight="bold", color="#111111", y=0.98)

    for idx, (sym, titulo, cor, unidade) in enumerate(configs):
        ax = axes.flatten()[idx]
        df = coletar_historico(sym, "1y")
        if df.empty:
            ax.text(0.5,0.5,"Sem dados",ha="center",va="center",transform=ax.transAxes)
            ax.set_title(titulo, fontsize=9)
            continue
        close = df["Close"].squeeze()
        datas = close.index.to_pydatetime()
        vals  = close.values.astype(float)
        ax.plot(datas, vals, color=cor, linewidth=1.6)
        ax.fill_between(datas, vals, vals.min()*0.99, alpha=0.08, color=cor)
        var_tot = (vals[-1]/vals[0]-1)*100
        sinal   = "+" if var_tot >= 0 else ""
        ax.set_title("{}\n{}{:.1f}% no ano | Atual: {:.2f} {}".format(
            titulo, sinal, var_tot, vals[-1], unidade), fontsize=8.5)
        ax.set_facecolor("#FAFAF7")
        ax.grid(True, alpha=0.25, linestyle="--")
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%b/%y"))
        ax.xaxis.set_major_locator(mdates.MonthLocator(interval=2))
        plt.setp(ax.xaxis.get_majorticklabels(), rotation=28, fontsize=7)
        ax.tick_params(axis="y", labelsize=7)
        ax.axhline(vals[-1], color=cor, linestyle=":", alpha=0.45, linewidth=1)

    plt.tight_layout(rect=[0, 0, 1, 0.96])
    buf = io.BytesIO()
    plt.savefig(buf, format="png", dpi=150, bbox_inches="tight", facecolor="#F7F6F0")
    plt.close()
    buf.seek(0)
    return buf

def gerar_grafico_variacao(dados) -> io.BytesIO:
    """Grafico de barras horizontais com variacao do dia."""
    print("  Gerando grafico de variacao...")
    itens = []
    for sym in ["PETR4.SA","VALE3.SA","ITUB4.SA","BBDC4.SA","ABEV3.SA","WEGE3.SA"]:
        d = dados.get(sym, {})
        if d.get("var") is not None:
            itens.append((sym.replace(".SA",""), d["var"]))
    if not itens:
        buf = io.BytesIO()
        fig, ax = plt.subplots(figsize=(8,3))
        ax.text(0.5,0.5,"Sem dados",ha="center",va="center")
        plt.savefig(buf,format="png",dpi=120)
        plt.close()
        buf.seek(0)
        return buf

    nomes = [x[0] for x in itens]
    vars_ = [x[1] for x in itens]
    cores = ["#00C853" if v >= 0 else "#C62828" for v in vars_]

    fig, ax = plt.subplots(figsize=(9, 3.2))
    fig.patch.set_facecolor("#F7F6F0")
    ax.set_facecolor("#FAFAF7")
    bars = ax.barh(nomes, vars_, color=cores, height=0.55, edgecolor="none")
    ax.axvline(0, color="#888", linewidth=0.8)
    ax.set_xlabel("Variacao % no dia", fontsize=8)
    ax.set_title("Variacao das Principais Acoes — " + DATA_STR, fontsize=9, fontweight="bold")
    ax.grid(True, axis="x", alpha=0.2, linestyle="--")
    ax.tick_params(labelsize=8)
    for bar, v in zip(bars, vars_):
        ax.text(v + (0.05 if v >= 0 else -0.05),
                bar.get_y() + bar.get_height()/2,
                "{:+.2f}%".format(v), va="center",
                ha="left" if v >= 0 else "right",
                fontsize=7.5, color="#111")
    plt.tight_layout()
    buf = io.BytesIO()
    plt.savefig(buf, format="png", dpi=150, bbox_inches="tight", facecolor="#F7F6F0")
    plt.close()
    buf.seek(0)
    return buf

# ── Flowables customizados ────────────────────────────────────
def sp(n=6):  return Spacer(1, n)
def hr():     return HRFlowable(width=UW, thickness=0.5,
                                color=colors.HexColor("#DDDDDD"),
                                spaceAfter=6, spaceBefore=6)

def S(name, **kw):
    d = dict(fontName="Helvetica", fontSize=10, textColor=DARK_GRAY, leading=15)
    d.update(kw)
    return ParagraphStyle(name, **d)

class HeaderBanner(Flowable):
    def wrap(self, w, h): return UW, 38*mm
    def draw(self):
        c = self.canv
        c.setFillColor(GREEN)
        c.roundRect(0, 0, UW, 38*mm, 5, fill=1, stroke=0)
        c.setFillColor(GREEN_DARK)
        c.circle(UW, 38*mm, 32*mm, fill=1, stroke=0)
        c.setFillColor(BLACK)
        c.setFont("Helvetica-Bold", 28)
        c.drawString(8*mm, 27*mm, "FinVest")
        c.setFillColor(WHITE)
        c.setFont("Helvetica-Bold", 8)
        c.drawString(8*mm+1, 22.5*mm, "JORNAL FINANCEIRO DIARIO")
        c.setFont("Helvetica-Bold", 16)
        c.drawString(8*mm, 14*mm, "RELATORIO DIARIO DE MERCADO")
        c.setFont("Helvetica", 9)
        c.setFillColor(colors.HexColor("#CCFFE0"))
        c.drawString(8*mm, 8*mm, DATA_STR + "  |  Gerado as " + NOW.strftime("%H:%M"))
        c.setFont("Helvetica-Bold", 9)
        c.drawRightString(UW-6*mm, 8*mm, "@finvesti.br")

class SectionHeader(Flowable):
    def __init__(self, title, icon="", bg=None):
        super().__init__()
        self.title = title
        self.icon  = icon
        self.bg    = bg or GREEN_DARK
    def wrap(self, w, h): return UW, 10*mm
    def draw(self):
        c = self.canv
        c.setFillColor(self.bg)
        c.roundRect(0, 0, UW, 10*mm, 3, fill=1, stroke=0)
        c.setFillColor(WHITE)
        c.setFont("Helvetica-Bold", 10)
        c.drawString(8, 3.2*mm, "{} {}".format(self.icon, self.title))

class IndicatorBar(Flowable):
    def __init__(self, indicadores):
        super().__init__()
        self.indicadores = indicadores
    def wrap(self, w, h): return UW, 22*mm
    def draw(self):
        c   = self.canv
        n   = len(self.indicadores)
        cw  = UW / n
        c.setFillColor(BLACK)
        c.roundRect(0, 0, UW, 22*mm, 3, fill=1, stroke=0)
        for i, (lbl, val, chg, up) in enumerate(self.indicadores):
            x  = i * cw
            cx = x + cw / 2
            if i > 0:
                c.setStrokeColor(colors.HexColor("#333333"))
                c.setLineWidth(0.4)
                c.line(x, 1*mm, x, 21*mm)
            c.setFillColor(GREEN)
            c.setFont("Helvetica-Bold", 6.5)
            c.drawCentredString(cx, 16.5*mm, lbl.upper())
            c.setFillColor(WHITE)
            c.setFont("Helvetica-Bold", 11)
            c.drawCentredString(cx, 11*mm, val)
            chg_col = colors.HexColor("#00C853") if up else colors.HexColor("#FF5252")
            arrow   = "+" if up else ""
            c.setFillColor(chg_col)
            c.setFont("Helvetica-Bold", 8)
            c.drawCentredString(cx, 5.5*mm, "{}{}".format(arrow, chg))

class FooterBanner(Flowable):
    def wrap(self, w, h): return UW, 16*mm
    def draw(self):
        c = self.canv
        c.setFillColor(GREEN)
        c.roundRect(0, 0, UW, 16*mm, 5, fill=1, stroke=0)
        c.setFillColor(WHITE)
        c.setFont("Helvetica-Bold", 11)
        c.drawCentredString(UW/2, 10.5*mm, "FinVest — Educacao Financeira")
        c.setFont("Helvetica", 9)
        c.setFillColor(colors.HexColor("#CCFFE0"))
        c.drawCentredString(UW/2, 5.5*mm,
            "@finvesti.br  |  finvest.com.br  |  Planilha gratuita no link da bio")

def add_hf(canvas, doc):
    canvas.saveState()
    if doc.page > 1:
        canvas.setFillColor(GREEN)
        canvas.rect(MAR, H-9*mm, UW, 5.5*mm, fill=1, stroke=0)
        canvas.setFillColor(WHITE)
        canvas.setFont("Helvetica-Bold", 8)
        canvas.drawString(MAR+4, H-5.8*mm, "FinVest — Relatorio Diario de Mercado")
        canvas.setFont("Helvetica", 8)
        canvas.drawRightString(MAR+UW, H-5.8*mm, DATA_STR)
        canvas.setFillColor(LIGHT_GRAY)
        canvas.rect(MAR, 8*mm, UW, 5.5*mm, fill=1, stroke=0)
        canvas.setFillColor(MID_GRAY)
        canvas.setFont("Helvetica", 7.5)
        canvas.drawString(MAR+4, 10*mm, "FinVest  |  @finvesti.br  |  finvest.com.br")
        canvas.drawRightString(MAR+UW, 10*mm,
            "Pag. {}  |  Conteudo informativo. Nao constitui recomendacao de investimento.".format(doc.page))
    canvas.restoreState()

# ── Analise automatica ────────────────────────────────────────
def gerar_analise(dados):
    textos = []
    ibov  = dados.get("^BVSP",  {})
    dolar = dados.get("BRL=X",  {})
    sp    = dados.get("^GSPC",  {})
    brent = dados.get("BZ=F",   {})
    btc   = dados.get("BTC-USD",{})

    if ibov.get("var") is not None:
        v = ibov["var"]
        p = ibov.get("preco", 0)
        if v > 1.0:
            textos.append("Ibovespa registrou ALTA EXPRESSIVA de {:+.2f}%, aos {:,.0f} pts. O mercado brasileiro opera com forte apetite a risco, impulsionado por bons resultados corporativos e/ou melhora no cenario externo.".format(v, p))
        elif v > 0.3:
            textos.append("Ibovespa fechou em ALTA moderada de {:+.2f}%, aos {:,.0f} pts. Dia positivo na bolsa brasileira, sem grandes movimentos.".format(v, p))
        elif v < -1.0:
            textos.append("Ibovespa sofreu QUEDA EXPRESSIVA de {:.2f}%, recuando para {:,.0f} pts. O mercado opera em modo de aversao a risco, com pressao vinda do cenario externo e/ou dados domesticos negativos.".format(v, p))
        elif v < -0.3:
            textos.append("Ibovespa encerrou em QUEDA de {:.2f}%, aos {:,.0f} pts. Dia de realizacao de lucros sem grandes noticias.".format(v, p))
        else:
            textos.append("Ibovespa terminou o dia ESTAVEL, em {:+.2f}%, aos {:,.0f} pts. Mercado sem direcao definida.".format(v, p))

    if dolar.get("preco"):
        p = dolar["preco"]
        v = dolar.get("var", 0) or 0
        if p > 5.20:
            textos.append("Dolar em R$ {:.4f} ({:+.2f}%) — patamar elevado. Importados ficam mais caros e viagens internacionais encarecem. Pressao adicional sobre a inflacao.".format(p, v))
        elif p < 4.90:
            textos.append("Dolar em R$ {:.4f} ({:+.2f}%) — real fortalecido. Bom para quem importa ou viaja ao exterior. Alivio potencial na inflacao de produtos importados.".format(p, v))
        else:
            textos.append("Dolar em R$ {:.4f} ({:+.2f}%) — patamar moderado, sem grandes alertas para o consumidor.".format(p, v))

    if brent.get("preco"):
        p = brent["preco"]
        v = brent.get("var", 0) or 0
        if p > 100:
            textos.append("Petroleo Brent acima de US$ 100 (US$ {:.2f}, {:+.2f}%) — nivel de alerta. Gasolina e diesel tendem a pressionar a inflacao brasileira nos proximos meses.".format(p, v))
        elif p < 80:
            textos.append("Petroleo Brent em US$ {:.2f} ({:+.2f}%) — nivel baixo. Alivio para a inflacao de combustiveis no Brasil.".format(p, v))
        else:
            textos.append("Petroleo Brent em US$ {:.2f} ({:+.2f}%) — nivel moderado.".format(p, v))

    if sp.get("var") is not None:
        v = sp["var"]
        p = sp.get("preco", 0)
        if v > 0.5:
            textos.append("S&P 500 em alta de {:+.2f}% ({:,.0f} pts) — Wall Street com bom humor, o que tende a favorecer mercados emergentes como o Brasil.".format(v, p))
        elif v < -0.5:
            textos.append("S&P 500 em queda de {:.2f}% ({:,.0f} pts) — aversao a risco em Wall Street, o que pode pressionar ativos brasileiros.".format(v, p))

    return textos

# ── Construtor do PDF ─────────────────────────────────────────
def build_pdf(dados, buf_painel, buf_var):
    print("  Montando o PDF...")
    hoje_str  = TODAY.isoformat()
    nome_pdf  = "FinVest_Relatorio_{}.pdf".format(hoje_str)

    doc = SimpleDocTemplate(
        nome_pdf, pagesize=A4,
        leftMargin=MAR, rightMargin=MAR,
        topMargin=14*mm, bottomMargin=18*mm,
        title="FinVest — Relatorio de Mercado — " + hoje_str,
        author="FinVest Educacao Financeira",
    )
    story = []

    body_s  = S("body",  fontSize=9.5, leading=15, alignment=TA_JUSTIFY)
    bullet_s= S("bull",  fontSize=9.5, leading=15, leftIndent=12)
    small_s = S("small", fontSize=8.5, textColor=MID_GRAY, leading=13)

    # ══ CAPA ══════════════════════════════════════════════════
    story.append(HeaderBanner())
    story.append(sp(8))

    # Barra de indicadores
    ind = []
    mapa = [
        ("^BVSP","Ibovespa","pts"),("BRL=X","Dolar","R$"),
        ("BZ=F","Brent","US$"),("^GSPC","S&P 500","pts"),
        ("GC=F","Ouro","US$"),("BTC-USD","Bitcoin","US$"),
    ]
    for sym, lbl, un in mapa:
        d = dados.get(sym, {})
        if d.get("preco") and d.get("var") is not None:
            v = d["var"]
            ind.append((lbl, fmt(sym, d["preco"]), "{:+.2f}%".format(v), v >= 0))
        else:
            ind.append((lbl, "n/d", "n/d", True))
    story.append(IndicatorBar(ind))
    story.append(sp(10))

    # ══ ANALISE DO DIA ════════════════════════════════════════
    story.append(SectionHeader("ANALISE DO DIA", "📊"))
    story.append(sp(6))
    textos = gerar_analise(dados)
    for t in textos:
        story.append(Paragraph(t, body_s))
        story.append(sp(5))
    story.append(sp(4))

    # ══ BRASIL ═══════════════════════════════════════════════
    story.append(SectionHeader("BRASIL — ACOES E INDICADORES", "🇧🇷"))
    story.append(sp(6))

    br_syms = ["^BVSP","BRL=X","PETR4.SA","VALE3.SA","ITUB4.SA","BBDC4.SA","ABEV3.SA","WEGE3.SA"]
    br_data = [["Ativo","Preco","Var %","Minima","Maxima"]]
    for sym in br_syms:
        d = dados.get(sym, {})
        if not d.get("preco"):
            br_data.append([d.get("nome", sym), "n/d","n/d","n/d","n/d"])
            continue
        v     = d["var"] or 0
        sinal = "+" if v >= 0 else ""
        cor_v = "#00C853" if v >= 0 else "#C62828"
        br_data.append([
            d["nome"],
            fmt(sym, d["preco"]),
            Paragraph('<font color="{}">{}{:.2f}%</font>'.format(cor_v, sinal, v),
                      S("tv", fontSize=9, alignment=TA_CENTER)),
            fmt(sym, d["low"])  if d.get("low")  else "n/d",
            fmt(sym, d["high"]) if d.get("high") else "n/d",
        ])

    t_br = Table(br_data, colWidths=[68*mm, 38*mm, 28*mm, 30*mm, 30*mm])
    t_br.setStyle(TableStyle([
        ("BACKGROUND",(0,0),(-1,0), GREEN),
        ("TEXTCOLOR",(0,0),(-1,0), WHITE),
        ("FONTNAME",(0,0),(-1,0),"Helvetica-Bold"),
        ("FONTSIZE",(0,0),(-1,-1),9),
        ("ROWBACKGROUNDS",(0,1),(-1,-1),[WHITE, LIGHT_GRAY]),
        ("ALIGN",(1,0),(-1,-1),"CENTER"),
        ("VALIGN",(0,0),(-1,-1),"MIDDLE"),
        ("GRID",(0,0),(-1,-1),0.3,colors.HexColor("#DDDDDD")),
        ("TOPPADDING",(0,0),(-1,-1),5),
        ("BOTTOMPADDING",(0,0),(-1,-1),5),
        ("LEFTPADDING",(0,0),(-1,-1),6),
    ]))
    story.append(t_br)
    story.append(sp(10))

    # Grafico de variacao
    story.append(SectionHeader("VARIACAO DAS ACOES NO DIA", "📊", bg=BLUE))
    story.append(sp(6))
    img_var = Image(buf_var, width=UW, height=55*mm)
    story.append(img_var)
    story.append(sp(10))

    # ══ MUNDO ════════════════════════════════════════════════
    story.append(SectionHeader("MERCADOS INTERNACIONAIS", "🌍"))
    story.append(sp(6))

    world_syms = ["^GSPC","^DJI","^IXIC","CL=F","BZ=F","GC=F","BTC-USD"]
    w_data = [["Ativo","Preco","Var %","Minima","Maxima"]]
    for sym in world_syms:
        d = dados.get(sym, {})
        if not d.get("preco"):
            w_data.append([d.get("nome", sym),"n/d","n/d","n/d","n/d"])
            continue
        v     = d["var"] or 0
        sinal = "+" if v >= 0 else ""
        cor_v = "#00C853" if v >= 0 else "#C62828"
        w_data.append([
            d["nome"],
            fmt(sym, d["preco"]),
            Paragraph('<font color="{}">{}{:.2f}%</font>'.format(cor_v, sinal, v),
                      S("tv2", fontSize=9, alignment=TA_CENTER)),
            fmt(sym, d["low"])  if d.get("low")  else "n/d",
            fmt(sym, d["high"]) if d.get("high") else "n/d",
        ])

    t_w = Table(w_data, colWidths=[68*mm, 38*mm, 28*mm, 30*mm, 30*mm])
    t_w.setStyle(TableStyle([
        ("BACKGROUND",(0,0),(-1,0), BLUE),
        ("TEXTCOLOR",(0,0),(-1,0), WHITE),
        ("FONTNAME",(0,0),(-1,0),"Helvetica-Bold"),
        ("FONTSIZE",(0,0),(-1,-1),9),
        ("ROWBACKGROUNDS",(0,1),(-1,-1),[WHITE, LIGHT_GRAY]),
        ("ALIGN",(1,0),(-1,-1),"CENTER"),
        ("VALIGN",(0,0),(-1,-1),"MIDDLE"),
        ("GRID",(0,0),(-1,-1),0.3,colors.HexColor("#DDDDDD")),
        ("TOPPADDING",(0,0),(-1,-1),5),
        ("BOTTOMPADDING",(0,0),(-1,-1),5),
        ("LEFTPADDING",(0,0),(-1,-1),6),
    ]))
    story.append(t_w)
    story.append(sp(10))

    # ══ NOTICIAS ════════════════════════════════════════════
    story.append(SectionHeader("NOTICIAS DO DIA", "📰"))
    story.append(sp(6))

    for sym, nome in [("^BVSP","Ibovespa / Brasil"),
                      ("PETR4.SA","Petrobras"),
                      ("VALE3.SA","Vale"),
                      ("BTC-USD","Bitcoin")]:
        story.append(Paragraph(
            '<b><font color="#007A33">{}</font></b>'.format(nome),
            S("nt", fontSize=10)))
        story.append(sp(3))
        noticias = coletar_noticias(sym, 3)
        if noticias:
            for n in noticias:
                story.append(Paragraph(
                    "[{}]  <b>{}</b>  <font color='#888888'>— {}</font>".format(
                        n["dt"], n["titulo"][:90], n["fonte"]),
                    S("ni", fontSize=8.5, leading=14, leftIndent=8)))
                story.append(sp(3))
        else:
            story.append(Paragraph("Sem noticias disponiveis.", small_s))
        story.append(sp(6))
        story.append(hr())

    story.append(sp(4))

    # ══ PAGINA 2 — GRAFICOS HISTORICOS ═══════════════════════
    story.append(PageBreak())
    story.append(SectionHeader("PAINEL HISTORICO — 12 MESES", "📈"))
    story.append(sp(8))
    img_painel = Image(buf_painel, width=UW, height=UW * 0.54)
    story.append(img_painel)
    story.append(sp(10))

    # ══ DICIONARIO DE INDICADORES ════════════════════════════
    story.append(SectionHeader("GLOSSARIO DOS INDICADORES", "📖", bg=colors.HexColor("#37474F")))
    story.append(sp(6))

    gloss = [
        ("Ibovespa",      "Principal indice da bolsa brasileira (B3). Mede o desempenho medio das acoes mais negociadas."),
        ("Selic",         "Taxa basica de juros do Brasil, definida pelo Banco Central. Influencia todos os investimentos."),
        ("IPCA-15",       "Previa da inflacao oficial do Brasil, divulgada quinzenalmente pelo IBGE."),
        ("Brent",         "Referencia global do preco do petroleo, cotado em dolares por barril."),
        ("Dolar (BRL=X)", "Cotacao do dolar americano em reais. Afeta importados, combustiveis e inflacao."),
        ("S&P 500",       "Indice das 500 maiores empresas americanas. Termometro da economia global."),
        ("DY (FII)",      "Dividend Yield — percentual de rendimentos pagos por um fundo em relacao ao seu preco."),
        ("Var %",         "Variacao percentual do preco em relacao ao fechamento anterior."),
    ]
    for termo, def_ in gloss:
        story.append(Paragraph(
            "<b><font color='#007A33'>{}</font></b> — {}".format(termo, def_),
            S("gl", fontSize=9, leading=14, spaceAfter=4)))

    story.append(sp(10))

    # ══ RODAPE ═══════════════════════════════════════════════
    story.append(Paragraph(
        '"O melhor investimento que voce pode fazer e em educacao financeira."',
        S("frase", fontSize=11, fontName="Helvetica-Oblique",
          textColor=GREEN_DARK, alignment=TA_CENTER, leading=16)))
    story.append(sp(8))
    story.append(FooterBanner())

    doc.build(story, onFirstPage=add_hf, onLaterPages=add_hf)
    return nome_pdf

# ── Main ──────────────────────────────────────────────────────
def main():
    print("\n" + "="*60)
    print("  FinVest — Gerador de Relatorio PDF")
    print("  " + DATA_STR)
    print("="*60 + "\n")

    dados      = coletar_dados()
    buf_painel = gerar_grafico_painel(dados)
    buf_var    = gerar_grafico_variacao(dados)
    nome_pdf   = build_pdf(dados, buf_painel, buf_var)

    print("\n" + "="*60)
    print("  Relatorio gerado com sucesso!")
    print("  Arquivo: {}".format(nome_pdf))
    print("="*60 + "\n")


if __name__ == "__main__":
    main()
